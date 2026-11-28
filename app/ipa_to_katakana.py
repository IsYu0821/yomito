from dataclasses import dataclass

MONOPHTHONGS = (
    "i",
    "ɪ",
    "ᵻ",
    "e",
    "ɛ",
    "æ",
    "ə",
    "ʌ",
    "ɑ",
    "ɔ",
    "o",
    "ʊ",
    "u",
    "ɜ",
    "ɚ",
    "ɝ",
    "ɐ",
)
DIPHTHONGS = ("eɪ", "aɪ", "ɔɪ", "oʊ", "aʊ", "ɪə", "ɛə", "ʊə")
AFFRICATES = ("tʃ", "dʒ")
CONSONANTS = (
    "p",
    "b",
    "t",
    "d",
    "k",
    "ɡ",
    "g",
    "x",
    "f",
    "v",
    "θ",
    "ð",
    "s",
    "z",
    "ɬ",
    "ʃ",
    "ʒ",
    "m",
    "n",
    "ŋ",
    "l",
    "ɹ",
    "r",
    "ɾ",
    "w",
    "j",
    "h",
    "ʔ",
)
SYLLABIC_CONSONANTS = ("n̩", "m̩", "l̩", "ɹ̩")
VOWELS = MONOPHTHONGS + DIPHTHONGS + SYLLABIC_CONSONANTS
PHONEMES = tuple(sorted(AFFRICATES + CONSONANTS + VOWELS, key=len, reverse=True))
APPROXIMATE_PHONEMES = ("θ", "ð", "ɾ", "ʔ", "x", "ɬ")
PUNCTUATION = {
    ",": "、",
    ".": "。",
    "!": "！",
    "?": "？",
    ":": "：",
    ";": "；",
    "-": "ー",
    "(": "（",
    ")": "）",
    "[": "［",
    "]": "］",
    "{": "｛",
    "}": "｝",
    '"': "”",
    "'": "’",
    "’": "’",
    "‘": "‘",
    "“": "“",
    "…": "…",
    "—": "—",
}
SINGLE_ROWS = {
    "p": ("ピ", "プ", "ペ", "ポ", "パ"),
    "b": ("ビ", "ブ", "ベ", "ボ", "バ"),
    "t": ("ティ", "トゥ", "テ", "ト", "タ"),
    "d": ("ディ", "ドゥ", "デ", "ド", "ダ"),
    "k": ("キ", "ク", "ケ", "コ", "カ"),
    "ɡ": ("ギ", "グ", "ゲ", "ゴ", "ガ"),
    "g": ("ギ", "グ", "ゲ", "ゴ", "ガ"),
    "x": ("ヒ", "フ", "ヘ", "ホ", "ハ"),
    "f": ("フィ", "フ", "フェ", "フォ", "ファ"),
    "v": ("ヴィ", "ヴ", "ヴェ", "ヴォ", "ヴァ"),
    "θ": ("シ", "ス", "スェ", "ソ", "サ"),
    "ð": ("ジ", "ズ", "ゼ", "ゾ", "ザ"),
    "s": ("シ", "ス", "セ", "ソ", "サ"),
    "z": ("ジ", "ズ", "ゼ", "ゾ", "ザ"),
    "ɬ": ("シ", "ス", "セ", "ソ", "サ"),
    "ʃ": ("シ", "シュ", "シェ", "ショ", "シャ"),
    "ʒ": ("ジ", "ジュ", "ジェ", "ジョ", "ジャ"),
    "m": ("ミ", "ム", "メ", "モ", "マ"),
    "n": ("ニ", "ヌ", "ネ", "ノ", "ナ"),
    "ŋ": ("ニ", "ヌ", "ネ", "ノ", "ナ"),
    "l": ("リ", "ル", "レ", "ロ", "ラ"),
    "ɹ": ("リ", "ル", "レ", "ロ", "ラ"),
    "r": ("リ", "ル", "レ", "ロ", "ラ"),
    "ɾ": ("ティ", "トゥ", "テ", "ト", "タ"),
    "h": ("ヒ", "フ", "ヘ", "ホ", "ハ"),
}
CODA = {
    "p": "プ",
    "b": "ブ",
    "t": "ト",
    "d": "ド",
    "k": "ク",
    "ɡ": "グ",
    "g": "グ",
    "x": "ッハ",
    "f": "フ",
    "v": "ヴ",
    "θ": "ス",
    "ð": "ズ",
    "s": "ス",
    "z": "ズ",
    "ɬ": "ス",
    "ʃ": "シュ",
    "ʒ": "ジュ",
    "tʃ": "チ",
    "dʒ": "ジ",
    "m": "ン",
    "n": "ン",
    "ŋ": "ン",
    "l": "ル",
    "r": "アー",
    "ɾ": "ディ",
    "ʔ": "ッ",
}
VOWEL_KANA = {
    "i": "イ",
    "ɪ": "イ",
    "ᵻ": "イ",
    "e": "エ",
    "ɛ": "エ",
    "æ": "ア",
    "ə": "ア",
    "ʌ": "ア",
    "ɑ": "ア",
    "ɔ": "オ",
    "o": "オ",
    "ʊ": "ウ",
    "u": "ウ",
    "ɜ": "アー",
    "ɚ": "アー",
    "ɝ": "アー",
    "ɐ": "ア",
    "eɪ": "エイ",
    "aɪ": "アイ",
    "ɔɪ": "オイ",
    "oʊ": "オー",
    "aʊ": "アウ",
    "ɪə": "イア",
    "ɛə": "エア",
    "ʊə": "ウア",
    "n̩": "ン",
    "m̩": "ン",
    "l̩": "ル",
    "ɹ̩": "アー",
}
SMALL_Y = {
    "i": "ャ",
    "ɪ": "ャ",
    "ᵻ": "ャ",
    "u": "ュ",
    "ʊ": "ュ",
    "e": "ェ",
    "ɛ": "ェ",
    "o": "ョ",
    "ɔ": "ョ",
    "a": "ャ",
    "ɑ": "ャ",
    "æ": "ャ",
    "ə": "ャ",
    "ʌ": "ャ",
    "ɐ": "ャ",
}


@dataclass(frozen=True, slots=True)
class KanaConversion:
    reading: str
    unsupported: tuple[str, ...]
    approximate: tuple[str, ...]
    total_phonemes: int
    mapped_phonemes: int


@dataclass(frozen=True, slots=True)
class _Phoneme:
    symbol: str
    stressed: bool = False
    long: bool = False
    nasalized: bool = False
    palatalized: bool = False


@dataclass(frozen=True, slots=True)
class _Unknown:
    symbol: str


type _Unit = _Phoneme | _Unknown | str


def _vowel_index(vowel: str) -> int:
    if vowel in {"i", "ɪ", "ᵻ", "ɪə"}:
        return 0
    if vowel in {"u", "ʊ", "ʊə"}:
        return 1
    if vowel in {"e", "ɛ", "eɪ", "ɛə"}:
        return 2
    if vowel in {"o", "ɔ", "ɔɪ", "oʊ"}:
        return 3
    return 4


def _parse(ipa: str) -> list[_Unit]:
    units: list[_Unit] = []
    index = 0
    stressed = False
    while index < len(ipa):
        char = ipa[index]
        if char in "ˈˌ":
            stressed = True
            index += 1
            continue
        if char in "\u0361\u034f":
            index += 1
            continue
        if char == "\u0303":
            if units and isinstance(units[-1], _Phoneme):
                previous = units[-1]
                units[-1] = _Phoneme(
                    symbol=previous.symbol,
                    stressed=previous.stressed,
                    long=previous.long,
                    nasalized=True,
                    palatalized=previous.palatalized,
                )
            else:
                units.append(_Unknown(char))
            index += 1
            continue
        if char == "\u02b2":
            if units and isinstance(units[-1], _Phoneme):
                previous = units[-1]
                units[-1] = _Phoneme(
                    symbol=previous.symbol,
                    stressed=previous.stressed,
                    long=previous.long,
                    nasalized=previous.nasalized,
                    palatalized=True,
                )
            else:
                units.append(_Unknown(char))
            index += 1
            continue
        if char.isspace():
            units.append(" ")
            index += 1
            continue
        if char in PUNCTUATION:
            units.append(PUNCTUATION[char])
            index += 1
            continue
        symbol = next((phone for phone in PHONEMES if ipa.startswith(phone, index)), None)
        if symbol is None:
            units.append(_Unknown(char))
            index += 1
            continue
        index += len(symbol)
        long = index < len(ipa) and ipa[index] == "ː"
        while index < len(ipa) and ipa[index] == "ː":
            long = True
            index += 1
        unit = _Phoneme(symbol=symbol, stressed=stressed, long=long)
        units.append(unit)
        if symbol in VOWELS:
            stressed = False
    return units


def _render_single(consonant: str, vowel: str, long: bool = False) -> str:
    if consonant in {"w", "j"}:
        if consonant == "w":
            reading = {
                "i": "ウィ",
                "ɪ": "ウィ",
                "u": "ウ",
                "ʊ": "ウ",
                "e": "ウェ",
                "ɛ": "ウェ",
                "o": "ウォ",
                "ɔ": "ウォ",
                "ɜ": "ワー",
                "ɚ": "ワー",
                "ɝ": "ワー",
                "a": "ワ",
                "ɑ": "ワ",
                "æ": "ワ",
                "ə": "ワ",
                "ʌ": "ワ",
                "ɐ": "ワ",
            }.get(vowel)
            if reading is None:
                reading = ("ウィ", "ウ", "ウェ", "ウォ", "ワ")[_vowel_index(vowel)]
        else:
            reading = {
                "i": "イ",
                "ɪ": "イ",
                "u": "ユ",
                "ʊ": "ユ",
                "e": "エ",
                "ɛ": "エ",
                "o": "ヨ",
                "ɔ": "ヨ",
                "a": "ヤ",
                "ɑ": "ヤ",
                "æ": "ヤ",
                "ə": "ヤ",
                "ʌ": "ヤ",
                "ɐ": "ヤ",
            }.get(vowel)
            if reading is None:
                reading = ("イ", "ユ", "エ", "ヨ", "ヤ")[_vowel_index(vowel)]
    elif consonant in {"tʃ", "dʒ"}:
        rows = {
            "tʃ": ("チ", "チュ", "チェ", "チョ", "チャ"),
            "dʒ": ("ジ", "ジュ", "ジェ", "ジョ", "ジャ"),
        }
        reading = rows[consonant][_vowel_index(vowel)]
    else:
        row = SINGLE_ROWS.get(consonant)
        if row is None:
            return ""
        reading = row[_vowel_index(vowel)]
    if vowel == "ɚ" and consonant in {"k", "ɡ", "g"}:
        reading = "ゴー" if consonant in {"ɡ", "g"} else "コー"
    elif vowel == "æ" and consonant in {"k", "ɡ", "g"}:
        reading = "ギャ" if consonant in {"ɡ", "g"} else "キャ"
    elif vowel == "ə" and consonant in {"ʃ", "ʒ", "tʃ", "dʒ"}:
        reading = {"ʃ": "ショ", "ʒ": "ジョ", "tʃ": "チョ", "dʒ": "ジョ"}[consonant]
    elif vowel in DIPHTHONGS and reading:
        reading += VOWEL_KANA[vowel][1:]
    elif vowel in {"ɚ", "ɝ"} and reading and not reading.endswith("ー"):
        reading += "ー"
    if long and reading and not reading.endswith("ー"):
        reading += "ー"
    return reading


def _render_onset(cluster: str, vowel: str, long: bool = False) -> str:
    if not cluster:
        return ""
    if cluster in AFFRICATES:
        return _render_single(cluster, vowel, long)
    if len(cluster) > 1 and cluster[1] == "j":
        base_vowel = "e" if cluster[0] in {"t", "d"} else "i"
        base = _render_single(cluster[0], base_vowel)
        small = SMALL_Y.get(vowel)
        if base and small:
            reading = base + small
            return reading + ("ー" if long and not reading.endswith("ー") else "")
    if len(cluster) > 1 and cluster[0] in {"m", "n", "ŋ"}:
        return "ン" + _render_onset(cluster[1:], vowel, long)
    if len(cluster) > 1 and cluster[0] == "s":
        return "ス" + _render_onset(cluster[1:], vowel, long)
    if len(cluster) > 1:
        return CODA.get(cluster[0], "") + _render_onset(cluster[1:], vowel, long)
    return _render_single(cluster, vowel, long)


def _render_vowel(phoneme: _Phoneme) -> str:
    reading = VOWEL_KANA.get(phoneme.symbol, "")
    if phoneme.long and reading and not reading.endswith("ー"):
        reading += "ー"
    return reading


def _render_coda(cluster: str, output: str, previous: _Phoneme | None) -> str:
    reading = ""
    if (
        len(cluster) == 1
        and cluster in {"p", "t", "k"}
        and previous is not None
        and previous.stressed
        and previous.symbol in MONOPHTHONGS
        and not previous.long
    ):
        reading += "ッ"
    if cluster in AFFRICATES:
        reading += CODA[cluster]
        return reading
    for consonant in cluster:
        if consonant in {"ɹ", "r"}:
            if not output.endswith("ー"):
                reading += "アー"
        else:
            reading += CODA.get(consonant, "")
    return reading


def _render_units(units: list[_Unit]) -> KanaConversion:
    output = ""
    onset = ""
    previous_vowel: _Phoneme | None = None
    unsupported: list[str] = []
    approximate: list[str] = []
    total = 0
    mapped = 0

    for unit in units:
        if isinstance(unit, str):
            output += _render_coda(onset, output, previous_vowel)
            onset = ""
            output += unit
            continue
        total += 1
        if isinstance(unit, _Unknown):
            output += _render_coda(onset, output, previous_vowel)
            onset = ""
            output += "〓"
            unsupported.append(unit.symbol)
            continue
        if unit.symbol in APPROXIMATE_PHONEMES:
            approximate.append(unit.symbol)
        if unit.nasalized:
            approximate.append("̃")
        if unit.palatalized:
            approximate.append("ʲ")
        if unit.symbol in VOWELS:
            if unit.symbol in SYLLABIC_CONSONANTS:
                output += _render_coda(onset, output, previous_vowel)
                onset = ""
                output += _render_vowel(unit)
            elif onset:
                if onset == "ʔ":
                    output += "ッ" + _render_vowel(unit)
                else:
                    output += _render_onset(onset, unit.symbol, unit.long) or _render_vowel(unit)
                onset = ""
            else:
                output += _render_vowel(unit)
            previous_vowel = unit
        else:
            onset += unit.symbol
        mapped += 1
    output += _render_coda(onset, output, previous_vowel)
    return KanaConversion(
        reading=output,
        unsupported=tuple(dict.fromkeys(unsupported)),
        approximate=tuple(dict.fromkeys(approximate)),
        total_phonemes=total,
        mapped_phonemes=mapped,
    )


def ipa_to_katakana(ipa: str) -> KanaConversion:
    return _render_units(_parse(ipa))
