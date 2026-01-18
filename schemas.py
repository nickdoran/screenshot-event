from pydantic import BaseModel

class DateInfo(BaseModel):
    start_hour: int
    end_hour: int
    start_minute: int
    end_minute: int
    start_date: str
    end_date: str
    time_zone: str

class CalendarEvent(BaseModel):
    name: str
    date: DateInfo
    location: str | None