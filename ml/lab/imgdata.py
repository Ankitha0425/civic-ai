"""Image data with several independent sources, and the evaluation protocols built on them.

Sources (see docs/DATA_SOURCES.md):
  hf_pothole  Hugging Face Arpitraj01/Pothole_classification  (MIT)       severity none/low/medium/severe, potholes only
  hf_garbage  Hugging Face Akhila-9849/Garbage_Bin_overflow_images (CC BY 4.0)  garbage only
  pune        Mendeley "Urban Civic Issues Image Dataset" (CC BY 4.0)    pothole / garbage / plain road / non-garbage, a sample of 350 each

T1 (issue type) labels: road_damage, garbage, no_issue.   T2 (pothole severity) uses only hf_pothole (the only source with severity).

Why several protocols? With one source per class a model can win by recognising a dataset's camera style, so 100% proves little.
  pooled        every source mixed, split into train/val/test inside each (source, class): in-distribution, larger test set
  HF_to_Pune    train and validate on the Hugging Face photos only, test on ALL Pune photos: a different source, a harder and more honest test
  Pune_to_HF    the reverse
The cross-source protocols are the ones to quote as "does it generalise to photos it has never seen from another source".
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd

import image_experiments as ie
from lab.util import RAW, SEED

PUNE = RAW / "pune"
PUNE_T1 = {"pothole": "road_damage", "garbage": "garbage", "plain_road": "no_issue", "non_garbage": "no_issue"}


def build_multi() -> pd.DataFrame:
    """One row per photo: path (relative to data/raw), source, t1, sev (T2 label or None), group, split (pooled protocol)."""
    hf = ie.build_frame()  # fixed, group-aware split of the Hugging Face photos (blocks of consecutive photo numbers stay together)
    hf = hf.assign(source=np.where(hf["src"] == "pothole", "hf_pothole", "hf_garbage"))[["path", "source", "t1", "sev", "group", "split"]]
    rows = []
    mf = PUNE / "manifest.csv"
    if mf.exists():
        m = pd.read_csv(mf)
        for lab in PUNE_T1:
            for i, r in enumerate(m[m["label"] == lab].sort_values("file").itertuples()):
                rows.append({"path": r.file, "source": "pune", "t1": PUNE_T1[lab], "sev": None, "group": f"pune-{lab}-{i // 3}", "pune_label": lab})
    pu = pd.DataFrame(rows)
    if len(pu):
        rng = np.random.default_rng(SEED)
        split = {}
        for lab, g in pu.groupby("pune_label"):  # 70/15/15 per class, whole groups only (3 consecutive photos share a group, a cheap guard against near-duplicates)
            groups = g["group"].unique()
            rng.shuffle(groups)
            n = len(groups)
            for j, gr in enumerate(groups):
                split[gr] = "train" if j < 0.7 * n else "val" if j < 0.85 * n else "test"
        pu["split"] = pu["group"].map(split)
        pu = pu.drop(columns=["pune_label"])
    df = pd.concat([hf.assign(group=hf["group"].astype(str)), pu], ignore_index=True)
    return df


def protocols(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {"T1_pooled": df.copy()}
    has_pune = (df["source"] == "pune").any()
    if has_pune:
        a = df.copy()
        is_hf = a["source"] != "pune"
        a["split"] = np.where(is_hf, np.where(a["split"] == "val", "val", "train"), "test")
        out["T1_HF_to_Pune"] = a
        b = df.copy()
        is_pu = b["source"] == "pune"
        b["split"] = np.where(is_pu, np.where(b["split"] == "val", "val", "train"), "test")
        out["T1_Pune_to_HF"] = b
    return out


def summary(df: pd.DataFrame) -> dict:
    return {"photos": len(df), "by_source": df["source"].value_counts().to_dict(), "t1_by_source": {s: g["t1"].value_counts().to_dict() for s, g in df.groupby("source")},
            "pooled_splits": df["split"].value_counts().to_dict()}


def _abs(p: str) -> Path:
    return RAW / re.sub(r"\\", "/", p)
