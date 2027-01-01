# RippleRisk AI

## Integrated Figma frontend

Open the [React dashboard](http://127.0.0.1:5173/) or see [setup and data conventions](frontend/README.md). The Streamlit dashboard below is the original fallback.

RippleRisk is a local research dashboard for Indian equities. Search for a company, check when it traded, inspect disclosed supplier relationships and compare hypothetical portfolios. A separate experiment tests whether historical returns help rank future underperformance.

**Current limits:** the clean public sharing copy uses saved exchange closes,
not live NSE/BSE prices. Private broker, Google and email credentials are not
copied. [Outstanding work](documentation/outstanding-work.md) separates local
implementation, public configuration and research-validation gaps.

The public sharing instance now retains its own accounts across restarts,
backs them up, and checks committed public data for updates automatically.
See [sharing and refresh](deploy/free-sharing.md),
[public Google/email setup](documentation/shared-login-setup.md), and
[true-live feed findings](documentation/live-feed-research.md).

The [latest validation batch](documentation/phase9-validation.md) adds one
reviewed public report, cover/section retrieval fixes, explicit conflicting
business disclosures, a new scanned-filing test and two non-overlapping Suzuki
Motorcycle recall dates. Its eight-case repaired RAG replay is supervised
regression evidence; the service-available raw-source retry passed six cases.
Coverage remains 12 unclassified, 159 provisional and 77 missing histories.
No active model was promoted and no public live-feed permission was obtained.

The private integrated application includes account-owned portfolios and watchlists, Google OAuth, password recovery and opt-in alerts, read-only Kotak Neo quotes, historical equity research, an on-device research assistant and a source-linked company network.

## Run locally

Use Python 3.12. On a new machine, first run `py -3.12 -m venv .venv` and `.\.venv\Scripts\python -m pip install -r requirements.txt`. The project already has a configured environment on Aadi's machine.

Start the integrated dashboard with `.\scripts\Start-RippleRisk.ps1` from the project root. Open [RippleRisk](http://127.0.0.1:5173/) after the service starts. For an existing service, add `-Restart` to apply changed credentials or backend code.

The original Streamlit research interface can also be run locally.

```powershell
.\.venv\Scripts\python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open the [dashboard](http://127.0.0.1:8501). The optional [REST API](http://127.0.0.1:8000/docs) runs in a second terminal.

```powershell
.\.venv\Scripts\python -m uvicorn src.api:app --host 127.0.0.1 --port 8000
```

## Try a five-minute demonstration

1. Search for a company in Stock directory. Inspect the exchange identifiers, sector source and last trading date. In Screener compare one-session and 20-session changes. Exchange closes are unadjusted.
2. Check the original filing in Announcements. Automatic labels reflect wording and can miss context. Save companies in Saved lists.
3. Use Supplier map to trace a shared customer. A missing revenue share stays unknown. Run Portfolio test with a hypothetical shock and compare the same portfolio without it.
4. Use Compare weights to vary the allocation cap and export a PDF. Compare the [worked example](documentation/Portfolio-example.pdf) with the [input weights and results](documentation/portfolio-example.json).
5. Open Stock research and expand the evaluation. The 218-stock experiment measures relative underperformance. Model results covers the separate automotive benchmark.

## Coverage and evidence

The 25 December 2026 snapshot contains 5,607 active equities and 8,141 active exchange listings. All have sector labels, of which 144 remain provisional. The two-year official exchange archive includes 5,530 active equities over 496 trading sessions per exchange through 24 December 2026. A total of 4,935 traded in the last session. The Kotak audit returned 8,103 positive quotes across 8,141 listings, with all returned quotes dated 24 December. The historical supplier network records 46 disclosed links with source attribution. Missing prices stay blank.

The older [automotive study](STUDY.md) and the [multi-sector results](models/multi_sector.json) use different benchmarks. See the [project report](documentation/RippleRisk.pdf), [project history](PROGRESS.md), [API guide](API.md) and [demo questions](documentation/Viva.md).

## Reproduce the checks

Run these commands from the project root. The last two require a running API. The Node client uses a current Node.js runtime with fetch support.

```powershell
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python -m unittest
.\.venv\Scripts\python -m checks.ui
.\.venv\Scripts\python -m checks.benchmark
.\.venv\Scripts\python -m checks.http_load
.\.venv\Scripts\python -m checks.private_http_load
node frontend/verify.mjs
```

Run `python -m src.multi_sector` inside the virtual environment to rebuild the fitted parameters, predictions and explanations using the frozen research panels. It overwrites the corresponding model files. For an independent change of exchange snapshot, `python -m src.refresh` uses the network and updates local market files. Back up the previous snapshot first. `python -m src.announcements` refreshes only the feed snapshots. Check the dates shown for each venue after every refresh. Research results stay tied to their original panel.

## Privacy and public release

Keep the services bound to loopback. The integrated React and FastAPI build isolates saved workspaces by authenticated account and encrypts provider credentials for the current Windows user. The database and rolling backups remain private under `.local`. Exclude local databases, credentials, logs and personal portfolios from shared copies. The daily Windows task refreshes market data and maintains two weekly integrity-checked database backups. It also checks frozen-model evaluation readiness once new trading outcomes are available. Public deployment needs user approval, source redistribution checks, hosting security review and independent model validation.

### Automated dependency checks and GitHub collaboration

The existing Windows task runs at 19:25 IST on weekdays using built-in Windows PowerShell, with two restart attempts at 30-minute intervals if a run fails. It refreshes exchange files and checks broker quote coverage after both exchanges publish their latest closes. Monday runs additionally retry older one-venue archive gaps, rotate through up to ten provisional BSE sector records, attempt the official corporate-action calendars and import any official CSV exports placed under `.local/corporate-imports/` with names beginning `NSE-` or `BSE-`. Source failures preserve verified records and are retried at the next scheduled check.

The same task scans refreshed NSE and BSE announcements for supplier and disruption candidates. It records source URLs and detection times, registers eligible event-link pairs, and freezes a forecast for the 20-session prospective evaluator. The API exposes these counts at `/api/research/prospective-suppliers`. Run `\.\.venv\Scripts\python -m src.prospective_suppliers` to run the discovery and evaluator manually.

`documentation/maintenance-status.json` records current archive coverage, unresolved counts, aggregate quote coverage, calendar ranges and independent model-evaluation readiness. On the authorized local computer, `.local/auto-github-sync.enabled` enables automatic Git commits for generated exchange files, BSE sector reviews and aggregate maintenance reports. The job checks the expected repository and branch, uses a normal fast-forward push and defers if collaborator changes, unpublished user commits or unrelated local edits need review. Account databases, secrets, listing-level broker audits, backups and logs remain local. Run `python -m src.maintenance_sync --publish-only` to regenerate the status without committing or pushing.

## Original project notes



### First experiment

Run `python ripple.py --shock 40` with Python 3.10+ and `python -m unittest` to check the calculations. All names, holdings and coefficients are fictional.

Each arrow points from a customer to a supplier. Multiply the production cut by the assumed fraction of sales tied to each customer along a path. Keep the strongest simple path per company to avoid counting overlapping routes twice. This ignores cumulative effects, substitution and timing. The result is an exposure score, not a probability or return. The portfolio summary measures how much capital is connected to the shock. It does not estimate losses.

## Proposed pilot

1. Start with listed Indian automotive companies and suppliers. Find one dated disruption announcement, an earlier filing naming the customer, and adjusted closing prices for the supplier and its sector benchmark. Save document links, publication timestamps, page numbers and supporting quotes. Record missing shares as unknown. Exclude links first disclosed after the shock.
2. Reconstruct the graph as known at each announcement. Include all eligible firms with price coverage, including firms with no documented connection. Flag missing evidence separately. For each firm, compare its cumulative return with its sector index from the last close before public disclosure to the 20th trading close after disclosure. Label a shortfall greater than five percentage points positive. This measures relative performance, not causality.
3. Audit independent events, positive labels and coverage by year before training. If events are sparse, publish case studies and expand coverage. A single disruption cannot validate a forecasting model.
4. Keep entire events together, train on earlier events and reserve later ones for testing. Drop training windows overlapping test dates. Compare pre-event correlation, fixed graph rules, a random forest with and without graph features, and eventually a graph neural network. Report prevalence, PR-AUC, precision, recall and calibration on identical test cases.
5. Evaluate LLM extraction against manually reviewed relationships and require source citations. Add portfolio loss simulations only once return assumptions are documented and tested separately.
## Day 1 market-risk baseline

Run from this folder in PowerShell using the project environment.

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m src.data_collection
.\.venv\Scripts\python -m src.train_model
.\.venv\Scripts\python -m unittest
```

Skip collection to reproduce the saved dataset. Yahoo Finance adjusted closes via yfinance cover 2019–2024 for ten selected Indian auto stocks and ^CNXAUTO. There are 1,481 stock dates and 1,466 benchmark observations. No forward filling. Correlation requires at least 50 paired daily returns in 60 sessions.

The pooled forest uses 5- and 20-session returns, 20-session daily volatility, 20-session excess return and 60-session benchmark correlation. A positive means the next 20-session stock return falls more than five percentage points below the benchmark return. Training labels must end before 2024. Testing uses 2024 observations with known outcomes. Windows overlap, so rows are not independent. See models/evaluation.json for results at a fixed 0.5 alert threshold and a constant training-prevalence probability baseline.

This is a historical experiment on a handpicked sample. The eight links and sales shares in data/relationships.csv are invented for simulation only. Testing contagion requires the dated evidence described above.


## Interactive dashboard

See [PROGRESS.md](PROGRESS.md) for launch instructions, a worked scenario, checks and remaining release work.

## Exchange data

Read [phase 3 coverage](PROGRESS.md) for listing sources, daily updates, classifications and gaps. The exchange closes and the adjusted simulation data have different time windows.

## Local backend

See [API.md](API.md) for FastAPI startup, SQLite storage, browser integration and request examples.

## Automated cloud maintenance

The [cloud market workflow](https://github.com/aadi-mehta17/RippleRisk-AI/actions/workflows/cloud-maintenance.yml) runs on GitHub-hosted Linux runners at 19:25 IST on weekdays, even when this laptop is offline. Mondays include additional sector and corporate-action checks. Verified generated market data and aggregate status are published to the shared repository. Failed official source requests retain prior verified records. The independent model checkpoint runs when future outcomes are available.

A separate private repository handles the Kotak audit at 19:55 IST, with a 12-minute weekday job limit. Its broker credential is encrypted in GitHub Actions. A repository-scoped publishing credential enables aggregate-only updates to the shared repository in `documentation/broker-audit-cloud-status.json`, with the dated quote summary updated only when trade dates support it. The local installation imports verified automated data when it starts and can perform supplementary provider, alert and backup tasks at 20:45 IST when cloud maintenance is enabled. Private accounts, passwords, email credentials and database backups stay on the laptop. No dashboard hosting is required for these checks.

Public standard GitHub-hosted runners are free; the private job is designed to fit within the GitHub Free monthly Actions allowance, subject to the account's remaining quota. See [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

## Supplier disruption research

Open **Model Performance → Explore event results** in the dashboard or open [the standalone study](frontend/web/public/supplier-study.html). The exhibit includes primary disclosures, both model predictions, realized outcomes and a downloadable CSV. The leave-one-event-out calculation shows how much the comparison depends on a single event.

With the local research assistant enabled, ask which components Fiem supplied for Suzuki Access or how Endurance was linked to Chetak. The assistant retrieves matching historical case records and attaches their source links. Customer mix and component provenance refer to the dated disclosures in the study.

To rebuild the exhibit after updating the research, use the project Python interpreter on these scripts in order: compare_disruptions.py, customer_share_study.py, non_lumax_study.py, product_match_study.py and publish_supplier_study.py, all under scripts/. Rebuild frontend/web to serve the refreshed static files.

The full research rebuild is also available as a single script, `scripts/rebuild_supplier_research.py`. For document questions, the private local RAG index contains passages from the November 2020 Fiem call, the August 2021 Endurance call, the May 2023 Lumax presentation and reviewed exchange-filing excerpts. Retrieval blends word and character TF-IDF, keeps issuer filters and source URLs, and optionally adds local sentence-transformer embeddings when `RR_RAG_EMBEDDING_MODEL` is configured. For example, ask "What does the Endurance transcript say it supplies for Bajaj Chetak?" in the on-device research assistant. The indexer requires pypdf and network access to refresh issuer PDFs. Run scripts/index_supplier_documents.py to rebuild the index under .local.

The document indexer uses pypdf 6.21.4. The dashboard reads the generated local index without importing pypdf. In a fresh environment, install the optional indexer dependency with the project interpreter before rebuilding the documents.

To enable the optional semantic layer, install `requirements-rag-optional.txt` and set `RR_RAG_EMBEDDING_MODEL` to a locally available sentence-transformer model. Without that optional model, the audited hybrid TF-IDF retriever remains the default and requires no model download.

The automated local setup is `.venv\Scripts\python.exe -m scripts.setup_rag` after installing that requirements file. It saves MiniLM inside `.local/models`; the application detects it automatically and performs embedding inference offline. See [semantic RAG setup and evaluation](documentation/semantic-rag.md).

## Directed graph learning

Latest deliverables: [final twelve-page report](documentation/RippleRisk.pdf)
and [final seventeen-slide presentation](documentation/RippleRisk-final.pptx).
The [coverage/model/RAG validation addendum](documentation/coverage-model-rag-validation.md)
records four additional issuer reviews, the 114-observation GNN transfer and
twenty actual retrieval/generation checks, including the remaining answer failures.
For public Google login and email, follow the [exact owner setup steps](documentation/shared-login-setup.md).
The [29 December follow-up](documentation/dec29-price-rag-followup.md) records
today's published closes, the explicitly approved login repair, complete business
answers, three more issuer reviews, new transfer/timing checks and the remaining
natural-scan limits. Saved closing prices now refresh independently of GitHub;
this does not enable a true-live quote feed.
The earlier decks remain available as historical versions.

Reproduce the additional regulatory-field transfer check with
`.venv\Scripts\python.exe -m scripts.evaluate_fresh_filings`; it downloads five
official PDFs on first run and caches them locally. The sample now includes six reports. Expected fields, source
pages and grounded answers are in `documentation/fresh-filing-evaluation.json`.

An additional [2025 format-transfer check](documentation/2025-filing-transfer.md)
found and corrected a newer form-layout failure. Original failures are preserved;
the post-fix cases are regression evidence, not general extraction accuracy.

Install `requirements-graph-optional.txt`, then run
`.venv\Scripts\python.exe -m scripts.train_directed_gnn` to reproduce the
two-layer directed GNN experiment. It uses a matched no-edge model, three fixed
seeds, training-only scaling and completed training windows before each test
event. Results and limitations appear in Model Performance and
`documentation/directed-gnn-evaluation.json`. The graph model currently has
worse Brier error on the small historical sample and is not the production
predictor. [Completion audit](documentation/completion-audit.md) maps the
original proposal to implemented features and remaining research constraints.

The revised experiment also reports a historical-rate comparator and a guarded
graph mixture chosen using an earlier validation event only. The guard reduced
raw GNN Brier error from 0.24906 to 0.23878, but the historical-rate comparator
remained better at 0.19816. This is a reviewed retrospective experiment and
requires future independent confirmation.

The remaining release checks are recorded in `documentation/browser-release-check.json`,
`documentation/fresh-setup-check.json`, `documentation/answer-quality-review.json`
and `documentation/gnn-error-analysis.json`. Initial and intermediate answer
failures remain available for comparison; source-specific guards correct the
observed errors without claiming general answer accuracy.

For local OCR of scanned filings install `requirements-ocr-optional.txt`.
The indexer then applies OCR to pages lacking text and records review statuses
in `.local/filing-ingestion-review.json`. Encrypted, corrupt and failed OCR
inputs remain explicit review items. Run `python -m scripts.check_ocr` to
verify OCR on a generated image-only PDF. This fixture is not a real filing.

`node scripts/check_release_browser.mjs` tests Chrome at desktop and mobile
sizes against a disposable checkout served on port 5180. It creates temporary
accounts in that checkout, not in the user's main database. The script needs
the bundled Playwright runtime and local Chrome; normal application use does not.

### Supplier research results

The graph experiment uses one directed customer-to-supplier step, four hidden units and a fixed three-seed ensemble. The comparator removes edge messages. On the six external-case events, the prior frequency of underperformance beat both neural models for production cuts and recalls. The timing sensitivity check preserved all eight labels. The study page includes the event-level results and downloadable per-supplier predictions.

For local extraction evaluation, run scripts/evaluate_supplier_extraction.py with the configured Ollama model, then scripts/extract_supplier_statements.py and scripts/compare_supplier_extraction.py. The five development cases use two vehicles and contain two positives. Exact management statements recovered both positives. The LLM with source-quote verification missed both. A separate blind set is needed before unattended graph updates.

Endurance management linked Chetak volumes to its Bajaj business in February 2024. An analyst listed individual Chetak parts in August 2021. The product study records the vehicle-level relationship only.

The next [OCR, coverage and supplier-transfer follow-up](documentation/ocr-coverage-model-followup.md) records the pinned English recognizer, conservative numeric retry, unreviewed-scan quarantine, 66 reviewed sectors and the fixed supplier-holdout experiment.

The [additional issuer/manufacturer validation](documentation/phase3-validation.md) records one more sector review, two new natural scans, six first-pass RAG questions and four additional Toyota recall dates. The historical-rate comparator remains better; OCR failures remain explicit.

The [next validation continuation](documentation/phase4-validation.md) records three more issuer reviews, audited OCR repairs, mandatory financial-statement basis, two corrected Cityon RAG failures and a frozen link-shuffle negative control. Production has 2,851 native passages across eleven reports. The historical comparator remains better.

The [latest validation continuation](documentation/phase7-validation.md) records
the current 4,907-passage, sixteen-PDF corpus, City Online sector review, a
controlled mixed-image OCR repair and four additional recall dates. The six
new RAG answers pass manual review while two frozen keyword checks reject
correct wording. Original results and limitations remain available. Twelve
companies remain unclassified, 160 labels provisional and 78 histories missing.

New to the project? Start with the [beginner handbook](documentation/RippleRisk-Beginners-Guide.md)
or its [18-page PDF](output/pdf/RippleRisk-Beginners-Guide.pdf). It explains the
project flow, terminology, actual stack, model metrics, RAG and OCR, with worked
examples and exercises.

The [1 January validation update](documentation/phase8-validation.md) records
74 reviewed issuer classifications, 159 provisional labels and 77 missing
histories after a genuine December31 trade resolves one history. The public
corpus now contains 5,421 native passages across seventeen PDFs. New-issuer
checks exposed and repaired an invented future stock price and omitted source
qualifiers. The original twenty-question regression still passes 20/20; new
first-pass and supervised OCR results remain separate. Four Honda Motorcycle
recall dates give a small, fragile price-model advantage, with no active model
promotion or established customer/component relationships.

For a frontend design handoff, run `python scripts/export_v0_bundle.py` from the
project root. It exports an allowlisted frontend ZIP, the registered OpenAPI
schema and current integration notes under `output/v0`, without starting the
server or reading accounts/provider settings. The notes distinguish the current
connected application from older demo adapters. No frontend redesign is applied.
The checked [frontend ZIP](output/v0/RippleRisk-Clean-Frontend.zip),
[OpenAPI JSON](output/v0/RippleRisk-Backend-OpenAPI.json) and
[handoff notes](output/v0/README-for-v0.md) are also included for direct download.
