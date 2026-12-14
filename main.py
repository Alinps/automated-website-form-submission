
import argparse
from pathlib import Path

from src.main import main as run_application


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Automate employee registration form submission."
    )

    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to the registration CSV or JSON file.",
    )

    return parser.parse_args()


def main() -> int:
    """Run the application using command-line arguments."""
    arguments = parse_arguments()
    return run_application(arguments.input)


if __name__ == "__main__":
    raise SystemExit(main())
