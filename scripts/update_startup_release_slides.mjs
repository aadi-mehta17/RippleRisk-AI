import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash,randomUUID} from 'node:crypto';
const root=process.cwd();
const runtime=process.env.RR_ARTIFACT_RUNTIME||'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies';
process.env.RUNTIME_NODE_MODULES=`${runtime}/node/node_modules`;
process.env.RUNTIME_NODE=`${runtime}/node/bin/node.exe`;
const skill='C:/Users/Shefa/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations';
const {FileBlob,PresentationFile}=await import(pathToFileURL(`${runtime}/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs`).href);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(`${skill}/container_tools/artifact_tool_utils.mjs`).href);
const build='.local/startup-release';
await fs.mkdir(`${build}/output`,{recursive:true});
const source=`${build}/source.pptx`;
try{await fs.access(source);}catch{await fs.copyFile('documentation/RippleRisk-final.pptx',source);}
const p=await PresentationFile.importPptx(await FileBlob.load(source));
if([15,17].includes(p.slides.items.length)){
 const existing=await p.inspect({select:'$.slides[*]',include:['id','index','elements.text']});
 const appendix=existing.records.filter(s=>s.index>=13);
 const expected=['Newer recall forms exposed a parser gap','Public accounts persist through restarts','New issuer questions exposed a routing failure','The wider supplier panel still favors the baseline'];
 if(appendix.some((s,i)=>!s.elements.some(e=>e.text===expected[i])))throw Error('Unexpected existing appendix slides');
 for(const slide of [...appendix].reverse())p.delete(slide.id);
}
if(p.slides.items.length!==13)throw Error('Expected the thirteen-slide research release before the updated appendix');
const before=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.kind','elements.text']});
const target='Deployment is excluded. Future independent outcomes and larger event samples remain necessary for model validation.';
const matches=before.records.flatMap(s=>s.elements.filter(e=>e.kind==='textbox'&&e.text===target));
const updated='Future independent outcomes and larger event samples remain necessary for model validation. The shared release uses a temporary tunnel.';
if(matches.length===1)p.resolve(matches[0].id).text=updated;
else if(!before.records.some(s=>s.elements.some(e=>e.text===updated)))throw Error('Expected the deployment qualification');
const navy='#112E42',green='#006859';
function box(slide,name,text,top,height,size=19,color=navy,bold=false){
 const shape=slide.shapes.add({name,geometry:'textbox',position:{left:80,top,width:1120,height},fill:'none',line:{style:'solid',fill:'none',width:0}});
 shape.text=text;shape.text.style={typeface:'Arial',fontSize:`${size}pt`,color,bold,verticalAlignment:'top'};
}
function tablePage(title,subtitle,rows,finding,sources){
 const slide=p.slides.add({layoutId:p.slides.items[12].layout.id});
 slide.background.fill='#FFFFFF';
 box(slide,'Title',title,65,70,32,navy,true);
 box(slide,'Subtitle',subtitle,155,85,19);
 const table=slide.tables.add({rows:rows.length,columns:3,left:80,top:270,width:1120,height:260,values:rows,columnWidths:[560,280,280]});
 for(let r=0;r<rows.length;r++)for(let c=0;c<3;c++){
  const cell=table.getCell(r,c);cell.fill=r===0?navy:r%2?'#E5F1EF':'#F3F7F8';
  cell.text.style={typeface:'Arial',fontSize:'17pt',bold:r===0,color:r===0?'#FFFFFF':navy,alignment:c===0?'left':'right'};
 }
 box(slide,'Finding',finding,565,90,18,green,true);
 box(slide,'Source',sources.label,680,27,10);
 slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[sources.cue],sources:sources.links});
 return table;
}
const initial=JSON.parse(await fs.readFile('documentation/2025-filings-baseline.json','utf8'));
const revised=JSON.parse(await fs.readFile('documentation/2025-filings-regression.json','utf8'));
const outcome=(r)=>r.field_passed?(r.expected===null?'Abstained':'Matched'):'Missed';
tablePage('Newer recall forms exposed a parser gap',
 'The initial parser passed two of four additional 2025 reports. Supplier metadata caused both misses',
 [['Official report','First run','After fix'],...revised.cases.map((r,i)=>[r.id+(r.expected===null?' (missing name)':''),outcome(initial.cases[i]),outcome(r)])],
 'Seven known-page checks pass after the spacing fix. New blank-page and WM-logo controls pass both recognizers; financial-table review remains necessary.',
 {label:'Source: NHTSA Part 573 reports, page 2, and RippleRisk transfer checks',cue:'The source labels preceded the first run. The corrected cases no longer constitute held-out validation. Structured answers received the reviewed page, so this does not measure retrieval accuracy. Separately, English OCR improved three newly labelled natural pages from 1/3 bundled to 3/3 on the first English run. A numeric-only crop retry then repaired the remaining cash punctuation regression while preserving original readings and requiring review. Those five convenience pages are not general OCR accuracy. A further Bhavik cover/contents first pass scored 1/2 English versus 0/2 bundled. CONTENTS OFTHE REPORT fails the frozen phrase criterion, and page 09 was read as 60. The original first-pass labels and failures remain unchanged. A generic two-crop consensus repairs whitespace only. A hash-bound reviewed correction separately repairs the misread 60 to 09, retaining original text and confidence. Seven known-page regressions pass; an additional untouched AVSL cover passes both recognizers. A subsequent first pass on a truly blank Citurgia back page and a stylized WM back cover passes both recognizers. The evaluator now rejects empty unlabelled expectations and requires a blank control to produce no recognized text. These controls do not validate tables. None of this verifies financial tables automatically. Unreviewed OCR is excluded from automatic RAG indexing.',links:[...revised.cases.map(r=>r.source+'#page=2'),'documentation/natural-scan-english-first-pass.json','documentation/natural-scan-transfer.json','documentation/phase3-natural-scan-first-pass.json','documentation/phase4-seven-page-ocr-regression.json','documentation/phase4-ocr-review-check.json','documentation/phase4-avsl-ocr-first-pass.json','documentation/phase5-ocr-first-pass.json','documentation/phase5-validation.md']});
tablePage('Public accounts persist through restarts',
 'Source updates retain public accounts. Original private accounts and credentials remain separate',
 [['Feature','Cadence or result','State'],['Windows sign-in startup','Task result 0','Enabled'],['Official saved-close checks','Every 15 minutes','Running'],['Browser snapshot checks','Every minute','Running'],['Public account backups','Two weekly copies','Verified']],
 'Public Google-only login, real Gmail Inbox receipt and recovery delivery passed. Permanent hosting and permitted true-live quotes remain outstanding.',
 {label:'Source: RippleRisk public rollout, account-provider checks and Windows task verification, 30 December 2026',cue:'The owner approved the ordinary-user startup task. The temporary URL can change after a tunnel restart. Browser refresh retains unsaved edits. A dedicated public Google client passed real account linking and returning Google-only login. New-user Google entry passed an isolated mocked-provider test. A dedicated encrypted Gmail sender delivered a unique test and an actual recovery email to the real Inbox; no password was changed. No live price feed or permanent cloud hosting is claimed.',links:['deploy/free-sharing.md','documentation/shared-instance-release.json','documentation/shared-login-setup.md','documentation/live-feed-research.md','documentation/public-auth-validation.json']});
const rag=JSON.parse(await fs.readFile('documentation/phase5-known-issuer-rag-regression-hybrid.json','utf8'));
tablePage('New issuer questions exposed a routing failure',
 'Twenty frozen questions use actual retrieval, complete source declarations and the local generator',
 [['Check','Original','Revised'],['Labelled page in top four','8/8',`${rag.positive_hit_at_4}/8`],['Absent report rejected','0/4',`${rag.absent_document_abstention}/4`],['Narrow answer criteria','10/20',`${rag.automated_answer_criteria_passed}/20`]],
 'Production: 4,558 passages / 15 PDFs. A separate new bank scores 9/11 raw, 11/11 after supervised source review; frozen page hit@4 stays 5/8.',
 {label:'Source: issuer-rag evaluation files, complete-business checks and new-issuer transfer',cue:'The earlier 18/20 result is preserved. A generic business-declaration reader repairs the two omitted product facts without an issuer/product lookup list. Six repeats and a separate first-run ten-question, three-issuer transfer passed narrow checks. The latter uses a temporary 2128-passage corpus, not the production index. These are small convenience cases, not general factual accuracy. A further six-question Bhavik first pass passed two relevant-page checks, two absence checks and all six narrow answer criteria. Native passages were then added to production: eight reviewed reports and 1757 passages. Scanned cover/index pages remain excluded. Further first-pass Avishkar checks scored 5/6 narrow criteria; manual review found the missed criterion demanded an unnecessary synonym, while the answer correctly identified real estate. A separate six-case AVSL/Cityon bank scored 4/6 initially. Fixing report-versus-comparative-year scope and prioritizing complete declarations repaired Cityon business retrieval. Explicit financial-note priority and a generic specific-row/year instruction repaired a remaining share-sales omission: final 6/6, with original and intermediate results retained. Production now has fifteen public PDFs and 4558 native passages. Eleven additional cases on Atma, Citurgia, Revati and Williamson scored 9/11 raw keyword criteria, but manual review found only 6/11 retained material qualifiers. Hash-bound reviewed disclosures and source cautions now pass all eleven narrow criteria. This supervised intervention is not general model accuracy. Frozen relevant-page hit@4 remains 5/8, not a retrieval improvement. Atma contains conflicting business descriptions and an unverified printed identifier; Citurgia contains inconsistent report years and two ISINs. Both sector classifications remain pending. Revati and Williamson receive reviewed mappings, leaving 12 unknown sectors, 162 provisional and 78 missing histories. A 499-archive BSE-code audit found no alternate-ISIN candidates for the missing histories. The former Cityon-absent control was valid only before that report was added. Natural-scan OCR still requires review.',links:['documentation/dec29-price-rag-followup.md','documentation/issuer-rag-pre-business-fix-hybrid.json','documentation/issuer-rag-regression-hybrid.json','documentation/business-answer-regression.json','documentation/fresh-issuer-rag-baseline-hybrid.json','documentation/phase3-issuer-rag-baseline-hybrid.json','documentation/phase4-issuer-rag-baseline-hybrid.json','documentation/phase4-additional-rag-baseline-hybrid.json','documentation/phase4-additional-rag-regression-hybrid.json','documentation/phase4-known-issuer-rag-regression-hybrid.json','documentation/phase5-known-issuer-rag-regression-hybrid.json','documentation/phase5-issuer-rag-baseline-hybrid.json','documentation/phase5-issuer-rag-manual-review.json','documentation/phase5-issuer-rag-regression-hybrid.json','documentation/history-identifier-review.json']});
const transfer=JSON.parse(await fs.readFile('documentation/gnn-transfer-evaluation.json','utf8'));
const labels=[['historical_rate','Training historical rate'],['price_logit','Price/kind logistic'],['link_logit','Customer-link logistic'],['no_edges','No-edge neural model'],['directed_gnn','Directed GNN']];
tablePage('The wider supplier panel still favors the baseline',
 'Original window: 114 observations at six reviewed dates; event-weighted Brier error, lower is better',
 [['Model','Production cuts','Recalls'],...labels.map(([key,label])=>[label,transfer.by_kind_event_weighted_brier.production[key].toFixed(5),transfer.by_kind_event_weighted_brier.recall[key].toFixed(5)])],
 'Historical rate also wins at 2.5, 5 and 7.5-point underperformance cutoffs, for cuts and recalls separately. These reuse six retrospective event dates.',
 {label:'Source: fixed GNN transfer protocol, predictions and event-cluster evaluation',cue:'All nineteen eligible suppliers were evaluated at each date. Training labels ended before the event; scaling used training only. The eight earlier reviewed supplier outcomes matched. Customer links may be ascertained retrospectively and do not establish every recalled component maker. The exploratory paired GNN interval includes zero. A separate logistic transfer excludes the test supplier from every earlier training row: 114 observations, nineteen suppliers, six already reviewed dates. Held-out historical rate still wins production cuts and recalls. The supplier holdout is not new-event or prospective evidence. A subsequent frozen Toyota recall-only check uses four additional non-overlapping dates and 76 supplier observations. Historical-rate Brier 0.279883 beats price/kind 0.317948; one-session delay gives 0.286023 versus 0.329091. Unknown customer/component links are excluded; no relationship-value or production-cut conclusion follows. It is retrospective, one manufacturer and four clusters, with no active model changes. A further frozen 199-draw within-event link-shuffle control reproduces the saved logistic probabilities, then preserves each event link count while permuting suppliers. Actual-link Brier 0.227887 is worse than the shuffled mean 0.224684 and historical rate 0.202724. Production and recalls both remain weaker. Rank diagnostics are exploratory, not formal causal p-values; shuffles are not new event observations. A further frozen target-definition sensitivity refits the same fixed logistic specification using earlier completed labels at 2.5, 5 and 7.5-point excess-return cutoffs. The original 5-point labels and probabilities reproduce. Historical rate beats price/kind and customer-link models at all three definitions, also for cuts and recalls separately. Each target reuses 114 rows at the same six dates; 342 saved rows are not independent new observations. No target or active model was selected from these results.',links:['documentation/gnn-transfer-evaluation.json','documentation/gnn-transfer-predictions.csv','checks/gnn-transfer-protocol.json','documentation/supplier-holdout-evaluation.json','documentation/toyota-recall-first-pass.json','checks/toyota-recall-protocol.json','documentation/link-permutation-first-pass.json','checks/link-permutation-protocol.json','checks/label-threshold-protocol.json','documentation/label-threshold-first-pass.json']});
for(const [index,slide]of p.slides.items.entries()){
 const preview=await p.export({slide,format:'png',scale:1});
 await fs.writeFile(`${build}/slide-${index+1}.png`,new Uint8Array(await preview.arrayBuffer()));
}
const tables=[2,3,5,6,7,9,10,13,14,15,16,17];
await(await PresentationFile.exportPptx(p)).save(`${build}/candidate.pptx`);
const finalPath=path.join(root,`${build}/output/RippleRisk-${randomUUID()}.pptx`);
const receiptPath=path.join(root,`${build}/validation-${randomUUID()}.json`);
const result=await finalizePresentation({workspaceDir:root,candidatePath:path.join(root,`${build}/candidate.pptx`),finalPath,sourcePresentationPath:path.join(root,source),requestedSlideCount:17,pythonExecutable:`${runtime}/python/python.exe`,integrityValidatorPath:`${skill}/container_tools/inspect_presentation_package_integrity.py`,layoutValidatorPath:`${skill}/container_tools/inspect_presentation_layout_geometry.py`,layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','preserve',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],requiredNativeTableOwnerSlides:tables,fontPolicy:{basis:'reference',families:['Arial'],referencePath:path.join(root,source),referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},verifyArtifactToolImport:true,receiptPath});
console.log(JSON.stringify(result));
if(result.packageIntegrity.status!=='pass')throw Error('Presentation finalization failed');
await fs.copyFile(receiptPath,`${build}/final-validation.json`);
await fs.copyFile(finalPath,'documentation/RippleRisk-final.pptx');
