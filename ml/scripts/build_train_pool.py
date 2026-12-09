"""Build ml/data/train_pool from licence-cleared sources (KORGON_DATASETS_TZ section 5).

    python ml/scripts/build_train_pool.py [--only id,...] [--val 0.15] [--min-side 128]

1. licence gate (rule 0.1): tier C, or a source without commercial_use=yes and without an approval row in
   docs/LICENSE_REVIEW.md -> STOP with an error (exit code 3)
2. taxonomy.csv: source classes -> our crop_id / disease_id, keep=0 dropped; keep=1 ids must exist in the
   backend encyclopedia
3. raw -> interim (RGB JPEG, EXIF removed, unreadable / tiny images dropped), augmented folders never taken
4. images similar to ml/data/field_test are removed (field_test never leaks into training)
5. duplicates (sha256 + perceptual dHash) removed inside and ACROSS sources; same leaf / photo = one group
6. group-aware train/val split, stratified by label and purpose (lab images = pretrain only)
7. train_pool/<crop>/<disease>/*.jpg + manifest.csv, data/splits/*.csv for train.py, statistics, DATASETS.md
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import IMG_EXT, dhash  # noqa: E402
from dslib import (  # noqa: E402
    RARE_THRESHOLD,
    SAME_TOL,
    LicenseError,
    ManifestError,
    Paths,
    TaxonomyError,
    ThumbCache,
    UnionFind,
    check_taxonomy_against_catalogue,
    copy_stems,
    gate,
    group_key,
    load_catalogue,
    load_manifest,
    load_taxonomy,
    near_pairs,
    norm_class,
    now_iso,
    read_reviews,
    read_state,
    same_image,
    scan_dataset,
    select,
    utf8_stdio,
    write_report,
    write_state,
)
from PIL import Image, ImageOps, UnidentifiedImageError  # noqa: E402

POOL_FIELDS = ["path", "dataset_id", "license", "tier", "split", "purpose", "crop_id", "disease_id", "source_class",
               "group", "sha256"]


def safe_name(s: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in s)[:80] or "_"


def normalize(src: Path, dst: Path, min_side: int, max_side: int = 1024) -> tuple[int, tuple[int, int]] | None:
    """raw -> interim JPEG (orientation applied, metadata dropped, longest side <= max_side).
    Cached: reused when newer than the source."""
    try:
        if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
            with Image.open(dst) as im:
                size = im.size  # before draft(): draft shrinks the decoded image
                if min(size) < min_side:
                    return None
                im.draft("RGB", (64, 64))
                im.load()
                return dhash(im), size
        with Image.open(src) as im:
            if min(im.size) < min_side:  # header size, before any scaling
                return None
            im.draft("RGB", (max_side, max_side))  # JPEG: decode directly at a smaller scale (>= max_side)
            im.load()
            rgb = ImageOps.exif_transpose(im).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        return None
    if max(rgb.size) > max_side:  # field photos are often 3000-4000 px; the model sees 224 px
        rgb.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(dst, "JPEG", quality=95)
    return dhash(rgb), rgb.size


def scan_field_test(paths: Paths) -> list[dict]:
    out = []
    root = paths.field_test
    if not root.exists():
        return out
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMG_EXT:
            try:
                with Image.open(p) as im:
                    im.draft("RGB", (256, 256))
                    out.append({"path": str(p.resolve()), "disease_id": p.parent.name, "hash": dhash(im)})
            except (UnidentifiedImageError, OSError):
                continue
    return out


def link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def reset_pool(pool: Path) -> None:
    """Only a pool this script built (has manifest.csv) or an empty folder is wiped — never foreign files."""
    if not pool.exists():
        return
    entries = [p for p in pool.iterdir() if p.name != "README.md"]
    if entries and not (pool / "manifest.csv").exists():
        raise SystemExit(f"XATO: {pool} da begona fayllar bor (manifest.csv yo'q) — qo'lda tekshiring.")
    for p in entries:
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def split_groups(groups: list[list[int]], records: list[dict], val: float, seed: int) -> dict[int, str]:
    """Stratified by (label, purpose); a whole group goes to one split; a lone group stays in train."""
    rnd = random.Random(seed)
    strata: dict[tuple[str, str], list[list[int]]] = defaultdict(list)
    for g in groups:
        strata[(records[g[0]]["disease_id"], records[g[0]]["purpose"])].append(g)
    out = {}
    for key in sorted(strata):
        gs = sorted(strata[key], key=lambda g: records[g[0]]["group_key"])
        rnd.shuffle(gs)
        total = sum(len(g) for g in gs)
        budget, used = round(total * val), 0
        for g in gs:
            part = "val" if used + len(g) <= budget and len(gs) > 1 else "train"
            used += len(g) if part == "val" else 0
            for i in g:
                out[i] = part
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", action="append", help="faqat shu manbalar (aks holda taxonomy.csv da keep=1 bo'lganlar)")
    ap.add_argument("--val", type=float, default=0.15)
    ap.add_argument("--tier", choices=["A", "B", "a", "b"], help="faqat shu tierdagi manbalar (masalan, faqat A)")
    ap.add_argument("--min-side", type=int, default=128, help="bundan kichik rasmlar tashlanadi (px)")
    ap.add_argument("--max-side", type=int, default=1024, help="interim rasmlarning eng uzun tomoni (px)")
    ap.add_argument("--dup-threshold", type=int, default=3, help="dHash Hamming masofasi (takror)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--root", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    utf8_stdio()
    paths = Paths(args.root) if args.root else Paths()

    try:
        datasets = load_manifest(paths)
        taxonomy = load_taxonomy(paths)
        order = {d.id: i for i, d in enumerate(datasets)}
        if args.only:
            chosen = select(datasets, args.only)
        else:
            wanted = {k[0] for k, r in taxonomy.items() if r["keep"] == "1"}
            chosen = [d for d in datasets if d.id in wanted and (paths.raw / d.id).exists()]
        if args.tier:
            chosen = [d for d in chosen if d.tier == args.tier.upper()]
    except (ManifestError, TaxonomyError) as exc:
        print(f"XATO: {exc}", file=sys.stderr)
        return 2
    if not chosen:
        print("XATO: train_pool uchun manba yo'q (ml/data/raw/<id> va taxonomy.csv keep=1 ni tekshiring).", file=sys.stderr)
        return 2

    # 1. licence gate — refuses the whole build if any selected source is not cleared
    reviews, denied, reasons = read_reviews(paths), [], {}
    for d in chosen:
        try:
            reasons[d.id] = gate(d, reviews)
        except LicenseError as exc:
            denied.append(str(exc))
    if denied:
        print("TO'XTATILDI — litsenziya darvozasi:\n  - " + "\n  - ".join(denied), file=sys.stderr)
        return 3
    for d in chosen:
        print(f"[ruxsat] {d.id}: {reasons[d.id]}")

    # 2. taxonomy ids must exist in the encyclopedia (the model's closed list = disease slugs)
    chosen_ids = {d.id for d in chosen}
    bad = check_taxonomy_against_catalogue({k: r for k, r in taxonomy.items() if k[0] in chosen_ids}, load_catalogue())
    if bad:
        print("XATO: taxonomy.csv dagi id ensiklopediyada yo'q (keep=0 qiling yoki katalogga qo'shing):\n  - "
              + "\n  - ".join(bad), file=sys.stderr)
        return 4

    # 3. scan + normalise into interim
    report = Counter()
    unmapped: set[str] = set()
    records: list[dict] = []
    stem_cache: dict[Path, set[str]] = {}
    for d in chosen:
        images, st = scan_dataset(paths.raw / d.id, d)
        report["augmented_skipped"] += st["augmented_skipped"]
        print(f"[{d.id}] {len(images)} rasm skanerlandi")
        for n, (p, cls) in enumerate(images, 1):
            t = taxonomy.get((d.id, norm_class(cls)))
            if t is None:
                unmapped.add(f"{d.id}/{cls}")
                continue
            if t["keep"] != "1":
                report["keep0"] += 1
                continue
            rel = p.relative_to(paths.raw / d.id).as_posix()
            dst = paths.interim / d.id / safe_name(cls) / (hashlib.sha1(rel.encode()).hexdigest()[:20] + ".jpg")
            res = normalize(p, dst, args.min_side, args.max_side)
            if res is None:
                report["removed_unreadable_or_small"] += 1
                continue
            records.append({
                "src": p, "interim": dst, "dataset_id": d.id, "license": d.license, "tier": d.tier,
                "purpose": "pretrain" if (d.pretrain_only or d.domain == "lab") else "finetune",
                "domain": d.domain, "crop_id": t["crop_id"], "disease_id": t["disease_id"], "source_class": cls,
                "hash": res[0], "sha256": hashlib.sha256(dst.read_bytes()).hexdigest(),
                "group_key": group_key(d.id, p, rel.rsplit("/", 1)[0] if "/" in rel else "",
                                       copies=copy_stems(p.parent, stem_cache)),
                "order": order[d.id],
            })
            if n % 2000 == 0:
                print(f"  {d.id}: {n}/{len(images)}")
    if not records:
        print("XATO: bironta ham rasm qolmadi (taxonomy keep=1 sinflari va rasm hajmini tekshiring).", file=sys.stderr)
        return 2
    # field (dala) images win over lab, tier A over B, then manifest order: duplicates keep the first
    records.sort(key=lambda r: (r["domain"] != "field", r["tier"], r["order"], str(r["src"])))

    # 4. field_test leakage guard
    field = scan_field_test(paths)
    if field:
        all_h = [r["hash"] for r in records] + [f["hash"] for f in field]
        n = len(records)
        pool_thumb = ThumbCache(lambda i: records[i]["interim"])
        field_thumb = ThumbCache(lambda k: field[k]["path"])
        leak = {i for i, j in near_pairs(all_h, args.dup_threshold)
                if i < n <= j and same_image(pool_thumb(i), field_thumb(j - n), tol=SAME_TOL * 1.5)}
        report["removed_similar_to_field_test"] = len(leak)
        records = [r for k, r in enumerate(records) if k not in leak]

    # 5. duplicates and groups. A duplicate pair with two different labels is a label conflict: only those two
    #    images are dropped (and never used to join groups), so one bad pair cannot wipe out whole classes.
    pairs: list[tuple[int, int]] = []
    first_sha: dict[str, int] = {}
    for i, r in enumerate(records):
        if r["sha256"] in first_sha:
            pairs.append((first_sha[r["sha256"]], i))
        else:
            first_sha[r["sha256"]] = i
    # dHash candidates are confirmed on the colour thumbnail (same structure != same picture)
    thumb_of_record = ThumbCache(lambda i: records[i]["interim"])
    pairs += [(i, j) for i, j in near_pairs([r["hash"] for r in records], args.dup_threshold)
              if same_image(thumb_of_record(i), thumb_of_record(j))]
    conflicts: Counter = Counter()  # which labels collided (same photo, different label) — for the agronomist
    conflicted: set[int] = set()
    uf = UnionFind(len(records))
    duplicate: set[int] = set()
    for i, j in pairs:
        if records[i]["disease_id"] != records[j]["disease_id"]:
            conflicted |= {i, j}
            conflicts[" <> ".join(sorted({f"{records[k]['dataset_id']}:{records[k]['disease_id']}" for k in (i, j)}))] += 1
            continue
        uf.union(i, j)
        if i not in duplicate and j not in duplicate:
            duplicate.add(max(i, j))  # records are sorted by priority: the later one goes
    by_key: dict[str, int] = {}
    for i, r in enumerate(records):  # same source photo (augmented-name twins) -> same group
        if r["group_key"] in by_key:
            uf.union(by_key[r["group_key"]], i)
        else:
            by_key[r["group_key"]] = i
    report["removed_label_conflicts"] = len(conflicted)
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(records)):
        if i not in conflicted:
            groups[uf.find(i)].append(i)
    kept_groups = []
    for members in groups.values():
        kept = [i for i in members if i not in duplicate]
        report["removed_duplicates"] += len(members) - len(kept)
        if kept:
            kept_groups.append(kept)
    for gid, g in enumerate(sorted(kept_groups, key=lambda g: records[g[0]]["group_key"])):
        for i in g:
            records[i]["group"] = gid

    # 6. split
    split = split_groups(kept_groups, records, args.val, args.seed)

    # 7. write train_pool + manifest + splits for train.py
    reset_pool(paths.train_pool)
    rows = []
    for i, part in sorted(split.items()):
        r = records[i]
        dst = paths.train_pool / r["crop_id"] / r["disease_id"] / f"{r['dataset_id']}__{r['sha256'][:16]}.jpg"
        link_or_copy(r["interim"], dst)
        rows.append({"path": dst.relative_to(paths.train_pool).as_posix(), "dataset_id": r["dataset_id"],
                     "license": r["license"], "tier": r["tier"], "split": part, "purpose": r["purpose"],
                     "crop_id": r["crop_id"], "disease_id": r["disease_id"], "source_class": r["source_class"],
                     "group": r["group"], "sha256": r["sha256"]})
    paths.train_pool.mkdir(parents=True, exist_ok=True)
    with open(paths.train_pool / "manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=POOL_FIELDS)
        w.writeheader()
        w.writerows(rows)

    # sanity (rule 3): nothing in train_pool may come from field_test
    field_paths = {f["path"] for f in field}
    pool_sources = {str(records[i]["src"].resolve()) for i in split}
    if field_paths & pool_sources:
        raise SystemExit("XATO: field_test rasmi train_pool ga tushdi — bu bo'lmasligi kerak.")

    paths.splits.mkdir(parents=True, exist_ok=True)
    split_fields = ["path", "crop_id", "disease_id", "dataset", "source_class", "group", "purpose"]
    for part in ("train", "val"):
        with open(paths.splits / f"{part}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=split_fields)
            w.writeheader()
            for r in rows:
                if r["split"] == part:
                    w.writerow({"path": str((paths.train_pool / r["path"]).resolve()), "crop_id": r["crop_id"],
                                "disease_id": r["disease_id"], "dataset": r["dataset_id"],
                                "source_class": r["source_class"], "group": r["group"], "purpose": r["purpose"]})
    with open(paths.splits / "field_test.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=split_fields)
        w.writeheader()
        crop_of = {r["disease_id"]: r["crop_id"] for r in taxonomy.values() if r["disease_id"]}
        for x in field:
            w.writerow({"path": x["path"], "crop_id": crop_of.get(x["disease_id"], x["disease_id"].split("-")[0]),
                        "disease_id": x["disease_id"], "dataset": "field_test", "source_class": x["disease_id"],
                        "group": "", "purpose": "field_test"})
    labels = sorted({(r["crop_id"], r["disease_id"]) for r in rows if r["split"] == "train"})
    (paths.splits / "labels.json").write_text(json.dumps([{"crop_id": c, "disease_id": d} for c, d in labels], indent=2),
                                             encoding="utf-8")

    counts: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        c = counts[f"{r['crop_id']}/{r['disease_id']}"]
        c["total"] += 1
        c[r["split"]] += 1
        c["pretrain" if r["purpose"] == "pretrain" else "field"] += 1
    stats = {
        "built_at": now_iso(), "total": len(rows), "train": sum(r["split"] == "train" for r in rows),
        "val": sum(r["split"] == "val" for r in rows), "datasets": sorted({r["dataset_id"] for r in rows}),
        "field_test": len(field), "unmapped": sorted(unmapped), "rare_threshold": RARE_THRESHOLD,
        "counts": {k: {f: c.get(f, 0) for f in ("total", "train", "val", "pretrain", "field")} for k, c in sorted(counts.items())},
        "label_conflicts": dict(conflicts.most_common(15)),
        **{k: report.get(k, 0) for k in ("removed_duplicates", "removed_label_conflicts", "removed_similar_to_field_test",
                                         "removed_unreadable_or_small", "augmented_skipped", "keep0")},
    }
    write_state(paths, "pool", stats)
    verify = read_state(paths, "verify")
    for d in chosen:
        if d.id in verify:
            verify[d.id]["unmapped"] = sorted(u for u in unmapped if u.startswith(d.id + "/"))
    write_state(paths, "verify", verify)
    write_report(paths, datasets)

    rare = [k for k, c in stats["counts"].items() if c["total"] < RARE_THRESHOLD]
    print(f"\ntrain_pool: {stats['total']} rasm (train {stats['train']} / val {stats['val']}), {len(counts)} sinf, "
          f"manbalar: {', '.join(stats['datasets'])}")
    print(f"olib tashlandi: takror {stats['removed_duplicates']}, field_test'ga o'xshash {stats['removed_similar_to_field_test']}, "
          f"yorliq ziddiyati {stats['removed_label_conflicts']}, kichik/buzilgan {stats['removed_unreadable_or_small']}, "
          f"augment. papkalar {stats['augmented_skipped']}")
    if rare:
        print(f"kam sinflar (<{RARE_THRESHOLD}): {', '.join(rare)}")
    if unmapped:
        print(f"taxonomy.csv da yo'q sinflar ({len(unmapped)}): {', '.join(sorted(unmapped)[:8])}{' ...' if len(unmapped) > 8 else ''}")
    if len(field) < 300:
        print("ESLATMA: field_test da <300 rasm — yakuniy aniqlik hali e'lon qilinmaydi.")
    print(f"Hisobot: {paths.report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
