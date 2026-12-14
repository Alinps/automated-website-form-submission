
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import pytest

from src.automation.browser_manager import BrowserManager
from src.automation.form_handler import FormHandler

from pathlib import Path

import pytest

from src.automation.form_handler import (
    FormHandler,
    FormInteractionError,
)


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



@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """Create a temporary PDF file for upload tests."""
    pdf_file = tmp_path / "resume.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\nTest PDF content")
    return pdf_file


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


#===============================
#file upload 
#===============================
def test_upload_resume_successfully(registration_page, sample_pdf):
    """Verify that a valid PDF can be uploaded."""
    handler = FormHandler(registration_page)

    handler.upload_resume(str(sample_pdf))

    selected_file = registration_page.locator("#resume").input_value()

    assert selected_file.replace("\\", "/").endswith("resume.pdf")


def test_upload_resume_accepts_path_object(registration_page, sample_pdf):
    """Verify that upload accepts pathlib.Path."""
    handler = FormHandler(registration_page)

    handler.upload_resume(sample_pdf)

    selected_file = registration_page.locator("#resume").input_value()

    assert selected_file.replace("\\", "/").endswith("resume.pdf")


def test_upload_resume_accepts_uppercase_pdf_extension(
    registration_page,
    tmp_path,
):
    """Verify that uppercase PDF extensions are accepted."""
    pdf_file = tmp_path / "resume.PDF"
    pdf_file.write_bytes(b"%PDF-1.4\nTest PDF content")

    handler = FormHandler(registration_page)

    handler.upload_resume(pdf_file)

    selected_file = registration_page.locator("#resume").input_value()

    assert selected_file.replace("\\", "/").endswith("resume.PDF")


    #==================================
    # relative path test
    #==================================

    def test_upload_resume_accepts_relative_path(
    registration_page,
    sample_pdf,
    monkeypatch,
    ):
        """Verify that project-relative paths are accepted."""
        from src.automation import form_handler

        monkeypatch.setattr(
            form_handler,
            "resolve_document_path",
            lambda path: sample_pdf,
        )

        handler = FormHandler(registration_page)

        handler.upload_resume("documents/resume.pdf")

        selected_file = registration_page.locator("#resume").input_value()

        assert selected_file.replace("\\", "/").endswith("resume.pdf")

#=================================
# validation failure test
#=================================
def test_upload_resume_rejects_missing_file(
    registration_page,
    tmp_path,
):
    """Verify that missing files are rejected."""
    missing_file = tmp_path / "missing.pdf"

    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="does not exist"):
        handler.upload_resume(missing_file)


def test_upload_resume_rejects_directory(
    registration_page,
    tmp_path,
):
    """Verify that directories cannot be uploaded."""
    directory = tmp_path / "documents"
    directory.mkdir()

    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="does not exist"):
        handler.upload_resume(directory)


def test_upload_resume_rejects_non_pdf_file(
    registration_page,
    tmp_path,
):
    """Verify that non-PDF files are rejected."""
    text_file = tmp_path / "resume.txt"
    text_file.write_text("Test document")

    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="must be a PDF"):
        handler.upload_resume(text_file)


def test_upload_resume_rejects_empty_path(registration_page):
    """Verify that empty paths are rejected."""
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="cannot be empty"):
        handler.upload_resume("")


@pytest.mark.parametrize(
    "invalid_path",
    [
        None,
        123,
        [],
        {},
    ],
)
def test_upload_resume_rejects_invalid_path_types(
    registration_page,
    invalid_path,
):
    """Verify that unsupported path types are rejected."""
    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="string or Path"):
        handler.upload_resume(invalid_path)


#===============================================
# Missing file input
#===============================================
def test_upload_resume_raises_error_when_input_missing(
    registration_page,
    sample_pdf,
):
    """Verify error handling when the resume input is missing."""
    registration_page.locator("#resume").evaluate(
        "(element) => element.remove()"
    )

    handler = FormHandler(registration_page)

    with pytest.raises(
        FormInteractionError,
        match="Unable to upload the resume",
    ):
        handler.upload_resume(sample_pdf)

#=============================================
# complete registration form
#=============================================
def test_fill_registration_form_with_resume(
    registration_page,
    valid_registration,
    sample_pdf,
):
    """Verify complete form filling, including resume upload."""

    registration = valid_registration.copy()
    registration["gender"] = "Male"
    registration["country"] = "India"
    registration["skills"] = ["Python", "JavaScript"]
    registration["terms"] = True
    registration["resume"] = str(sample_pdf)

    handler = FormHandler(registration_page)

    handler.fill_registration_form(registration)

    # Verify text fields.
    for field_name, label in handler.TEXT_FIELD_LABELS.items():
        assert (
            registration_page.get_by_label(label, exact=True).input_value()
            == registration[field_name]
        )

    # Verify gender.
    assert registration_page.get_by_label(
        "Male",
        exact=True,
    ).is_checked()

    # Verify country.
    assert registration_page.get_by_label(
        "Country",
        exact=True,
    ).input_value() == "India"

    # Verify skills.
    for skill in handler.SUPPORTED_SKILLS:
        assert registration_page.get_by_label(
            skill,
            exact=True,
        ).is_checked() == (skill in registration["skills"])

    # Verify terms.
    assert registration_page.get_by_label(
        "I agree to the terms and conditions.",
        exact=True,
    ).is_checked()

    # Verify resume upload.
    selected_file = registration_page.locator("#resume").input_value()

    assert selected_file.replace("\\", "/").endswith(sample_pdf.name)

#=================================================
# Invalid resume prevents successful completion
#=================================================

def test_fill_registration_form_rejects_missing_resume(
    registration_page,
    valid_registration,
    tmp_path,
):
    """Verify that a missing resume prevents form completion."""

    registration = valid_registration.copy()
    registration["gender"] = "Male"
    registration["country"] = "India"
    registration["skills"] = ["Python"]
    registration["terms"] = True
    registration["resume"] = str(tmp_path / "missing.pdf")

    handler = FormHandler(registration_page)

    with pytest.raises(ValueError, match="does not exist"):
        handler.fill_registration_form(registration)

    # Verify that no file was selected.
    assert registration_page.locator("#resume").input_value() == ""