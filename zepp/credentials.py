import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, fields
from pathlib import Path

from zepp.errors import CredentialsError

ENV_PREFIX = "ZEPP_"
REQUIRED = ("app_token", "user_id", "host")


@dataclass(frozen=True, slots=True)
class Credentials:
    app_token: str
    user_id: str
    host: str
    timezone: str = "UTC"
    app_platform: str = "ios_phone"
    lang: str = "en"
    country: str = ""

    @property
    def base_url(self) -> str:
        return f"https://{self.host}"

    @classmethod
    def from_mapping(cls, values: Mapping[str, object]) -> "Credentials":
        missing = [key for key in REQUIRED if not values.get(key)]
        if missing:
            raise CredentialsError(f"missing credentials: {', '.join(missing)}")
        known = (field.name for field in fields(cls))
        return cls(**{key: str(values[key]) for key in known if values.get(key)})

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Credentials":
        source = os.environ if environ is None else environ
        names = (field.name for field in fields(cls))
        return cls.from_mapping({name: source.get(ENV_PREFIX + name.upper(), "") for name in names})

    @classmethod
    def from_file(cls, path: str | Path) -> "Credentials":
        location = Path(path).expanduser()
        try:
            data = json.loads(location.read_text(encoding="utf-8"))
        except FileNotFoundError as error:
            raise CredentialsError(f"credentials file not found: {location}") from error
        except json.JSONDecodeError as error:
            raise CredentialsError(f"credentials file is not valid JSON: {location}") from error
        if not isinstance(data, dict):
            raise CredentialsError(f"credentials file must hold a JSON object: {location}")
        return cls.from_mapping(data)
