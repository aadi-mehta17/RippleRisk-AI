# OCR repairs, additional issuer evidence and model negative controls

30 December 2026. This release continues the third part; it does not declare
the remaining research complete. No active or frozen prediction model changed.

## Source-backed coverage

Three original issuer reports were reviewed, including their rendered pages:

| Issuer | Reviewed evidence | Result |
| --- | --- | --- |
| Avishkar Infra Realty | Exact ISIN/BSE code on PDF page 2; real-estate management discussion on page 38 | Unclassified to Realty. Proposed solar/green-energy objects on pages 4/18 are not existing operations. |
| Cityon Systems India | Official report cover/CIN; unchanged business on page 20, trading declaration on 56, revenue note on 88 | Unclassified to Financial Services/share trading. The comparative revenue row says SALES OF SHARES; FY2025-26 revenue is nil. The similarly named software website was excluded. |
| AVSL Industries | Original issuer report page 88 lists plastic compounds, PVC filler, plastic/polyester tape, PVC boards and door frames | Provisional construction-materials label replaced with a reviewed Process Industries mapping. |

Sources and exact PDF hashes are in `checks/phase4-issuer-sources.json` and
`checks/phase4-additional-sources.json`. Cityon and AVSL identity mapping uses
the exact current directory name/ISIN and official issuer site/report; the
reviewed PDFs do not print those ISINs. These are reviewed business mappings,
not exchange-issued industry codes. Current coverage is **5,730 classified
of 5,743 active equities**, **69 issuer reviews**, **13 unclassified** and
**163 provisional** labels. The repeated exact-ISIN audit of **998** archives
still finds **78** unmatched histories and no omitted positive-volume record
among them. No symbol substitution, price imputation or corporate action was
inferred. Saved official closes remain dated December 30 on both exchanges.

Primary access failures remain unresolved: Encash HTTP 403, Filtra/Aar Shyam
HTTP 406, and the discovered older Turner report URL HTTP 404. Those labels
were not promoted using an aggregator. Cityon's original report was retrieved
by following its own investor-page links.

## OCR: automated spacing versus supervised numeric correction

An upright recognition-only crop reads `CONTENTS OF THE REPORT`, while the
first full-page pass joined `OFTHE`. The new generic retry accepts a change
only if two crop margins agree at confidence >= 0.9 and every non-whitespace
character is unchanged. It cannot alter a letter, digit, sign or negation.
Original text, scores and both crop bounds remain in the audit.

The contents-page number `09` was recognized as `60` with high confidence.
An upright numeric crop reads `09`, but machine confidence alone does not
justify rewriting the digits. The source image was visually checked and an
explicit correction recorded in `data/ocr_line_reviews.json`: exact PDF hash,
physical page, original line, preceding context, replacement and review time.
The reusable review tool rejects changed PDFs/context. It retains the original
`60` and its confidence; the source-reviewed value has no fabricated model
confidence. The reviewed candidate fixes both known errors while remaining
an OCR review candidate. No financial field or RAG admission is authorized by
a line correction alone.

| Check | Result | Scope |
| --- | --- | --- |
| Original Bhavik first pass | English 1/2; bundled 0/2 | Preserved unchanged |
| Bhavik after spacing repair | English 2/2 frozen page-level phrase criteria | Regression; does not verify the numeric `09` |
| All seven previously reviewed natural pages | English 7/7 frozen phrase criteria | Regression, not untouched data |
| New AVSL original image-only cover | English 1/1; bundled 1/1 | Labels frozen before first OCR; no financial table |
| Source-reviewed contents candidate | Spacing corrected and `60` to `09` independently reviewed | Supervised repair; original evidence preserved |

The eight convenience pages across four issuers do not establish general OCR,
table or numeric accuracy. Unreviewed OCR remains outside automatic indexing.
The review export does not mutate the PDF, index or financial dataset.

```powershell
.venv\Scripts\python.exe scripts/review_ocr_candidates.py PATH_TO_ORIGINAL.pdf NEW_OUTPUT.json
.venv\Scripts\python.exe scripts/evaluate_natural_scans.py --manifest checks/phase4-ocr-regression.json --cache-directory .local/phase4 --result-prefix NEW_REGRESSION_NAME --phase regression
```

## Financial basis and knowledge dates

Avishkar has both standalone and consolidated statements in the same report.
Four visually checked records were added: cash and assets from physical PDF
pages 89 and 129, all explicitly in INR lakhs. The pilot now contains **11
records across three issuers**. A mandatory `Basis` column and basis-specific
selection prevent standalone/consolidated figures from overwriting each
other. Existing seven records retain their reviewed standalone basis. Tests
cover both bases, missing basis, units, punctuation and historical cutoffs.

The current review timestamp is the conservative knowledge boundary. These
records cannot enter earlier backtests, and no active/frozen model uses them.
An unprinted total equity or total debt was not derived and labelled as reported.

## RAG: preserve failures and distinguish label adjudication

The six new Avishkar questions scored **5/6** frozen automated criteria, with
2/2 relevant-page and 2/2 absent-document checks. Manual review found the
business answer correctly identifies real estate, but the frozen criterion
also demanded develop/property wording not explicitly required by the
question. That score was not rewritten or the answer tuned to a synonym.
Solar diversification was correctly described as proposed.

A separate six-question AVSL/Cityon first pass scored **4/6**, retrieving only
1/3 labelled pages. Cityon's two failures were real:

1. Generic boilerplate displaced its explicit trading declaration.
2. A comparative FY2024-25 in the question was mistaken for the report period,
   rejecting the available FY2025-26 report before retrieval.

Report period selection now binds to an explicit annual-report reference.
Within the scoped issuer/period, a unique complete business declaration takes
priority over boilerplate. Proposal/resolution questions are excluded from
that direct current-business answer. The first repair reached 5/6, but a table
answer still returned the parent label 'Traded Goods' rather than 'shares'.
Explicit financial-note priority and a generic instruction to preserve the
most specific row, basis, units and year columns repaired the omission.
The final regression passes **6/6**, retrieves **3/3** labelled pages with MRR
1.0, and accurately distinguishes prior-year share sales from current nil
revenue. Baseline 4/6 and intermediate 5/6 remain separate artifacts.

The production index now includes **2,851 native passages across 11 reviewed
reports**. The former Cityon-absent negative in the initial Avishkar bank was
valid before Cityon entered the corpus; it is not reused as an absence test
after that addition. Known-case checks remain regressions, not new held-out
accuracy estimates. Keyword/citation criteria require factuality review.

## Model negative control

A protocol frozen before scoring refits the existing fixed customer-link
logistic using only completed earlier labels and first reproduces every saved
test probability within 1e-8. It then shuffles linked indicators within each
event **199** times, preserving link counts, price features and outcomes.
The 114 supplier observations at six already reviewed dates remain the sample;
1,194 shuffled event rows are not new disruption observations.

| Event-weighted Brier, lower is better | Recorded links | Mean shuffled links | Historical training rate |
| --- | ---: | ---: | ---: |
| All six events | 0.22789 | 0.22468 | 0.20272 |
| Production cuts | 0.22110 | 0.21537 | 0.18697 |
| Recalls | 0.23467 | 0.23399 | 0.21848 |

Recorded links do not beat these count-matched controls; historical rate still
wins both groups. Lower-tail rank diagnostics are 0.935 overall, 0.94 for cuts
and 0.765 for recalls. They are exploratory ranks, not formal causal p-values:
within-event exchangeability is unproven and six retrospective clusters are
small. No hyperparameters, source dates, training labels or active model were
changed to improve the result. More pre-event component/revenue evidence and
independent outcomes remain necessary.

## Delivery and owner-dependent gaps

See `phase4-release-check.json` for final checks. The existing report and slides
retain their research comparison tables and include the new scoped findings.
The clean shared copy retains public accounts and dedicated encrypted provider
settings; no private local accounts, portfolios or broker credentials are copied.

No owner action is needed for these changes. Owner involvement remains relevant
to physical iPhone/Safari testing and any account/permission needed for a
qualifying publicly redistributable true-live NSE/BSE feed. Permanent hosting
is deferred. Further primary coverage and validation remain research tasks;
actual future market sessions must elapse before prospective scoring.
