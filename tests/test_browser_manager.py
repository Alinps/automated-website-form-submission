
from unittest.mock import MagicMock

import pytest
from playwright.sync_api import Error as PlaywrightError

from src.automation.browser_manager import (
    BrowserAutomationError,
    BrowserManager,
)


@pytest.fixture
def browser_dependencies(monkeypatch):
    """Provide mocked Playwright browser dependencies."""
    import src.automation.browser_manager as module

    playwright_controller = MagicMock()
    playwright = MagicMock()
    browser = MagicMock()
    context = MagicMock()
    page = MagicMock()

    playwright_controller.start.return_value = playwright
    playwright.chromium.launch.return_value = browser
    browser.new_context.return_value = context
    context.new_page.return_value = page

    monkeypatch.setattr(
        module,
        "sync_playwright",
        lambda: playwright_controller,
    )

    return {
        "controller": playwright_controller,
        "playwright": playwright,
        "browser": browser,
        "context": context,
        "page": page,
    }


def test_start_initializes_browser(browser_dependencies):
    manager = BrowserManager()

    page = manager.start()

    assert page is browser_dependencies["page"]

    browser_dependencies["playwright"].chromium.launch.assert_called_once_with(
        headless=True
    )

    page.set_default_timeout.assert_called_once_with(10000)
    page.set_default_navigation_timeout.assert_called_once_with(10000)


def test_start_returns_existing_page(browser_dependencies):
    manager = BrowserManager()

    first_page = manager.start()
    second_page = manager.start()

    assert first_page is second_page

    browser_dependencies["controller"].start.assert_called_once()


def test_navigate_successfully(browser_dependencies):
    manager = BrowserManager()
    page = manager.start()

    response = MagicMock()
    response.status = 200
    page.goto.return_value = response

    result = manager.navigate("http://127.0.0.1:8000")

    assert result is page

    page.goto.assert_called_once_with(
        "http://127.0.0.1:8000",
        wait_until="domcontentloaded",
    )


def test_navigate_without_starting_browser():
    manager = BrowserManager()

    with pytest.raises(BrowserAutomationError):
        manager.navigate("http://127.0.0.1:8000")


@pytest.mark.parametrize(
    "url",
    [
        "",
        "   ",
        "invalid-url",
        "ftp://example.com",
        "http://",
    ],
)
def test_navigate_rejects_invalid_urls(url):
    manager = BrowserManager()

    with pytest.raises(ValueError):
        manager.navigate(url)


def test_navigate_raises_error_for_http_failure(browser_dependencies):
    manager = BrowserManager()
    page = manager.start()

    response = MagicMock()
    response.status = 404
    page.goto.return_value = response

    with pytest.raises(
        BrowserAutomationError,
        match="HTTP status 404",
    ):
        manager.navigate("http://127.0.0.1:8000/missing")


def test_navigate_handles_playwright_error(browser_dependencies):
    manager = BrowserManager()
    page = manager.start()

    page.goto.side_effect = PlaywrightError("Navigation failed")

    with pytest.raises(BrowserAutomationError):
        manager.navigate("http://127.0.0.1:8000")


def test_close_releases_browser_resources(browser_dependencies):
    manager = BrowserManager()
    manager.start()

    manager.close()

    browser_dependencies["context"].close.assert_called_once()
    browser_dependencies["browser"].close.assert_called_once()
    browser_dependencies["playwright"].stop.assert_called_once()


def test_context_manager_closes_browser(browser_dependencies):
    with BrowserManager() as manager:
        assert manager.page is browser_dependencies["page"]

    browser_dependencies["context"].close.assert_called_once()
    browser_dependencies["browser"].close.assert_called_once()
    browser_dependencies["playwright"].stop.assert_called_once()


def test_timeout_must_be_positive():
    with pytest.raises(ValueError):
        BrowserManager(timeout_ms=0)
