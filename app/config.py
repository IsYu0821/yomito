import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAX_TEXT_LENGTH = 1000
MAX_BODY_BYTES = 16_384


@dataclass(frozen=True, slots=True)
class Settings:
    deepl_api_key: str | None
    deepl_api_url: str | None
    argos_packages_dir: Path
    nllb_model_dir: Path
    host: str
    port: int

    @property
    def translation_provider(self) -> str:
        return "DeepL API" if self.deepl_api_key else "Argos Translate（オフライン）"

    @property
    def translation_is_offline(self) -> bool:
        return not bool(self.deepl_api_key)


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")
    api_key = os.getenv("DEEPL_API_KEY", "").strip() or None
    api_url = os.getenv("DEEPL_API_URL", "").strip() or None
    if api_url and not api_url.startswith("https://"):
        raise RuntimeError("DEEPL_API_URL must use HTTPS")
    packages = Path(os.getenv("ARGOS_PACKAGES_DIR", ".data/argos")).expanduser()
    if not packages.is_absolute():
        packages = PROJECT_ROOT / packages
    os.environ["ARGOS_PACKAGES_DIR"] = str(packages)
    model_dir = Path(
        os.getenv("NLLB_MODEL_DIR", ".data/nllb-200-distilled-1.3B-ct2-int8")
    ).expanduser()
    if not model_dir.is_absolute():
        model_dir = PROJECT_ROOT / model_dir
    return Settings(
        deepl_api_key=api_key,
        deepl_api_url=api_url,
        argos_packages_dir=packages,
        nllb_model_dir=model_dir,
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
    )


SETTINGS = load_settings()
