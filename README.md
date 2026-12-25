# RippleRisk AI

## Integrated Figma frontend

Open the [React dashboard](http://127.0.0.1:5173/) or see [setup and data conventions](frontend/README.md). The Streamlit dashboard below is the original fallback.

RippleRisk is a local research dashboard for Indian equities. Search for a company, check when it traded, inspect disclosed supplier relationships and compare hypothetical portfolios. A separate experiment tests whether historical returns help rank future underperformance.

## Run locally

Use Python 3.12. On a new machine, first run `py -3.12 -m venv .venv` and `.\.venv\Scripts\python -m pip install -r requirements.txt`. The project already has a configured environment on Aadi's machine.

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

The saved directory contains 7,345 records. Among 5,603 active equities, 199 sector assignments are provisional. The price archive includes 5,504 active equities over 138 dates per exchange through 2026-12-23. A total of 4,934 traded in the last session. Missing prices stay blank. The coverage is specific to this saved snapshot.

The older [automotive study](STUDY.md) and the [multi-sector results](models/multi_sector.json) use different benchmarks. See the [project report](documentation/RippleRisk.pdf), [project history](PROGRESS.md), [API guide](API.md) and [demo questions](documentation/Viva.md).

## Reproduce the checks

Run these commands from the project root. The last two require a running API. The Node client uses a current Node.js runtime with fetch support.

```powershell
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python -m unittest
.\.venv\Scripts\python -m checks.ui
.\.venv\Scripts\python -m checks.benchmark
.\.venv\Scripts\python -m checks.http_load
node frontend/verify.mjs
```

Run `python -m src.multi_sector` inside the virtual environment to rebuild the fitted parameters, predictions and explanations using the frozen research panels. It overwrites the corresponding model files. For an independent change of exchange snapshot, `python -m src.refresh` uses the network and updates local market files. Back up the previous snapshot first. `python -m src.announcements` refreshes only the feed snapshots. Check the dates shown for each venue after every refresh. Research results stay tied to their original panel.

## Privacy and public release

Keep both servers bound to loopback. Local watchlists and portfolios share unencrypted SQLite storage under .local. The optional API token cannot isolate multiple users and does not protect Streamlit. Exclude local databases, tokens, logs and personal portfolios from shared copies. Public deployment needs user approval, source redistribution checks, access controls, per-user storage, freshness monitoring and a separate review of model claims.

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
