# Broader coverage, model transfer and actual RAG checks

This is the earlier release record. The [29 December follow-up](dec29-price-rag-followup.md)
supersedes its current counts and repairs the two incomplete answers. Its 18/20
table refers to the preserved `issuer-rag-pre-business-fix-hybrid.json`; the
current regression file now records 20/20 narrow checks. Neither is a general
accuracy estimate.

This addendum supersedes earlier release counts where they differ. It records
implementation changes separately from research evidence and public availability.

## Data coverage

Four primary annual reports establish dated business descriptions for Ahimsa
Industries, Vera Synthetic, Salasar Exteriors and Contour, and Santosh Fine Fab.
Their exact company/ISIN matches and page URLs are in `data/issuer_sector_review.csv`.
The sector labels are reviewed mappings from those descriptions, not official
exchange sector codes. Salasar's FY2025-26 report describes agricultural-product
trading; an older real-estate description was not carried into this review.

| Measure | Before | After |
| --- | ---: | ---: |
| Eligible active equities | 5,744 | 5,743 |
| Classified equities | 5,718 | 5,722 |
| Unclassified equities | 26 | 21 |
| Issuer-reviewed sector labels | 56 | 60 |
| Provisional sector labels | 164 | 164 |
| Equities without matched archived history | 79 | 79 |

The eligible count fell because CAMLIN-RE1 is a rights entitlement rather than
ordinary equity. Numbered -RE1/-RE2 rights symbols are now recognized. Seventy-six
directory instrument types were corrected, with one active equity exclusion.
Trading records themselves were retained. Existing verified classifications were
preserved; a full replay from mixed-vintage raw reference caches was discarded
because it changed unrelated assignments.

All 994 saved raw archives were reconciled by exact ISIN. Both venues have 497
sessions and no one-venue-only dates. None of the 79 missing-history securities
had a matching observation in this saved window. No omitted positive-volume
trade was found. This does not prove they never traded or justify substituting
another ISIN. A bounded official BSE retry added no sectors: one response was
unverified, then HTTP 403 stopped the attempt. Source restrictions were respected.

Reproduce: `python scripts/audit_data_coverage.py`. Read `coverage-validation.json`,
`data-coverage-audit.json` and `missing-history-audit.csv` for detailed evidence.

## Directed-model transfer

The fixed architecture was applied to all nineteen eligible suppliers at six
previously reviewed disruption dates: 114 observations, versus the earlier
eight handpicked supplier outcomes at those dates. Those eight labels matched
the saved study. Only training outcomes ending before each test event were
used, including train-only scaling and three fixed seeds. The protocol was
written before this transfer run; no weights, hyperparameters or active forecasts
were selected using the results.

| Model | Event-weighted Brier | Production cuts | Recalls |
| --- | ---: | ---: | ---: |
| Training historical rate | 0.20272 | 0.18697 | 0.21848 |
| Price/kind logistic | 0.22166 | 0.20978 | 0.23354 |
| Price/kind plus customer link | 0.22789 | 0.22110 | 0.23467 |
| No-edge neural model | 0.23547 | 0.24513 | 0.22581 |
| Directed GNN | 0.23939 | 0.25061 | 0.22818 |

Lower is better. The historical-rate comparator wins both disruption groups.
The GNN-minus-baseline Brier difference is +0.03667; its exploratory event-cluster
resampling interval includes zero. Leave-one-event-out differences remain
positive. Six small retrospective event clusters do not establish general
accuracy, causality or incremental relationship value. Recorded customer links
do not establish the maker of every recalled part. Current/frozen model outputs
were not promoted or altered.

Reproduce: `python scripts/evaluate_gnn_transfer.py`. The protocol, split dates,
input hashes, cluster comparisons and predictions are recorded separately.

## Actual retrieval and generated answers on new issuers

Four full annual reports plus the earlier corpus form 1,366 passages across
seven documents. Twenty questions/page labels were frozen from primary sources
before the first retrieval/generation run. The generator was the installed local
`qwen2.5:1.5b-instruct`; retrieval used the installed MiniLM model.

| Check | Original run | Revised full run |
| --- | ---: | ---: |
| Relevant labelled page in top four | 8/8 | 8/8 |
| Absent named report rejected by retriever | 0/4 | 4/4 |
| Answerable responses meeting every narrow criterion and citing source | 0/8 | 6/8 |
| Total narrow automated answer criteria | 10/20 | 18/20 |

The original annual-report wording bypassed document retrieval in the assistant,
even when the retriever itself found the right page. Generated answers then
included wrong locations, invented business descriptions and unrelated model
statistics. The corrected router treats annual reports as documents. Issuer
filtering precedes candidate truncation; declared fiscal periods are respected.
Unknown leading report names can abstain instead of returning another company.

The revised lexical-only ablation retrieved six of eight labelled pages,
versus eight for hybrid retrieval. This small comparison supports retaining the
semantic layer here; it is not a general embedding benchmark. Hybrid reciprocal
rank fell from 0.85417 to 0.79167 even though source purity/absence handling
improved, so no across-the-board ranking improvement is claimed.

Manual review matters: the final full run omitted PET from one product summary
and twine from another. It also generated repetitive, unrelated promoter text
after an otherwise correct missing-share abstention. The generic excerpt-scope
and stop-after-abstention guard fixes that output class; a separate live-model
follow-up is recorded in `issuer-rag-abstention-followup.json`. It does not turn
the original full run into a 20/20 result. Automated abstention/string checks
missed that quality issue. Appended URLs are not proof of claim entailment.

Baseline, routing-only, prompt-only, final full run and lexical ablation are all
preserved. The full final run predates the last deterministic truncation guard;
the follow-up and focused tests check that guard. Stochastic output variation,
larger independently held-out issuers, natural scans, retrieval completeness and
unsupported-claim evaluation remain research limitations.

## Software and public delivery

The complete backend suite passed 139 tests. Seven focused answer/validation
tests also passed after the last abstention guard. No frontend source changed.
The seven-document production index rebuilt successfully. Account-preservation
checks cover the isolated public database; private provider settings stay excluded.

An expired accountless tunnel returned `Tunnel not found` while its process was
still alive. Sharing now detects that registration failure, retains log paths,
handles empty startup logs and atomically records partial startup state for
retries. Replacement registration first encountered DNS NXDOMAIN. After propagation,
the public health endpoint returned HTTP 200 and the updated shared server
reported 1,366 hybrid passages and 5,743 eligible equities. Registration alone
was not treated as reachability; the successful HTTP check is recorded in
`validation-release.json`. The temporary URL changed.

Google OAuth and a public SMTP sender still need owner authorization. Follow
`shared-login-setup.md`; the new `Show-RippleRiskShareSetup.ps1` command prints the
current exact callback without reading secrets. Wider financial/dependency
coverage, independent prospective outcomes and a public-display-authorized true
live feed remain outstanding.
