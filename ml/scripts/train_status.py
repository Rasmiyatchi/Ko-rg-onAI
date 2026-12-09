"""Model o'qitish holati: qaysi bosqichda, necha foiz, qachon tugashi kutilmoqda.

    python ml/scripts/train_status.py            # bir marta ko'rsatadi
    python ml/scripts/train_status.py --watch    # har 30 soniyada yangilaydi (Ctrl+C — chiqish)

Faqat fayllarni o'qiydi (ml/runs/latest, ml/models) — ishlab turgan o'qitishga xalaqit bermaydi.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ML = Path(__file__).resolve().parents[1]
CHUNK = 2048


def rows(path: Path) -> int:
    if not path.exists():
        return 0
    with open(path, newline="", encoding="utf-8") as f:
        return max(0, sum(1 for _ in csv.reader(f)) - 1)


def hhmm(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%H:%M")


def status(run: Path, views: int, version: str) -> list[str]:
    out = [f"Ko'rg'on AI — model o'qitish holati ({datetime.now():%Y-%m-%d %H:%M:%S})", ""]
    n_train, n_val = rows(ML / "data" / "splits" / "train.csv"), rows(ML / "data" / "splits" / "val.csv")
    total = views * -(-n_train // CHUNK) + -(-n_val // CHUNK)
    caches = sorted(run.glob("features-*"), key=lambda p: p.stat().st_mtime) if run.exists() else []
    chunks = sorted(caches[-1].glob("*.npy"), key=lambda p: p.stat().st_mtime) if caches else []
    best = run / "best.pt"
    trained = best.exists() and (not chunks or best.stat().st_mtime >= chunks[-1].stat().st_mtime)

    # 1. features
    done = len(chunks)
    if not chunks:
        out.append("1) Xususiyatlarni hisoblash: hali boshlanmagan")
    else:
        pct = 100 * done / total if total else 100
        line = f"1) Xususiyatlarni hisoblash: {done}/{total} qism ({pct:.0f}%), boshlangan {hhmm(chunks[0].stat().st_mtime - 100)}"
        if done < total:
            recent = [c.stat().st_mtime for c in chunks[-6:]]
            step = (recent[-1] - recent[0]) / max(1, len(recent) - 1) if len(recent) > 1 else 100.0
            eta = chunks[-1].stat().st_mtime + step * (total - done)
            idle = time.time() - chunks[-1].stat().st_mtime
            line += f"\n   har qism ~{step:.0f} s; tugashi taxminan {hhmm(eta)}"
            if idle > 3 * step + 60:
                line += f"\n   DIQQAT: {idle / 60:.0f} daqiqadan beri yangi qism yo'q — jarayon to'xtagan bo'lishi mumkin"
        else:
            line += " — tayyor"
        out.append(line)

    # 2. head
    if trained:
        log = json.loads((run / "train_log.json").read_text(encoding="utf-8")) if (run / "train_log.json").exists() else {}
        b = log.get("best", {})
        out.append(f"2) Klassifikatorni o'qitish: tayyor ({hhmm(best.stat().st_mtime)}). Eng yaxshi epoxa {b.get('epoch', '?')}: "
                   f"dala val accuracy {b.get('field_val_acc', '?')}, macro-F1 {b.get('field_val_macro_f1', '?')}; "
                   f"butun val accuracy {b.get('val_acc', '?')}")
    elif done >= total and total:
        out.append("2) Klassifikatorni o'qitish: ketmoqda (1–3 daqiqa)")
    else:
        out.append("2) Klassifikatorni o'qitish: navbatda")

    # 3–5. calibrate / evaluate / export
    cal, ev = run / "calibration.json", run / "eval.json"
    model = ML / "models" / f"model_v{version}.onnx"
    fresh = lambda p: p.exists() and trained and p.stat().st_mtime >= best.stat().st_mtime  # noqa: E731
    if fresh(cal):
        c = json.loads(cal.read_text(encoding="utf-8"))
        out.append(f"3) Kalibrlash: tayyor — temperature {c.get('temperature')}, ECE {c.get('ece_before')} -> {c.get('ece_after')}")
    else:
        out.append("3) Kalibrlash: " + ("ketmoqda (~6 daqiqa)" if trained else "navbatda"))
    if fresh(ev):
        e = json.loads(ev.read_text(encoding="utf-8"))
        vf = e.get("val_field", {})
        out.append(f"4) Baholash: tayyor — dala val: accuracy {vf.get('accuracy')}, macro-F1 {vf.get('macro_f1')}; "
                   f"field_test: {e.get('field_test', {}).get('images', 0)} rasm (docs/MODEL_EVAL.md)")
    else:
        out.append("4) Baholash: " + ("ketmoqda (~6 daqiqa)" if fresh(cal) else "navbatda"))
    if fresh(model):
        out.append(f"5) ONNX eksport: tayyor — {model.relative_to(ML.parent)} ({model.stat().st_size / 2**20:.1f} MB)")
    else:
        out.append("5) ONNX eksport: " + ("ketmoqda" if fresh(ev) else "navbatda"))
    out += ["", "Hammasi tayyor — model backend'ga ulanadi." if fresh(model) else "Yangilash: python ml/scripts/train_status.py --watch"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, default=ML / "runs" / "latest")
    ap.add_argument("--views", type=int, default=2)
    ap.add_argument("--version", default="0.1")
    ap.add_argument("--watch", action="store_true")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    while True:
        text = "\n".join(status(args.run, args.views, args.version))
        if args.watch:
            os.system("cls" if os.name == "nt" else "clear")  # noqa: S605
        print(text, flush=True)
        if not args.watch:
            return 0
        time.sleep(30)


if __name__ == "__main__":
    sys.exit(main())
