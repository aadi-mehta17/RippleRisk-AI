# Completion audit against the original RippleRisk proposal

This tracks implementation separately from evidence of predictive usefulness.

The [29 December follow-up](dec29-price-rag-followup.md) records the current
approved login fix, independent closing-price refresh, repaired product answers,
fresh-source checks, timing sensitivity and reviewed financial-feature pilot.
Its limitations supersede older result counts below.

For current public-instance gaps, live-price requirements and external-service
differences, read [outstanding-work.md](outstanding-work.md). That newer audit
supersedes blanket completion claims and the earlier deployment exclusion below.

| Original goal | Implementation / evidence | Remaining constraint |
| --- | --- | --- |
| Financial and exchange data | Directory, adjusted study panel, daily NSE/BSE archives, data quality checks | Provider coverage and provisional sector labels remain visible |
| Company relationship graph | Source-linked disclosed graph, revenue shares, contract links and multi-step tracing | Additional links require primary evidence |
| Historical disruption research | Production cuts and recalls compared separately, component confirmation and graph ablation scripts | Small event sample limits conclusions |
| Graph learning | Two-layer PyTorch directed GNN plus no-edge ablation in `scripts/train_directed_gnn.py`; earlier fixed-message experiment retained | Four-event retrospective test does not establish benefit; GNN Brier was worse than no-edge model |
| Prediction evaluation | Time-separated experiments, Brier, ranking and calibration reports, bootstrap uncertainty | No strong claim of causal contagion or future accuracy |
| Portfolio stress testing | Direct/indirect exposure, scenario propagation, Monte Carlo and reports | Scenario assumptions are illustrative where evidence is missing |
| AI explanations | Six-case live review, source guards for observed errors and preserved before/after outputs | Regression cases do not establish general accuracy |
| Prospective testing | Discovery, timestamped forecasts, 20-session scoring, duplicate prevention | Real future events and sessions cannot be simulated as validation |
| Dashboard | React portfolio, market views, graph, studies, coverage and prospective status | Large frontend bundle warning remains |
| API and accounts | FastAPI, SQLite persistence, session isolation and integration suite | External provider flows need configured services |
| Public delivery | Docker build and a separately approved clean Cloudflare tunnel are available | Temporary link requires this laptop; permanent hosting and durable public storage remain deferred |
| CI | Backend, frontend and fresh-container checks; local OCR and real desktop/mobile browser checks | Optional heavy models remain separate from minimal CI |

The original Neo4j / PyTorch Geometric stack was a proposed architecture.
The current graph uses NetworkX and SQLite; semantic search uses exact cosine
over a small vector corpus. These functional substitutions should be stated in
the report. Installing a named technology does not establish model validity.

Current deliverables include source code, study tables, documentation PDFs,
presentation files, demo/viva notes, reproducible RAG setup and deployment
instructions. The final twelve-page report and seventeen-slide deck now describe
the release checks, newer filing regressions and approved Windows sign-in
startup. `fresh-setup-check.json` records an independent Windows
environment install and offline model retrieval. `gnn-error-analysis.json`
records event, disruption-type and calibration results; the baseline remains
better supported. A clean temporary public tunnel is running. Permanent
hosting, public provider authorization, wider evidence coverage and future
market outcomes remain outstanding; see the current gap audit above.

The latest [validation addendum](coverage-model-rag-validation.md) records four
dated issuer sector reviews, the numbered-rights correction, 994 raw archive
checks, a 114-observation/six-event GNN transfer and twenty actual RAG questions.
The historical-rate model still wins; two generated answers remain incomplete.
These changes do not establish general predictive or RAG accuracy. The updated
clean public instance passed health and account-retention checks after a tunnel
expiration/DNS recovery. Google/email setup still requires owner authorization.

The later OCR/coverage follow-up records 65 reviewed issuer labels, 16 remaining unknown sectors, seven financial records across two issuers, conservative OCR retry and unreviewed-scan quarantine. Supplier-holdout logistic validation still favors the historical rate. These scoped improvements do not establish broad OCR or future predictive accuracy.

The current public instance also passed dedicated Google account linking and Google-only login, plus real Inbox receipt for a unique SMTP test and a recovery email. No password was changed. See public-auth-validation.json; temporary-domain callback changes still require reconfiguration.
