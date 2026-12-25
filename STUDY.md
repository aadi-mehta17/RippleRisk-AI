# Evaluation and limitations

Run `.\.venv\Scripts\python -m src.backtest` from the project root with the saved study data. Run `.\.venv\Scripts\python -m unittest` for tests. Optional refresh via `python -m src.study_data` replaces the study CSV. Yahoo Finance may revise historical values. Archive the existing snapshot before refreshing if exact reproduction matters.

## What the experiment measures

For each stock at the close, estimate whether its adjusted return over the next 20 observed stock sessions will trail Nifty Auto by more than five percentage points. The index series may treat dividends differently from adjusted stock prices. Verify with a total-return benchmark before interpreting small differences.

The extended Yahoo Finance snapshot has 1,730 dates from 2019 through 2025. All ten stocks have full coverage on those dates. We leave 17 missing index closes blank. A missing index endpoint invalidates the corresponding label. We have not verified the calendar against exchange records.

Each year from 2021 through 2024 gets a separate fit using only outcomes known before January 1. Evaluation windows start and finish within the year. The constant comparator uses the training positive rate. Select the lowest mean annual Brier score across those four years, then refit on all eligible history before 2025. Lower Brier scores mean smaller squared probability errors.

| Method | Mean validation Brier | 2025 Brier | 2025 average precision |
| --- | ---: | ---: | ---: |
| Constant | 0.14724 | 0.12839 | 14.87% |
| Logistic regression | 0.14667 | 0.12622 | 18.88% |
| Random forest | 0.15267 | 0.13296 | 16.18% |

Logistic regression won validation by a small margin. Among 2,240 holdout rows, 333 met the target. At 50% it issued zero alerts, so precision is undefined and recall is zero. The forest issued one false alert. Use the scores for exploratory ranking only. The original forest pickle belongs to the earlier baseline. The study refits models in memory and saves predictions and metrics.

## Before making stronger claims

- Overlapping windows and shared market movements make observations dependent. Estimate uncertainty with date blocks and check non-overlapping windows before claiming a robust advantage.
- Ten handpicked stocks can introduce selection and survival bias. Reconstruct historical membership and include exits before generalizing.
- Choose alert costs and acceptable volume before tuning a threshold on prior years. Keep 2025 as a published comparison. Use later unseen observations for new decisions.
- The hypothetical edges cannot establish contagion. Require dated disclosure evidence, citation and page for each real link. Keep unknown weights missing. Test disruption events separately with matched controls.
- Keep simulated exposure separate from loss estimates. Document portfolio weights, return assumptions and sensitivity before showing simulated losses.
## 2026 follow-up

Run python -m src.research on the saved research_2026.csv. This separate Yahoo Finance snapshot ends on 22 December 2026. The last usable return ends on 21 December because the final index close is missing. Retain calendar rows, skip missing features and outcomes, and require at least 75% paired observations to estimate tracking volatility. All models use the same complete cases. The original 2025 report remains frozen.

The study compares the original five-feature logistic specification, the expanding training prevalence, logistic regression on log volatility of daily stock minus index returns over 60 sessions, and a multiple-horizon alternative with 20/60/120-session log volatilities and 5/20-session relative returns. Standardization and fitting only use earlier outcomes. The 2025 observations are now development data for this separate study.

| Method | Mean 2021-25 Brier | 2026 Brier | 2026 average precision |
| --- | ---: | ---: | ---: |
| Training prevalence | 0.14492 | 0.12965 | 15.10% |
| Original logistic | 0.14474 | 0.12485 | 27.81% |
| Relative volatility | 0.14317 | 0.12765 | 17.87% |
| Multiple horizons | 0.14372 | 0.12631 | 19.40% |

The validation winner underperformed the original specification on 2,113 test rows with 319 positives across 213 dates. The approximate 95% interval for the difference in mean squared probability error (volatility minus original) spans -0.00060 to +0.00680 using 2,000 circular 20-date block resamples retaining cross-stock groups. It is sensitive to block length and the short period. No model raised an alert at 50%. Keep alerts disabled. Average precision describes ranking, not accuracy. Reserve future unseen outcomes for any further changes. No evidence of causal contagion follows from this comparison.
## Exploratory ensemble comparison

Run python -m src.ensemble to reproduce models/ensemble.json and models/ensemble_predictions.csv from the fixed 2026 study file. The ten-stock target remains a 20-session shortfall greater than five percentage points. This reuses reviewed data. No new independent test period is claimed.

For each year from 2021 to 2026, fit using only outcomes completed before January. The first year seeds the calibrator. Report 11,023 rows on 1,104 dates across 2022–2026. Expanded logistic adds 20/60/120-day tracking volatility, five-day relative return, downside deviation, cross-sectional momentum rank, index volatility, drawdown and a relative trend. A shallow histogram gradient booster uses the same expanded features. The equal blend averages the original logistic, expanded logistic and boosted scores. A separate logistic calibration uses earlier years' out-of-fold blend scores.

Mean annual Brier fell from 0.13726 to 0.13630 for expanded logistic. Pooled average precision rose from 19.56% to 20.45%. The paired 20-date block bootstrap interval for the pooled Brier difference includes zero. Automatic alerts remain disabled. Top-two precision measures the fraction of the highest two scores each day that met the target. Ties follow input order. Overlapping outcomes and sector selection limit generalization.
