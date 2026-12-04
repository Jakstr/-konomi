#!/usr/bin/env python3
"""Henter kurser fra Yahoo Finance for symbolene i catalog.json og skriver prices.json (kurs i NOK)."""
import json, time, urllib.request, urllib.parse, sys
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

def chart(sym):
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s?range=1d&interval=1d" % urllib.parse.quote(sym)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
                m = json.load(r)["chart"]["result"][0]["meta"]
            return m
        except Exception as e:
            print("feil", sym, attempt, e, file=sys.stderr)
            time.sleep(2 * (attempt + 1))
    return None

cat = json.load(open("catalog.json", encoding="utf-8"))
syms = sorted({c["s"] for c in cat if c.get("s")})
raw, missing = {}, []
for s in syms:
    m = chart(s)
    if m and m.get("regularMarketPrice"):
        raw[s] = (float(m["regularMarketPrice"]), m.get("currency", "USD"), int(m.get("regularMarketTime", 0)))
    else:
        missing.append(s)
    time.sleep(0.6)

fx = {"NOK": 1.0}
def rate(ccy):
    if ccy == "GBp":
        r = rate("GBP"); return r / 100 if r else None
    if ccy in fx: return fx[ccy]
    m = chart("%sNOK=X" % ccy)
    fx[ccy] = float(m["regularMarketPrice"]) if m and m.get("regularMarketPrice") else None
    return fx[ccy]

quotes = {}
for s, (p, ccy, t) in raw.items():
    r = rate(ccy)
    if r is None:
        missing.append(s); continue
    quotes[s] = {"price": p, "ccy": ccy, "nok": round(p * r, 4), "time": t}

try:
    old = json.load(open("prices.json", encoding="utf-8"))
except Exception:
    old = {}
if not quotes:
    print("ingen kurser hentet, beholder gammel fil"); sys.exit(0)
if old.get("quotes") == quotes and old.get("missing") == sorted(set(missing)):
    print("ingen endringer"); sys.exit(0)
json.dump({"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "quotes": quotes, "missing": sorted(set(missing))},
          open("prices.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("skrev", len(quotes), "kurser; mangler:", sorted(set(missing)))
