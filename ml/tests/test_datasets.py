"""KORGON_DATASETS_TZ acceptance: licence gate, field_test isolation, augmented copies, dedup, group split, fetch."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import shutil
import sys
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ML = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ML), str(ML / "scripts")]

import build_train_pool  # noqa: E402
import dslib  # noqa: E402
import fetch_datasets  # noqa: E402
import verify_datasets  # noqa: E402


def make_img(path: Path, seed: int, size=(256, 256)) -> Path:
    """Random 8x8 colour blocks: every seed gives a clearly different perceptual hash."""
    arr = np.random.default_rng(seed).integers(0, 255, (8, 8, 3)).astype(np.uint8)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).resize(size, Image.Resampling.NEAREST).save(path)
    return path


MANIFEST = """
datasets:
  - {id: lab-a, name: Lab A, tier: A, license: CC0-1.0, commercial_use: yes, type: manual, fetch: manual, domain: lab, images: 12}
  - {id: field-a, name: Field A, tier: A, license: CC-BY-4.0, commercial_use: yes, type: manual, fetch: manual}
  - {id: data-b, name: Data B, tier: B, license: unknown, commercial_use: unknown, type: manual, fetch: manual}
  - {id: data-c, name: PlantWild-like, tier: C, license: CC-BY-NC-4.0, commercial_use: no, type: manual, fetch: manual}
"""

TAXONOMY = [
    ("lab-a", "Apple_scab", "apple", "apple-scab", 0, 1),
    ("lab-a", "Apple_healthy", "apple", "apple-healthy", 1, 1),
    ("lab-a", "Blueberry_healthy", "", "", 1, 0),
    ("field-a", "scab", "apple", "apple-scab", 0, 1),
    ("field-a", "healthy", "apple", "apple-healthy", 1, 1),
    ("data-b", "scab", "apple", "apple-scab", 0, 1),
    ("data-c", "scab", "apple", "apple-scab", 0, 1),
]


def write_taxonomy(root: Path, rows) -> None:
    with open(root / "taxonomy.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(dslib.TAX_FIELDS)
        for r in rows:
            w.writerow([*r, ""])


def write_review(root: Path, rows: list[str]) -> None:
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs" / "LICENSE_REVIEW.md").write_text(
        "# review\n\n| dataset_id | qaror | kim | sana | asos |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n",
        encoding="utf-8")


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "datasets.yaml").write_text(MANIFEST, encoding="utf-8")
    write_taxonomy(tmp_path, TAXONOMY)
    write_review(tmp_path, [])
    raw = tmp_path / "data" / "raw"
    for i in range(6):
        make_img(raw / "lab-a" / "color" / "Apple_scab" / f"{i:03d}___RS {i}.jpg", 100 + i)
        make_img(raw / "lab-a" / "color" / "Apple_healthy" / f"{i:03d}___H {i}.jpg", 200 + i)
    make_img(raw / "lab-a" / "color" / "Blueberry_healthy" / "b.jpg", 250)
    for i in range(3):  # rule 4: augmented copies are never taken
        make_img(raw / "lab-a" / "Augmented Images" / "Apple_scab" / f"aug{i}.jpg", 300 + i)
    for i in range(8):
        make_img(raw / "field-a" / "train" / "scab" / f"leaf{i}.jpg", 400 + i)
        make_img(raw / "field-a" / "train" / "healthy" / f"ok{i}.jpg", 500 + i)
    # same photo, re-flipped name -> same group as leaf0 (never split across train / val)
    make_img(raw / "field-a" / "train" / "scab" / "leaf0_flipLR.jpg", 499)
    # cross-source duplicate: a lab image re-uploaded in the field dataset
    shutil.copy(raw / "lab-a" / "color" / "Apple_scab" / "000___RS 0.jpg", raw / "field-a" / "train" / "scab" / "dup.jpg")
    # unreadable + tiny image
    (raw / "field-a" / "train" / "scab" / "broken.jpg").write_bytes(b"not an image")
    make_img(raw / "field-a" / "train" / "scab" / "tiny.jpg", 600, size=(64, 64))
    # field_test (rule 3) contains a copy of a field-a photo -> that photo must leave the pool
    make_img(tmp_path / "data" / "field_test" / "apple-scab" / "ft1.jpg", 407)
    for i in range(3):
        make_img(tmp_path / "data" / "field_test" / "apple-healthy" / f"ft{i}.jpg", 700 + i)
    return tmp_path


def run_build(root: Path, *extra: str) -> int:
    return build_train_pool.main(["--root", str(root), *extra])


def pool_rows(root: Path) -> list[dict]:
    with open(root / "data" / "train_pool" / "manifest.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ------------------------------------------------------------------ licence gate (rule 0.1)
def _ds(**kw) -> dslib.Dataset:
    base = {"id": "x", "name": "x", "tier": "A", "type": "manual", "fetch": "manual"}
    return dslib.Dataset(**(base | kw))


def test_gate_rules():
    ok = dslib.gate(_ds(tier="A", commercial_use="yes"), {})
    assert "tier A" in ok
    with pytest.raises(dslib.LicenseError, match="tier C"):
        dslib.gate(_ds(tier="C", commercial_use="yes"), {"x": {"decision": "approved", "reviewer": "o", "date": "d"}})
    with pytest.raises(dslib.LicenseError, match="LICENSE_REVIEW"):
        dslib.gate(_ds(tier="B", commercial_use="unknown"), {})
    with pytest.raises(dslib.LicenseError, match="LICENSE_REVIEW"):  # tier A but not commercial
        dslib.gate(_ds(tier="A", commercial_use="unknown"), {})
    with pytest.raises(dslib.LicenseError):  # approval without who/when does not count
        dslib.gate(_ds(tier="B"), {"x": {"decision": "approved", "reviewer": "", "date": ""}})
    assert dslib.gate(_ds(tier="B"), {"x": {"decision": "approved", "reviewer": "Odiljon", "date": "2026-12-02"}})
    with pytest.raises(dslib.LicenseError, match="rad etilgan"):
        dslib.gate(_ds(tier="A", commercial_use="yes"), {"x": {"decision": "rejected", "reviewer": "o", "date": "d"}})


def test_tier_c_build_is_refused(root: Path, capsys):
    assert run_build(root, "--only", "data-c") == 3
    assert "tier C" in capsys.readouterr().err
    assert not (root / "data" / "train_pool").exists()


def test_tier_c_in_taxonomy_selection_stops_everything(root: Path):
    (root / "data" / "raw" / "data-c" / "scab").mkdir(parents=True)
    make_img(root / "data" / "raw" / "data-c" / "scab" / "c.jpg", 900)
    assert run_build(root) == 3  # keep=1 rows for data-c + its folder present -> whole build stops
    assert not (root / "data" / "train_pool" / "manifest.csv").exists()


def test_tier_b_needs_review_row(root: Path):
    make_img(root / "data" / "raw" / "data-b" / "scab" / "b1.jpg", 950)
    make_img(root / "data" / "raw" / "data-b" / "scab" / "b2.jpg", 951)
    assert run_build(root, "--only", "data-b") == 3
    write_review(root, ["| data-b | approved | Odiljon Sirojiddinov | 2026-12-02 | mualliflar xati |"])
    assert run_build(root, "--only", "data-b") == 0
    assert {r["dataset_id"] for r in pool_rows(root)} == {"data-b"}


def test_taxonomy_ids_must_exist_in_encyclopedia(root: Path, capsys):
    write_taxonomy(root, [*TAXONOMY[:1], ("lab-a", "Apple_healthy", "apple", "apple-made-up-disease", 0, 1)])
    assert run_build(root, "--only", "lab-a") == 4
    assert "apple-made-up-disease" in capsys.readouterr().err


# ------------------------------------------------------------------ train_pool contents
def test_build_pool_rules(root: Path):
    assert run_build(root) == 0
    rows = pool_rows(root)
    pool = root / "data" / "train_pool"
    assert {r["dataset_id"] for r in rows} == {"lab-a", "field-a"}
    # lab images are pretrain only, field images fine-tune
    assert {r["purpose"] for r in rows if r["dataset_id"] == "lab-a"} == {"pretrain"}
    assert {r["purpose"] for r in rows if r["dataset_id"] == "field-a"} == {"finetune"}
    # rule 4: nothing from the augmented folder; keep=0 class dropped
    assert not any("Blueberry" in r["source_class"] for r in rows)
    stats = dslib.read_state(dslib.Paths(root), "pool")
    assert stats["augmented_skipped"] == 3 and stats["keep0"] == 1
    # unreadable + tiny dropped, cross-source duplicate removed, field_test look-alike removed
    assert stats["removed_unreadable_or_small"] == 2
    assert stats["removed_duplicates"] >= 1
    assert stats["removed_similar_to_field_test"] == 1
    # lab 12 - 1 (its copy re-uploaded in field-a wins: field beats lab) + field scab 8 leaves + flip - leaf7
    # (look-alike of field_test) + the re-upload + field healthy 8
    shas = [r["sha256"] for r in rows]
    assert len(shas) == len(set(shas)) == 11 + 8 + 1 + 8
    # every file in the manifest exists, under <crop>/<disease>/
    for r in rows:
        assert (pool / r["path"]).is_file() and r["path"].startswith(f"{r['crop_id']}/{r['disease_id']}/")
    # rule 3: field_test and train_pool never intersect (paths and content)
    field_files = {p.resolve() for p in (root / "data" / "field_test").rglob("*.jpg")}
    pool_files = {(pool / r["path"]).resolve() for r in rows}
    assert field_files and not (field_files & pool_files)
    field_sha = {hashlib.sha256(p.read_bytes()).hexdigest() for p in field_files}
    assert not field_sha & {r["sha256"] for r in rows}
    # splits for train.py + report
    splits = root / "data" / "splits"
    assert (splits / "train.csv").exists() and (splits / "val.csv").exists() and (splits / "labels.json").exists()
    report = (root / "docs" / "DATASETS.md").read_text(encoding="utf-8")
    assert "rare" in report and "apple-scab" in report


def test_same_photo_never_in_two_splits(root: Path):
    assert run_build(root, "--val", "0.5") == 0
    rows = pool_rows(root)
    by_group: dict[str, set[str]] = {}
    for r in rows:
        by_group.setdefault(r["group"], set()).add(r["split"])
    assert all(len(s) == 1 for s in by_group.values())
    assert {r["split"] for r in rows} == {"train", "val"}
    leaf0 = [r for r in rows if r["source_class"] == "scab" and r["dataset_id"] == "field-a"]
    groups = {r["group"] for r in leaf0}
    assert len(groups) < len(leaf0)  # leaf0.jpg and leaf0_flipLR.jpg share a group


def test_rebuild_is_deterministic_and_refuses_foreign_pool(root: Path):
    assert run_build(root) == 0
    first = [(r["path"], r["split"]) for r in pool_rows(root)]
    assert run_build(root) == 0
    assert first == [(r["path"], r["split"]) for r in pool_rows(root)]
    (root / "data" / "train_pool" / "manifest.csv").unlink()
    with pytest.raises(SystemExit, match="begona"):
        run_build(root)


# ------------------------------------------------------------------ verify
def test_verify_reports_dataset(root: Path):
    assert verify_datasets.main(["--root", str(root), "--only", "lab-a"]) == 0
    v = dslib.read_state(dslib.Paths(root), "verify")["lab-a"]
    assert v["files"] == 13 and v["augmented_skipped"] == 3 and v["diff_vs_manifest"] == 1
    assert set(v["classes"]) == {"Apple_scab", "Apple_healthy", "Blueberry_healthy"} and v["unmapped"] == []
    write_taxonomy(root, TAXONOMY[1:])
    scab = root / "data" / "raw" / "field-a" / "train" / "scab"
    shutil.copy(scab / "leaf2.jpg", scab / "leaf2 (copy).jpg")  # duplicate inside one dataset
    verify_datasets.main(["--root", str(root), "--only", "field-a,lab-a"])
    v = dslib.read_state(dslib.Paths(root), "verify")
    assert v["lab-a"]["unmapped"] == ["lab-a/Apple_scab"]
    assert v["field-a"]["corrupt"] == 1 and v["field-a"]["small"] == 1 and v["field-a"]["duplicates"] == 1
    assert "`lab-a/Apple_scab`" in (root / "docs" / "DATASETS.md").read_text(encoding="utf-8")


def test_manifest_validation_messages(tmp_path: Path):
    (tmp_path / "datasets.yaml").write_text(
        "datasets:\n  - {id: x, tier: D, type: url, fetch: auto}\n  - {id: x2, tier: A, type: hf}\n"
        "  - {id: x3, tier: A, type: url, url: 'http://h/a.zip', md5: 00000000000000000000000000000000}\n"
        "  - {id: x4, tier: A, type: url, url: 'http://h/a.zip', md5: 'abc'}\n", encoding="utf-8")
    with pytest.raises(dslib.ManifestError) as exc:
        dslib.load_manifest(dslib.Paths(tmp_path))
    msg = str(exc.value)
    assert "tier A|B|C" in msg and "url (yoki files) kerak" in msg and "repo kerak" in msg
    assert "qo'shtirnoq" in msg and "32 ta hex" in msg


# ------------------------------------------------------------------ fetch
class _Server:
    """Local HTTP server with Range support standing in for a dataset host."""

    def __init__(self, files: dict[str, bytes]):
        files_ = files

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):  # noqa: N802
                body = files_.get(self.path)
                if body is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                start, end = 0, len(body) - 1
                rng = self.headers.get("Range")
                if rng:
                    a, _, b = rng.split("=")[1].partition("-")
                    start, end = int(a), int(b) if b else len(body) - 1
                    self.send_response(206)
                    self.send_header("Content-Range", f"bytes {start}-{end}/{len(body)}")
                else:
                    self.send_response(200)
                self.send_header("Content-Length", str(end - start + 1))
                self.send_header("Content-Type", "text/plain" if self.path.endswith(".txt") else "application/zip")
                self.end_headers()
                self.wfile.write(body[start:end + 1])

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()


def _zip_with_images() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for i in range(3):
            b = io.BytesIO()
            Image.fromarray(np.full((240, 240, 3), i * 40, np.uint8)).save(b, format="JPEG")
            z.writestr(f"ds-main/scab/{i}.jpg", b.getvalue())
    return buf.getvalue()


@pytest.fixture()
def server():
    payload = _zip_with_images()
    s = _Server({"/data.zip": payload, "/LICENSE.txt": b"CC BY 4.0 test licence"})
    s.payload = payload
    yield s
    s.close()


def _fetch_manifest(root: Path, server, md5: str) -> None:
    (root / "datasets.yaml").write_text(f"""
datasets:
  - id: remote
    tier: A
    license: CC-BY-4.0
    commercial_use: yes
    license_url: {server.url}/LICENSE.txt
    type: url
    fetch: auto
    url: {server.url}/data.zip
    md5: "{md5}"
  - id: offline
    tier: B
    type: url
    fetch: auto
    page: http://127.0.0.1:9/offline
    url: http://127.0.0.1:9/never.zip
  - id: by-hand
    tier: B
    type: manual
    fetch: manual
    page: https://data.mendeley.com/datasets/xyz
""", encoding="utf-8")


def test_fetch_url_checks_md5_extracts_and_records_source(tmp_path: Path, server, capsys, monkeypatch):
    monkeypatch.setattr(fetch_datasets, "BACKOFF", 0)
    _fetch_manifest(tmp_path, server, hashlib.md5(server.payload).hexdigest())  # noqa: S324
    code = fetch_datasets.main(["--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert code == 0
    raw = tmp_path / "data" / "raw"
    assert sorted(p.name for p in (raw / "remote" / "ds-main" / "scab").iterdir()) == ["0.jpg", "1.jpg", "2.jpg"]
    src = json.loads((raw / "remote" / "SOURCE.json").read_text(encoding="utf-8"))
    assert src["status"] == "downloaded" and src["files"][0]["verified"] == ["md5"]
    assert (raw / "remote" / src["license_snapshot"]).read_bytes() == b"CC BY 4.0 test licence"
    state = dslib.read_state(dslib.Paths(tmp_path), "fetch")
    # a blocked host does not stop the run; it is reported with its domain
    assert state["offline"]["status"] == "blocked" and state["offline"]["domain"] == "127.0.0.1"
    assert "Bloklangan domenlar" in out and "127.0.0.1" in out
    # manual datasets: exact instructions, nothing downloaded
    assert state["by-hand"]["status"] == "manual"
    assert "https://data.mendeley.com/datasets/xyz" in out and str(raw / "by-hand") in out
    assert "verify_datasets.py --only by-hand" in out
    report = (tmp_path / "docs" / "DATASETS.md").read_text(encoding="utf-8")
    assert "`127.0.0.1`" in report and "qo'lda yuklash kerak" in report


def test_fetch_md5_mismatch_deletes_file(tmp_path: Path, server, capsys):
    _fetch_manifest(tmp_path, server, "0" * 32)
    assert fetch_datasets.main(["--root", str(tmp_path), "--only", "remote"]) == 1
    assert "md5 mos kelmadi" in capsys.readouterr().err
    assert not (tmp_path / "data" / "raw" / "remote" / "_download" / "data.zip").exists()
    assert not (tmp_path / "data" / "raw" / "remote" / "SOURCE.json").exists()


def test_fetch_resumes_partial_download(tmp_path: Path, server):
    _fetch_manifest(tmp_path, server, hashlib.md5(server.payload).hexdigest())  # noqa: S324
    part = tmp_path / "data" / "raw" / "remote" / "_download" / "data.zip.part"
    part.parent.mkdir(parents=True)
    part.write_bytes(server.payload[: len(server.payload) // 2])
    assert fetch_datasets.main(["--root", str(tmp_path), "--only", "remote", "--resume"]) == 0
    assert (part.parent / "data.zip").read_bytes() == server.payload
    # second --resume run skips the finished dataset
    assert fetch_datasets.main(["--root", str(tmp_path), "--only", "remote", "--resume"]) == 0


def test_dry_run_and_list_touch_nothing(tmp_path: Path, server, capsys):
    _fetch_manifest(tmp_path, server, "a" * 32)
    assert fetch_datasets.main(["--root", str(tmp_path), "--list"]) == 0
    assert fetch_datasets.main(["--root", str(tmp_path), "--tier", "B", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "remote" in out and "offline" in out and "reja:" in out
    assert not (tmp_path / "data").exists()


def test_zip_slip_is_rejected(tmp_path: Path):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("../evil.txt", "x")
    with pytest.raises(fetch_datasets.FetchError, match="xavfli"):
        fetch_datasets.safe_extract(bad, tmp_path / "out")


def test_over_long_names_are_shortened(tmp_path: Path):
    """PlantDoc ships web-scraped names longer than the Windows path limit."""
    archive = tmp_path / "long.zip"
    long_name = "ds/scab/" + "very-long-scraped-name-" * 15 + "leaf.jpg"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr(long_name, b"jpeg")
        z.writestr("ds/scab/short.jpg", b"jpeg")
        z.writestr("ds/scab/IMG_1629.JPG?1507122477.jpg", b"jpeg")
    out = tmp_path / "out"
    assert fetch_datasets.safe_extract(archive, out) == 2
    files = sorted(p for p in out.rglob("*.jpg"))
    assert len(files) == 3 and all(len(str(p)) <= fetch_datasets.MAX_PATH for p in files)
    assert all(p.parent.name == "scab" for p in files)  # class folder kept
    assert (out / "ds" / "scab" / "IMG_1629.JPG_1507122477.jpg").exists()
    renamed = json.loads((out / "_renamed.json").read_text(encoding="utf-8"))
    assert sorted(renamed.values()) == sorted([long_name, "ds/scab/IMG_1629.JPG?1507122477.jpg"])


def test_files_saved_with_bom_are_read(root: Path):
    """Excel (taxonomy.csv) and Notepad (LICENSE_REVIEW.md) often save UTF-8 with a BOM."""
    bom = "\ufeff".encode()
    tax = root / "taxonomy.csv"
    tax.write_bytes(bom + tax.read_bytes())
    review = root / "docs" / "LICENSE_REVIEW.md"
    table = "| dataset_id | qaror | kim | sana | asos |\n|---|---|---|---|---|\n| data-b | approved | Odiljon | 2026-12-02 | xat |\n"
    review.write_bytes(bom + table.encode())
    assert ("lab-a", "apple_scab") in dslib.load_taxonomy(dslib.Paths(root))
    assert dslib.read_reviews(dslib.Paths(root))["data-b"]["decision"] == "approved"


def test_dropped_connection_is_retried(tmp_path: Path, server, monkeypatch):
    """A stream that breaks mid-download (GitHub archives do this) is resumed automatically."""
    real_request = fetch_datasets._request
    calls = []

    class Broken:
        status = 200
        headers: dict = {}

        def __init__(self, resp):
            self.resp = resp

        def read(self, n):
            data = self.resp.read(100)
            if not data:
                raise fetch_datasets.http.client.IncompleteRead(b"")
            return data if len(calls) > 1 else (_ for _ in ()).throw(ConnectionResetError())

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.resp.close()

    def flaky(url, headers=None):
        calls.append(url)
        resp = real_request(url, headers)
        return Broken(resp) if len(calls) == 1 else resp

    monkeypatch.setattr(fetch_datasets, "_request", flaky)
    monkeypatch.setattr(fetch_datasets, "BACKOFF", 0)
    monkeypatch.setattr(fetch_datasets, "SEGMENTS", 1)
    dest = tmp_path / "d" / "data.zip"
    fetch_datasets.download(f"{server.url}/data.zip", dest)
    assert dest.read_bytes() == server.payload and len(calls) == 2



@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_git_dataset_sparse_checkout_and_commit_pin(tmp_path: Path):
    import subprocess

    src = tmp_path / "src"
    for i in range(3):
        make_img(src / "raw" / "color" / "scab" / f"{i}.jpg", 800 + i)
    make_img(src / "raw" / "segmented" / "scab" / "0.jpg", 850)

    def git(*a, cwd=src):
        return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    git("-c", "user.email=t@t", "-c", "user.name=t", "add", ".")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "data")
    head = git("rev-parse", "HEAD")
    root = tmp_path / "ml"
    root.mkdir()

    def manifest(commit: str) -> None:
        (root / "datasets.yaml").write_text(
            f"datasets:\n  - id: gitds\n    tier: A\n    type: git\n    git_url: {src.as_uri()}\n"
            f"    commit: \"{commit}\"\n    sparse: [raw/color]\n", encoding="utf-8")

    manifest(head)
    assert fetch_datasets.main(["--root", str(root)]) == 0
    repo = root / "data" / "raw" / "gitds" / "repo"
    assert len(list((repo / "raw" / "color" / "scab").glob("*.jpg"))) == 3
    assert not (repo / "raw" / "segmented").exists()  # sparse: processed variants are not taken
    src_json = json.loads((root / "data" / "raw" / "gitds" / "SOURCE.json").read_text(encoding="utf-8"))
    assert src_json["commit"] == head and src_json["commit_verified"] is True
    # images inside .git are never scanned as data
    ds = dslib.load_manifest(dslib.Paths(root))[0]
    imgs, _ = dslib.scan_dataset(root / "data" / "raw" / "gitds", ds)
    assert len(imgs) == 3

    shutil.rmtree(repo, onerror=lambda f, p, e: (Path(p).chmod(0o700), f(p)))
    manifest("0" * 40)  # pinned commit that does not exist -> error, not silently another version
    assert fetch_datasets.main(["--root", str(root)]) == 1


def test_mendeley_api_licence_sha256_and_no_augmented_archive(tmp_path: Path, monkeypatch, capsys):
    original = _zip_with_images()
    routes: dict[str, bytes] = {"/files/orig": original}
    srv = _Server(routes)  # the handler reads this dict, so routes can be added after the port is known
    try:
        meta = {
            "id": "abc123", "name": "Field dataset", "version": 2,
            "data_licence": {"short_name": "CC BY 4.0", "url": "http://creativecommons.org/licenses/by/4.0"},
            "files": [
                {"filename": "Original Image.zip", "content_details": {
                    "sha256_hash": hashlib.sha256(original).hexdigest(), "download_url": f"{srv.url}/files/orig"}},
                {"filename": "Augmented Image.zip", "content_details": {
                    "sha256_hash": "0" * 64, "download_url": f"{srv.url}/files/aug"}},
            ],
        }
        routes["/api/datasets/abc123"] = json.dumps(meta).encode()
        monkeypatch.setattr(fetch_datasets, "MENDELEY_API", srv.url + "/api")

        def manifest(license_: str, version: int) -> None:
            (tmp_path / "datasets.yaml").write_text(
                f"datasets:\n  - {{id: field-m, tier: A, license: '{license_}', commercial_use: yes, type: mendeley,"
                f" mendeley_id: abc123, mendeley_version: {version}}}\n", encoding="utf-8")

        manifest("CC-BY-4.0", 2)
        assert fetch_datasets.main(["--root", str(tmp_path), "--delete-archives"]) == 0
        out = capsys.readouterr().out
        assert "Augmented Image.zip" in out and "4-qoida" in out
        raw = tmp_path / "data" / "raw" / "field-m"
        assert len(list(raw.rglob("*.jpg"))) == 3
        assert not (raw / "_download" / "Original Image.zip").exists()  # deleted after extraction
        src = json.loads((raw / "SOURCE.json").read_text(encoding="utf-8"))
        assert src["license_from_source"] == "CC BY 4.0" and src["files"][0]["verified"] == ["sha256"]
        snap = json.loads((raw / "LICENSE_SNAPSHOT.json").read_text(encoding="utf-8"))
        assert snap["data_licence"]["short_name"] == "CC BY 4.0"

        shutil.rmtree(raw)
        manifest("CC-BY-NC-4.0", 2)  # the manifest must match what the source says
        assert fetch_datasets.main(["--root", str(tmp_path)]) == 0  # Mendeley failures become manual + reported
        state = dslib.read_state(dslib.Paths(tmp_path), "fetch")["field-m"]
        assert state["status"] == "manual" and "litsenziya mos emas" in state["detail"]
        manifest("CC-BY-4.0", 1)
        fetch_datasets.main(["--root", str(tmp_path)])
        assert "versiya 2" in dslib.read_state(dslib.Paths(tmp_path), "fetch")["field-m"]["detail"]
    finally:
        srv.close()


def test_augmented_names():
    assert dslib.augmented_name("Augmented Images") and dslib.augmented_name("Cotton-Original-Augmented.zip")
    assert not dslib.augmented_name("Plant_leave_diseases_dataset_without_augmentation")
    assert not dslib.augmented_name("Original Image.zip")
    assert dslib.is_augmented("Augmented Image/scab/1.jpg")
    assert not dslib.is_augmented("Plant_leave_diseases_dataset_without_augmentation/Apple___scab/1.jpg")


def test_label_from_folder_level(tmp_path: Path):
    ds = dslib.parse_dataset({"id": "sev", "tier": "A", "type": "manual", "labels": {"source": "folder", "level": 1}})
    root = tmp_path / "sev"
    make_img(root / "Original" / "bacterial blight" / "mild" / "a.jpg", 1)
    make_img(root / "Original" / "healthy" / "b.jpg", 2)
    imgs, stats = dslib.scan_dataset(root, ds)
    assert sorted(c for _, c in imgs) == ["bacterial blight", "healthy"] and stats["unlabeled"] == 0


def test_same_file_name_in_different_class_folders_is_not_one_photo():
    a = dslib.group_key("sev", Path("x/bacterial blight/mild/1.jpg"), "Original/bacterial blight/mild")
    b = dslib.group_key("sev", Path("x/curl virus/mild/1.jpg"), "Original/curl virus/mild")
    assert a != b
    flip = dslib.group_key("f", Path("scab/leaf0_flipLR.jpg"), "train/scab")
    assert flip == dslib.group_key("f", Path("scab/leaf0.jpg"), "train/scab")


def test_numbered_series_are_separate_photos_but_real_copies_are_not(tmp_path: Path):
    folder = tmp_path / "Bacterial Blight"
    for name in ("Bacterial Blight (1).jpg", "Bacterial Blight (2).jpg", "leaf.jpg", "leaf (2).jpg"):
        make_img(folder / name, hash(name) % 1000)
    cache: dict = {}
    key = lambda n: dslib.group_key("c", folder / n, "Bacterial Blight", dslib.copy_stems(folder, cache))  # noqa: E731
    assert key("Bacterial Blight (1).jpg") != key("Bacterial Blight (2).jpg")
    assert key("leaf (2).jpg") == key("leaf.jpg")


def test_one_cross_label_duplicate_does_not_drop_whole_classes(root: Path):
    # field-a: copy one 'healthy' photo into 'scab' -> only that pair is a conflict
    raw = root / "data" / "raw" / "field-a" / "train"
    shutil.copy(raw / "healthy" / "ok3.jpg", raw / "scab" / "ok3-misfiled.jpg")
    assert run_build(root) == 0
    stats = dslib.read_state(dslib.Paths(root), "pool")
    assert stats["removed_label_conflicts"] == 2
    rows = pool_rows(root)
    field_labels = {r["disease_id"] for r in rows if r["dataset_id"] == "field-a"}
    assert field_labels == {"apple-scab", "apple-healthy"}


def test_connection_closed_early_is_not_treated_as_finished(tmp_path: Path, server, monkeypatch):
    """http.client silently returns b'' when the server closes early: the size must be checked."""
    real_request = fetch_datasets._request
    calls = []

    class Short:
        status = 200

        def __init__(self, resp):
            self.resp, self.headers, self.sent = resp, resp.headers, 0

        def read(self, n):
            if self.sent >= 500:  # pretend the server hung up after 500 bytes
                return b""
            data = self.resp.read(min(n, 500 - self.sent))
            self.sent += len(data)
            return data

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.resp.close()

    def first_short(url, headers=None):
        calls.append(headers)
        resp = real_request(url, headers)
        return Short(resp) if len(calls) == 1 else resp

    monkeypatch.setattr(fetch_datasets, "_request", first_short)
    monkeypatch.setattr(fetch_datasets, "BACKOFF", 0)
    monkeypatch.setattr(fetch_datasets, "SEGMENTS", 1)  # single-stream path
    dest = tmp_path / "d" / "data.zip"
    fetch_datasets.download(f"{server.url}/data.zip", dest)
    assert dest.read_bytes() == server.payload
    assert calls[1] == {"Range": "bytes=500-"}  # resumed from where the stream stopped


def test_segmented_parallel_download_resumes_from_single_stream_part(tmp_path: Path, monkeypatch):
    payload = bytes(range(256)) * 4000  # ~1 MB
    srv = _Server({"/big.bin": payload})
    try:
        monkeypatch.setattr(fetch_datasets, "SEGMENT_MIN", 1000)
        monkeypatch.setattr(fetch_datasets, "SEGMENTS", 4)
        dest = tmp_path / "d" / "big.bin"
        dest.parent.mkdir()
        dest.with_name("big.bin.part").write_bytes(payload[:123_457])  # left by an older single-stream run
        fetch_datasets.download(f"{srv.url}/big.bin", dest)
        assert dest.read_bytes() == payload
        assert not dest.with_name("big.bin.segments").exists()
    finally:
        srv.close()


def test_same_structure_different_colour_is_not_a_duplicate():
    """Healthy vs rusted leaf on a black background: same dHash, different picture."""
    import numpy as np

    base = np.zeros((128, 64, 3), np.uint8)
    base[:, 24:40] = (40, 140, 40)  # green leaf
    rust = base.copy()
    rust[30:90, 28:36] = (200, 110, 30)  # orange pustules
    a, b = Image.fromarray(base), Image.fromarray(rust)
    from common import dhash, hamming

    assert hamming(dhash(a), dhash(b)) <= 3  # dHash alone would call them duplicates
    assert not dslib.same_image(dslib.thumb(a), dslib.thumb(b))
    # a photo-like (smooth) picture and its resized, re-compressed copy are the same picture
    photo = Image.fromarray(np.random.default_rng(3).integers(0, 255, (8, 6, 3)).astype(np.uint8)).resize(
        (600, 800), Image.Resampling.BICUBIC)
    buf = io.BytesIO()
    photo.resize((300, 400)).save(buf, "JPEG", quality=60)
    assert dslib.same_image(dslib.thumb(photo), dslib.thumb(Image.open(buf)))

