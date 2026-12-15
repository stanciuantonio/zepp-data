from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

from zepp.decode import Codec, Field
from zepp.windows import Window

Params = dict[str, str | int]
ParamsBuilder = Callable[[Window, str], Params]

EVENTS_LIMIT = 200
STATISTICS_LIMIT = 900
SAMPLE_EXTRAS = Field(("value", "samples", "*", "jsonExtra"), Codec.JSON)


class Paging(Enum):
    NONE = "none"
    EVENTS = "events"
    TRACKS = "tracks"


@dataclass(frozen=True, slots=True)
class Endpoint:
    path: str
    params: ParamsBuilder
    items: tuple[str, ...]
    fields: tuple[Field, ...] = ()
    paging: Paging = Paging.NONE


def event(event_type: str, sub_type: str | None = None, *fields: Field) -> Endpoint:
    def build(window: Window, user_id: str) -> Params:
        params: Params = {
            "eventType": event_type,
            "from": window.start_ms,
            "to": window.end_ms,
            "limit": EVENTS_LIMIT,
            "reverse": 1,
        }
        return params if sub_type is None else {**params, "subType": sub_type}

    return Endpoint("/v2/users/me/events", build, ("items",), fields, Paging.EVENTS)


def user_event(event_type: str, *fields: Field) -> Endpoint:
    def build(window: Window, user_id: str) -> Params:
        return {
            "eventType": event_type,
            "from": window.start_ms,
            "to": window.end_ms,
            "limit": EVENTS_LIMIT,
            "reverse": 1,
            "userId": user_id,
        }

    return Endpoint("/users/{user_id}/events", build, ("items",), fields, Paging.EVENTS)


def watch_statistic(kind: str) -> Endpoint:
    def build(window: Window, user_id: str) -> Params:
        return {
            "startDay": window.start_iso,
            "endDay": window.end_iso,
            "limit": STATISTICS_LIMIT,
            "isReverse": "true",
        }

    return Endpoint(f"/v2/watch/users/{{user_id}}/WatchSportStatistics/{kind}", build, ("items",))


def band_data(window: Window, user_id: str) -> Params:
    return {
        "userid": user_id,
        "from_date": window.start_iso,
        "to_date": window.end_iso,
        "query_type": "detail",
        "byteLength": 8,
        "device_type": 0,
    }


def manual_sleep(window: Window, user_id: str) -> Params:
    return {
        "userid": user_id,
        "type": "sleep",
        "from_date": window.start_iso,
        "to_date": window.end_iso,
    }


def weight(window: Window, user_id: str) -> Params:
    return {"fromTime": window.start_s, "toTime": window.end_s}


def workouts(window: Window, user_id: str) -> Params:
    return {"startTrackId": window.start_s, "stopTrackId": window.end_s}


ENDPOINTS: dict[str, Endpoint] = {
    "daily_health": event("DailyHealth", "summary"),
    "daily_activity": event("DailyActivity", "real_data", SAMPLE_EXTRAS),
    "hrv": event("hrv_sdnn", "real_data"),
    "hrv_rmssd": event("HRVRMSSD", "real_data"),
    "stress": event("Charge", "stress_data"),
    "body_battery": event("Charge", "real_data", SAMPLE_EXTRAS),
    "body_battery_insight": event("Charge", "insight_data", SAMPLE_EXTRAS),
    "readiness": event("readiness", "watch_score"),
    "readiness_detail": event("readiness", "watch_score_data"),
    "respiratory_rate": event(
        "RespiratoryRate", "real_data", Field(("value", "measurements"), Codec.BASE64_BYTES)
    ),
    "blood_pressure": event("blood_pressure", "real_data"),
    "spo2": event("Spo2V2", "real_data"),
    "exertion": event("exertion", "algo_result"),
    "life_load": event("LifeLoad", "persistent"),
    "phn": event("phn", "daily_analysis"),
    "food": event("Food", None, SAMPLE_EXTRAS),
    "all_day_stress": user_event("all_day_stress", Field(("data",), Codec.JSON)),
    "blood_oxygen": user_event("blood_oxygen"),
    "pai": user_event(
        "PaiHealthInfo",
        Field(("activityScores",), Codec.JSON),
        Field(("nextActivityScores",), Codec.JSON),
    ),
    "band_data": Endpoint(
        "/v1/data/band_data.json", band_data, ("data",), (Field(("summary",), Codec.BASE64_JSON),)
    ),
    "manual_sleep": Endpoint(
        "/v1/user/manualData.json", manual_sleep, ("data",), (Field(("summary",), Codec.JSON),)
    ),
    "sport_load": watch_statistic("SPORT_LOAD"),
    "vo2_max": watch_statistic("VO2_MAX"),
    "weight": Endpoint("/users/{user_id}/members/-1/weightRecords", weight, ("items",)),
    "workouts": Endpoint(
        "/v1/sport/run/history.json",
        workouts,
        ("data", "summary"),
        (Field(("add_info",), Codec.JSON),),
        Paging.TRACKS,
    ),
}
