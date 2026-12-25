# Integrated local dashboard

The Figma React export lives in frontend/web. Its entry point loads src/App.tsx, the restored Figma interface. Start the integrated server from the project root in PowerShell.

```powershell
.\.venv\Scripts\python -m uvicorn src.web:app --host 127.0.0.1 --port 5173
```

Open [RippleRisk](http://127.0.0.1:5173/) and [the integrated API](http://127.0.0.1:5173/docs). The React application and API use this same origin. A separate process on port 8000 is unnecessary. Leave the server on loopback. This local build assumes the optional API token is unset.

## Rebuild after editing

Use the existing Python environment and Node 22.12+ with pnpm. If dist is missing, rebuild before starting the server.

```powershell
Set-Location frontend/web
pnpm.cmd install --frozen-lockfile --ignore-scripts
npm.cmd run verify
Set-Location ../..
.\.venv\Scripts\python -m unittest
```

Reload the page after a rebuild. Start the Python server for interactive use. Vite preview alone lacks the required API routes. The original ZIP remains untouched. App.tsx runs the Figma interface, including an optional illustrative portfolio. The original Streamlit fallback remains available through app.py.

## Earlier connected prototype

- The earlier LocalApp.tsx prototype used persisted exchange records and FastAPI responses. Missing fundamentals are unavailable. A local research guide replaces simulated AI chat.
- The dashboard shows the latest saved raw closes, one record per eligible ISIN. NSE takes precedence when both venues have a close. Screener and heatmap allow explicit venue selection. Missing prior prices are excluded from rises and falls. No live index feed is connected.
- Portfolio history uses current INR holding values to infer fixed quantities at the latest raw closes. Only shared observation dates appear. Corporate actions can distort this series. It cannot establish realized returns. The separate allocation comparison uses adjusted historical data.
- Choose My Portfolio and Load example for a temporary five-stock scenario. Run Monte Carlo or compare weights before downloading a report. Save only when you want persistent records. Stars update the selected watchlist immediately.
- The company network lists historical disclosures. The production-cut simulator uses distinct hypothetical links. Research and alerts are informational only.

## Tests

The Python suite covers catalog parity, missing prices, portfolio history and simultaneous requests. The export's test suite runs with the TypeScript check and Vite build. Manual browser checks cover exact ISIN search, stock detail, research, an unsaved portfolio, Monte Carlo and a PDF download.

## Current account and data mode

You can explore the Figma workspace as a guest or register with an email address and a password of 12–128 characters. Sign in again to restore your saved portfolios, watchlists and preferences. Click **Save workspace** next to **Sign out** to persist edits. A save from an older tab is rejected if another tab already saved a newer version.

Stock Explorer, Stock Screener, Sector Heatmap, exchange stock details and the main Market News page use saved NSE/BSE records. Exchange portfolios value shares at saved closes and use the historical simulation and reporting APIs. The optional demo portfolios still use illustrative prices. The private workspace is stored separately from the INR-valued portfolios exposed by the earlier connected API and the records in the original Streamlit interface. The local store does not automatically transfer those records to an account.

The integrated server exposes registration, login, session lookup and logout at /api/auth. GET and PUT /api/auth/workspace use the signed-in owner. Writes require the same origin, and the saved version protects against overwrites. Google sign-in and email-based verification and recovery are implemented and enabled only when their provider settings are configured.

## Connected market pages

Stock Explorer loads active securities by ISIN. Where both venues have quotes the default view prefers NSE. Choosing NSE or BSE uses that venue's saved close, and leaves the close blank if the stock did not trade in its latest session. CSV exports include the quote venue and snapshot. The screener uses price and volume because the exchange snapshot does not supply fundamentals.

The heatmap uses median raw price changes by sector. Stock details show raw closing history by venue and source-linked filings. Raw prices can reflect corporate actions. The dates shown are stored exchange dates, and refreshing the browser does not fetch a live feed.


## Exchange portfolio workflow

1. Sign in and open My Portfolio. If a demo portfolio is selected, choose New exchange portfolio. You can also add a security from Stock Explorer.
2. Select a security and enter its share count and optional per-share cost. The valuation uses the latest saved close, preferring NSE when both exchanges have a current close. Use Save workspace to keep account changes.
3. Run a direct price shock, compare simulated downside or compare allocations. The optimizer and Monte Carlo need adjusted research histories for every holding. Downloads include a holdings CSV, allocation CSV and a portfolio comparison PDF.
4. Open Company Network for sourced historical relationships. Production-cut simulations use a distinct hypothetical link set.
5. Open Stock Research for the historical model and evaluation. The fixed review-budget check measures precision among the highest-ranked stocks in an offline exercise. It does not trigger alerts.
6. The local research assistant answers questions about the active exchange portfolio and provides sources. It uses rules and saved portfolio data. It does not send holdings to an external chatbot service.

Latest-close values and fixed-share history can reflect corporate actions. A missing price produces an unavailable full valuation and blocks whole-portfolio simulation. A cost basis is optional and excludes taxes, fees and dividend effects.

For a private, consistent SQLite backup, run `python -m src.backup` from the source directory using the project environment. The utility creates a new file under .local/backups and runs SQLite's quick integrity check. Keep backups private because they include the local account store.

Provider connections and remaining data coverage limitations are documented below. The database remains local.

## Private optional providers

Set environment variables for the Uvicorn process and restart it. Keep secrets outside the frontend, Git and shared files. Guest browsing and saved exchange prices work with all of these unset.

| Feature | Local settings |
|---|---|
| Google sign-in | RR_GOOGLE_CLIENT_ID, RR_GOOGLE_CLIENT_SECRET and RR_APP_ORIGIN. Register the exact callback path /api/auth/google/callback on that origin in the Google application settings. Start at the configured hostname. Existing password accounts keep their original sign-in. Google identities are keyed by provider subject. |
| Verification, password recovery and email alerts | RR_SMTP_HOST, RR_SMTP_PORT (default 465), RR_SMTP_SENDER and optional RR_SMTP_USERNAME/RR_SMTP_PASSWORD. Connection uses SMTP over TLS. RR_APP_ORIGIN is the base URL for email links and defaults to http://127.0.0.1:5173. Recovery is available after email verification. |
| Optional Upstox quotes | RR_UPSTOX_ACCESS_TOKEN for an account entitled to receive the requested market data. The signed-in dashboard can request Nifty 50, Sensex and Nifty Bank snapshots. A stock page can request a quote for its selected NSE or BSE venue. Token expiry and unavailable values are reported without replacing the saved close series. |
| Kotak Neo quotes and history | RR_KOTAK_ACCESS_TOKEN is the local application token. Visible listings refresh every 30 seconds. Historical requests use bounded 90-day windows and persist completed ranges. |
| Local research model | RR_OLLAMA_MODEL identifies an installed model on the local Ollama service at 127.0.0.1:11434. Use a local model with Ollama cloud features disabled. The Ask local model button sends a question and compact portfolio summary to that loopback address. The regular research assistant works without Ollama. |

A verified account can opt in under Notifications. Evaluate saved watchlist thresholds with `python -m src.email_alerts` for a dry run. Use `python -m src.email_alerts --send` to deliver only to opted-in accounts, or configure a local scheduler to run that command after the archive refresh. Delivery is deduplicated per account, venue, security, threshold and session. Model estimates do not trigger emails.

## Market data review and corporate actions

Data Sources & Coverage audits the saved snapshot for duplicates, invalid price and volume values, missing closes and provisional classifications. Export its review list to inspect issuer identifiers and evidence. A provisional label remains provisional until its source is reviewed.

The corporate-action view displays issuer-matched calendar ex-dates independently of the raw price chart. Use `python -m src.corporate_actions NSE file.csv` or `python -m src.corporate_actions BSE file.csv` to import an official export. NSE input requires Symbol, Ex Date and Purpose or Subject. BSE requires Scrip Code in place of Symbol. When provided, ISIN must agree with the directory. Imports are stored under .local and keep their exchange source. Unmatched rows are counted and skipped. The existing BSE filing feed is separate from the BSE ex-date calendar.

The NSE archive matched 1,118 entries and skipped 481 unmatched rows. BSE's public calendar export matched 1,880 entries and skipped 54 unmatched rows for 8 June through 23 December 2026. Both are stored as exchange actions, separate from raw closes and adjusted research histories.

Provider references: [Google OAuth](https://developers.google.com/identity/protocols/oauth2/web-server), [Upstox market quotes](https://upstox.com/developer/api-documentation/get-full-market-quote/), [Ollama API](https://docs.ollama.com/api/chat), [NSE corporate actions](https://data.nseindia.com/corporate-actions).

## Windows setup and daily maintenance

From the project root, use PowerShell to enter credentials privately:

```powershell
.\scripts\Configure-RippleRisk.ps1 -Provider Google
.\scripts\Configure-RippleRisk.ps1 -Provider Email
.\scripts\Configure-RippleRisk.ps1 -Provider Kotak
.\scripts\Start-RippleRisk.ps1 -Restart
```

The input prompt hides secrets. The settings file under .local uses Windows per-user encryption and is intended for the same Windows account and computer. No provider secrets belong in this guide, in chat, or in shared files. Kotak Neo is the configured read-only market data provider. Its application token can be entered through the private PowerShell setup. Google needs a Web application OAuth client with the exact callback URL `http://127.0.0.1:5173/api/auth/google/callback`. Email needs a direct-TLS SMTP host, port, authorized sender address, SMTP username and an app password or provider-issued SMTP password, if authentication is required.

The **RippleRisk Daily Market Refresh** Windows task is scheduled for 7:25 PM IST. It runs while the Windows user is signed in, skips weekends, and sends only to verified accounts with email alerts enabled after both exchanges publish same-day closes. Confirm your email in Profile, enable threshold emails in Notifications, and save a threshold in Watchlists before testing actual mail. Use `.\scripts\Invoke-RippleRiskDaily.ps1 -DryRun` to inspect pending events without sending.

`python -m checks.frozen_review` reports the maturity of the frozen 22 December 2026 scores. After 20 later official NSE sessions exist in the local archive, the Windows task runs `--refresh-adjusted` to retrieve and validate the outcome panel. The manual `--adjusted path-to-data.csv` option is also available. The file must have Date, a column for each of the 218 frozen NSE symbols, and a consistently adjusted close for every symbol on the anchor date and each of the following 20 sessions. Missing prices block the check.


### Installed local assistant

This Windows installation includes the checksum-verified portable Ollama v0.40.25 and the Qwen2.5 1.5B Instruct model, installed beneath .local. The local service listens on 127.0.0.1:11434 with cloud features disabled. The private provider configuration includes the model name. Start RippleRisk using scripts/Start-RippleRisk.ps1, which starts Ollama when configured. Sign in and open the assistant, enter a question, and choose Ask local model. The authenticated endpoint passed a real inference test with fictional holdings.
