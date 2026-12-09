"""Dataset pipeline core (KORGON_DATASETS_TZ): manifest, licence gate, taxonomy, image scanning, dedup, report.

Used by ml/scripts/fetch_datasets.py, verify_datasets.py and build_train_pool.py. Every function takes a
`Paths` object so the tests can run the whole pipeline in a temporary folder.
"""

from __future__ import annotations

import csv
import fnmatch
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import yaml
from common import IMG_EXT, hamming

ML = Path(__file__).resolve().parent
TIERS = ("A", "B", "C")
TYPES = ("url", "git", "hf", "kaggle", "mendeley", "manual")
RARE_THRESHOLD = 150
PROJECT_CROPS = ("tomato", "cucumber", "potato", "apple", "grape", "cherry", "sourcherry", "wheat", "cotton", "pepper",
                 "eggplant")


def utf8_stdio() -> None:
    """Windows consoles default to a legacy code page; reports contain Uzbek / Russian text."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


@dataclass(frozen=True)
class Paths:
    root: Path = ML

    @property
    def manifest(self) -> Path:
        return self.root / "datasets.yaml"

    @property
    def taxonomy(self) -> Path:
        return self.root / "taxonomy.csv"

    @property
    def data(self) -> Path:
        return self.root / "data"

    @property
    def raw(self) -> Path:
        return self.data / "raw"

    @property
    def interim(self) -> Path:
        return self.data / "interim"

    @property
    def field_test(self) -> Path:
        return self.data / "field_test"

    @property
    def train_pool(self) -> Path:
        return self.data / "train_pool"

    @property
    def splits(self) -> Path:
        return self.data / "splits"

    @property
    def state(self) -> Path:
        return self.data / "state"

    @property
    def docs(self) -> Path:
        return self.root / "docs"

    @property
    def review(self) -> Path:
        return self.docs / "LICENSE_REVIEW.md"

    @property
    def report(self) -> Path:
        return self.docs / "DATASETS.md"


# ------------------------------------------------------------------ manifest (datasets.yaml)
class ManifestError(ValueError):
    pass


@dataclass
class Dataset:
    id: str
    name: str
    tier: str
    type: str
    fetch: str
    license: str = "unknown"
    license_url: str | None = None
    commercial_use: str = "unknown"  # yes | no | unknown (rule 5: never guessed)
    page: str | None = None
    files: list[dict] = field(default_factory=list)  # [{url, md5?, sha256?, name?}]
    repo: str | None = None  # hf: owner/name
    git_url: str | None = None  # git: repository URL (shallow clone)
    commit: str | None = None  # git: pinned commit (reproducibility, like md5 for archives)
    sparse: list[str] = field(default_factory=list)  # git: only these folders are checked out
    revision: str = "main"
    allow_patterns: list[str] = field(default_factory=list)
    kaggle: str | None = None  # owner/slug
    kaggle_competition: str | None = None
    mirror: str | None = None  # HF mirror repo for Kaggle datasets
    mendeley_id: str | None = None
    mendeley_version: int | None = None
    images: int | None = None
    domain: str = "field"  # lab | field
    pretrain_only: bool = False
    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    labels: dict = field(default_factory=lambda: {"source": "folder"})
    extract: bool = True
    crops: list[str] = field(default_factory=list)
    notes: str = ""
    review_question: str = ""


def _yes_no(v) -> str:
    if isinstance(v, bool):
        return "yes" if v else "no"
    s = str(v or "unknown").strip().lower()
    return {"true": "yes", "ha": "yes", "false": "no", "yo'q": "no", "": "unknown"}.get(s, s)


def _list(v) -> list[str]:
    if v is None:
        return []
    return [str(x) for x in v] if isinstance(v, list) else [str(v)]


def parse_dataset(raw: dict) -> Dataset:
    errors: list[str] = []
    did = str(raw.get("id") or "").strip()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]*", did):
        raise ManifestError(f"id noto'g'ri yoki yo'q: {raw.get('id')!r} (kichik lotin harf, raqam, - _ .)")
    tier = str(raw.get("tier", "")).strip().upper()
    if tier not in TIERS:
        errors.append(f"tier A|B|C bo'lishi kerak, berilgan: {raw.get('tier')!r}")
    typ = str(raw.get("type", "manual")).strip().lower()
    if typ not in TYPES:
        errors.append(f"type {'|'.join(TYPES)} dan biri bo'lishi kerak, berilgan: {typ!r}")
    fetch = str(raw.get("fetch", "manual" if typ == "manual" else "auto")).strip().lower()
    if fetch not in ("auto", "manual"):
        errors.append(f"fetch auto|manual bo'lishi kerak, berilgan: {fetch!r}")
    files = []
    for f in raw.get("files") or []:
        if isinstance(f, str):
            f = {"url": f}
        files.append({k: f.get(k) for k in ("url", "md5", "sha256", "name") if f.get(k) is not None})
    for u in _list(raw.get("urls")):
        files.append({"url": u})
    if raw.get("url") and typ in ("url", "kaggle", "mendeley"):
        files.append({k: v for k, v in {"url": raw["url"], "md5": raw.get("md5"), "sha256": raw.get("sha256"),
                                         "name": raw.get("filename")}.items() if v is not None})
    for f in files:
        for algo, n in (("md5", 32), ("sha256", 64)):
            v = f.get(algo)
            if v is None:
                continue
            if not isinstance(v, str):
                errors.append(f"{algo} qiymatini qo'shtirnoq ichida yozing (YAML uni son deb o'qidi): {v!r}")
            elif not re.fullmatch(rf"[0-9a-fA-F]{{{n}}}", v.strip()):
                errors.append(f"{algo} {n} ta hex belgidan iborat bo'lishi kerak: {v!r}")
            else:
                f[algo] = v.strip().lower()
    if typ == "url" and fetch == "auto" and not files:
        errors.append("type: url, fetch: auto uchun url (yoki files) kerak")
    if typ == "git" and not (raw.get("git_url") or raw.get("url")):
        errors.append("type: git uchun git_url (yoki url) kerak")
    if typ == "hf" and not raw.get("repo") and not raw.get("hf_repo"):
        errors.append("type: hf uchun repo kerak (masalan owner/name)")
    if typ == "kaggle" and not (raw.get("kaggle") or raw.get("kaggle_competition")):
        errors.append("type: kaggle uchun kaggle: owner/slug yoki kaggle_competition kerak")
    domain = str(raw.get("domain") or raw.get("kind") or "field").strip().lower()
    if domain not in ("lab", "field"):
        errors.append(f"domain lab|field bo'lishi kerak, berilgan: {domain!r}")
    labels = raw.get("labels") or {"source": "folder"}
    if isinstance(labels, str):
        labels = {"source": labels}
    if labels.get("source", "folder") not in ("folder", "csv"):
        errors.append("labels.source folder|csv bo'lishi kerak")
    if labels.get("source") == "csv" and not labels.get("csv"):
        errors.append("labels.source: csv uchun labels.csv (fayl yo'li) kerak")
    if errors:
        raise ManifestError(f"{did}: " + "; ".join(errors))
    images = raw.get("images", raw.get("approx_images"))
    return Dataset(
        id=did, name=str(raw.get("name") or did), tier=tier, type=typ, fetch=fetch,
        license=str(raw.get("license") or raw.get("licence") or "unknown"),
        license_url=raw.get("license_url") or raw.get("licence_url"),
        commercial_use=_yes_no(raw.get("commercial_use", raw.get("commercial_ok"))),
        page=raw.get("page") or raw.get("homepage"),
        files=files, repo=raw.get("repo") or raw.get("hf_repo"), revision=str(raw.get("revision") or "main"),
        git_url=(raw.get("git_url") or raw.get("url")) if typ == "git" else None,
        commit=str(raw["commit"]) if raw.get("commit") else None, sparse=_list(raw.get("sparse")),
        allow_patterns=_list(raw.get("allow_patterns")),
        kaggle=raw.get("kaggle"), kaggle_competition=raw.get("kaggle_competition"),
        mirror=raw.get("mirror") or raw.get("hf_mirror"),
        mendeley_id=raw.get("mendeley_id"), mendeley_version=raw.get("mendeley_version"),
        images=int(images) if images not in (None, "", "unknown") else None,
        domain=domain, pretrain_only=bool(raw.get("pretrain_only", domain == "lab")),
        include=_list(raw.get("include")), exclude=_list(raw.get("exclude")), labels=labels,
        extract=bool(raw.get("extract", True)), crops=_list(raw.get("crops")), notes=str(raw.get("notes") or ""),
        review_question=str(raw.get("review_question") or ""),
    )


def load_manifest(paths: Paths) -> list[Dataset]:
    if not paths.manifest.exists():
        raise ManifestError(f"manifest topilmadi: {paths.manifest}")
    doc = yaml.safe_load(paths.manifest.read_text(encoding="utf-8-sig")) or {}
    items = doc.get("datasets", []) if isinstance(doc, dict) else doc
    out, errors, seen = [], [], set()
    for item in items or []:
        try:
            ds = parse_dataset(item or {})
        except ManifestError as exc:
            errors.append(str(exc))
            continue
        if ds.id in seen:
            errors.append(f"{ds.id}: id takrorlangan")
        seen.add(ds.id)
        out.append(ds)
    if errors:
        raise ManifestError("datasets.yaml xatolari:\n  - " + "\n  - ".join(errors))
    return out


def select(datasets: list[Dataset], only: list[str] | None = None, tier: str | None = None) -> list[Dataset]:
    ids = {x.strip() for o in (only or []) for x in o.split(",") if x.strip()}
    unknown = ids - {d.id for d in datasets}
    if unknown:
        raise ManifestError(f"manifestda yo'q: {', '.join(sorted(unknown))}")
    return [d for d in datasets if (not ids or d.id in ids) and (not tier or d.tier == tier.upper())]


# ------------------------------------------------------------------ licence gate (rule 0.1)
class LicenseError(RuntimeError):
    pass


APPROVED = {"approved", "tasdiqlandi", "tasdiqlangan", "ha", "yes", "ruxsat"}
REJECTED = {"rejected", "rad", "rad etildi", "yo'q", "no", "taqiqlangan"}


def read_reviews(paths: Paths) -> dict[str, dict]:
    """Rows of the table in docs/LICENSE_REVIEW.md: | dataset_id | qaror | kim | sana | asos |."""
    if not paths.review.exists():
        return {}
    out, header = {}, None
    for line in paths.review.read_text(encoding="utf-8-sig").splitlines():  # Notepad may add a BOM
        if not line.strip().startswith("|"):
            header = None if not line.strip() else header
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if cells and cells[0].lower() == "dataset_id":
                header = [c.lower() for c in cells]
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        row = dict(zip(header, cells, strict=False))
        did = row.get("dataset_id", "").strip("` ")
        if not did:
            continue
        decision = row.get("qaror", row.get("decision", "")).strip().lower()
        out[did] = {
            "decision": "approved" if decision in APPROVED else "rejected" if decision in REJECTED else "pending",
            "reviewer": row.get("kim", row.get("reviewer", "")).strip(),
            "date": row.get("sana", row.get("date", "")).strip(),
            "basis": row.get("asos", row.get("basis", "")).strip(),
        }
    return out


def gate(ds: Dataset, reviews: dict[str, dict]) -> str:
    """Return why the dataset may enter train_pool, or raise LicenseError. Enforced in code (TZ rule 0.1)."""
    if ds.tier == "C":
        raise LicenseError(f"{ds.id}: tier C — o'qitish va fine-tune uchun TAQIQLANGAN (0-qoida).")
    review = reviews.get(ds.id)
    if review and review["decision"] == "rejected":
        raise LicenseError(f"{ds.id}: LICENSE_REVIEW.md da rad etilgan ({review['reviewer']}, {review['date']}).")
    if ds.tier == "A" and ds.commercial_use == "yes":
        return f"tier A, commercial_use=yes ({ds.license})"
    if review and review["decision"] == "approved" and review["reviewer"] and review["date"]:
        return f"tier {ds.tier}, LICENSE_REVIEW.md: {review['reviewer']} {review['date']}"
    raise LicenseError(
        f"{ds.id}: tier {ds.tier}, commercial_use={ds.commercial_use}, litsenziya={ds.license} — "
        "docs/LICENSE_REVIEW.md da tasdiq yozuvi (kim, sana) yo'q. train_pool ga qo'shilmaydi.")


# ------------------------------------------------------------------ taxonomy.csv
TAX_FIELDS = ["dataset_id", "source_class", "crop_id", "disease_id", "is_healthy", "keep", "note"]


class TaxonomyError(ValueError):
    pass


def norm_class(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip()).lower()


def load_taxonomy(paths: Paths) -> dict[tuple[str, str], dict]:
    if not paths.taxonomy.exists():
        raise TaxonomyError(f"taxonomy.csv topilmadi: {paths.taxonomy}")
    with open(paths.taxonomy, newline="", encoding="utf-8-sig") as f:  # Excel saves CSV with a BOM
        reader = csv.DictReader(f)
        missing = [c for c in TAX_FIELDS if c not in (reader.fieldnames or [])]
        if missing:
            raise TaxonomyError(f"taxonomy.csv ustunlari yetishmaydi: {', '.join(missing)}")
        rows = list(reader)
    out, errors = {}, []
    for n, r in enumerate(rows, 2):
        key = (r["dataset_id"].strip(), norm_class(r["source_class"]))
        keep = r["keep"].strip()
        if keep not in ("0", "1"):
            errors.append(f"{n}-qator: keep 0 yoki 1 bo'lishi kerak")
        if r["is_healthy"].strip() not in ("0", "1"):
            errors.append(f"{n}-qator: is_healthy 0 yoki 1 bo'lishi kerak")
        if keep == "1" and not (r["crop_id"].strip() and r["disease_id"].strip()):
            errors.append(f"{n}-qator: keep=1 uchun crop_id va disease_id kerak")
        if key in out:
            errors.append(f"{n}-qator: takroriy sinf {key[0]}/{r['source_class']}")
        out[key] = {k: (r.get(k) or "").strip() for k in TAX_FIELDS}
    if errors:
        raise TaxonomyError("taxonomy.csv xatolari:\n  - " + "\n  - ".join(errors))
    return out


def load_catalogue() -> set[tuple[str, str]] | None:
    """(crop_id, disease_id) pairs of the backend encyclopedia; None when the backend code is not next to ml/.

    Only the pure-data modules are executed (app/seed/data.py + catalog_more.py) — package __init__ files that
    need SQLAlchemy are bypassed, so the check also works on a GPU box without the backend dependencies.
    """
    import importlib.util
    import types

    seed = ML.parent / "backend" / "app" / "seed"
    if not (seed / "data.py").exists():
        return None
    names = ("app", "app.seed", "app.seed.catalog_more", "app.seed.data")
    saved = {n: sys.modules.get(n) for n in names}
    try:
        for name, path in (("app", seed.parent), ("app.seed", seed)):
            pkg = types.ModuleType(name)
            pkg.__path__ = [str(path)]
            sys.modules[name] = pkg
        for name in ("app.seed.catalog_more", "app.seed.data"):
            sys.modules.pop(name, None)
        spec = importlib.util.spec_from_file_location("app.seed.data", seed / "data.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["app.seed.data"] = mod
        spec.loader.exec_module(mod)
        return {(d["crop"], d["slug"]) for d in mod.DISEASES}
    except Exception as exc:  # noqa: BLE001 - optional check, reported to the user
        print(f"ogohlantirish: ensiklopediya katalogini o'qib bo'lmadi ({exc}) — id tekshiruvi o'tkazildi")
        return None
    finally:
        for n, m in saved.items():
            if m is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = m


def check_taxonomy_against_catalogue(tax: dict, catalogue: set[tuple[str, str]] | None) -> list[str]:
    if catalogue is None:
        return []
    return [f"{r['dataset_id']}/{r['source_class']} -> {r['crop_id']}/{r['disease_id']}"
            for r in tax.values() if r["keep"] == "1" and (r["crop_id"], r["disease_id"]) not in catalogue]


# ------------------------------------------------------------------ images in a raw dataset folder
AUGMENTED_DIR = re.compile(r"augment", re.I)
NOT_AUGMENTED = re.compile(r"(without|no|non)[ _-]?augment", re.I)


def augmented_name(name: str) -> bool:
    """'Augmented Images', 'Cotton-Augmented.zip' -> True; 'dataset_without_augmentation' -> False."""
    return bool(re.search(r"augment", name, re.I)) and not NOT_AUGMENTED.search(name)


def is_augmented(rel: str) -> bool:
    """Rule 4: never take augmented copies (they leak between train and test)."""
    return any(augmented_name(part) for part in rel.split("/")[:-1])


def _match(rel: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel, p) or fnmatch.fnmatch(rel.lower(), p.lower()) for p in patterns)


def scan_dataset(ds_dir: Path, ds: Dataset) -> tuple[list[tuple[Path, str]], dict]:
    """[(image path, source class)] + counters (augmented / excluded / unlabeled)."""
    stats = {"augmented_skipped": 0, "excluded": 0, "unlabeled": 0}
    csv_labels = _csv_labels(ds_dir, ds) if ds.labels.get("source") == "csv" else None
    out = []
    for p in sorted(ds_dir.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in IMG_EXT:
            continue
        rel = p.relative_to(ds_dir).as_posix()
        if rel.startswith("_download/") or "/.git/" in f"/{rel}":
            continue
        if is_augmented(rel):
            stats["augmented_skipped"] += 1
            continue
        if (ds.include and not _match(rel, ds.include)) or _match(rel, ds.exclude):
            stats["excluded"] += 1
            continue
        if csv_labels is not None:
            cls = csv_labels.get(rel) or csv_labels.get(p.name)
            if not cls:
                stats["unlabeled"] += 1
                continue
        else:
            level = ds.labels.get("level")
            parts = rel.split("/")[:-1]
            if level is None:
                cls = parts[-1] if parts else ""
            else:  # e.g. "Cotton-Original/<disease>/<severity>/x.jpg" with level 1 -> <disease>
                cls = parts[int(level)] if len(parts) > int(level) else ""
            if not cls:
                stats["unlabeled"] += 1
                continue
        out.append((p, cls))
    return out, stats


def _csv_labels(ds_dir: Path, ds: Dataset) -> dict[str, str]:
    """labels: {source: csv, csv: train.csv, image_col: image_id, label_col: label | onehot: [..], image_dir, ext}"""
    cfg = ds.labels
    path = ds_dir / cfg["csv"]
    if not path.exists():
        return {}
    image_col, label_col, onehot = cfg.get("image_col", "image"), cfg.get("label_col"), cfg.get("onehot") or []
    image_dir, ext = cfg.get("image_dir", ""), cfg.get("ext", "")
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            name = f"{row[image_col]}{ext}"
            rel = f"{image_dir.rstrip('/')}/{name}" if image_dir else name
            if label_col:
                label = row.get(label_col, "").strip()
            else:
                hot = [c for c in onehot if str(row.get(c, "")).strip() in ("1", "1.0", "True", "true")]
                label = hot[0] if len(hot) == 1 else ("multiple" if hot else "")
            if label:
                out[rel] = label
    return out


# ------------------------------------------------------------------ dedup / grouping helpers
AUG_SUFFIX = re.compile(r"(_flip\w*|_new\d+deg\w*|_\d+deg\w*|_change\w*|\s*-\s*copy|_copy\d*)$", re.I)
COPY_N = re.compile(r"\s*\(\d+\)$")


def copy_stems(folder: Path, cache: dict[Path, set[str]]) -> set[str]:
    """Lower-case stems present in a folder (cached): 'leaf (2)' is a copy of 'leaf' only if 'leaf' exists."""
    if folder not in cache:
        cache[folder] = {f.stem.lower() for f in folder.iterdir() if f.is_file()}
    return cache[folder]


def group_key(dataset: str, path: Path, rel_dir: str | None = None, copies: set[str] | None = None) -> str:
    """Same leaf / same source photo -> same key, so it never ends up in both train and val.
    rel_dir = the image's folder relative to raw/<id>: 'bacterial blight/mild' and 'curl virus/mild' must not
    collide just because both folders are called 'mild' and both hold a '1.jpg'.
    ' (n)' is stripped only when the plain name exists in the folder (a real 'copy (2)'); numbered series such as
    'Bacterial Blight (17).jpg' stay separate photos."""
    stem = path.stem
    if "___" in stem:  # PlantVillage: "<uuid>___<original photo id><augmentation>"
        stem = stem.split("___", 1)[1]
    prev = None
    while prev != stem:
        prev, stem = stem, AUG_SUFFIX.sub("", stem).strip()
        base = COPY_N.sub("", stem).strip()
        if base != stem and copies is not None and base.lower() in copies:
            stem = base
    return f"{dataset}/{rel_dir if rel_dir is not None else path.parent.name}/{stem.lower()}"


THUMB = 64  # px; colour thumbnail used to confirm dHash candidates (loaded only for candidate pairs)
# 97th percentile of the per-pixel colour difference (0..255). Calibrated on wheat leaves photographed on a black
# background: resized + JPEG-60 copies of the same photo score <= 2, different leaves (healthy vs rust) >= 14.
SAME_TOL = 8.0


def thumb(img) -> bytes:
    """16x16 RGB thumbnail. dHash only sees grayscale structure: two different leaves photographed the same way
    (one leaf on a black background) get the same dHash, the thumbnail tells them apart (e.g. orange rust)."""
    from PIL import Image

    return img.convert("RGB").resize((THUMB, THUMB), Image.Resampling.BILINEAR).tobytes()


def thumb_of(path) -> bytes:
    from PIL import Image

    with Image.open(path) as im:
        im.draft("RGB", (THUMB * 2, THUMB * 2))
        return thumb(im)


class ThumbCache:
    """Thumbnails are only needed for the few dHash candidate pairs: load lazily, keep them by key."""

    def __init__(self, path_of):
        self.path_of, self.cache = path_of, {}

    def __call__(self, key) -> bytes:
        if key not in self.cache:
            self.cache[key] = thumb_of(self.path_of(key))
        return self.cache[key]


def same_image(t1: bytes, t2: bytes, tol: float = SAME_TOL) -> bool:
    import numpy as np

    a = np.frombuffer(t1, dtype=np.uint8).astype(np.int16).reshape(-1, 3)
    b = np.frombuffer(t2, dtype=np.uint8).astype(np.int16).reshape(-1, 3)
    # a percentile, not a mean: a few rusty pixels on a big black background must still count as "different"
    return float(np.percentile(np.abs(a - b).max(axis=1), 97)) < tol


class UnionFind:
    def __init__(self, n: int):
        self.p = list(range(n))

    def find(self, x: int) -> int:
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def near_pairs(hashes: list[int], threshold: int = 3):
    """Pigeonhole bucketing: with <=3 differing bits two 64-bit hashes share at least one 16-bit chunk."""
    buckets: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, h in enumerate(hashes):
        for c in range(4):
            buckets[(c, (h >> (16 * c)) & 0xFFFF)].append(i)
    seen = set()
    for idx in buckets.values():
        if len(idx) < 2 or len(idx) > 5000:  # a huge bucket = uniform images (blank); skip, exact sha catches them
            continue
        for a in range(len(idx)):
            for b in range(a + 1, len(idx)):
                i, j = idx[a], idx[b]
                if (i, j) in seen:
                    continue
                seen.add((i, j))
                if hamming(hashes[i], hashes[j]) <= threshold:
                    yield i, j


# ------------------------------------------------------------------ state files + DATASETS.md report
def read_state(paths: Paths, name: str) -> dict:
    p = paths.state / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def write_state(paths: Paths, name: str, data: dict) -> None:
    paths.state.mkdir(parents=True, exist_ok=True)
    (paths.state / f"{name}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


STATUS_UZ = {
    "downloaded": "yuklandi", "present": "joyida (qo'lda qo'yilgan)", "manual": "qo'lda yuklash kerak",
    "blocked": "domen bloklangan", "error": "xato", "not_fetched": "hali yuklanmagan", "license_only": "faqat litsenziya olindi",
}


def write_report(paths: Paths, datasets: list[Dataset]) -> Path:
    fetch, verify, pool = read_state(paths, "fetch"), read_state(paths, "verify"), read_state(paths, "pool")
    downloaded = set()  # SOURCE.json is the truth; fetch.json may hold an older failed attempt
    for d in datasets:
        src = paths.raw / d.id / "SOURCE.json"
        try:
            if src.exists() and json.loads(src.read_text(encoding="utf-8")).get("status") == "downloaded":
                downloaded.add(d.id)
        except (OSError, ValueError):
            pass
    reviews = read_reviews(paths)
    L: list[str] = []
    L += ["# Datasetlar hisoboti", "",
          f"_Avtomatik yaratiladi: `ml/scripts/*.py` ({now_iso()}). Qo'lda tahrirlamang — `datasets.yaml`, "
          "`taxonomy.csv` va `docs/LICENSE_REVIEW.md` ni o'zgartiring._", "",
          "Qoidalar: `train_pool` ga faqat **tier A** (commercial_use=yes) va `LICENSE_REVIEW.md` da tasdiqlangan "
          "**tier B** kiradi; **tier C hech qachon**. Laboratoriya rasmlari faqat pretrain uchun. "
          "`field_test` hech qachon o'qitishga kirmaydi. Augmentatsiyalangan papkalar olinmaydi.", ""]

    L += ["## 1. Datasetlar holati", "",
          "| id | tier | litsenziya | tijorat | turi | holat | rasm (manifest / haqiqiy) | sinflar | buzilgan | <224px | takror | augment. o'tkazildi |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in datasets:
        f, v = fetch.get(d.id, {}), verify.get(d.id, {})
        if d.tier == "C":
            status = "yuklanmaydi (tier C)"
        elif d.id in downloaded:
            status = STATUS_UZ["downloaded"]
        else:
            status = STATUS_UZ.get(f.get("status") or ("present" if v.get("files") else "not_fetched"), f.get("status", ""))
            if f.get("status") in ("blocked", "error", "manual") and f.get("detail"):
                status += f" — {f['detail']}"
        real = v.get("files")
        L.append(f"| `{d.id}` | {d.tier} | {d.license} | {d.commercial_use} | {d.type}/{d.fetch}"
                 f"{' · lab' if d.domain == 'lab' else ''} | {status} | {d.images if d.images is not None else '?'} / "
                 f"{real if real is not None else '—'} | {len(v.get('classes', {})) or '—'} | {v.get('corrupt', '—')} | "
                 f"{v.get('small', '—')} | {v.get('duplicates', '—')} | {v.get('augmented_skipped', '—')} |")
    L.append("")

    pending = {d.id for d in datasets if d.id not in downloaded}
    blocked = sorted({f["domain"] for k, f in fetch.items()
                      if k in pending and f.get("status") == "blocked" and f.get("domain")})
    manual = [d for d in datasets if d.tier != "C" and d.id in pending
              and fetch.get(d.id, {}).get("status") in ("manual", "blocked")]
    L += ["## 2. Bloklangan domenlar va qo'lda yuklash", ""]
    L += [f"- Bloklangan domenlar: {', '.join(f'`{b}`' for b in blocked)}" if blocked else "- Bloklangan domen yo'q."]
    tier_c = [d.id for d in datasets if d.tier == "C"]
    if tier_c:
        L.append(f"- Tier C ({', '.join(f'`{x}`' for x in tier_c)}) yuklanmaydi — o'qitishda ishlatilmaydi.")
    for d in manual:
        L.append(f"- `{d.id}`: {d.page or (d.files[0]['url'] if d.files else '')} → fayllarni `ml/data/raw/{d.id}/` ga "
                 "qo'ying, keyin `python ml/scripts/verify_datasets.py --only " + d.id + "`.")
    L.append("")

    L += ["## 3. Litsenziya holati", ""]
    for tier, title in (("A", "Tier A — toza"), ("B", "Tier B — tasdiqlash kerak"), ("C", "Tier C — chetlangan")):
        group = [d for d in datasets if d.tier == tier]
        L.append(f"### {title}")
        if not group:
            L += ["- —", ""]
            continue
        for d in group:
            r = reviews.get(d.id)
            line = f"- `{d.id}` ({d.license}, commercial_use={d.commercial_use})"
            if tier == "A" and d.commercial_use != "yes":
                line += " — **diqqat:** tier A, lekin tijoriy foydalanish tasdiqlanmagan; train_pool ga kirmaydi."
            if tier == "B":
                if r and r["decision"] == "approved":
                    line += f" — tasdiqlangan: {r['reviewer']}, {r['date']}"
                elif r and r["decision"] == "rejected":
                    line += f" — rad etilgan: {r['reviewer']}, {r['date']}"
                else:
                    q = d.review_question or (
                        f"{d.page or d.license_url or ''} sahifasidagi litsenziya ({d.license}) bo'yicha: rasmlardan "
                        "tijoriy mahsulot uchun model o'qitish va modelni tarqatishga ruxsat bormi? NC/ND cheklov yo'qmi?")
                    line += f" — **savol:** {q}"
            if tier == "C":
                line += " — o'qitish/fine-tune uchun ishlatilmaydi (kod darajasida bloklangan)."
            L.append(line)
        L.append("")

    L += ["## 4. train_pool: ekin × kasallik", ""]
    counts = pool.get("counts", {})
    if not counts:
        L += ["_train_pool hali yaratilmagan: `python ml/scripts/build_train_pool.py`._", ""]
    else:
        L += [f"Jami: **{pool.get('total', 0)}** rasm (train {pool.get('train', 0)} / val {pool.get('val', 0)}); "
              f"manbalar: {', '.join(pool.get('datasets', []))}. Olib tashlandi: takror {pool.get('removed_duplicates', 0)}, "
              f"field_test'ga o'xshash {pool.get('removed_similar_to_field_test', 0)}, yorliq ziddiyati "
              f"{pool.get('removed_label_conflicts', 0)}, kichik/buzilgan {pool.get('removed_unreadable_or_small', 0)}.", "",
              "| ekin | kasallik | jami | train | val | pretrain (lab) | dala | holat |", "|---|---|---|---|---|---|---|---|"]
        for key in sorted(counts):
            c = counts[key]
            crop, disease = key.split("/", 1)
            flag = f"**rare** (<{RARE_THRESHOLD})" if c["total"] < RARE_THRESHOLD else "ok"
            L.append(f"| {crop} | {disease} | {c['total']} | {c['train']} | {c['val']} | {c['pretrain']} | "
                     f"{c['field']} | {flag} |")
        L.append("")
        if pool.get("label_conflicts"):
            L += ["Bir xil (yoki deyarli bir xil) surat turli yorliq bilan — olib tashlandi, agronom ko'rib chiqsin:", ""]
            L += [f"- {k}: {n} rasm" for k, n in pool["label_conflicts"].items()]
            L.append("")
        rare = sorted(k for k, c in counts.items() if c["total"] < RARE_THRESHOLD)
        L += [f"Kam sinflar (rare, <{RARE_THRESHOLD}): " + (", ".join(f"`{r}`" for r in rare) if rare else "yo'q"), ""]

    L += ["## 5. Bo'shliqlar (ochiq ma'lumot yetmaydi → Toshkent dala rasmlari bilan to'ldiriladi)", ""]
    catalogue = load_catalogue()
    if catalogue is None:
        L += ["_backend katalogi topilmadi — bo'shliqlar hisoblanmadi._", ""]
    else:
        have = {k: c["field"] for k, c in counts.items()}
        lab_only = {k for k, c in counts.items() if c["field"] == 0}
        for crop in PROJECT_CROPS:
            missing = sorted(dis for c, dis in catalogue if c == crop and f"{c}/{dis}" not in have)
            lab = sorted(k.split("/", 1)[1] for k in lab_only if k.startswith(crop + "/"))
            if missing or lab:
                parts = []
                if missing:
                    parts.append("rasm yo'q: " + ", ".join(f"`{m}`" for m in missing))
                if lab:
                    parts.append("faqat laboratoriya rasmi: " + ", ".join(f"`{m}`" for m in lab))
                L.append(f"- **{crop}** — " + "; ".join(parts))
        L.append("")

    ids = {d.id for d in datasets}  # datasets removed from the manifest keep old state entries; ignore them
    unmapped = sorted({u for k, v in verify.items() if k in ids for u in v.get("unmapped", [])})
    L += ["## 6. taxonomy.csv da yo'q sinflar", ""]
    L += [f"- `{u}`" for u in unmapped] if unmapped else ["- yo'q (yoki verify hali ishga tushirilmagan)"]
    L += ["", "## 7. field_test", "",
          f"- Rasmlar: {pool.get('field_test', 0)} (maqsad ≥300). Papka: `ml/data/field_test/<disease_id>/`. "
          "O'qitishga kirmaydi; unga o'xshash rasmlar train_pool dan chiqarib tashlanadi.", ""]
    paths.docs.mkdir(parents=True, exist_ok=True)
    paths.report.write_text("\n".join(L), encoding="utf-8")
    return paths.report
