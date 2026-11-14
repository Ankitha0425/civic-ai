"""Fine-tune a multilingual transformer on the SYNTHETIC complaint text and compare it with TF-IDF and the zero-shot LLM.

Same data, same splits, same metrics as text_experiments.py (code-mixed Hinglish/Kanglish held out as the OOD test), so the
numbers go in one table. Writes results_gpu/text_bert_results.json. Synthetic data caveat applies, exactly as in the report.

Usage (from ml/):  python gpu/finetune_text_bert.py --models xlm-roberta-base google/muril-base-cased --epochs 6
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("CIVIC_RESULTS_DIR", "results_gpu")

import numpy as np  # noqa: E402
import torch  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402
from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup  # noqa: E402

import text_experiments as te  # noqa: E402
from common import OUT, SEED, seed_everything  # noqa: E402


def splits():
    rows = [json.loads(line) for line in te.SYNTH.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if not (r["label"] in ("other", "unclear") and te.leaks(r["text"]))]
    ids = {c: i for i, c in enumerate(te.CATEGORIES)}
    pool = [r for r in rows if r["style"] in te.TRAIN_STYLES]
    ood = [r for r in rows if r["style"] in te.OOD_STYLES]
    X, y = [r["text"] for r in pool], np.array([ids[r["label"]] for r in pool])
    Xtr, Xtmp, ytr, ytmp = train_test_split(X, y, test_size=0.4, stratify=y, random_state=SEED)
    Xva, Xte, yva, yte = train_test_split(Xtmp, ytmp, test_size=0.5, stratify=ytmp, random_state=SEED)
    return (Xtr, ytr), (Xva, yva), (Xte, yte), ([r["text"] for r in ood], np.array([ids[r["label"]] for r in ood]))


@torch.no_grad()
def predict(model, tok, texts, dev, bs=64):
    model.eval()
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i + bs], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
        out.append(torch.softmax(model(**enc).logits.float(), -1).cpu().numpy())
    return np.concatenate(out)


def run(model_id: str, epochs: int, lr: float, bs: int, data) -> dict:
    (Xtr, ytr), (Xva, yva), (Xte, yte), (Xood, yood) = data
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForSequenceClassification.from_pretrained(model_id, num_labels=len(te.CATEGORIES)).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * ((len(Xtr) + bs - 1) // bs)
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)
    idx = np.arange(len(Xtr))
    best, best_state, t0 = (-1.0, 0), None, time.time()
    for ep in range(epochs):
        model.train()
        np.random.default_rng(SEED + ep).shuffle(idx)
        for i in range(0, len(idx), bs):
            b = idx[i:i + bs]
            enc = tok([Xtr[j] for j in b], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
            loss = model(**enc, labels=torch.tensor(ytr[b]).to(dev)).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
        from sklearn.metrics import f1_score
        f1 = f1_score(yva, predict(model, tok, Xva, dev).argmax(1), average="macro")
        print(f"  {model_id} epoch {ep + 1}/{epochs} val macro-F1 {f1:.4f}", flush=True)
        if f1 > best[0]:
            best = (f1, ep + 1)
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    train_s = time.time() - t0
    model.load_state_dict(best_state)
    t1 = time.time()
    pt, po = predict(model, tok, Xte, dev), predict(model, tok, Xood, dev)
    ms = 1000 * (time.time() - t1) / (len(Xte) + len(Xood))
    res = {"model": model_id, "params_m": round(sum(p.numel() for p in model.parameters()) / 1e6, 1), "epochs": epochs, "best_epoch": best[1],
           "val_macro_f1": round(float(best[0]), 4), "train_seconds": round(train_s, 1), "ms_per_text": round(ms, 2),
           "device": torch.cuda.get_device_name(0) if dev == "cuda" else "cpu",
           "test_iid": te.metrics(yte, pt.argmax(1)), "test_ood": te.metrics(yood, po.argmax(1))}
    print(f"  {model_id}: iid acc {res['test_iid']['accuracy']} | ood acc {res['test_ood']['accuracy']} | {train_s:.0f}s train", flush=True)
    del model
    torch.cuda.empty_cache()
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["xlm-roberta-base", "google/muril-base-cased"])
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--lr", type=float, default=3e-5)
    ap.add_argument("--bs", type=int, default=32)
    a = ap.parse_args()
    seed_everything()
    data = splits()
    print("sizes: train", len(data[0][0]), "val", len(data[1][0]), "iid", len(data[2][0]), "ood", len(data[3][0]), flush=True)
    results = {"data": "SYNTHETIC (LLM-generated)", "seed": SEED, "runs": []}
    for m in a.models:
        try:
            results["runs"].append(run(m, a.epochs, a.lr, a.bs, data))
        except Exception as e:  # noqa: BLE001  one model failing (gated/offline) must not lose the others
            print(f"  {m} FAILED: {type(e).__name__}: {str(e)[:200]}", flush=True)
            results["runs"].append({"model": m, "error": f"{type(e).__name__}: {str(e)[:200]}"})
        (OUT / "text_bert_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("wrote", OUT / "text_bert_results.json")


if __name__ == "__main__":
    main()
