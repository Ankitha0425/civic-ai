"""Shared paths/env helpers for the ML experiments. Secrets are read from ../.env and never printed."""
import os
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "ml"
RAW = ROOT / "data" / "raw"
# CIVIC_RESULTS_DIR lets a second machine (the GPU box) write to its own folder, so its results never mix with the CPU/Groq ones.
OUT = ML / os.environ.get("CIVIC_RESULTS_DIR", "results")
OUT.mkdir(parents=True, exist_ok=True)
SEED = 42


def load_env() -> None:
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def seed_everything(seed: int = SEED) -> None:
    random.seed(seed)
    try:
        import numpy as np
        np.random.seed(seed)
        import torch
        torch.manual_seed(seed)
    except ImportError:
        pass
