# Additional 2025 filing transfer and cache checks

Four additional official Part 573 reports were checked against manufacturer
labels fixed from their source fields before running the existing parser.
The unchanged parser passed two of four. It missed the two newer forms because
supplier tier/type labels appeared before the name. The original results and
parser fingerprint remain in `2025-filings-baseline.json`.

The revised parser accepts those labelled metadata fields while requiring a
complete name/address field inside the manufacturer section. It rejects unrelated
chronology text and preserves the page number. All four cases passed after the
fix, including the NR missing-name control. These are now regression cases,
not fresh held-out evidence. The earlier six-report sample also passed again.

| Report | Source field on page 2 | First parser run | After fix |
| --- | --- | --- | --- |
| [25V645](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V645-1129.pdf#page=2) | Robert Bosch Ltd | Missed | Matched |
| [25V712](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V712-6928.pdf#page=2) | Robert Bosch GmbH | Missed | Matched |
| [25V091](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V091-8569.PDF#page=2) | Magna International | Matched | Matched |
| [25V193](https://static.nhtsa.gov/odi/rcl/2025/RCLRPT-25V193-3458.PDF#page=2) | NR; no named component maker | Abstained | Abstained |

The structured assistant response was supplied the reviewed source page. The
positive answers retained manufacturer names and citations; missing-field
answers now also cite the source instead of asking users to check an unlinked
filing. This check does not evaluate passage retrieval or free-form generation.
It does not establish that any named entity is a particular listed security or
that a disruption caused an investment loss.

Two official source pages were rasterized to image-only PDFs for OCR checks:
25V712 and the 25V193 negative control. Both expected outcomes were recovered.
OCR remained marked for review. These are controlled rasterizations of real
filing pages, not naturally scanned documents; broader scan quality is untested.
Details and PDF fingerprints are in `2025-filings-regression.json`.

## Download/cache correction

Previously the indexer wrote a download directly into its cache file. An
interruption could leave a damaged file that was reused on future refreshes.
The new shared helper validates the PDF before atomic replacement, retries
damaged cached files, preserves a complete existing file when refresh fails,
and rejects oversized or non-PDF responses. The three base issuer documents
also use that cache, reducing repeated downloads. Tests cover damaged-cache
recovery, valid-cache reuse, failed refresh and oversized responses.

Reproduce with:

```powershell
.venv\Scripts\python.exe -m unittest test_recall_fields test_answer_grounding test_filing_ingestion
.venv\Scripts\python.exe scripts/evaluate_2025_filings.py --ocr
```

The OCR option needs `requirements-ocr-optional.txt`. Cached PDFs and generated
images stay under ignored `.local`; no account data is part of these checks.
