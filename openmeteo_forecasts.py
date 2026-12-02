# weather forecasts (ecmwf) from open-meteo's previous runs api: the value predicted 24h (day1) and 48h (day2)
# before each hour. one csv per month in data/openmeteo, all sites in one call.
# saved months are skipped (unless a site is missing), the last two are always taken again

import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parent / "data" / "openmeteo"
URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
MODEL = "ecmwf_ifs025"
START = pd.Timestamp("2024-01-01")
VARS = ["wind_speed_100m", "wind_direction_100m", "shortwave_radiation", "cloud_cover", "temperature_2m"]
DAYS = [1, 2]
SITES = {
    "hornsrev": (55.5, 7.9), "thisted": (56.96, 8.69), "ringkobing": (56.09, 8.24), "sjutland": (55.05, 9.2),
    "aarhus": (56.16, 10.2), "kriegers": (55.0, 13.0), "lolland": (54.8, 11.5), "copenhagen": (55.68, 12.57),
    "schleswig": (54.5, 9.5), "germanbight": (54.2, 6.5),
    # germany: wind in the north and east, solar in the south
    "lowersaxony": (52.9, 8.0), "brandenburg": (52.3, 13.0), "saxonyanhalt": (51.9, 11.6),
    "nrw": (51.6, 7.6), "bavaria": (48.6, 11.8), "bawu": (48.7, 9.2),
}


def get(a, b):
    params = {"latitude": ",".join(str(v[0]) for v in SITES.values()),
              "longitude": ",".join(str(v[1]) for v in SITES.values()),
              "hourly": ",".join(f"{v}_previous_day{d}" for v in VARS for d in DAYS),
              "start_date": f"{a:%Y-%m-%d}", "end_date": f"{b:%Y-%m-%d}", "models": MODEL,
              "wind_speed_unit": "ms", "timezone": "GMT"}
    for attempt in range(10):
        try:
            r = requests.get(URL, params=params, timeout=300)
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(30)
            continue
        if r.status_code == 429:
            time.sleep(65)
            continue
        if r.status_code >= 500:
            time.sleep(30)
            continue
        r.raise_for_status()
        js = r.json()
        break
    else:
        raise RuntimeError(f"{a:%Y-%m}: gave up")
    out = []
    for site, j in zip(SITES, js if isinstance(js, list) else [js]):
        d = pd.DataFrame(j["hourly"])
        d["site"] = site
        out.append(d)
    d = pd.concat(out).rename(columns={"time": "ts_utc"})
    d.columns = [c.replace(f"_{MODEL}", "") for c in d.columns]
    # hours whose run isn't out yet come back filled with the newest run: blank them (run ready ~7h after start)
    now = pd.Timestamp.now(tz="UTC").tz_localize(None)
    t = pd.to_datetime(d["ts_utc"])
    for day in DAYS:
        cols = [c for c in d if c.endswith(f"_previous_day{day}")]
        d.loc[t - pd.Timedelta(days=day) > now - pd.Timedelta(hours=7), cols] = None
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    today = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
    months = pd.date_range(START, today, freq="MS")
    for m in months:
        f = OUT / f"previous_runs_{m:%Y-%m}.csv"
        if f.exists() and m not in months[-2:] and set(SITES) <= set(pd.read_csv(f, usecols=["site"]).site):
            continue
        end = min(m + pd.offsets.MonthEnd(0), today + pd.Timedelta(days=2))
        d = get(m, end)
        d.to_csv(f, index=False)
        print(f"{m:%Y-%m}: {len(d)} rows, {d.drop(columns=['ts_utc', 'site']).notna().mean().mean():.0%} filled", flush=True)
        time.sleep(5)


if __name__ == "__main__":
    main()
