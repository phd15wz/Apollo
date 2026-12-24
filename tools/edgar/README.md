# SEC EDGAR XBRL & Filings Puller (`tools/edgar`)

Grade A (`official`) SEC EDGAR data connector for Apollo's corporate finance and valuation engines. Zero external dependencies (Python 3.11+ standard library only).

## Data Sources (Grade A — Primary Regulator)

- Ticker-to-CIK registry: `https://www.sec.gov/files/company_tickers.json`
- Filing index (10-K, 10-Q, 8-K): `https://data.sec.gov/submissions/CIK{cik10}.json`
- XBRL `companyfacts`: `https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json`

Every extracted `FactPoint` carries exact provenance (`xbrl_taxonomy`, `xbrl_tag`, `accession_number`, `filed_date`, `end_date`, `source_url`, `retrieved_at`, `grade="A"`, `status="official"`) per `docs/data-source-reliability.md`.

## Requirements & Fair-Access Policy

- No API key required.
- SEC requires a descriptive `User-Agent` header. Set `SEC_USER_AGENT` in your environment (e.g., `ApolloResearch contact@example.com`).
- Requests are rate-limited to `<= 6.6 req/s` (`min_interval_sec = 0.15`), safely below SEC's `10 req/s` cap.

## Usage

From the repository root:

```bash
SEC_USER_AGENT="ApolloResearch contact@example.com" \
    python -m tools.edgar.cli --ticker ORCL --frequency annual
```

Optional flags:
- `--frequency annual|quarterly`
- `--as-of YYYY-MM-DD` — point-in-time `filed_date` cutoff (eliminates look-ahead bias)
- `--cache-dir <path>` — defaults to `$EDGAR_DATA_DIR` or `~/.cache/apollo/edgar` (never inside `tools/edgar/`)
- `--refresh` — bypass local raw JSON cache
- `--json` — emit full JSON summary to stdout

## Running Tests

All tests are offline (injectable transport; no network sockets opened):

```bash
python -m unittest discover -s tools/edgar/tests -v
```
