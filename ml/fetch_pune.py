"""Download a stratified SAMPLE of the Pune civic-issues image dataset (a third, independent photo source).

Dataset : "Urban Civic Issues Image Dataset: Potholes and Garbage (QR4Change)", Vishwakarma Institute of Information Technology, Pune.
Source  : https://data.mendeley.com/datasets/zndzygc3p3  (DOI 10.17632/zndzygc3p3.2)   Licence: CC BY 4.0 (credit the authors; changes are indicated below)
Content : 1,004 pothole + 1,962 plain-road photos, 712 garbage-dump + 1,259 non-garbage photos, collected in Pune (open repositories, government
          portals, on-field surveys). Not Bengaluru, but a real Indian urban scene set made for exactly this civic use case.
Changes : we keep a seeded random sample per folder, skip videos and files over 12 MB, and re-save each photo as a JPEG with its short side at most 512 px.
Safety  : files are untrusted. Each one is only decoded and verified with Pillow, then re-encoded; nothing is executed.

Usage (from ml/):  python fetch_pune.py [--per-class 350]
Writes data/raw/pune/<label>/NNNN.jpg and data/raw/pune/manifest.csv (original name, sha256 of the original, label).
"""
import argparse
import csv
import hashlib
import random
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import httpx
from PIL import Image

from common import RAW, SEED

API = "https://data.mendeley.com/public-api/datasets/zndzygc3p3"
OUT = RAW / "pune"
# The API lists folders by id only. They are told apart by their published sizes (see the dataset description) and checked by eye.
LABEL_BY_COUNT = {1259: "non_garbage", 1004: "pothole", 713: "garbage", 1962: "plain_road"}
MAX_BYTES = 12 * 1024 * 1024
SHORT = 512


def fetch_one(c: httpx.Client, item: dict, label: str, idx: int) -> dict | None:
    url = item["content_details"]["download_url"]
    for _ in range(3):
        try:
            r = c.get(url, timeout=60, follow_redirects=True)
            if r.status_code == 200 and r.content:
                break
        except httpx.HTTPError:
            continue
    else:
        return None
    data = r.content
    try:
        with Image.open(BytesIO(data)) as im:
            im.verify()
        with Image.open(BytesIO(data)) as im:
            im = im.convert("RGB")
            w, h = im.size
            s = min(1.0, SHORT / min(w, h))
            if s < 1.0:
                im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
            d = OUT / label
            d.mkdir(parents=True, exist_ok=True)
            path = d / f"{idx:04d}.jpg"
            im.save(path, "JPEG", quality=88)
    except Exception:  # noqa: BLE001  a corrupt or non-image file is skipped, never trusted
        return None
    return {"label": label, "file": f"pune/{label}/{idx:04d}.jpg", "original_name": item["filename"], "sha256_original": hashlib.sha256(data).hexdigest(), "bytes_original": len(data)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-class", type=int, default=350)
    a = ap.parse_args()
    meta = httpx.get(API, timeout=60).json()
    lic = meta.get("data_licence", {})
    print("licence:", lic.get("url"), "| authors:", ", ".join(f"{x.get('first_name', '')} {x.get('last_name', '')}".strip() for x in meta.get("contributors", [])[:4]), "...")
    by_folder: dict[str, list] = {}
    for f in meta["files"]:
        if f["content_details"]["content_type"].startswith("image/") and f["size"] <= MAX_BYTES:
            by_folder.setdefault(f["folder_id"], []).append(f)
    counts = {fid: sum(1 for f in meta["files"] if f["folder_id"] == fid) for fid in by_folder}
    rng = random.Random(SEED)
    jobs = []
    for fid, n in counts.items():
        label = LABEL_BY_COUNT.get(n)
        if label is None:
            print("unknown folder size", n, "skipped")
            continue
        items = sorted(by_folder[fid], key=lambda f: f["id"])
        rng.shuffle(items)
        for i, it in enumerate(items[: a.per_class]):
            jobs.append((it, label, i))
        print(f"{label:12} folder has {n} files, {len(items)} usable (<= 12 MB); sampling {min(a.per_class, len(items))}")
    rows = []
    with httpx.Client() as c, ThreadPoolExecutor(8) as ex:
        for res in ex.map(lambda j: fetch_one(c, *j), jobs):
            if res:
                rows.append(res)
    rows.sort(key=lambda r: r["file"])
    with (OUT / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    from collections import Counter
    print("downloaded and verified:", dict(Counter(r["label"] for r in rows)), "of", len(jobs), "requested")


if __name__ == "__main__":
    main()
