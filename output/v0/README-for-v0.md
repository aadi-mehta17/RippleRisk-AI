# RippleRisk AI: frontend handoff for v0

Read this before editing. This ZIP contains the existing connected frontend,
not a new standalone backend. Use it with the accompanying
RippleRisk-Backend-OpenAPI.json and the owner's detailed redesign prompt.

## What to preserve

- React19, TypeScript, Vite8, Tailwind4, existing fonts and icon/chart/network
  dependencies. The package.json and pnpm lockfile are the build authority.
- src/main.tsx mounts App.tsx. App.tsx is the current connected entry point.
  LocalApp.tsx is an earlier alternative, not the current entry point.
- src/local.ts contains the main same-origin /api request helper, workspace
  snapshot types and the exchange-record-to-display adapter.
- App.tsx and EntryFlow.tsx implement session checks, account workspace saves,
  workspace revisions, OAuth entry, email verification and recovery.
- ExchangePortfolio.tsx, Markets.tsx, Research.tsx and ProviderTools.tsx contain
  current connected feature adapters. Workspace.tsx defines navigation/routes.
- Preserve source dates, missing values, source citations, account ownership,
  pending/error states and unsaved-change handling.
- Account workspace state is saved through /api/auth/workspace. Do not replace
  this with unauthenticated global portfolio storage.

## Important legacy distinction

src/market-api.ts and parts of contracts.ts describe an earlier separate demo
API. They are NOT authoritative descriptions of every current backend route.
Some draft contracts in those files are intentionally not connected.

For example, the real GET /api/stocks returns a paginated object containing
total, offset and items, not the plain Stock[] array expected by the earlier
demo adapter. The real GET /api/workspace supplies coverage and catalog items.
GET /api/stocks/{security_id}/history uses the backend's actual history shape
and series parameter. Do not fabricate OHLC values from closing prices.

Do not assume /api/predict or /api/stocks/{id}/financials exists. Check the
provided OpenAPI paths before adding calls. Keep fictional examples clearly
separate from saved exchange and historical research data.

## OpenAPI scope

The JSON is exported directly from src.web.app.openapi(), including registered
account, provider, market, analysis and research routes. No server startup,
credentials, live responses or account data were needed to export it.

Request bodies and parameters are defined where the backend declares them.
Many response handlers have no explicit response_model, so their OpenAPI
response schemas are intentionally broad. Use the supplied connected frontend
types and adapters for those responses. Do not interpret an empty response
schema as permission to invent fields or backend features.

Cookie sessions and same-origin checks are implemented by backend helpers and
are not fully expressed as OpenAPI security schemes. Preserve existing flows.
Google provider availability comes from /api/auth/providers; secrets remain
on the backend. Public sharing URLs can change. Never hardcode a tunnel URL.

Holdings have two representations: frontend holdings can contain shares and
optional cost, while analysis Allocation bodies map ISIN to positive current
holding value in INR. Preserve explicit existing conversion and missing-price
checks. Do not post share counts as rupee allocations.

## Build and preview

Use Node22.12+ and pnpm10.34.3:

    pnpm install --frozen-lockfile
    pnpm verify
    pnpm dev

Vite defaults to http://127.0.0.1:5173. pnpm verify runs TypeScript, frontend
tests and the production build. The ZIP intentionally excludes dependencies
and dist; install/build them in the preview environment.

The connected entry point needs a same-origin /api backend. For an isolated
v0 preview, implement a clearly labelled fixture adapter or a documented
development proxy when a backend is available. Treat absent backend access
as disconnected. Never simulate a successful login or save as a real one.

The provided .env.example is a public legacy catalog-mode template. Its
VITE_DATA_MODE and VITE_API_BASE_URL affect the older market adapter; they
do not redirect every request made by App.tsx or src/local.ts. Editing them
alone does not make the entire connected app work against a remote backend.

Once the owner approves the design, the generated frontend will be reviewed
and integrated with the existing FastAPI server. No deployment or backend
replacement is needed for this design handoff.

## Export contents and limits

Included: committed source, static public assets/research examples, bundled
fonts/licenses, lockfile, build configuration and existing frontend tests.
Research CSV/JSON files in public are already public project artifacts.

Excluded: .git, node_modules, dist, .local, real .env files, account databases,
personal holdings, provider credentials, OAuth secrets and server-side code.
This package supplies source and contracts, not a standalone functioning
financial backend. Existing legacy/demo components remain labelled for review.
