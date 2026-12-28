# Prospective supplier validation

The local ledger is .local/prospective-suppliers.sqlite3. Its initial inventory contains 46 existing disclosures. Existing records are marked as the baseline inventory. Newly observed records in the disclosed supplier library receive an observation time and immutable source metadata. New automotive records receive a frozen historical-frequency forecast and the training-data fingerprint.

The prediction target is supplier underperformance of NIFTY Auto by more than five percentage points. Entry is the first benchmark close strictly after the local freeze date. Exit is the twentieth further benchmark session. Downloads exclude today's incomplete session. Every required supplier close must exist. Results store the prices used, scoring timestamp and Brier error. Forecasts and results reject updates and repeated runs insert at most one record per disclosure.

The daily local maintenance script runs the ledger after its other maintenance steps. The laptop must be running for that task. This watches the curated disclosure library; additions from research or reviewed extraction become eligible on the next run. It does not independently discover every new exchange filing. Non-automotive disclosures are inventoried but require a suitable benchmark and evaluation protocol before forecasting.

Publication time and first observation time are distinct. An old filing discovered later is a newly observed disclosure, and its forecast starts at observation. The initial observations have no forecasts. This avoids presenting historical results as prospective predictions. Disclosures alone do not establish a disruption. This cohort measures performance after new relationship observations; a separate event-linked cohort will require explicit disruption dates.

Run with the project Python interpreter using -m src.prospective_suppliers.

## Exchange discovery and event cohort

The daily ledger step now scans the saved NSE and BSE feed snapshots after maintenance refreshes them. It records candidate supplier disclosures and operational-disruption or recall announcements using explicit phrases. Each record retains the source URL, issuer, publication date, detection time and excerpt. Initial inventory and ambiguous or stale events are excluded from new event forecasts. Recent events are eligible within 48 hours of publication.

A new eligible automotive event is matched to customer links already recorded before event detection. Each event-link pair receives one immutable historical-frequency forecast and a protocol describing its event cohort. Forecast evaluation uses the existing 20-session evaluator. New supplier candidates are recorded for review; they require evidence confirming both parties before entering the verified graph. Attachment-only relationships and unnamed components remain outside this text-based discovery pass.
