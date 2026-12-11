# -*- coding: utf-8 -*-
"""
Download monthly adjusted prices from Yahoo Finance for every Nasdaq-100 name
(plus ORCL as an out-of-index comparison and QQQ as the benchmark).

Output: screen/data/prices/<SYMBOL>.csv with columns date, close, adjclose
        screen/data/prices_monthly.csv  (wide table: one column per symbol, adjclose)

Run:  python3 fetch_prices.py
"""
import csv
import json
import os
import time
import urllib.request
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "data", "prices")
os.makedirs(OUT_DIR, exist_ok=True)

# 1) Read the universe file
symbols = []
import sys
INPUT = sys.argv[1] if len(sys.argv) > 1 else "universe.csv"
with open(os.path.join(HERE, INPUT)) as f:
    reader = csv.DictReader(f)
    for row in reader:
        symbols.append(row["symbol"])

# Extra symbols that are not Nasdaq-100 members but we want alongside
for extra in ["ORCL", "QQQ"]:
    if extra not in symbols:
        symbols.append(extra)

# 2) Time window: Jan 2010 to now, monthly bars
start_ts = int(datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp())
end_ts = int(time.time())

failed = []
all_series = {}   # symbol -> {date_string: adjclose}

for sym in symbols:
    url = ("https://query2.finance.yahoo.com/v8/finance/chart/" + sym +
           f"?period1={start_ts}&period2={end_ts}&interval=1mo&events=div%2Csplit")
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
        result = payload["chart"]["result"][0]
        timestamps = result.get("timestamp", [])
        closes = result["indicators"]["quote"][0]["close"]
        adj = result["indicators"]["adjclose"][0]["adjclose"]

        # Write one file per symbol, skipping empty bars
        series = {}
        out_path = os.path.join(OUT_DIR, sym + ".csv")
        with open(out_path, "w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["date", "close", "adjclose"])
            for i in range(len(timestamps)):
                if adj[i] is None or closes[i] is None:
                    continue
                day = datetime.fromtimestamp(timestamps[i], tz=timezone.utc).strftime("%Y-%m-%d")
                writer.writerow([day, closes[i], adj[i]])
                series[day[:7]] = adj[i]          # key by YYYY-MM
        all_series[sym] = series

        # Split events: Yahoo's 'close' is already split-adjusted, but SEC share
        # counts are as reported at the time. We need split dates to line them up.
        splits = result.get("events", {}).get("splits", {})
        split_path = os.path.join(OUT_DIR, sym + "_splits.csv")
        with open(split_path, "w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["date", "ratio"])
            for key in splits:
                event = splits[key]
                day = datetime.fromtimestamp(event["date"], tz=timezone.utc).strftime("%Y-%m-%d")
                ratio = event["numerator"] / event["denominator"]
                writer.writerow([day, ratio])
        print(f"{sym}: {len(series)} months, {len(splits)} splits")
    except Exception as err:
        failed.append(sym)
        print(f"{sym}: FAILED ({err})")
    time.sleep(0.4)   # be polite to the server

# 3) Wide monthly table
months = set()
for sym in all_series:
    for m in all_series[sym]:
        months.add(m)
months = sorted(months)
wide_path = os.path.join(HERE, "data", "prices_monthly.csv" if INPUT == "universe.csv" else "prices_monthly_ext.csv")
with open(wide_path, "w", newline="") as out:
    writer = csv.writer(out)
    header = ["month"] + list(all_series.keys())
    writer.writerow(header)
    for m in months:
        row = [m]
        for sym in all_series:
            value = all_series[sym].get(m, "")
            row.append(value)
        writer.writerow(row)

print("failed:", failed)
print("wrote", wide_path)
