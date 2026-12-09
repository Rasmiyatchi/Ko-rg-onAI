"""Check what is in ml/data/raw/<id>/ (KORGON_DATASETS_TZ section 3) and refresh ml/docs/DATASETS.md.

    python ml/scripts/verify_datasets.py [--only id,...]

Per dataset: image count, classes, unreadable files, smallest side (< 224 px), duplicates (sha256 + perceptual
dHash), difference from `images` in the manifest, augmented folders skipped (rule 4), classes missing from
taxonomy.csv.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common import dhash  # noqa: E402
from dslib import (  # noqa: E402
    ManifestError,
    Paths,
    TaxonomyError,
    ThumbCache,
    UnionFind,
    load_manifest,
    load_taxonomy,
    near_pairs,
    norm_class,
    now_iso,
    read_state,
    same_image,
    scan_dataset,
    select,
    utf8_stdio,
    write_report,
    write_state,
)
from PIL import Image, UnidentifiedImageError  # noqa: E402

MIN_SIDE = 224


def verify_one(ds, paths: Paths, taxonomy: dict) -> dict:
    ds_dir = paths.raw / ds.id
    images, stats = scan_dataset(ds_dir, ds)
    classes = Counter(cls for _, cls in images)
    corrupt, small, min_side, hashes, shas, paths = [], 0, None, [], [], []
    for n, (p, _cls) in enumerate(images, 1):
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                w, h = im.size  # from the header: real size
                im.draft("RGB", (64, 64))  # JPEG decodes at 1/2..1/8 scale: enough for dHash, still catches truncation
                im.load()
                hashes.append(dhash(im))
                paths.append(p)
            shas.append(hashlib.sha256(p.read_bytes()).hexdigest())
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
            corrupt.append(p.relative_to(ds_dir).as_posix())
            continue
        side = min(w, h)
        min_side = side if min_side is None else min(min_side, side)
        small += side < MIN_SIDE
        if n % 2000 == 0:
            print(f"  {ds.id}: {n}/{len(images)}")
    uf = UnionFind(len(hashes))
    first: dict[str, int] = {}
    for i, s in enumerate(shas):
        if s in first:
            uf.union(first[s], i)
        else:
            first[s] = i
    thumb_of = ThumbCache(lambda i: paths[i])
    for i, j in near_pairs(hashes):
        if same_image(thumb_of(i), thumb_of(j)):
            uf.union(i, j)
    roots = Counter(uf.find(i) for i in range(len(hashes)))
    duplicates = sum(n - 1 for n in roots.values())
    unmapped = sorted(f"{ds.id}/{c}" for c in classes if (ds.id, norm_class(c)) not in taxonomy)
    diff = None if ds.images is None else len(images) - ds.images
    return {
        "checked_at": now_iso(), "files": len(images), "classes": dict(sorted(classes.items())),
        "corrupt": len(corrupt), "corrupt_files": corrupt[:50], "small": small, "min_side": min_side,
        "duplicates": duplicates, "manifest_images": ds.images, "diff_vs_manifest": diff,
        "unmapped": unmapped, **stats,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", action="append")
    ap.add_argument("--root", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    utf8_stdio()
    paths = Paths(args.root) if args.root else Paths()
    try:
        datasets = load_manifest(paths)
        chosen = select(datasets, args.only)
        taxonomy = load_taxonomy(paths)
    except (ManifestError, TaxonomyError) as exc:
        print(f"XATO: {exc}", file=sys.stderr)
        return 2
    state = read_state(paths, "verify")
    for ds in chosen:
        if not (paths.raw / ds.id).exists():
            print(f"[{ds.id}] ml/data/raw/{ds.id} yo'q — o'tkazildi")
            state.pop(ds.id, None)
            continue
        r = verify_one(ds, paths, taxonomy)
        state[ds.id] = r
        diff = "" if r["diff_vs_manifest"] in (None, 0) else f", manifestdan farq {r['diff_vs_manifest']:+d}"
        print(f"[{ds.id}] {r['files']} rasm, {len(r['classes'])} sinf, buzilgan {r['corrupt']}, <{MIN_SIDE}px {r['small']}, "
              f"takror {r['duplicates']}, augment. o'tkazildi {r['augmented_skipped']}{diff}")
        if r["unmapped"]:
            print(f"  taxonomy.csv da yo'q sinflar: {', '.join(r['unmapped'][:10])}{' ...' if len(r['unmapped']) > 10 else ''}")
    write_state(paths, "verify", state)
    print(f"Hisobot: {write_report(paths, datasets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
