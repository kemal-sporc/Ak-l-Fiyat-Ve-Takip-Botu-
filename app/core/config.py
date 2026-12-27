"""Application configuration loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Central settings object backed by `.env` and OS environment."""

    def __init__(self) -> None:
        self.reload()

    def reload(self) -> None:
        """Reload environment values from `.env` and process environment."""
        load_dotenv(BASE_DIR / ".env", override=False)
        self.TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        self.DATABASE_URL: str = os.getenv(
            "DATABASE_URL", "sqlite:///./fiyat_takip.db"
        ).strip()
        try:
            interval = int(os.getenv("CHECK_INTERVAL_MINUTES", "30").strip())
        except ValueError:
            interval = 30
        self.CHECK_INTERVAL_MINUTES: int = max(1, interval)

    @property
    def is_telegram_configured(self) -> bool:
        """Return True when both Telegram bot token and chat ID are set."""
        return bool(self.TELEGRAM_BOT_TOKEN and self.TELEGRAM_CHAT_ID)


settings = Settings()
