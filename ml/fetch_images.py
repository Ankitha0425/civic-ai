"""Download the public image datasets used for the image experiments (reproducible, hash-logged).

Sources (all on Hugging Face):
  Arpitraj01/Pothole_classification   MIT        386 road photos labelled none/low/medium/severe
  Akhila-9849/Garbage_Bin_overflow_images  CC-BY-4.0  1974 overflowing-bin photos (we sample 400)

Files are treated as untrusted: each one is opened and verified with Pillow, then stored; nothing is executed.
Usage: python ml/fetch_images.py
"""
import csv
import hashlib
import random
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import httpx
from PIL import Image

from common import RAW, SEED

HF = "https://huggingface.co"
OUT = RAW / "hf"
POTHOLE = "Arpitraj01/Pothole_classification"
GARBAGE = "Akhila-9849/Garbage_Bin_overflow_images"
N_GARBAGE = 400


def listing(ds: str) -> list[str]:
    r = httpx.get(f"{HF}/api/datasets/{ds}", timeout=60, follow_redirects=True)
    r.raise_for_status()
    return sorted(s["rfilename"] for s in r.json()["siblings"] if s["rfilename"].lower().endswith((".jpg", ".jpeg", ".png")))


def fetch(args) -> dict | None:
    ds, rel = args
    dest = OUT / ds.replace("/", "__") / rel
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            r = httpx.get(f"{HF}/datasets/{ds}/resolve/main/{rel}", timeout=60, follow_redirects=True)
            r.raise_for_status()
            Image.open(BytesIO(r.content)).verify()  # reject anything that is not a real image
            dest.write_bytes(r.content)
        except Exception as e:  # noqa: BLE001
            print("skip", ds, rel, type(e).__name__)
            return None
    data = dest.read_bytes()
    return {"source": ds, "rel": rel, "path": str(dest.relative_to(RAW)), "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pot = [(POTHOLE, f) for f in listing(POTHOLE)]
    gar_all = listing(GARBAGE)
    gar = [(GARBAGE, f) for f in random.Random(SEED).sample(gar_all, min(N_GARBAGE, len(gar_all)))]
    jobs = pot + gar
    print(f"downloading {len(pot)} pothole + {len(gar)} garbage images")
    with ThreadPoolExecutor(8) as ex:
        rows = [r for r in ex.map(fetch, jobs) if r]
    with open(OUT / "images_manifest.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "rel", "path", "sha256", "bytes"])
        w.writeheader()
        w.writerows(rows)
    print(f"stored {len(rows)} images, {sum(r['bytes'] for r in rows) / 1e6:.1f} MB; manifest: {OUT / 'images_manifest.csv'}")


if __name__ == "__main__":
    main()
