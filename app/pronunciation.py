import re
from dataclasses import dataclass
from threading import Lock

import espeakng_loader
import pronouncing
from phonemizer import phonemize
from phonemizer.backend.espeak.wrapper import EspeakWrapper

from app.ipa_to_katakana import KanaConversion, ipa_to_katakana


@dataclass(frozen=True, slots=True)
class PronunciationResult:
    ipa: str
    reading: str
    engine: str
    voice: str
    unsupported: tuple[str, ...]
    approximate: tuple[str, ...]
    total_phonemes: int
    mapped_phonemes: int
    unknown_words: tuple[str, ...]
    heteronyms: tuple[str, ...]


class PronunciationError(RuntimeError):
    pass


class PronunciationService:
    def __init__(self) -> None:
        self._lock = Lock()
        self._configured = False
        self._engine = "eSpeak NG"

    def _configure(self) -> None:
        if self._configured:
            return
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
        version = EspeakWrapper().version
        self._engine = f"eSpeak NG {'.'.join(str(part) for part in version)}"
        self._configured = True

    def analyze(self, text: str) -> PronunciationResult:
        with self._lock:
            self._configure()
            try:
                ipa = phonemize(
                    text,
                    language="en-us",
                    backend="espeak",
                    preserve_punctuation=True,
                    with_stress=True,
                    strip=True,
                    njobs=1,
                )
            except RuntimeError as error:
                raise PronunciationError("発音を解析できませんでした。") from error
        conversion = _convert(_normalize_ipa_for_reading(ipa))
        unknown_words, heteronyms = _audit_words(text)
        return PronunciationResult(
            ipa=ipa,
            reading=conversion.reading,
            engine=self._engine,
            voice="en-US",
            unsupported=conversion.unsupported,
            approximate=conversion.approximate,
            total_phonemes=conversion.total_phonemes,
            mapped_phonemes=conversion.mapped_phonemes,
            unknown_words=unknown_words,
            heteronyms=heteronyms,
        )


def _normalize_ipa_for_reading(ipa: str) -> str:
    return re.sub(r"\.(?=[^\s])", " ", ipa)


def _convert(ipa: str) -> KanaConversion:
    if not ipa.strip():
        raise PronunciationError("英語の発音を取得できませんでした。")
    return ipa_to_katakana(ipa)


def _dictionary_key(word: str) -> str:
    normalized = word.lower().replace("’", "'")
    if normalized.endswith("'s"):
        normalized = normalized[:-2]
    return normalized


def _audit_words(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    unknown: dict[str, str] = {}
    heteronyms: dict[str, str] = {}
    for match in re.finditer(r"[A-Za-z]+(?:['’][A-Za-z]+)*", text):
        word = match.group(0)
        key = _dictionary_key(word)
        pronunciations = pronouncing.phones_for_word(key)
        if not pronunciations:
            unknown.setdefault(key, word)
            continue
        vowel_patterns = {re.sub(r"\d", "", phones) for phones in pronunciations}
        if len(vowel_patterns) > 1:
            heteronyms.setdefault(key, word)
    return tuple(unknown.values()), tuple(heteronyms.values())


PRONUNCIATION_SERVICE = PronunciationService()
