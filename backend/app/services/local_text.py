"""Loads the locally trained text classifier (TF-IDF + logistic regression) saved by ml/text_experiments.py.

joblib/pickle can run code on load, so the path must be a trusted artifact built by us (it comes from server
config, never from a request). scikit-learn is an optional dependency: without it, or without the file, the
hybrid layer is simply off.
"""
import logging
from pathlib import Path

log = logging.getLogger("civicmind.local_text")


class LocalTextModel:
    def __init__(self, pipeline, classes: list[str], tau: float = 0.8):
        self.pipeline, self.classes, self.tau = pipeline, list(classes), tau

    def predict(self, text: str) -> tuple[str, float]:
        probs = self.pipeline.predict_proba([text])[0]
        i = int(probs.argmax())
        return self.classes[i], float(probs[i])


def load_local_model(path: str) -> LocalTextModel | None:
    p = Path(path)
    if not p.is_file():
        log.warning("local text model not found at %s; hybrid layer disabled", p)
        return None
    try:
        import joblib

        d = joblib.load(p)
        return LocalTextModel(d["pipeline"], d["classes"], float(d.get("tau", 0.8)))
    except Exception:
        log.exception("could not load local text model; hybrid layer disabled")
        return None
