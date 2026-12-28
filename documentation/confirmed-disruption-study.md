# Confirmed component and supply-chain cases

Six disruptions were selected for the availability of documentary evidence. Named edges point from a component maker to its customer. The Japanese path comes from retrospective research. Recall chronologies can disclose supplier identities only after investigation. The study measures what a complete, retrospectively documented graph could flag, and cannot establish prospective forecasting performance.

| Case | Documented route |
|---|---|
| Japan earthquake, March 2011 | Renesas microcontrollers → Denso → Toyota. [Case research](https://doi.org/10.1016/j.ijpe.2014.07.010) and [Denso account](https://www.denso.com/jp/ja/events/what-makes-us-denso/English/English2-2.html). |
| Subros fire, May 2016 | Subros → Maruti Suzuki. Maruti identifies the Manesar supplier plant and the resulting production suspension. Its filing leaves the individual part unspecified. [Announcement](https://www.marutisuzuki.com/content/dam/arena-eds/corporate/press-release/assets/documents/2016/may/May_30_2016_Temporary_Production_Suspension.pdf). |
| BMW recall 17V-189 | ARC inflator → Key Safety Systems module → BMW. [BMW filing, page 3](https://static.nhtsa.gov/odi/rcl/2017/RCLRPT-17V189-8204.PDF#page=3). |
| Nissan recall 18V-593 | Unnamed tier-two cover supplier → Autoliv knee airbag module → Nissan. The unknown tier is excluded from named-path scoring. [Nissan filing, page 2](https://static.nhtsa.gov/odi/rcl/2018/RCLRPT-18V593-7245.PDF#page=2). |
| Ford recall 18V-806 | DEMO molding → Eissmann → Autoliv driver airbag module → Ford. [Ford chronology, page 2](https://static.nhtsa.gov/odi/rcl/2018/RCLRPT-18V806-3961.PDF#page=2). |
| Ford recall 24V-951 | Magna rear camera → Ford. Uses the December 2024 filing. [Original report, page 3](https://static.nhtsa.gov/odi/rcl/2024/RCLRPT-24V951-1693.PDF#page=3). |

## Market outcomes

Use adjusted Yahoo Finance prices from the first benchmark close strictly after the anchor through twenty further sessions. No missing supplier prices are filled. This excludes the initial reaction. US-listed shares use SPY (a broad-market ETF), BMW uses EXV5.DE, Japanese names use 1622.T, and Indian names use NIFTY Auto. Excess returns across these benchmark families have different meanings. Filing submission dates are proxies for when the information became available. Disasters and recalls can affect many firms simultaneously.

Eleven firm-event returns were available. Seven observations were priced downstream firms on fully named paths. The direct-only rule flagged three, all false positives at the five-point threshold. Adding further tiers flagged four more firms; Autoliv after Ford's 2018 recall crossed the threshold, while BMW, Ford and Toyota did not. All seven downstream firms were flagged by the extended rule. Its one true positive provides no evidence of useful discrimination. Earliest upstream firms, separately unpriced entities, and the partially named Nissan chain do not count toward these seven observations. The original Indian forecasting model was not retrained on these outcomes.

## Extraction transfer

On eight balanced role or component claims from four previously unseen filings, the local LLM and the transcript statement rule each recovered zero of four positives and rejected all four unsupported claims. The original prompt requires supplier-management testimony; these filings use manufacturer declarations, so the result measures transfer across formats. Retrieval was given the correct document, then ranked passages within it.

A separate structured-form reader was developed on those forms and tested on two untouched reports. It exactly matched both first-tier component manufacturer fields. [Honda report, page 8](https://static.nhtsa.gov/odi/rcl/2020/RCLRPT-20V314-4001.PDF#page=8) and [Hyundai report, page 2](https://static.nhtsa.gov/odi/rcl/2021/RCLRPT-21V161-4299.PDF#page=2). The field cannot identify deeper tiers by itself. The multi-step edges in this exhibit were manually verified.

## Reproduction

Use scripts/collect_confirmed_disruptions.py with pypdf and network access to cache price windows and filings. Use the project environment for scripts/score_confirmed_disruptions.py and scripts/audit_confirmed_paths.py. Cached start and end prices and benchmark values are included in confirmed-case-outcomes.csv. scripts/test_new_filing_extraction.py uses the configured local Ollama model; scripts/validate_recall_fields.py runs the separate field test.
