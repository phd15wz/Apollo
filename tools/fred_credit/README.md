# FRED Treasury Curve & Corporate Credit Spreads (`tools/fred_credit`)

Grade A (`official`) FRED data connector for Apollo's corporate finance and credit valuation engines. Independent of `tools/macro` (does not touch `tools/macro`'s locked live-gate series). Zero external dependencies (Python 3.11+ standard library only).

## Series Included

- **US Treasury Curve (percent):** `DGS1`, `DGS2`, `DGS5`, `DGS10`, `DGS20`, `DGS30`
- **ICE BofA Corporate OAS (percent):** `BAMLC0A0CM` (IG), `BAMLC0A4CBBB` (BBB), `BAMLH0A0HYM2` (HY)
- **Macro / Vol Regime Indicators:** `T10Y2Y`, `VIXCLS`, `USREC`

## Transport

- Works **out of the box with no API key** via FRED's public `fredgraph.csv` endpoint.
- If `FRED_API_KEY` is set in the environment, uses the official FRED JSON API (`series/observations`) and redacts the key from stored URLs and error messages.

## Usage

From the repository root:

```bash
python -m tools.fred_credit.cli --start 2020-01-01
```

Optional flags: `--series ...`, `--as-of YYYY-MM-DD`, `--cache-dir <path>` (defaults to `$FRED_CREDIT_DATA_DIR` or `~/.cache/apollo/fred_credit`), `--refresh`, `--json`.

## Running Tests

```bash
python -m unittest discover -s tools/fred_credit/tests -v
```
