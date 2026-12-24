# Exchange calendar coverage

Probed on 2026-10-11 with `exchange_calendars` 4.13.2 and `pandas_market_calendars` 5.5.0. Counts below come from instantiating those calendars. Official pages named in a sentence were fetched the same day. `tools/exchange_calendar/tests/test_coverage.py` recomputes the identity checks, the 2001–2026 closure counts, and the HKEX disagreement dates.

## How this was measured

`exchange_calendars.get_calendar(code, start=, end=)` builds `sessions`. A closure is a Monday–Friday in the requested window that is not a session. Early closes are `early_closes`. Local hours come from the schedule, converted to the calendar timezone.

`pandas_market_calendars.get_calendar(code).schedule(start, end)` is the same test: a weekday missing from the schedule is a closure. Close clocks are `market_close` in the exchange timezone. `MarketCalendar.early_closes()` was not used. On NYSE for 2016–2026 it raises `ValueError: iterator too short`.

Calling `get_calendar("XNYS")` with no start or end, on this probe day, built only 2006-10-11 through 2027-10-11. A ten-year history needs an explicit start. The dataset window starts at 2001-01-01 so that 2001-09-11 is inside it.

`pandas_market_calendars` mirrors many `exchange_calendars` calendars (`XNYS`, `XHKG`, `XSHG`, `XTKS`, `XKRX`, `CMES`). A mirror is not a second source. The comparison below uses native `pandas_market_calendars` classes where they exist.

## Codes that were actually opened

| Exchange | exchange_calendars | Class | pandas_market_calendars used for comparison | Independent of exchange_calendars? |
| --- | --- | --- | --- | --- |
| NYSE | `XNYS` (alias `NYSE`) | `XNYSExchangeCalendar` | native `NYSE` | Yes |
| Nasdaq | `XNAS` (alias `NASDAQ`) | `XNYSExchangeCalendar` | `NASDAQ`, which is native `NYSEExchangeCalendar` | No distinct Nasdaq calendar |
| CME | `CMES` (alias `CME`) | `CMESExchangeCalendar` | native `CME_Equity` and `CME Globex Equity` | The two native calendars are independent of each other and of CMES. There is no class named `CME`. |
| HKEX | `XHKG` (alias `HKEX`) | `XHKGExchangeCalendar` | native `HKEX` | Yes. `XHKG` in pandas_market_calendars is only the mirror. |
| SSE | `XSHG` (alias `SSE`) | `XSHGExchangeCalendar` | native `SSE` | Yes |
| JPX (TSE) | `XTKS` (alias `JPX`) | `XTKSExchangeCalendar` | native `JPX` | Yes |
| KRX | `XKRX` | `XKRXExchangeCalendar` | `XKRX` mirror only | No |

## NYSE

`XNYS` instantiated for 1970-01-01 through 2030-12-31 with no year in that span lacking a weekday closure. For 2001-01-01 through 2026-12-31, weekday closures are 246 in both libraries, and the sets are equal. For 2016–2026 both libraries have 23 early closes, all at 13:00 America/New_York against a 16:00 regular close.

The NYSE holiday page (`https://www.nyse.com/markets/hours-calendars`) was fetched and lists full closures for 2026, 2027, and 2028 plus early closes at 1:00 p.m. ET on 2026-11-27, 2026-12-24, 2027-11-26, 2028-07-03, and 2028-11-24. Those dates match `XNYS`. The page does not publish 2001–2025. Those rows stay `secondary-confirmed`.

2001-09-11, 2001-09-12, 2001-09-13, and 2001-09-14 are closures in both libraries. 2001-09-10 and 2001-09-17 are sessions.

## Nasdaq

`XNAS` is the same class as `XNYS`. Their session indexes are equal for 2000-01-01 through 2027-12-31, and their early-close indexes are equal. `pandas_market_calendars` `NASDAQ` is `NYSEExchangeCalendar`, the same object family as `NYSE`.

The dataset does not store Nasdaq rows. `ALIASES` maps `Nasdaq` to `NYSE`, so `load_confirmed(exchange="Nasdaq")` and `for_exchange` return the NYSE rows. There is no tested difference between Nasdaq and NYSE in either library, and every one of the 315 Nasdaq rows that used to be stored matched NYSE on date, event type, and hours.

The Nasdaq Trader 2026 holiday schedule (`https://www.nasdaqtrader.com/trader.aspx?id=calendar`) is still fetched. Its closures and 1:00 p.m. early closes match NYSE 2026. A refresh compares those dates and hours to the NYSE official snapshot and logs any mismatch loudly. The page is not written as a second holiday calendar.

## CME

`exchange_calendars` alias `CME` is `CMES`. `pandas_market_calendars` has no calendar named `CME`. Native calendars that were opened: `CME_Equity` and `CME Globex Equity`. The mirror `CMES` matches `exchange_calendars` and was not treated as confirmation.

Weekday closures from 2001-01-01 through 2026-12-31:

| Calendar | Closures |
| --- | --- |
| `CMES` | 79 |
| `CME_Equity` | 71 |
| `CME Globex Equity` | 67 |

`CME` rows describe **CME equity index futures (Globex) hours only**. They are not hours for interest-rate, FX, or crypto futures. Strategies on those products must not rely on these rows until a product column exists.

`CME_Equity` is missing eight `CMES` closures in that window: 2010-04-02, 2012-04-06, 2015-04-03, 2021-04-02, 2023-04-07, 2024-03-29, 2025-04-18, 2026-04-03. `CME Globex Equity` is missing those plus 2004-06-11, 2007-01-02, 2018-12-05, and 2025-01-09. The dataset marks a `CMES` closure `secondary-confirmed` only when both native calendars are also closed, unless a fetched source overrides the row.

Isaac's 2026-10-14 CME round (WebFetch; urllib of `cmegroup.com` was often 403) changed those disagreed library closures as follows. Short US equity-index Globex sessions that halt in the morning are `early_close`, with `open_time` the previous local evening 17:00 CT (same format as other CME early closes) and `close_time` the equity-index Globex halt. 2025-01-09 stays `other` because Globex reopened the same calendar day.

- Official `early_close` (fetched `cmegroup.com` notice/advisory states an abbreviated equity session **and** prints the halt clock): 2018-12-05 (Clearing Advisory 18-474, ended 08:30 CT; IR fully closed).
- Official `other`: 2025-01-09 (investor press release, ended 08:30 CT, same-day Globex reopen).
- Official `full_closure` (fetched CME Good Friday clearing advisories: no ITD cycle, prices carried forward): 2024-03-29 and 2025-04-18. 2027-03-26 is `official` from the CME Group Holiday and Trading Hours page, 2027 Good Friday Notes.
- Secondary-confirmed `early_close` from fetched tier-B pages: 2004-06-11 (Mondovisione CME release, Globex ended 08:00 CT), 2007-01-02 (Mondovisione CME notice, Globex equity ended 08:15 CT; CFTC 06-120 listing confirms a hours change but does not print the clock), 2010-04-02 (Reuters via IBTimes, 09:15 ET), 2012-04-06 (Fox Business, 09:15 ET), 2015-04-03 (CNBC, finished 09:15 ET; vcpost.com not used), 2021-04-02 (Wayback MarketWatch: equity futures closed 9:15 a.m. Eastern; CME 2021 advisory fetched, no clock), 2023-04-07 (Wayback copy of MarketWatch, 09:15 ET; ttm.financial not used), 2026-04-03 (SIFMA press release: Globex equities close 8:15 a.m. CDT, written \"GME Globex Equities\"; CME 2026 advisory fetched, no clock).
- Mondovisione mirrors of CME releases are not official.

The 2021 `.xls` holiday file and the 2007 CFTC PDF `rul122906cme001` were not fetched. Direct reuters.com and live marketwatch.com returned 401. Cannon/Ironbeam broker pages are tier C and were not used to confirm.

For 2016–2026, `CMES` has 83 early closes at 12:00 America/Chicago. Session open on those days is the previous local evening (stored as `YYYY-MM-DDTHH:MM`). `CME_Equity` in the same window has 99 sessions whose close is not 16:00 (94 at 12:00 and 5 at 08:15). Early-close rows from that 12:00/12:15 set are `secondary-confirmed` only when both native calendars show the same close clock. The rest of that set are `unverified`. In this build that split is 82 secondary-confirmed and 123 unverified across 2001–2027. Nine additional abbreviated equity-index sessions are typed `early_close` (1 official, 8 secondary-confirmed) and are not in that split.

2001-09-11 through 2001-09-14 are sessions in `CMES`, `CME_Equity`, and `CME Globex Equity`. Fetched Mondovisione copies of CME releases (2026-10-14) confirm 2001-09-11 and 2001-09-12 as full CME closures (`secondary-confirmed`, not official). 2001-09-13 remains `unverified` `other` (equity-index products reported closed; the 2001-09-13 Mondovisione resume notice says non-equity reopens that morning and equity-index no earlier than 2001-09-14, which does not by itself type the day). 2001-09-14 has no row. 2001-12-25 is a closure in all three and is `secondary-confirmed`.

The CME early-close clocks for 2026-11-27, 2026-12-24, and 2027-11-26 are set to 12:15 in the dataset because `CME Globex Equity` says 12:15. `CMES` and `CME_Equity` say 12:00. The CME Group pages returned HTTP 403 to every request in this run, so these rows stay `unverified`. The Juneteenth 2027 (2027-06-18) row is an unverified `early_close` at 12:00, the value both native calendars give. `CMES` treats that session as a normal day. The same native pattern holds for the 2026-06-19 session, and earlier Juneteenth dates were not checked. None of those dates are added.

The CME Group holiday page (`https://www.cmegroup.com/trading-hours.html`) returned HTTP 403 to urllib in this run (Akamai). It is a product-level hour table, not a single session calendar, and it was not parsed into rows. Close clocks for 2024-11-29, 2024-12-24, and 2025-11-28 stay at the CMES 12:00 value and are unverified; they were not changed from broker (tier C) 12:15 reports and need a CME tier-A check.

## HKEX

`XHKG` instantiated for 1970–2030. For 2001-01-01 through 2026-12-31, weekday closures are 375 in `XHKG` and 373 in native `HKEX`.

Only in `XHKG`: 2020-10-13, 2021-04-06, 2021-10-13, 2024-09-06.

Only in native `HKEX`: 2023-09-01, 2023-09-08.

`XHKG` treats 2023-09-08 as a normal session (09:30–16:00 Asia/Hong_Kong). The fetched HKEX notice says all securities and derivatives sessions that day were cancelled because a Black Rainstorm Warning and Extreme Conditions remained in force: `https://www.hkex.com.hk/News/Market-Communications/2023/2309083news?sc_lang=en`.

2023-09-08 is `weather_closure` / `official`, not a typhoon closure. Final typhoon cancellation notices were also fetched for 2016-08-02, 2016-10-21, 2017-08-23 (Signal No. 10), 2020-10-13, 2021-10-13, 2023-07-17, 2023-09-01 (Signal No. 8), and 2024-09-06. Those eight dates are `typhoon_closure` / `official`. Where a library still has the day open, `disagreements.csv` records a resolved conflict. 2021-04-06 is closed only in `XHKG`. No HKEX notice was fetched. The licensed Bloomberg settlement calendar (retrieved 2026-10-13) confirms a full closure, so that row is `secondary-confirmed`.

For 2016–2026, `XHKG` has 23 early closes and native `HKEX` has none: every schedule close is 16:00. The dataset has 52 HKEX early-close rows from 2001 through 2027. Circular CT/166/2025, fetched on 2026-10-11, names no afternoon session on 2025-12-24, 2025-12-31, and 2026-02-16; those three rows are `official` at 09:30–12:00. Circular CT/077/26 names 2027-02-05, 2027-12-24, and 2027-12-31 as half-day trading days; those three rows are also `official` at 09:30–12:00. CT/191/26 confirms no afternoon session on 2027-02-05. 2024-12-31 and 2025-01-28 are `secondary-confirmed` from news that names a half-day or shortened session but not the clock. The other 44 early closes stay `unverified`. Before 2011-03-07 the library’s early close is 10:00–12:30 (2001-12-24). From 2012-12-24 onward in this build it is 09:30–12:00. Not every year has a weekday early close.

HKEX half-days were also checked against the HKEX Securities trading-hours page (`https://www.hkex.com.hk/Services/Trading-hours-and-Severe-Weather-Arrangements/Trading-Hours/Securities-Market?sc_lang=en`), fetched on 2026-10-11. The page gives a half-day session (morning to 12:00 noon, then a closing auction) and says there is no extended morning or afternoon session on the eves of Christmas, New Year, and Lunar New Year. It does not list dates. The 12:00 clock on the official CT/166 rows comes from that page; the circular itself does not print the clock. The HKEX derivatives calendar lists 2026 and 2027 eve dates, but only for derivatives.

Both libraries contain commented-out morning-only weather dates (for example 2008-06-25 and 2013-09-23 in the installed sources). Those dates are not sessions with a short close, and they were not added. HKEX Severe Weather Trading, which the exchange introduced on 23 September 2024, is not modeled. No full-year HKEX holiday calendar was fetched, so ordinary holidays are `secondary-confirmed` only where the two libraries agree.

## SSE

`XSHG` holidays are recorded from 1991 through 2026. `get_calendar("XSHG", start="1970-01-01", ...)` and `start="1990-01-01"` raise `ValueError` saying holidays are only recorded back to 1991. `end="2027-01-01"` raises `ValueError` saying holidays are only recorded to 2026. There are no early closes and no late opens. For 2001-01-01 through 2026-12-31 both libraries have the same 480 weekday closures.

Native `SSE` in `pandas_market_calendars` sets `start_year = 2027` and the source comment says those later rules are guesses. A schedule request that crosses into 2027 does return sessions, including a closure on 2027-01-01. Those guesses were not copied.

Fetched official lists, expanded to weekdays, match the library:

- 2024 and 2025 on `https://english.sse.com.cn/start/trading/schedule/`
- 2026 on the SSE notice dated 2025-12-22, `https://www.sse.com.cn/disclosure/announcement/general/c/c_20251222_10802507.shtml`

Those rows are `official`. Earlier SSE rows are `secondary-confirmed`. 2027 weekday closures are `secondary-confirmed` from news reproductions of SSE Notice 上证函〔2026〕4229号 (published 2026-12-23). The pandas_market_calendars SSE guesses for 2027 were not copied.

## JPX (Tokyo Stock Exchange)

`XTKS.bound_min()` is 1997-01-01. A start before that raises `ValueError`. There are no early closes and no late opens. The close is 15:00 Asia/Tokyo until 2024-11-05 and 15:30 from that date. For 2001-01-01 through 2026-12-31 both libraries have the same 419 weekday closures.

The JPX English holiday page (`https://www.jpx.co.jp/english/corporate/about-jpx/calendar/`) was fetched. Its 2026 and 2027 weekday holidays, including 2026-09-22 and 2026-12-31, match `XTKS`. Those rows are `official`. Earlier rows are `secondary-confirmed`.

2020-10-01 is closed in both libraries. The `XTKS` docstring calls it an equity-trading-system failure. That comment is not the dataset name; the row is named `Closure` because the date is not on the regular named-holiday calendar and no JPX notice for that day was fetched.

## KRX

`XKRX` in `pandas_market_calendars` is the mirror class in `pandas_market_calendars.calendars.mirror`. Agreement with `exchange_calendars` is the same implementation twice. KRX rows stay `unverified` except news rows a secondary review marked `secondary-confirmed` and unverified `full_closure` rows confirmed on the licensed Bloomberg settlement calendar (retrieved 2026-10-13). That calendar does not list the library's year-end KRX holidays (for example 2022-12-30), so those stay `unverified`. 2026-12-31 is `official` from the Global KRX holiday list. CME rows were not upgraded from the same terminal: that CME calendar is an equity-index settlement calendar where trading may still occur, so it cannot confirm full closures or early closes. The library omitted 2026-06-03 (local elections) and 2026-07-17 (Constitution Day, reinstated); both were added as `secondary-confirmed` from Seoul Economic Daily and Asia Business Daily articles that cite KRX. 2026-05-25 is named Buddha's Birthday (substitute holiday).

The installed `XKRXExchangeCalendar` docstring says holidays were hardcoded for 1986–2019. `_latest_precomputed_year` returns 2050, and a calendar ending in 2030 does build, including 2027 sessions. Those 2027 library projections were not copied. The 2027 full closures in the dataset are `official` from the Global KRX Market Closing(Holiday) list. 2027-01-04 is a `secondary-confirmed` late open at 10:00–15:30. No CSAT late open was added for 2027-11-18.

`late_opens` on a 2024-01-02 `XKRX` calendar is empty, while that session opens at 10:00 Asia/Seoul. The mirror opens at 09:00. The dataset therefore records late opens from the schedule, not from `late_opens`. From 2001 through 2026 there are 47 of them, all at 10:00. January rows are the first business day of the year (close unchanged: 15:00, then 15:30 from 2016-08-01). Other rows follow the library’s CSAT offset, which also moves the close (16:00, then 16:30). The last of those non-January rows is 2020-12-03. Years 2021–2026 have only the January late open. That stop was not confirmed with KRX. The 2021 CSAT day and 2025-11-13 were not added: the Korea Exchange holiday and notice pages fetched in this run (`https://open.krx.co.kr/contents/MKD/01/0110/01100305/MKD01100305.jsp`, `https://global.krx.co.kr/contents/GLB/03/0302/0302010000/GLB0302010000.jsp`) returned page shells with a year picker and no dates, and the Korean notice pages were not reachable in a usable form.

`https://open.krx.co.kr/contents/MKD/01/0110/01100305/MKD01100305.jsp` and the KIND market calendar were fetched in the 2026-10 snapshot. Both were shells with a year picker and no holiday dates in the response. Bloomberg-confirmed KRX closures are `secondary-confirmed` (tier B), not `official`. The 2027 full closures and 2026-12-31 are `official` from the Global KRX holiday list.

## Pages that returned dates

NYSE 2026–2028, Nasdaq Trader 2026, JPX 2026–2027, SSE English 2024–2025, SSE notice for 2026, the nine HKEX cancellation notices listed above, HKEX circular CT/166/2025, and the CME investor press release for 2025-01-09 were fetched and parsed on 2026-10-11. Live urllib of the CT/166 PDF returns binary (phrase/date checks do not parse it); the circular body was read through a PDF text extract. On 2026-10-14, WebFetch retrieved CME Clearing Advisory 18-474, the 2021/2024/2025/2026 Good Friday clearing advisories, Mondovisione CME-release mirrors for 2001-09-11, 2001-09-12, 2004-06-11, and 2007-01-02, the IBTimes and Fox Business stories, CNBC 2015-04-03 (and the 2015-04-02 preview), Wayback copies of the 2021-04-05 and 2023-04-07 MarketWatch stories, the CNBC 2026-04-03 jobs wrap (no halt clock), and the SIFMA 2026 Good Friday press release (and its Mondovisione mirror) stating Globex equities close 8:15 a.m. CDT. Direct urllib of `cmegroup.com` in that run returned 403 (Akamai scrape block). The 2021 Good Friday `.xls` returned 500 then 403; CFTC `rul122906cme001` 404. A later `refresh` re-check is stored in `data/exchange_calendar/fetch-log.json`. On the prior re-check the two SSE URLs timed out during the TLS handshake. Official SSE rows from the earlier successful fetch were kept, and the timeout is listed in `metadata.json` `open_items`. The other snapshot URLs still returned the expected phrase.

## What this file does not claim

HKEX typhoon history starts at 2016-08-02. Before 2016 no typhoon notice was fetched, so the dataset has no typhoon rows for those years and cannot be used to say the market traded through pre-2016 typhoons. Between 2016 and 2024 only the fetched notice dates are in the dataset.

Lunch breaks are not in the dataset. Partial HKEX weather sessions that the libraries only mention in comments are not in the dataset. CME hours are CME equity index futures (Globex) only, not a full product calendar; interest-rate, FX, and crypto futures must not use these rows until a product column exists. `secondary-confirmed` means the two library implementations agreed, a fetched news article cites the exchange notice, a fetched Mondovisione copy of a CME release, or a licensed Bloomberg settlement calendar confirmed an existing unverified full closure. It does not mean the exchange website was read for that historical date.
