# RippleRisk local API

For the integrated web build, run src.web:app on loopback port 5173. GET /api/workspace provides the active catalog and closing quotes. POST /api/workbook/history accepts holdings by ISIN and returns common historical values. See [integrated setup](frontend/README.md).

From the project root in PowerShell, start the service with the existing virtual environment.

```powershell
.\.venv\Scripts\python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Use [interactive docs](http://127.0.0.1:8000/docs) or [OpenAPI JSON](http://127.0.0.1:8000/openapi.json). The Streamlit preview remains on port 8501. A locally exported frontend can use VITE_API_BASE_URL=http://127.0.0.1:8000/api and run from localhost or 127.0.0.1 on port 5173 or 3000. An online Figma preview is outside the allowed origins.

## Frontend requests

All routes below are relative to /api. Send JSON request bodies. A validation error returns HTTP 422 and an unknown ID returns 404.

| Method and path | Usage |
| --- | --- |
| GET /health | Check snapshot date and reload_required |
| GET /data/coverage | Read active counts, source breakdown and date range |
| GET /stocks?q=RELIANCE&limit=25&offset=0 | Search names, ISINs and exchange codes. Use items[].id as the route key. Filters include exchange, sector, active_only and simulation_only |
| GET /stocks/INE002A01018 | Security details, source and history availability |
| GET /stocks/INE002A01018/history?series=NSE | NSE or BSE for raw closes. Use adjusted for the separate 2019–2025 study. Empty points indicate no matching trades |
| GET /sectors | Active counts by provider label. Taxonomies differ |
| GET /relationships | Hypothetical customer to supplier edges using NSE symbols |
| GET /models/performance | Saved evaluation only |
| GET /portfolios | List saved names and holding values |
| POST /portfolios | Create with name and holdings |
| PUT or DELETE /portfolios/{id} | Replace a saved portfolio or remove it |
| POST /simulate/shock | Calculate an immediate hypothetical loss |
| POST /simulate/monte-carlo | Return paired baseline median and stressed percentiles including day zero |

For a direct 10% fall in a holding worth INR 100,000, POST this JSON to /api/simulate/shock.

```json
{"source":"INE002A01018","holdings":{"INE002A01018":100000},"mode":"price_drop","shock_pct":10}
```

Expected loss is INR 10,000. Holdings are current INR values by ISIN, up to 100 entries. For supplier scenarios use production_cut and a response_pct assumption. Only the pilot customers have supplier links. For Monte Carlo add days (1–60) and paths (100–3000). All holdings need adjusted data. These simulations do not use ML predictions.

## Local data and privacy

The unencrypted SQLite file .local/ripple.sqlite3 is ignored by Git. It contains saved portfolios and regenerated market tables. Back it up before moving the project. Deleting it loses saved portfolios. The app is single-user with no accounts or authentication. Use demo data and keep the server on loopback. Do not publish it as-is.

Startup checks the dataset version. The existing refresh pipeline updates an initialized database after a successful refresh. To synchronize after manual data edits, run `python -m src.storage` in the virtual environment. Run `python -m unittest` for tests. API tests use a separate temporary database.
## Historical supplier disclosures

GET /api/relationships?dataset=disclosed serves sourced records. Omitting dataset preserves the original eight hypothetical links. GET /api/network/MARUTI?depth=2 returns direct customers and up to two supplier levels by NSE symbol. A company outside the sample returns an empty list. Each link includes the report period, PDF page and URL. A null share means unknown. A share of 0.10 means the customer accounted for 10% of the supplier's reported revenue during that period.

These snapshots span different years. Do not use them as a point-in-time graph, infer undocumented weights, multiply across periods or feed them into historical training without first verifying publication dates and comparable reporting scopes.

## Portfolio connections

POST /api/portfolio/connections with an ISIN source, INR holdings and depth of 1 or 2.

```json
{"source":"INE585B01010","holdings":{"INE872H01027":100000},"depth":2}
```

Returns the recorded paths and supporting source URLs for each holding. A direct link takes precedence for counting if both paths exist. The source, direct, indirect, no_path_found and outside_sample groups are mutually exclusive. The linked supplier total is unweighted capital, excluding the source. This endpoint follows customer-to-supplier links only. An unmapped source returns 422. Neither absence of a path nor historical connectivity establishes current risk. Contract evidence may link to a web page with a null page number.
## Follow-up evaluation and downside metrics

GET /api/models/research returns separate 2026 results. GET /api/portfolios/{key} retrieves one saved portfolio. POST /api/portfolio/connections adds shared_customers across the supplied holdings. Customer-level amounts overlap and cannot be added.

POST /api/simulate/monte-carlo adds downside.baseline and downside.stressed. Both use original initial capital. loss_frequency is the fraction ending strictly below that value. loss_p95_inr is the empirical 95th percentile loss. worst_5_mean_loss_inr uses exact 5% tail mass, weighting a fractional observation when needed. Negative loss means a gain. median_max_drawdown is the median largest proportional decline from a running peak including original capital. All quantities are hypothetical.
## Expanded comparison and business areas

GET /api/models/comparison returns the exploratory annual and pooled scores. Disclosed links now include segment. Network and portfolio traces only follow second steps in the same segment. A shared segment alone does not establish that two contracts were related or active together.

## Local frontend integration

Use [the client](frontend/rippleClient.mjs) from the exported project and [the schema](frontend/openapi.json) for request fields. Run the local preview on port 5173 or 3000. Use the same host spelling as the configured origin. Never embed an API token in the frontend bundle. The optional RIPPLERISK_API_TOKEN environment variable requires a matching Authorization bearer header, including for documentation requests.

```js
import { rippleClient } from "./rippleClient.mjs";
const api = rippleClient();
const results = await api.stocks({ q: "TCS", active_only: true });
const screen = await api.screen({ venue: "NSE", sort: "change_20", limit: 25 });
```

| Page | Request | Display rules |
|---|---|---|
| Screener | GET /api/market/overview and /api/market/screener | Show date per exchange. Multiply change fractions by 100 for percent. Keep nulls blank. |
| Announcements | GET /api/market/news | Filter by venue, isin, tone, event, or literal search q. Includes filing excerpts, rule-based labels, and adjacent unadjusted exchange close changes where both observations exist. |
| Saved lists | GET or POST /api/watchlists, PUT or DELETE /api/watchlists/{key} | Use a name and an ids array of ISINs. Confirm deletions. |
| Stock research | GET /api/stocks/{security_id}/explanation and /api/models/multi-sector | Display the date, benchmark and experimental status. A 404 can mean outside the sample. |
| Compare weights | POST /api/portfolio/analyze and /api/reports/portfolio | Send holdings keyed by ISIN and a fractional cap. Read the report as a PDF blob. |
| Model comparison | GET /api/models/challenger | Exploratory market-regime comparison, calibration, fixed review budgets, paired uncertainty interval and independent forward-evaluation checkpoint. |
| Live prices | POST /api/provider/quotes/batch | Signed-in same-origin request with up to 100 `{venue, isin}` listings. Display source and timestamp, retain unavailable prices. |
| Historical candles | GET /api/provider/history?venue=NSE&isin=...&days=90 | Signed-in, read-only daily OHLCV. Range 7–730 days. `complete: false` indicates an interrupted range. |
| Data quality | GET /api/market/quality | Exchange price validation, provisional labels, unavailable broker listings, quote timestamp recency and exportable review reasons. |
| Corporate actions | GET /api/market/corporate-actions?isin=... | Matched ex-date entries and the earliest and latest recorded ex-date per venue. |
| Link Google | POST /api/auth/google/link | Signed-in same-origin request returns Google URL and temporary state cookie. Callback requires a matching verified Google identity and an active initiating session. |

Display a retry action for network errors, a sign-in prompt for 401 and field validation messages for 422. Cancel stale searches with AbortController. Directory identifiers are lowercase isin in responses, while screener rows use ISIN. Keep BSE codes as strings. See frontend/verify.mjs for an executable example.
