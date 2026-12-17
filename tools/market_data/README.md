# Equity Market Data Puller (`tools/market_data`)

Grade B (`secondary-confirmed`) equity price, realized volatility, and dividend puller using Yahoo Finance's public v8 chart JSON endpoint. Zero external dependencies (Python 3.11+ standard library only—no `yfinance` required).

Structured around `PriceBar` and `DividendEvent` dataclasses so Grade A exchange or FINRA TRACE feeds can plug in cleanly later.

## Usage

```bash
python -m tools.market_data.cli --ticker ORCL --range 2y
```

Optional flags: `--as-of YYYY-MM-DD`, `--cache-dir <path>` (defaults to `$MARKET_DATA_DIR` or `~/.cache/apollo/market_data`), `--refresh`, `--json`.

## Running Tests

```bash
python -m unittest discover -s tools/market_data/tests -v
```
