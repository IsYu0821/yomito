import re
from dataclasses import dataclass
from threading import Lock
from typing import Any, Protocol, cast

import httpx

from app.config import SETTINGS, Settings


class TranslationError(RuntimeError):
    pass


class _ArgosRoute(Protocol):
    def translate(self, text: str) -> str: ...


@dataclass(frozen=True, slots=True)
class TranslationResult:
    text: str
    provider: str
    offline: bool
    warnings: tuple[str, ...]


_ROUTE_LOCK = Lock()
_route: _ArgosRoute | None = None
_HF_LOCK = Lock()
_hf_tokenizer = None
_hf_model = None
_HF_MODEL_NAME = "Helsinki-NLP/opus-mt-ja-en"


def _transformers_available() -> bool:
    try:
        import transformers  # noqa: F401
    except ImportError:
        return False
    return True


def _get_helsinki_model() -> tuple[Any, Any]:
    global _hf_tokenizer, _hf_model
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    with _HF_LOCK:
        if _hf_tokenizer is None or _hf_model is None:
            try:
                _hf_tokenizer = AutoTokenizer.from_pretrained(_HF_MODEL_NAME, local_files_only=True)
                _hf_model = AutoModelForSeq2SeqLM.from_pretrained(
                    _HF_MODEL_NAME, local_files_only=True
                )
            except OSError:
                _hf_tokenizer = AutoTokenizer.from_pretrained(_HF_MODEL_NAME)
                _hf_model = AutoModelForSeq2SeqLM.from_pretrained(_HF_MODEL_NAME)
            _hf_model.eval()
        return _hf_tokenizer, _hf_model


def translate_with_helsinki(text: str) -> str:
    import torch

    tokenizer, model = _get_helsinki_model()
    try:
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            output = model.generate(**inputs, max_new_tokens=256, num_beams=6)
        translated = tokenizer.decode(output[0], skip_special_tokens=True)
    except Exception as error:
        raise TranslationError("オフライン翻訳に失敗しました。") from error
    translated_text: str = str(re.sub(r"\s+", " ", translated).strip())
    if not translated_text:
        raise TranslationError("翻訳結果が空でした。入力文を変えてお試しください。")
    return translated_text[:1].upper() + translated_text[1:]


def ensure_argos_model(settings: Settings = SETTINGS) -> None:
    import argostranslate.package as package

    with _ROUTE_LOCK:
        installed = package.get_installed_packages()
        if any(item.from_code == "ja" and item.to_code == "en" for item in installed):
            return
        settings.argos_packages_dir.mkdir(parents=True, exist_ok=True)
        try:
            package.update_package_index()
            available = next(
                (
                    item
                    for item in package.get_available_packages()
                    if item.from_code == "ja" and item.to_code == "en"
                ),
                None,
            )
            if available is None:
                raise TranslationError("日本語から英語への翻訳モデルが見つかりません。")
            package.install_from_path(available.download())
        except TranslationError:
            raise
        except Exception as error:
            raise TranslationError(
                "オフライン翻訳モデルの準備に失敗しました。ネットワーク接続を確認してください。"
            ) from error


def _get_argos_route() -> _ArgosRoute:
    global _route
    import argostranslate.translate as translate

    with _ROUTE_LOCK:
        if _route is None:
            source = translate.get_language_from_code("ja")
            target = translate.get_language_from_code("en")
            route = source.get_translation(target) if source and target else None
            if route is None:
                raise TranslationError("日本語から英語への翻訳モデルが未設定です。")
            _route = cast(_ArgosRoute, route)
        return _route


def split_japanese_sentences(text: str) -> list[str]:
    parts: list[str] = []
    for part in re.split(r"(\n+)", text):
        if not part:
            continue
        if part.isspace():
            parts.append(part)
            continue
        parts.extend(re.findall(r"[^。！？!?]+[。！？!?]?|[。！？!?]", part))
    return parts


def _english_terminal(terminal: str) -> str:
    return terminal.replace("。", ".").replace("！", "!").replace("？", "?")


def _format_sentence(sentence: str, translated: str) -> str:
    translated = re.sub(r"\s+", " ", translated).strip()
    terminal_match = re.search(r"[。！？!?]+$", sentence)
    terminal = terminal_match.group(0) if terminal_match else ""
    source = sentence[: terminal_match.start()].strip() if terminal_match else sentence.strip()
    if not source:
        return _english_terminal(terminal)
    if not translated:
        raise TranslationError("翻訳結果が空でした。入力文を変えてお試しください。")
    translated = translated[:1].upper() + translated[1:]
    translated = translated.rstrip(" .!?;:")
    return translated + (_english_terminal(terminal) if terminal else ".")


def translate_with_argos(text: str, route: _ArgosRoute) -> str:
    sentences: list[str] = []
    try:
        for sentence in split_japanese_sentences(text):
            if sentence.isspace():
                sentences.append(sentence)
                continue
            source = re.sub(r"[。！？!?]+$", "", sentence).strip()
            if not source:
                sentences.append(_english_terminal(sentence.strip()))
                continue
            sentences.append(_format_sentence(sentence, route.translate(source)))
    except TranslationError:
        raise
    except Exception as error:
        raise TranslationError("オフライン翻訳に失敗しました。") from error
    result = "".join(sentences).strip()
    return re.sub(r"([.!?])(?=[A-Za-z])", r"\1 ", result)


def _deepl_url(settings: Settings) -> str:
    if settings.deepl_api_url:
        return settings.deepl_api_url
    key = settings.deepl_api_key or ""
    return (
        "https://api-free.deepl.com/v2/translate"
        if key.endswith(":fx")
        else "https://api.deepl.com/v2/translate"
    )


def translate_with_deepl(text: str, settings: Settings, client: httpx.Client) -> str:
    try:
        response = client.post(
            _deepl_url(settings),
            headers={"Authorization": f"DeepL-Auth-Key {settings.deepl_api_key}"},
            data={
                "text": [text],
                "source_lang": "JA",
                "target_lang": "EN-US",
                "preserve_formatting": "true",
            },
        )
    except httpx.HTTPError as error:
        raise TranslationError(
            "DeepL に接続できませんでした。時間をおいてお試しください。"
        ) from error
    if response.status_code != 200:
        raise TranslationError("DeepL での翻訳に失敗しました。APIキーと利用枠を確認してください。")
    try:
        translated = response.json()["translations"][0]["text"]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise TranslationError("DeepL から翻訳結果を取得できませんでした。") from error
    if not isinstance(translated, str) or not translated.strip():
        raise TranslationError("DeepL から翻訳結果を取得できませんでした。")
    return translated.strip()


class TranslationService:
    def __init__(self, settings: Settings = SETTINGS) -> None:
        self._settings = settings

    @property
    def provider(self) -> str:
        if self._settings.deepl_api_key:
            return "DeepL API"
        if _transformers_available():
            return "Helsinki-NLP/opus-mt-ja-en（オフライン）"
        return "Argos Translate（オフライン）"

    @property
    def offline(self) -> bool:
        return not bool(self._settings.deepl_api_key)

    def is_ready(self) -> bool:
        if self._settings.deepl_api_key:
            return True
        if _transformers_available():
            return True
        import argostranslate.package as package

        return any(
            item.from_code == "ja" and item.to_code == "en"
            for item in package.get_installed_packages()
        )

    def translate(self, text: str) -> TranslationResult:
        if self._settings.deepl_api_key:
            with httpx.Client(timeout=30.0) as client:
                translated = translate_with_deepl(text, self._settings, client)
            return TranslationResult(
                text=translated,
                provider=self.provider,
                offline=False,
                warnings=("DeepL による翻訳です。文脈上の意味は必要に応じて確認してください。",),
            )
        if _transformers_available():
            translated = translate_with_helsinki(text)
            return TranslationResult(
                text=translated,
                provider=self.provider,
                offline=True,
                warnings=(
                    "Helsinki-NLP/opus-mt-ja-en によるオフライン翻訳です。"
                    "固有名詞や専門用語は意味の確認をおすすめします。",
                ),
            )
        ensure_argos_model(self._settings)
        translated = translate_with_argos(text, _get_argos_route())
        return TranslationResult(
            text=translated,
            provider=self.provider,
            offline=True,
            warnings=(
                "オフラインの神経翻訳です。固有名詞や専門用語は意味の確認をおすすめします。",
            ),
        )


TRANSLATION_SERVICE = TranslationService()
