# RippleRisk AI progress

## Local preview

Run from the project folder in PowerShell, then visit http://127.0.0.1:8501.

```powershell
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.headless true --browser.gatherUsageStats false
```

## Completed and checked

| Area | Result |
| --- | --- |
| Data | 10 Indian stocks across 1,730 dates in 2019–2025. Nifty Auto has 17 missing closes. |
| Evaluation | Compared a constant rate, logistic regression and random forest on earlier years and tested on 2025. See STUDY.md. |
| Graph | Eight hypothetical links with adjustable shock source and size. Exposure follows the strongest path. |
| Simulation | 3,000 paired paths, joint five-day historical blocks, seed 42. The price response is an assumption. |
| Dashboard | Portfolio controls, percentile chart, supplier diagram, historical comparison, model results and scenario CSV. Holdings stay in the session unless downloaded. |
| Checks | 26 tests passed locally. Streamlit checks included BSE search, chart navigation and persistence of edited holdings. Server health check passed. GitHub workflow prepared locally only. |

## Reproduce the example

Leave ₹100,000 in each company. Choose MARUTI, 40% production cut, 25% price response and 20 sessions. The immediate modeled drop is ₹10,000 for MARUTI, ₹2,500 for MOTHERSON and ₹1,500 for BOSCHLTD. The resulting ₹14,000 total is an invented scenario. Setting the cut to zero removes the entire drop. Market volatility still remains.

## Public release review

- Verify each supplier link from dated filings and keep unknown sales shares separate from invented scenarios.
- Review price redistribution rights before publishing data, model outputs or downloads. Verify benchmark dividend treatment and exchange calendar.
- Test the design on desktop and mobile browsers, keyboard navigation and contrasting themes. Run hosted CI and review dependency security and hosting privacy.
- Keep the model exploratory. No reliable alert threshold has been demonstrated.
- Complete the report, presentation and viva guide. Obtain Aadi's approval before publishing or deploying.
## Phases 3.1 to 3.3 | 23 December 2026

The local snapshot preserves 9,985 source rows in 7,345 directory entries. The active filter covers 5,603 equity records across NSE and BSE, including 14 alternate classes. Five active rights records are separate. All records also includes funds, historical suspensions and three active BSE records without usable ISINs (523031, 710012, 531562). Those three have provisional sector labels but cannot be linked to trades by ISIN. Counts refer to securities, not unique issuers. They do not establish that every currently listed share has been independently verified.

### Classification coverage

| Label source | Active records |
| --- | ---: |
| NSE Indices Total Market and SME Emerge | 1,278 |
| TradingView India, matching ISIN | 4,109 |
| Yahoo Finance, ticker and normalized company name | 17 |
| Secondary list with BSE code and name check, provisional | 167 |
| Business description, provisional | 25 |
| Alternate class matched by issuer and name, provisional | 5 |
| BSE code review, provisional | 2 |

All 5,603 have a working label. The 199 provisional matches require further review. Provider taxonomies differ. For example, Finance and Financial Services can appear separately. Do not combine them into training labels without a reviewed crosswalk. See data/sector_review.csv for business-description evidence and data/directory.csv for source, index sector, vendor sector and industry.

Source files include [NSE main](https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv), [NSE SME](https://nsearchives.nseindia.com/emerge/corporates/content/SME_EQUITY_L.csv), [BSE](https://www.bseindia.com/corporates/List_Scrips.html), [NSE suspension reports](https://www.nseindia.com/regulations/listing-compliance), [Total Market](https://www.niftyindices.com/IndexConstituent/ind_niftytotalmarket_list.csv), [SME Emerge](https://www.niftyindices.com/IndexConstituent/ind_niftysmelist.csv), [TradingView](https://www.tradingview.com/markets/stocks-india/market-movers-all-stocks/) and the [secondary company list](https://github.com/rupak-sarkar/screener_view/blob/main/BSE%20NSE%20MasterEquity%20list.csv). The latest refresh used a saved copy of BSE suspended records after HTTP 403. NSE suspension files are pinned to December 2026. Review newer releases manually.

### Price history

The 100-calendar-day collection contains 68 trading dates per venue from 15 September to 22 December 2026. 5,483 equities have at least one positive-volume close. data/gaps.csv identifies 120 without matching trades. data/unmatched_trades.csv contains the two Bosch rows with an older or conflicting identifier. Do not join across identifiers without verified corporate-action evidence. data/closes.parquet stores raw daily data by exchange and ISIN and includes other instruments in the exchange files. Filter against the directory first. The 218 adjusted histories for 2019–2025 remain a separate fixed simulation sample.

### Automatic refresh

On app use, the first run after 7 pm India time checks for newer files in a background thread if needed. The app must be running and rendering a page. It does not install a Windows job. A later interaction displays the refreshed data. Closed days, delayed exchange publication and network errors can leave the last closing date unchanged. To retry manually run:

```powershell
.\.venv\Scripts\python -m src.refresh
.\.venv\Scripts\python -m unittest
```

The refresh fetches missing recent daily files, NSE and BSE lists, Nifty lists and TradingView classifications. The supplemental community table, manual research, Yahoo fallbacks, historic suspension reports and simulation dataset are fixed reference material. Check data/coverage.json, the CachedSources column, both gap files and per-exchange date counts after refresh. No holdings go to market data providers. Check data rights before public use.

### Template integration

Use the directory, coverage and recent-history fields as the data contract for future designs. Preserve source labels, last trade dates, hypothetical scenario warnings and missing-data states in any replacement UI.

## Local API and database

FastAPI and SQLite are available alongside Streamlit. All 31 tests passed, including temporary database rebuilds and hypothetical simulations. See [API.md](API.md). Figma integration and account security remain open.
## Company disclosures

The Supplier map defaults to 15 disclosed relationships covering 11 companies. Four H1 FY2026-27 shares were checked against the Lumax Auto Technologies presentation on PDF page 26. The LIL abbreviation is defined on page 39. Gabriel India pages 102-103 and Lumax Industries page 121 establish historical relationships. TVS and Mahindra are mapped to the vehicle manufacturers in the automotive context. The map omits ambiguous post-reorganization Tata entities. These are selected disclosures, not complete supply chains. Historical links stay separate from the eight simulation assumptions. All 34 tests passed.

## Cross-sector portfolio connections

The supplier map now has 21 links across 20 companies. Six historical contract announcements from BHEL, Suzlon and TCS are recorded with sources in data/contract_links.json. The historical evidence includes contracts at group level and does not confirm ongoing supply or imply revenue percentages. Choose a focus company to check holdings in the dashboard or use the API. A Maruti test confirmed a holding reached through two routes is counted once. All 37 tests passed.
## Cross-phase review - 23 December 2026

The expanded archive supersedes earlier coverage figures. Each exchange now has 137 dates from June 8 through December 22. Of 5,603 active equities, 5,501 have a trade in the archive, 4,955 traded on the latest date and 102 lack matching prices. Directory filters separate latest-session and missing-price records. Refresh checks both exchanges individually and restores replaced output files on a replacement error.

See STUDY.md for the separate 2026 follow-up. No new model was promoted. Portfolio test compares losses and drawdowns with and without the shock. Supplier map flags shared customers without adding overlapping balances. API.md documents response changes. All 45 tests passed, including portfolio isolation, temporal feature checks, downside calculations and exchange coverage guards. The testing client reports an HTTPX deprecation warning. Public deployment, authentication and data rights remain open.
## Expanded research and company map

The local dashboard includes six exploratory model comparisons and a business area filter for 32 disclosed links across 30 companies. New disclosures cover automotive, telecom and defence. Five historical sales shares are available, including the Endurance FY2018-19 consolidated sales share. Subros procurement percentages use a different denominator and were left out. Company-level names may represent group relationships. See data/contract_links.json and data/disclosures.json for sources. All 50 tests passed. The HTTPX test-client deprecation warning remains.

## Local research release, 23 December 2026

The dashboard now has ten pages. The local API supports watchlists, screening, linked announcements, historical allocation comparison, PDF export and score explanations. The browser client has passed integration checks on localhost. The Figma design is pending.

The 218-stock study uses 34,662 observations on 159 dates. Its validation winner reduced 2026 Brier error by 0.00259 relative to a fixed rate. A 40-date block bootstrap interval includes zero. No alert crossed 50% for this model. All parameters and per-stock contributions are available under models.

All 69 Python tests and the ten-page Streamlit check passed locally. Forty API reads across three clients succeeded. See documentation/benchmark.json and documentation/http-benchmark.json for timings. The test client reported a deprecation warning. Public release remains pending.

## Figma integration, 23 December 2026

The [connected React dashboard](http://127.0.0.1:5173/) runs on a separate loopback server, sharing the existing SQLite store. See [the setup guide](frontend/README.md). The imported original ZIP and Streamlit dashboard remain separate. The integrated server uses saved snapshots and a local research guide. It omits simulated login, synthetic company fundamentals, fictional index prices, and automated trading alerts.

The initial concurrent load exposed a SQLite thread-affinity failure in the FastAPI session lifecycle. Each request now has its own connection that can move between the request's worker threads. The Python suite includes a regression test and passes all 73 tests. The frontend export passed 19 tests, type checking and a production build. Browser checks included a five-stock portfolio draft, simulation, report download, research and ISIN lookup.

## Local account milestone

Email/password registration, login, logout, session expiration and account-owned portfolios/watchlists are implemented for the integrated React web server. The isolated two-account test passed, including denial of cross-account reads, edits and deletion. The frontend passed its 19 tests, TypeScript check and production build. The running server returned HTTP 401 to unauthenticated portfolio and watchlist requests. Google sign-in, email recovery and hosted authentication remain pending.


## Exchange portfolio milestone

The approved Figma interface supports an exchange portfolio with ISINs, share counts, entry costs and one saved close per holding. Incomplete valuations are identified and blocked from whole-portfolio calculations. Browser verification covered Reliance at INR 1,235 per share, a two-stock allocation comparison, a PDF download and Monte Carlo. The real filing view can filter corporate-action notices and other event types. Historical supplier links and the multi-sector study are available on the connected research screens. A local assistant summarizes account portfolio coverage and concentration.

The existing 218-stock model was evaluated at a fixed 10% daily review budget using the saved 2026 outcomes. Precision was 34.31% versus 27.84% for the constant ranking. This captured 12.44% of the events in the historical sample. The previously reported longer-block confidence range for Brier improvement still includes zero. An online SQLite backup passed its integrity check and remains private under .local/backups.

## Private integrations milestone

Configured integrations now cover Google sign-in, verified-email password recovery, opt-in threshold emails, Upstox equity and index snapshots, and a local Ollama model. Account-provider tests use stub delivery and Google responses. No real provider credentials or mail are required for local operation or testing.

Data Sources & Coverage now reconciles the saved archive and exports missing and provisional records for review. NSE's archive calendar supplied 1,118 matched action rows. BSE's calendar returned HTTP 403 and its available filing notices remain linked. The app displays calendar ex-dates separately from raw closes. Portfolio research also supports tracing one or two levels of disclosed supplier relationships to the current holdings.

## Private setup follow-up

The BSE public calendar UI provided the full archive-period CSV even though its standalone endpoint returned HTTP 403. The import matched 1,880 BSE actions and skipped 54 unmapped rows. The user no longer needs to supply a calendar file for this period.

A local Windows task is registered for 19:25 IST. The secure PowerShell setup prompts apply provider configuration from the current Windows account. The frozen 22 December model evaluation reports one of the twenty required later sessions, so the future check remains pending.


## Local assistant and header verification

Installed the checksum-verified Ollama Windows runtime and Qwen2.5 1.5B Instruct. Real local inference succeeded, including the authenticated assistant endpoint using an isolated test account and fictional holdings. The dashboard is started with the private model configuration. Google, SMTP and Upstox credentials are still needed for their live integration tests.

The account header no longer displays an email address or a permanent saved badge. The save action appears only for dirty workspaces and a successful confirmation clears after 2.5 seconds. The account email remains available in Profile. An isolated browser test verified all three behaviors, and the frontend build passed 20 tests.

## Kotak Neo private market-data integration — 24 December 2026

Google sign-in and Gmail SMTP authentication were successfully tested with locally encrypted credentials. Kotak Neo is the configured read-only quote source. The 24 December coverage audit queried every mapped active listing using batches of at most 40 instruments. NSE returned 3,238 positive quotes across 3,248 listings. BSE returned 4,849 positive quotes across 4,885 listings, of which four were absent from Kotak's instrument master. All 8,087 positive quotes carried same-day provider timestamps. The 42 listings without positive quotes and four unmapped BSE listings remain in the directory with unavailable provider prices and any saved exchange close. The full listing-level audit is saved privately at `.local/kotak-quote-coverage.csv`.

The Stock Explorer and Screener request live quotes for each visible page every 30 seconds, including both exchanges for dual-listed companies. Stock research offers on-demand daily OHLCV history for up to two years, with date range selection, a chart and CSV export. History requests use 90-day windows, cache completed windows, and report a partial range if a subsequent window fails. Broker service interruptions and rate limits can restrict historical coverage. Saved exchange closes and adjusted model histories retain their original data provenance.

## Private research improvement pass

Regime-aware and relative-signal models were compared with the frozen tracking configuration using outcomes completed before each validation year. The 2021–25 mean Brier error was 0.20820 for the selected challenger versus 0.20902 for tracking. On the reviewed 2026 sample, Brier error fell from 0.19927 to 0.19828 and average precision rose from 32.58% to 32.63%. Calibration error fell from 1.97% to 0.51%. The paired 40-session interval for Brier improvement spans -0.00048 to +0.00251. No model promotion or automatic forecast alert threshold change was made. The dashboard now displays this comparison with calibration bins.

Four issuer-documented relationships extend the historical network to 36 links, including Tata Steel Europe and TCS, IOC and L&T, BPCL and L&T, and Union Bank and Infosys Finacle. Portfolio comparisons now report historical daily 95% VaR and expected shortfall. Rule-based news event tags include cyber incidents and credit upgrades. The assistant supplies factual evaluation metrics directly and includes priced portfolio subtotal and sector concentration when requesting local-model explanations.

Google linking is now initiated through an authenticated profile, same-origin request, PKCE and one-use state. The callback checks that the original initiating session remains valid and that the Google verified email matches the existing account. Existing accounts retain their saved data. The login chooser remains available. Gmail accepted a one-time delivery test addressed to the configured sender, and an online SQLite backup passed integrity verification. The 79 backend regression tests and 20 frontend tests passed. The quote audit is visible in the coverage view and the research report and presentation reflect the updated results.

### Latest exchange reconciliation and overnight continuation

The second 24 December reference refresh returned 5,607 active equities and 8,141 venue listings. All active equities have sector labels after reviewing two newly unmatched issuer names. The official closing archive remained at 23 December because the 24 December close files were unavailable before the scheduled post-close task. The refreshed filing feeds reached 15:50 IST on 24 December. The follow-up quote audit obtained 3,250 of 3,253 NSE prices and 4,853 of 4,888 BSE prices, for 99.53% coverage, with 35 matched instruments lacking a positive quote and three BSE listings lacking a provider instrument. All listings remain searchable. The daily script now refreshes the quote coverage audit atomically after the market reference refresh. An interrupted audit preserves the last complete results.

The local HTTP check completed 60 successful requests with six workers, a median of 95.6 ms and p95 of 428.0 ms. Unauthenticated provider and account endpoints returned 401, an unexpected host returned 400, and security headers were present. Headless desktop and 390-pixel mobile checks verified login, dashboard, stock search and page width. The challenger explanations are frozen from the same 22 December adjusted panel and can be compared when twenty subsequent sessions become available. One subsequent archive session is currently available. The updated PDF and eight-slide presentation are in documentation; their rendered pages and slide package validation passed. The device-only overnight continuation is scheduled, subject to computer availability and service usage limits.

Remaining external or manual checks include the refreshed historical range during intermittent Kotak service interruptions, independent future model outcomes, primary verification for further provisional sector labels, actual inbox receipt of the SMTP test message, and a real Google linking flow initiated by the existing account owner. Public deployment remains deferred.

## Overnight private development — 25 December 2026

The official closing archive now covers 247 sessions on each exchange (26 December 2025 through 24 December 2026). The active directory retains 5,607 equities and 8,141 listings. The local API verified 5,519 equities with matched archived trades, 4,935 with a latest-session trade, 194 provisional sector labels and 88 with no matching archival trade. Zero invalid prices or duplicate quote keys were found. Eight issuer disclosures improved sector provenance. The last complete Kotak audit remains 8,103 positive quotes (99.53%). The actual Windows task completed on 24 December at 23:53:54, result 0; next scheduled run is 25 December at 19:25. The larger archive also enables 60-session raw volatility and drawdown for 3,650 stocks.

Both NSE and BSE returned 61 daily Infosys candles over the requested 90-day window, and the persistent history cache returned identical data after clearing the in-memory cache. Filing history now retains matched records, imports locally captured exchange feeds, supports literal company/excerpt search and displays observed close changes only when both requested session prices exist. The exchange feed refresh confirmed 1,974 NSE matched/current rows and 1,681 BSE matched/current rows. The supplier network now contains 38 disclosed relationships. Two later trading sessions are available for the independent model checkpoint; twenty are required.

TypeScript, 20 frontend tests and the production build passed. Actual desktop and 390-pixel mobile browser checks passed, with no page errors or horizontal overflow. The extended backend suite passed all 80 tests. A focused filing cutoff regression added after the main suite started still needs a separate run. The restarted loopback dashboard successfully served actual coverage, news and risk metrics during the overnight check. The last completed concurrent benchmark remains the prior 60-request run. The updated four-page PDF and eight-slide `documentation/RippleRisk-2026-12-25.pptx` were generated; the presentation package passed integrity/layout validation and rendered all eight slides.

Outstanding items are the focused filing cutoff regression and updated load test, 38 broker quote gaps, primary sector verification for 194 equities, archival matches for 88 equities, earlier corporate-action calendar coverage restricted by source access, future independent model outcomes, and actual user verification of email receipt and same-account Google linking. Public deployment remains deferred. The execution host interrupted the overnight final verification and resumed after the requested morning deadline.


## Final private development review — 25 December 2026

The official raw-close archive now contains 496 trading sessions per venue from 26 December 2024 through 24 December 2026. All 5,607 active equities have assigned sector labels and 5,530 have matched historical trades. The 77 remaining historical gaps stay searchable with unavailable values. Fifty sector labels were upgraded from provisional in this session, including 49 additional issuer-disclosure reviews and one exact BSE quote-header ISIN match. There are 144 provisional labels remaining. The official BSE bulk verification returned HTTP 403; the application preserves source attribution and a bounded weekly verification attempt will resume when the public endpoint is available. No inferred source verification was applied. Source evidence is linked from stock research.

The complete 24 December Kotak audit retained 8,103 positive prices among 8,141 listings, for 99.53% coverage. The 38 gaps were rechecked and no additional positive prices or instrument matches were returned. The audit confirms that all returned quotes carried 24 December timestamps. Data review exports broker gaps, archive gaps and provisional sector labels. The imported corporate-action calendar records span 8 June to 30 December for NSE and 8 June to 23 December for BSE. Earlier actions may be incomplete because official full-period calendar access was restricted. Adjusted research data remains separate from raw close observations.

Two further model challengers were evaluated using date-purged annual validation. Recent-outcome weighting achieved 0.19803 Brier error and 0.38% calibration error on the already reviewed 2026 outcomes, versus 0.19927 and 1.97% for tracking. The original regime-plus-relative candidate still has the lowest 2021–25 validation error of 0.20820 and remains the selected challenger. Its paired 40-session confidence interval includes zero. The original frozen model stays active without forecast-triggered alerts. The nightly job checks 20 later official trading sessions, retrieves consistently adjusted outcomes only when eligible and reconciles the frozen overlap before publishing an independent evaluation. Two subsequent sessions exist so far.

The disclosed supply network now has 46 source-linked relationships, including four supplier disclosures for BSE-only O. P. Chains. The actual API verified tracing INR 10,000 of Hindustan Zinc holdings from this BSE-only issuer. Model Performance now shows actual model research for all workspace modes. The existing password account owner confirmed both successful Google linking and receipt of the real Gmail test. The local daily task remains scheduled at 19:25 IST, performs quote auditing only after both same-day closing files exist and maintains two rotating integrity-checked weekly database backups. The first rolling backup was created successfully.

The final full Python suite passed 86 tests and the frontend passed 20 tests, TypeScript and the production build. The loopback benchmark passed 60 of 60 requests with six workers, median 74.3 ms and p95 716.1 ms. Actual unauthenticated provider and delivery requests returned 401, unexpected Host returned 400 and the desktop and 390-pixel browser checks passed login, dashboard, stock search, quote review, filing search and independent model checkpoint, with no page errors or horizontal overflow. Zero invalid prices and duplicate stored quote keys were found. The final four-page PDF and eight-slide presentation reflect this snapshot. Remaining independent data availability and future performance are explicitly identified, and public hosting remains deferred.

The project is now tracked in the user's GitHub repository. The private Windows credential store, account database, backups, provider listing-level audit and logs remain local. The checked-in aggregate quote audit summary allows the report to be rebuilt for collaboration without those private records.

## Scheduled dependency resolution and GitHub maintenance

The existing daily Windows task now uses the built-in Windows PowerShell executable and runs at 19:25 IST on weekdays, with up to two 30-minute restart attempts for failed runs. Each normal market refresh rechecks broker quote coverage and the independent frozen-model checkpoint when both exchanges publish the day's closes. Monday maintenance additionally retries older one-venue archive gaps, rotates through unresolved BSE identifiers in bounded groups of ten, and attempts recent and earlier corporate-action calendar requests. Valid official CSV exports placed in `.local/corporate-imports/` are imported automatically. The first live calendar retry was unavailable at both exchanges and retained existing verified records. Both exchanges have exactly 496 matched archive dates, with zero one-venue dates to retry.

The locally enabled maintenance publisher calculates an aggregate status from the verified database, rejects invalid or duplicate prices, and preserves source calendar ranges, unresolved listing and sector counts, and model maturity. It shares the existing market refresh lock to avoid publishing during an archive rebuild. When automatic GitHub synchronization is enabled, only validated generated market files, official sector-review records and aggregate maintenance reports can be committed, using normal fast-forward pushes to the authorized repository. Unpublished source changes, pending staged edits, or collaborator advances defer synchronization for review. Provider environment credentials are excluded from Git child processes. The private repository marker enables the job on this Windows installation. The state report can be read at documentation/maintenance-status.json in the shared GitHub repository.

Focused checks verified actual local Git commits, conflict protection for another collaborator, exact input validation, source-denial handling, rotation of unresolved sector records, paired archive retries and the refresh lock. The stable PowerShell dry run verified mail evaluation without sending an email. The task is registered and ready with the next scheduled run at 19:25 IST.

## Hosted maintenance automation

The shared repository includes a weekday GitHub Actions workflow for public exchange archives, sector and calendar retries, issuer announcements and independent model outcome review. It validates and commits permitted generated data, retaining the previous verified snapshot when official sources are unavailable. A separate private Actions repository isolates the Kotak token and runs the read-only aggregate broker coverage audit at 19:55 IST. Only aggregate quote coverage can be published back through a separately scoped credential. Local account, alert and backup maintenance remains supplementary when the laptop is running. GitHub-hosted standard runners perform the public checks at 19:25 IST independently of laptop uptime.
## Prospective supplier validation

The local daily maintenance workflow now includes `src.prospective_suppliers` after exchange and model maintenance. `src.supplier_discovery` scans the saved NSE and BSE announcement snapshots, records supplier and disruption candidates with source metadata, and registers recent recall or production events. Event-link forecasts are frozen with the existing historical-frequency protocol and scored only after 20 complete benchmark sessions.

The current ledger contains 46 initial relationship observations, zero newly observed eligible events, zero prospective forecasts, and zero completed prospective scores. The zero counts are expected until a new qualifying disclosure or disruption appears after the initial inventory. The API endpoint `/api/research/prospective-suppliers` exposes the counts and completed results.

The local RAG layer now uses hybrid word/character retrieval with source and score metadata. It contains 211 passages and passed a fixed three-question retrieval check at 100% hit rate within the top four results (`documentation/rag-retrieval-evaluation.json`). A sentence-transformer embedding layer is optional; when configured it is blended into the same auditable retriever. The daily job refreshes the index after discovery and caches full PDFs when the optional `pypdf` dependency is installed.

Semantic RAG is now installed on this laptop: MiniLM-L6-v2 loads offline from
`.local/models`, with 384-dimensional cached normalized vectors and diversity
reranking. All 11 targeted tests pass. Five development retrieval questions
(including two paraphrases) found their expected sources within four results.
This replaces the earlier three-question smoke report; it is not held-out
validation. Local Ollama generation was exercised with source URLs. A causal
overstatement in its answer prompted stricter grounding instructions; broader
answer correctness remains an evaluation limitation, not a completed accuracy
claim. See `documentation/semantic-rag.md` for reproducible installation.

## CI and project completion audit

The failure notification corresponded to GitHub Actions run 52346761202.
The clean runner exposed missing discovery schema initialization, a test that
required private RAG files, and inconsistent quote-count expectations. The
full local run then exposed mixed Active/Suspended BSE listing handling.
Those issues are fixed; all five web tests pass after correction.
Frontend verification passes all 21 tests. A synthetic end-to-end supplier
pipeline test verifies event discovery, frozen forecasting and duplicate-safe
20-session scoring. Container and frontend checks now run in GitHub CI.

The original proposal audit is `documentation/completion-audit.md`. A trainable
two-layer directed PyTorch GNN and temporal no-edge ablation now run offline.
On 72 observations across four test events, graph Brier error was 0.24906
versus 0.23852 without edges. It is shown as an experiment, with no predictor
promotion. The container now builds frontend assets itself and excludes local
credentials and model files. Public deployment is still unprovisioned.

## Filing transfer, model guard and final deliverables

Five additional NHTSA Part 573 reports (23V855, 23V360, 24V697, 24E092,
24V739) matched their labeled component-manufacturer fields with page
provenance. The assistant's structured-field branch returned the correct name
and source in each case. Missing-field controls now reject NR, N/A, unknown
and not-reported names. These constrained checks do not measure free-form
language-model answer accuracy.

The graph experiment now includes an earlier-event validation guard and the
historical-rate comparator. The guard selects a mixing weight using no test
outcomes and reduces reviewed GNN Brier error from 0.24906 to 0.23878.
The historical-rate comparator remains better at 0.19816. The dashboard shows
all four specifications, and no neural model has been promoted.

The seven-page `documentation/RippleRisk.pdf` and twelve-slide
`documentation/RippleRisk-updated.pptx` include the revised results and
limitations. Every PDF page was inspected using Poppler renders. The deck was
reimported and all slides inspected with Artifact Tool renders; structural,
layout, font and native-table checks passed. Native PowerPoint execution was
not tested. The presentation and PDF skills guided source-preserving edits
and final visual checks. Deployment remains excluded by the user.

## Final remaining-check pass

The six initial live assistant outputs exposed component-name and negation
errors and an unsupported causal inference. Initial and intermediate outputs
are preserved. The final six-case replay uses five source-backed responses
and one free-form speaker-attribution response. Specific source guards fix
the observed failures. This is not a claim of general language-model accuracy.

The field sample now includes a sixth official report, 24V943, which matched
its manufacturer and page. Synthetic controls cover multiple manufacturers,
missing names, multiline text, corrupt PDFs and encrypted PDFs. Optional local
OCR recovered a field from a generated image-only PDF; OCR text remains flagged
for review. Ingestion records failures instead of silently dropping them.

A separate archive checkout and Python environment installed the declared
core and semantic requirements, downloaded three issuer PDFs and MiniLM,
indexed 211 passages and passed an offline semantic retrieval check. Temporary
accounts in that checkout passed real Chrome tests at widths 1366 and 390,
including full catalog and research loading, correct model labels, no page
errors and no page-level horizontal overflow. The main user database was not
used for those accounts. Event-level calibration diagnostics favor historical
event rates for both production and recall cases; no neural promotion occurred.

The final report has eight pages and the final presentation has thirteen
slides (`RippleRisk-final.pptx`). Poppler and Artifact Tool renders were
inspected. Structural and layout finalization passed. Deployment and actual
future market outcomes remain excluded.

The confirmed disruption research remains in `documentation/confirmed-disruption-study.md`. The extraction transfer tests and structured recall-field validation are in `documentation/new-filing-extraction.json` and `documentation/recall-field-validation.json`.

Mobile dashboard: stock columns stay readable in swipeable panels with pinned
company names; research and exposure tables have labelled scroll areas. Phone
inputs, chart sliders and assistant controls fit narrow screens. Forecast and
histogram values can be inspected without hover, and the price-chart selection
is bounded to valid observations. See `documentation/mobile-dashboard.md` and
the real Chrome regression results in `documentation/mobile-browser-check.json`.

Price-feed and completion correction: the public copy has no live NSE/BSE feed.
The owner requires true live quotes and rejected delayed substitutes. Free
public redistribution rights have not been verified, so this remains blocked
on a qualifying provider. The dashboard now makes unavailable feeds explicit;
settings distinguish real research from the demo and show unconfigured Google
sign-in. `documentation/outstanding-work.md` is the current detailed gap list,
including saved-close valuations/alerts, isolated-copy maintenance, account
persistence, external services, data coverage and research validation. It
supersedes broad earlier claims that all implementation work was complete.

Public login and refresh follow-up: the sharing script now reuses the isolated
public instance and retains its accounts across tunnel/server restarts. Committed
source updates preserve `.local`. A locked worker validates committed public
data/models from the expected GitHub repository, updates only changed files,
retains account tables during market rebuilds, and maintains public ledgers,
filing retrieval and configured opt-in saved-close alerts. Failed steps report
their state without exposing credentials. Rolling backups and a disposable
restore were checked. Open browser tabs compare revisions every minute and
retain unsaved edits when refreshing data. Ten focused backend tests and real
Chrome checks at 390/1366 pixels passed. Dedicated public Google/SMTP setup and
an ordinary-user Windows logon starter are supplied; real public OAuth consent
and sender authorization still need the owner. Free true-live redistribution
research is recorded in `documentation/live-feed-research.md`.

The public rollout retained all pre-existing accounts and workspace revisions.
Its first refresh completed market, prospective-ledger and RAG steps, verified
two public database backups, and exposed the updated login guidance. The public
retriever reports 211 passages with hybrid embeddings. All 126 backend tests,
21 frontend tests, TypeScript/build, and shared-refresh browser checks passed.
A full-suite Git subprocess interaction was fixed by isolating inherited Git
environment settings and using explicit subprocess working directories.
The optional Windows sign-in startup task is prepared but **not registered**:
automatic approval review requires explicit consent for reopening a public
tunnel at future sign-ins. Existing manual sharing and its refresh worker run
without that task. Google/email public provider setup still needs the owner.

The owner subsequently explicitly authorized Windows sign-in startup. The
`RippleRisk Public Dashboard` task is now enabled with an ordinary-user
interactive logon trigger. A manual task run returned result 0, reused the
existing tunnel, and the public health check remained OK. No private accounts
or provider settings were copied.

## Approved startup, newer filing formats and persistent PDF cache

The explicitly approved Windows sign-in task is enabled with ordinary-user
interactive logon. A manual launch returned result 0; a later check confirmed
it remained enabled and Ready. The dashboard and existing public tunnel were
reused. Startup occurs after Windows sign-in, so this is not permanent hosting.

Four additional official 2025 NHTSA reports had source labels fixed before the
first parser run. Two newer metadata layouts failed initially. The bounded
manufacturer-section parser now passes all four, including the missing-name
control; the earlier six cases still pass. These are regression checks after
the fix. Two rasterized official pages passed controlled OCR checks and remain
flagged for review. Source-page-supplied structured answers do not measure
retrieval or free-form generation. Original failures are preserved.

PDF downloads now validate before atomic replacement, retry damaged caches and
retain a complete old file after failed refresh. An isolated indexer reproduced
211 passages from three cached PDFs with downloader network access blocked.
All 132 backend tests passed. The existing 21 frontend tests and browser checks
remain the latest frontend evidence; no frontend code changed in this pass.

The four runtime/indexer changes were applied to the clean public instance.
Only its server restarted; the same public link remained reachable, all existing
public accounts and workspace revisions survived, and hybrid retrieval reported
211 passages. Private account data and provider credentials were not copied.

The report now has ten pages and the deck fifteen slides. Final artifacts were
reopened and rendered, package/layout checks passed, original table values were
preserved, and a disposable native table cell edit survived save/reopen. Native
PowerPoint application behavior remains untested. See startup-delivery-check.json.
Public Google authorization, a public email sender, permanent hosting and a
verified free true-live NSE/BSE redistribution source still need external setup.
Wider relationship/fundamental coverage and independent model/RAG validation
remain research work, alongside future observations.

## Broader data coverage, actual RAG validation and model transfer

Four primary annual reports supplied dated issuer business reviews. Eligible
active equities are now 5,743 after correcting CAMLIN-RE1 to a rights
entitlement. Seventy-six numbered rights instrument rows were corrected; four
issuer sector reviews raised classified equities to 5,722 and reduced unknown
sectors to 21. Existing verified labels were retained. A mixed-vintage raw
reference replay changed unrelated assignments and was discarded.

The raw-history audit scanned all 994 saved archives (497 sessions per venue).
The 79 missing-history equities had no exact-ISIN observation in that window;
no omitted positive-volume trade was found and no prices were filled. Provisional
sectors remain 164. The official BSE retry added none and stopped on HTTP 403.

The fixed directed GNN transferred to 114 supplier observations at six previously
reviewed disruption dates. Training labels ended before each test event, with
train-only scaling and three fixed seeds. The eight prior sample outcomes
matched. Event-weighted Brier was 0.20272 for historical rate and 0.23939 for
GNN; the baseline won production and recalls separately. Cluster uncertainty
and leave-one-event-out comparisons are recorded. No active/frozen forecast
model was promoted or changed.

Twenty RAG questions and source-page labels were frozen before the first live
retrieval/generation run. Four full annual reports expanded the corpus to
1,366 passages across seven documents. The baseline exposed annual-report
routing bypass and cross-issuer retrieval. Corrected routing, issuer/fiscal
scope, evidence wording and abstention guards now have regression tests.
Hybrid retrieval found eight of eight labelled pages; lexical found six. Four
absent-report controls now abstain, versus zero initially. The final full local
model run passed 18/20 narrow criteria, with two incomplete product summaries.
Manual review also caught unrelated repetition after an abstention; the last
generic guard passed seven focused tests and a separate actual-model follow-up.
This does not upgrade the frozen full run to 20/20 or prove general accuracy.

The full backend suite passed 139 tests. The original five retrieval smoke
questions still passed. The updated 12-page report and 17-slide deck preserve
the earlier findings and add the new comparisons, including failure limits.
Native tables, source metrics, reopened rendering and disposable cell editing
were checked; native PowerPoint application behavior was not tested.

A still-running Quick Tunnel lost its registration. The sharing script now
handles that failure, retains log paths, tolerates empty logs and records partial
startup state atomically for retries. A replacement encountered DNS propagation
delay, then public HTTP health returned 200. The updated isolated instance has
5,743 eligible equities and hybrid retrieval over 1,366 passages. All pre-existing
public accounts/workspace revisions survived; no private providers were copied.
A manual scheduled-task recheck remained enabled/Ready with result 0.

Exact Google OAuth and Gmail SMTP owner steps are in shared-login-setup.md.
Show-RippleRiskShareSetup.ps1 prints the current callback and provider flags
without reading secrets. Real public Google consent and email delivery remain
owner-authorized steps. Broader financial/relationship coverage, independent
held-out validation and actual future outcomes remain outstanding.


## 29 December: approved recovery UI, current closes and broader validation

The owner approved restoring Forgot password, removing the three long login
paragraphs, and explaining unavailable recovery after opening that screen.
Only those login UI changes were made. Four Chrome cases passed across phone
and desktop widths with configured/unconfigured provider fixtures; no email
was sent or public account created by that check. Frontend verification passed
21 tests, type checking and the production build.

Official NSE and BSE closes now reach 29 December. Eight public stock/venue
prices matched exact-ISIN archive rows. The public worker independently checks
archives every 15 minutes even when Git is unchanged or unavailable, retains
newer local closes against older Git snapshots, preserves reviewed sectors,
and rolls back failed publication/imports. Its target is a weekday/19:00 IST
convention, not a verified exchange holiday calendar or a true-live quote feed.

The generic complete-business-declaration reader fixes the Ahimsa PET and Vera
twine omissions without issuer/product hardcoding. The repeated actual hybrid
RAG run passed all 20 narrow criteria; six targeted repeats also passed. Three
new primary annual reports and ten questions were frozen before first use:
all three labelled pages were retrieved and ten narrow criteria passed. That
temporary corpus contains 2,128 passages; production remains 1,366 across seven
documents. These small convenience checks do not establish general accuracy.

Three additional primary-source sector reviews bring issuer-reviewed coverage
to 63. The final exact-ISIN audit covers 996 archives: 18 active equities remain
unclassified and 78 have no archived trade observation. No prices were imputed.
A fixed one-observed-session timing delay changed 6 of 114 model labels; the
historical-rate baseline still beat GNN for production cuts and recalls. No
active or frozen model was promoted.

Two natural image-only pages exposed OCR spacing and monetary punctuation
failures: the preserved strict score is 0/2, with review required. A separate
manually verified Woodsvilla financial pilot records four fields, explicit
hundreds-of-rupees units, source pages and conservative review-time knowledge
bounds. It is not connected to active/frozen models and never infers total debt.

All 157 backend tests passed. The twelve-page report and seventeen-slide deck
were regenerated, rendered and checked against recorded metrics; twelve native
tables survive reimport and disposable cell editing. Native PowerPoint itself
was not tested. See dec29-price-rag-followup.md and dec29-followup-release.json.
Google OAuth, actual public SMTP delivery, permitted true-live data and stable
hosting still require provider/owner setup; broader independent validation and
future observed sessions remain outstanding.


## OCR, coverage and supplier holdout; public providers verified 30 December

The pinned English recognizer passed three newly labelled original scan pages
on its first run (3/3 versus 1/3 bundled). A generic numeric-only crop retry then
repaired the remaining cash punctuation regression without changing digits,
sign or decimal places; original readings/confidences remain recorded. Both
known scans now pass, while the historical 0/2 baseline remains unchanged.
Unreviewed OCR is quarantined from automatic RAG indexing; mixed PDFs keep
native pages searchable and failed OCR cannot admit partial scans. Five small
convenience pages do not establish general OCR/table accuracy.

Two further issuer annual-report business reviews (Sihora and Infra) raise
reviewed labels to 65 and reduce unknown sectors to 16. The exact-ISIN audit
still finds 78 missing histories across 996 archives; no prices were imputed.
Three visually verified Sihora cash/assets/equity records with explicit lakh
units expand the financial pilot to seven records across two issuers. Review
timestamps exclude them from earlier backtests; active/frozen models are unchanged.
TMT DNS and Carnation HTTP 406 failures did not trigger label promotions.

The fixed supplier-holdout logistic check excludes every test issuer from all
earlier completed-label training rows: 114 observations, nineteen suppliers,
six reviewed events. Historical rate remains best for production and recalls:
overall Brier 0.20040 versus 0.21603 price/kind and 0.21601 with recorded links.
This is not new-event/prospective evidence and does not retrain the GNN.
All 167 backend tests and the generated-scan manufacturer check passed.

Following the owner's explicit priority order, public OAuth/email setup was
completed before the document/GitHub/dashboard release. A separate public Google
client was created; the owner rotated its secret and disabled the superseded
one. The rotated configuration is saved only in Windows-user-encrypted public
settings. Real authenticated account linking and Google-only returning login
passed. New-Google-user direct entry passed the isolated account-provider test.
Password-first registration is not required for a new Google identity.

The owner created a separate Gmail app password and entered it into a hidden
local prompt. The initial Windows PowerShell module-load failure was corrected
by launching the bundled PowerShell 7 host after a dummy encrypted round-trip
preflight. No private provider settings were reused. A unique SMTP test and an
actual recovery message both reached the owner's real Gmail Inbox. No reset
link was opened and no password was changed. Public Google/email/password flags
are all true; existing public accounts and workspace revisions survived restarts.
The 12-page report and 17-slide deck are updated with scoped results and limits.
Remaining owner/service needs are a permitted true-live public feed, deferred
stable hosting and physical device checks; future observed sessions must elapse.


Final rollout validation found and reproduced a maintenance skip after release
files were copied ahead of sync. Snapshot changes are now distinct from file
copy counts, and trigger dependent discovery/RAG/opt-in alert jobs once. An
unchanged snapshot clears the flag. Real Git-copy and dispatch regressions cover
the failure. A public announcement follow-up found no eligible new candidates:
46 baseline observations, zero forecasts/results. No future labels were fabricated.
The Windows sign-in task also cold-started the public server with Google/email
settings and retained the same tunnel, all accounts and workspace revisions.

The final post-fix full backend suite passed 169 tests. Provider setup now fails before secret entry if encryption/storage modules cannot load, and its guide uses the current PowerShell host.

## Third-part issuer and manufacturer expansion — 30 December 2026

- Verified Bhavik wholesale polymer activity from its official annual report and exact ISIN from official results. Current classifications: 5,728/5,743, 66 issuer reviews, 15 unknown, 164 provisional; 78 histories still unmatched across 996 archives. Two inaccessible issuer sites remain unresolved.
- Froze new-issuer OCR labels before recognition: English 1/2, bundled 0/2. Preserved joined-spacing and page-number failures; neither scanned page entered retrieval or financial features. Added reusable first-pass overwrite protection and regression tests.
- Six fresh Bhavik RAG criteria passed with manual factuality/abstention review. Added 391 native passages: eight production documents, 1,757 passages. Known-case rerun is recorded separately.
- Froze four additional Toyota recall dates before evaluating outcomes. 76 observations per timing alignment; historical rate beats fixed price/kind logistic at both original and one-session-delayed anchors. Unknown component links excluded; no deployed/frozen model change.
- Report, slides, full-suite verification and public account-preserving release are updated with scoped results; delivery evidence is in documentation/phase3-release-check.json.

- Final rollout follow-up: all 171 backend tests and 21 frontend tests passed; TypeScript/build and all three GitHub CI jobs passed. Official December 30 closes downloaded on both exchanges; 998-archive audit still leaves 78 histories and 15 unknown sectors. The expired temporary tunnel was replaced; existing Google callback and encrypted origin binding were updated and real Google-only login reverified. Added origin-only reuse support without another secret prompt. Prior SMTP/Inbox proof was retained without claiming a second message.

## Continued third-part OCR, coverage and validation — 30 December 2026

- Added three issuer-source reviews: Avishkar real estate (not merely proposed solar objects), Cityon share trading (not its similarly named IT business), and AVSL plastics manufacturing. Classified 5,730/5,743; 69 issuer reviews, 13 unknown, 163 provisional. Repeated 998-archive audit retains 78 missing histories with no omitted positive-volume match.
- Fixed joined OCR spacing using two-margin crop consensus with unchanged characters and negation boundaries. Added a hash/page/context-bound reviewed correction for the misread 60 to 09. Original values/confidence remain; no automatic scan admission or financial verification. Final seven-page phrase regressions pass; untouched AVSL cover passes both recognizers.
- Financial pilot now has 11 records from three issuers with mandatory standalone/consolidated basis. Original Woodsvilla standalone basis rechecked on scanned auditor page 36; Sihora basis on contents/auditor text. Four new Avishkar cash/assets values visually read from separate statement pages. Knowledge dates prevent earlier-model leakage.
- Preserved Avishkar automated 5/6 and manual label adjudication. Preserved new AVSL/Cityon first pass 4/6 and intermediate 5/6. Generic report-period scoping, business-declaration priority, explicit-note priority and specific-row/year handling repair both Cityon failures: final 6/6. Known bank still 20/20 with 8/8 labelled pages and 4/4 absent reports. Production: 2,851 native passages across 11 reports.
- Frozen 199-draw link-shuffle negative control reproduces original probabilities and retains event link counts. Recorded links Brier 0.22789, shuffled mean 0.22468, historical rate 0.20272; baseline still wins cuts and recalls. No model promotion or prospective claim.
- All 186 backend tests passed, plus 24 final focused OCR guards, 21 frontend tests, TypeScript/build and editable report/slide checks. First-pass failures, source limitations and remaining research are explicit in documentation/phase4-validation.md and phase4-release-check.json.
