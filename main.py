"""Create a Google Calendar event from a single screenshot.

Usage:
    python main.py path/to/image.png            # extract and create the event
    python main.py path/to/image.png --dry-run  # extract and print only
"""
import argparse
from pathlib import Path

from dotenv import load_dotenv

from extractor import NotAnEventError, extract_event
from google_calendar import create_event


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Google Calendar event from a screenshot.")
    parser.add_argument("image", type=Path, help="Path to the screenshot")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the extracted event without adding it to Google Calendar",
    )
    args = parser.parse_args()

    if not args.image.is_file():
        parser.error(f"file not found: {args.image}")

    load_dotenv()

    try:
        event = extract_event(args.image)
    except NotAnEventError as error:
        parser.exit(1, f"{error}\n")

    print("Extracted event:")
    print(event.model_dump_json(indent=2))

    if args.dry_run:
        return

    created = create_event(event)
    print(f"\nEvent created: {created.get('htmlLink')}")


if __name__ == "__main__":
    main()
