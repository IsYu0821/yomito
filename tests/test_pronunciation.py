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
    assert result.reading == "イット イズ アット テン エーエム"


def test_proper_noun_reading_uses_source_glossary() -> None:
    result = PronunciationService().analyze(
        "Taro Yamada met Hanako Suzuki in Shibuya, Tokyo.",
        "山田太郎は東京の渋谷で鈴木花子に会いました。",
    )
    assert result.reading == "タロウ ヤマダ メット ハナコ スズキ イン シブヤ、 トーキョー。"


def test_place_name_reading_uses_phrase_dictionary() -> None:
    result = PronunciationService().analyze("Michael Smith lives in New York and Los Angeles.")
    assert result.reading == "マイケル スミス ライヴズ イン ニューヨーク アンド ロサンゼルス。"
