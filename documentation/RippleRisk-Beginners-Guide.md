# RippleRisk AI: learn your project from zero

**A beginner's handbook for understanding, using and explaining the project**

Start with sections 1–4. Then read one section at a time. You do not need to understand every library or formula on your first reading.

## 1. What have we built?

RippleRisk is a research dashboard for Indian stocks. It brings together company information, recorded exchange prices, company disclosures, supplier relationships, portfolio tools and an assistant that explains documents with source links.

Its research question is: **when trouble affects one company, can information about its suppliers and past market behavior help us identify other companies that may be affected?**

Imagine an automobile company reducing production. A supplier that depends heavily on that customer might receive fewer orders. RippleRisk helps investigate that connection. A connection alone does not prove that the supplier's share price will fall.

The project has two different kinds of intelligence:

- **Prediction research:** experiments that estimate a probability of a defined future outcome.
- **Document explanation:** an assistant that retrieves relevant source passages and explains what they say.

The assistant's fluent answer is not a stock prediction. A prediction is not proof that an event caused a price change.

**Your one-sentence explanation:** “RippleRisk combines stock research, disclosed company relationships and source-based AI explanations to investigate how business disruptions may spread.”

Learning examples in this handbook are fictional unless identified as project behavior. The research has not established a reliable trading advantage.

<!-- pagebreak -->
## 2. The finance words you need first

| Word | Plain meaning |
| --- | --- |
| Company | A business that produces goods or provides services. |
| Share or stock | A unit of ownership in a company. |
| Stock exchange | A marketplace where securities trade. NSE and BSE are Indian exchanges. |
| Listed company | A company whose securities are admitted to an exchange. |
| Ticker | A short exchange symbol used to identify a traded security. |
| ISIN | An identifier for a particular security. It is not the same as a company name or ticker. |
| Sector | A broad business category, such as telecommunications or textiles. |
| Portfolio | A collection of investments owned together. |
| Holding | One investment within a portfolio. |
| Weight | The fraction of the portfolio allocated to a holding. |
| Return | The change in value over a period, expressed as a fraction or percentage. |

**Example:** You buy one fictional share at INR 100 and it becomes worth INR 110. Its price return is 10%, before costs and other adjustments.

If a portfolio contains INR 6,000 of Company A and INR 4,000 of Company B, the weights are 60% and 40%.

Different securities of the same company can have different ISINs. We do not join price histories merely because names look similar. A renamed company, a different share class and a corporate action need supporting evidence.

**Quick check:** Is “Telecommunication” a ticker or a sector? It is a sector.

<!-- pagebreak -->
## 3. What does “financial contagion” mean here?

Think of contagion as trouble spreading through connections. In this project, the relevant connections can be business relationships or shared market exposure. It is an analogy, not a guarantee that every connected company will be harmed.

**Fictional example:** Aurora Motors buys components from Beam Components.

1. Aurora announces a production cut.
2. Beam may receive fewer orders if it supplies the affected vehicles.
3. The size of Beam's exposure depends on the relationship, the component, timing and other customers.
4. Investors may react, but the stock price also responds to many other factors.

Suppose 20% of Beam's sales come from Aurora. A hypothetical 30% reduction in that customer business gives a simple sales-exposure calculation:

`20% × 30% = 6% of Beam's original total sales`

That calculation assumes the reduction applies proportionally to Beam's sales and nothing offsets it. It is **not** a prediction of a 6% stock-price fall.

## Three relationship questions

- Does Beam actually supply Aurora?
- Does it supply the affected vehicle or component?
- How much of Beam's revenue depends on Aurora?

“Unknown” is different from “no.” A missing customer revenue share must not silently become 0%. A general customer relationship does not prove who manufactured a recalled part.

**Explain it back:** Why could a supplier be connected to a manufacturer but unaffected by one recall?

<!-- pagebreak -->
## 4. The complete project flow

:::flow

There are two paths inside the same application.

**Market and model path:** collect records → match identifiers → retain valid dated observations → calculate features → evaluate research models → display results.

**Document path:** obtain a filing → extract text or run OCR → check its quality → create searchable chunks → retrieve relevant evidence → explain it with source links.

The backend sends results to the dashboard through an API. Your saved account workspace is stored separately from the public research files.

## What each stage answers

| Stage | Main question |
| --- | --- |
| Source collection | Where did this information come from? |
| Cleaning and matching | Does this record belong to this exact security? |
| Storage | How do we keep and retrieve the data? |
| Analysis | What can we calculate from the available observations? |
| Validation | Does the result hold up on data it did not learn from? |
| Dashboard | How can a person inspect the result and its limits? |

The application does not turn every document into a verified fact. It can retain a source and still flag its contents as incomplete or contradictory.

<!-- pagebreak -->
## 5. How to explore the dashboard

Try this first without changing any settings.

1. Open **Dashboard**. Read the date beside the saved prices.
2. Open **Stock Explorer** and search for a company you recognize.
3. Inspect its exchange identifiers, sector source and available price history.
4. Open **Data Sources & Coverage**. Notice the difference between verified, provisional and missing information.
5. Open **Company Network**. Check the source of a relationship before interpreting the connection.
6. Open **Model Performance**. Compare the experimental model with its baseline.
7. Ask the assistant a question about an indexed filing. Open the cited source and compare the answer.

## A screen is not automatically live

The shared dashboard uses **saved exchange closes**. A close is a recorded end-of-session price. An open webpage or a refresh button does not make those prices live.

- **Refresh:** check whether newer supported data is available.
- **Live feed:** receive updates from current market trading.
- **Snapshot:** a saved state of the data at a particular time.

Read the actual price date. A review performed today can still contain yesterday's latest completed session.

## Missing information

A blank price means the required observation is unavailable in the saved data. It does not mean the company is worth zero, has never traded or has been proved inactive.

Keep fictional/demo tools separate from views backed by actual exchange records. The dashboard labels their data sources.

<!-- pagebreak -->
## 6. Frontend, backend, API and database

Think of a restaurant:

- The **frontend** is the menu and dining area: what you see and click.
- The **API** is the agreed way to place an order and receive a result.
- The **backend** is the kitchen: it checks requests and performs the work.
- The **database** is organized storage: saved ingredients and records.

In RippleRisk, **React** builds the dashboard interface. **TypeScript** helps describe and check the shapes of the data used by the frontend. **Tailwind CSS** supplies styling utilities, and **Vite** builds the frontend files.

**Python** runs the data and research code. **FastAPI** defines the backend's API. **Uvicorn** runs the Python web application. **SQLite** stores local application records, including account-owned workspaces.

An API can return structured data such as:

```json
{"active": 5743, "snapshot": "2026-12-31"}
```

This is a small JSON example, not an instruction to change the data.

**Authentication** asks “Who are you?” **Authorization** asks “Which records may you access?” Signing in should give you your own workspace, not another person's portfolio.

**Remember:** frontend = interface; backend = processing; API = communication contract; database = organized storage.

<!-- pagebreak -->
## 7. What the data files and tools do

| Item | Job in the project |
| --- | --- |
| CSV | A plain table of rows and columns. Useful for small reviewed datasets and exports. |
| JSON | Structured records with named fields; used for settings-free metadata, results and API responses. |
| Parquet | A compact table-storage format used for larger data files. |
| pandas | Python tools for loading, joining, filtering and checking tables. |
| NumPy | Numerical arrays and calculations. |
| Plotly | Interactive charts. |
| NetworkX / Cytoscape | Graph analysis and network visualization tools used in the project. |
| scikit-learn | Tools for fitted research models, preprocessing and evaluation. |
| PyTorch | Tools used for the experimental neural graph model. |

## Folder map

- `data/`: research inputs and reviewed data snapshots.
- `src/`: backend, ingestion, calculations and application logic.
- `frontend/web/`: the React dashboard.
- `models/`: saved research models and their results.
- `scripts/`: maintenance, indexing and evaluation commands.
- `documentation/`: reports, slides, protocols and learning material.
- `.local/`: local runtime state, caches, accounts and protected provider settings.

Do not upload the `.local/` directory or paste passwords into public code. The clean shared dashboard has its own saved accounts; it does not receive the original private workspace database.

You do not need to memorize every file. Start by understanding why information is collected, checked, stored, analyzed and displayed.

<!-- pagebreak -->
## 8. How the prediction research works

A machine-learning model learns a relationship between **inputs** and a clearly defined **outcome** using past examples.

- A **feature** is an input, such as earlier relative return or volatility.
- A **label** is the outcome used for learning and checking predictions.
- **Training** fits the model using earlier examples.
- **Validation** helps choose among alternatives.
- **Testing** checks performance on examples kept separate from that choice.

One supplier experiment asks whether a supplier underperforms NIFTY AUTO by more than **five percentage points** over the next **20 observed trading sessions**.

If a supplier returns -8% and the benchmark returns -1%, its excess return is -7 percentage points. That meets this experiment's underperformance definition. It does not mean the company failed or its price will fall tomorrow.

A **probability** is an estimate for the defined outcome. A 60% estimate is not certainty and is not an estimate that the price will fall by 60%.

## Separate studies

The dashboard contains different research panels and portfolio calculations. They do not all use the same companies, dates, benchmark or outcome. The full company directory is much broader than the smaller panels used for model experiments.

Always ask: **What exactly is being predicted, over which period, against which benchmark, and on which sample?**

<!-- pagebreak -->
## 9. Why the baseline and honest testing matter

A **baseline** is a simple reference prediction. Our historical-rate baseline uses the frequency of the outcome in eligible earlier training examples.

An advanced model must improve on that reference under a fair comparison. More complex code does not guarantee better predictions. In the added supplier-transfer checks, the historical baseline remains stronger than the tested challengers.

## The exam analogy

Training is practice. Testing is an unseen exam. **Data leakage** is like seeing the answer sheet before the exam.

For each test event, training may use only labels whose outcome windows have already ended. Scaling must also be fitted on training data, not the entire dataset.

**Overfitting** means learning the quirks of the practice examples instead of a pattern that transfers. Trying many settings and reporting only the best test result can also give a misleading impression.

**Backtesting** checks historical situations. **Prospective validation** freezes a prediction first, then waits for actual later outcomes. Waiting for 20 trading sessions cannot be replaced with invented future observations.

Supplier observations around one announcement are related. Nineteen suppliers at four event dates do not provide 76 fully independent events.

When a fix is made after seeing a failure, its repeat test is a **regression check**, not a new untouched test.

<!-- pagebreak -->
## 10. The model metrics in ordinary language

| Metric | Meaning |
| --- | --- |
| Brier score | Average squared error of predicted probabilities. Lower is better. |
| Precision | Among cases flagged positive, how many were actually positive? |
| Recall | Among actual positive cases, how many were found? |
| Average precision | Summarizes how well positive cases rank across prediction thresholds. |
| Calibration | Whether events assigned a probability happen about that often across suitable examples. |
| Confidence interval | A range reflecting uncertainty under the stated estimation method. |

**A small Brier example:** the event occurs, so its outcome is 1.

`Prediction 0.70: (0.70 - 1)^2 = 0.09`

`Prediction 0.20: (0.20 - 1)^2 = 0.64`

The first prediction has lower error for this example. A model score averages errors across the evaluation sample.

**Classification accuracy can mislead:** if an event is rare, predicting “no event” every time may look accurate while finding none of the cases that matter.

A confidence interval that includes no improvement does not establish that the model is better. A lower error on four dates does not automatically establish broad real-world performance.

Never compare two numbers without checking their outcome, dates, population and aggregation. A portfolio return and a model's Brier score measure completely different things.

<!-- pagebreak -->
## 11. RAG: how the document assistant answers

**RAG means Retrieval-Augmented Generation.** Think “find relevant evidence, then explain it.”

1. A public filing is collected and its text is checked.
2. Long text is split into smaller **chunks**.
3. A **retriever** finds chunks relevant to your question.
4. The assistant receives those excerpts and prepares an answer with source links.

**TF-IDF** helps match informative words. An **embedding** represents text as a list of numbers so related meanings can be compared. **MiniLM** supplies the local semantic embeddings. **Hybrid retrieval** combines word-based and semantic signals.

The local language model runs through **Ollama**. It generates explanations; the separate fitted models perform the prediction experiments.

**RAG is not model training.** Adding a document makes evidence available for retrieval. It does not prove a forecast improved.

## Why an answer can still be wrong

The retriever may find the correct page but select a chunk missing the requested field. The generator may omit a qualifier, confuse companies or invent a number. A citation only shows a referenced source; it does not prove every claim follows from it.

RippleRisk includes source scoping, literal field readers, reviewed disclosure cautions and abstentions. **Abstention** means saying the retrieved evidence does not establish the requested fact.

Try: “What does the Endurance transcript say about Bajaj Chetak?” Then open the cited source.

<!-- pagebreak -->
## 12. OCR and reading financial statements

**OCR means Optical Character Recognition:** turning text in an image into machine-readable text.

- A **native PDF** contains selectable text.
- A **scanned PDF** contains pictures of pages.
- A **mixed page** can contain a selectable header and a scanned body.

A selectable header does not prove that a table below it was extracted. The ingestion checks now flag certain large-image pages with very little native text for review and OCR. This is a conservative check, not a complete understanding of every PDF layout.

## Errors that matter

OCR can confuse a digit, decimal point, minus sign, word spacing or table column. Finding “123.45” somewhere on a page does not establish which row, year or accounting basis it belongs to.

**Standalone** statements describe the company on its own. **Consolidated** statements combine the parent with relevant group entities under the applicable accounting rules. Do not mix their columns.

**Revenue from operations** is not necessarily the same as total income. In a fictional table, operations revenue of 5 plus other income of 95 gives total income of 100. Calling all 100 “product sales” would be wrong.

**Units matter:** INR 12.5 lakh means INR 1,250,000. INR 12.5 crore means INR 125,000,000.

Unreviewed OCR is not automatically accepted into financial features or the searchable evidence index. Open the original source whenever a number or qualifier matters.

<!-- pagebreak -->
## 13. Networks, portfolio risk and simulations

A **graph** is a collection of nodes and edges. Here, nodes can represent companies; edges can represent disclosed business relationships. Direction matters: a manufacturer's production cut can affect demand for its supplier.

A **GNN**, or Graph Neural Network, is an experimental model that uses graph connections while learning. It is different from merely drawing a network. The graph experiments have not established superiority over the historical baseline.

**Correlation** means two things move together in the observed data. It does not prove that one caused the other. Companies can move together because of a shared market shock.

| Risk term | Meaning |
| --- | --- |
| Volatility | How much returns vary. It is not a guaranteed maximum loss. |
| Drawdown | A decline from an earlier peak. |
| Diversification | Spreading exposure across investments or risks. |
| Concentration | Having much of the portfolio depend on a small set of exposures. |
| Liquidity | How readily something can be traded without a large price impact. |
| Stress test | A calculation under a specified hypothetical shock. |
| Monte Carlo | Repeated simulations under chosen assumptions. |
| VaR | A loss threshold at a stated confidence level and horizon under a particular model. |
| Expected shortfall | The average loss in the modeled tail beyond the chosen threshold. |

A simulation result depends on its assumptions. A narrow-looking simulated range is not a promise that reality will stay inside it.

<!-- pagebreak -->
## 14. Login, sharing and updates

**Google OAuth** lets the application use an approved Google sign-in flow. RippleRisk requests identity/email scopes for this purpose. Google login and the Gmail email-sender configuration are separate features.

**SMTP** is the protocol used to send email. A sender app password is a credential for the configured email setup, not the account's normal password. Never put credentials in the handbook, a screenshot shared publicly, GitHub or an assistant question.

**Git** records code versions. **GitHub** hosts the shared repository. A **commit** is a recorded set of changes. A **push** uploads commits. **CI**, or Continuous Integration, runs automated checks after changes.

**Deployment** makes an application available to users. This project's current public link uses a **Cloudflare temporary tunnel**, which connects the internet to the application running on this laptop. The laptop must remain online. The link can change when the tunnel restarts; Google sign-in then needs the matching registered callback.

**A callback** is the return address used after Google sign-in. It must match the address configured for the application.

**A backup** is a saved recovery copy. It is not the same as a Git commit: GitHub does not contain your private workspace database or protected local settings.

Automatic refresh checks for supported newer records. It cannot create missing observations, future outcomes or a permitted live exchange feed.

<!-- pagebreak -->
## 15. Running the project and learning safely

On another laptop or phone, open the current shared link. No project installation is needed there. The host laptop must be running the shared service.

On this configured Windows laptop, open PowerShell in the project folder:

```powershell
.\scripts\Start-RippleRisk.ps1
```

For the integrated local dashboard, open `http://127.0.0.1:5173/` after it starts. To restart that existing local service after backend or provider changes:

```powershell
.\scripts\Start-RippleRisk.ps1 -Restart
```

For the separate clean shared instance and its current temporary link:

```powershell
.\scripts\Share-RippleRisk.ps1
```

**Why not `runserver`?** That familiar command belongs to Django's development workflow. Our integrated application uses FastAPI and Uvicorn; the PowerShell script starts the correct service for this project.

## Six learning sessions

1. Explore the dashboard and explain saved versus live prices.
2. Learn portfolio weights, returns, sectors and identifiers.
3. Trace frontend → API → backend → database.
4. Explain features, labels, baseline, leakage and testing.
5. Ask a RAG question and check its source yourself.
6. Present the project in two minutes, including its limitations.

Do not run model-retraining or data-rebuild commands just to learn terminology: some overwrite research artifacts. Read the reproducibility instructions before using them.

<!-- pagebreak -->
## 16. Questions you should be able to answer

**What problem does the project address?** It helps investigate connected financial and business risks using market records, company disclosures, supplier relationships and research experiments.

**Is RAG the prediction model?** No. RAG retrieves evidence and explains documents. Prediction models estimate a separately defined outcome.

**Does a supplier connection prove a loss?** No. The affected component, revenue exposure, timing and other factors matter.

**Why keep a simple baseline?** It tells us whether the complicated model adds value in the tested setting.

**What is the most important testing rule?** Future information must not enter training or feature preparation for an earlier prediction.

**Why are missing values left blank?** Filling them without evidence would invent observations and distort calculations.

**Why can a cited answer be wrong?** A citation can point to a real page while the answer omits a qualification or uses the wrong field.

**What remains experimental?** Broad predictive superiority, complete supplier/component coverage, general OCR/RAG accuracy and future prospective outcomes.

## Mini exercises

1. A stock moves from INR 200 to INR 180. What is its price return?
2. A supplier returns -4% and its benchmark returns +2%. What is the excess return?
3. An OCR page contains two years and both standalone and consolidated values. Is finding a number sufficient to assign it to a metric?
4. We repeat a failed case after changing code. Is it an untouched test?

**Answers:** 1) -10%. 2) -6 percentage points. 3) No; source row, column, units, year and basis must be checked. 4) No; it is a regression check.

<!-- pagebreak -->
## 17. More terminology: an easy reference

| Term | Meaning |
| --- | --- |
| Algorithm | A sequence of steps for performing a task. |
| AI | A broad label for systems performing tasks associated with intelligence. |
| ML | Machine learning: fitting patterns from examples. |
| LLM | A language model that generates and processes text. |
| Inference | Using a fitted model to produce a result. |
| Logistic regression | A fitted statistical model used here to estimate a binary outcome's probability. |
| Scaling | Transforming feature magnitudes using parameters learned from the training data. |
| Hyperparameter | A setting chosen outside the model's ordinary parameter fitting. |
| Ablation | Removing a component to test what value it contributes. |
| Holdout | Data deliberately kept separate for evaluation. |
| Bootstrap | Repeated resampling used to estimate uncertainty under stated assumptions. |
| Benchmark | A reference market series or comparison method, depending on context. |
| Horizon | The period over which an outcome or risk estimate is defined. |
| Causation | One thing producing an effect in another; stronger than association. |
| Hallucination | An unsupported generated claim. |
| Grounding | Tying an answer to evidence that supports it. |
| Provenance | Where information came from and how it was processed. |
| Hit@4 | Whether a labelled relevant result appears among the first four retrieved results. |
| MRR | Mean reciprocal rank: a ranking score rewarding earlier relevant results. |

<!-- pagebreak -->
## 18. More terminology and where to go next

| Term | Meaning |
| --- | --- |
| Disclosure or filing | Information a company publishes or submits through an official channel. |
| Recall | A campaign addressing an identified vehicle or product issue. It is not automatically a production cut. |
| Corporate action | An issuer event affecting securities or their terms, such as a split or rights issue. |
| Provisional label | A useful but not fully verified classification. |
| Native text | Text encoded as selectable characters inside a PDF. |
| Quarantine | Keeping unreviewed output out of automatic downstream use. |
| Cache | A stored copy used to avoid repeated work or downloads. |
| Index | Organized data that helps locate relevant records or passages. |
| Endpoint | A particular API address for a defined request. |
| HTTP | The communication protocol used by web requests and responses. |
| HTTPS | HTTP protected by a secure transport connection. |
| Localhost / loopback | An address for a service on the same computer. |
| Port | A numbered connection point used by a service. |
| Dependency | A software package another part of the project needs. |
| Virtual environment | An isolated Python package environment for the project. |
| Build | Turning frontend source into files ready to serve. |
| Regression test | A repeat check that protects a behavior after a change. |
| Source hash | A fingerprint used to check whether a source file's bytes changed. |

## Your reading order after this handbook

Read the current **RippleRisk project report** for results and limitations. Use the **slides** to practice presenting. Read `documentation/phase7-validation.md` for the newest validation batch and earlier phase notes for the preserved failures. Use `README.md` and `frontend/README.md` for setup; historical coverage paragraphs can describe older snapshots, so prefer the dashboard's actual source dates for current data.

This guide describes the existing repository and reviewed implementation. Its examples teach concepts; they are not forecasts, guaranteed performance or a complete course in investing.
