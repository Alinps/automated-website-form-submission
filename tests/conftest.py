import pytest


@pytest.fixture
def sample_pdf(tmp_path):
    pdf_file = tmp_path / "resume.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\nTest PDF content")
    return pdf_file



from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from src.automation.browser_manager import BrowserManager


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEBSITE_DIR = PROJECT_ROOT / "test_website"


@pytest.fixture
def registration_page():
    """Start the local website and provide a Playwright page."""

    handler_class = partial(
        SimpleHTTPRequestHandler,
        directory=str(WEBSITE_DIR),
    )

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        handler_class,
    )

    server_thread = Thread(
        target=server.serve_forever,
        daemon=True,
    )

    server_thread.start()

    base_url = f"http://127.0.0.1:{server.server_port}"

    try:
        with BrowserManager(headless=True) as browser:
            browser.navigate(base_url)
            yield browser.page

    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)
