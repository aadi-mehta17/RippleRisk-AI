# 29 December price refresh, approved login changes and RAG repair

The owner authorized automatic technical fixes and required approval before UI
or design changes. The login proposal was explicitly approved before editing:
restore Forgot password, remove three long login paragraphs, and explain email
recovery availability only inside recovery. Other UI layouts were retained.

## Prices and public refresh

The dashboard was running, but its prices ended on 28 December. The previous
15-minute worker only checked committed GitHub snapshots; it did not itself
fetch newly available exchange files. Today's official NSE and BSE archives
were downloaded, validated and published. Both venues now end on 29 December,
with 498 observed sessions each. Four stocks on each venue were checked against
their exact-ISIN archive rows and all eight public prices matched.

`src.saved_price_refresh` now checks completed-day archives every public cycle,
even when Git is unchanged. It preserves reviewed issuer classifications,
validates/stages the market snapshot, transactionally rebuilds market tables
and restores previous files if database import fails. Accounts are not replaced.
An older Git snapshot cannot overwrite newer local closes, and a Git outage
does not stop an independent exchange-source check. Source failures retain
previous data and appear in status alongside the actual per-venue price dates.
Dependent prospective/RAG/alert jobs run after a detected price-date change.

The 19:00 IST/weekday target is a publication convention, not a verified holiday
calendar. Public availability, source outages and holidays remain explicit.
These are official **end-of-day closes**, not a licensed true-live quote feed.
Missing/untraded securities are not assigned invented prices. Read
`today-price-refresh-check.json` for eight direct public-price comparisons.

## Login and recovery

The approved login edit restores the recovery button regardless of sender
configuration and removes the shared-account/provider diagnostic paragraphs
from sign-in. With SMTP unavailable, recovery shows a short explanation and
does not offer a misleading send action. With delivery configured, its existing
reset-link flow remains available. The signup layout was left unchanged.

Real Chrome checks passed at 390 and 1366 pixels for both provider states:
visible recovery button, clean login, correct unavailable/available behavior,
back navigation, no horizontal overflow and no page errors. The available-email
case intercepts the API response: no email was sent and it does not establish
inbox delivery. Actual public SMTP and Google consent still need the owner's
dedicated configuration described in `shared-login-setup.md`.

## The two incomplete answers

Ahimsa's response omitted PET; Vera's omitted twine. A generic annual-report
business-declaration reader now preserves the complete explicit activity clause,
qualifiers and page citation. It has no issuer/product lookup list. Ambiguous,
incomplete, subsidiary or unrelated customer/causal questions defer to the
existing answer path. The correct declarations avoid lossy generation.

The original 18/20 output is preserved in
`issuer-rag-pre-business-fix-hybrid.json`. All twenty frozen narrow criteria now
pass. Each repaired case also passed three independent actual retrieval calls
with generation forbidden on the explicit-declaration branch: six of six.
This is regression evidence after fixes, not a general accuracy claim.

Three newly collected primary annual reports were then checked with ten questions
frozen before their first retrieval/generation run. All three labelled pages
were retrieved and all ten narrow criteria passed. Their complete native-text
passages plus the existing production corpus formed a temporary 2,128-passage
validation index. Naturally scanned pages were excluded from that native-text
test. The production index remains seven documents / 1,366 passages. Native
business facts passed manual source review; appended URLs and keyword checks
alone still do not prove every possible claim.

## More source coverage and financial data

Primary business statements were reviewed for Bharat Textiles & Proofing,
Mahesh Developers and Woodsvilla. Sector mappings are reviewed interpretations,
not official exchange sector codes. Unclassified equities fell from 21 to 18,
issuer-reviewed labels rose from 60 to 63, and the new daily observations reduced
history gaps from 79 to 78. Exact-ISIN reconciliation covers 996 raw archives;
no omitted positive-volume observation was found among those 78 gaps.

Bharat's business section is current, but some financial notes reuse inconsistent
dates; those figures were not imported. Pithampur's issuer site failed TLS
verification, so it was not used to promote a label. Certificate checks were not
disabled. Woodsvilla's issuer name and CIN were checked on its own report cover;
the sector evidence is its native hospitality-segment disclosure on page 28.

The financial-feature pilot contains four visually source-verified Woodsvilla
records: cash, assets, equity and an explicit no-borrowings-during-year narrative.
The original balance sheet says **Rupees in Hundreds**. Cash of 42,488.30 in
those units converts to INR 4,248,830.00. The borrowing narrative is not converted
into an unreported total-debt balance. Knowledge is conservatively bounded by
the review timestamp; fiscal year and auditor signature are not treated as
publication dates. Earlier backtests exclude these records, missing fields
stay absent, and ambiguous numeric punctuation/units are rejected. This
one-company pilot is not comprehensive fundamentals or an active-model feature.

## Model timing sensitivity

The same six dates / 114 supplier observations were recomputed after a delay of
one observed benchmark session. Six outcome labels changed. Overall Brier was
0.21091 for historical rate and 0.25051 for GNN in the delayed window, versus
0.20272 and 0.23939 in the original window. Historical rate still won production
cuts and recalls separately. Scaling/training cutoffs and three seeds stayed
fixed; no favorable timing window or active/frozen model was selected from
these reviewed outcomes. This remains a small retrospective diagnostic.

## Natural scans exposed an unresolved extraction limit

Two actual image-only pages from Woodsvilla's annual report were tested without
rasterizing originally searchable text. Both required OCR and produced text,
but neither passed all strict predeclared labels: 0/2. Spacing was collapsed,
and the cash punctuation changed from `42,488.30` to `42.488.30`. Post-hoc
space-insensitive diagnostics recover the borrowing negation, but do not replace
the original score. Financial values in the pilot came from visual source review,
not automatic OCR output. Review flags stay enabled; broader natural-scan and
financial-table extraction work remains necessary.

## Verification

The full backend suite passed 157 tests. TypeScript, 21 frontend tests and the
production build passed. Account-preservation checks passed on the real shared
instance; recovery browser checks used no real account creation or email sends.
Source/market updates, login fixtures and research protocols are recorded in
their JSON files. Future market outcomes, broader held-out issuer/event coverage,
natural OCR reliability, public provider authorization and genuine free live-feed
redistribution permission remain distinct outstanding constraints.

The later [OCR and coverage follow-up](ocr-coverage-model-followup.md) repairs the two known scan regressions, expands reviewed sectors to 65 and the financial pilot to two issuers, and records a separate supplier-holdout test. The failures above are preserved historical results.
