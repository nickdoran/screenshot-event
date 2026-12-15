"""Extract calendar event details from an image using OpenAI's vision model."""
import os
from pathlib import Path

from openai import OpenAI

from schemas import CalendarEvent
from utils import encode_image

# Pinned snapshot so results don't change silently. Override with OPENAI_MODEL in .env.
DEFAULT_MODEL = "gpt-5.4-mini-2026-03-17"

PROMPT = """Extract the calendar event shown in this image.

Requirements:
- Use 24-hour format for hours (0-23) and minutes (0-59)
- Dates must be in YYYY-MM-DD format
- If the event is on a single day, start_date and end_date should be the same
- time_zone must be an IANA identifier (e.g. "America/New_York", "Europe/London"). \
If the image shows an abbreviation like "EST" or "PST", convert it to the matching IANA zone. \
If no time zone is shown, use "America/New_York"
- location: if it's a physical address, give the full formatted address \
(e.g. "123 Main St, New York, NY 10001"); if it's a building/room, include the building \
name and room number; if it's a virtual meeting, give the platform (e.g. "Zoom", \
"Microsoft Teams"); use null if no location is shown
- If the end time is not visible, estimate it from the context of the title, \
otherwise default to 1 hour after the start time
- Extract all visible time and date information accurately"""


def extract_event(image_path: Path | str, client: OpenAI | None = None) -> CalendarEvent:
    """Send an image to the model and return the event it describes.

    Raises ValueError if the model returns no event (for example, if it refuses).
    """
    client = client or OpenAI()

    response = client.responses.parse(
        model=os.getenv("OPENAI_MODEL", DEFAULT_MODEL),
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": PROMPT},
                    {"type": "input_image", "image_url": encode_image(image_path)},
                ],
            }
        ],
        # Structured Outputs: the reply is forced to match the CalendarEvent schema
        text_format=CalendarEvent,
    )

    event = response.output_parsed
    if event is None:
        raise ValueError("The model did not return an event for this image.")
    return event
