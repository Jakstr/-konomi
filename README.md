# Min økonomi

Enkel personlig økonomi-app (norsk): inntekter, utgifter og sparing.

- Én fil (`index.html`), ingen bygging. Data lagres i nettleseren på hver enhet. Bruk «Sikkerhetskopi» under Oversikt for å flytte data.
- Sparing: søk i en innebygd liste over aksjer, ETF-er og norske fond. Velg valuta (NOK, USD, EUR m.fl.) og skriv inn antall og kurs.
- Valutakurser hentes fra [Frankfurter](https://frankfurter.dev) (ECB), uten nøkkel.
- Aksje- og ETF-kurser for amerikanske papirer hentes fra Alpha Vantage med din egen gratis nøkkel (Oversikt → Kurstjeneste). Nøkkelen lagres kun på enheten.
- Oslo Børs-aksjer og norske fond har ingen gratis, åpen kilde: kursen skrives inn selv (↻ Oppdater på posten).


## Kurser (prices.json)

Knappen «Hent kurser» under Sparing leser `prices.json` i dette repoet og oppdaterer kurs og verdi for postene dine.
Filen oppdateres av Claude (kurs, valuta, dato og kilde per post). Poster uten kurs i filen får ikke ny kurs.
Valutakurs hentes fra Frankfurter (ECB).

### Automatisk oppdatering

`.github/workflows/prices.yml` kjører `scripts/fetch_prices.py` hver ukedag etter børsstenging (og manuelt fra fanen Actions → «Oppdater kurser» → Run workflow).
Skriptet prøver flere kilder per post (Yahoo Finance, Google Finance, Financial Times for fond), avviser urimelige kurser, og beholder forrige kurs hvis alt feiler. Feil står under `problems` i prices.json.
