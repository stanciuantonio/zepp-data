from datetime import date
from pathlib import Path

from zepp.credentials import Credentials
from zepp.decode import Item, decode_item, extract_items, extract_object
from zepp.endpoints import ENDPOINTS, Endpoint, Paging, Params
from zepp.errors import UnexpectedResponseError
from zepp.transport import Transport
from zepp.windows import Window


class Zepp:
    def __init__(self, transport: Transport) -> None:
        self._transport = transport

    @classmethod
    def from_env(cls) -> "Zepp":
        return cls(Transport(Credentials.from_env()))

    @classmethod
    def from_file(cls, path: str | Path) -> "Zepp":
        return cls(Transport(Credentials.from_file(path)))

    @staticmethod
    def endpoints() -> tuple[str, ...]:
        return tuple(ENDPOINTS)

    def fetch(self, name: str, start: date, end: date) -> list[Item]:
        endpoint = ENDPOINTS.get(name)
        if endpoint is None:
            raise ValueError(f"unknown endpoint {name!r}; known: {', '.join(ENDPOINTS)}")
        credentials = self._transport.credentials
        window = Window(start, end, credentials.timezone)
        items = self._collect(endpoint, endpoint.params(window, credentials.user_id))
        return [decode_item(item, endpoint.fields) for item in items]

    def profile(self) -> Item:
        user_id = self._transport.credentials.user_id
        payload = self._transport.get("/huami.health.getUserInfo.json", {"userid": user_id})
        return extract_object(payload, ("data",))

    def workout_detail(self, workout: Item) -> Item:
        params = {
            "trackid": str(workout["trackid"]),
            "source": str(workout["source"]),
            "userid": self._transport.credentials.user_id,
        }
        payload = self._transport.get("/v1/sport/run/detail.json", params)
        return extract_object(payload, ("data",))

    def _collect(self, endpoint: Endpoint, params: Params) -> list[Item]:
        path = endpoint.path.format(user_id=self._transport.credentials.user_id)
        if endpoint.paging is Paging.EVENTS:
            return self._collect_events(path, endpoint.items, params)
        if endpoint.paging is Paging.TRACKS:
            return self._collect_tracks(path, endpoint.items, params)
        return extract_items(self._transport.get(path, params), endpoint.items)

    def _collect_events(self, path: str, items: tuple[str, ...], params: Params) -> list[Item]:
        page = extract_items(self._transport.get(path, params), items)
        collected = list(page)
        while len(page) == params["limit"]:
            oldest = min(int(item["timestamp"]) for item in page)
            params = {**params, "to": oldest - 1}
            page = extract_items(self._transport.get(path, params), items)
            if any(int(item["timestamp"]) >= oldest for item in page):
                raise UnexpectedResponseError(f"{path} ignored the paging cursor")
            collected.extend(page)
        return collected

    def _collect_tracks(self, path: str, items: tuple[str, ...], params: Params) -> list[Item]:
        collected: dict[str, Item] = {}
        while True:
            payload = self._transport.get(path, params)
            for item in extract_items(payload, items):
                collected.setdefault(str(item["trackid"]), item)
            cursor = int(extract_object(payload, ("data",)).get("next", -1))
            if not int(params["startTrackId"]) < cursor < int(params["stopTrackId"]):
                return list(collected.values())
            params = {**params, "stopTrackId": cursor}
