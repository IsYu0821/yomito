import uvicorn

from app.config import SETTINGS
from app.main import app
from app.translation import TranslationService, ensure_argos_model


def main() -> None:
    service = TranslationService(SETTINGS)
    if not service.offline:
        ensure_argos_model(SETTINGS)
    uvicorn.run(app, host=SETTINGS.host, port=SETTINGS.port, log_level="info")


if __name__ == "__main__":
    main()
