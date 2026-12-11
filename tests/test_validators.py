
from datetime import date, timedelta

import pytest

from src.utils.validators import validate_registration


@pytest.fixture
def valid_registration(tmp_path):
    """Provide a valid registration record and temporary PDF."""
    resume = tmp_path / "sample.pdf"
    resume.write_bytes(b"%PDF-1.4 test document")

    return {
        "registration_id": "REG001",
        "full_name": "John Smith",
        "email": "john@example.com",
        "phone": "9876543210",
        "dob": "1998-05-15",
        "gender": "Male",
        "country": "India",
        "skills": ["Python", "JavaScript"],
        "address": "Kochi, Kerala",
        "resume": str(resume),
        "terms": True,
    }


def test_valid_registration_returns_no_errors(valid_registration):
    errors = validate_registration(valid_registration)

    assert errors == []


@pytest.mark.parametrize(
    ("field", "value", "expected_error"),
    [
        ("registration_id", "", "Registration ID cannot be empty."),
        ("full_name", "Al", "Full name must contain at least 3 characters."),
        ("email", "invalid-email", "Invalid email address."),
        ("phone", "12345", "Phone number must contain exactly 10 digits."),
        ("gender", "Unknown", "Invalid gender selection."),
        ("country", "France", "Unsupported country."),
        ("skills", ["Python", "C++"], "One or more skills are unsupported."),
        ("address", "", "Address cannot be empty."),
        ("terms", False, "Terms and conditions must be accepted."),
    ],
)
def test_invalid_registration_fields(
    valid_registration,
    field,
    value,
    expected_error,
):
    valid_registration[field] = value

    errors = validate_registration(valid_registration)

    assert expected_error in errors


def test_future_date_of_birth_is_rejected(valid_registration):
    future_date = date.today() + timedelta(days=1)
    valid_registration["dob"] = future_date.isoformat()

    errors = validate_registration(valid_registration)

    assert "Date of birth must be in the past." in errors


def test_invalid_date_format_is_rejected(valid_registration):
    valid_registration["dob"] = "15-05-1998"

    errors = validate_registration(valid_registration)

    assert "Date of birth must use YYYY-MM-DD format." in errors


def test_missing_required_field_is_reported(valid_registration):
    del valid_registration["email"]

    errors = validate_registration(valid_registration)

    assert "Missing required field: email" in errors


def test_missing_resume_file_is_rejected(valid_registration):
    valid_registration["resume"] = "/nonexistent/sample.pdf"

    errors = validate_registration(valid_registration)

    assert "Resume file does not exist." in errors


def test_non_pdf_resume_is_rejected(valid_registration, tmp_path):
    resume = tmp_path / "sample.txt"
    resume.write_text("Test document")

    valid_registration["resume"] = str(resume)

    errors = validate_registration(valid_registration)

    assert "Resume must be a PDF file." in errors




@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("full_name", None),
        ("email", None),
        ("phone", None),
        ("dob", None),
        ("gender", []),
        ("gender", {}),
        ("country", []),
        ("country", {}),
        ("skills", ["Python", {}]),
        ("address", None),
        ("resume", None),
    ],
)
def test_invalid_data_types_are_handled(
    valid_registration,
    field,
    value,
):
    valid_registration[field] = value

    errors = validate_registration(valid_registration)

    assert errors
