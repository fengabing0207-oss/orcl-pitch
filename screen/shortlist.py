# -*- coding: utf-8 -*-
"""
Turn the Round 2 ranking into a short list for one-page fundamental write-ups.
Rules (judgement, stated up front - they use only the two SUPPORTED signals):
  1. FACC percentile >= 0.60 and MOM percentile >= 0.60      (both supported in Round 2)
  2. Normalised owner FCF > 0                                 (a cash anchor for the fundamental case)
  3. 12-month momentum <= 150%                                (avoid the most crowded moves)
Flags (not exclusions): low N-GAP (price implies more growth than delivered), inorganic growth to check.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "output", "round2", "current_ranking.csv"))))

KNOWN_FLAGS = {
    "KDP": "revenue jump likely includes an acquisition: check organic growth",
    "MU": "memory cycle: margins near a peak",
    "STX": "storage cycle: margins near a peak",
    "WDC": "storage cycle: margins near a peak",
}

picked = []
for r in rows:
    def num(key):
        return float(r[key]) if r[key] not in ("", None) else None
    facc = num("facc_pct")
    mom = num("mom_pct")
    norm = num("norm_owner_fcf_B")
    mom_raw = num("mom_raw")
    ngap = num("ngap_pct")
    if facc is None or mom is None or norm is None or mom_raw is None:
        continue
    if facc < 0.60 or mom < 0.60 or norm <= 0 or mom_raw > 1.50:
        continue
    flags = []
    if ngap is not None and ngap < 0.40:
        flags.append("price already implies more growth than delivered (low N-GAP)")
    if r["symbol"] in KNOWN_FLAGS:
        flags.append(KNOWN_FLAGS[r["symbol"]])
    picked.append([r["rank"], r["symbol"], r["group"], r["qm"], r["facc_pct"], r["mom_pct"],
                   r["ngap_pct"], r["mcap_B"], "; ".join(flags)])

with open(os.path.join(HERE, "output", "round2", "shortlist.csv"), "w", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["qm_rank", "symbol", "group", "qm", "facc_pct", "mom_pct", "ngap_pct", "mcap_B", "flags"])
    for p in picked:
        writer.writerow(p)
for p in picked:
    print(p[1], p[2], p[3][:4], p[8])
