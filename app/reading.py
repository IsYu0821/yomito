import re
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Any

import pronouncing
from num2words import num2words

from app.ipa_to_katakana import ipa_to_katakana

PHRASE_READINGS: dict[tuple[str, ...], str] = {
    ("new", "york"): "ニューヨーク",
    ("los", "angeles"): "ロサンゼルス",
    ("san", "francisco"): "サンフランシスコ",
    ("las", "vegas"): "ラスベガス",
    ("united", "states"): "ユナイテッドステイツ",
    ("united", "kingdom"): "ユナイテッドキングダム",
    ("hong", "kong"): "ホンコン",
    ("south", "korea"): "サウスコリア",
    ("north", "korea"): "ノースコリア",
    ("saudi", "arabia"): "サウジアラビア",
    ("sri", "lanka"): "スリランカ",
    ("new", "zealand"): "ニュージーランド",
    ("south", "africa"): "サウスアフリカ",
    ("buenos", "aires"): "ブエノスアイレス",
    ("rio", "de", "janeiro"): "リオデジャネイロ",
}

WORD_READINGS: dict[str, str] = {
    "a": "ア",
    "an": "アン",
    "the": "ザ",
    "of": "オブ",
    "to": "トゥー",
    "in": "イン",
    "on": "オン",
    "at": "アット",
    "for": "フォー",
    "with": "ウィズ",
    "from": "フロム",
    "by": "バイ",
    "about": "アバウト",
    "as": "アズ",
    "into": "イントゥー",
    "over": "オーバー",
    "under": "アンダー",
    "after": "アフター",
    "before": "ビフォー",
    "between": "ビトゥイーン",
    "during": "デュアリング",
    "without": "ウィズアウト",
    "through": "スルー",
    "around": "アラウンド",
    "up": "アップ",
    "down": "ダウン",
    "out": "アウト",
    "off": "オフ",
    "again": "アゲイン",
    "then": "ゼン",
    "than": "ザン",
    "so": "ソー",
    "if": "イフ",
    "because": "ビコーズ",
    "while": "ワイル",
    "when": "ホウェン",
    "where": "ホウェア",
    "why": "ホワイ",
    "how": "ハウ",
    "what": "ホワット",
    "which": "ウィッチ",
    "who": "フー",
    "whom": "フーム",
    "whose": "フーズ",
    "this": "ジス",
    "that": "ザット",
    "these": "ジーズ",
    "those": "ゾーズ",
    "it": "イット",
    "its": "イッツ",
    "he": "ヒー",
    "him": "ヒム",
    "his": "ヒズ",
    "she": "シー",
    "her": "ハー",
    "hers": "ハーズ",
    "they": "ゼイ",
    "them": "ゼム",
    "their": "ゼア",
    "theirs": "ゼアズ",
    "we": "ウィー",
    "us": "アス",
    "our": "アワー",
    "ours": "アワーズ",
    "you": "ユー",
    "your": "ユア",
    "yours": "ユアーズ",
    "i": "アイ",
    "me": "ミー",
    "my": "マイ",
    "mine": "マイン",
    "am": "アム",
    "is": "イズ",
    "are": "アー",
    "was": "ワズ",
    "were": "ワー",
    "be": "ビー",
    "been": "ビーン",
    "being": "ビーイング",
    "have": "ハブ",
    "has": "ハズ",
    "had": "ハッド",
    "having": "ハビング",
    "do": "ドゥー",
    "does": "ダズ",
    "did": "ディド",
    "done": "ダン",
    "doing": "ドゥーイング",
    "will": "ウィル",
    "would": "ウッド",
    "can": "キャン",
    "could": "クッド",
    "shall": "シャル",
    "should": "シュッド",
    "may": "メイ",
    "might": "マイト",
    "must": "マスト",
    "not": "ノット",
    "no": "ノー",
    "yes": "イエス",
    "and": "アンド",
    "but": "バット",
    "or": "オア",
    "nor": "ノア",
    "too": "トゥー",
    "very": "ベリー",
    "just": "ジャスト",
    "only": "オンリー",
    "also": "オールソー",
    "there": "ゼア",
    "here": "ヒア",
    "now": "ナウ",
    "today": "トゥデイ",
    "tomorrow": "トゥモロー",
    "yesterday": "イエスタデイ",
    "morning": "モーニング",
    "afternoon": "アフタヌーン",
    "evening": "イーブニング",
    "night": "ナイト",
    "week": "ウィーク",
    "month": "マンス",
    "year": "イヤー",
    "day": "デイ",
    "time": "タイム",
    "people": "ピープル",
    "man": "マン",
    "woman": "ウーマン",
    "child": "チャイルド",
    "children": "チルドレン",
    "world": "ワールド",
    "life": "ライフ",
    "work": "ワーク",
    "school": "スクール",
    "company": "カンパニー",
    "meeting": "ミーティング",
    "library": "ライブラリー",
    "restaurant": "レストラン",
    "computer": "コンピューター",
    "comfortable": "コンフォタブル",
    "beautiful": "ビューティフル",
    "interesting": "インタレスティング",
    "important": "インポータント",
    "different": "ディファレント",
    "delicious": "デリシャス",
    "convenient": "コンビニエント",
    "station": "ステーション",
    "airport": "エアポート",
    "hotel": "ホテル",
    "hospital": "ホスピタル",
    "university": "ユニバーシティー",
    "office": "オフィス",
    "family": "ファミリー",
    "friend": "フレンド",
    "teacher": "ティーチャー",
    "student": "スチューデント",
    "doctor": "ドクター",
    "engineer": "エンジニア",
    "president": "プレジデント",
    "manager": "マネージャー",
    "customer": "カスタマー",
    "schedule": "スケジュール",
    "project": "プロジェクト",
    "report": "レポート",
    "presentation": "プレゼンテーション",
    "document": "ドキュメント",
    "email": "メール",
    "telephone": "テレフォン",
    "number": "ナンバー",
    "address": "アドレス",
    "question": "クエスチョン",
    "answer": "アンサー",
    "problem": "プロブレム",
    "solution": "ソリューション",
    "service": "サービス",
    "product": "プロダクト",
    "price": "プライス",
    "quality": "クオリティー",
    "safety": "セーフティー",
    "security": "セキュリティー",
    "privacy": "プライバシー",
    "translation": "トランスレーション",
    "pronunciation": "プロナンシエーション",
    "accuracy": "アキュラシー",
    "hello": "ハロー",
    "goodbye": "グッバイ",
    "please": "プリーズ",
    "thanks": "サンクス",
    "thank": "サンク",
    "sorry": "ソーリー",
    "welcome": "ウェルカム",
    "michael": "マイケル",
    "emily": "エミリー",
    "smith": "スミス",
    "johnson": "ジョンソン",
    "john": "ジョン",
    "mary": "メアリー",
    "james": "ジェームズ",
    "david": "デイビッド",
    "robert": "ロバート",
    "jennifer": "ジェニファー",
    "linda": "リンダ",
    "william": "ウィリアム",
    "richard": "リチャード",
    "joseph": "ジョセフ",
    "thomas": "トーマス",
    "charles": "チャールズ",
    "christopher": "クリストファー",
    "daniel": "ダニエル",
    "matthew": "マシュー",
    "anthony": "アンソニー",
    "mark": "マーク",
    "donald": "ドナルド",
    "steven": "スティーブン",
    "paul": "ポール",
    "andrew": "アンドリュー",
    "joshua": "ジョシュア",
    "kenneth": "ケネス",
    "kevin": "ケビン",
    "brian": "ブライアン",
    "george": "ジョージ",
    "edward": "エドワード",
    "ronald": "ロナルド",
    "timothy": "ティモシー",
    "jason": "ジェイソン",
    "jeffrey": "ジェフリー",
    "ryan": "ライアン",
    "jacob": "ジェイコブ",
    "gary": "ゲイリー",
    "nicholas": "ニコラス",
    "eric": "エリック",
    "jonathan": "ジョナサン",
    "stephen": "スティーブン",
    "larry": "ラリー",
    "justin": "ジャスティン",
    "scott": "スコット",
    "brandon": "ブランドン",
    "benjamin": "ベンジャミン",
    "samuel": "サミュエル",
    "gregory": "グレゴリー",
    "frank": "フランク",
    "alexander": "アレクサンダー",
    "raymond": "レイモンド",
    "patrick": "パトリック",
    "jack": "ジャック",
    "dennis": "デニス",
    "jerry": "ジェリー",
    "tyler": "タイラー",
    "aaron": "アーロン",
    "jose": "ホセ",
    "adam": "アダム",
    "henry": "ヘンリー",
    "nathan": "ネイサン",
    "douglas": "ダグラス",
    "zachary": "ザカリー",
    "peter": "ピーター",
    "kyle": "カイル",
    "walter": "ウォルター",
    "ethan": "イーサン",
    "jeremy": "ジェレミー",
    "harold": "ハロルド",
    "keith": "キース",
    "christian": "クリスチャン",
    "roger": "ロジャー",
    "noah": "ノア",
    "gerald": "ジェラルド",
    "carl": "カール",
    "terry": "テリー",
    "sean": "ショーン",
    "austin": "オースティン",
    "arthur": "アーサー",
    "lawrence": "ローレンス",
    "jesse": "ジェシー",
    "dylan": "ディラン",
    "bryan": "ブライアン",
    "joe": "ジョー",
    "jordan": "ジョーダン",
    "billy": "ビリー",
    "bruce": "ブルース",
    "albert": "アルバート",
    "willie": "ウィリー",
    "gabriel": "ガブリエル",
    "logan": "ローガン",
    "alan": "アラン",
    "juan": "フアン",
    "wayne": "ウェイン",
    "roy": "ロイ",
    "ralph": "ラルフ",
    "randy": "ランディ",
    "eugene": "ユージーン",
    "vincent": "ビンセント",
    "russell": "ラッセル",
    "elijah": "イライジャ",
    "louis": "ルイス",
    "bobby": "ボビー",
    "philip": "フィリップ",
    "johnny": "ジョニー",
    "bradley": "ブラッドリー",
    "susan": "スーザン",
    "jessica": "ジェシカ",
    "sarah": "サラ",
    "karen": "カレン",
    "nancy": "ナンシー",
    "lisa": "リサ",
    "betty": "ベティ",
    "margaret": "マーガレット",
    "sandra": "サンドラ",
    "ashley": "アシュリー",
    "kimberly": "キンバリー",
    "donna": "ドナ",
    "michelle": "ミシェル",
    "carol": "キャロル",
    "amanda": "アマンダ",
    "melissa": "メリッサ",
    "deborah": "デボラ",
    "stephanie": "ステファニー",
    "rebecca": "レベッカ",
    "sharon": "シャロン",
    "laura": "ローラ",
    "cynthia": "シンシア",
    "kathleen": "キャスリーン",
    "amy": "エイミー",
    "shirley": "シャーリー",
    "angela": "アンジェラ",
    "helen": "ヘレン",
    "anna": "アナ",
    "brenda": "ブレンダ",
    "pamela": "パメラ",
    "nicole": "ニコール",
    "samantha": "サマンサ",
    "katherine": "キャサリン",
    "christine": "クリスティーン",
    "debra": "デブラ",
    "rachel": "レイチェル",
    "carolyn": "キャロリン",
    "janet": "ジャネット",
    "catherine": "キャサリン",
    "maria": "マリア",
    "heather": "ヘザー",
    "diane": "ダイアン",
    "ruth": "ルース",
    "julie": "ジュリー",
    "olivia": "オリビア",
    "joyce": "ジョイス",
    "virginia": "バージニア",
    "victoria": "ビクトリア",
    "kelly": "ケリー",
    "lauren": "ローレン",
    "christina": "クリスティーナ",
    "joan": "ジョーン",
    "evelyn": "イブリン",
    "judith": "ジュディス",
    "megan": "メーガン",
    "cheryl": "シェリル",
    "andrea": "アンドレア",
    "hannah": "ハンナ",
    "martha": "マーサ",
    "jacqueline": "ジャクリーン",
    "frances": "フランシス",
    "gloria": "グロリア",
    "ann": "アン",
    "teresa": "テレサ",
    "kathryn": "キャスリン",
    "sara": "サラ",
    "janice": "ジャニス",
    "jean": "ジーン",
    "alice": "アリス",
    "madison": "マディソン",
    "doris": "ドリス",
    "abigail": "アビゲイル",
    "julia": "ジュリア",
    "judy": "ジュディ",
    "grace": "グレース",
    "denise": "デニス",
    "amber": "アンバー",
    "marilyn": "マリリン",
    "beverly": "ビバリー",
    "danielle": "ダニエル",
    "theresa": "テレサ",
    "sophia": "ソフィア",
    "marie": "マリー",
    "diana": "ダイアナ",
    "brittany": "ブリタニー",
    "natalie": "ナタリー",
    "isabella": "イザベラ",
    "charlotte": "シャーロット",
    "rose": "ローズ",
    "alexis": "アレクシス",
    "kayla": "ケイラ",
    "tokyo": "トーキョー",
    "osaka": "オーサカ",
    "kyoto": "キョート",
    "kobe": "コーベ",
    "hokkaido": "ホッカイドー",
    "shibuya": "シブヤ",
    "shinjuku": "シンジュク",
    "ikebukuro": "イケブクロ",
    "shinagawa": "シナガワ",
    "ueno": "ウエノ",
    "akihabara": "アキハバラ",
    "ginza": "ギンザ",
    "roppongi": "ロッポンギ",
    "ebisu": "エビス",
    "meguro": "メグロ",
    "setagaya": "セタガヤ",
    "suginami": "スギナミ",
    "nerima": "ネリマ",
    "adachi": "アダチ",
    "katsushika": "カツシカ",
    "edogawa": "エドガワ",
    "ota": "オオタ",
    "yokohama": "ヨコハマ",
    "kawasaki": "カワサキ",
    "chiba": "チバ",
    "saitama": "サイタマ",
    "nagoya": "ナゴヤ",
    "sapporo": "サッポロ",
    "sendai": "センダイ",
    "hiroshima": "ヒロシマ",
    "nagasaki": "ナガサキ",
    "fukuoka": "フクオカ",
    "okinawa": "オキナワ",
    "narita": "ナリタ",
    "haneda": "ハネダ",
    "fuji": "フジ",
    "mount": "マウント",
    "mt": "マウント",
    "america": "アメリカ",
    "japan": "ジャパン",
    "china": "チャイナ",
    "korea": "コリア",
    "england": "イングランド",
    "france": "フランス",
    "germany": "ジャーマニー",
    "italy": "イタリー",
    "spain": "スペイン",
    "canada": "カナダ",
    "australia": "オーストラリア",
    "brazil": "ブラジル",
    "india": "インディア",
    "russia": "ロシア",
    "mexico": "メキシコ",
    "singapore": "シンガポール",
    "thailand": "タイ",
    "vietnam": "ベトナム",
    "indonesia": "インドネシア",
    "philippines": "フィリピン",
    "malaysia": "マレーシア",
    "taiwan": "タイワン",
    "london": "ロンドン",
    "paris": "パリ",
    "berlin": "ベルリン",
    "rome": "ローム",
    "madrid": "マドリード",
    "beijing": "ベイジン",
    "seoul": "ソウル",
    "sydney": "シドニー",
    "toronto": "トロント",
    "vancouver": "バンクーバー",
    "chicago": "シカゴ",
    "boston": "ボストン",
    "seattle": "シアトル",
    "washington": "ワシントン",
    "miami": "マイアミ",
    "houston": "ヒューストン",
    "dallas": "ダラス",
    "phoenix": "フェニックス",
    "denver": "デンバー",
    "atlanta": "アトランタ",
    "philadelphia": "フィラデルフィア",
    "sony": "ソニー",
    "toyota": "トヨタ",
    "honda": "ホンダ",
    "nissan": "ニッサン",
    "nintendo": "ニンテンドー",
    "panasonic": "パナソニック",
    "softbank": "ソフトバンク",
    "google": "グーグル",
    "apple": "アップル",
    "microsoft": "マイクロソフト",
    "amazon": "アマゾン",
    "facebook": "フェイスブック",
    "twitter": "ツイッター",
    "meta": "メタ",
    "tesla": "テスラ",
    "starbucks": "スターバックス",
    "mcdonalds": "マクドナルド",
    "a.m.": "エーエム",
    "p.m.": "ピーエム",
    "pm": "ピーエム",
    "mr": "ミスター",
    "mrs": "ミセス",
    "ms": "ミズ",
    "dr": "ドクター",
    "prof": "プロフェッサー",
    "jr": "ジュニア",
    "sr": "シニア",
    "inc": "インク",
    "ltd": "リミテッド",
    "etc": "エトセトラ",
    "vs": "バーサス",
    "it's": "イッツ",
    "i'm": "アイム",
    "you're": "ユア",
    "we're": "ウィア",
    "they're": "ゼア",
    "he's": "ヒーズ",
    "she's": "シーズ",
    "that's": "ザッツ",
    "what's": "ホワッツ",
    "don't": "ドント",
    "doesn't": "ダズント",
    "didn't": "ディドント",
    "can't": "キャント",
    "couldn't": "クドント",
    "won't": "ウォント",
    "wouldn't": "ウドント",
    "shouldn't": "シュドント",
    "isn't": "イズント",
    "aren't": "アーント",
    "wasn't": "ワズント",
    "weren't": "ワーント",
    "haven't": "ハブント",
    "hasn't": "ハズント",
    "hadn't": "ハドント",
}

ACRONYM_READINGS: dict[str, str] = {
    "NASA": "ナサ",
    "NATO": "ナトー",
    "UNESCO": "ユネスコ",
    "AIDS": "エイズ",
    "SARS": "サーズ",
    "COVID": "コビッド",
    "OPEC": "オペック",
    "FIFA": "フィファ",
    "IOC": "アイオーシー",
}

LETTER_READINGS: dict[str, str] = {
    "a": "エー",
    "b": "ビー",
    "c": "シー",
    "d": "ディー",
    "e": "イー",
    "f": "エフ",
    "g": "ジー",
    "h": "エイチ",
    "i": "アイ",
    "j": "ジェー",
    "k": "ケー",
    "l": "エル",
    "m": "エム",
    "n": "エヌ",
    "o": "オー",
    "p": "ピー",
    "q": "キュー",
    "r": "アール",
    "s": "エス",
    "t": "ティー",
    "u": "ユー",
    "v": "ヴィー",
    "w": "ダブリュー",
    "x": "エックス",
    "y": "ワイ",
    "z": "ゼット",
}

PUNCTUATION = {
    ",": "、",
    ".": "。",
    "!": "！",
    "?": "？",
    ":": "：",
    ";": "；",
    "-": "・",
    "—": "―",
    "/": "／",
    "(": "（",
    ")": "）",
    "[": "［",
    "]": "］",
    "{": "｛",
    "}": "｝",
    '"': "”",
    "'": "’",
    "’": "’",
    "“": "“",
    "”": "”",
    "…": "…",
}

KANA_ROMAJI = {
    "キャ": "kya",
    "キュ": "kyu",
    "キョ": "kyo",
    "キェ": "kye",
    "ギャ": "gya",
    "ギュ": "gyu",
    "ギョ": "gyo",
    "シャ": "sha",
    "シュ": "shu",
    "ショ": "sho",
    "シェ": "she",
    "ジャ": "ja",
    "ジュ": "ju",
    "ジョ": "jo",
    "ジェ": "je",
    "チャ": "cha",
    "チュ": "chu",
    "チョ": "cho",
    "チェ": "che",
    "ニャ": "nya",
    "ニュ": "nyu",
    "ニョ": "nyo",
    "ヒャ": "hya",
    "ヒュ": "hyu",
    "ヒョ": "hyo",
    "ビャ": "bya",
    "ビュ": "byu",
    "ビョ": "byo",
    "ピャ": "pya",
    "ピュ": "pyu",
    "ピョ": "pyo",
    "ミャ": "mya",
    "ミュ": "myu",
    "ミョ": "myo",
    "リャ": "rya",
    "リュ": "ryu",
    "リョ": "ryo",
    "ティ": "ti",
    "ディ": "di",
    "トゥ": "tu",
    "ドゥ": "du",
    "ツァ": "tsa",
    "ツィ": "tsi",
    "ツェ": "tse",
    "ツォ": "tso",
    "ファ": "fa",
    "フィ": "fi",
    "フュ": "fyu",
    "フェ": "fe",
    "フォ": "fo",
    "ウィ": "wi",
    "ウェ": "we",
    "ウォ": "wo",
    "ヴァ": "va",
    "ヴィ": "vi",
    "ヴェ": "ve",
    "ヴォ": "vo",
    "ヴュ": "vyu",
    "クァ": "kwa",
    "クィ": "kwi",
    "クェ": "kwe",
    "クォ": "kwo",
    "グァ": "gwa",
    "グィ": "gwi",
    "グェ": "gwe",
    "グォ": "gwo",
    "スィ": "si",
    "ズィ": "zi",
    "イェ": "ye",
    "ア": "a",
    "イ": "i",
    "ウ": "u",
    "エ": "e",
    "オ": "o",
    "カ": "ka",
    "キ": "ki",
    "ク": "ku",
    "ケ": "ke",
    "コ": "ko",
    "ガ": "ga",
    "ギ": "gi",
    "グ": "gu",
    "ゲ": "ge",
    "ゴ": "go",
    "サ": "sa",
    "シ": "shi",
    "ス": "su",
    "セ": "se",
    "ソ": "so",
    "ザ": "za",
    "ジ": "ji",
    "ズ": "zu",
    "ゼ": "ze",
    "ゾ": "zo",
    "タ": "ta",
    "チ": "chi",
    "ツ": "tsu",
    "テ": "te",
    "ト": "to",
    "ダ": "da",
    "ヂ": "ji",
    "ヅ": "zu",
    "デ": "de",
    "ド": "do",
    "ナ": "na",
    "ニ": "ni",
    "ヌ": "nu",
    "ネ": "ne",
    "ノ": "no",
    "ハ": "ha",
    "ヒ": "hi",
    "フ": "fu",
    "ヘ": "he",
    "ホ": "ho",
    "バ": "ba",
    "ビ": "bi",
    "ブ": "bu",
    "ベ": "be",
    "ボ": "bo",
    "パ": "pa",
    "ピ": "pi",
    "プ": "pu",
    "ペ": "pe",
    "ポ": "po",
    "マ": "ma",
    "ミ": "mi",
    "ム": "mu",
    "メ": "me",
    "モ": "mo",
    "ヤ": "ya",
    "ユ": "yu",
    "ヨ": "yo",
    "ラ": "ra",
    "リ": "ri",
    "ル": "ru",
    "レ": "re",
    "ロ": "ro",
    "ワ": "wa",
    "ヰ": "i",
    "ヱ": "e",
    "ヲ": "o",
    "ン": "n",
    "ヴ": "vu",
    "ァ": "a",
    "ィ": "i",
    "ゥ": "u",
    "ェ": "e",
    "ォ": "o",
    "ャ": "ya",
    "ュ": "yu",
    "ョ": "yo",
    "ヮ": "wa",
}

_TOKEN_PATTERN = re.compile(
    r"(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|Inc|Ltd|etc)\.|"
    r"[A-Za-z]+(?:\.[A-Za-z]+)+\.?|"
    r"[A-Za-z]+(?:['’][A-Za-z]+)*|"
    r"\d+(?:[.,:]\d+)*|"
    r"\s+|"
    r"[^\sA-Za-z0-9]+"
)
_WORD_PATTERN = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
_ABBREVIATION_PATTERN = re.compile(r"(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|Inc|Ltd|etc)\.", re.I)
_MODEL_LOCK = Lock()
_p2k: Any = None
_c2k: Any = None
_janome: Any = None


@dataclass(frozen=True, slots=True)
class _Token:
    kind: str
    text: str


def _load_models() -> tuple[Any, Any, Any]:
    global _p2k, _c2k, _janome
    if _p2k is not None and _c2k is not None and _janome is not None:
        return _p2k, _c2k, _janome
    with _MODEL_LOCK:
        if _p2k is None or _c2k is None or _janome is None:
            from e2k import C2K, P2K
            from janome.tokenizer import Tokenizer

            data_dir = Path(__file__).resolve().parent / "data"
            _p2k = P2K(path=str(data_dir / "model-p2k.safetensors"))
            _c2k = C2K(path=str(data_dir / "model-c2k-turbo.safetensors"))
            _janome = Tokenizer()
    return _p2k, _c2k, _janome


def _tokens(text: str) -> list[_Token]:
    result: list[_Token] = []
    for match in _TOKEN_PATTERN.finditer(text):
        value = match.group(0)
        if value.isspace():
            result.append(_Token("space", value))
        elif _WORD_PATTERN.fullmatch(value) or _ABBREVIATION_PATTERN.fullmatch(value):
            result.append(_Token("word", value))
        elif value[0].isalpha():
            result.append(_Token("word", value))
        elif value[0].isdigit():
            result.append(_Token("number", value))
        else:
            result.append(_Token("punct", value))
    return result


def _normalize_word(word: str) -> str:
    normalized = word.lower().replace("’", "'")
    if normalized.endswith(".") and normalized[:-1] in {
        "mr",
        "mrs",
        "ms",
        "dr",
        "prof",
        "st",
        "jr",
        "sr",
        "inc",
        "ltd",
        "etc",
    }:
        return normalized[:-1]
    return normalized


def _kana_to_romaji(kana: str) -> str:
    output: list[str] = []
    geminate = False
    index = 0
    while index < len(kana):
        char = kana[index]
        if char == "ッ":
            geminate = True
            index += 1
            continue
        if char == "ー":
            if output and output[-1][-1:] in "aiueo":
                output.append(output[-1][-1])
            index += 1
            continue
        if char in {"・", "　", " "}:
            index += 1
            continue
        symbol = kana[index : index + 2]
        reading = KANA_ROMAJI.get(symbol)
        if reading is None:
            symbol = char
            reading = KANA_ROMAJI.get(symbol)
        if reading is None:
            index += 1
            continue
        if geminate:
            if reading.startswith("ch"):
                output.append("t")
            else:
                output.append(reading[0])
            geminate = False
        output.append(reading)
        index += len(symbol)
    return "".join(output)


def _romanization_variants(romaji: str) -> set[str]:
    variants = {romaji}
    for source, target in (
        ("ou", "o"),
        ("oo", "o"),
        ("uu", "u"),
        ("ei", "e"),
        ("aa", "a"),
        ("ii", "i"),
        ("ee", "e"),
    ):
        variants.add(romaji.replace(source, target))
    return {variant for variant in variants if len(variant) >= 3}


def _is_noun(token: Any) -> bool:
    parts = token.part_of_speech.split(",")
    return len(parts) >= 2 and parts[0] == "名詞"


def _is_proper_noun(token: Any) -> bool:
    parts = token.part_of_speech.split(",")
    return len(parts) >= 2 and parts[0] == "名詞" and parts[1] == "固有名詞"


def _single_noun(tokenizer: Any, text: str) -> bool:
    tokens = list(tokenizer.tokenize(text))
    return len(tokens) == 1 and _is_noun(tokens[0])


def _add_glossary_entry(glossary: dict[str, str], token: Any) -> None:
    reading = token.reading
    if not reading or reading == "*":
        return
    if not any("ァ" <= char <= "ヶ" or char == "ー" for char in reading):
        return
    romaji = _kana_to_romaji(reading)
    for variant in _romanization_variants(romaji):
        glossary.setdefault(variant, reading)


def _add_split_entries(
    glossary: dict[str, str], tokenizer: Any, surface: str, depth: int = 0
) -> None:
    if depth >= 2 or len(surface) < 3:
        return
    for position in range(2, len(surface)):
        left = surface[:position]
        right = surface[position:]
        if not _single_noun(tokenizer, left) or not _single_noun(tokenizer, right):
            continue
        for part in (left, right):
            tokens = list(tokenizer.tokenize(part))
            if tokens:
                _add_glossary_entry(glossary, tokens[0])
                _add_split_entries(glossary, tokenizer, part, depth + 1)


def source_glossary(source: str | None) -> dict[str, str]:
    if not source:
        return {}
    _, _, tokenizer = _load_models()
    glossary: dict[str, str] = {}
    with _MODEL_LOCK:
        for token in tokenizer.tokenize(source):
            if not _is_proper_noun(token):
                continue
            _add_glossary_entry(glossary, token)
            _add_split_entries(glossary, tokenizer, token.surface)
    return glossary


def _render_number(value: str) -> str | None:
    try:
        if re.fullmatch(r"\d+", value):
            words = num2words(int(value), lang="en")
        elif re.fullmatch(r"\d{1,2}:\d{2}", value):
            hour, minute = value.split(":")
            words = f"{num2words(int(hour), lang='en')} {num2words(int(minute), lang='en')}"
        elif re.fullmatch(r"\d+[.,]\d+", value):
            whole, fraction = re.split(r"[.,]", value)
            words = (
                f"{num2words(int(whole), lang='en')} point "
                f"{' '.join(num2words(int(digit), lang='en') for digit in fraction)}"
            )
        else:
            return None
    except (TypeError, ValueError):
        return None
    return _render_english(words)


def _render_acronym(word: str) -> str | None:
    upper = word.upper()
    if upper in ACRONYM_READINGS:
        return ACRONYM_READINGS[upper]
    if 2 <= len(word) <= 5 and word.isupper() and word.isalpha():
        return "".join(LETTER_READINGS[char] for char in word.lower())
    return None


def _render_with_ipa(word: str, ipa: str | None) -> str:
    if not ipa:
        return ""
    stripped = ipa.strip(".,!?;:()[]{}\"'")
    if not stripped:
        return ""
    conversion = ipa_to_katakana(stripped)
    reading = conversion.reading.strip("、。！？：；")
    return reading


def _render_word(
    word: str,
    ipa: str | None,
    glossary: dict[str, str],
    heteronyms: set[str],
    p2k: Any,
    c2k: Any,
) -> str:
    normalized = _normalize_word(word)
    if normalized.endswith("'s") and len(normalized) > 2:
        base_reading = _render_word(word[:-2], ipa, glossary, heteronyms, p2k, c2k)
        return base_reading + "ズ" if base_reading else ""
    acronym = _render_acronym(word)
    if acronym:
        return acronym
    if normalized in WORD_READINGS:
        return WORD_READINGS[normalized]
    if normalized in glossary:
        return glossary[normalized]
    if normalized in heteronyms:
        reading = _render_with_ipa(word, ipa)
        if reading:
            return reading
    phones = pronouncing.phones_for_word(normalized)
    if phones:
        reading = p2k(phones[0].split())
        if reading:
            return str(reading)
    reading = c2k(word)
    if reading:
        return str(reading)
    return _render_with_ipa(word, ipa)


def _match_phrase(tokens: list[_Token], index: int) -> tuple[int, str] | None:
    for phrase, reading in PHRASE_READINGS.items():
        matched = 0
        cursor = index
        while cursor < len(tokens) and matched < len(phrase):
            token = tokens[cursor]
            if token.kind == "space":
                cursor += 1
                continue
            if token.kind != "word" or _normalize_word(token.text) != phrase[matched]:
                break
            matched += 1
            cursor += 1
        if matched == len(phrase):
            return cursor, reading
    return None


def _render_english(text: str) -> str:
    p2k, c2k, _ = _load_models()
    tokens = _tokens(text)
    output: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.kind == "space":
            output.append(" ")
            index += 1
            continue
        if token.kind == "punct":
            output.append(PUNCTUATION.get(token.text, token.text))
            index += 1
            continue
        if token.kind == "number":
            output.append(_render_number(token.text) or token.text)
            index += 1
            continue
        phrase = _match_phrase(tokens, index)
        if phrase:
            index, reading = phrase
            output.append(reading)
            continue
        output.append(_render_word(token.text, None, {}, set(), p2k, c2k))
        index += 1
    return _clean_spacing("".join(output))


def _clean_spacing(text: str) -> str:
    text = re.sub(r"\s+([、。！？：；])", r"\1", text)
    text = re.sub(r"([（［｛])\s+", r"\1", text)
    text = re.sub(r"\s+([）］｝])", r"\1", text)
    return text.strip()


def reading_for(
    text: str,
    source: str | None = None,
    ipa: str | None = None,
    heteronyms: tuple[str, ...] = (),
) -> str:
    p2k, c2k, _ = _load_models()
    tokens = _tokens(text)
    word_positions = [
        index for index, token in enumerate(tokens) if token.kind in {"word", "number"}
    ]
    ipa_tokens = ipa.split() if ipa else []
    ipa_by_position = (
        dict(zip(word_positions, ipa_tokens, strict=False))
        if len(ipa_tokens) == len(word_positions)
        else {}
    )
    glossary = source_glossary(source)
    heteronym_set = {_normalize_word(word) for word in heteronyms}
    output: list[str] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.kind == "space":
            output.append(" ")
            index += 1
            continue
        if token.kind == "punct":
            output.append(PUNCTUATION.get(token.text, token.text))
            index += 1
            continue
        if token.kind == "number":
            reading = _render_number(token.text)
            output.append(reading or _render_with_ipa(token.text, ipa_by_position.get(index)))
            index += 1
            continue
        phrase = _match_phrase(tokens, index)
        if phrase:
            index, reading = phrase
            output.append(reading)
            continue
        output.append(
            _render_word(
                token.text,
                ipa_by_position.get(index),
                glossary,
                heteronym_set,
                p2k,
                c2k,
            )
        )
        index += 1
    return _clean_spacing("".join(output))
