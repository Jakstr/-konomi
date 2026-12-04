#!/usr/bin/env python3
"""Henter kurser fra nettet og oppdaterer prices.json. Kjøres av GitHub Actions.
Hver post prøves mot flere kilder. Mislykkes alle, beholdes forrige kurs og feilen logges."""
import json, re, sys, urllib.request, urllib.parse, datetime as dt

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

# nøkkel: (yahoo-symbol, google-symbol, forventet valuta)
STOCKS = {
    "AMD":   ("AMD",      "AMD:NASDAQ",   "USD"),
    "NVDA":  ("NVDA",     "NVDA:NASDAQ",  "USD"),
    "META":  ("META",     "META:NASDAQ",  "USD"),
    "KOG":   ("KOG.OL",   "KOG:OSL",      "NOK"),
    "KMAR":  ("KMAR.OL",  "KMAR:OSL",     "NOK"),
    "CRNA":  ("CRNA.OL",  "CRNA:OSL",     "NOK"),
    "NBX":   ("NBX.OL",   "NBX:OSL",      "NOK"),
    "SOFTX": ("SOFTX.OL", "SOFTX:OSL",    "NOK"),
}
# fond: nøkkel -> (ISIN, ord som må stå i navnet, hvis ISIN ikke er sikkert koblet)
FUNDS = {
    "KLP-GLOBAL-N": ("NO0012445404", None),
    "NORDNET-USA":  ("IE00BMTD2X05", None),
}
UNSURE_ISINS = ["IE00BMTD2S51", "IE00BNNLSM87"]
UNSURE_KEYS = {"NORDNET-EM": ("emerging",), "NORDNET-TEK": ("tech", "teknologi")}

def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")

def yahoo(sym):
    j = json.loads(get("https://query1.finance.yahoo.com/v8/finance/chart/%s?range=5d&interval=1d" % urllib.parse.quote(sym)))
    m = j["chart"]["result"][0]["meta"]
    p = float(m["regularMarketPrice"])
    d = dt.datetime.fromtimestamp(m["regularMarketTime"], dt.timezone.utc).date().isoformat()
    return p, m.get("currency", ""), d, "Yahoo Finance"

def google(sym):
    h = get("https://www.google.com/finance/quote/" + sym.replace(":", ":", 1))
    p = re.search(r'data-last-price="([0-9.]+)"', h)
    c = re.search(r'data-currency-code="([A-Z]{3})"', h)
    if not p: raise ValueError("google: ingen kurs")
    return float(p.group(1)), (c.group(1) if c else ""), dt.date.today().isoformat(), "Google Finance"

def yahoo_isin(isin):
    j = json.loads(get("https://query1.finance.yahoo.com/v1/finance/search?q=%s&quotesCount=5" % isin))
    qs = [q for q in j.get("quotes", []) if q.get("symbol")]
    if not qs: raise ValueError("yahoo: ingen treff på ISIN")
    q = qs[0]
    p, c, d, _ = yahoo(q["symbol"])
    return p, c, d, "Yahoo Finance", (q.get("longname") or q.get("shortname") or "")

def ft_isin(isin, ccy="NOK"):
    h = get("https://markets.ft.com/data/funds/tearsheet/summary?s=%s:%s" % (isin, ccy))
    n = re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S)
    p = re.search(r'Price \(%s\)</span><span class="mod-ui-data-list__value">([0-9,\.]+)' % ccy, h)
    if not p: raise ValueError("ft: ingen kurs")
    d = re.search(r"Price \(%s\).*?as of ([A-Za-z]+ \d{1,2} \d{4})" % ccy, h, re.S)
    day = dt.date.today().isoformat()
    if d:
        try: day = dt.datetime.strptime(d.group(1), "%b %d %Y").date().isoformat()
        except Exception: pass
    return float(p.group(1).replace(",", "")), ccy, day, "Financial Times", re.sub("<.*?>", "", n.group(1)).strip() if n else ""

FT_CODES = {"AMD": ["AMD:NSQ"], "NVDA": ["NVDA:NSQ"], "META": ["META:NSQ"], "KOG": ["KOG:OSL"],
            "KMAR": ["KMAR:OSL"], "CRNA": ["CRNA:OSL"], "NBX": ["NBX:OSL", "NBX:OSG", "NBX:OSE"],
            "SOFTX": ["SOFTX:OSL", "SOFTX:OSG", "SOFTX:OSE"]}

def ft_equity(code):
    h = get("https://markets.ft.com/data/equities/tearsheet/summary?s=" + code)
    m = re.search(r'Price \(([A-Z]{3})\)</span><span class="mod-ui-data-list__value">([0-9,\.]+)', h)
    if not m: raise ValueError("ft: ingen kurs for " + code)
    day = dt.date.today().isoformat()
    d = re.search(r"as of ([A-Za-z]{3} \d{1,2} \d{4})", h)
    if d:
        try: day = dt.datetime.strptime(d.group(1), "%b %d %Y").date().isoformat()
        except Exception: pass
    return float(m.group(2).replace(",", "")), m.group(1), day, "Financial Times"

def sane(old, new):
    return new > 0 and (not old or old <= 0 or 0.4 < new / old < 2.5)

def main():
    try: data = json.load(open("prices.json", encoding="utf-8"))
    except Exception: data = {"items": {}}
    items = data.setdefault("items", {})
    problems = []

    def put(key, res, want):
        p, c, d, src = res[:4]
        old = (items.get(key) or {}).get("price")
        if want and c and c != want and not (c in ("GBX",) ):
            raise ValueError("valuta %s, forventet %s" % (c, want))
        if not sane(old, p): raise ValueError("urimelig kurs %s (forrige %s)" % (p, old))
        items[key] = {"price": round(p, 4), "ccy": want or c, "date": d, "source": src}

    for key, (ys, gs, want) in STOCKS.items():
        err = []
        tries = [(ft_equity, c) for c in FT_CODES.get(key, [])] + [(yahoo, ys), (google, gs)]
        for fn, arg in tries:
            try: put(key, fn(arg), want); break
            except Exception as e: err.append("%s(%s): %s" % (fn.__name__, arg, e))
        else: problems.append("%s: %s" % (key, " | ".join(err)))

    for key, (isin, _) in FUNDS.items():
        err = []
        for fn in (yahoo_isin, ft_isin):
            try: put(key, fn(isin), "NOK"); break
            except Exception as e: err.append("%s: %s" % (fn.__name__, e))
        else: problems.append("%s: %s" % (key, " | ".join(err)))

    # to fond der vi ikke vet hvilket ISIN som er hvilket: avgjør på navn
    found = {}
    for isin in UNSURE_ISINS:
        for fn in (ft_isin, yahoo_isin):
            try: found[isin] = fn(isin); break
            except Exception as e: err = str(e)
        else: problems.append("%s: ingen kilde ga kurs" % isin)
    for key, words in UNSURE_KEYS.items():
        for isin, res in found.items():
            name = (res[4] if len(res) > 4 else "").lower()
            if any(w in name for w in words):
                try: put(key, res, "NOK")
                except Exception as e: problems.append("%s: %s" % (key, e))
                break
        else: problems.append("%s: fant ikke fond med riktig navn" % key)

    data["updated"] = dt.date.today().isoformat()
    data["problems"] = problems
    data["note"] = "Hentes automatisk av scripts/fetch_prices.py. Dato per post viser når kursen gjelder."
    json.dump(data, open("prices.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\n".join(problems) or "Alle kurser hentet")

if __name__ == "__main__":
    main()
