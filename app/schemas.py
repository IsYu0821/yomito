import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.config import MAX_TEXT_LENGTH


class TranslateRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_LENGTH)

    @field_validator("text")
    @classmethod
    def validate_japanese(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("日本語の文章を入力してください。")
        if not re.search(r"[\u3040-\u30ff\u3400-\u9fff\uf900-\ufaff\uff66-\uff9f々〆ヶ]", text):
            raise ValueError("日本語の文章を入力してください。")
        return text


class PronunciationInfo(BaseModel):
    ipa: str
    engine: str
    voice: Literal["en-US"]
    unsupported: tuple[str, ...]
    approximate: tuple[str, ...]
    total_phonemes: int
    mapped_phonemes: int
    unknown_words: tuple[str, ...]
    heteronyms: tuple[str, ...]


class TranslationResponse(BaseModel):
    source: str
    translation: str
    reading: str
    provider: str
    offline: bool
    pronunciation: PronunciationInfo
    warnings: tuple[str, ...]
    notice: str


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    translation_provider: str
    translation_offline: bool
    translation_ready: bool
    pronunciation_engine: str
