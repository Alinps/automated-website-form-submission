
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.main import main


@pytest.fixture
def valid_registration():
    """Provide a valid registration record."""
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
        "resume": "documents/sample.pdf",
        "terms": True,
    }


@pytest.fixture
def mock_settings():
    """Provide application settings."""
    settings = MagicMock()
    settings.base_url = "http://127.0.0.1:8000"
    settings.browser_headless = True
    settings.browser_timeout_ms = 10000
    return settings


@pytest.fixture
def valid_record(valid_registration):
    """Provide a valid input record."""
    record = MagicMock()
    record.row_number = 2
    record.data = valid_registration
    record.errors = []
    record.is_valid = True
    return record


@patch("src.main.SubmissionVerifier")
@patch("src.main.FormHandler")
@patch("src.main.BrowserManager")
@patch("src.main.load_settings")
@patch("src.main.read_registration_records")
def test_main_successfully_submits_registration(
    mock_read_records,
    mock_load_settings,
    mock_browser_manager,
    mock_form_handler,
    mock_submission_verifier,
    valid_record,
    mock_settings,
    valid_registration,
    capsys,
):
    """Test the complete successful registration workflow."""

    mock_read_records.return_value = [valid_record]
    mock_load_settings.return_value = mock_settings

    mock_browser = MagicMock()
    mock_browser_manager.return_value.__enter__.return_value = mock_browser

    mock_submission_verifier.return_value.submit_and_verify.return_value = (
        "Registration ID: REG001. Thank you, John Smith."
    )

    result = main(Path("data/registrations.csv"))

    assert result == 0

    mock_read_records.assert_called_once_with(
        Path("data/registrations.csv")
    )
    mock_browser.navigate.assert_called_once_with(
        mock_settings.base_url
    )
    mock_form_handler.return_value.fill_registration_form.assert_called_once_with(
        valid_registration
    )
    mock_submission_verifier.return_value.submit_and_verify.assert_called_once_with(
        "REG001"
    )

    output = capsys.readouterr().out

    assert "Registration submitted successfully." in output
    assert "REG001" in output


@patch("src.main.read_registration_records")
def test_main_rejects_invalid_registration(
    mock_read_records,
    capsys,
):
    """Test that invalid registration data is rejected."""

    record = MagicMock()
    record.row_number = 2
    record.is_valid = False
    record.errors = ["Invalid email address."]

    mock_read_records.return_value = [record]

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Invalid registration record" in output
    assert "Invalid email address." in output


@patch("src.main.read_registration_records")
def test_main_rejects_multiple_registration_records(
    mock_read_records,
    capsys,
):
    """Test that multiple records are rejected in single-record mode."""

    mock_read_records.return_value = [
        MagicMock(),
        MagicMock(),
    ]

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Exactly one registration record is required." in output


@patch("src.main.read_registration_records")
def test_main_handles_missing_input_file(
    mock_read_records,
    capsys,
):
    """Test handling of a missing input file."""

    mock_read_records.side_effect = FileNotFoundError(
        "Registration file not found."
    )

    result = main("data/missing.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Application error:" in output
    assert "Registration file not found." in output


@patch("src.main.read_registration_records")
def test_main_handles_unsupported_file_format(
    mock_read_records,
    capsys,
):
    """Test handling of an unsupported input format."""

    mock_read_records.side_effect = ValueError(
        "Unsupported input file format: .txt"
    )

    result = main("data/registrations.txt")

    assert result == 1

    output = capsys.readouterr().out

    assert "Unsupported input file format" in output


@patch("src.main.read_registration_records")
@patch("src.main.load_settings")
def test_main_handles_configuration_error(
    mock_load_settings,
    mock_read_records,
    valid_record,
    capsys,
):
    """Test handling of invalid application configuration."""

    from config.settings import ConfigurationError

    mock_read_records.return_value = [valid_record]

    mock_load_settings.side_effect = ConfigurationError(
        "Invalid BASE_URL."
    )

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Invalid BASE_URL." in output


@patch("src.main.BrowserManager")
@patch("src.main.load_settings")
@patch("src.main.read_registration_records")
def test_main_handles_browser_error(
    mock_read_records,
    mock_load_settings,
    mock_browser_manager,
    valid_record,
    mock_settings,
    capsys,
):
    """Test handling of browser automation errors."""

    from src.automation.browser_manager import BrowserAutomationError

    mock_read_records.return_value = [valid_record]
    mock_load_settings.return_value = mock_settings

    mock_browser_manager.return_value.__enter__.side_effect = (
        BrowserAutomationError("Unable to launch browser.")
    )

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Unable to launch browser." in output


@patch("src.main.FormHandler")
@patch("src.main.BrowserManager")
@patch("src.main.load_settings")
@patch("src.main.read_registration_records")
def test_main_handles_form_interaction_error(
    mock_read_records,
    mock_load_settings,
    mock_browser_manager,
    mock_form_handler,
    valid_record,
    mock_settings,
    capsys,
):
    """Test handling of form interaction errors."""

    from src.automation.form_handler import FormInteractionError

    mock_read_records.return_value = [valid_record]
    mock_load_settings.return_value = mock_settings

    mock_browser = MagicMock()
    mock_browser_manager.return_value.__enter__.return_value = mock_browser

    mock_form_handler.return_value.fill_registration_form.side_effect = (
        FormInteractionError("Unable to fill registration form.")
    )

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Unable to fill registration form." in output


@patch("src.main.SubmissionVerifier")
@patch("src.main.FormHandler")
@patch("src.main.BrowserManager")
@patch("src.main.load_settings")
@patch("src.main.read_registration_records")
def test_main_handles_submission_error(
    mock_read_records,
    mock_load_settings,
    mock_browser_manager,
    mock_form_handler,
    mock_submission_verifier,
    valid_record,
    mock_settings,
    capsys,
):
    """Test handling of submission verification errors."""

    from src.automation.submission_verifier import SubmissionError

    mock_read_records.return_value = [valid_record]
    mock_load_settings.return_value = mock_settings

    mock_browser = MagicMock()
    mock_browser_manager.return_value.__enter__.return_value = mock_browser

    mock_submission_verifier.return_value.submit_and_verify.side_effect = (
        SubmissionError("Registration confirmation failed.")
    )

    result = main("data/registrations.csv")

    assert result == 1

    output = capsys.readouterr().out

    assert "Registration confirmation failed." in output
