
from urllib.parse import urlparse

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Error as PlaywrightError,
    Page,
    Playwright,
    sync_playwright,
)


class BrowserAutomationError(Exception):
    """Raised when browser automation operations fail."""


class BrowserManager:
    """Manage the lifecycle of a Playwright Chromium browser."""

    def __init__(self, headless: bool = True, timeout_ms: int = 10000,) -> None:

        if timeout_ms <= 0:
            raise ValueError("timeout_ms must be greater than zero.")

        self.headless = headless
        self.timeout_ms = timeout_ms

        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._page: Page | None = None

    @property
    def page(self) -> Page:
        """Return the active browser page."""
        if self._page is None:
            raise BrowserAutomationError("Browser has not been started.")

        return self._page

    def start(self) -> Page:
        """Initialize Playwright and launch Chromium."""
        if self._page is not None:
            return self._page

        try:
            self._playwright = sync_playwright().start()

            self._browser = self._playwright.chromium.launch(headless=self.headless)

            self._context = self._browser.new_context()

            self._page = self._context.new_page()

            self._page.set_default_timeout(self.timeout_ms)

            self._page.set_default_navigation_timeout(self.timeout_ms)

            return self._page

        except Exception as exc:
            self.close()

            raise BrowserAutomationError("Failed to initialize the browser.") from exc

    def navigate(self, url: str) -> Page:
        """Navigate the active browser page to a valid HTTP URL."""
        if not isinstance(url, str) or not url.strip():
            raise ValueError("A valid URL must be provided.")

        parsed_url = urlparse(url)

        if (
            parsed_url.scheme not in {"http", "https"}
            or not parsed_url.netloc
        ):
            raise ValueError("URL must use HTTP or HTTPS and include a hostname.")

        try:
            response = self.page.goto(
                url,
                wait_until="domcontentloaded",
            )

            if response is not None and response.status >= 400:
                raise BrowserAutomationError(f"Website returned HTTP status {response.status}.")

            return self.page

        except PlaywrightError as exc:
            raise BrowserAutomationError(f"Failed to navigate to {url}.") from exc

    def close(self) -> None:
        """Close browser resources and stop the Playwright runtime."""
        try:
            if self._context is not None:
                self._context.close()
        finally:
            try:
                if self._browser is not None:
                    self._browser.close()
            finally:
                try:
                    if self._playwright is not None:
                        self._playwright.stop()
                finally:
                    self._page = None
                    self._context = None
                    self._browser = None
                    self._playwright = None

    def __enter__(self) -> "BrowserManager":
        """Start the browser when entering a context."""
        self.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object | None,
    ) -> None:
        """Close browser resources when leaving a context."""
        self.close()
