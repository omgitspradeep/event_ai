"""The API contract. All time inputs require a UTC offset."""
from pydantic import (BaseModel, ConfigDict, Field, AwareDatetime,
                      StrictBool, model_validator)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Location(Input):
    city: str = Field(min_length=1, max_length=100)
    country_code: str = "GB"


class Budget(Input):
    max: float = Field(ge=0, allow_inf_nan=False)
    currency: str = "GBP"


class Window(Input):
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def ordered(self):
        if self.end <= self.start:
            raise ValueError("Availability must end after it starts")
        return self


class Preferences(Input):
    preferred_style: str = Field(default="", max_length=100)
    preferred_venue: str = Field(default="", max_length=150)


class Search(Input):
    location: Location
    interests: list[str] = Field(min_length=1, max_length=12)
    budget: Budget
    use_user_pref_info: StrictBool = False
    user_pref_info: Preferences | None = None
    availability: list[Window] = Field(default_factory=list)
    travel_minutes: int | None = Field(default=None, ge=0, le=720)
    duration_minutes: int = Field(default=120, ge=1, le=720)
    include_unknown_prices: StrictBool = True

    @model_validator(mode="after")
    def validate_search(self):
        if self.location.country_code.upper() not in {"GB", "UK"}:
            raise ValueError("This feed covers the UK")
        if self.budget.currency.upper() != "GBP":
            raise ValueError("Supply a GBP budget")
        if any(not s or len(s) > 100 for s in self.interests):
            raise ValueError("Each interest needs 1 to 100 characters")
        return self


class Decision(Input):
    search_id: str = Field(min_length=1)
    event_id: str | None = None
    approved: StrictBool
    write_calendar: StrictBool = False  
