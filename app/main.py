from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import MAX_BODY_BYTES, PROJECT_ROOT
from app.pronunciation import (
    PRONUNCIATION_SERVICE,
    PronunciationError,
    PronunciationResult,
    PronunciationService,
)
from app.rate_limit import RATE_LIMITER, RateLimiter, RateLimitExceeded
from app.schemas import HealthResponse, PronunciationInfo, TranslateRequest, TranslationResponse
from app.translation import (
    TRANSLATION_SERVICE,
    TranslationError,
    TranslationResult,
    TranslationService,
)

STATIC_DIR = PROJECT_ROOT / "static"
app = FastAPI(title="ヨミト", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, error: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": "リクエストが多すぎます。1分ほど待ってお試しください。"},
        headers={"Retry-After": "60"},
    )


def get_translation_service() -> TranslationService:
    return TRANSLATION_SERVICE


def get_pronunciation_service() -> PronunciationService:
    return PRONUNCIATION_SERVICE


def get_rate_limiter() -> RateLimiter:
    return RATE_LIMITER


def enforce_rate_limit(
    request: Request,
    limiter: Annotated[RateLimiter, Depends(get_rate_limiter)],
) -> None:
    client = request.client.host if request.client else "unknown"
    limiter.check(client)


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html", media_type="text/html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    return FileResponse(STATIC_DIR / "favicon.svg", media_type="image/svg+xml")


@app.get("/api/health", response_model=HealthResponse)
def health(
    service: Annotated[TranslationService, Depends(get_translation_service)],
) -> HealthResponse:
    try:
        ready = service.is_ready()
    except Exception:
        ready = False
    return HealthResponse(
        status="ok" if ready else "unavailable",
        translation_provider=service.provider,
        translation_offline=service.offline,
        translation_ready=ready,
        pronunciation_engine="eSpeak NG",
    )


@app.post("/api/translate", response_model=TranslationResponse)
def translate(
    payload: TranslateRequest,
    request: Request,
    translation_service: Annotated[TranslationService, Depends(get_translation_service)],
    pronunciation_service: Annotated[PronunciationService, Depends(get_pronunciation_service)],
    _: Annotated[None, Depends(enforce_rate_limit)],
) -> TranslationResponse:
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > MAX_BODY_BYTES:
        raise HTTPException(status_code=413, detail="入力サイズが大きすぎます。")
    try:
        translated = translation_service.translate(payload.text)
        pronunciation = pronunciation_service.analyze(translated.text, payload.text)
    except TranslationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except PronunciationError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    warnings = _build_warnings(translated, pronunciation)
    return TranslationResponse(
        source=payload.text,
        translation=translated.text,
        reading=pronunciation.reading,
        provider=translated.provider,
        offline=translated.offline,
        pronunciation=PronunciationInfo(
            ipa=pronunciation.ipa,
            engine=pronunciation.engine,
            voice="en-US",
            unsupported=pronunciation.unsupported,
            approximate=pronunciation.approximate,
            total_phonemes=pronunciation.total_phonemes,
            mapped_phonemes=pronunciation.mapped_phonemes,
            unknown_words=pronunciation.unknown_words,
            heteronyms=pronunciation.heteronyms,
        ),
        warnings=warnings,
        notice=(
            "カタカナはアメリカ英語の発音を日本語の音で近似したものです。"
            "固有名詞・文脈依存の語・アクセントは、音声とIPAも併せて確認してください。"
        ),
    )


def _build_warnings(
    translated: TranslationResult, pronunciation: PronunciationResult
) -> tuple[str, ...]:
    warnings = list(translated.warnings)
    if pronunciation.unsupported:
        symbols = "、".join(f"/{symbol}/" for symbol in pronunciation.unsupported)
        warnings.append(f"未対応の発音記号 {symbols} は「〓」で表示しています。")
    if pronunciation.approximate:
        warnings.append("英語の一部の音はカタカナで完全に再現できません。")
    if pronunciation.unknown_words:
        words = "、".join(pronunciation.unknown_words)
        warnings.append(f"CMU辞書にない語（{words}）は、つづり・固有名詞辞書から推定した発音です。")
    if pronunciation.heteronyms:
        words = "、".join(pronunciation.heteronyms)
        warnings.append(f"複数の発音がある語（{words}）は、文脈による確認をおすすめします。")
    return tuple(warnings)
