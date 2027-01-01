"""Render the December 2026 local research brief from the verified snapshot."""
from pathlib import Path
import json
import csv
from datetime import date
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from src.market_quality import quote_coverage

root=Path(__file__).resolve().parents[1]
out=root/"documentation"
release_path=next(out/name for name in ['phase9-release-check.json','phase8-release-check.json','phase7-release-check.json','phase6-release-check.json','phase5-release-check.json','shared-instance-release.json'] if (out/name).is_file())
release_checks=json.loads(release_path.read_text())
study=json.loads((root/"models/multi_sector.json").read_text())
challenger=json.loads((root/"models/challenger.json").read_text())
coverage=json.loads((root/"data/coverage.json").read_text())
audit=quote_coverage(root/".local/kotak-quote-coverage.csv")
summary=out/"quote-coverage-summary.json"
if audit:
    venue_counts=audit["venues"]
else:
    venue_counts=json.loads(summary.read_text(encoding="utf-8"))
quote_counts={venue:(r["checked"],r["quotes"]) for venue,r in venue_counts.items()}
quote_counts["Total"]=(sum(r["checked"] for r in venue_counts.values()),sum(r["quotes"] for r in venue_counts.values()))
alloc=json.loads((out/"portfolio-example.json").read_text())
pdf=Canvas(str(out/"RippleRisk.pdf"),pagesize=A4)
pdf.setTitle("RippleRisk AI | Indian equities research")
pdf.setAuthor("Aadi")
navy,green,grey,light=map(HexColor,["#102B40","#006F63","#445A6E","#E5F1EF"])
def text(x,y,label,size=11,color=navy,bold=False,right=False):
    pdf.setFillColor(color)
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica",size)
    (pdf.drawRightString if right else pdf.drawString)(x,y,label)
def para(y,copy,space):
    p=Paragraph(copy,ParagraphStyle("p",fontName="Helvetica",fontSize=11.5,leading=17,textColor=grey))
    _,h=p.wrap(498,space)
    assert h<=space,(copy,h)
    p.drawOn(pdf,48,y-h)
def page(n,section,title):
    text(48,789,"RippleRisk AI     /     "+section.upper(),10,green,True)
    text(547,789,date.fromisoformat(coverage['snapshot']).strftime('%d %b %Y').upper(),10,grey,right=True)
    text(48,734,title,24,navy,True)
    text(48,36,"Aadi     /     Local research project",9,grey)
    text(547,36,f"{n}   /   12",9,grey,right=True)
def sub(y,copy):
    text(48,y,copy,15,green,True)
def table(y,rows):
    for i,row in enumerate(rows):
        pdf.setFillColor(navy if i==0 else light if i%2 else HexColor("#FFFFFF"))
        pdf.rect(48,y-10,499,32,fill=1,stroke=0)
        for j,word in enumerate(row):
            text([58,314,425,537][j],y,word,10,HexColor("#FFFFFF") if not i else navy,i==0,j>0)
        y-=32
page(1,"Data coverage","What can a portfolio owner see?")
para(704,"RippleRisk brings exchange records, company filings and historical portfolio tests into one local application. The first question for any holding is whether the available evidence can support the analysis a user wants.",73)
sub(608,"From exchange listings to research data")
for i,(label,value) in enumerate([("Active equities",coverage["active"]),("Traded during the archive",coverage["recent"]),("Traded in latest session",coverage["latest_session"]),("Adjusted research panel",study["symbols"])]):
    y=563-44*i
    text(48,y,label,11)
    pdf.setFillColor(light)
    pdf.rect(214,y-2,272,12,fill=1,stroke=0)
    pdf.setFillColor(green)
    pdf.rect(214,y-2,272*value/coverage["active"],12,fill=1,stroke=0)
    text(547,y,f"{value:,}",11,navy,True,True)
para(397,f"The directory includes inactive and other securities and matches them by ISIN across NSE and BSE. The saved close archive runs from {coverage['start']} to {coverage['end']}. The private installation supports optional broker snapshots. The shared dashboard uses saved closes.",86)
sub(279,"What a missing price means")
para(260,f"The archive has no matching trade for {coverage['active']-coverage['recent']} active equities. The screener uses each venue's latest session and leaves missing comparisons blank. The research model uses a separate adjusted series.",80)
sub(162,"What a supplier link means")
para(144,f"The project records {len(json.loads((root/'data/contract_links.json').read_text()))+len(list(csv.DictReader((root/'data/disclosed_links.csv').open(encoding='utf-8-sig'))))} disclosed links. Historical sales shares exist for a small subset. A named customer establishes a relationship, while the size and timing of any loss remain unknown. Hypothetical links support a separate demonstration.",70)
text(48,64,"Sources     data/coverage.json, data/directory.csv, data/disclosures.json and data/contract_links.json",8.8,grey)
pdf.showPage()
page(2,"Model evaluation","How well did the model rank risk?")
para(704,"For each of 218 stocks, the model estimates the chance of trailing the average return of the other 217 stocks by more than five percentage points over 20 trading sessions. The test includes 34,662 stock observations across 159 dates from 2 April to 23 November 2026.",80)
sub(598,"The simplest signal won earlier validation")
para(580,"Each annual fit used outcomes known before that year. Across 2021-2025, the lowest mean probability error came from a logistic model using one input, the 60-session volatility of daily returns relative to peers.",67)
rows=[["Model","Validation Brier","2026 Brier","Avg. precision"]]
for name,label in [("constant","Fixed training rate"),("basic","Basic features"),("tracking","Relative volatility"),("expanded","All eight features")]:
    r=study["test"][name]
    rows.append([label,"%.5f"%study["validation"][name],"%.5f"%r["brier"],f"{r['average_precision']:.2%}"])
table(475,rows)
para(316,"Lower Brier scores indicate smaller probability errors. Higher average precision indicates better ranking. The eight-feature model performed slightly better on 2026 error, but changing the winner after viewing those results would bias the comparison.",70)
sub(220,"How much confidence should we place in the gain?")
para(200,"The selected model reduced mean squared error by 0.00259. Resampling complete dates in consecutive blocks preserves common market moves and some overlap between outcomes. Across 5,000 resamples, the 95% range was +0.00015 to +0.00467 for 20-day blocks and -0.00017 to +0.00476 for 40-day blocks. The longer range includes zero. No estimate reached the 50% alert threshold in this test.",115)
text(48,64,"Sources     models/multi_sector.json and models/multi_predictions.csv. The sample favours surviving companies.",8.8,grey)
pdf.showPage()
page(3,"Portfolio comparison","Did the fitted weights reduce risk?")
para(704,"In the five-stock example, the fitted portfolio had lower volatility than the entered portfolio in 2025. Equal weights produced slightly lower volatility still, with a much higher return than the fitted portfolio.",70)
sub(611,"Same holdings, different starting weights")
para(592,"The example invests INR 1 million across TCS, ITC, Reliance, SBI and Maruti. The optimizer uses 2019-2024 adjusted returns and a shrinkage covariance estimate. Each weight must be between zero and 35%. The test holds the starting shares throughout 2025.",80)
rows=[["Allocation","Return","Volatility","Max drawdown"]]
for key,label in [("entered","Entered"),("equal","Equal weight"),("min_variance","Minimum variance")]:
    r=alloc["comparison"][key]["evaluation"]
    rows.append([label]+[f"{r[k]:.2%}" for k in ["total_return","annual_volatility","max_drawdown"]])
table(472,rows)
para(342,"Volatility is annualized over 252 trading sessions. Drawdown measures the largest decline from a prior peak. The optimizer minimizes estimated variance. It cannot guarantee a higher return or a smaller drawdown. These figures exclude taxes and transaction costs.",79)
sub(236,"Conditions for a wider release")
para(216,"Keep estimates experimental until a fresh period confirms the result. Expand the panel using historical membership and independently checked adjustments. Validate relationship dates before testing any disruption effect. Review redistribution permissions, separate user accounts and monitor feed freshness before public access.",90)
para(115,"GitHub checks cover backend regressions, 21 frontend tests and fresh-container startup. Optional checks can skip in minimal installations. Permanent cloud hosting remains pending.",45)
text(48,64,"Sources     documentation/portfolio-example.json, benchmark.json and http-benchmark.json",8.8,grey)
pdf.showPage()
page(4,"Private integration","Recorded provider and model checks")
para(704,"Google sign-in, Gmail SMTP, Kotak Neo read-only market quotes and a local language model are configured. Quote coverage was audited on 24 December 2026 by exchange listing, including securities listed on both venues.",75)
rows=[["Exchange","Listings","Prices","Coverage"]]+[[venue,f"{count:,}",f"{priced:,}",f"{priced/count:.2%}"] for venue,(count,priced) in quote_counts.items()]
table(601,rows)
sub(443,"Market-regime challenger")
rows=[["Model","2026 Brier","Avg. precision","Calibration error"]]
for name,label in [("tracking","Tracking"),("regime_relative","Regime + relative signals"),("regime_recent","Recent-outcome weighting")]:
    r=challenger["test"][name]
    rows.append([label,f"{r['brier']:.5f}",f"{r['average_precision']:.2%}",f"{r['calibration_error']:.2%}"])
table(406,rows)
para(268,"Recent weighting lowered reviewed 2026 error. Regime plus relative signals still won earlier validation. Its 40-session uncertainty interval includes zero. Independent evaluation is scheduled after twenty later sessions.",68)
sub(174,"Remaining data gaps")
no_price=sum(r["no_price"] for r in venue_counts.values())
unmapped=sum(r["unmapped"] for r in venue_counts.values())
para(155,f"Kotak supplied no positive quote for {no_price} listings and had no instrument match for {unmapped} listings. Older daily histories can be incomplete during broker service interruptions. The interface identifies missing prices and partial history ranges explicitly.",70)
text(48,64,"Sources     models/challenger.json and private listing-level Kotak quote coverage audit",8.8,grey)
pdf.showPage()
gnn=json.loads((out/"directed-gnn-evaluation.json").read_text())
page(5,"Graph learning","The graph model still trails the baseline")
para(704,f"The directed two-layer PyTorch experiment covers {gnn['rows']} supplier observations across {gnn['events']} later event episodes. Each fit uses only labels ending before the test event, training-only scaling and three fixed seeds.",80)
rows=[["Specification","Brier error","Avg. precision","Graph weight"]]
for key,label in [("historical_rate","Historical event rate"),("no_edges","No-edge neural model"),("directed_gnn","Directed GNN"),("guarded_graph","Earlier-event guard")]:
    r=gnn['metrics'][key]
    rows.append([label,f"{r['brier']:.5f}",f"{r['average_precision']:.2%}","Prior validation" if key=='guarded_graph' else "-"])
table(570,rows)
sub(365,"A guard against unsupported graph influence")
para(345,"The revised guard chooses a graph weight of 0, 0.25, 0.5 or 1 using the latest earlier completed event. Its inner training set must include at least two episodes. Without that evidence it uses zero graph weight. This reduces raw GNN error, but the historical-rate baseline still has the lowest probability error.",110)
sub(200,"What remains unproven")
para(180,"The sample is small and relationship ascertainment can be retrospective. This revised protocol uses data reviewed in earlier work, so its results require fresh prospective confirmation. Neither the guard nor the raw GNN drives portfolio forecasts. Brier error and ranking measure different properties.",100)
text(48,64,"Sources     directed-gnn-evaluation.json and directed-gnn-predictions.csv",9,grey)
pdf.showPage()
filings=json.loads((out/'fresh-filing-evaluation.json').read_text())
page(6,"Filing extraction","Six filings matched the labeled field")
para(704,"The original five-form transfer check now includes one follow-up official NHTSA filing. Expected manufacturer names were recorded before execution. This tests one structured field, not complete relationship extraction or general language-model accuracy.",90)
table(570,[["Filing","Source page","Exact field","Status"]]+[[r['id'],str(r['found'][0][0]),"Matched" if r['exact'] else "Mismatch","Reviewed"] for r in filings['cases']])
sub(310,"Missing names must remain unknown")
para(290,"Additional regression controls reject NR, N/A, unknown and not-reported values. They also check multiline forms and a company name appearing only in narrative text. The assistant uses the structured field for manufacturer-field questions and abstains when that field is incomplete.",100)
sub(160,"Source traceability")
para(140,"Every result includes the original regulatory PDF URL and page. Full links and expected fields appear in fresh-filing-evaluation.json. The six-document convenience sample provides limited transfer evidence, not a population accuracy estimate.",70)
text(48,64,"Sources     NHTSA reports 23V855, 23V360, 24V697, 24E092, 24V739 and 24V943",9,grey)
pdf.showPage()
page(7,"Reproducibility","Software checks and future validation")
sub(680,"Semantic retrieval and grounded answers")
para(660,"Eighteen public PDFs provide 5,764 admitted native passages. Eight questions on one new and one previously reviewed report pass 6/8 criteria in a service-available raw-source retry, then 8/8 after cover/section retrieval fixes and source-bound conflict reviews. An earlier connection-error and duplicate-source run is preserved separately. Different business descriptions remain explicit rather than forcing a sector. These supervised regressions do not establish general accuracy.",115)
sub(505,"Frozen prospective supplier testing")
para(485,"The local ledger begins with 46 baseline disclosures. Discovery records new candidate filings and events. Forecasts are frozen before scoring, and scoring requires twenty complete later trading sessions. Current baseline records are not backfilled as prospective predictions. A synthetic end-to-end test checks this software path.",105)
sub(340,"Verified delivery and outstanding constraints")
para(320,f"Local release checks passed {release_checks['backend_tests']['passed']} backend tests, 21 frontend tests, TypeScript and the production build. RAG criteria are paired with manual review; a wording mismatch is not automatically a factual error. GitHub CI and the account-preserving public rollout are checked separately. Real future outcomes, larger independent event samples and broader answer-quality evaluation remain research constraints.",125)
text(48,64,"Sources     semantic-rag.md, prospective-suppliers.md and completion-audit.md",9,grey)
pdf.showPage()
page(8,"Release checks","Independent setup and answer failure checks")
sub(680,"Live answer review revealed factual errors")
para(660,"Six initial local-model answers exposed a changed part name (winkers became wipers), reversed headlamp negation, and an unsupported causal explanation. Source-backed guards now handle the affected topics and preserve unknown amounts. The final six-case replay uses five guarded replies and one generated speaker-attribution reply. It is a regression check, not a general accuracy score.",125)
sub(495,"PDF failures now have explicit outcomes")
para(475,"A generated image-only PDF passed local OCR and recovered its manufacturer field. Corrupt and encrypted inputs produce review statuses instead of disappearing silently. OCR-derived text remains flagged for source review. One further official filing, 24V943, matched its labeled supplier field.",100)
sub(335,"A separate installation and real browsers passed")
para(315,"A new Windows virtual environment installed the declared core and RAG dependencies, independently downloaded issuer PDFs and MiniLM, built 211 passages and passed an offline retrieval check. Headless Chrome passed authenticated temporary-account tests at 1366 and 390 pixels, including the full catalog, model labels and research views. No page errors or page-level horizontal overflow occurred.",120)
para(145,"Event and calibration diagnostics still favor historical event rates over the neural models for both recalls and production cuts. The four-event uncertainty analysis is exploratory. Future market outcomes and permanent cloud hosting remain outstanding.",70)
text(48,64,"Sources     answer-quality-review.json, ocr-check.json, fresh-setup-check.json and browser-release-check.json",8,grey)
pdf.showPage()
page(9,"New filing formats","New forms exposed a parser gap")
para(704,"Four additional 2025 NHTSA reports had labels fixed from their source fields before the initial run. The unchanged parser passed two. It missed two newer forms that insert supplier metadata before the name. The original failed results remain available.",90)
transfer=json.loads((out/'2025-filings-regression.json').read_text())
baseline=json.loads((out/'2025-filings-baseline.json').read_text())
table(565,[["2025 filing and labelled field","First run","After fix","Page"]]+[
    [f"{r['id']}  {r['expected'] or 'No named maker (NR)'}",
     ('Abstained' if r['expected'] is None else 'Matched') if baseline['cases'][i]['field_passed'] else 'Missed',
     ('Abstained' if r['expected'] is None else 'Matched') if r['field_passed'] else 'Missed',str(r['page'])]
    for i,r in enumerate(transfer['cases'])])
sub(350,"Four regression cases now pass")
para(330,"The revised reader accepts labelled supplier tier/type metadata and rejects chronology-only names. Structured answers retain source links even when the manufacturer field is missing. The earlier six-report sample still passes. These checks supply the reviewed source page, so they do not measure retrieval or free-form generation accuracy.",115)
sub(195,"OCR and cached downloads")
para(175,"Two rasterized official pages passed OCR checks, including a missing-name control. Both remain flagged for review. These are controlled image conversions, not naturally scanned filings. The isolated indexer also reproduced all 211 passages with network access blocked after caching three issuer PDFs.",100)
text(48,64,"Sources     NHTSA reports 25V645, 25V712, 25V091 and 25V193, page 2; filing-cache-check.json",8,grey)
pdf.showPage()
page(10,"Public delivery","Accounts persist and saved data refreshes")
sub(680,"Windows sign-in starts the public dashboard")
para(660,"The owner approved an ordinary-user Windows logon task. Its verification run returned result 0 and reused the existing public tunnel. The sharing script retains public accounts and saved portfolios across restarts. Verified rolling backups and a disposable restore check protect recovery. Original private accounts and credentials remain separate.",120)
sub(505,"Official saved closes refresh independently")
para(485,"The 15-minute worker checks official exchange archives even when Git is unchanged or unavailable. Both venues contain 31 December closes. Reviewed classifications and accounts are retained. Browser revision checks preserve unsaved edits. The target uses a weekday/19:00 IST convention; actual price dates and source failures remain explicit. These are not live quotes.",115)
sub(335,"What still needs external setup or evidence")
para(315,"The public copy now passes real Google account linking and Google-only login. Its dedicated Gmail sender delivered both a unique test and an actual recovery message to the Inbox; no password was changed. The laptop must remain online, and a new tunnel domain needs a matching Google callback. Permanent hosting, permitted free true-live quotes and wider independent predictive evidence remain outstanding.",130)
checks=release_checks
para(140,f"Verification: {checks['backend_tests']['passed']} backend tests, 21 frontend tests, and Chrome checks at phone and desktop widths passed. The real public rollout retained all existing accounts and workspace revisions. Synthetic revision changes exercised the browser refresh path without inventing market prices.",75)
text(48,64,"Sources     shared-instance-release.json, shared-refresh-browser-check.json and live-feed-research.md",8,grey)
pdf.showPage()
page(11,"Additional RAG validation","New issuers exposed a routing failure")
sub(680,"Twenty questions were frozen before the first run")
para(660,"Four complete annual reports were added to the earlier corpus. Eight questions had labelled answer pages; twelve tested future prices, missing customer shares and absent reports. The original assistant ignored annual-report wording and generated unsupported answers even when retrieval found the right page.",100)
rag=json.loads((out/'phase9-known-issuer-rag-regression-hybrid.json').read_text(encoding='utf-8'))
table(505,[["Check","Original","Revised","Cases"],["Labelled page in top four","8/8",f"{rag['positive_hit_at_4']}/8","8"],["Absent report rejected","0/4",f"{rag['absent_document_abstention']}/4","4"],["Narrow answer criteria","10/20",f"{rag['automated_answer_criteria_passed']}/20","20"]])
sub(325,"Source scoping is fixed; generation still has limits")
para(305,"Annual reports now enter document retrieval. Issuers and requested fiscal periods are filtered before candidate truncation. The hybrid retriever found all eight labelled pages, versus six with lexical retrieval. Hybrid reciprocal rank fell from 0.85417 to 0.79167, so a universal ranking improvement is not claimed.",110)
para(175,"The latest eight-case replay passes unchanged criteria after targeted retrieval and supervised conflict records. All six labelled answer pages are retrieved in the top four. Atma's annual report was previously reviewed; its newly evaluated scanned results filing passes 0/3 bundled and 2/3 English. A visually reviewed missing heading repairs the third known candidate. OCR remains quarantined, and original failures are retained.",95)
text(48,64,"Sources     issuer-rag-*.json; checks/issuer-rag-cases.json; semantic-rag.md",8,grey)
pdf.showPage()
page(12,"Broader model transfer","The graph still trails a wider baseline")
sub(680,"114 supplier observations across six reviewed dates")
para(660,"The fixed architecture was tested on nineteen suppliers at each of six previously reviewed disruption dates. Only completed earlier labels trained each model. Training-only scaling and three fixed seeds were retained. Previously reviewed outcomes matched; the wider panel is retrospective, not prospective evidence.",100)
transfer=json.loads((out/'gnn-transfer-evaluation.json').read_text())
names=[('historical_rate','Historical rate'),('price_logit','Price/kind logistic'),('link_logit','Customer-link logistic'),('no_edges','No-edge neural model'),('directed_gnn','Directed GNN')]
table(505,[["Model","Brier","Production","Recall"],*[[label,f"{transfer['event_weighted_brier'][key]:.5f}",f"{transfer['by_kind_event_weighted_brier']['production'][key]:.5f}",f"{transfer['by_kind_event_weighted_brier']['recall'][key]:.5f}"]for key,label in names]])
sub(265,"Further recall results depend on timing")
para(245,"Two new Suzuki Motorcycle dates yield 38 rows. Historical-rate Brier 0.12713 beats price/kind 0.12886. With one extra session, price/kind 0.11185 beats baseline 0.11543. Each timing has one event favoring each model. Unknown supplier links stay excluded; no model is promoted.",68)
sub(160,"Coverage remains explicit")
para(140,"There are 12 unknown sectors, 159 provisional labels and 77 missing histories. ACE Edutrend's report has different IT and education descriptions; Atma has conflicting manufacturing disclosures. Neither is promoted. A further Bentley report needs fuller review. No missing price is invented.",70)
text(48,64,"Sources     phase9-validation.md; phase9-release-check.json; suzuki-motorcycle-recall-first-pass.json",7,grey)
pdf.save()
