
import pytest

from config.settings import (
    ConfigurationError,
    load_settings,
)


def test_load_settings_with_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("BASE_URL", raising=False)
    monkeypatch.delenv("BROWSER_HEADLESS", raising=False)
    monkeypatch.delenv("BROWSER_TIMEOUT_MS", raising=False)

    settings = load_settings(tmp_path / ".env")

    assert settings.base_url == "http://127.0.0.1:8000"
    assert settings.browser_headless is True
    assert settings.browser_timeout_ms == 10000


def test_load_settings_from_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"

    env_file.write_text(
        "BASE_URL=http://localhost:9000\n"
        "BROWSER_HEADLESS=false\n"
        "BROWSER_TIMEOUT_MS=15000\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("BASE_URL", raising=False)
    monkeypatch.delenv("BROWSER_HEADLESS", raising=False)
    monkeypatch.delenv("BROWSER_TIMEOUT_MS", raising=False)

    settings = load_settings(env_file)

    assert settings.base_url == "http://localhost:9000"
    assert settings.browser_headless is False
    assert settings.browser_timeout_ms == 15000


@pytest.mark.parametrize(
    "value",
    ["yes", "no", "1", "0", "invalid"],
)
def test_invalid_headless_value(tmp_path, monkeypatch, value):
    monkeypatch.setenv("BROWSER_HEADLESS", value)

    with pytest.raises(ConfigurationError):
        load_settings(tmp_path / ".env")


@pytest.mark.parametrize(
    "value",
    ["invalid", "abc", "10.5"],
)
def test_invalid_timeout_value(tmp_path, monkeypatch, value):
    monkeypatch.setenv("BROWSER_TIMEOUT_MS", value)

    with pytest.raises(ConfigurationError):
        load_settings(tmp_path / ".env")


@pytest.mark.parametrize("value", ["0", "-100"])
def test_timeout_must_be_positive(tmp_path, monkeypatch, value):
    monkeypatch.setenv("BROWSER_TIMEOUT_MS", value)

    with pytest.raises(ConfigurationError):
        load_settings(tmp_path / ".env")


@pytest.mark.parametrize(
    "value",
    [
        "ftp://example.com",
        "invalid-url",
        "http://",
    ],
)
def test_invalid_base_url(tmp_path, monkeypatch, value):
    monkeypatch.setenv("BASE_URL", value)

    with pytest.raises(ConfigurationError):
        load_settings(tmp_path / ".env")


def test_environment_variables_override_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"

    env_file.write_text(
        "BROWSER_HEADLESS=false\n",
        encoding="utf-8",
    )

    monkeypatch.setenv("BROWSER_HEADLESS", "true")

    settings = load_settings(env_file)

    assert settings.browser_headless is True
