# Completion audit against the original RippleRisk proposal

This tracks implementation separately from evidence of predictive usefulness.

| Original goal | Implementation / evidence | Remaining constraint |
| --- | --- | --- |
| Financial and exchange data | Directory, adjusted study panel, daily NSE/BSE archives, data quality checks | Provider coverage and provisional sector labels remain visible |
| Company relationship graph | Source-linked disclosed graph, revenue shares, contract links and multi-step tracing | Additional links require primary evidence |
| Historical disruption research | Production cuts and recalls compared separately, component confirmation and graph ablation scripts | Small event sample limits conclusions |
| Graph learning | Two-layer PyTorch directed GNN plus no-edge ablation in `scripts/train_directed_gnn.py`; earlier fixed-message experiment retained | Four-event retrospective test does not establish benefit; GNN Brier was worse than no-edge model |
| Prediction evaluation | Time-separated experiments, Brier, ranking and calibration reports, bootstrap uncertainty | No strong claim of causal contagion or future accuracy |
| Portfolio stress testing | Direct/indirect exposure, scenario propagation, Monte Carlo and reports | Scenario assumptions are illustrative where evidence is missing |
| AI explanations | Local semantic retrieval and Ollama with source pages | Generated answer correctness still requires evaluation |
| Prospective testing | Discovery, timestamped forecasts, 20-session scoring, duplicate prevention | Real future events and sessions cannot be simulated as validation |
| Dashboard | React portfolio, market views, graph, studies, coverage and prospective status | Large frontend bundle warning remains |
| API and accounts | FastAPI, SQLite persistence, session isolation and integration suite | External provider flows need configured services |
| Public delivery | Multi-stage Docker build, persistent volume instructions, configured public host | A public deployment has not been provisioned |
| CI | Backend suite plus frontend verification and fresh-container smoke checks | The latest pushed run must be observed to pass |

The original Neo4j / PyTorch Geometric stack was a proposed architecture.
The current graph uses NetworkX and SQLite; semantic search uses exact cosine
over a small vector corpus. These functional substitutions should be stated in
the report. Installing a named technology does not establish model validity.

Current deliverables include source code, study tables, documentation PDFs,
presentation files, demo/viva notes, reproducible RAG setup and deployment
instructions. Previously generated slides and PDFs should be revised before
claiming they describe every later feature.
