
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from src.automation.browser_manager import BrowserManager
from src.automation.form_handler import FormHandler


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WEBSITE_DIR = PROJECT_ROOT / "test_website"


class QuietRequestHandler(SimpleHTTPRequestHandler):
    """HTTP handler that suppresses routine server access logs."""

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def registration_page():
    """Start the real website and provide a Chromium page."""

    if not WEBSITE_DIR.is_dir():
        raise FileNotFoundError(
            f"Test website directory not found: {WEBSITE_DIR}"
        )

    handler = partial(
        QuietRequestHandler,
        directory=str(WEBSITE_DIR),
    )


@pytest.fixture
def registration_page():
    """Start the real website and provide a Chromium page."""
    handler = partial(
        QuietRequestHandler,
        directory=str(WEBSITE_DIR),
    )

    server = ThreadingHTTPServer(
        ("127.0.0.1", 0),
        handler,
    )

    server_thread = Thread(
        target=server.serve_forever,
        daemon=True,
    )
    server_thread.start()

    browser_manager = BrowserManager(headless=True)

    try:
        page = browser_manager.start()

        host, port = server.server_address
        page.goto(f"http://{host}:{port}")

        yield page

    finally:
        browser_manager.close()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)


@pytest.fixture
def valid_registration():
    """Provide valid registration data for form interaction tests."""
    return {
        "registration_id": "REG001",
        "full_name": "John Smith",
        "email": "john@example.com",
        "phone": "9876543210",
        "dob": "1998-05-15",
        "address": "Kochi Kerala",
        "gender": "Male",
        "country": "India",
        "skills": ["Python", "JavaScript"],
        "terms": True,
    }


def test_fill_text_fields_successfully(registration_page,valid_registration,):

    handler = FormHandler(registration_page)

    handler.fill_text_fields(valid_registration)

    assert (
        registration_page.get_by_label("Registration ID").input_value()
        == "REG001"
    )
    assert (
        registration_page.get_by_label("Full Name").input_value()
        == "John Smith"
    )
    assert (
        registration_page.get_by_label("Email Address").input_value()
        == "john@example.com"
    )
    assert (
        registration_page.get_by_label("Phone Number").input_value()
        == "9876543210"
    )
    assert (
        registration_page.get_by_label("Date of Birth").input_value()
        == "1998-05-15"
    )
    assert (
        registration_page.get_by_label("Address",exact=True,).input_value()
            == "Kochi Kerala"
        )

def test_fill_text_fields_rejects_missing_field(
    registration_page,
    valid_registration,
):
    handler = FormHandler(registration_page)

    registration = valid_registration.copy()
    registration.pop("email")

    with pytest.raises(ValueError, match="email"):
        handler.fill_text_fields(registration)


@pytest.mark.parametrize(
    "invalid_value",
    ["", "   ", None, 123],
)
def test_fill_text_fields_rejects_invalid_values(
    registration_page,
    valid_registration,
    invalid_value,
):
    handler = FormHandler(registration_page)

    registration = valid_registration.copy()
    registration["full_name"] = invalid_value

    with pytest.raises(ValueError, match="full_name"):
        handler.fill_text_fields(registration)


#==============================
# radio-button test
#=============================


@pytest.mark.parametrize(
    "gender",
    ["Male", "Female", "Other"],
)
def test_select_gender_successfully(registration_page, gender):
    handler = FormHandler(registration_page)

    handler.select_gender(gender)

    assert (
        registration_page.get_by_label(
            gender,
            exact=True,
        ).is_checked()
    )


@pytest.mark.parametrize(
    "gender",
    ["Unknown", "", "male", None, 123],
)
def test_select_gender_rejects_unsupported_values(
    registration_page,
    gender,
):
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="Unsupported gender"):
        handler.select_gender(gender)


def test_selecting_another_gender_unchecks_previous(
    registration_page,
):
    handler = FormHandler(registration_page)

    handler.select_gender("Male")
    handler.select_gender("Female")

    assert not registration_page.get_by_label(
        "Male",
        exact=True,
    ).is_checked()

    assert registration_page.get_by_label(
        "Female",
        exact=True,
    ).is_checked()

#=========================
# drop-down test
#=========================


@pytest.mark.parametrize(
    "country",
    [
        "India",
        "Germany",
        "United States",
        "United Kingdom",
        "Canada",
    ],
)
def test_select_country_successfully(registration_page, country):
    handler = FormHandler(registration_page)

    handler.select_country(country)

    assert (
        registration_page.get_by_label(
            "Country",
            exact=True,
        ).input_value()
        == country
    )


@pytest.mark.parametrize(
    "country",
    ["Australia", "France", "", "india", None, 123],
)
def test_select_country_rejects_unsupported_values(
    registration_page,
    country,
):
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="Unsupported country"):
        handler.select_country(country)

#=====================================
# Select multiple skills
#=====================================

@pytest.mark.parametrize(
    "skills",
    [
        ["Python"],
        ["Java", "SQL"],
        ["Python", "JavaScript", "SQL"],
        ["Python", "Java", "JavaScript", "SQL"],
        [],
    ],
)
def test_select_skills_successfully(registration_page, skills):
    handler = FormHandler(registration_page)

    handler.select_skills(skills)

    for skill in handler.SUPPORTED_SKILLS:
        assert (
            registration_page.get_by_label(
                skill,
                exact=True,
            ).is_checked()
            == (skill in skills)
        )


#======================================
# reject unsupported skill
#======================================

@pytest.mark.parametrize(
    "skills",
    [
        ["Python", "Go"],
        ["C++"],
        ["python"],
        ["Unknown"],
    ],
)
def test_select_skills_rejects_unsupported_values(
    registration_page,
    skills,
):
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="Unsupported skills"):
        handler.select_skills(skills)


#==========================================
# reject invalid input types
#==========================================

@pytest.mark.parametrize(
    "skills",
    [
        "Python",
        None,
        123,
        {"Python"},
    ],
)
def test_select_skills_rejects_invalid_input_types(
    registration_page,
    skills,
):
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError):
        handler.select_skills(skills)

#=================================
# reject empty skill values
#=================================

@pytest.mark.parametrize(
    "skills",
    [
        [""],
        ["Python", ""],
        ["   "],
    ],
)
def test_select_skills_rejects_empty_values(
    registration_page,
    skills,
):
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="non-empty string"):
        handler.select_skills(skills)


#======================================
# synchronize previous selections
#======================================

def test_select_skills_updates_existing_selections(
    registration_page,
):
    handler = FormHandler(registration_page)

    handler.select_skills(["Python", "Java"])

    handler.select_skills(["JavaScript", "SQL"])

    for skill in handler.SUPPORTED_SKILLS:
        assert (
            registration_page.get_by_label(
                skill,
                exact=True,
            ).is_checked()
            == (skill in ["JavaScript", "SQL"])
        )


#===========================================
# accept terms repeatedly
#===========================================
def test_accept_terms_is_idempotent(registration_page):
    handler = FormHandler(registration_page)

    handler.accept_terms()
    handler.accept_terms()

    assert registration_page.get_by_label(
        "I agree to the terms and conditions.",
        exact=True,
    ).is_checked()