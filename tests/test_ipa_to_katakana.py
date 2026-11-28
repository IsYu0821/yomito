import pytest

from app.ipa_to_katakana import CONSONANTS, DIPHTHONGS, MONOPHTHONGS, ipa_to_katakana


@pytest.mark.parametrize(
    ("ipa", "reading"),
    [
        ("həlˈoʊ, wˈɜːld!", "ハロー、 ワールド！"),
        ("aɪ ɹˈiːd ðə ɹˈɛkɚd lˈaɪv.", "アイ リード ザ レコード ライヴ。"),
        ("kˈæt", "キャット"),
        ("hˈænd", "ハンド"),
        ("bˈɛɾɚ", "ベター"),
        ("wˈɔːɾɚ", "ウォーター"),
        ("bˈʌʔn̩", "バッン"),
        ("vˈɪʒən", "ヴィジョン"),
        ("mˈɛʒɚ", "メジャー"),
        ("kəmpjˈuːɾɚ", "カンピューター"),
        ("ɹˈɛkɚd", "レコード"),
        ("θˈɪŋ", "シン"),
        ("ðˈɪs", "ジス"),
        ("ʔə", "ッア"),
    ],
)
def test_ipa_examples(ipa: str, reading: str) -> None:
    result = ipa_to_katakana(ipa)
    assert result.reading == reading
    assert result.unsupported == ()
    assert result.mapped_phonemes == result.total_phonemes


@pytest.mark.parametrize("phoneme", CONSONANTS + MONOPHTHONGS + DIPHTHONGS)
def test_every_supported_phoneme_is_mapped(phoneme: str) -> None:
    ipa = f"{phoneme}ə" if phoneme in CONSONANTS else phoneme
    result = ipa_to_katakana(ipa)
    assert result.reading
    assert result.unsupported == ()
    assert result.mapped_phonemes == result.total_phonemes


def test_unknown_symbols_fail_closed() -> None:
    result = ipa_to_katakana("hɛlˈoʊ ʍ")
    assert result.reading == "ヘロー 〓"
    assert result.unsupported == ("ʍ",)
    assert result.mapped_phonemes < result.total_phonemes


def test_approximate_symbols_are_reported() -> None:
    result = ipa_to_katakana("θˈɪŋ ðˈɪs bˈɛɾɚ")
    assert result.approximate == ("θ", "ð", "ɾ")


def test_extended_espeak_symbols() -> None:
    result = ipa_to_katakana("bᵻfˈɔːɹ ˈɑ̃s bɑːx")
    assert result.reading == "ビフォー アス バーッハ"
    assert result.unsupported == ()
    assert set(result.approximate) == {"̃", "x"}


def test_ascii_phoneme_alias() -> None:
    result = ipa_to_katakana("ɐbrjˈuːtɪn")
    assert result.reading == "アブリューティン"
    assert result.unsupported == ()


def test_palatalization_lateral_fricative_and_repeated_length() -> None:
    result = ipa_to_katakana("ˈɑːɹɡʲaɪl dˈɛsɬɚ wˈiːː")
    assert result.reading == "アーガイル デスサー ウィー"
    assert result.unsupported == ()
    assert set(result.approximate) == {"ʲ", "ɬ"}


def test_conversion_is_deterministic() -> None:
    ipa = "ɡˈʊd mˈɔːɹnɪŋ ænd wˈɛlkʌm tə ðə nˈuːz"
    assert ipa_to_katakana(ipa) == ipa_to_katakana(ipa)
