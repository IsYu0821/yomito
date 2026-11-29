import re
from dataclasses import dataclass
from pathlib import Path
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
_NLLB_LOCK = Lock()
_nllb_translator: Any = None
_nllb_sentencepiece: Any = None
_nllb_model_dir: Path | None = None
_NLLB_MODEL_NAME = "JustFrederik/nllb-200-distilled-1.3B-ct2-int8"
_NLLB_MODEL_FILES = ("model.bin", "sentencepiece.bpe.model")
_NLLB_SOURCE_LANG = "jpn_Jpan"
_NLLB_TARGET_LANG = "eng_Latn"
_NLLB_MAX_TOKENS = 480
_NLLB_PROVIDER = "NLLB-200 1.3B（オフライン）"
_NLLB_MACRONS = str.maketrans(
    {
        "ā": "a",
        "ī": "i",
        "ū": "u",
        "ē": "e",
        "ō": "o",
        "Ā": "A",
        "Ī": "I",
        "Ū": "U",
        "Ē": "E",
        "Ō": "O",
    }
)


def _nllb_available() -> bool:
    try:
        import ctranslate2  # noqa: F401
        import sentencepiece  # noqa: F401
    except ImportError:
        return False
    return True


def _nllb_model_ready(settings: Settings) -> bool:
    return all((settings.nllb_model_dir / name).is_file() for name in _NLLB_MODEL_FILES)


def ensure_nllb_model(settings: Settings = SETTINGS) -> Path:
    model_dir = settings.nllb_model_dir
    if _nllb_model_ready(settings):
        return model_dir
    model_dir.mkdir(parents=True, exist_ok=True)
    try:
        from huggingface_hub import snapshot_download

        snapshot_download(
            repo_id=_NLLB_MODEL_NAME,
            local_dir=str(model_dir),
            allow_patterns=[
                "config.json",
                "model.bin",
                "sentencepiece.bpe.model",
                "shared_vocabulary.txt",
                "special_tokens_map.json",
                "tokenizer.json",
                "tokenizer_config.json",
            ],
        )
    except Exception as error:
        raise TranslationError(
            "高精度オフライン翻訳モデルの取得に失敗しました。ネットワーク接続を確認してください。"
        ) from error
    if not _nllb_model_ready(settings):
        raise TranslationError("高精度オフライン翻訳モデルを準備できませんでした。")
    return model_dir


def _get_nllb(settings: Settings) -> tuple[Any, Any]:
    global _nllb_translator, _nllb_sentencepiece, _nllb_model_dir

    model_dir = ensure_nllb_model(settings)
    with _NLLB_LOCK:
        if _nllb_translator is None or _nllb_sentencepiece is None or _nllb_model_dir != model_dir:
            import ctranslate2
            import sentencepiece

            sentencepiece_processor = sentencepiece.SentencePieceProcessor()
            if not sentencepiece_processor.load(str(model_dir / "sentencepiece.bpe.model")):
                raise TranslationError("翻訳モデルの語彙ファイルを読み込めませんでした。")
            _nllb_translator = ctranslate2.Translator(
                str(model_dir),
                device="cpu",
                compute_type="int8",
                inter_threads=1,
                intra_threads=0,
            )
            _nllb_sentencepiece = sentencepiece_processor
            _nllb_model_dir = model_dir
        return _nllb_translator, _nllb_sentencepiece


def _translate_nllb_chunk(text: str, translator: Any, sentencepiece: Any) -> str:
    tokens = [
        _NLLB_SOURCE_LANG,
        *sentencepiece.encode(text, out_type=str),
        "</s>",
    ]
    try:
        result = translator.translate_batch(
            [tokens],
            target_prefix=[[_NLLB_TARGET_LANG]],
            beam_size=6,
            max_decoding_length=512,
        )[0]
    except Exception as error:
        raise TranslationError("オフライン翻訳に失敗しました。") from error
    hypothesis = list(result.hypotheses[0])
    if hypothesis and hypothesis[0] == _NLLB_TARGET_LANG:
        hypothesis = hypothesis[1:]
    if hypothesis and hypothesis[-1] == "</s>":
        hypothesis = hypothesis[:-1]
    translated = sentencepiece.decode(hypothesis)
    translated_text = str(translated).translate(_NLLB_MACRONS)
    translated_text = re.sub(r"\s+", " ", translated_text).strip()
    if not translated_text:
        raise TranslationError("翻訳結果が空でした。入力文を変えてお試しください。")
    return translated_text


def _nllb_chunks(text: str, sentencepiece: Any) -> list[str]:
    chunks: list[str] = []
    for part in split_japanese_sentences(text):
        if part.isspace():
            chunks.append(part)
            continue
        if len(sentencepiece.encode(part, out_type=str)) <= _NLLB_MAX_TOKENS:
            chunks.append(part)
            continue
        current = ""
        for fragment in re.split(r"(?<=[、,])", part):
            candidate = current + fragment
            if current and len(sentencepiece.encode(candidate, out_type=str)) > _NLLB_MAX_TOKENS:
                chunks.append(current)
                current = fragment
            else:
                current = candidate
        if current:
            chunks.append(current)
    return chunks


def translate_with_nllb(text: str, settings: Settings = SETTINGS) -> str:
    translator, sentencepiece = _get_nllb(settings)
    output: list[str] = []
    for chunk in _nllb_chunks(text, sentencepiece):
        if chunk.isspace():
            output.append(chunk)
            continue
        translated = _translate_nllb_chunk(chunk, translator, sentencepiece)
        if (
            output
            and not output[-1].endswith((" ", "\n"))
            and not translated.startswith((",", ".", "!", "?", ";", ":"))
        ):
            output.append(" ")
        output.append(translated)
    result = "".join(output).strip()
    if not result:
        raise TranslationError("翻訳結果が空でした。入力文を変えてお試しください。")
    return result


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
        if _nllb_available():
            return _NLLB_PROVIDER
        return "Argos Translate（オフライン）"

    @property
    def offline(self) -> bool:
        return not bool(self._settings.deepl_api_key)

    def is_ready(self) -> bool:
        if self._settings.deepl_api_key:
            return True
        if _nllb_available() and _nllb_model_ready(self._settings):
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
        if _nllb_available():
            try:
                translated = translate_with_nllb(text, self._settings)
            except TranslationError:
                if not _argos_ready():
                    raise
            else:
                return TranslationResult(
                    text=translated,
                    provider=_NLLB_PROVIDER,
                    offline=True,
                    warnings=(
                        "NLLB-200 1.3B によるオフライン翻訳です。"
                        "人名・地名は表記ゆれの確認をおすすめします。",
                    ),
                )
        ensure_argos_model(self._settings)
        translated = translate_with_argos(text, _get_argos_route())
        return TranslationResult(
            text=translated,
            provider="Argos Translate（オフライン）",
            offline=True,
            warnings=(
                "オフラインの神経翻訳です。固有名詞や専門用語は意味の確認をおすすめします。",
            ),
        )


def _argos_ready() -> bool:
    try:
        import argostranslate.package as package

        return any(
            item.from_code == "ja" and item.to_code == "en"
            for item in package.get_installed_packages()
        )
    except ImportError:
        return False


TRANSLATION_SERVICE = TranslationService()
