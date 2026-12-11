
import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.utils.validators import REQUIRED_FIELDS, validate_registration
import json

@dataclass
class InputRecord:
    """Represent a registration record and its validation result."""

    row_number: int
    data: dict[str, Any]
    errors: list[str]

    @property
    def is_valid(self) -> bool:
        """Return whether the registration record is valid."""
        return not self.errors


def _parse_boolean(value: str) -> bool:
    """Convert a CSV string into a Boolean value."""
    normalized_value = value.strip().lower()

    if normalized_value == "true":
        return True

    if normalized_value == "false":
        return False

    raise ValueError("Terms must contain either true or false.")


def _normalize_csv_record(row: dict[str, Any]) -> dict[str, Any]:
    """Convert CSV values into the expected registration data types."""

    record = {
        key: value.strip() if isinstance(value, str) else value
        for key, value in row.items()
    }

    # Convert semicolon-separated skills into a list.
    skills = record.get("skills", "")

    record["skills"] = [
        skill.strip()
        for skill in skills.split(";")
        if skill.strip()
    ] if isinstance(skills, str) else skills

    # Convert terms into a Boolean.
    record["terms"] = _parse_boolean(record.get("terms", ""))

    return record


def read_csv_records(file_path: str | Path) -> list[InputRecord]:
    """
    Read registration records from a CSV file.

    File-level errors raise exceptions.
    Invalid individual records are returned with validation errors.
    """

    csv_path = Path(file_path)

    if not csv_path.is_file():
        raise FileNotFoundError(
            f"CSV file does not exist: {csv_path}"
        )

    records = []

    try:
        with csv_path.open(
            mode="r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:

            reader = csv.DictReader(csv_file, strict=True)

            headers = reader.fieldnames

            if not headers:
                raise ValueError("CSV file is empty or has no header.")

            if any(
                not isinstance(header, str) or not header.strip()
                for header in headers
            ):
                raise ValueError("CSV contains an empty column name.")

            if len(headers) != len(set(headers)):
                raise ValueError("CSV contains duplicate column names.")

            missing_columns = REQUIRED_FIELDS - set(headers)

            if missing_columns:
                raise ValueError(
                    "CSV is missing required columns: "
                    + ", ".join(sorted(missing_columns))
                )

            for row_number, row in enumerate(reader, start=2):

                errors = []

                # Detect extra values that do not match the headers.
                if None in row:
                    errors.append(
                        "CSV row contains more values than expected."
                    )

                # Remove the extra values before normalization.
                row.pop(None, None)

                try:
                    record = _normalize_csv_record(row)

                except (ValueError, AttributeError) as error:
                    record = row
                    errors.append(str(error))

                errors.extend(validate_registration(record))

                records.append(
                    InputRecord(
                        row_number=row_number,
                        data=record,
                        errors=errors,
                    )
                )

    except csv.Error as error:
        raise ValueError(
            f"Unable to parse CSV file: {error}"
        ) from error

    if not records:
        raise ValueError("CSV file contains no registration records.")

    return records



def read_json_records(file_path: str | Path) -> list[InputRecord]:
    """
    Read registration records from a JSON file.

    File-level errors raise exceptions.
    Invalid individual records are returned with validation errors.
    """

    json_path = Path(file_path)

    if not json_path.is_file():
        raise FileNotFoundError(
            f"JSON file does not exist: {json_path}"
        )

    try:
        with json_path.open(
            mode="r",
            encoding="utf-8",
        ) as json_file:
            data = json.load(json_file)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"Invalid JSON file: {error}"
        ) from error

    if not isinstance(data, list):
        raise ValueError(
            "JSON root must contain a list of registration records."
        )

    if not data:
        raise ValueError(
            "JSON file contains no registration records."
        )

    records = []

    for row_number, item in enumerate(data, start=1):

        if not isinstance(item, dict):
            records.append(
                InputRecord(
                    row_number=row_number,
                    data={},
                    errors=[
                        "Registration record must be a JSON object."
                    ],
                )
            )
            continue

        errors = validate_registration(item)

        records.append(
            InputRecord(
                row_number=row_number,
                data=item,
                errors=errors,
            )
        )

    return records




def read_registration_records(
    file_path: str | Path,
) -> list[InputRecord]:
    """
    Read registration records from CSV or JSON.

    The file format is determined by its extension.

    Raises:
        ValueError: If the file format is unsupported.
        FileNotFoundError: If the input file does not exist.
    """

    input_path = Path(file_path)

    file_extension = input_path.suffix.lower()

    if file_extension == ".csv":
        return read_csv_records(input_path)

    if file_extension == ".json":
        return read_json_records(input_path)

    raise ValueError(
        f"Unsupported input file format: {file_extension}"
    )
