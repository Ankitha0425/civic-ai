"""Run an OPEN vision-language model locally (Hugging Face transformers) in place of the Groq API.

Fills the same cache files the Groq runs use (`vlm_image_cache.json`, `llm_text_cache.json`), in the same format, using the
same prompt (`backend/app/services/classifier.py::_PROMPT`). `image_experiments.py` and `text_experiments.py` then find every
prediction cached and never call the network.

Usage (from the repo's ml/ folder):
  python gpu/local_llm.py --what both --limit 5                        # smoke test first
  python gpu/local_llm.py --what both --model Qwen/Qwen2.5-VL-7B-Instruct
--what severity_fewshot: asks the vision model to grade pothole severity (none/low/medium/severe) with a written rubric and 2 labelled example
photos per class (fills vision_severity_fewshot cache); --what all runs images, text and severity_fewshot.
Options: --model-text (a different text-only model), --load-4bit (needs bitsandbytes, for small GPUs), --short 512 (image short side),
--backend stub (no model; checks the plumbing on any machine).
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # ml/
os.environ.setdefault("CIVIC_RESULTS_DIR", "results_gpu")

from common import OUT, RAW, ROOT, SEED, seed_everything  # noqa: E402

sys.path.insert(0, str(ROOT / "backend"))
from app.services.classifier import _PROMPT, parse_classification  # noqa: E402


class Stub:
    """No model: returns a fixed answer so the cache plumbing can be tested anywhere."""
    name = "stub"

    def generate(self, prompt: str, image=None) -> str:
        return '{"category": "road", "severity": 3, "description": "stub", "confidence": 0.5}'


    def chat(self, parts, max_new_tokens: int = 8) -> str:
        return "low"


class HF:
    def __init__(self, model_id: str, load_4bit: bool):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        self.torch, self.name = torch, model_id
        kw = {"device_map": "auto"}
        if load_4bit:
            from transformers import BitsAndBytesConfig
            kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16)
        else:
            ok_bf16 = torch.cuda.is_available() and torch.cuda.is_bf16_supported()
            kw["dtype"] = torch.bfloat16 if ok_bf16 else torch.float16
        self.processor = AutoProcessor.from_pretrained(model_id)
        self.model = AutoModelForImageTextToText.from_pretrained(model_id, **kw).eval()

    def generate(self, prompt: str, image=None) -> str:
        content = ([{"type": "image"}] if image is not None else []) + [{"type": "text", "text": prompt}]
        text = self.processor.apply_chat_template([{"role": "user", "content": content}], add_generation_prompt=True)
        inputs = self.processor(text=[text], images=[image] if image is not None else None, return_tensors="pt").to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=300, do_sample=False)
        return self.processor.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]


def _hf_chat(self, parts, max_new_tokens: int = 8) -> str:
    """parts: [("text", str) | ("image", PIL.Image), ...] in order, so several labelled example photos can precede the question."""
    content, images = [], []
    for kind, v in parts:
        if kind == "image":
            content.append({"type": "image"})
            images.append(v)
        else:
            content.append({"type": "text", "text": v})
    text = self.processor.apply_chat_template([{"role": "user", "content": content}], add_generation_prompt=True)
    inputs = self.processor(text=[text], images=images or None, return_tensors="pt").to(self.model.device)
    with self.torch.no_grad():
        out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return self.processor.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]


HF.chat = _hf_chat


def load_backend(name: str, model_id: str, load_4bit: bool):
    return Stub() if name == "stub" else HF(model_id, load_4bit)


class Lazy:
    """Loads the model only when the first uncached item needs it, so a complete cache costs no GPU time."""

    def __init__(self, name: str, model_id: str, load_4bit: bool):
        self.args, self.be, self.name = (name, model_id, load_4bit), None, ("stub" if name == "stub" else model_id)

    def generate(self, *a, **k):
        if self.be is None:
            self.be = load_backend(*self.args)
        return self.be.generate(*a, **k)

    def chat(self, *a, **k):
        if self.be is None:
            self.be = load_backend(*self.args)
        return self.be.chat(*a, **k)


RUBRIC = ("You grade photos of roads for pothole severity. Answer with exactly one word: none, low, medium or severe.\n"
          "none = no pothole is visible. low = a small or shallow pothole, little risk. medium = a clearly visible pothole, wider or deeper, "
          "that can damage a vehicle. severe = a large or deep pothole, dangerous for two-wheelers and cars, needing urgent repair.\n"
          "Labelled examples follow.")


def fewshot_severity(a, meta: dict) -> None:
    import numpy as np

    import image_experiments as ie
    from lab import imgdata

    df = imgdata.build_multi()
    t2 = df[df["sev"].notna()]
    train = t2[t2["split"] == "train"]
    rng = np.random.default_rng(SEED)
    shots = []
    for lab in ("none", "low", "medium", "severe"):
        rows = train[train["sev"] == lab]["path"].to_numpy()
        shots += [(lab, str(x)) for x in rng.choice(rows, size=min(2, len(rows)), replace=False)]
    rng.shuffle(shots)  # shuffled so the order of the examples does not hint at an answer
    need = t2[t2["split"].isin(["val", "test"])]["path"].tolist()
    need = need[: a.limit] if a.limit else need
    short = min(a.short, 384)  # nine images per request: keep each one small
    path = OUT / "vlm_severity_fewshot_cache.json"
    cache = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    be = Lazy(a.backend, a.model, a.load_4bit)
    shot_imgs = None
    t_all = time.time()
    for n, p in enumerate(need, 1):
        h = hashlib.sha256((RAW / p).read_bytes()).hexdigest()
        if h in cache and not cache[h].get("error"):
            continue
        if shot_imgs is None:
            shot_imgs = [(lab, ie.load_pil(sp, short=short)) for lab, sp in shots]
        parts = [("text", RUBRIC)]
        for lab, im in shot_imgs:
            parts += [("text", f"Example, correct answer: {lab}"), ("image", im)]
        parts += [("text", "Now grade this photo. Reply with one word only (none, low, medium or severe):"), ("image", ie.load_pil(p, short=short))]
        t0 = time.time()
        try:
            words = be.chat(parts).strip().lower().replace(".", " ").replace(",", " ").split()
            ans = words[0] if words else ""
            cache[h] = {"error": ans not in ("none", "low", "medium", "severe"), "answer": ans, "latency": round(time.time() - t0, 2)}
        except Exception as e:  # noqa: BLE001
            cache[h] = {"error": True, "answer": "", "latency": None}
            print("  few-shot error:", type(e).__name__, str(e)[:120], flush=True)
        if n % 10 == 0 or n == len(need):
            path.write_text(json.dumps(cache), encoding="utf-8")
            print(f"  severity few-shot {n}/{len(need)}", flush=True)
    path.write_text(json.dumps(cache), encoding="utf-8")
    meta["fewshot_examples"] = shots
    if be.be is not None:
        meta["fewshot_wall_s"] = round(time.time() - t_all, 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--what", choices=["images", "text", "both", "severity_fewshot", "all"], default="both")
    ap.add_argument("--model", default="Qwen/Qwen2.5-VL-7B-Instruct")
    ap.add_argument("--model-text", default="", help="separate model for the text task (default: same as --model)")
    ap.add_argument("--load-4bit", action="store_true")
    ap.add_argument("--short", type=int, default=512, help="image short side in px")
    ap.add_argument("--limit", type=int, default=0, help="only the first N items per task (smoke test)")
    ap.add_argument("--backend", choices=["hf", "stub"], default="hf")
    a = ap.parse_args()
    seed_everything()

    meta = {"seed": SEED, "backend": a.backend}
    try:
        import torch
        meta["torch"] = torch.__version__
        meta["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
        meta["gpu_mem_gb"] = round(torch.cuda.get_device_properties(0).total_memory / 2**30, 1) if torch.cuda.is_available() else None
    except ImportError:
        pass

    if a.what in ("images", "both", "all"):
        import image_experiments as ie
        from lab import imgdata
        df = imgdata.build_multi()  # Hugging Face photos plus the Pune sample; the pooled val+test photos get a zero-shot answer
        need = df[df["split"].isin(["val", "test"])]["path"].tolist()
        need = need[: a.limit] if a.limit else need
        be = Lazy(a.backend, a.model, a.load_4bit)
        cache = json.loads(ie.VLM_CACHE.read_text(encoding="utf-8")) if ie.VLM_CACHE.exists() else {}
        t_all = time.time()
        for n, p in enumerate(need, 1):
            h = hashlib.sha256((RAW / p).read_bytes()).hexdigest()
            if h in cache and not cache[h].get("error"):
                continue
            t0 = time.time()
            try:
                c = parse_classification(be.generate(f"{_PROMPT}\n\nCitizen text: (none)", ie.load_pil(p, short=a.short)))
                cache[h] = {"error": False, "category": c.category, "severity": c.severity, "confidence": c.confidence,
                            "description": c.description, "latency": round(time.time() - t0, 2)}
            except Exception as e:  # noqa: BLE001  keep going; error rows are retried on the next run
                cache[h] = {"error": True, "latency": None}
                print("  image error:", type(e).__name__, str(e)[:120], flush=True)
            if n % 10 == 0 or n == len(need):
                ie.VLM_CACHE.write_text(json.dumps(cache), encoding="utf-8")
                print(f"  images {n}/{len(need)}", flush=True)
        ie.VLM_CACHE.write_text(json.dumps(cache), encoding="utf-8")
        if be.be is not None:
            meta["image_model"], meta["image_short_side"], meta["image_wall_s"] = be.name, a.short, round(time.time() - t_all, 1)
        del be

    if a.what in ("severity_fewshot", "all"):
        fewshot_severity(a, meta)

    if a.what in ("text", "both", "all"):
        import numpy as np
        from sklearn.model_selection import train_test_split

        import text_experiments as te
        rows = [json.loads(line) for line in te.SYNTH.read_text(encoding="utf-8").splitlines() if line.strip()]
        rows = [r for r in rows if not (r["label"] in ("other", "unclear") and te.leaks(r["text"]))]
        ids = {c: i for i, c in enumerate(te.CATEGORIES)}
        pool = [r for r in rows if r["style"] in te.TRAIN_STYLES]
        y = np.array([ids[r["label"]] for r in pool])
        _, Xtmp, _, ytmp = train_test_split([r["text"] for r in pool], y, test_size=0.4, stratify=y, random_state=SEED)
        Xva, Xte, _, _ = train_test_split(Xtmp, ytmp, test_size=0.5, stratify=ytmp, random_state=SEED)
        todo = Xva + Xte + [r["text"] for r in rows if r["style"] in te.OOD_STYLES]
        todo = todo[: a.limit] if a.limit else todo
        be = Lazy(a.backend, a.model_text or a.model, a.load_4bit)
        cache = json.loads(te.LLM_CACHE.read_text(encoding="utf-8")) if te.LLM_CACHE.exists() else {}
        t_all = time.time()
        for n, t in enumerate(todo, 1):
            if t in cache and not cache[t].get("error"):
                continue
            t0 = time.time()
            try:
                c = parse_classification(be.generate(f"{_PROMPT}\n\nCitizen text: {t}"))
                cache[t] = {"error": False, "category": c.category, "severity": c.severity, "latency": round(time.time() - t0, 2)}
            except Exception as e:  # noqa: BLE001
                cache[t] = {"error": True}
                print("  text error:", type(e).__name__, str(e)[:120], flush=True)
            if n % 20 == 0 or n == len(todo):
                te.LLM_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
                print(f"  texts {n}/{len(todo)}", flush=True)
        te.LLM_CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        if be.be is not None:
            meta["text_model"], meta["text_wall_s"] = be.name, round(time.time() - t_all, 1)

    mp = OUT / "local_run_meta.json"
    prev = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    mp.write_text(json.dumps(prev | meta, indent=2), encoding="utf-8")
    print("done ->", OUT, meta)


if __name__ == "__main__":
    main()
