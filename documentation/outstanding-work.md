# RippleRisk: outstanding work and deployment differences

This is the current scope audit after the mobile update. A feature existing in
source code is not the same as that feature being configured, working on the
public copy, or validated on unseen data. Earlier blanket completion statements
were too broad. Future status summaries must check each of those separately.

## Price feed decision

The owner requires **true live NSE/BSE quotes**, not a delayed or end-of-day
substitute. No free source permitting public redistribution has been verified.
No delayed widget was added, no broker credentials were copied, and no live
connection is claimed. The public instance remains on saved exchange closes.

Sources checked:

- [Upstox API usage](https://upstox.com/developer/api-documentation/api-usage-policy/):
  personal market-data access does not permit displaying its feed to website users.
- [Twelve Data India coverage](https://twelvedata.com/exchanges?country=India):
  the listed NSE/BSE offering is EOD and requires paid plans.
- [Twelve Data usage plans](https://twelvedata.com/pricing): public display uses
  business licensing rather than the personal free plan.
- [TradingView widget data](https://www.tradingview.com/widget-docs/faq/data/)
  and [widget markets](https://www.tradingview.com/widget-docs/markets/asia-pacific/):
  no verified true-live NSE/BSE widget meeting the requirement.

A qualifying provider must confirm cost, both exchanges, latency, redistribution
rights, allowed domains, quotas and whether an account is required. Sign-in or
provider permission may require the owner. The absence of a verified free option
is not proof that no such agreement can ever be obtained.

## Outstanding items

| Item | Current behavior / gap | What remains and who can unblock it |
| --- | --- | --- |
| True live prices on shared dashboard | Private provider adapter exists; public provider is unconfigured | Obtain a confirmed free public-display feed. Owner may need provider sign-in or written permission. No quote has been enabled under this requirement. |
| Live portfolio values, screening and alerts | Broker snapshots, when configured, are separate from saved prices. Portfolios, ranking, filters, sector moves and email threshold checks use saved closes | Connect an eligible feed to these calculations, retaining price timestamps and unavailable states; verify venue selection and stale data behavior. A quote card alone does not complete this. |
| Stable hosting | Temporary Cloudflare tunnel depends on the laptop and its running processes | Cloud deployment with a stable address, capacity for the backend and AI, and a hosting account. Owner deferred this. |
| Shared account persistence and backups | Fixed on this laptop: sharing reuses the approved public instance, code updates retain `.local`, verified rolling backups are implemented and a disposable restore passed | Off-laptop cloud storage remains dependent on hosting. Original private accounts remain excluded. |
| Public Google sign-in | OAuth implementation and a separate encrypted public configuration command are ready; private settings remain excluded | Owner creates/authorizes a public Google OAuth client and registers the exact callback. Changed tunnel domains require a matching redirect. A stable host avoids repeated changes. |
| Public verification, recovery and email alerts | Dedicated public sender configuration is ready; the shared worker runs opted-in saved-close alerts once configured | Owner authorizes a public SMTP sender and checks inbox delivery. This is separate from the previously tested local sender. |
| Shared-copy maintenance | Implemented: locked 15-minute sync of committed public data/models, validation and rollback, account-preserving market rebuild, public RAG/ledger maintenance and status reporting; browser revision checks retain unsaved edits | Upstream source failures and absent future observations remain explicit. Source-code releases use `Share-RippleRisk.ps1 -Update`; automatic data sync does not execute newly fetched code. |
| Market-data completeness | Fresh exact-ISIN audit checked 996 raw archives through 29 December: 164 provisional sectors, 18 unclassified equities and 78 without a matched archived observation. Seven dated issuer reviews were added across two passes; one active rights entitlement was excluded | Continue primary-source verification, dated corporate-action mappings and permitted source retries. No missing price was imputed. BSE sector retry stopped on HTTP 403. |
| Broad financial features | A source-reviewed one-company pilot stores cash, assets, equity and a borrowing narrative with explicit units and conservative knowledge timestamps; broader coverage remains incomplete | Extend the dated financial-feature dataset across issuers and historical periods. The four-field pilot is not connected to active/frozen models. Missing fundamentals and unreported total debt remain absent. |
| Full dependency coverage | Selected disclosed supplier links and traced paths exist, alongside a fictional demo graph | Broader lending, ownership, shared-holder, raw-material and geographic relationships with pre-event evidence and financial features. The original broad graph vision is incomplete. |
| Original named technology stack | Current graph uses NetworkX/SQLite and native PyTorch; document retrieval uses hybrid lexical and dense search with relationship context | Neo4j, PyTorch Geometric and a dedicated GraphRAG framework were proposed, not installed as that exact stack. Functional substitutions must remain explicit; adding library names would not establish predictive quality. |
| General document extraction | Earlier six reports plus a four-report 2025 transfer check are recorded. The first new run missed two forms; a metadata-layout fix corrected those regression cases. Two rasterized official pages passed OCR controls. PDF cache failures are retried atomically. Two natural image-only pages produced OCR text but failed their strict labels (0/2), including a monetary punctuation error | More genuinely unseen issuers and naturally scanned filings, labelled extraction checks and review of ambiguous links. Automatic candidate discovery does not establish verified supply relationships. |
| RAG answer quality | Seven reviewed documents now contain 1,366 passages. A twenty-question actual retrieval/generation check exposed annual-report routing and issuer-scope failures, which were fixed. The complete business-declaration reader repaired the two omissions: 20/20 known-case criteria, 6/6 targeted repeats, and a first-run three-issuer test of 10/10 narrow criteria. Production remains 1,366 passages; the fresh-source test uses a temporary corpus | Genuinely untouched issuer/period banks, repeated generated-answer factuality review and natural scans. The reviewed twenty cases are regressions after fixes; citations and keyword checks do not establish general accuracy. |
| GNN usefulness | A fixed transfer now covers 114 observations at six previously reviewed dates, with strict completed-label cutoffs and separate production/recall scores. A one-observed-session delay changed six labels; the historical-rate comparator still wins both groups. GNN and customer-link logistic remain weaker | More independent events and defensible out-of-time evaluation. Six retrospective clusters and wider supplier coverage do not establish relationship value; the active model was not changed. |
| Predictive accuracy and causal claims | Research target and historical comparisons exist; demo stresses have explicit assumptions | Independent evidence that relationship features improve prediction. Neither exposure tracing nor stock underperformance proves causal contagion. |
| Prospective results | Discovery, timestamped freezing and 20-session evaluator are implemented | New eligible events and actual completed market sessions. Latest recorded frozen checkpoint has 4/20 sessions; do not fabricate outcomes. |
| Device coverage | Chrome emulation at phone/tablet/desktop widths passed | Physical Android/iPhone and Safari checks; owner can help test these. |
| Deployment documentation consistency | Updated twelve-page report and seventeen-slide deck include the current coverage and actual RAG/model validation. The expired tunnel was recovered and the new public route verified; approved sign-in startup still returned result 0 | Permanent hosting and a publicly authorized live price feed remain unconfigured. The current temporary address comes from `Show-RippleRiskShareSetup.ps1`. |

## Fixes made during this audit

- The exchange dashboard, stock results and stock details now explicitly explain
  when no live provider is configured instead of silently hiding the feature.
- Configured quote snapshots are described separately from saved-close
  valuations, filters and sorting.
- Settings data-source text now distinguishes real exchange research from the
  fictional demo. It previously described all data as synthetic.
- Profile settings explain when Google sign-in is unconfigured.

Additional login/refresh work: persistent public-instance reuse, process-identity
checks, a Windows logon starter, public backup verification, separate provider
setup, browser revision polling, independent official-close checks and tests of saved/unsaved workspace retention. The explicitly approved login edit restores recovery navigation while keeping unconfigured delivery honest.
See `deploy/free-sharing.md`, `shared-refresh-browser-check.json` and
`live-feed-research.md`. These improvements do not enable a live quote feed.

This audit is
based on repository code, saved verification artifacts and provider documents.
It is not a claim that every service was newly exercised during this audit.
