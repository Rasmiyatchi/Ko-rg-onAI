"""Download datasets listed in ml/datasets.yaml into ml/data/raw/<id>/ (KORGON_DATASETS_TZ section 2).

    python ml/scripts/fetch_datasets.py --list
    python ml/scripts/fetch_datasets.py --tier A [--dry-run] [--resume]
    python ml/scripts/fetch_datasets.py --only plantdoc,plantvillage
    python ml/scripts/fetch_datasets.py --license-only        # only snapshot licence pages (read before downloading GBs)

* type url      -> resumable HTTP download, md5/sha256 checked against the manifest (mismatch: file deleted, error)
* type hf       -> Hugging Face dataset repo via the public HTTP API (HF_TOKEN from .env for gated repos)
* type kaggle   -> Kaggle API with KAGGLE_USERNAME / KAGGLE_KEY from .env, else the HF mirror, else manual
* type mendeley -> tries the public "Download All" zip, else manual instructions
* fetch: manual -> never downloads; prints exactly where to download and where to put the files
Blocked domains do not stop the run: they are recorded in ml/docs/DATASETS.md and printed at the end.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dslib import (  # noqa: E402
    Dataset,
    ManifestError,
    Paths,
    augmented_name,
    load_manifest,
    now_iso,
    read_state,
    select,
    utf8_stdio,
    write_report,
    write_state,
)

UA = "korgon-dataset-fetch/1.0"
CHUNK = 1 << 20
TIMEOUT = 60
HF = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")


class Blocked(Exception):
    """Host unreachable. transient=True (reset / timeout / 429) is worth retrying; refused / DNS / 403 is not."""

    def __init__(self, domain: str, reason: str, transient: bool = True):
        super().__init__(f"{domain}: {reason}")
        self.domain, self.reason, self.transient = domain, reason, transient


class FetchError(Exception):
    pass


def load_env(paths: Paths) -> None:
    """KAGGLE_USERNAME / KAGGLE_KEY / HF_TOKEN from the repository .env (process env wins)."""
    env = paths.root.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            if k.strip() in ("KAGGLE_USERNAME", "KAGGLE_KEY", "HF_TOKEN") and v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def domain_of(url: str) -> str:
    return urllib.parse.urlparse(url).hostname or url


def _request(url: str, headers: dict | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    try:
        return urllib.request.urlopen(req, timeout=TIMEOUT)  # noqa: S310 - URLs come from the reviewed manifest
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403, 407, 429, 451):
            raise Blocked(domain_of(url), f"HTTP {exc.code}", transient=exc.code == 429) from None
        raise FetchError(f"HTTP {exc.code} {url}") from None
    except (TimeoutError, urllib.error.URLError, ConnectionError, OSError) as exc:
        reason = getattr(exc, "reason", exc)
        permanent = isinstance(reason, ConnectionRefusedError)
        raise Blocked(domain_of(url), f"ulanib bo'lmadi ({reason})", transient=not permanent) from None


def file_hashes(path: Path) -> tuple[str, str]:
    md5, sha = hashlib.md5(), hashlib.sha256()  # noqa: S324 - md5 is what dataset pages publish
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK), b""):
            md5.update(chunk)
            sha.update(chunk)
    return md5.hexdigest(), sha.hexdigest()


RETRIES = 8
BACKOFF = 5.0  # seconds; grows with each attempt (tests set it to 0)


def expected_total(resp, start: int) -> int | None:
    """Full file size from Content-Range (206) or start + Content-Length (200); None when unknown (chunked)."""
    cr = resp.headers.get("Content-Range") if getattr(resp, "headers", None) else None
    if cr and "/" in cr and cr.rsplit("/", 1)[1].strip().isdigit():
        return int(cr.rsplit("/", 1)[1])
    cl = resp.headers.get("Content-Length") if getattr(resp, "headers", None) else None
    return start + int(cl) if cl and str(cl).isdigit() else None


def download_single(url: str, dest: Path, headers: dict | None = None, resume: bool = True) -> Path:
    """Resumable download: an interrupted <name>.part continues with an HTTP Range request.
    Dropped connections (while connecting or mid-stream) and 5xx answers are retried with a growing pause;
    only a host that keeps refusing after RETRIES attempts is reported as blocked."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    attempt, started = 1, False  # attempt = consecutive failures WITHOUT new bytes; progress resets it
    while attempt <= RETRIES:
        have = part.stat().st_size if (resume or started) and part.exists() else 0
        started = True
        hdrs = dict(headers or {})
        if have:
            hdrs["Range"] = f"bytes={have}-"
        done = have
        try:
            resp = _request(url, hdrs)
            mode = "ab" if have and getattr(resp, "status", 200) == 206 else "wb"  # server ignored Range -> restart
            done = have if mode == "ab" else 0
            total = expected_total(resp, done)
            with resp, open(part, mode) as out:
                while True:
                    chunk = resp.read(CHUNK)
                    if not chunk:
                        break
                    out.write(chunk)
                    done += len(chunk)
                    if done % (100 * CHUNK) < CHUNK:
                        print(f"    {done / 2**20:.0f} MB")
            if total is not None and done < total:
                # http.client returns b"" (no error) when the server closes the connection early
                raise http.client.IncompleteRead(b"", total - done)
        except (Blocked, FetchError, http.client.IncompleteRead, OSError) as exc:  # OSError: Connection/Timeout
            permanent = isinstance(exc, FetchError) and not str(exc).startswith("HTTP 5")
            if permanent or (isinstance(exc, Blocked) and not exc.transient and attempt >= 2):
                raise
            if attempt == RETRIES and not done > have:
                if isinstance(exc, Blocked):
                    raise
                raise FetchError(f"ulanish {RETRIES} marta uzildi ({type(exc).__name__}); --resume bilan qayta "
                                 f"ishga tushiring: {url}") from None
            progressed = done > have
            attempt = 1 if progressed else attempt + 1
            pause = BACKOFF if progressed else min(120.0, BACKOFF * attempt)
            print(f"    ulanish uzildi ({type(exc).__name__}), {done / 2**20:.0f} MB saqlandi — {pause:.0f} s dan keyin "
                  f"davom etamiz{'' if progressed else f' (natijasiz urinish {attempt}/{RETRIES})'}")
            time.sleep(pause)
            continue
        part.replace(dest)
        return dest
    raise FetchError(f"yuklab bo'lmadi: {url}")


SEGMENTS = 8  # parallel connections per large file (Mendeley/S3 gives ~150 KB/s per connection, ~2.5 MB/s with 8)
SEGMENT_MIN = 32 * 2**20  # smaller files are downloaded in one stream


def _probe_total(url: str, headers: dict | None) -> int | None:
    """Total size if the server honours byte ranges, else None."""
    try:
        resp = _request(url, {**(headers or {}), "Range": "bytes=0-0"})
    except (Blocked, FetchError):
        return None
    with resp:
        if getattr(resp, "status", 200) != 206:
            return None
        cr = resp.headers.get("Content-Range") or ""
        return int(cr.rsplit("/", 1)[1]) if "/" in cr and cr.rsplit("/", 1)[1].strip().isdigit() else None


def _fetch_segment(url: str, headers: dict | None, seg: Path, start: int, end: int, progress: list, lock) -> None:
    """Bytes start..end (inclusive) into seg; resumes from seg's size; progress-aware retries like download_single."""
    need = end - start + 1
    attempt = 1
    while attempt <= RETRIES:
        have = seg.stat().st_size if seg.exists() else 0
        if have >= need:
            return
        got = 0
        try:
            resp = _request(url, {**(headers or {}), "Range": f"bytes={start + have}-{end}"})
            if getattr(resp, "status", 200) != 206:
                raise FetchError(f"server Range'ni qo'llamadi: {url}")
            with resp, open(seg, "ab") as out:
                while True:
                    chunk = resp.read(min(CHUNK, need - have - got))
                    if not chunk:
                        break
                    out.write(chunk)
                    got += len(chunk)
                    with lock:
                        progress[0] += len(chunk)
                    if have + got >= need:
                        break
            if have + got < need:
                raise http.client.IncompleteRead(b"", need - have - got)
            return
        except (Blocked, FetchError, http.client.IncompleteRead, OSError) as exc:
            if isinstance(exc, FetchError) and not str(exc).startswith("HTTP 5"):
                raise
            attempt = 1 if got else attempt + 1
            if attempt > RETRIES:
                raise FetchError(f"segment {start}-{end}: ulanish {RETRIES} marta natijasiz uzildi ({type(exc).__name__})") from None
            time.sleep(BACKOFF if got else min(120.0, BACKOFF * attempt))


def download(url: str, dest: Path, headers: dict | None = None, resume: bool = True) -> Path:
    """Large files with byte-range support are fetched over SEGMENTS parallel connections (each resumable);
    otherwise a single resumable stream. An existing single-stream .part is kept as the first segment."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    dest.parent.mkdir(parents=True, exist_ok=True)
    total = _probe_total(url, headers) if SEGMENTS > 1 else None
    if not total or total < SEGMENT_MIN:
        return download_single(url, dest, headers, resume)
    part = dest.with_name(dest.name + ".part")
    seg_dir = dest.with_name(dest.name + ".segments")
    if not resume:
        part.unlink(missing_ok=True)
        if seg_dir.exists():
            shutil.rmtree(seg_dir)
    seg_dir.mkdir(exist_ok=True)
    plan_file = seg_dir / "plan.json"
    if plan_file.exists() and json.loads(plan_file.read_text(encoding="utf-8")).get("total") == total:
        plan = json.loads(plan_file.read_text(encoding="utf-8"))["segments"]
    else:
        for old in seg_dir.glob("seg*"):
            old.unlink()
        first = min(part.stat().st_size, total) if part.exists() else 0
        plan = []
        if first:
            part.replace(seg_dir / "seg000")  # bytes already downloaded by a single stream
            plan.append([0, first - 1])
        rest = total - first
        if rest:
            size = -(-rest // SEGMENTS)
            plan += [[a, min(a + size, total) - 1] for a in range(first, total, size)]
        plan_file.write_text(json.dumps({"total": total, "segments": plan}), encoding="utf-8")
    segs = [seg_dir / f"seg{i:03d}" for i in range(len(plan))]
    done0 = sum(sg.stat().st_size for sg in segs if sg.exists())
    progress, lock = [done0], threading.Lock()
    print(f"    {len(plan)} ta parallel qism, {total / 2**20:.0f} MB (bor: {done0 / 2**20:.0f} MB)")
    stop = threading.Event()

    def report():
        last = -1
        while not stop.wait(15):
            mb = progress[0] // (100 * 2**20)
            if mb != last:
                last = mb
                print(f"    {progress[0] / 2**20:.0f} / {total / 2**20:.0f} MB")

    reporter = threading.Thread(target=report, daemon=True)
    reporter.start()
    try:
        with ThreadPoolExecutor(max_workers=SEGMENTS) as pool:
            futures = [pool.submit(_fetch_segment, url, headers, sg, a, b, progress, lock) for sg, (a, b) in zip(segs, plan, strict=True)]
            for f in futures:
                f.result()
    finally:
        stop.set()
    tmp = dest.with_name(dest.name + ".joining")
    with open(tmp, "wb") as out:
        for sg in segs:
            with open(sg, "rb") as src:
                shutil.copyfileobj(src, out, CHUNK)
    if tmp.stat().st_size != total:
        tmp.unlink()
        raise FetchError(f"qismlar birlashtirilganda hajm mos kelmadi: {dest.name}")
    tmp.replace(dest)
    shutil.rmtree(seg_dir)
    return dest


def check_hashes(path: Path, expected: dict) -> dict:
    md5, sha = file_hashes(path)
    info = {"name": path.name, "size": path.stat().st_size, "md5": md5, "sha256": sha}
    for algo, got in (("md5", md5), ("sha256", sha)):
        want = (expected.get(algo) or "").lower()
        if want and want != got:
            path.unlink(missing_ok=True)
            raise FetchError(f"{algo} mos kelmadi: {path.name} (manifest {want}, yuklangan {got}) — fayl o'chirildi")
    info["verified"] = [a for a in ("md5", "sha256") if expected.get(a)]
    return info


MAX_PATH = 240  # Windows: classic 260-character path limit (PlantDoc has very long web-scraped file names)


BAD_CHARS = re.compile(r'[<>:"|?*\x00-\x1f]')


def _clean(part: str) -> str:
    """Characters Windows does not allow in file names (PlantDoc: 'IMG_1629.JPG?1507122477.jpg')."""
    cleaned = BAD_CHARS.sub("_", part).rstrip(" .")
    return cleaned or "_"


def _target_for(target: Path, name: str) -> Path:
    p = (target / name).resolve()
    if p != target and target not in p.parents:
        raise FetchError(f"arxivda xavfli yo'l: {name}")
    p = target.joinpath(*(_clean(x) for x in p.relative_to(target).parts)) if p != target else p
    if len(str(p)) > MAX_PATH:
        stem, ext = os.path.splitext(p.name)
        room = max(8, MAX_PATH - len(str(p.parent)) - len(ext) - 12)
        p = p.with_name(f"{stem[:room]}-{hashlib.sha1(name.encode()).hexdigest()[:10]}{ext}")
    return p


def safe_extract(archive: Path, target: Path) -> int:
    """Extract zip / tar without letting entries escape the dataset folder; over-long names are shortened.
    Returns how many names were shortened (the originals are listed in _renamed.json)."""
    target = target.resolve()
    renamed: dict[str, str] = {}

    def write(name: str, src) -> None:
        dst = _target_for(target, name)
        if dst.relative_to(target).as_posix() != name.strip("/"):
            renamed[dst.relative_to(target).as_posix()] = name
        dst.parent.mkdir(parents=True, exist_ok=True)
        with open(dst, "wb") as out:
            shutil.copyfileobj(src, out)

    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as z:
                for m in z.infolist():
                    _target_for(target, m.filename)  # validate every entry before writing anything
                for m in z.infolist():
                    if not m.is_dir():
                        with z.open(m) as src:
                            write(m.filename, src)
        elif tarfile.is_tarfile(archive):
            with tarfile.open(archive) as t:
                members = t.getmembers()
                for m in members:
                    _target_for(target, m.name)
                    if m.issym() or m.islnk():
                        raise FetchError(f"arxivda havola (link) bor: {m.name}")
                for m in members:
                    if m.isfile():
                        write(m.name, t.extractfile(m))
    except OSError as exc:
        raise FetchError(f"arxivni ochib bo'lmadi ({archive.name}): {exc}") from None
    if renamed:
        (target / "_renamed.json").write_text(json.dumps(renamed, indent=2, ensure_ascii=False), encoding="utf-8")
    return len(renamed)


def snapshot_license(ds: Dataset, out_dir: Path) -> dict:
    url = ds.license_url or ds.page
    if not url:
        return {"license_snapshot": None, "license_snapshot_note": "manifestda license_url / page yo'q"}
    try:
        resp = _request(url, {"Accept": "text/html,application/json,text/plain"})
    except FetchError as exc:
        if "HTTP 404" not in str(exc):
            raise
        return {"license_snapshot": None, "license_snapshot_url": url, "license_snapshot_at": now_iso(),
                "license_snapshot_note": "404 — litsenziya sahifasi/fayli topilmadi (repoda LICENSE yo'q bo'lishi mumkin)"}
    with resp:
        body = resp.read(5 * 2**20)
        ctype = resp.headers.get("Content-Type", "")
    ext = ".json" if "json" in ctype else ".html" if "html" in ctype else ".txt"
    out_dir.mkdir(parents=True, exist_ok=True)
    name = f"LICENSE_SNAPSHOT{ext}"
    (out_dir / name).write_bytes(body)
    return {"license_snapshot": name, "license_snapshot_url": url, "license_snapshot_sha256": hashlib.sha256(body).hexdigest(),
            "license_snapshot_at": now_iso()}


def manual_instructions(ds: Dataset, paths: Paths, why: str = "") -> str:
    target = paths.raw / ds.id
    where = ds.page or (ds.files[0]["url"] if ds.files else "(manifestda page yo'q)")
    lines = [f"  [{ds.id}] QO'LDA YUKLASH{f' ({why})' if why else ''}:",
             f"    1. Sahifani oching: {where}",
             "    2. Litsenziyani o'qing; 'Download' / 'Download All' tugmasini bosing.",
             f"    3. Arxivni oching va ichidagilarni shu papkaga qo'ying: {target}",
             "       (augmentatsiyalangan papkalarni qo'ymang — faqat original/raw rasmlar)",
             f"    4. Tekshiring: python ml/scripts/verify_datasets.py --only {ds.id}"]
    if ds.type == "kaggle" and ds.kaggle_competition:
        lines.insert(2, f"       Kaggle musobaqasi: avval qoidalarni qabul qiling (Rules): {ds.page or ''}")
    return "\n".join(lines)


# ------------------------------------------------------------------ per-type fetchers
ARCHIVE_TOOLS = ("7z", "unrar", "bsdtar")


def extract_with_tool(archive: Path, target: Path) -> None:
    """.rar / .7z: Python cannot open them; use 7-Zip, unrar or bsdtar (Windows 10+ ships bsdtar as tar.exe)."""
    target.mkdir(parents=True, exist_ok=True)
    win_tar = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "tar.exe"
    candidates = [(shutil.which(t), t) for t in ARCHIVE_TOOLS] + [(str(win_tar) if win_tar.exists() else None, "bsdtar")]
    for exe, kind in candidates:
        if not exe:
            continue
        cmd = {"7z": [exe, "x", "-y", f"-o{target}", str(archive)],
               "unrar": [exe, "x", "-o+", str(archive), str(target) + os.sep],
               "bsdtar": [exe, "-xf", str(archive), "-C", str(target)]}[kind]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")  # noqa: S603
        if res.returncode == 0:
            return
        raise FetchError(f"{archive.name} ochilmadi ({kind}): {(res.stderr or res.stdout).strip()[-300:]}")
    raise FetchError(f"{archive.name}: .rar/.7z uchun 7-Zip, unrar yoki bsdtar kerak")


def fetch_files(ds: Dataset, paths: Paths, resume: bool, headers: dict | None = None,
                delete_archives: bool = False) -> list[dict]:
    out = []
    dl_dir = paths.raw / ds.id / "_download"
    for f in ds.files:
        name = f.get("name") or Path(urllib.parse.urlparse(f["url"]).path).name or "download.bin"
        dest = dl_dir / name
        if resume and dest.exists():
            print(f"    bor: {name} (md5 qayta tekshiriladi)")
        else:
            print(f"    yuklanmoqda: {f['url']}")
            download(f["url"], dest, headers, resume)
        try:
            info = check_hashes(dest, f)
        except FetchError as exc:  # check_hashes already deleted the file
            print(f"    {exc}\n    noldan qayta yuklanmoqda (uzilib-davom etgan yuklash buzilgan bo'lishi mumkin)")
            download(f["url"], dest, headers, resume=False)
            info = check_hashes(dest, f)
        if not info["verified"]:
            print(f"    ⚠ {name}: manifestda md5/sha256 yo'q — hisoblangan md5={info['md5']} (datasets.yaml ga qo'shing)")
        if dest.suffix.lower() == ".zip" and not zipfile.is_zipfile(dest):
            dest.unlink()  # a truncated archive must never be marked as downloaded
            raise FetchError(f"{name}: arxiv chala yoki buzilgan (zip ochilmaydi) — qayta yuklang")
        extracted = False
        if ds.extract and (zipfile.is_zipfile(dest) or tarfile.is_tarfile(dest)):
            print(f"    ochilmoqda: {name}")
            short = safe_extract(dest, paths.raw / ds.id)
            extracted = True
            if short:
                print(f"    {short} ta juda uzun fayl nomi qisqartirildi (_renamed.json)")
        elif ds.extract and dest.suffix.lower() in (".rar", ".7z"):
            print(f"    ochilmoqda: {name}")
            extract_with_tool(dest, paths.raw / ds.id)
            extracted = True
        if extracted and delete_archives:
            dest.unlink()  # hashes stay in SOURCE.json; --resume skips finished datasets
        out.append(info | {"url": f["url"], "extracted": extracted})
    return out


def fetch_hf(ds: Dataset, paths: Paths, resume: bool, repo: str | None = None) -> list[dict]:
    repo = repo or ds.repo
    token = os.environ.get("HF_TOKEN")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    rev = urllib.parse.quote(ds.revision, safe="")
    url = f"{HF}/api/datasets/{repo}/tree/{rev}?recursive=true&expand=false"
    entries = []
    while url:
        resp = _request(url, headers)
        with resp:
            entries += json.loads(resp.read().decode("utf-8"))
            link = resp.headers.get("Link", "")
        url = next((p.split(";")[0].strip(" <>") for p in link.split(",") if 'rel="next"' in p), None)
    files = [e for e in entries if e.get("type") == "file"]
    if ds.allow_patterns:
        import fnmatch

        files = [e for e in files if any(fnmatch.fnmatch(e["path"], p) for p in ds.allow_patterns)]
    out = []
    for e in files:
        dest = paths.raw / ds.id / e["path"]
        expected = {"sha256": (e.get("lfs") or {}).get("oid")}
        if resume and dest.exists() and dest.stat().st_size == e.get("size"):
            out.append({"name": e["path"], "size": e.get("size"), "skipped": True})
            continue
        print(f"    yuklanmoqda: {e['path']}")
        download(f"{HF}/datasets/{repo}/resolve/{rev}/{urllib.parse.quote(e['path'])}", dest, headers, resume)
        out.append(check_hashes(dest, expected) | {"path": e["path"]})
    if not files:
        raise FetchError(f"HF repo bo'sh yoki allow_patterns hech narsaga mos kelmadi: {repo}")
    return out


def _git(args: list[str], cwd: Path | None = None) -> str:
    git = shutil.which("git")
    if not git:
        raise FetchError("git topilmadi — o'rnating yoki type: url ishlating")
    res = subprocess.run([git, "-c", "core.longpaths=true", *args], cwd=cwd, capture_output=True, text=True,  # noqa: S603
                         encoding="utf-8", errors="replace")
    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip().splitlines()[-1:] or [""]
        msg = err[0]
        if any(k in msg.lower() for k in ("could not resolve host", "failed to connect", "timed out", "403", "connection")):
            raise Blocked(domain_of(args[-2] if args[0] == "clone" else "git"), msg)
        raise FetchError(f"git {args[0]}: {msg}")
    return res.stdout.strip()


def fetch_git(ds: Dataset, paths: Paths) -> dict:
    """Shallow clone (one pack, more robust than GitHub's on-the-fly zip for multi-GB repos) + sparse checkout.
    Re-running continues an interrupted checkout. The commit hash is recorded (and checked when pinned)."""
    repo = paths.raw / ds.id / "repo"
    if not (repo / ".git").exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        print(f"    git clone --depth 1 {ds.git_url}")
        _git(["clone", "--depth", "1", "--no-checkout", *(["--sparse"] if ds.sparse else []), ds.git_url, str(repo)])
    if ds.commit:
        head = _git(["rev-parse", "HEAD"], repo)
        if head != ds.commit:
            _git(["fetch", "--depth", "1", "origin", ds.commit], repo)
    if ds.sparse:
        _git(["sparse-checkout", "set", *ds.sparse], repo)
    print("    checkout ...")
    _git(["checkout", "--force", ds.commit or "HEAD"], repo)
    head = _git(["rev-parse", "HEAD"], repo)
    if ds.commit and head != ds.commit:
        raise FetchError(f"commit mos kelmadi: manifest {ds.commit}, olingan {head}")
    if not ds.commit:
        print(f"    ⚠ manifestda commit yo'q — olingan commit={head} (datasets.yaml ga qo'shing)")
    return {"git_url": ds.git_url, "commit": head, "commit_verified": bool(ds.commit), "sparse": ds.sparse}


MENDELEY_API = os.environ.get("MENDELEY_API", "https://data.mendeley.com/public-api").rstrip("/")
ARCHIVE_EXT = (".zip", ".rar", ".7z", ".tar", ".gz", ".tgz")


def _norm_license(s: str) -> str:
    return "".join(ch for ch in (s or "").upper() if ch.isalnum())


def mendeley_meta(ds: Dataset) -> dict:
    resp = _request(f"{MENDELEY_API}/datasets/{ds.mendeley_id}", {"Accept": "application/json"})
    with resp:
        return json.loads(resp.read().decode("utf-8"))


def write_mendeley_snapshot(meta: dict, target: Path) -> str:
    keep = ("id", "name", "version", "doi", "data_licence", "publish_date", "contributors", "institutions")
    target.mkdir(parents=True, exist_ok=True)
    (target / "LICENSE_SNAPSHOT.json").write_text(json.dumps({k: meta.get(k) for k in keep}, indent=2, ensure_ascii=False),
                                                encoding="utf-8")
    return (meta.get("data_licence") or {}).get("short_name") or "unknown"


def fetch_mendeley(ds: Dataset, paths: Paths, args, record: dict) -> list[dict]:
    """Mendeley Data public API: the licence, the version and every file's sha256 come from the source.
    Archives named *augment* are never downloaded (rule 4); allow_patterns picks files explicitly."""
    import fnmatch

    meta = mendeley_meta(ds)
    lic = write_mendeley_snapshot(meta, paths.raw / ds.id)
    record.update(license_snapshot="LICENSE_SNAPSHOT.json", license_from_source=lic, source_version=meta.get("version"),
                  doi=(meta.get("doi") or {}).get("id"))
    if ds.mendeley_version and meta.get("version") != ds.mendeley_version:
        raise FetchError(f"Mendeley'da versiya {meta.get('version')}, manifestda {ds.mendeley_version} — datasets.yaml ni yangilang")
    if ds.license != "unknown" and _norm_license(lic) != _norm_license(ds.license):
        raise FetchError(f"litsenziya mos emas: manbada {lic!r}, manifestda {ds.license!r} — datasets.yaml ni tuzating")
    files = meta.get("files") or []
    archives = [f for f in files if f["filename"].lower().endswith(ARCHIVE_EXT)]
    augmented = [f["filename"] for f in archives if augmented_name(f["filename"])]
    if augmented:
        print(f"    augment arxivlari olinmaydi (4-qoida): {', '.join(augmented)}")
    if ds.allow_patterns:
        chosen = [f for f in files if any(fnmatch.fnmatch(f["filename"], p) for p in ds.allow_patterns)]
    else:
        chosen = [f for f in archives if f["filename"] not in augmented]
    if chosen:
        spec = [{"url": f["content_details"]["download_url"], "sha256": f["content_details"].get("sha256_hash"),
                 "name": f["filename"].replace("/", "_")} for f in chosen]
    else:  # loose image files only -> Mendeley's "Download All" archive (keeps folders; no hash is published)
        spec = [{"url": f"{MENDELEY_API}/zip/{ds.mendeley_id}/download/{meta.get('version')}", "name": f"{ds.id}.zip"}]
    return fetch_files(Dataset(**{**ds.__dict__, "files": spec}), paths, args.resume, delete_archives=args.delete_archives)


def fetch_one(ds: Dataset, paths: Paths, args) -> dict:
    target = paths.raw / ds.id
    if args.license_only and ds.type == "mendeley" and ds.mendeley_id:
        meta = mendeley_meta(ds)
        lic = write_mendeley_snapshot(meta, target)
        return {"status": "license_only", "detail": f"manbada: {lic}, v{meta.get('version')}"}
    if args.license_only:
        snap = snapshot_license(ds, target)
        target.mkdir(parents=True, exist_ok=True)
        (target / "LICENSE_SNAPSHOT.meta.json").write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"status": "license_only", "detail": snap.get("license_snapshot_note") or snap.get("license_snapshot") or ""}
    if ds.fetch == "manual" or ds.type == "manual":
        print(manual_instructions(ds, paths))
        return {"status": "manual", "detail": "fetch: manual"}
    src = target / "SOURCE.json"
    if args.resume and src.exists() and json.loads(src.read_text(encoding="utf-8")).get("status") == "downloaded":
        print(f"  [{ds.id}] oldin yuklangan (SOURCE.json) — o'tkazildi")
        return json.loads(src.read_text(encoding="utf-8"))

    record = {"id": ds.id, "name": ds.name, "tier": ds.tier, "type": ds.type, "license": ds.license,
              "license_url": ds.license_url, "commercial_use": ds.commercial_use, "page": ds.page,
              "fetched_at": now_iso(), "tool": UA}
    try:
        record |= snapshot_license(ds, target)
    except (Blocked, FetchError) as exc:
        record |= {"license_snapshot": None, "license_snapshot_note": str(exc)}

    if ds.type == "url":
        record["files"] = fetch_files(ds, paths, args.resume, delete_archives=args.delete_archives)
    elif ds.type == "git":
        record |= fetch_git(ds, paths)
    elif ds.type == "hf":
        record["files"] = fetch_hf(ds, paths, args.resume)
    elif ds.type == "kaggle":
        user, key = os.environ.get("KAGGLE_USERNAME"), os.environ.get("KAGGLE_KEY")
        if user and key:
            api = ("https://www.kaggle.com/api/v1/competitions/data/download-all/" + ds.kaggle_competition
                   if ds.kaggle_competition else f"https://www.kaggle.com/api/v1/datasets/download/{ds.kaggle}")
            auth = base64.b64encode(f"{user}:{key}".encode()).decode()
            files = ds.files or [{"url": api, "name": f"{ds.id}.zip"}]
            ds_k = Dataset(**{**ds.__dict__, "files": [{**files[0], "url": api, "name": files[0].get("name") or f"{ds.id}.zip"}]})
            record["files"] = fetch_files(ds_k, paths, args.resume, {"Authorization": f"Basic {auth}"})
        elif ds.mirror:
            print(f"  [{ds.id}] KAGGLE_USERNAME/KAGGLE_KEY yo'q — HF ko'zgusidan: {ds.mirror}")
            record["files"] = fetch_hf(ds, paths, args.resume, repo=ds.mirror)
            record["mirror"] = ds.mirror
        else:
            print(manual_instructions(ds, paths, ".env da KAGGLE_USERNAME / KAGGLE_KEY yo'q va HF ko'zgusi ko'rsatilmagan"))
            return {"status": "manual", "detail": "Kaggle kaliti yo'q"}
    elif ds.type == "mendeley":
        if not ds.mendeley_id and not ds.files:
            print(manual_instructions(ds, paths, "mendeley_id yo'q"))
            return {"status": "manual", "detail": "mendeley_id yo'q"}
        try:
            if ds.mendeley_id:
                record["files"] = fetch_mendeley(ds, paths, args, record)
            else:
                record["files"] = fetch_files(ds, paths, args.resume, delete_archives=args.delete_archives)
        except FetchError as exc:
            print(manual_instructions(ds, paths, f"avtomatik yuklab bo'lmadi: {exc}"))
            return {"status": "manual", "detail": f"Mendeley avtomatik yuklanmadi: {exc}"}
    record["status"] = "downloaded"
    target.mkdir(parents=True, exist_ok=True)
    src.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="manifestdagi datasetlarni ko'rsatish")
    ap.add_argument("--only", action="append", help="id (vergul bilan bir nechta)")
    ap.add_argument("--tier", choices=["A", "B", "C", "a", "b", "c"])
    ap.add_argument("--dry-run", action="store_true", help="tarmoqqa chiqmasdan reja")
    ap.add_argument("--resume", action="store_true", help="yuklanganlarni o'tkazish, uzilganlarni davom ettirish")
    ap.add_argument("--license-only", action="store_true", help="faqat litsenziya sahifalarining snapshoti")
    ap.add_argument("--delete-archives", action="store_true",
                    help="ochilgan arxivni o'chirish (disk tejash; xesh SOURCE.json da qoladi)")
    ap.add_argument("--root", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    utf8_stdio()
    paths = Paths(args.root) if args.root else Paths()
    load_env(paths)
    try:
        chosen = select(load_manifest(paths), args.only, args.tier)
    except ManifestError as exc:
        print(f"XATO: {exc}", file=sys.stderr)
        return 2

    if args.list:
        print(f"{'id':28} tier type/fetch       commercial  images   license")
        for d in chosen:
            print(f"{d.id:28} {d.tier:4} {d.type + '/' + d.fetch:16} {d.commercial_use:10} {str(d.images or '?'):8} {d.license}")
        return 0

    state = read_state(paths, "fetch")
    blocked: dict[str, list[str]] = {}
    failed = 0
    for ds in chosen:
        print(f"\n== {ds.id} (tier {ds.tier}, {ds.type}/{ds.fetch}, {ds.license})")
        if args.dry_run:
            what = ("qo'lda" if ds.fetch == "manual" or ds.type == "manual" else
                    ", ".join(f["url"] for f in ds.files) or ds.git_url or ds.repo or ds.kaggle or ds.kaggle_competition
                    or ds.mendeley_id)
            print(f"  reja: {what} -> {paths.raw / ds.id}")
            continue
        try:
            rec = fetch_one(ds, paths, args)
            state[ds.id] = {"status": rec.get("status"), "detail": rec.get("detail", ""), "at": now_iso()}
            print(f"  -> {rec.get('status')}")
        except Blocked as exc:
            blocked.setdefault(exc.domain, []).append(ds.id)
            state[ds.id] = {"status": "blocked", "domain": exc.domain, "detail": exc.reason, "at": now_iso()}
            print(f"  -> BLOKLANGAN: {exc}. Davom etamiz.")
            print(manual_instructions(ds, paths, f"{exc.domain} bloklangan"))
        except FetchError as exc:
            failed += 1
            state[ds.id] = {"status": "error", "detail": str(exc), "at": now_iso()}
            print(f"  -> XATO: {exc}", file=sys.stderr)
    if args.dry_run:
        return 0
    latest = read_state(paths, "fetch")  # another fetch process may have written meanwhile
    latest.update({d.id: state[d.id] for d in chosen if d.id in state})
    write_state(paths, "fetch", latest)
    write_report(paths, load_manifest(paths))
    if blocked:
        print("\nBloklangan domenlar (qo'lda yuklab bering):")
        for dom, ids in sorted(blocked.items()):
            print(f"  {dom}: {', '.join(ids)}")
    print(f"\nHisobot: {paths.report}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
