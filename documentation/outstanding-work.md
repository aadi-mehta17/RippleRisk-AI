# RippleRisk: outstanding work and deployment differences

This is the current scope audit after the mobile update. A feature existing in
source code is not the same as that feature being configured, working on the
public copy, or validated on unseen data. Earlier blanket completion statements
were too broad. Future status summaries must check each of those separately.

## Current checkpoint — 1 January 2027

The detailed table below retains earlier audit evidence; its dated counts are
historical, not the latest coverage totals. The latest completed release is
documented in [phase-nine validation](phase9-validation.md). It records 5,743
active listings, 5,731 classified, 12 unclassified, 159 provisional labels and
77 missing histories, with 5,764 RAG passages across 18 public PDFs. Broader
coverage, independent OCR/RAG tests, relationship evidence and predictive
validation remain research work. No general accuracy or model superiority is
claimed, and future observed trading sessions cannot be supplied in advance.

The new eight-question regression passes its frozen criteria after retrieval
fixes and explicit source-conflict reviews. Its service-available raw retry
passed 6/8; the earlier connection-error/duplicate-source run remains preserved.
Atma was previously reviewed, so it is not a new annual-report issuer sample.
Three pages of its newly evaluated scanned results filing score 2/3 English
and 0/3 bundled before supervised repair. Two new Suzuki Motorcycle recall
dates give opposite aggregate model winners at the two timing alignments.
No sector label or active model was promoted on that evidence.

The [expanded live-feed investigation](live-feed-research.md) adds TrueData,
QuantXpress, current FYERS terms, NSE usage policy and the SEBI May 2026
educational-data circular. No qualifying free public true-live NSE/BSE feed has
been established. Provider/exchange permission for the actual use, including
the educational/research scope, remains a prerequisite. The prepared
[inquiry draft](live-feed-provider-inquiry.md) has not been sent. No broker key
is needed from the owner before that eligibility is established.

Google and email setup are already complete for the current public origin;
this investigation does not require repeating those steps. Frontend design
remains deferred. Stable hosting and physical-device checks remain separate
owner/service dependencies. A research documentation update does not complete
the outstanding live-feed integration or the continuing validation work.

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
| Public Google sign-in | Completed for the current tunnel: dedicated public client, owner-confirmed account link and real Google-only login passed; private providers remain excluded | Changed tunnel domains require a matching callback and origin reconfiguration. Stable hosting remains deferred. See public-auth-validation.json. |
| Public verification, recovery and email alerts | Dedicated Gmail sender configured with a new owner-created app password. A unique SMTP test and an actual recovery email both reached the real Inbox; Google verified the account email | No actual password change was performed. Recovery-token consumption remains covered by isolated integration tests. Alerts require user opt-in and use saved closes. |
| Shared-copy maintenance | Implemented: locked 15-minute sync of committed public data/models, validation and rollback, account-preserving market rebuild, public RAG/ledger maintenance and status reporting; browser revision checks retain unsaved edits | Upstream source failures and absent future observations remain explicit. Source-code releases use `Share-RippleRisk.ps1 -Update`; automatic data sync does not execute newly fetched code. |
| Market-data completeness | Fresh exact-ISIN audit checked 998 raw archives through 30 December: 163 provisional sectors, 13 unclassified equities and 78 without a matched archived observation. Thirteen dated issuer reviews were added across five passes; one active rights entitlement was excluded | Continue primary-source verification, dated corporate-action mappings and permitted source retries. No missing price was imputed. BSE sector retry stopped on HTTP 403. |
| Broad financial features | A source-reviewed three-company pilot has 11 records for cash, assets, equity and a borrowing narrative, with explicit units, standalone/consolidated basis and conservative knowledge timestamps; broader coverage remains incomplete | Extend the dated financial-feature dataset across issuers and historical periods. The eleven-record pilot is not connected to active/frozen models. Missing fundamentals and unreported total debt remain absent. |
| Full dependency coverage | Selected disclosed supplier links and traced paths exist, alongside a fictional demo graph | Broader lending, ownership, shared-holder, raw-material and geographic relationships with pre-event evidence and financial features. The original broad graph vision is incomplete. |
| Original named technology stack | Current graph uses NetworkX/SQLite and native PyTorch; document retrieval uses hybrid lexical and dense search with relationship context | Neo4j, PyTorch Geometric and a dedicated GraphRAG framework were proposed, not installed as that exact stack. Functional substitutions must remain explicit; adding library names would not establish predictive quality. |
| General document extraction | Earlier six reports plus a four-report 2025 transfer check are recorded. The first new run missed two forms; a metadata-layout fix corrected those regression cases. Two rasterized official pages passed OCR controls. PDF cache failures are retried atomically. The original natural-scan baseline failed 0/2. English OCR and a conservative numeric-only crop retry now pass both known regressions; the first English transfer passed 3/3 additional pages versus 1/3 bundled. A further two-page Bhavik first pass scored 1/2 English versus 0/2 bundled; joined spacing and a page-number error remain unresolved. A whitespace-only crop-consensus fix passes seven known-page phrase checks; a separate source-bound review corrects 60 to 09 while retaining raw evidence. A new AVSL cover passed both recognizers. Unreviewed OCR stays outside automatic RAG indexing | More genuinely unseen issuers and naturally scanned filings, labelled extraction checks and review of ambiguous links. Automatic candidate discovery does not establish verified supply relationships. |
| RAG answer quality | Eleven reviewed reports now contain 2,851 native passages after three further source reviews. A twenty-question actual retrieval/generation check exposed annual-report routing and issuer-scope failures, which were fixed. The complete business-declaration reader repaired the two omissions: 20/20 known-case criteria, 6/6 targeted repeats, and a first-run three-issuer test of 10/10 narrow criteria. The earlier three-issuer test uses a temporary corpus; further Avishkar first-pass criteria scored 5/6 (one overstrict label), and a six-case AVSL/Cityon bank improved from 4/6 to 6/6 after generic period, declaration and table-note fixes | Genuinely untouched issuer/period banks, repeated generated-answer factuality review and natural scans. The reviewed twenty cases are regressions after fixes; citations and keyword checks do not establish general accuracy. |
| GNN usefulness | A fixed transfer now covers 114 observations at six previously reviewed dates, with strict completed-label cutoffs and separate production/recall scores. A one-observed-session delay changed six labels; the historical-rate comparator still wins both groups. A separate supplier-holdout logistic check covers 114 observations and also favors historical rate for cuts and recalls. GNN and customer-link logistic remain weaker. Four additional Toyota recalls add 76 observations: historical-rate Brier 0.27988 versus 0.31795 price/kind, also winning after a one-session delay. Unknown component links are excluded. A 199-draw within-event link-shuffle control reproduces saved logistic predictions and still favors the historical rate; actual links do not beat mean shuffled-link error | More independent events and defensible out-of-time evaluation. Six retrospective clusters and wider supplier coverage do not establish relationship value; the active model was not changed. |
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

Latest scoped expansion: [additional issuer and manufacturer validation](phase3-validation.md). Failures and untouched first-pass results are retained; further research is not claimed complete.

Latest continuation: [OCR repairs, additional issuer evidence and model negative controls](phase4-validation.md). Broader research remains incomplete; no active model was promoted.
