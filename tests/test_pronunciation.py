from app.ipa_to_katakana import ipa_to_katakana
from app.pronunciation import PronunciationService


def test_espeak_ipa_and_reading() -> None:
    result = PronunciationService().analyze("Hello, world!")
    assert result.ipa == "həlˈoʊ, wˈɜːld!"
    assert result.reading == "ハロー、 ワールド！"
    assert result.voice == "en-US"
    assert result.engine.startswith("eSpeak NG ")
    assert result.unsupported == ()
    assert result.mapped_phonemes == result.total_phonemes


def test_dictionary_flags_unknown_word() -> None:
    result = PronunciationService().analyze("Welcome to Zzyzx.")
    assert "Zzyzx" in result.unknown_words
    assert ipa_to_katakana(result.ipa).unsupported == ()


def test_dictionary_flags_context_sensitive_words() -> None:
    result = PronunciationService().analyze("I read the record live.")
    assert {"read", "record", "live"}.issubset(result.heteronyms)
    assert result.reading == "アイ リード ザ レコード ライヴ。"


def test_flap_and_abbreviation_reading() -> None:
    result = PronunciationService().analyze("It is at 10 a.m.")
    assert result.reading.startswith("イディ イズ")
    assert "エイ エン" in result.reading
