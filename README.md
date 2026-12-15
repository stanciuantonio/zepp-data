# zepp-data

Read-only Python client for your own health data in the Zepp cloud, the backend behind Amazfit watches and the Zepp app.

It speaks the same private HTTP API the Zepp app uses, returns each payload as plain Python objects, and decodes the fields Zepp ships as embedded JSON or base64. It never writes to your account.

Zepp has no public API for this. Endpoints can change without notice.

## Install

```bash
pip install git+https://github.com/stanciuantonio/zepp-data
```

Python 3.11 or newer. The only dependency is `requests`.

## Credentials

The client needs a Zepp session: an `apptoken`, your `userid` and the API host of your region, such as `api-mifit-de2.zepp.com`. There are two ways to get them.

### From the browser

1. Sign in to [watchface.zepp.com](https://watchface.zepp.com) with your Zepp account.
2. Open the developer tools and, under the storage of the site, copy the `apptoken` and `userid` cookies and the `wf_baseUrl` entry of local storage, which is the host.

### From the app

1. Route your phone through an HTTPS proxy such as mitmproxy or Proxyman.
2. Open the Zepp app and copy the `apptoken` and `userid` request headers and the `api-mifit` host from any request.

### Configure

Save them as JSON:

```json
{
  "app_token": "...",
  "user_id": "...",
  "host": "api-mifit-de2.zepp.com",
  "timezone": "Europe/Madrid"
}
```

or export them:

```bash
export ZEPP_APP_TOKEN=...
export ZEPP_USER_ID=...
export ZEPP_HOST=api-mifit-de2.zepp.com
export ZEPP_TIMEZONE=Europe/Madrid
```

`timezone` sets which instants belong to each calendar day. Optional fields: `app_platform`, `lang`, `country`.

When Zepp rejects the token the client raises `AuthError`. Get a fresh one either way; the client never logs in with a password.

## Usage

```python
from datetime import date

from zepp import Zepp

zepp = Zepp.from_file("zepp.json")

days = zepp.fetch("daily_health", date(2026, 12, 1), date(2026, 12, 14))
runs = zepp.fetch("workouts", date(2026, 11, 1), date(2026, 11, 30))
track = zepp.workout_detail(runs[0])
me = zepp.profile()
```

`fetch(name, start, end)` takes an inclusive range of calendar days and returns a list of dicts. Event endpoints page through results on their own. `Zepp.endpoints()` lists every name.

## Data

| Name | Content |
|---|---|
| `band_data` | per-day summary of steps and sleep, plus the minute-level stream |
| `daily_health` | daily health summary |
| `daily_activity` | activity samples through the day |
| `hrv` | heart rate variability, SDNN |
| `hrv_rmssd` | heart rate variability, RMSSD |
| `stress` | stress readings |
| `all_day_stress` | all-day stress series |
| `body_battery` | energy level |
| `body_battery_insight` | energy level insights |
| `readiness` | daily readiness score |
| `readiness_detail` | readiness inputs |
| `respiratory_rate` | breathing rate |
| `spo2` | blood oxygen readings |
| `blood_oxygen` | blood oxygen events and overnight analysis |
| `blood_pressure` | blood pressure readings |
| `pai` | PAI score |
| `exertion` | training exertion |
| `life_load` | accumulated load |
| `phn` | daily health analysis |
| `sport_load` | training load |
| `vo2_max` | VO2 max estimates |
| `manual_sleep` | sleep logged by hand in the app |
| `food` | food log |
| `weight` | weight and body composition |
| `workouts` | workout list |

| Method | Content |
|---|---|
| `workout_detail(workout)` | one workout with its raw time series, such as heart rate, speed and GPS when recorded |
| `profile()` | account profile |

## Errors

Every error subclasses `ZeppError`:

| Error | Cause |
|---|---|
| `CredentialsError` | missing or malformed credentials |
| `AuthError` | token rejected |
| `ApiError` | any other HTTP status, with `status` and `body` |
| `NetworkError` | connection failure or timeout |
| `UnexpectedResponseError` | response shape changed |

## Development

```bash
uv run --group dev ruff check zepp
uv run --group dev mypy
```

## License

MIT
