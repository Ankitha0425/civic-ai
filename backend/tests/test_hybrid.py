from app.services.classifier import Classification, HybridClassifier


class FakeLLM:
    def __init__(self, out):
        self.out, self.calls = out, 0

    def classify(self, image_bytes, media_type, note):
        self.calls += 1
        return self.out


class FakeLocal:
    tau = 0.8

    def __init__(self, cat, conf):
        self.cat, self.conf = cat, conf

    def predict(self, text):
        return self.cat, self.conf


OK = Classification("garbage", 2, "llm says garbage", 0.9)
FAILED = Classification("unclear", 1, "automatic classification unavailable", 0.0, ok=False)


def test_llm_outage_falls_back_to_local_model_for_text():
    h = HybridClassifier(FakeLLM(FAILED), FakeLocal("road", 0.7), "fallback")
    out = h.classify(None, None, "big pothole near the school, very dangerous")
    assert out.category == "road" and out.severity == 4 and "local fallback" in out.description


def test_outage_with_photo_cannot_use_text_model():
    h = HybridClassifier(FakeLLM(FAILED), FakeLocal("road", 0.99), "fallback")
    assert h.classify(b"img", "image/png", "pothole").category == "unclear"


def test_healthy_llm_is_used_in_fallback_mode():
    llm = FakeLLM(OK)
    h = HybridClassifier(llm, FakeLocal("road", 0.99), "fallback")
    assert h.classify(None, None, "pothole").category == "garbage" and llm.calls == 1


def test_local_first_skips_llm_when_confident():
    llm = FakeLLM(OK)
    h = HybridClassifier(llm, FakeLocal("road", 0.95), "local_first", tau=0.8)
    assert h.classify(None, None, "pothole on road").category == "road" and llm.calls == 0


def test_local_first_defers_when_unsure_or_unclear_or_photo():
    for local in (FakeLocal("road", 0.5), FakeLocal("unclear", 0.99)):
        llm = FakeLLM(OK)
        assert HybridClassifier(llm, local, "local_first", tau=0.8).classify(None, None, "x y z").category == "garbage"
        assert llm.calls == 1
    llm = FakeLLM(OK)
    HybridClassifier(llm, FakeLocal("road", 0.99), "local_first").classify(b"img", "image/png", "pothole")
    assert llm.calls == 1  # photos always go to the vision model
