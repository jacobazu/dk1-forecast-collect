# entso-e forecasts for dk1 and its neighbours: wind and solar (day-ahead and intraday), load and generation
# one csv per dataset, zone and month in data/entsoe; saved months are skipped, the last two are always taken again
# token from ENTSOE_TOKEN

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from entsoe import EntsoePandasClient
from entsoe.exceptions import NoMatchingDataError

OUT = Path(__file__).resolve().parent / "data" / "entsoe"
ZONES = {"DK1": "DK_1", "DK2": "DK_2", "DE": "DE_LU", "NL": "NL", "NO2": "NO_2", "SE3": "SE_3", "SE4": "SE_4"}
START = pd.Timestamp("2024-01-01", tz="UTC")
KINDS = {
    "ws_da": "query_wind_and_solar_forecast",
    "ws_id": "query_intraday_wind_and_solar_forecast",
    "load_da": "query_load_forecast",
    "gen_da": "query_generation_forecast",
}


def fetch(client, kind, code, a, b):
    for attempt in range(6):
        try:
            d = getattr(client, KINDS[kind])(code, start=a, end=b)
            break
        except NoMatchingDataError:
            return pd.DataFrame()
        except Exception as e:
            msg = str(e).replace(client.api_key, "***")  # the address in the error has the token in it
            # busy, any server error (599 too) or no answer: wait and try again
            status = getattr(getattr(e, "response", None), "status_code", None) or 0
            if status == 429 or status >= 500 or "timed out" in msg or "Connection" in msg:
                time.sleep(10 * (attempt + 1))
                continue
            raise RuntimeError(f"{kind} {code} {a:%Y-%m}: {msg}") from None
    else:
        raise RuntimeError(f"{kind} {code} {a:%Y-%m}: gave up after 6 tries, {msg}")
    if isinstance(d, pd.Series):
        d = d.to_frame(d.name or "value")
    if isinstance(d.columns, pd.MultiIndex):
        d.columns = [" ".join(str(x) for x in c if x) for c in d.columns]
    if kind == "gen_da":  # the package names this forecast "Actual"
        d.columns = [c.replace("Actual", "Scheduled") for c in d.columns]
    d.index = d.index.tz_convert("UTC")
    d.index.name = "ts_utc"
    return d


def main():
    token = os.environ.get("ENTSOE_TOKEN")
    if not token:
        sys.exit("ENTSOE_TOKEN not set")
    OUT.mkdir(parents=True, exist_ok=True)
    now = pd.Timestamp.now(tz="UTC")
    months = pd.date_range(START, now + pd.Timedelta(days=2), freq="MS")
    fresh = set(months[-2:])
    # optional args: datasets and/or zones to do, e.g. ws_id DK1
    kinds = [a for a in sys.argv[1:] if a in KINDS] or list(KINDS)
    zones = [a for a in sys.argv[1:] if a in ZONES] or list(ZONES)
    todo = [(k, z, m) for k in kinds for z in zones for m in months
            if m in fresh or not (OUT / f"{k}_{z}_{m:%Y-%m}.csv").exists()]

    def one(job):
        kind, zone, m = job
        client = EntsoePandasClient(api_key=token, retry_count=3, retry_delay=10)
        b = min(m + pd.offsets.MonthBegin(1), (now + pd.Timedelta(days=2)).normalize())
        d = fetch(client, kind, ZONES[zone], m, b)
        f = OUT / f"{kind}_{zone}_{m:%Y-%m}.csv"
        if len(d) or not f.exists():  # an empty answer never replaces a saved month
            d.to_csv(f)
        return f"{kind} {zone} {m:%Y-%m}: {len(d)} rows, {list(d.columns)}"

    # each call takes ~20 s on their side, so 7 at a time
    with ThreadPoolExecutor(7) as pool:
        for line in pool.map(one, todo):
            print(line, flush=True)


if __name__ == "__main__":
    main()
