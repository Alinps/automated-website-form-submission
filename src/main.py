
from pathlib import Path

from config.settings import ConfigurationError, load_settings
from src.automation.browser_manager import (
    BrowserAutomationError,
    BrowserManager,
)
from src.automation.form_handler import FormInteractionError, FormHandler
from src.automation.submission_verifier import (
    SubmissionError,
    SubmissionVerifier,
)
from src.utils.input_reader import read_registration_records


def main(input_file: str | Path) -> int:
    """
    Execute one employee registration workflow.

    Args:
        input_file: Path to a CSV or JSON registration file.

    Returns:
        0 if registration succeeds, otherwise 1.
    """
    try:
        # Step 1: Read registration records.
        records = read_registration_records(input_file)

        # Step 2: Enforce one record per execution.
        if len(records) != 1:
            raise ValueError(
                "Exactly one registration record is required. "
                f"Received {len(records)} records."
            )

        record = records[0]

        # Step 3: Validate the registration record.
        if not record.is_valid:
            print(
                f"Invalid registration record "
                f"(row {record.row_number}):"
            )

            for error in record.errors:
                print(f"- {error}")

            return 1

        registration = record.data

        settings = load_settings()

        # Step 4: Launch browser and open registration website.
        with BrowserManager(
            headless=settings.browser_headless,
            timeout_ms=settings.browser_timeout_ms,
        ) as browser:

            browser.navigate(settings.base_url)

            # Step 5: Fill the registration form.
            form_handler = FormHandler(browser.page)
            form_handler.fill_registration_form(registration)

            # Step 6: Submit and verify registration.
            verifier = SubmissionVerifier(
                browser.page,
                timeout_ms=settings.browser_timeout_ms,
            )

            confirmation = verifier.submit_and_verify(
                registration["registration_id"]
            )

            print("Registration submitted successfully.")
            print(confirmation)

        return 0

    except (
        ConfigurationError,
        BrowserAutomationError,
        FormInteractionError,
        SubmissionError,
        FileNotFoundError,
        ValueError,
    ) as exc:
        print(f"Application error: {exc}")
        return 1
