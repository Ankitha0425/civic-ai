"""Photo and/or text -> {category, severity, description, confidence}. One interface, three backends."""
import base64
import json
from dataclasses import dataclass
from typing import Protocol

CATEGORIES = ["road", "streetlight", "water_supply", "drainage", "garbage", "other", "unclear"]


@dataclass
class Classification:
    category: str
    severity: int  # 1..5
    description: str
    confidence: float  # 0..1
    ok: bool = True  # False when the provider failed or its output was unusable


class Classifier(Protocol):
    def classify(self, image_bytes: bytes | None, media_type: str | None, note: str) -> Classification: ...


_KEYWORDS = {
    "road": ["pothole", "road", "crack", "asphalt", "footpath", "pavement"],
    "streetlight": ["streetlight", "street light", "lamp", "light", "dark"],
    "water_supply": ["water supply", "tap", "pipe", "leak", "no water", "borewell"],
    "drainage": ["drain", "sewage", "overflow", "flood", "manhole", "sewer"],
    "garbage": ["garbage", "trash", "waste", "dump", "dustbin", "litter"],
}
_DANGER = ("danger", "accident", "huge", "deep", "flood", "injur", "open manhole", "live wire")


class MockClassifier:
    """Deterministic keyword match on the text. Dev/tests only: it never looks at pixels."""

    def classify(self, image_bytes: bytes | None, media_type: str | None, note: str) -> Classification:
        text = (note or "").lower()
        for cat, words in _KEYWORDS.items():
            if any(w in text for w in words):
                sev = 4 if any(w in text for w in _DANGER) else 3
                return Classification(cat, sev, f"[mock] matched '{cat}' from text", 0.6)
        return Classification("unclear", 1, "[mock] no keyword matched", 0.2)


_PROMPT = f"""You triage municipal complaints from a city in India. The citizen may send a photo, a text
description, or both. Answer with ONLY a JSON object:
{{"category": one of {CATEGORIES}, "severity": integer 1-5 (5 = immediate danger to people),
"description": one factual sentence, "confidence": number 0-1}}.
Categories: road = potholes/damaged roads/footpaths; streetlight = lights not working; water_supply = no
water, pipe leaks; drainage = blocked/overflowing drains, sewage, manholes; garbage = uncollected waste.
If a photo is given, trust what is visible over the text. If nothing clearly shows a municipal issue, use
category "unclear" with confidence below 0.4. Do not guess beyond the evidence."""


def _user_text(note: str) -> str:
    return f"{_PROMPT}\n\nCitizen text: {note or '(none)'}"


class ClaudeClassifier:
    def __init__(self, api_key: str, model: str):
        import anthropic

        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = model

    def classify(self, image_bytes: bytes | None, media_type: str | None, note: str) -> Classification:
        content: list[dict] = []
        if image_bytes:
            content.append({"type": "image", "source": {
                "type": "base64", "media_type": media_type,
                "data": base64.b64encode(image_bytes).decode()}})
        content.append({"type": "text", "text": _user_text(note)})
        try:
            msg = self._client.messages.create(
                model=self._model, max_tokens=300, messages=[{"role": "user", "content": content}]
            )
        except Exception:  # noqa: BLE001  provider failure must not lose the report
            return Classification("unclear", 1, "automatic classification unavailable", 0.0, ok=False)
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return parse_classification(text)


class GroqClassifier:
    """Groq's OpenAI-compatible chat API. Image input needs a vision-capable model."""

    URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, api_key: str, model: str):
        self._key = api_key
        self._model = model

    def classify(self, image_bytes: bytes | None, media_type: str | None, note: str) -> Classification:
        import httpx

        if image_bytes:
            uri = f"data:{media_type};base64,{base64.b64encode(image_bytes).decode()}"
            content: str | list = [
                {"type": "text", "text": _user_text(note)},
                {"type": "image_url", "image_url": {"url": uri}},
            ]
        else:
            content = _user_text(note)
        body = {
            "model": self._model, "max_tokens": 300, "temperature": 0,
            "messages": [{"role": "user", "content": content}],
        }
        try:
            r = httpx.post(self.URL, json=body, headers={"Authorization": f"Bearer {self._key}"}, timeout=30)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, ValueError):
            # Provider failure must not lose the citizen's report: file as unclear for manual triage.
            return Classification("unclear", 1, "automatic classification unavailable", 0.0, ok=False)
        return parse_classification(text)


def parse_classification(text: str) -> Classification:
    """Tolerant parse; anything malformed becomes 'unclear' rather than a wrong confident label."""
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        cat = data.get("category", "unclear")
        if cat not in CATEGORIES:
            cat = "unclear"
        return Classification(
            category=cat,
            severity=max(1, min(5, int(data.get("severity", 1)))),
            description=str(data.get("description", ""))[:500],
            confidence=max(0.0, min(1.0, float(data.get("confidence", 0.0)))),
        )
    except (ValueError, TypeError, KeyError):
        return Classification("unclear", 1, "model output could not be parsed", 0.0, ok=False)


def heuristic_severity(text: str) -> int:
    t = (text or "").lower()
    return 4 if any(w in t for w in _DANGER) else 3


class HybridClassifier:
    """Local text model + LLM.

    mode "fallback"    : LLM first; if the provider fails and there is text, the local model answers
                         (so an outage never degrades every report to 'unclear').
    mode "local_first" : text-only reports go to the local model when it is confident (>= tau) and
                         names a real category; everything else, and all photos, go to the LLM.
    The local model predicts category only; severity then comes from a keyword heuristic, so local
    answers are less reliable on severity. The source is recorded in the description.
    """

    def __init__(self, llm: Classifier, local, mode: str = "fallback", tau: float | None = None):
        self.llm, self.local, self.mode = llm, local, mode
        self.tau = tau if tau is not None else getattr(local, "tau", 0.8)

    def classify(self, image_bytes, media_type, note):
        text_only = image_bytes is None and bool((note or "").strip())
        if self.mode == "local_first" and text_only:
            cat, conf = self.local.predict(note)
            if conf >= self.tau and cat != "unclear":
                return Classification(cat, heuristic_severity(note), "[local model] category from local text model", conf)
        out = self.llm.classify(image_bytes, media_type, note)
        if not out.ok and text_only:
            cat, conf = self.local.predict(note)
            if cat != "unclear":
                return Classification(cat, heuristic_severity(note), "[local fallback] category from local text model", conf)
        return out


def get_classifier(settings) -> Classifier:
    if settings.classifier == "groq":
        if not settings.groq_api_key:
            raise RuntimeError("CLASSIFIER=groq requires GROQ_API_KEY")
        base: Classifier = GroqClassifier(settings.groq_api_key, settings.groq_model)
    elif settings.classifier == "claude":
        if not settings.anthropic_api_key:
            raise RuntimeError("CLASSIFIER=claude requires ANTHROPIC_API_KEY")
        base = ClaudeClassifier(settings.anthropic_api_key, settings.claude_model)
    else:
        return MockClassifier()
    if settings.local_text_model:
        from .local_text import load_local_model

        local = load_local_model(settings.local_text_model)
        if local is not None:
            return HybridClassifier(base, local, settings.hybrid_mode, settings.hybrid_tau)
    return base
