"""Data shapes for an extracted event. Also sent to OpenAI as the response schema."""
from pydantic import BaseModel, Field


class DateInfo(BaseModel):
    start_hour: int = Field(description="Start hour, 0-23")
    end_hour: int = Field(description="End hour, 0-23")
    start_minute: int = Field(description="Start minute, 0-59")
    end_minute: int = Field(description="End minute, 0-59")
    start_date: str = Field(description="Start date, YYYY-MM-DD")
    end_date: str = Field(description="End date, YYYY-MM-DD")
    time_zone: str = Field(description="IANA time zone, e.g. America/New_York")


class CalendarEvent(BaseModel):
    # First, so the model decides whether there is an event before filling in details
    is_event: bool = Field(description="False if the image does not show a calendar event")
    name: str = Field(description="Event title")
    date: DateInfo
    location: str | None = Field(description="Where the event is, or null if not shown")
