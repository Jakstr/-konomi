# Min økonomi

Enkel personlig økonomi-app (norsk): inntekter, utgifter og sparing.

- Ren HTML, CSS og JavaScript i én fil (`index.html`), ingen bygging.
- Data lagres i nettleseren på hver enhet. Bruk «Sikkerhetskopi» under Oversikt for å flytte data.
- Sparing: søk i `catalog.json` (aksjer, ETF-er og norske fond). «Hent kurser» leser `prices.json`.
- `prices.json` oppdateres av GitHub Actions (`.github/workflows/prices.yml`, `scripts/fetch_prices.py`) hver time på børsdager. Kurs hentes fra Yahoo Finance og er ikke sanntid.
- Norske fond har ingen automatisk kurs. Bruk «↻ Oppdater» på posten.

Legg til flere aksjer eller ETF-er ved å føre dem inn i `catalog.json` med Yahoo-symbol (`"s"`).
