# RippleRisk AI | Demo and viva notes

## Opening

I built RippleRisk to investigate how much portfolio risk we can explain from public evidence. It brings together exchange data, company disclosures and historical tests. Its main design decision is to show users when evidence runs out. A company can be in the directory even when its price history is too short to support a simulation.

## Demonstration

Search the directory for a stock and show its ISIN, sector source and trading date. Open the screener and compare exchange data with a filing. In Supplier map, contrast a documented relationship with a missing sales share. In Compare weights, enter the amounts in the worked example, cap individual fitted weights at 35% and download the comparison. End with Stock research and show why the uncertainty interval matters.

## Questions to prepare

**What changed in the graph experiment?** A two-layer trainable directed
PyTorch network now complements the earlier fixed-message experiment. With
three seeds and earlier completed events as training data, its Brier error on
72 supplier observations across four test events was 0.24906 versus 0.23852
for the no-edge ablation. The result does not support promoting graph learning
to the predictor. A synthetic chain test verifies that information can move
two hops in the correct direction; this is a functional test, not market proof.

**What caused the failed-test notification?** A clean GitHub runner lacked the
private RAG index and discovery tables that existed locally. It also exposed
an exchange-date/count mismatch. Tests now initialize their own fixtures and
the status endpoint creates its schema. CI additionally builds the frontend
and container and checks a new installation's API startup.

**Why match on ISIN?** Exchange codes differ between venues. ISIN identifies the security. Two securities of one issuer may have different identifiers, so security count and company count can differ.

**Why are there only 218 modelled stocks?** The historical panel requires consistent adjusted prices. This filters out many securities, including newer listings, and introduces survivorship bias. The directory and research panel serve different purposes.

**What does the classifier predict?** A stock is positive if its next 20-session return trails the equal-weight mean of the other 217 by more than five percentage points. It can rise and still trail its peers.

**Why exclude the stock from its own benchmark?** Inclusion mechanically moves the benchmark toward the stock. Removing it keeps the comparison independent of that stock's own return.

**How did you prevent leakage?** Features use data through the observation date. Training outcomes must finish before the next evaluation year. Standardization is fitted to training rows. The 2026 panel starts with a fresh feature window to avoid carrying a questionable year-boundary adjustment into the scores.

**Why logistic regression?** The selected specification won on earlier validation error. Its log-odds equal the intercept plus the standardized input times its coefficient. Tests reconstruct all 218 scores from saved parameters.

**How strong is the result?** Average precision rose from 27.84% to 32.58%. The selected model produced zero alerts at 50%. Resampling 40 consecutive trading dates at a time gives an error improvement range spanning zero. Collect new outcomes before changing thresholds.

**Why use blocks?** Neighbouring labels share future trading days and stocks share market conditions. Sampling adjacent dates with all stocks preserves some of that dependence. Only 159 evaluation dates are available.

**Did you prove contagion?** No. The model uses returns. Testing contagion would require timestamped disruption events, earlier supplier evidence, a control group and a comparison against a price-only baseline.

**Why did the optimizer underperform?** It minimizes variance estimated from earlier years. Realized relationships can change. Equal weights achieved 12.15% annual volatility versus 12.17% for the fitted portfolio in this example.

**Where could the app fail?** A feed could go stale, an identifier could change or a corporate action could distort raw returns. Check venue dates, flag missing observations and reconcile corporate actions before extending the research panel.

**How would you scale it?** Separate ingestion from interactive reads, version the snapshots, isolate each user's records and test the service under expected public traffic. Three local clients establish a development baseline only.

## Resume wording

Built a private React and FastAPI research dashboard for 5,607 active Indian equities, with SQLite account isolation and read-only Kotak Neo quotes. Evaluated historical risk models over 34,662 stock-date observations and compared constrained portfolio allocations. Verified 8,103 positive quote records across 8,141 exchange listings and passed 86 backend and 20 frontend regression tests.

## Updated integration questions

**How does live pricing work?** Kotak Neo authenticates market quote requests with an encrypted local application token. The directory maps exchange listings by ISIN. Quote requests batch at most 40 instruments and refresh the visible page every 30 seconds. The 24 December audit returned 3,250 NSE and 4,853 BSE positive quotes. Thirty-five matched instruments returned no positive price, and three listings were missing from the provider master. All remain searchable.

**Why use historical candles separately?** Daily open, high, low, close and volume allow charting and export. The provider sometimes interrupts long requests, so the application retrieves 90-day windows, caches completed windows and reports partial ranges. The separate official closing archive covers 496 trading sessions at both exchanges. It has matched trades for 5,530 of 5,607 active equities. The adjusted research series retains its original definition.

**How did you improve the model?** Added market volatility, market return, return dispersion, relative ranks, drawdown and an interaction between market and tracking volatility. Date-purged annual validation from 2021 to 2025 selected the market-regime and relative-signal candidate. Its 2026 Brier error was 0.19828 versus 0.19927 for tracking, and calibration error was 0.51% versus 1.97%. Previously reviewed 2026 outcomes and a 40-session interval spanning zero limit the strength of the evidence. Two additional candidates investigated nonlinear signals and recent-outcome weighting. The original validation winner remains selected. The automatically scheduled independent check awaits 20 later trading sessions.

**What do VaR and expected shortfall measure?** The historical 95% daily VaR is the 95th percentile of realized daily loss fractions. Expected shortfall averages the worst 5% of those daily losses. Both describe the selected historical portfolio and sample, with no guarantee about future losses.

**How are accounts protected?** Passwords are stored with scrypt hashes. Google OAuth uses PKCE and a one-use state. Linking an existing password account requires an authenticated session, a same-origin request and a verified Google email matching the account. Provider credentials are encrypted for the current Windows user. SMTP authentication and a self-addressed test email succeeded.

**What remains before public availability?** Verify unresolved sector labels, obtain usable prices for the remaining provider gaps, expand source-linked relationships, collect independent model outcomes, confirm real email arrival and review exchange redistribution rights. The private local deployment remains the intended environment.
