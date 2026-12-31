# Additional issuer review, source conflicts and model sensitivity

This batch continues coverage and validation. It does not complete the research
backlog or establish predictive superiority. Existing models, frozen predictions,
private credentials and dashboard design were not changed.

## Coverage and identity

Two business classifications were reviewed against original issuer reports:

| Issuer | Evidence | Published result |
| --- | --- | --- |
| Revati Media | [Current business profile, physical PDF page 24](https://revatimedia.in/wp-content/uploads/2026/09/REVATI-MEDIA-LTD-ANNUAL-REPORT-ALL-PAGES-final.pdf#page=24), corroborated by corporate information on page 50 | Media Entertainment & Publication; film-rights trading/content licensing. Its former chemicals business was not used as its current activity. |
| Williamson Magor | [Note 44, physical PDF page 114](https://wmtea.com/images/WILLIAMSON%20MAGOR_Annual%20Report_2025-26.pdf#page=114) | Provisional Financial Services label replaced with a reviewed investment-activity mapping. Note 43 reports RBI registration cancellation and an unresolved writ petition; this does not verify a valid NBFC licence. |

Exact ISINs come from the exchange directory; report identity uses the official
issuer site, current company name and CIN/listing identity. These are reviewed
business classifications, not exchange-issued industry codes. No financial
values or historical corporate-action mapping were admitted.

Coverage is **5,731 classified / 5,743 active equities**, **71 issuer reviews**,
**12 unclassified**, **162 provisional** and **78 missing histories**. Saved
official closes remain December 30, 2026 on both venues; these are not live quotes.

Two further retrieved sources remain unsuitable for an unqualified sector update:

* [Atma](https://atmaindustries.com/agm/Annual-report_Atma-Industries_2025-26.pdf):
  page 23 says no manufacturing, page 65 describes consultancy/trading, but page
  86 calls its segment auto-components manufacturing. Page 11 prints unverified
  `IN0000001234` and an unrelated website. Do not silently pick one description
  or join histories using the printed field.
* [Citurgia](https://citurgiabiochemicals.com/wp-content/uploads/2026/12/Citurgia-Annual-Report.pdf):
  the cover says March 2026, whereas the directors report on page 16 says year
  ended March 2025 and labels its table 2024-25/2023-24. Page 26 prints
  `INE795B01031`; pages 56/59 print `INE795B01023`. Factory lockout and revocation
  of equity-trading suspension are separate disclosures. No new manufacturing
  resumption event or uniquely current financial period was inferred.

Axentra's official investor page denied access (403); Seshachal's report remained
inaccessible, and its broad advertised activities do not establish the current
dominant sector. Quint's official site denied access; a growth press release
alone does not establish a replacement business classification. Shaival's site
failed to connect; its AGM notice proves identity, not activities. No TLS checks
or source-access controls were bypassed. The remaining labels stay visible.

## Missing histories

The refreshed exact-ISIN reconciliation covers **998 saved archives**, 499 per
venue. A new independent audit also scans all **499 BSE archives by security
code**, retaining other/blank ISINs only as potential review candidates. Across
all 78 missing-history securities it found **zero archived code candidates** and
**zero omitted positive-volume code rows**. No unsupported identifier substitution
or price imputation was performed.

Cityon and Jaisukh have conflicting cached `Active / Suspended` statuses. That
does not prove current suspension and was not used to deactivate them or remove
their missing histories. Absence from this window does not prove never traded.
See `history-identifier-review.json`, its per-security CSV, and the separately
hashed `data-coverage-audit.json`.

## OCR

Two original pages were visually labelled before their first OCR run: a genuinely
blank Citurgia FY2024-25 back page and Williamson's stylized WM logo page. Both
the bundled and English recognizers passed the two narrow controls. A blank
control now passes only when recognition returns no text; an unlabelled empty
expectation cannot silently receive a vacuous pass. These controls do not measure
financial-table or long-text accuracy. Unreviewed OCR remains excluded from RAG.
Earlier numeric and spacing first-pass failures remain preserved.

## RAG: first-pass failures and supervised repair

Eleven questions on four new original reports were frozen before generation.
The raw-source first pass passed **9/11 automated keyword/abstention criteria**,
but manual inspection found only **6/11 answers adequately supported with
material qualifiers**. One answer called a CIN a verified ISIN; another denied
manufacturing and then asserted auto-component manufacturing. Keyword passes
did not detect all source contradictions.

The repair adds explicitly reviewed disclosure records, bound to the exact PDF
hash and original physical page numbers. The answer router preserves conflicting
printed identifiers, manufacturing-status contradictions, period mismatches and
licence qualifications. It does not resolve them by guessing. General source
cautions accompany generated/business-declaration answers. Other issuers,
unrelated topics, future questions and ambiguous report combinations cannot
silently receive these records.

The reviewed regression passes **11/11 narrow criteria**, with the material
source cautions manually checked. This is a **supervised evidence intervention**,
not untouched generalization or pure generator accuracy. Relevant-page hit@4
remains **5/8** under the unchanged frozen page labels; it did not improve.
Review-backed answers can cite pages outside the retrieved four because the
reviewed record supplies those explicit pages. Do not count that as retrieval
success. A returned Williamson consolidated-note page also contains the
investment declaration, but the frozen relevant-page set was not retroactively
expanded to increase the score.

The local production corpus now has **4,558 native passages across 15 public
PDFs**, including the cautioned original text. Raw-source baselines and their
registry remain unchanged; the reviewed registry has a separate hash and file.

## Model sensitivity

Three target definitions were frozen before scoring: underperformance of 2.5,
5 and 7.5 percentage points versus NIFTY AUTO. The same fixed logistic models
were refitted using only earlier completed labels and training-only scaling.
The 5-point labels and probabilities reproduce the original saved evaluation.

| Underperformance cutoff | Historical-rate Brier | Price/kind Brier | Customer-link Brier |
| --- | ---: | ---: | ---: |
| 2.5 points | 0.24275 | 0.29396 | 0.30245 |
| 5 points | 0.20272 | 0.22166 | 0.22789 |
| 7.5 points | 0.14371 | 0.15124 | 0.15884 |

Lower is better. The historical baseline wins every definition and also wins
production cuts and recalls separately. Each definition has 114 observations
at the same six retrospective dates; 342 CSV rows are not 342 independent
observations. No cutoff was selected from these results. This is sensitivity
analysis, not new-event or prospective evidence. No active model was promoted.

Remaining work includes the 12/162 sector queue, wider independent OCR/RAG/event
evidence, verified financial and relationship coverage, and actual future
trading sessions for prospective scoring. No owner credential or approval is
needed for this research batch. Corrected primary disclosures are needed to
resolve the Atma/Citurgia contradictions safely.
