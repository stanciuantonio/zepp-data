from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True, slots=True)
class Window:
    start: date
    end: date
    timezone: str = "UTC"

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError(f"end {self.end} is before start {self.start}")

    @property
    def start_ms(self) -> int:
        return _epoch_ms(self.start, self.timezone)

    @property
    def end_ms(self) -> int:
        return _epoch_ms(self.end + timedelta(days=1), self.timezone) - 1

    @property
    def start_s(self) -> int:
        return self.start_ms // 1000

    @property
    def end_s(self) -> int:
        return self.end_ms // 1000

    @property
    def start_iso(self) -> str:
        return self.start.isoformat()

    @property
    def end_iso(self) -> str:
        return self.end.isoformat()


def _epoch_ms(day: date, timezone: str) -> int:
    return int(datetime.combine(day, time.min, ZoneInfo(timezone)).timestamp() * 1000)
