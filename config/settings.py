
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ConfigurationError(Exception):
    """Raised when application configuration is invalid."""


@dataclass(frozen=True)
class Settings:
    """Application configuration settings."""

    base_url: str
    browser_headless: bool
    browser_timeout_ms: int


def _parse_boolean(value: str, setting_name: str) -> bool:
    """Convert a string environment value into a boolean."""
    normalized_value = value.strip().lower()

    if normalized_value == "true":
        return True

    if normalized_value == "false":
        return False

    raise ConfigurationError(
        f"{setting_name} must be either 'true' or 'false'."
    )


def _validate_base_url(url: str) -> str:
    """Validate the application's base URL."""
    parsed_url = urlparse(url)

    if (
        parsed_url.scheme not in {"http", "https"}
        or not parsed_url.netloc
    ):
        raise ConfigurationError(
            "BASE_URL must be a valid HTTP or HTTPS URL."
        )

    return url.rstrip("/")


def load_settings(env_file: Path | None = None) -> Settings:
    """Load and validate application settings from environment variables."""
    dotenv_path = env_file or PROJECT_ROOT / ".env"

    load_dotenv(dotenv_path=dotenv_path)

    base_url = _validate_base_url(
        os.getenv("BASE_URL", "http://127.0.0.1:8000").strip()
    )

    browser_headless = _parse_boolean(
        os.getenv("BROWSER_HEADLESS", "true"),
        "BROWSER_HEADLESS",
    )

    timeout_value = os.getenv("BROWSER_TIMEOUT_MS", "10000")

    try:
        browser_timeout_ms = int(timeout_value)
    except ValueError as exc:
        raise ConfigurationError(
            "BROWSER_TIMEOUT_MS must be a valid integer."
        ) from exc

    if browser_timeout_ms <= 0:
        raise ConfigurationError(
            "BROWSER_TIMEOUT_MS must be greater than zero."
        )

    return Settings(
        base_url=base_url,
        browser_headless=browser_headless,
        browser_timeout_ms=browser_timeout_ms,
    )
