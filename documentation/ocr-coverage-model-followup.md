# OCR repair, issuer coverage and supplier transfer follow-up

## OCR: preserve failure evidence and repair recognition

The original two-page natural-scan baseline remains unchanged at 0/2 in
`natural-scan-baseline.json`. The pinned English PP-OCRv3 recognizer first
recovered the borrowing negation and word spacing: 1/2 original regressions.
Before the first OCR run, three further original image-only pages were visually
labelled: Woodsvilla pages 45 and 50, and a new Sihora report cover. The bundled
recognizer passed 1/3; the English recognizer passed 3/3. That first-run output
is preserved in `natural-scan-english-first-pass.json`.

A generic numeric-only bounding-box retry subsequently repaired the remaining
cash punctuation regression, reading `42,488.30` instead of `42.488.30`. A retry
must preserve every digit, sign and final decimal places, be a valid monetary
format, score at least 0.9, and improve confidence by more than 0.01. Dates and
mixed narrative lines are not repaired. The original reading and both scores
are retained. No issuer, cash amount or product lookup list is used.

The final regression replay passes both original pages and all three additional
pages. This does not replace the original baseline or make the reused pages
held-out evidence. Every OCR extraction still requires review; confidence is
not a probability of financial correctness. Unresolved multi-period tokens
(including dotted dates) remain explicit warnings. Signs, year columns, units,
field associations and unsupported languages require separate review.

Unreviewed OCR pages are quarantined from automatic RAG indexing. Mixed PDFs
retain searchable native pages; failed extraction cannot leak a partial scan
into retrieval. The OCR review ledger retains candidate text and provenance.
The production reviewed index still uses seven documents / 1,366 passages.
Financial records are added only after source review, never from OCR alone.

The English model is optional, downloaded once into `.local/models`, and verified
against a pinned SHA-256. Requests never download weights. The clean sharing
script copies only this exact verified public model; private settings and
accounts remain excluded. Missing weights use the explicitly labelled bundled
recognizer; corrupt weights fail closed. English/Latin recognition is the scope
of this upgrade, not general multilingual OCR.

Model source: [maintainer repository](https://huggingface.co/SWHL/RapidOCR/tree/1cfba2e90fc938db55889873735088de210cc173/PP-OCRv3),
[RapidOCR models](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/).

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-ocr-optional.txt
.venv\Scripts\python.exe scripts/setup_ocr.py
.venv\Scripts\python.exe scripts/evaluate_natural_scans.py --download
```

The evaluator checks frozen PDF hashes, copies original image-only pages and
refuses changed sources. It does not turn searchable text into synthetic scans.
The labels are literal phrases with normalized whitespace and ignored commas;
small convenience samples do not establish population accuracy.

## Coverage: two more business reviews and a second financial issuer

Official FY 2025-26 issuer reports establish Sihora's narrow woven textile
manufacturing (PDF page 4) and Infra Industries' plastic manufacturing/trading
(PDF pages 65 and 81). Company identity/CIN were reviewed on the official sites;
exact ISINs come from the exchange directory, not a claim that the reports print
them. No historical ISIN/corporate-action substitution was inferred.

Issuer-reviewed sector coverage rises from 63 to 65. Unclassified active equities
fall from 18 to 16. There are still 164 provisional labels and 78 equities without
an archived trade observation across 996 archives. The exact-ISIN audit was rerun
after publication; no positive-volume observation was silently dropped.

The separate financial pilot grows from four records / one issuer to seven
records / two issuers. Sihora page 37 was visually reviewed: cash 5.05 lakh,
assets 1,947.21 lakh and equity 1,604.41 lakh at 31 March 2026. Explicit lakh units
convert cash to INR 505,000.00. Knowledge is bounded by the actual review timestamp,
not by fiscal period or auditor date. Earlier backtests exclude these disclosures.
No missing debt value is inferred and no active/frozen model uses this pilot.

- [Sihora official report](https://sihoragroup.com/wp-content/uploads/2026/09/Sihora-Annual-Report_2025-26.pdf)
- [Infra official report](https://www.infra.co.in/pdf/Final_Annual%20Report%20Final%20FY%2025-26.pdf)

## Validation: exclude the tested supplier from training

`checks/supplier-holdout-protocol.json` was recorded before running the fixed
logistic experiment. Each test supplier is excluded from every training row;
only labels completed before that test date are eligible. Training-only scaling,
C=1, and max_iter=1000 stay fixed. No hyperparameter or model promotion uses the
results. Split audits record all 114 supplier/date tests across nineteen suppliers
and six previously reviewed events.

| Event-weighted Brier (lower is better) | Overall | Production cuts | Recalls |
| --- | ---: | ---: | ---: |
| Held-out training historical rate | 0.20040 | 0.18491 | 0.21589 |
| Price and disruption-kind logistic | 0.21603 | 0.20066 | 0.23140 |
| Price/kind plus recorded customer link | 0.21601 | 0.19980 | 0.23222 |

Links slightly improve the logistic production result and worsen recalls, while
the historical-rate comparator remains best in both. This tests issuer transfer
on known event dates, not previously unseen disruptions, confirmed makers of
every affected component, general financial causality or prospective accuracy.
The graph model was not retrained by this experiment. The earlier GNN and
one-session sensitivity results remain preserved.

```powershell
.venv\Scripts\python.exe scripts/evaluate_supplier_holdout.py
.venv\Scripts\python.exe scripts/audit_data_coverage.py
.venv\Scripts\python.exe -u -m unittest discover -v
```

## Where the owner is needed

No owner input is needed for these OCR, coverage and validation changes. Public Google OAuth and email are now configured for the current tunnel. A real owner-confirmed account link, Google-only returning login, unique SMTP test and actual recovery-message Inbox receipt passed. New Google identities can enter without prior password signup; that path passed an isolated mocked-provider integration test. Secrets remain in dedicated Windows-encrypted local settings. See `public-auth-validation.json` and `shared-login-setup.md`.

True-live NSE/BSE public display remains unconfigured: a provider must confirm a
free arrangement and redistribution rights. Signing into a free personal broker
API alone does not establish those rights. Permanent hosting remains deferred;
the current tunnel requires this laptop to stay online. Physical iPhone/Safari
checks would also benefit from the owner's device. Actual later market sessions
must elapse before prospective scoring; they cannot be fabricated.

## Verification and delivery

All 167 backend tests passed, including OCR retry/evidence retention and mixed native/OCR quarantine. The generated-scan manufacturer regression passed. Production reindexing retained 1,366 passages across seven documents. Frontend design/source is unchanged in this batch; its previous 21-test build remains the same and CI rechecks it on release. TMT source discovery failed DNS resolution and Carnation returned HTTP 406; neither label was promoted. The updated twelve-page report and seventeen-slide deck preserve earlier tables and record the new scoped findings. The real public Google/email checks on 30 December are independent of the prior private-provider checks.

## Release-copy maintenance regression

Final rollout verification reproduced a skip bug: a release could already copy new filing/model files, causing the next sync to report zero changed files and skip dependent discovery/indexing jobs. A separate committed-snapshot flag now triggers those jobs once even when file contents already match, and resets on an unchanged snapshot. Two focused regressions cover actual Git/file synchronization and the dependent-job dispatch; normal unchanged-snapshot skipping remains tested. A public follow-up pass checked the current announcement cache: zero eligible new disclosures/disruptions, 46 baseline observations, zero forecasts and zero completed results. No synthetic outcomes or retrospective forecasts were inserted.

The final post-fix backend run passed all 169 tests. Provider setup now imports encryption/storage modules before prompting, and the guide invokes scripts in the current PowerShell host to avoid the earlier cross-version module failure.
