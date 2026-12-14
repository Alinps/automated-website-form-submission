
from config.settings import ConfigurationError, load_settings
from src.automation.browser_manager import (
    BrowserAutomationError,
    BrowserManager,
)


def main() -> int:
    """Start the browser and open the registration website."""
    try:
        settings = load_settings()

        with BrowserManager(
            headless=settings.browser_headless,
            timeout_ms=settings.browser_timeout_ms,
        ) as browser:
        
            browser.navigate(settings.base_url)

            print("Browser launched successfully.")
            print(f"Website opened: {settings.base_url}")

        return 0

    except (ConfigurationError, BrowserAutomationError) as exc:
        print(f"Application error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
