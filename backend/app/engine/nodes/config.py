from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from croniter import croniter
from pydantic import Field, JsonValue, field_validator

from app.schemas.contracts import Name, Strict


class Manual(Strict):
    payload: dict[str, JsonValue] = {}


class Schedule(Strict):
    cron: str
    timezone: str

    @field_validator("cron")
    @classmethod
    def valid_cron(cls, v):
        if (
            len(v.split()) != 5
            or not croniter.is_valid(v)
            or any(c in v.lower() for c in ("?", "#"))
        ):
            raise ValueError("Use a valid five-field cron")
        return v

    @field_validator("timezone")
    @classmethod
    def zone(cls, v):
        try:
            ZoneInfo(v)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError("Unknown time zone")
        return v


class Transform(Strict):
    mapping: dict[str, JsonValue]


class Condition(Strict):
    left: JsonValue
    operator: Literal["eq", "ne", "gt", "gte", "lt", "lte", "contains", "exists"]
    right: JsonValue = None


class Request(Strict):
    url: str = Field(min_length=1, max_length=2048)
    method: Literal["GET", "POST", "DELETE", "PUT", "PATCH"] = "GET"
    headers: dict[str, str] = {}
    query: dict[str, str] = {}
    body: JsonValue = None

    @field_validator("url")
    @classmethod
    def check_url(cls, url):
        if not url.startswith(("https://", "http://", "{{")):
            raise ValueError("Use HTTP or HTTPS.")
        return url

    @field_validator("headers")
    @classmethod
    def headers_allowed(cls, headers):
        if any(
            k.lower()
            not in {
                "accept",
                "content-type",
                "accept-language",
                "user-agent",
                "if-none-match",
            }
            for k in headers
        ):
            raise ValueError("Unsupported header")
        return headers


class Discord(Strict):
    credential_id: Name
    message: str = Field(min_length=1, max_length=2000)


class Summary(Strict):
    credential_id: Name
    text: str = Field(min_length=1, max_length=24000)


schemas = {
    "manual_trigger": Manual,
    "schedule_trigger": Schedule,
    "webhook_trigger": Strict,
    "transform": Transform,
    "output": Strict,
    "merge": Strict,
    "condition": Condition,
    "http_request": Request,
    "discord": Discord,
    "ai_summary": Summary,
}
