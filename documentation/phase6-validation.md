# Further source coverage, scanned tables and draft-offer grounding

31 December 2026. This follows the published phase-five release. It preserves
all original first-pass failures, existing models and frozen forecasts. The
shared dashboard still uses recorded exchange closes, not live quotes.

## One further sector review

The original issuer-hosted Automobile Products of India FY2025-26 report was
retrieved from its investor-information page. Its cover identifies BSE 505032
and CIN L34103MH1949PLC326977. Physical page 19 calls the single segment
Management Services; Note 27 on physical page 64 calls it Consultancy Services.
Both support a broad **Commercial Services** mapping, rather than assumed
current auto-component manufacturing. The exact current ISIN INE0NY101012 is
from the directory, not printed in the reviewed report. Other securities of
the same issuer were not mapped or joined.

This replaces one provisional label. The updated active-equity totals are
**12 unclassified**, **161 provisional** and **72 issuer-reviewed** classifications.
The review CSV has 73 total rows, including a row outside the current active
equity population. Identity fields, price observations and the saved price
file were checked unchanged. The directory snapshot now records December 31;
the latest actual closes remain December 30 for both venues. All **78 missing
histories** remain explicit; refreshed audits match the new directory hash.

The reviewed source and PDF hash are in `checks/phase6-coverage-sources.json`.
The report's precise management-versus-consultancy naming difference is retained,
and its financial values were not admitted to the financial-feature pilot. This
new PDF was reviewed for sector evidence; it is not automatically added to RAG.

## Independent scanned-page OCR

The original NSE-hosted Shaival April 2026 signed results has 21 pages, of which
17 have no extractable native text. Three original scanned pages were visually
labelled before OCR: standalone profit/loss (physical page 9), its business
note (10), and consolidated profit/loss (18).

Both recognizers recovered all frozen phrases/numbers on the two table pages.
On the operating note, the bundled recognizer joined words and failed both
literal phrase checks; the English recognizer retained the required spacing.
Overall first-pass page criteria are **2/3 bundled versus 3/3 English**. No
recognizer changes or labels were tuned on these pages. This supports a narrow
transfer check, not a general OCR accuracy claim.

Numbers appearing somewhere on a page do not prove row/column alignment, units,
statement basis or financial correctness. Neither these scanned values nor the
unreviewed OCR pages enter the financial features or production RAG automatically.
All raw recognition/audit output and frozen first-pass criteria are retained.

The scanned operating note describes property rental and other income. A later
NSE-hosted November draft-offer background lists construction, transportation,
logistics and software/IT activities. These sources do not independently resolve
Shaival's dominant current business, so its sector remains provisional. A draft
offer is not treated as evidence of an acquisition outcome or a disruption event.

## New RAG first pass and repair

Six questions were frozen before generation on the complete original 82-page
Shaival draft-offer filing, with the earlier corpus as distractors. Raw first
pass: **4/6 narrow criteria**, with **3/3** labelled relevant pages retrieved
within four results and **1/1** absent annual-report control rejected. Manual
review found an invented all-digit CIN and an unsupported transaction-status
conclusion based on approval language.

The repair is generic: a CIN question reads a uniquely labelled literal CIN
field and states that quotation does not independently verify registration;
missing, invalid or conflicting fields receive an excerpt-scoped abstention.
Explicit target-company fields can be distinguished from other parties' fields.
Draft-offer completion questions without an explicit completion statement now
abstain instead of inferring completion or noncompletion from approval terms.
There is no company/value lookup table in either guard.

An intermediate repair scored 5/6: it stopped inventing a CIN but abstained
because the selected chunk lacked the full field. The correct page had been
retrieved, demonstrating a limit of page-level hit@4. Complete labelled-CIN
fields now receive priority before same-page diversity deduplication, and a
separate overlapping-chunk test protects that behavior. The intermediate
result is preserved alongside the original raw baseline.

A repeat of the older twenty-question bank also exposed a scorer limitation:
one correct answer said the source "does not include" the requested customer
share, while the frozen abstention matcher did not recognize "include". That
19/20 automated intermediate result and its manual explanation are retained;
the metric was not silently redefined to count it as a pass.

The raw baseline is immutable. Follow-up output is a regression check after
seeing these failures, not untouched model accuracy. The protocol, original
source hash and source links remain separate from the production index; adding
a temporary draft-offer validation source does not mean an annual report was
indexed or that the transaction completed.

## Approved account-header correction

The user approved replacing the misleading Demo data fallback on Profile and
account-settings pages with **Account settings**. The correction covers Settings,
Profile, Preferences, Notifications and Privacy. Layout and styles are preserved;
demo workbench pages retain their demo-data disclosure.

## Access limits and remaining work

The identified Carnation BSE attachment returned 404 and was not substituted with
an aggregator classification. Ace Engitech and Aris original sites were not
accessible through the research tool. No denial or TLS check was bypassed.

The 12/161 review queue, 78 missing histories, broader financial/relationship
coverage, larger independent OCR/RAG/event samples and actual future prospective
outcomes remain open. No active model has been promoted. The permanent-hosting
and permitted free true-live NSE/BSE-feed questions remain separate limitations.

Primary sources:

* [Automobile Products current annual report](https://www.apimumbai.com/uploads/Investor-relations/pdfs/annual-report--2025--26-3365.pdf#page=64)
* [Shaival original signed results](https://nsearchives.nseindia.com/corporate/SHAIVAL_24042026154009_Shaival_outcome_signed.pdf#page=10)
* [Shaival original draft offer](https://nsearchives.nseindia.com/corporate/SHAIVAL_05112026174743_Draft_letter_of_offer_with_covering_letter.pdf#page=38)
