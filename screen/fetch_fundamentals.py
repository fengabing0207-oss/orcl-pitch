# -*- coding: utf-8 -*-
"""
Download SEC XBRL "companyfacts" for every symbol in cik_map.csv and keep only the
concepts the screen needs. Point-in-time info (the 'filed' date) is kept so the
backtest only uses numbers that were public at the time.

Output: screen/data/facts/<SYMBOL>.json   (trimmed)
        screen/data/fetch_log.csv          (entity name returned by SEC, for checking the CIK map)
"""
import csv
import json
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "data", "facts")
os.makedirs(OUT_DIR, exist_ok=True)

# Concepts we want. Each "logical" item lists XBRL tags to try, US GAAP first, then IFRS.
CONCEPTS = {
    "ocf": ["us-gaap:NetCashProvidedByUsedInOperatingActivities",
            "us-gaap:NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
            "ifrs-full:CashFlowsFromUsedInOperatingActivities"],
    "capex": ["us-gaap:PaymentsToAcquirePropertyPlantAndEquipment",
              "us-gaap:PaymentsToAcquireProductiveAssets",
              "ifrs-full:PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities"],
    "sbc": ["us-gaap:ShareBasedCompensation",
            "us-gaap:AllocatedShareBasedCompensationExpense",
            "ifrs-full:AdjustmentsForSharebasedPayments"],
    "revenue": ["us-gaap:Revenues",
                "us-gaap:RevenueFromContractWithCustomerExcludingAssessedTax",
                "us-gaap:SalesRevenueNet",
                "us-gaap:RevenueFromContractWithCustomerIncludingAssessedTax",
                "us-gaap:RevenuesNetOfInterestExpense",
                "ifrs-full:Revenue"],
    "op_income": ["us-gaap:OperatingIncomeLoss", "ifrs-full:ProfitLossFromOperatingActivities"],
    "net_income": ["us-gaap:NetIncomeLoss", "ifrs-full:ProfitLoss"],
    "shares_dei": ["dei:EntityCommonStockSharesOutstanding"],
    "shares_dil": ["us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
                   "ifrs-full:AdjustedWeightedAverageShares"],
    "assets": ["us-gaap:Assets", "ifrs-full:Assets"],
}

# Read the CIK map
rows = []
import sys
INPUT = sys.argv[1] if len(sys.argv) > 1 else "cik_map.csv"
with open(os.path.join(HERE, INPUT)) as f:
    reader = csv.DictReader(f)
    for row in reader:
        rows.append(row)

log_rows = []
for row in rows:
    sym = row["symbol"]
    cik = row["cik"]
    if not cik or cik == "NOTFOUND":
        log_rows.append([sym, cik, "NO CIK", ""])
        continue
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json"
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 research-script"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as err:
        log_rows.append([sym, cik, "FAILED", str(err)])
        print(sym, "FAILED", err)
        time.sleep(0.5)
        continue

    entity = payload.get("entityName", "")
    facts = payload.get("facts", {})
    trimmed = {"symbol": sym, "cik": cik, "entity": entity, "items": {}}

    # For each logical item, keep every tag that exists (we choose later)
    for item, tags in CONCEPTS.items():
        found = []
        for tag in tags:
            taxonomy, name = tag.split(":")
            block = facts.get(taxonomy, {}).get(name)
            if block is None:
                continue
            units = block.get("units", {})
            # Pick USD (or 'shares' for share counts); for IFRS filers in other currencies keep the first unit
            for unit_name, entries in units.items():
                found.append({"tag": tag, "unit": unit_name, "entries": entries})
        trimmed["items"][item] = found

    with open(os.path.join(OUT_DIR, sym + ".json"), "w") as out:
        json.dump(trimmed, out)
    log_rows.append([sym, cik, entity, ""])
    print(sym, cik, entity)
    time.sleep(0.25)   # SEC asks for <= 10 requests per second

with open(os.path.join(HERE, "data", "fetch_log.csv" if INPUT == "cik_map.csv" else "fetch_log_ext.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["symbol", "cik", "entity_name", "error"])
    for r in log_rows:
        writer.writerow(r)
