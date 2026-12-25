# RippleRisk AI

**Imported design reference.** For the connected application use the [integrated dashboard guide](../README.md). The original export instructions below describe the earlier demo.

**Understand the ripple. Anticipate the risk.** RippleRisk AI is an NSE/BSE-focused financial research and scenario-analysis frontend. It runs without an account, database, API key, or live market subscription.

## Run locally (no backend)

Use **Node.js 22.12+** and **pnpm 10.34.3** (the version in `package.json`; `npm install --global pnpm@10.34.3` installs it if needed).

```bash
pnpm install --frozen-lockfile
pnpm dev
```

Open **http://localhost:8443** (or the URL printed by Vite) and choose **Explore dashboard**. No `.env` file, Figma session, account, database, API key, paid service, or separate server is needed. Once dependencies are installed, the demo runs offline, including its locally bundled fonts. `PORT` can override the default port.

```bash
pnpm verify           # TypeScript, tests and production build
pnpm preview          # Serve the built dist/ locally
pnpm export:source     # Create build/ripplerisk-ai-source.zip
```

The ZIP contains the complete app source, static assets, font licenses, tests, lockfile, tooling, and `.env.example`. Unzip it and follow the same commands. It does not contain `.figma`, `.git`, dependency caches, build output, or local `.env` files. To deploy the built site instead of sharing source, serve `dist/` over HTTPS on any static host. Relative asset URLs support subdirectory hosting; hash routes need no server-side rewrite. Use an HTTP server, not `file://`, to preview `dist/`.

## Explore the demo

- **Landing:** explore the workspace directly, try the shock simulator, or start the simulated sign-up flow.
- **Onboarding:** use the displayed demo credentials, upload the sample CSV or any compatible fictional holdings, review the rows, then confirm. You can also use sample holdings or start empty.
- **Research:** search the directory by symbol, name, ISIN, BSE code, sector, or industry. Filter, sort, paginate, compare up to four securities, and export the filtered results. Explore stock prices, build screens, switch heatmap metrics, and open fictional news-event analyses.
- **Risk and portfolios:** manage multiple portfolios and watchlists, trace documented-in-demo relationships and hypothetical exposures, review example model diagnostics, and export the portfolio risk report as PDF, CSV, or Excel.
- **Follow-through:** open a security or fictional news event directly from a workspace link, including on a fresh demo session. One comparison selection follows you between Explorer, Screener, and the heatmap table. Saved screens keep their numeric rules and classifications. Watchlists accept any loaded security, compare only overlapping price dates, and surface matching closing-price thresholds in the in-app inbox.

The catalog includes **illustrative figures for recognizable Indian companies** plus a **fictional pilot** used by portfolios, watchlists, predictors, and the graph. Missing values are null rather than zero. Coverage separates the loaded catalog from the project-reported historical counts. Nothing in demo mode is a live quote, measured model score, or recommendation. The experimental portfolio Monte Carlo demo is an assumption-based model, **not** the Python joint historical block bootstrap.

Demo profiles, imported holdings, screens, watchlists, and preferences are kept in page memory and reset on reload. Sign-in is a flow demonstration, not an authentication or security boundary. Do not enter real passwords or upload confidential files.

## Connect a FastAPI service later

Copy `.env.example` to `.env.local`, then set:

```dotenv
VITE_DATA_MODE=api
VITE_API_BASE_URL=http://localhost:8000
```

Restart Vite after editing `.env.local` or rebuild `dist/` for deployment. Variables are public and embedded at build time; **never put secrets in `VITE_*` variables**. Use `VITE_DATA_MODE=demo` to force zero backend requests even if a URL is present. Without an explicit mode, an empty URL selects demo; an existing URL opts into API mode for compatibility. The base URL is an HTTP(S) service root without the trailing `/api`. For HTTPS hosting, use an HTTPS API to avoid browser mixed-content restrictions.

- **CORS:** Configure FastAPI’s `CORSMiddleware` to allow the frontend origin (for example `http://localhost:8443`, or the exact production origin) and the methods/headers you expose. `src/market-api.ts` centralizes the REST paths, accepts an abort signal, and omits credentials. No session/auth service is expected.
- **`GET /api/stocks`:** Return a plain `Stock[]` JSON array (no wrapper) as defined in `src/contracts.ts`. The endpoint feeds Stock Explorer, global security search, Stock Details, Screener, Heatmap, and loaded-catalog coverage. Use a stable ID (ISIN where possible), `null` for missing numeric fields, and omit demo-only `pilotId`. Market caps are in ₹ crore; prices are in ₹; moves, yields, and other percentages are decimal ratios (e.g. `0.05` for 5%).
- **`GET /api/stocks/{symbol}/history`:** Requested when the loaded stock lacks embedded history. Return `HistoricalPrice[]` with unique ascending `YYYY-MM-DD` trading dates, valid OHLC, and nullable volume. Return `[]` when no observations exist.
- **`GET /api/stocks/{symbol}/financials?period=annual|quarterly`:** Return ascending `StatementRow[]` with date and amounts in ₹ crore, or `[]`. Use `null` for missing amounts. The active endpoints validate responses and distinguish absence, loading, and retryable errors; they do not fall back to demo quotes or statements.
- **Not yet connected:** The Dashboard’s indices and movers, news, pilot portfolio, dependency network, model diagnostics, simulations, and report generation remain explicitly illustrative and work locally in either mode. The `draft` client contains integration points for the graph, predictions, simulation, coverage, other market reads, and reports. Before wiring those endpoints to views, agree on response contracts with FastAPI, add runtime validation and loading/error handling at the adapter boundary, and keep source attribution visible. Draft response types are proposals, not validated wire contracts.
- The directory paginates in the client and only renders one page of rows. For much larger catalogs or embedded histories, introduce server-side query pagination and fetch price history on demand.

### Source modules

| Area | Implementation |
| --- | --- |
| App shell, routing and demo entry | `src/App.tsx`, `src/Workspace.tsx`, `src/EntryFlow.tsx` |
| Dashboard, directory and research | `src/Dashboard.tsx`, `src/MarketDirectory.tsx`, `src/MarketResearch.tsx` |
| Data mode, HTTP client and JSON contracts | `src/data-config.ts`, `src/market-api.ts`, `src/contracts.ts`, `src/api-contracts.ts` |
| Demo datasets, defaults and finance models | `src/market-service.ts`, `src/risk-service.ts`, `src/demo-workspace.ts`, `src/demo-evaluation.ts`, `src/portfolio-models.ts` |
| Graph, simulation and model diagnostics | `src/DependencyNetwork.tsx`, `src/NetworkGraph.tsx`, `src/ResearchViews.tsx`, `src/ModelPerformance.tsx` |
| Tokens, UI primitives and downloads | `src/index.css`, `src/dashboard-ui.tsx`, `src/report-export.ts` |
| Static assets, licenses and archive script | `public/`, `scripts/export-source.mjs` |

**Dependencies:** React, React DOM, Lucide, Cytoscape, Plotly Basic, jsPDF, and fflate. Vite, TypeScript, and Tailwind handle the build; stock SVG charts and native dialogs are lightweight and keyboard accessible without additional UI dependencies.

RippleRisk AI is designed for research and educational purposes. Predictions and simulations involve uncertainty and do not constitute financial advice.

## Frontend completion audit

| Area reviewed | Gaps addressed | Deliberate limits |
| --- | --- | --- |
| Landing, authentication, onboarding, app shell and search | Preserve stock and article destinations through demo entry; route aliases; Enter opens the first search result | No account or server session is created |
| Dashboard, Explorer, Screener, stock detail, Heatmap and Market News | Shared comparison across filtered lists, full saved-screen filters and deletion, annual/quarterly statements and exports, browsable history, direct event links | Quotes and news default to samples; no exchange feed |
| Watchlists and notifications | Track any loaded catalog security, align comparison by date, surface threshold hits in the inbox, share one fictional news dataset | Snapshot checks only; no background jobs, email, or push |
| My Portfolio, Portfolio Analysis, Network, Shock Simulator, Risk Analytics, Monte Carlo and Reports | Prevent stale CSV previews on portfolio changes; link scenario results to analytics and reports | Portfolio and graph are pilot-only; Monte Carlo is not the Python joint historical bootstrap |
| Predictor, Model Performance, Coverage, settings and support | Keep synthetic evidence and evaluation separate; show all project-reference counts and link coverage rows to security details | No trained or validated predictor, historical project dataset, or backend report storage |
