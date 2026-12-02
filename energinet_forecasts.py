# energinet wind and solar forecasts for dk1 and dk2, every version they publish (day-ahead, intraday, 5 hour,
# 1 hour, current). Forecasts_Hour as it comes, Forecasts_5Min averaged to 15 minutes. one csv per dataset and month
# in data/energinet; saved months are skipped, the last two are always taken again

import re
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path(__file__).resolve().parent / "data" / "energinet"
EDS = "https://api.energidataservice.dk/dataset/"
START = pd.Timestamp("2024-01-01")
VERSIONS = ["ForecastDayAhead", "ForecastIntraday", "Forecast5Hour", "Forecast1Hour", "ForecastCurrent"]
DATASETS = {"Forecasts_Hour": "HourUTC", "Forecasts_5Min": "Minutes5UTC"}


def get(dataset, a, b):
    params = {"start": f"{a:%Y-%m-%dT%H:%M}", "end": f"{b:%Y-%m-%dT%H:%M}", "limit": 0,
              "filter": '{"PriceArea":["DK1","DK2"]}', "timezone": "UTC"}
    for attempt in range(20):
        try:
            r = requests.get(EDS + dataset, params=params, timeout=300)
        except (requests.ConnectionError, requests.Timeout):
            time.sleep(30)
            continue
        if r.status_code == 429:
            # they say how long to wait
            wait = re.search(r"(\d+) seconds", r.text)
            time.sleep(int(wait.group(1)) + 2 if wait else 60)
            continue
        if r.status_code >= 500:
            time.sleep(30)
            continue
        r.raise_for_status()
        return pd.DataFrame(r.json()["records"])
    raise RuntimeError(f"{dataset} {a:%Y-%m}: gave up")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz="UTC").tz_localize(None)
    months = pd.date_range(START, now, freq="MS")
    fresh = set(months[-2:])
    for dataset, key in DATASETS.items():
        for m in months:
            f = OUT / f"{dataset}_{m:%Y-%m}.csv"
            if f.exists() and m not in fresh:
                continue
            d = get(dataset, m, m + pd.offsets.MonthBegin(1))
            if len(d):
                d["ts_utc"] = pd.to_datetime(d[key])
                cols = [c for c in VERSIONS if c in d]
                if dataset == "Forecasts_5Min":
                    d["ts_utc"] = d["ts_utc"].dt.floor("15min")
                    g = d.groupby(["ts_utc", "PriceArea", "ForecastType"])
                    d = g[cols].mean().join(g.size().rename("n5")).reset_index()
                else:
                    d = d[["ts_utc", "PriceArea", "ForecastType"] + cols + ["TimestampUTC"]]
            if len(d) or not f.exists():  # an empty answer never replaces a saved month
                d.to_csv(f, index=False)
            print(f"{dataset} {m:%Y-%m}: {len(d)} rows", flush=True)
            time.sleep(2)


if __name__ == "__main__":
    main()
