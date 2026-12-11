
import csv

import pytest,json

from src.utils.input_reader import read_csv_records,read_json_records,read_registration_records


@pytest.fixture
def valid_csv_file(tmp_path):
    """Create a temporary CSV file containing valid records."""

    file_path = tmp_path / "registrations.csv"

    headers = [
        "registration_id",
        "full_name",
        "email",
        "phone",
        "dob",
        "gender",
        "country",
        "skills",
        "address",
        "resume",
        "terms",
    ]

    rows = [
        [
            "REG001",
            "John Smith",
            "john@example.com",
            "9876543210",
            "1998-05-15",
            "Male",
            "India",
            "Python;JavaScript",
            "Kochi Kerala",
            "documents/sample.pdf",
            "true",
        ],
        [
            "REG002",
            "Alice Brown",
            "alice@example.com",
            "9876543211",
            "1997-08-20",
            "Female",
            "Germany",
            "Java;SQL",
            "Berlin Germany",
            "documents/sample.pdf",
            "true",
        ],
    ]

    with file_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)

    return file_path


def test_read_csv_successfully(valid_csv_file):
    records = read_csv_records(valid_csv_file)

    assert len(records) == 2
    assert records[0].data["registration_id"] == "REG001"
    assert records[0].is_valid is True


def test_csv_skills_are_converted_to_list(valid_csv_file):
    records = read_csv_records(valid_csv_file)

    assert records[0].data["skills"] == [
        "Python",
        "JavaScript",
    ]


def test_csv_terms_are_converted_to_boolean(valid_csv_file):
    records = read_csv_records(valid_csv_file)

    assert records[0].data["terms"] is True


def test_missing_csv_file():
    with pytest.raises(FileNotFoundError):
        read_csv_records("nonexistent.csv")


def test_empty_csv_file(tmp_path):
    file_path = tmp_path / "empty.csv"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="CSV file is empty"):
        read_csv_records(file_path)


def test_csv_missing_required_column(tmp_path, valid_csv_file):
    file_path = tmp_path / "missing_column.csv"

    content = valid_csv_file.read_text(encoding="utf-8")
    content = content.replace(",email,", ",", 1)

    file_path.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match="missing required columns"):
        read_csv_records(file_path)


def test_invalid_record_does_not_stop_other_records(
    valid_csv_file,
):
    content = valid_csv_file.read_text(encoding="utf-8")

    content = content.replace(
        "john@example.com",
        "invalid-email",
    )

    valid_csv_file.write_text(content, encoding="utf-8")

    records = read_csv_records(valid_csv_file)

    assert len(records) == 2
    assert records[0].is_valid is False
    assert records[1].is_valid is True


def test_invalid_terms_value_is_reported(
    valid_csv_file,
):
    content = valid_csv_file.read_text(encoding="utf-8")

    content = content.replace(
        "true",
        "yes",
        1,
    )

    valid_csv_file.write_text(content, encoding="utf-8")

    records = read_csv_records(valid_csv_file)

    assert records[0].is_valid is False
    assert "Terms must contain either true or false." in records[0].errors
    assert records[1].is_valid is True




def test_csv_extra_values_are_reported(valid_csv_file):
    content = valid_csv_file.read_text(encoding="utf-8")

    content += "\nREG003,Extra,extra@example.com,9876543212,1999-02-10,Male,India,Python,Kochi,documents/sample.pdf,true,EXTRA\n"

    valid_csv_file.write_text(content, encoding="utf-8")

    records = read_csv_records(valid_csv_file)

    assert len(records) == 3
    assert records[2].is_valid is False
    assert any(
        "more values than expected" in error
        for error in records[2].errors
    )


def test_csv_with_header_only_is_rejected(tmp_path):
    file_path = tmp_path / "header_only.csv"

    file_path.write_text(
        "registration_id,full_name,email,phone,dob,gender,country,skills,address,resume,terms\n",
        encoding="utf-8",
    )

    with pytest.raises(
        ValueError,
        match="no registration records",
    ):
        read_csv_records(file_path)


def test_csv_duplicate_columns_are_rejected(tmp_path):
    file_path = tmp_path / "duplicate.csv"

    file_path.write_text(
        "registration_id,registration_id\nREG001,REG002\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="duplicate column"):
        read_csv_records(file_path)

#===========================================================================



@pytest.fixture
def valid_json_file(tmp_path):
    """Create a JSON file containing valid registration records."""

    file_path = tmp_path / "registrations.json"

    resume = tmp_path / "sample.pdf"
    resume.write_bytes(b"%PDF-1.4 test document")

    registrations = [
        {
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
        },
        {
            "registration_id": "REG002",
            "full_name": "Alice Brown",
            "email": "alice@example.com",
            "phone": "9876543211",
            "dob": "1997-08-20",
            "gender": "Female",
            "country": "Germany",
            "skills": ["Java", "SQL"],
            "address": "Berlin, Germany",
            "resume": str(resume),
            "terms": True,
        },
    ]

    file_path.write_text(
        json.dumps(registrations, indent=4),
        encoding="utf-8",
    )

    return file_path


def test_read_json_successfully(valid_json_file):
    records = read_json_records(valid_json_file)

    assert len(records) == 2
    assert records[0].data["registration_id"] == "REG001"
    assert records[0].is_valid is True


def test_json_skills_are_already_a_list(valid_json_file):
    records = read_json_records(valid_json_file)

    assert records[0].data["skills"] == [
        "Python",
        "JavaScript",
    ]


def test_json_terms_are_boolean(valid_json_file):
    records = read_json_records(valid_json_file)

    assert records[0].data["terms"] is True


def test_missing_json_file():
    with pytest.raises(FileNotFoundError):
        read_json_records("nonexistent.json")


def test_empty_json_file(tmp_path):
    file_path = tmp_path / "empty.json"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON file"):
        read_json_records(file_path)


def test_malformed_json_file(tmp_path):
    file_path = tmp_path / "malformed.json"
    file_path.write_text(
        '{"registration_id": "REG001"',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Invalid JSON file"):
        read_json_records(file_path)


def test_json_root_must_be_list(tmp_path):
    file_path = tmp_path / "invalid_root.json"

    file_path.write_text(
        json.dumps({"registration_id": "REG001"}),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="JSON root must contain a list"):
        read_json_records(file_path)


def test_empty_json_list_is_rejected(tmp_path):
    file_path = tmp_path / "empty_list.json"
    file_path.write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="no registration records"):
        read_json_records(file_path)


def test_non_dictionary_record_is_rejected(tmp_path):
    file_path = tmp_path / "invalid_record.json"

    file_path.write_text(
        json.dumps([
            "INVALID RECORD",
            {"registration_id": "REG001"},
        ]),
        encoding="utf-8",
    )

    records = read_json_records(file_path)

    assert len(records) == 2
    assert records[0].is_valid is False
    assert (
        "Registration record must be a JSON object."
        in records[0].errors
    )


def test_invalid_record_does_not_stop_other_records(
    valid_json_file,
):
    data = json.loads(valid_json_file.read_text(encoding="utf-8"))

    data[0]["email"] = "invalid-email"

    valid_json_file.write_text(
        json.dumps(data),
        encoding="utf-8",
    )

    records = read_json_records(valid_json_file)

    assert len(records) == 2
    assert records[0].is_valid is False
    assert records[1].is_valid is True



#================================================================================





def test_unified_reader_reads_csv(valid_csv_file):
    records = read_registration_records(valid_csv_file)

    assert len(records) == 2
    assert records[0].data["registration_id"] == "REG001"


def test_unified_reader_reads_json(valid_json_file):
    records = read_registration_records(valid_json_file)

    assert len(records) == 2
    assert records[0].data["registration_id"] == "REG001"


def test_unified_reader_supports_uppercase_csv(
    tmp_path,
    valid_csv_file,
):
    uppercase_file = tmp_path / "registrations.CSV"

    uppercase_file.write_bytes(valid_csv_file.read_bytes())

    records = read_registration_records(uppercase_file)

    assert len(records) == 2


def test_unified_reader_supports_uppercase_json(
    tmp_path,
    valid_json_file,
):
    uppercase_file = tmp_path / "registrations.JSON"

    uppercase_file.write_bytes(valid_json_file.read_bytes())

    records = read_registration_records(uppercase_file)

    assert len(records) == 2


def test_unified_reader_rejects_unsupported_format(tmp_path):
    file_path = tmp_path / "registrations.xlsx"
    file_path.touch()

    with pytest.raises(
        ValueError,
        match="Unsupported input file format",
    ):
        read_registration_records(file_path)


def test_unified_reader_handles_missing_csv_file():
    with pytest.raises(FileNotFoundError):
        read_registration_records("missing.csv")


def test_unified_reader_handles_missing_json_file():
    with pytest.raises(FileNotFoundError):
        read_registration_records("missing.json")




