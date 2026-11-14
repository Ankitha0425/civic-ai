"""TEXT SUITE: classic ML -> embeddings -> fine-tuned transformers (DistilBERT, XLM-R, MuRIL, IndicBERT, mDeBERTa) -> LoRA LLM
-> zero-shot LLM -> confidence-gated hybrids, all on the SAME splits, with loss curves, learning curves, calibration,
confusion matrices, cost-vs-accuracy and gain-vs-baseline graphs.

DATA IS SYNTHETIC (LLM-written complaints, see ml/text_experiments.py). In-style test = same writing styles as training;
"code-mixed" test = Hinglish/Kanglish, never seen in training. Scores on synthetic text are optimistic; say so in any report.

Usage (from ml/):  python lab/text_suite.py [--smoke] [--seeds 3] [--epochs 8] [--lora-model Qwen/Qwen2.5-1.5B-Instruct]
The zero-shot LLM row and the hybrids read results_lab/llm_text_cache.json (filled by gpu/local_llm.py); they are skipped if missing.
"""
import argparse
import json
import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression, RidgeClassifier, SGDClassifier  # noqa: E402
from sklearn.metrics import f1_score, log_loss  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402
from sklearn.naive_bayes import ComplementNB  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

from lab import plots  # noqa: E402
from lab.util import (OUT, SEED, Timer, cls_metrics, device, device_name, ece, errors_dump, hybrid_eval, load_json, log,  # noqa: E402
                      mean_std, save_json, seed_all, softmax)

import text_experiments as te  # noqa: E402  (data helpers: SYNTH, leaks, CATEGORIES, TRAIN_STYLES, OOD_STYLES)

NAMES = te.CATEGORIES
IDS = {c: i for i, c in enumerate(NAMES)}
FINETUNE_MODELS = [  # (hf id, label, learning rate)
    ("distilbert-base-multilingual-cased", "DistilBERT-multilingual", 5e-5),
    ("xlm-roberta-base", "XLM-R base", 3e-5),
    ("google/muril-base-cased", "MuRIL base", 3e-5),
    ("ai4bharat/IndicBERTv2-MLM-only", "IndicBERT v2", 3e-5),
    ("microsoft/mdeberta-v3-base", "mDeBERTa-v3 base", 2e-5),
]
EMBED_MODELS = [  # (hf id, label, text prefix)
    ("sentence-transformers/LaBSE", "LaBSE", ""),
    ("intfloat/multilingual-e5-base", "multilingual-E5", "query: "),
    ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", "MiniLM-multilingual", ""),
]


# ------------------------------------------------------------------ data
def get_splits():
    rows = [json.loads(line) for line in te.SYNTH.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if not (r["label"] in ("other", "unclear") and te.leaks(r["text"]))]
    pool = [r for r in rows if r["style"] in te.TRAIN_STYLES]
    ood = [r for r in rows if r["style"] in te.OOD_STYLES]
    X, y = [r["text"] for r in pool], np.array([IDS[r["label"]] for r in pool])
    Xtr, Xtmp, ytr, ytmp = train_test_split(X, y, test_size=0.4, stratify=y, random_state=SEED)
    Xva, Xte, yva, yte = train_test_split(Xtmp, ytmp, test_size=0.5, stratify=ytmp, random_state=SEED)
    return {"Xtr": Xtr, "ytr": ytr, "Xva": Xva, "yva": yva, "Xte": Xte, "yte": yte,
            "Xood": [r["text"] for r in ood], "yood": np.array([IDS[r["label"]] for r in ood])}


class Board:
    """Collects every model's metrics, probabilities and curves in one place."""

    def __init__(self, d):
        self.d, self.R, self.P, self.hist = d, {}, {}, {}

    def add(self, name, family, stage, pv, pt, po, ms, train_s=None, params_m=None, extra=None):
        d = self.d
        e, bins = ece(po, d["yood"])
        self.R[name] = {"family": family, "stage": stage, "val_macro_f1": round(float(f1_score(d["yva"], pv.argmax(1), average="macro")), 4),
                        "iid": cls_metrics(d["yte"], pt.argmax(1), NAMES), "ood": cls_metrics(d["yood"], po.argmax(1), NAMES),
                        "ms_per_text": round(float(ms), 3), "train_seconds": None if train_s is None else round(float(train_s), 1),
                        "params_m": params_m, "ece_ood": e, "calibration_ood": bins} | (extra or {})
        self.P[name] = (pv, pt, po)
        log(f"  {name:38} iid {self.R[name]['iid']['accuracy']:.3f} | code-mixed {self.R[name]['ood']['accuracy']:.3f} | F1(ood) {self.R[name]['ood']['macro_f1']:.3f}")


def proba(model, X):
    if hasattr(model, "predict_proba"):
        return model.predict_proba(X)
    return softmax(np.asarray(model.decision_function(X)) * 4.0)


# ------------------------------------------------------------------ stage A: classic
def stage_classic(B: Board, smoke: bool):
    d = B.d
    log("\n== Stage A: classic ML on TF-IDF ==")
    grids = {
        "logreg": (lambda c: LogisticRegression(C=c, max_iter=4000), (1, 20) if smoke else (1, 5, 20, 100)),
        "ridge (linear regression on one-hot)": (lambda a: RidgeClassifier(alpha=a), (0.3, 1) if smoke else (0.1, 0.3, 1, 3)),
        "linear SVM": (lambda c: LinearSVC(C=c), (0.3, 1) if smoke else (0.1, 0.3, 1, 3)),
        "complement NB": (lambda a: ComplementNB(alpha=a), (0.1, 1) if smoke else (0.03, 0.1, 0.3, 1)),
        "SGD (log loss)": (lambda a: SGDClassifier(loss="log_loss", alpha=a, max_iter=60, random_state=SEED), (1e-5, 1e-4) if smoke else (1e-6, 1e-5, 1e-4)),
        "random forest": (lambda n: RandomForestClassifier(n_estimators=n, random_state=SEED, n_jobs=-1), (100,) if smoke else (200, 400)),
    }
    vecs = {"word": TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True), "char": TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)}
    for kind, vec in vecs.items():
        Xtr = vec.fit_transform(d["Xtr"])
        Xs = {k: vec.transform(d[k]) for k in ("Xva", "Xte", "Xood")}
        for mname, (mk, grid) in grids.items():
            if mname == "random forest" and kind == "char":
                continue  # 5-gram character features make forests slow and add nothing here
            best = None
            with Timer() as tt:
                for p in grid:
                    m = mk(p).fit(Xtr, d["ytr"])
                    f1 = f1_score(d["yva"], m.predict(Xs["Xva"]), average="macro")
                    if best is None or f1 > best[0]:
                        best = (f1, p, m)
            m = best[2]
            t0 = time.time()
            pv, pt, po = (proba(m, Xs[k]) for k in ("Xva", "Xte", "Xood"))
            ms = 1000 * (time.time() - t0) / (len(d["Xva"]) + len(d["Xte"]) + len(d["Xood"]))
            B.add(f"{kind} | {mname}", "classic", "classic", pv, pt, po, ms, tt.s, extra={"best_param": best[1]})

    # learning curves: metric vs share of training data (3 random subsamples each)
    log("  learning curves ...")
    fracs = (0.1, 0.5, 1.0) if smoke else (0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1.0)
    lc_acc, lc_tr, lc_va = {}, {}, {}
    for kind, vec in vecs.items():
        Xall = vec.transform(d["Xtr"])
        Xva, Xood = vec.transform(d["Xva"]), vec.transform(d["Xood"])
        for lab, mk, p in (("logreg", lambda c: LogisticRegression(C=c, max_iter=3000), B.R[f"{kind} | logreg"]["best_param"]),
                           ("ridge", lambda a: RidgeClassifier(alpha=a), B.R[f"{kind} | ridge (linear regression on one-hot)"]["best_param"])):
            acc_m, acc_s, trl, val = [], [], [], []
            for f in fracs:
                accs, tl, vl = [], [], []
                for s in range(2 if smoke else 3):
                    rng = np.random.default_rng(SEED + s)
                    idx = rng.choice(len(d["Xtr"]), max(14, int(f * len(d["Xtr"]))), replace=False)
                    if len(set(d["ytr"][idx])) < len(NAMES):
                        idx = np.unique(np.concatenate([idx, [int(np.where(d["ytr"] == c)[0][0]) for c in range(len(NAMES))]]))
                    m = mk(p).fit(Xall[idx], d["ytr"][idx])
                    accs.append(float((m.predict(Xood) == d["yood"]).mean()))
                    if lab == "logreg":
                        tl.append(log_loss(d["ytr"][idx], m.predict_proba(Xall[idx]), labels=range(len(NAMES))))
                        vl.append(log_loss(d["yva"], m.predict_proba(Xva), labels=range(len(NAMES))))
                acc_m.append(float(np.mean(accs)))
                acc_s.append(float(np.std(accs)))
                if lab == "logreg":
                    trl.append(float(np.mean(tl)))
                    val.append(float(np.mean(vl)))
            lc_acc[f"{kind} {lab}"] = {"frac": list(fracs), "mean": acc_m, "std": acc_s}
            if lab == "logreg":
                lc_tr[f"{kind} train log-loss"] = {"frac": list(fracs), "mean": trl, "std": [0] * len(fracs)}
                lc_va[f"{kind} validation log-loss"] = {"frac": list(fracs), "mean": val, "std": [0] * len(fracs)}
    B.learning = {"acc": lc_acc, "loss": lc_tr | lc_va}

    # epoch-by-epoch loss curve of a linear model trained with SGD (a real "training curve" for classic ML)
    log("  SGD epoch curve ...")
    vec = vecs["char"]
    Xtr, Xva = vec.transform(d["Xtr"]), vec.transform(d["Xva"])
    sgd = SGDClassifier(loss="log_loss", alpha=1e-5, learning_rate="constant", eta0=0.05, random_state=SEED)
    h = {"train_loss": [], "val_loss": [], "val_acc": []}
    rng = np.random.default_rng(SEED)
    for _ in range(8 if smoke else 40):
        idx = rng.permutation(len(d["Xtr"]))
        sgd.partial_fit(Xtr[idx], d["ytr"][idx], classes=np.arange(len(NAMES)))
        h["train_loss"].append(float(log_loss(d["ytr"], sgd.predict_proba(Xtr), labels=range(len(NAMES)))))
        pv = sgd.predict_proba(Xva)
        h["val_loss"].append(float(log_loss(d["yva"], pv, labels=range(len(NAMES)))))
        h["val_acc"].append(float((pv.argmax(1) == d["yva"]).mean()))
    B.hist["SGD logistic (char TF-IDF)"] = h


# ------------------------------------------------------------------ stage B: embeddings + LR
def _hf(cls, mid, **kw):
    try:
        return cls.from_pretrained(mid, **kw)
    except TypeError:
        if "dtype" in kw:
            kw["torch_dtype"] = kw.pop("dtype")
        return cls.from_pretrained(mid, **kw)


def embed(mid: str, texts: list[str], prefix: str, bs: int = 64):
    import torch
    from transformers import AutoModel, AutoTokenizer
    dev = device()
    tok, model = AutoTokenizer.from_pretrained(mid), _hf(AutoModel, mid).to(dev).eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(texts), bs):
            enc = tok([prefix + t for t in texts[i:i + bs]], padding=True, truncation=True, max_length=128, return_tensors="pt").to(dev)
            h = model(**enc).last_hidden_state
            m = enc["attention_mask"].unsqueeze(-1).float()
            v = (h * m).sum(1) / m.sum(1).clamp(min=1)
            out.append(torch.nn.functional.normalize(v, dim=-1).float().cpu().numpy())
    return np.concatenate(out)


def stage_embeddings(B: Board, models):
    d = B.d
    log("\n== Stage B: frozen sentence embeddings + logistic regression ==")
    for mid, label, prefix in models:
        try:
            with Timer() as te_:
                E = {k: embed(mid, d[k], prefix) for k in ("Xtr", "Xva", "Xte", "Xood")}
            best = None
            for c in (0.3, 1, 3, 10, 30):
                m = LogisticRegression(C=c, max_iter=4000).fit(E["Xtr"], d["ytr"])
                f1 = f1_score(d["yva"], m.predict(E["Xva"]), average="macro")
                if best is None or f1 > best[0]:
                    best = (f1, c, m)
            n = len(d["Xva"]) + len(d["Xte"]) + len(d["Xood"])
            B.add(f"{label} embeddings + logreg", "embedding", "embedding", *(best[2].predict_proba(E[k]) for k in ("Xva", "Xte", "Xood")),
                  ms=1000 * te_.s / (n + len(d["Xtr"])), train_s=te_.s, extra={"best_param": best[1], "model_id": mid})
        except Exception as e:  # noqa: BLE001  gated/offline model must not stop the suite
            log(f"  {label} FAILED: {type(e).__name__}: {str(e)[:150]}")
            B.R.setdefault("_failed", {})[label] = f"{type(e).__name__}: {str(e)[:150]}"


# ------------------------------------------------------------------ stage C/D: fine-tuning (full and LoRA)
def finetune_hf(mid: str, d: dict, seed: int, epochs: int, lr: float, bs: int, lora: bool = False, load_4bit: bool = False, max_len: int = 128):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup
    seed_all(seed)
    dev = device()
    tok = AutoTokenizer.from_pretrained(mid)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    kw = {"num_labels": len(NAMES)}
    bf16 = dev == "cuda" and torch.cuda.is_bf16_supported()
    # full fine-tuning loads in float32 on purpose: transformers 5 keeps the checkpoint dtype and mDeBERTa ships in fp16 (NaN loss).
    kw["dtype"] = torch.float32
    if lora:
        kw["dtype"] = torch.bfloat16 if bf16 else torch.float32
        if load_4bit:
            from transformers import BitsAndBytesConfig
            kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16)
            kw["device_map"] = "auto"
    model = _hf(AutoModelForSequenceClassification, mid, **kw)
    model.config.pad_token_id = tok.pad_token_id
    if lora:
        from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
        if load_4bit:
            model = prepare_model_for_kbit_training(model)
        model = get_peft_model(model, LoraConfig(task_type="SEQ_CLS", r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear"))
    if not (lora and load_4bit):
        model = model.to(dev)
    params_m = round(sum(p.numel() for p in model.parameters()) / 1e6, 1)
    trainable_m = round(sum(p.numel() for p in model.parameters() if p.requires_grad) / 1e6, 2)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.01)
    steps = epochs * ((len(d["Xtr"]) + bs - 1) // bs)
    sched = get_linear_schedule_with_warmup(opt, int(0.1 * steps), steps)

    def enc(texts):
        return tok(texts, padding=True, truncation=True, max_length=max_len, return_tensors="pt").to(dev)

    def logits_of(texts, b=64):
        model.eval()
        out = []
        with torch.no_grad():
            for i in range(0, len(texts), b):
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=bf16):
                    out.append(model(**enc(texts[i:i + b])).logits.float().cpu().numpy())
        return np.concatenate(out)

    hist = {"train_loss": [], "val_loss": [], "val_acc": [], "val_f1": [], "epoch_seconds": []}
    best, best_state = (-1.0, 0), None
    ytr = d["ytr"]
    t_train = time.time()
    for ep in range(epochs):
        t0 = time.time()
        model.train()
        order = np.random.default_rng(seed * 1000 + ep).permutation(len(d["Xtr"]))
        tot = 0.0
        for i in range(0, len(order), bs):
            b = order[i:i + bs]
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=bf16):
                loss = model(**enc([d["Xtr"][j] for j in b]), labels=torch.tensor(ytr[b]).to(model.device)).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            tot += float(loss.item()) * len(b)
        lv = logits_of(d["Xva"])
        pv = softmax(lv)
        f1 = float(f1_score(d["yva"], pv.argmax(1), average="macro"))
        hist["train_loss"].append(tot / len(order))
        hist["val_loss"].append(float(log_loss(d["yva"], pv, labels=range(len(NAMES)))))
        hist["val_acc"].append(float((pv.argmax(1) == d["yva"]).mean()))
        hist["val_f1"].append(f1)
        hist["epoch_seconds"].append(time.time() - t0)
        log(f"    [{mid.split('/')[-1]} seed{seed}] epoch {ep + 1}/{epochs} train {hist['train_loss'][-1]:.3f} val {hist['val_loss'][-1]:.3f} acc {hist['val_acc'][-1]:.3f}")
        if f1 > best[0]:
            best = (f1, ep + 1)
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items() if v.requires_grad or not lora} if not load_4bit else None
    train_s = time.time() - t_train
    if best_state is not None:
        model.load_state_dict(best_state, strict=False)
    t1 = time.time()
    pv, pt, po = (softmax(logits_of(d[k])) for k in ("Xva", "Xte", "Xood"))
    ms = 1000 * (time.time() - t1) / (len(d["Xva"]) + len(d["Xte"]) + len(d["Xood"]))
    del model, opt
    if dev == "cuda":
        torch.cuda.empty_cache()
    return {"pv": pv, "pt": pt, "po": po, "hist": hist, "ms": ms, "train_s": train_s, "params_m": params_m, "trainable_m": trainable_m, "best_epoch": best[1]}


def stage_finetune(B: Board, models, seeds: int, epochs: int, bs: int, lora: tuple | None, lora_4bit: bool):
    d = B.d
    log("\n== Stage C: fine-tuned transformers ==")
    jobs = [(mid, label, lr, False) for mid, label, lr in models]
    if lora:
        jobs.append((lora[0], f"LoRA {lora[0].split('/')[-1]}", 2e-4, True))
    for mid, label, lr, is_lora in jobs:
        runs = []
        try:
            for s in range(seeds):
                runs.append(finetune_hf(mid, d, s, 3 if is_lora else epochs, lr, 8 if is_lora else bs, lora=is_lora, load_4bit=lora_4bit))
        except Exception as e:  # noqa: BLE001
            log(f"  {label} FAILED: {type(e).__name__}: {str(e)[:200]}")
            B.R.setdefault("_failed", {})[label] = f"{type(e).__name__}: {str(e)[:200]}"
            continue
        r0 = runs[0]
        accs = {k: [float((r[p].argmax(1) == d[y]).mean()) for r in runs] for k, p, y in (("iid", "pt", "yte"), ("ood", "po", "yood"))}
        f1s = [float(f1_score(d["yood"], r["po"].argmax(1), average="macro")) for r in runs]
        B.add(f"{label}" + (" (LoRA)" if is_lora else " (fine-tuned)"), "finetuned", "finetuned", r0["pv"], r0["pt"], r0["po"], r0["ms"], r0["train_s"],
              params_m=r0["params_m"], extra={"model_id": mid, "trainable_params_m": r0["trainable_m"], "best_epoch": r0["best_epoch"], "lr": lr,
                                              "seeds": {"iid_acc": mean_std(accs["iid"]), "ood_acc": mean_std(accs["ood"]), "ood_macro_f1": mean_std(f1s)}})
        B.hist[label] = r0["hist"]


# ------------------------------------------------------------------ stage E: LLM + hybrids
def stage_llm(B: Board, cache_path):
    d = B.d
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    need = d["Xva"] + d["Xte"] + d["Xood"]
    ok = [t for t in need if t in cache and not cache[t].get("error")]
    log(f"\n== Stage E: zero-shot LLM ({len(ok)}/{len(need)} texts cached) ==")
    if len(ok) < len(need):
        log("  LLM cache incomplete: LLM row and hybrids skipped (run gpu/local_llm.py first)")
        B.llm_missing = len(need) - len(ok)
        return
    pred = lambda xs: np.array([IDS.get(cache[t]["category"], IDS["unclear"]) for t in xs])  # noqa: E731
    lv, lt, lo = pred(d["Xva"]), pred(d["Xte"]), pred(d["Xood"])
    lat = [cache[t]["latency"] for t in need if cache[t].get("latency")]
    oh = lambda a: np.eye(len(NAMES))[a]  # noqa: E731
    B.add("LLM zero-shot", "llm", "llm", oh(lv), oh(lt), oh(lo), 1000 * float(np.mean(lat)) if lat else 0.0, extra={"note": "latency measured on the machine that filled the cache"})
    B.llm = (lv, lt, lo)
    cands = sorted((k for k, v in B.R.items() if isinstance(v, dict) and v.get("stage") in ("classic", "embedding", "finetuned")),
                   key=lambda k: -B.R[k]["val_macro_f1"])[:4]
    for k in cands:
        pv, pt, po = B.P[k]
        h_iid = hybrid_eval(pt, lt, d["yte"], pv, lv, d["yva"], NAMES)
        h_ood = hybrid_eval(po, lo, d["yood"], pv, lv, d["yva"], NAMES)
        B.R[f"hybrid | {k}"] = {"family": "hybrid", "stage": "hybrid", "val_macro_f1": None, "iid": h_iid, "ood": h_ood, "local": k,
                               "ms_per_text": round(B.R[k]["ms_per_text"] + h_ood["llm_call_rate"] * B.R["LLM zero-shot"]["ms_per_text"], 3)}
        log(f"  hybrid | {k:32} iid {h_iid['accuracy']:.3f} (LLM {h_iid['llm_call_rate']:.0%}) | code-mixed {h_ood['accuracy']:.3f} (LLM {h_ood['llm_call_rate']:.0%})")


# ------------------------------------------------------------------ graphs
def make_figs(B: Board) -> list[str]:
    R = {k: v for k, v in B.R.items() if isinstance(v, dict) and "iid" in v}
    figs = []
    row = lambda k, split: {"name": k, "value": R[k][split]["accuracy"], "lo": R[k][split]["accuracy_ci95"][0], "hi": R[k][split]["accuracy_ci95"][1], "family": R[k]["family"]}  # noqa: E731
    base = "char | logreg"
    for split, label in (("iid", "same writing styles as training"), ("ood", "unseen code-mixed styles (Hinglish, Kanglish)")):
        figs.append(plots.bars_with_ci([row(k, split) for k in R], f"Text: accuracy, {label}", f"text_accuracy_{split}", baseline=base, xmin=0.5))
    if base in R:
        figs.append(plots.gain_chart([{"name": k, "value": R[k]["ood"]["accuracy"]} for k in R], base, f"Text: gain or loss vs {base}, code-mixed test", "text_gain_vs_baseline_ood"))
        figs.append(plots.gain_chart([{"name": k, "value": R[k]["iid"]["accuracy"]} for k in R], base, f"Text: gain or loss vs {base}, in-style test", "text_gain_vs_baseline_iid"))
    figs.append(plots.grouped_bars({k: {"in-style": R[k]["iid"]["accuracy"], "code-mixed": R[k]["ood"]["accuracy"]} for k in R},
                                   "Text: how much accuracy is lost on code-mixed text", "text_iid_vs_ood", ylim=(0.5, 1.02)))
    if B.hist:
        tr = {k: v for k, v in B.hist.items() if "SGD" not in k}
        if tr:
            figs.append(plots.loss_curves(tr, "Fine-tuned transformers: training curves (seed 0)", "text_loss_transformers"))
        sg = {k: v for k, v in B.hist.items() if "SGD" in k}
        if sg:
            figs.append(plots.loss_curves(sg, "Classic ML: SGD logistic regression, loss per epoch", "text_loss_classic_sgd"))
    if getattr(B, "learning", None):
        figs.append(plots.learning_curves(B.learning["acc"], "Classic ML: code-mixed accuracy vs amount of training data", "text_learning_curve_accuracy", "Code-mixed accuracy"))
        figs.append(plots.learning_curves(B.learning["loss"], "Classic ML: log-loss vs amount of training data (logistic regression)", "text_learning_curve_loss", "Log-loss"))
    best = sorted(R, key=lambda k: -R[k]["ood"]["accuracy"])[:6]
    figs.append(plots.confusion_grid({k: R[k]["ood"]["confusion"] for k in best}, NAMES, "Text: confusion matrices, code-mixed test (6 best models)", "text_confusion_best"))
    cal = {k: {"ece": R[k]["ece_ood"], "bins": R[k]["calibration_ood"]} for k in best[:5] if R[k].get("calibration_ood")}
    if cal:
        figs.append(plots.calibration_plot(cal, "Text: calibration on code-mixed test (closer to the diagonal = better)", "text_calibration"))
    pts = [{"name": k, "x": max(R[k]["ms_per_text"], 0.01), "y": R[k]["ood"]["accuracy"], "family": R[k]["family"]} for k in R]
    figs.append(plots.pareto(pts, "Text: accuracy vs cost per text (code-mixed test)", "text_cost_vs_accuracy"))
    for split in ("iid", "ood"):
        sw = {R[k]["local"].split(" | ")[-1]: {"points": R[k][split]["sweep"], "local": R[R[k]["local"]][split]["accuracy"], "llm": R["LLM zero-shot"][split]["accuracy"]}
              for k in R if k.startswith("hybrid | ")}
        if sw:
            figs.append(plots.hybrid_sweep(sw, f"Text hybrid: accuracy vs share of items sent to the LLM ({split})", f"text_hybrid_{split}"))
    return figs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="tiny and fast: checks the plumbing only")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=20)  # 8 epochs x ~10 steps under-trains the encoders on 296 texts (first lab run: XLM-R 85% vs 95% with 20 epochs)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--skip-finetune", action="store_true")
    ap.add_argument("--skip-embed", action="store_true")
    ap.add_argument("--lora-model", default="Qwen/Qwen2.5-1.5B-Instruct", help="'' to skip; use Qwen/Qwen2.5-7B-Instruct on a 24GB+ GPU")
    ap.add_argument("--lora-4bit", action="store_true")
    ap.add_argument("--llm-cache", default=str(OUT / "llm_text_cache.json"))
    a = ap.parse_args()
    seed_all()
    d = get_splits()
    log(f"text suite on {device_name()} | train {len(d['Xtr'])} val {len(d['Xva'])} in-style test {len(d['Xte'])} code-mixed test {len(d['Xood'])}")
    B = Board(d)
    stage_classic(B, a.smoke)
    ft = [("google/bert_uncased_L-2_H-128_A-2", "bert-tiny (smoke)", 1e-3)] if a.smoke else FINETUNE_MODELS
    if not a.skip_embed and not a.smoke:
        stage_embeddings(B, EMBED_MODELS)
    if not a.skip_finetune:
        stage_finetune(B, ft, 1 if a.smoke else a.seeds, 2 if a.smoke else a.epochs, a.bs, None if (a.smoke or not a.lora_model) else (a.lora_model,), a.lora_4bit)
    stage_llm(B, Path(a.llm_cache))
    figs = make_figs(B)
    best = max((k for k, v in B.R.items() if isinstance(v, dict) and v.get("stage") in ("classic", "embedding", "finetuned")), key=lambda k: B.R[k]["ood"]["accuracy"])
    pv, pt, po = B.P[best]
    errors_dump("text_best_model_codemixed", d["Xood"], d["yood"], po.argmax(1), NAMES)
    save_json("text_suite.json", {"meta": {"data": "SYNTHETIC (LLM-generated)", "device": device_name(), "sizes": {k: len(d[k]) for k in ("Xtr", "Xva", "Xte", "Xood")},
                                           "seeds": 1 if a.smoke else a.seeds, "epochs": a.epochs, "classes": NAMES, "best_local_model_on_codemixed": best,
                                           "llm_missing": getattr(B, "llm_missing", 0)},
                                  "results": B.R, "histories": B.hist, "learning_curves": getattr(B, "learning", {}), "figures": figs})
    log(f"\nwrote {OUT / 'text_suite.json'} and {len(figs)} figures in {OUT / 'figs'}")


if __name__ == "__main__":
    main()
