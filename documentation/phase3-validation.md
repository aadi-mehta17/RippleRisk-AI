# Additional issuer and manufacturer validation

Reviewed on 30 December 2026. These are retrospective research checks. No
deployed or frozen forecast model was retrained or promoted.

## Coverage and source handling

The [Bhavik Enterprises FY2025-26 annual report](https://bhavikenterprises.com/wp-content/uploads/2026/08/BEL_ANNUAL-REPORT_FY-2025-26.pdf#page=7)
identifies wholesale trading/distribution of polyethylene and polypropylene.
The report's single segment agrees on page 40. Its exact ISIN was checked in
the official May 2026 results, not guessed from its name. One reviewed mapping
reduces unresolved active-equity sectors from 16 to **15**, with **66** issuer
reviews in the current directory. **164 provisional labels and 78 missing
histories remain**. The repeated 998-archive exact-ISIN audit found no omitted
positive-volume observation among those 78. This does not prove they never
traded outside the saved window.

No numeric financial or promoter fields from this issuer were imported. A
reported later ownership correction needs its own primary-source review.
Seshachal's site returned HTTP 406 and ND Metal's timed out; neither company
was classified from an aggregator or a name heuristic. The sector-only
publication retains every price/identity field; its review-date snapshot column
advances to December 30. A subsequent official-close refresh independently downloaded the December 30 NSE and BSE archives: 499 sessions per venue, 998 files. Both current saved-close dates are December 30; the report and public copy now use that refresh. These are end-of-day prices, not live quotes.

## OCR and RAG

Two original image-only Bhavik pages were visually labelled **before OCR**.
English OCR passed **1/2** frozen all-phrase checks versus **0/2** bundled.
The contents page joins `OFTHE`; more seriously, its printed page `09` was read
as `60`. First-pass failures remain preserved without relaxing the criteria.
The two OCR pages stay outside automatic retrieval and financial features.
English recognition is helpful but still requires source review; the earlier
successful convenience pages are not a general accuracy estimate.

Six separately frozen Bhavik RAG questions passed their first local hybrid
retrieval/generation run: both answerable cases found labelled pages, both
missing issuer/period cases were rejected, and all six narrow answer criteria
passed. Manual review confirmed the two business facts and appropriately
limited abstentions. The absence answer only describes the retrieved passages.
The complete native report was then added to the production registry: **391**
new native passages, **1,757 passages across eight reviewed documents**. Its
scanned cover/index were excluded. Original baselines remain unchanged. The twenty known issuer questions were rerun with the added report as a distractor: 8/8 labelled pages retrieved, 4/4 absent reports rejected and 20/20 narrow answer criteria passed. This is a regression check, not twenty new unseen questions.

## Additional manufacturer model check

Four Toyota recall dates were frozen from the
[manufacturer's notices](https://www.toyotabharat.com/announcements/):
21 February and 22 March 2024, and 16 July and 30 October 2025. Selection used
the first two notices in each year, not their stock outcomes. The November
2025 notice was excluded because its 20-session window overlaps October.
The Glanza/Maruti campaign is counted once. A dispatch suspension and its
resumption are not relabelled as two production disruptions.

| Event-weighted Brier, lower is better | Original date | One observed session later |
| --- | ---: | ---: |
| Historical training outcome rate | 0.27988 | 0.28602 |
| Fixed price/kind logistic | 0.31795 | 0.32909 |

Each alignment has **76 observations, 19 sector suppliers and four events**;
the delay is a sensitivity check, not 76 additional independent examples.
Completed-label cutoffs, training-only scaling and fixed hyperparameters are
retained. The historical comparator wins again. Unknown customer/component
relationships are excluded, rather than treated as evidence that no link
exists. These sector suppliers are not claimed to make the recalled parts.
This recall-only, one-manufacturer result says nothing new about production
cuts or the benefit of customer sales shares. Four event clusters, previously
acquired adjusted prices and retrospective selection limit generalization.

## Reproduction and remaining work

Frozen protocols and hashes: `checks/phase3-*`,
`checks/toyota-recall-protocol.json`. Results: `phase3-*-first-pass.json`,
`phase3-issuer-rag-baseline-hybrid.json`, `toyota-recall-first-pass.json`,
`toyota-recall-predictions.csv` and `phase3-manual-review.json`.

The OCR and Toyota first-pass runners reject accidental overwrites. Further
experiments need distinct protocols/result names; known-case regressions are
reported separately. Automated RAG phrases/citations do not prove entailment.

No owner input was required for this batch. Additional primary-source sector,
financial and dated supplier/component evidence, broader independent OCR/RAG
banks, and further model validation remain research work. Owner involvement is
needed for any provider account/permission for publicly redistributable true
live NSE/BSE data, and physical iPhone/Safari testing. Permanent hosting is
deferred and the laptop must remain online. Actual future trading sessions
must elapse before prospective outcomes can be scored. Public Google/email
configuration and real Inbox checks were already completed; no repeat setup
or password is needed for this work.

During rollout the temporary Cloudflare registration expired. The replacement address was registered on the existing Google client; only its local encrypted origin binding changed. Returning Google-only sign-in passed on the new address without a RippleRisk password. The origin-only helper retains dedicated public credentials and rejects missing-client/email misuse. The earlier real Inbox tests remain valid historical checks; no new email was sent during tunnel recovery.
