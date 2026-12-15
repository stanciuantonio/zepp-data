import uuid
from collections.abc import Mapping
from typing import Any

import requests

from zepp.credentials import Credentials
from zepp.errors import ApiError, AuthError, NetworkError, UnexpectedResponseError

APP_VERSION = "10.2.5"
APP_BUILD = "202604132257"
TIMEOUT_SECONDS = 15.0
OK = 200
UNAUTHORIZED = 401

QueryParams = Mapping[str, str | int]


def headers(credentials: Credentials) -> dict[str, str]:
    return {
        "appname": "com.huami.midong",
        "appplatform": credentials.app_platform,
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br",
        "v": "2.0",
        "vn": APP_VERSION,
        "cv": f"1722_{APP_VERSION}",
        "vb": APP_BUILD,
        "user-agent": f"Zepp/{APP_VERSION} (iPhone; iOS 26.3.1; Scale/3.00)",
        "lang": credentials.lang,
        "country": credentials.country,
        "timezone": credentials.timezone,
        "userid": credentials.user_id,
        "apptoken": credentials.app_token,
    }


class Transport:
    def __init__(
        self,
        credentials: Credentials,
        *,
        session: requests.Session | None = None,
        timeout: float = TIMEOUT_SECONDS,
    ) -> None:
        self.credentials = credentials
        self._session = session or requests.Session()
        self._timeout = timeout

    def get(self, path: str, params: QueryParams) -> Any:
        try:
            response = self._session.get(
                self.credentials.base_url + path,
                params={"r": str(uuid.uuid4()).upper(), **params},
                headers=headers(self.credentials),
                timeout=self._timeout,
            )
        except requests.RequestException as error:
            raise NetworkError(str(error)) from error
        if response.status_code == UNAUTHORIZED:
            raise AuthError("apptoken rejected (HTTP 401): copy a fresh one from your Zepp session")
        if response.status_code != OK:
            raise ApiError(response.status_code, response.text)
        try:
            return response.json()
        except ValueError as error:
            raise UnexpectedResponseError("response body is not JSON") from error
