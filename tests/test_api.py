import pytest
from fastapi.testclient import TestClient

from app.main import app, enforce_rate_limit, get_pronunciation_service, get_translation_service
from app.pronunciation import PronunciationError, PronunciationResult
from app.rate_limit import RateLimiter, RateLimitExceeded
from app.translation import TranslationError, TranslationResult


class FakeTranslationService:
    provider = "Argos Translate（オフライン）"
    offline = True

    def is_ready(self) -> bool:
        return True

    def translate(self, text: str) -> TranslationResult:
        return TranslationResult(
            text="Hello, world!",
            provider=self.provider,
            offline=self.offline,
            warnings=("翻訳の確認をおすすめします。",),
        )


class FakePronunciationService:
    def analyze(self, text: str, source: str | None = None) -> PronunciationResult:
        return PronunciationResult(
            ipa="həlˈoʊ, wˈɜːld!",
            reading="ハロー、 ワールド！",
            engine="eSpeak NG 1.52.0",
            voice="en-US",
            unsupported=(),
            approximate=(),
            total_phonemes=8,
            mapped_phonemes=8,
            unknown_words=(),
            heteronyms=("Hello",),
        )


@pytest.fixture
def client() -> TestClient:
    app.dependency_overrides[get_translation_service] = FakeTranslationService
    app.dependency_overrides[get_pronunciation_service] = FakePronunciationService
    app.dependency_overrides[enforce_rate_limit] = lambda: None
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_index_and_security_headers(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "ヨミト" in response.text
    assert response.headers["Content-Security-Policy"].startswith("default-src 'self'")
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_translate_returns_english_reading_and_evidence(client: TestClient) -> None:
    response = client.post("/api/translate", json={"text": "こんにちは世界。"})
    assert response.status_code == 200
    data = response.json()
    assert data["translation"] == "Hello, world!"
    assert data["reading"] == "ハロー、 ワールド！"
    assert data["pronunciation"]["ipa"] == "həlˈoʊ, wˈɜːld!"
    assert data["pronunciation"]["mapped_phonemes"] == 8
    assert data["offline"] is True
    assert response.headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("text", ["", "hello", "あ" * 1001])
def test_invalid_input(client: TestClient, text: str) -> None:
    assert client.post("/api/translate", json={"text": text}).status_code == 422


def test_health(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["translation_offline"] is True


def test_translation_error(client: TestClient) -> None:
    class ErrorTranslationService(FakeTranslationService):
        def translate(self, text: str) -> TranslationResult:
            raise TranslationError("翻訳モデルを準備できません。")

    app.dependency_overrides[get_translation_service] = ErrorTranslationService
    response = client.post("/api/translate", json={"text": "こんにちは。"})
    assert response.status_code == 502
    assert response.json()["detail"] == "翻訳モデルを準備できません。"


def test_pronunciation_error(client: TestClient) -> None:
    class ErrorPronunciationService(FakePronunciationService):
        def analyze(self, text: str, source: str | None = None) -> PronunciationResult:
            raise PronunciationError("発音を解析できません。")

    app.dependency_overrides[get_pronunciation_service] = ErrorPronunciationService
    response = client.post("/api/translate", json={"text": "こんにちは。"})
    assert response.status_code == 502
    assert response.json()["detail"] == "発音を解析できません。"


def test_rate_limit() -> None:
    limiter = RateLimiter(limit=2, window_seconds=60)
    limiter.check("test-client")
    limiter.check("test-client")
    with pytest.raises(RateLimitExceeded):
        limiter.check("test-client")
    limiter.check("another-client")
