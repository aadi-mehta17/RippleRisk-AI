# Supplier links and 20-session underperformance

The experiment adds two episodes to the April 2021 Hero case. Dates are announcement-day anchors. Returns run from the prior session close through the twentieth sector close beginning on or after the announcement date. This daily convention can include pre-announcement moves. The positive label is an excess return below minus five percentage points against NIFTY Auto.

| Episode | Documented link in the extended price panel | Source |
|---|---|---|
| 23 March 2020 Bajaj plant closures | Endurance | [24 March confirmation referencing the 23 March letter](https://www.bajajauto.com/-/media/bajaj-auto/investors/stock-news/balseletterdisruptionofoperationsnew24march-2020.pdf), [2019 Endurance call](https://www.endurancegroup.com/wp-content/uploads/2022/11/15-05-2019-Conference-Call-Transcript-Q4-FY-2018-19.pdf) |
| 20 April 2021 Hero plant closures | Endurance | [Hero announcement](https://www.heromotocorp.com/content/dam/hero-aem-website/in/investors/filing-reports/announcements-disclosures/press-release/20210420142130-Press-Releases.pdf), same Endurance call |
| 16 April 2025 Hero supply alignment | Endurance, Lumax Industries | [Hero filing](https://www.heromotocorp.com/content/dam/hero-aem-website/in/investors/filing-reports/announcements-disclosures/other-notification/2025/Stockexchangeintimation16042025.pdf), [Lumax FY2023–24 report, p. 121](https://www.lumaxworld.in/lumaxindustries/pdf/Annual-Report-for-Year-ended-March-31-2024-LUMAX-INDUSTRIES-LIMITED.pdf), same Endurance call |

Two regularized logistic models use identical firms, dates and outcomes. Inputs are pre-event 20-session relative return and daily volatility. The second model adds a flag for a documented customer link. An unflagged firm may have an undocumented relationship. Standardization and model fitting use earlier completed episodes only. The first episode seeds training. The events and universe were retrospectively selected. The 2021 outcome was already reviewed before designing this study. Different firms in an episode share the same market shock.

| Evaluation episode | Positives / firms | Price Brier | With link | Price average precision | With link |
|---|---:|---:|---:|---:|---:|
| Hero 2021 | 4/18 | 0.2011 | 0.2180 | 0.3542 | 0.2909 |
| Hero 2025 | 5/18 | 0.1981 | 0.1929 | 0.4430 | 0.4697 |

Lower Brier error and higher average precision are better. Only two later episodes and three flagged test observations are available. The price-only model has lower mean Brier error. The 2025 improvement merits replication across other customers and suppliers. Link freshness, incomplete coverage, pandemic-wide effects and retrospective case selection limit interpretation.

Run the project Python interpreter on scripts/compare_disruptions.py to regenerate documentation/disruption-comparison.csv. Training-only rows intentionally have empty prediction fields.
