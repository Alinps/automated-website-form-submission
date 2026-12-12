
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page


class SubmissionError(Exception):
    """Raised when registration submission or verification fails."""


class SubmissionVerifier:
    """Submit a registration form and verify its confirmation."""

    def __init__(self, page: Page, timeout_ms: int = 10000) -> None:
        """
        Initialize the submission verifier.

        Args:
            page: Active Playwright page.
            timeout_ms: Maximum time to wait for confirmation.
        """
        if timeout_ms <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.page = page
        self.timeout_ms = timeout_ms
        self._submission_attempted = False
        self._submission_verified = False

    def submit_form(self) -> None:
        """
        Click the registration submit button once.

        Raises:
            SubmissionError: If submission was already attempted or
                the browser interaction fails.
        """
        if self._submission_attempted:
            raise SubmissionError(
                "Registration submission has already been attempted."
            )

        # Mark the attempt before interacting with the browser.
        # If the click times out, its outcome may be uncertain.
        # Preventing another attempt avoids accidental duplicates.
        self._submission_attempted = True

        try:
            submit_button = self.page.get_by_role(
                "button",
                name="Register",
                exact=True,
            )
            submit_button.click()

        except PlaywrightError as exc:
            raise SubmissionError(
                "Unable to submit the registration form."
            ) from exc

    def verify_success(self, expected_registration_id: str) -> str:
        """
        Verify the registration confirmation.

        Args:
            expected_registration_id: Registration ID expected in the
                confirmation message.

        Returns:
            The confirmation message.

        Raises:
            ValueError: If the expected registration ID is invalid.
            SubmissionError: If confirmation cannot be verified.
        """
        if (
            not isinstance(expected_registration_id, str)
            or not expected_registration_id.strip()
        ):
            raise ValueError(
                "Expected registration ID must be a non-empty string."
            )

        if not self._submission_attempted:
            raise SubmissionError(
                "Registration has not been submitted."
            )

        try:
            success_message = self.page.locator("#successMessage")
            confirmation_text = self.page.locator("#confirmationText")
            registration_form = self.page.locator("#registrationForm")

            success_message.wait_for(
                state="visible",
                timeout=self.timeout_ms,
            )

            message = confirmation_text.inner_text()

            expected_text = (
                f"Registration ID: {expected_registration_id}."
            )

            if expected_text not in message:
                raise SubmissionError(
                    "Registration ID in confirmation does not match."
                )

            if not registration_form.is_hidden():
                raise SubmissionError(
                    "Registration form is still visible after submission."
                )

            self._submission_verified = True

            return message

        except PlaywrightError as exc:
            raise SubmissionError(
                "Registration confirmation could not be verified."
            ) from exc

    def submit_and_verify(
        self,
        expected_registration_id: str,
    ) -> str:
        """
        Submit the form and verify the resulting confirmation.

        Returns:
            The verified confirmation message.
        """
        self.submit_form()

        return self.verify_success(expected_registration_id)
