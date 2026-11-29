from pathlib import Path
from urllib.parse import parse_qs

import httpx
import pytest

from app.config import Settings
from app.translation import (
    TranslationError,
    _format_sentence,
    split_japanese_sentences,
    translate_with_argos,
    translate_with_deepl,
)


class StubRoute:
    def translate(self, text: str) -> str:
        return {
            "こんにちは世界": "hello world",
            "今日は良い天気です": "it is a good weather today",
            "駅はどこですか": "where is the station",
        }.get(text, text.lower())


def settings(tmp_path: Path) -> Settings:
    return Settings(
        deepl_api_key="test-key:fx",
        deepl_api_url=None,
        argos_packages_dir=tmp_path,
        nllb_model_dir=tmp_path / "nllb",
        host="127.0.0.1",
        port=8000,
    )


def test_split_sentences_preserves_paragraphs() -> None:
    assert split_japanese_sentences("こんにちは。\n\n今日は良い天気です！") == [
        "こんにちは。",
        "\n\n",
        "今日は良い天気です！",
    ]


def test_argos_restores_capitalization_and_punctuation() -> None:
    result = translate_with_argos("こんにちは世界。今日は良い天気です！", StubRoute())
    assert result == "Hello world. It is a good weather today!"


def test_format_question() -> None:
    assert _format_sentence("駅はどこですか？", "where is the station") == "Where is the station?"


def test_capitalization_changes_only_the_first_character() -> None:
    assert _format_sentence("明日の会議です。", "tomorrow's meeting") == "Tomorrow's meeting."
    assert _format_sentence("明日行きます。", "i will go tomorrow") == "I will go tomorrow."


def test_deepl_request_and_response(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://api-free.deepl.com/v2/translate"
        assert request.headers["Authorization"] == "DeepL-Auth-Key test-key:fx"
        body = parse_qs(request.content.decode())
        assert body["text"] == ["こんにちは世界。"]
        assert body["source_lang"] == ["JA"]
        assert body["target_lang"] == ["EN-US"]
        return httpx.Response(200, json={"translations": [{"text": "Hello, world."}]})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = translate_with_deepl("こんにちは世界。", settings(tmp_path), client)
    assert result == "Hello, world."


def test_deepl_error_does_not_expose_response_body(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, text="secret provider response")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(TranslationError) as error:
            translate_with_deepl("こんにちは。", settings(tmp_path), client)
    assert "secret provider response" not in str(error.value)


def test_deepl_rejects_invalid_response(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(TranslationError):
            translate_with_deepl("こんにちは。", settings(tmp_path), client)
