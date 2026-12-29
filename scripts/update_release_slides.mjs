import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';
const root=process.cwd();
const runtime=process.env.RR_ARTIFACT_RUNTIME || 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1221-1159-0_26.1221.1159.0_x64__3k8sg7r9htsxt/dependencies';
process.env.RUNTIME_NODE_MODULES=`${runtime}/node/node_modules`;
process.env.RUNTIME_NODE=`${runtime}/node/bin/node.exe`;
const skill='C:/Users/Shefa/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations';
const {FileBlob,PresentationFile}=await import(pathToFileURL(`${runtime}/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs`).href);
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(`${skill}/container_tools/artifact_tool_utils.mjs`).href);
const source='documentation/RippleRisk-private-release.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(source));
const before=await p.inspect({select:'$.slides[*]',include:['id','index','elements.id','elements.text','elements.kind']});
const coverage=JSON.parse(await fs.readFile('data/coverage.json','utf8'));
for(const s of before.records) for(const e of s.elements??[]) {
 if(e.kind!=='textbox') continue;
 const replacements={'Aadi    /    25 December 2026':'Aadi    /    28 December 2026',
 'The directory covers 5,607 active equities':`The directory covers ${coverage.active.toLocaleString('en-US')} active equities`};
 if(replacements[e.text]) p.resolve(e.id).text=replacements[e.text];
 if(e.text.includes('Sector labels are provisional for')) p.resolve(e.id).text=`The dashboard matches NSE and BSE securities by ISIN. ${coverage.active-coverage.classified} active equities remain unclassified. Provisional labels remain visible.`;
 if(e.text.includes('25 December 2026')) p.resolve(e.id).text=e.text.replace('25 December 2026','29 December 2026');
}
const ct=p.slides.items[1].tables.items[0];
ct.cells.set(0,0,`Coverage through ${coverage.end}`);
ct.cells.set(1,1,coverage.active.toLocaleString('en-US'));
ct.cells.set(2,0,`Traded during the ${coverage.sessions.NSE}-session archive`);
ct.cells.set(2,1,coverage.recent.toLocaleString('en-US'));
ct.cells.set(3,0,`Traded on ${coverage.end}`);
ct.cells.set(3,1,coverage.latest_session.toLocaleString('en-US'));
const navy='#112E42',green='#006859';
function box(s,name,value,top,height,size=19,color=navy,bold=false){
 const sh=s.shapes.add({name,geometry:'textbox',position:{left:80,top,width:1120,height},fill:'none',line:{style:'solid',fill:'none',width:0}});
 sh.text=value;sh.text.style={typeface:'Arial',fontSize:`${size}pt`,color,bold,verticalAlignment:'top'};
}
function page(title,subtitle,rows,finding,source){
 const s=p.slides.add();s.background.fill='#FFFFFF';
 box(s,'Title',title,65,70,32,navy,true);box(s,'Subtitle',subtitle.replace(/\.$/,''),155,85,19);
 if(rows){const t=s.tables.add({rows:rows.length,columns:rows[0].length,left:80,top:270,width:1120,height:260,values:rows,columnWidths:[560,280,280]});
  for(let r=0;r<rows.length;r++)for(let c=0;c<rows[0].length;c++){const cell=t.getCell(r,c);cell.fill=r===0?navy:r%2?'#E5F1EF':'#F3F7F8';cell.text.style={typeface:'Arial',fontSize:'17pt',bold:r===0,color:r===0?'#FFFFFF':navy,alignment:c===0?'left':'right'};}
 }
 box(s,'Finding',finding,565,90,18,green,true);box(s,'Source',source,680,27,10);
 s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:[finding],sources:[source]});return s;
}
const g=JSON.parse(await fs.readFile('documentation/directed-gnn-evaluation.json','utf8'));
page('Historical event rates had the lowest Brier error',`${g.rows} supplier observations across ${g.events} historical test events. Training windows end before each event.`,
 [['Specification','Brier error','Avg. precision'],...Object.entries(g.metrics).map(([key,v])=>[({historical_rate:'Historical event rate',no_edges:'No-edge neural model',directed_gnn:'Directed GNN',guarded_graph:'Earlier-event guard'})[key],v.brier.toFixed(5),(v.average_precision*100).toFixed(2)+'%'])],
 'The guard reduces raw GNN error, but still trails the simple baseline. Neither neural variant drives portfolio forecasts.',
 'Source: RippleRisk directed GNN evaluation, 28 December 2026');
const f=JSON.parse(await fs.readFile('documentation/fresh-filing-evaluation.json','utf8'));
page('The parser matched six regulatory filings','This check tests the component-manufacturer field. It does not measure complete relationship extraction.',
 [['NHTSA filing','Source page','Exact match'],...f.cases.map(c=>[c.id,String(c.found[0][0]),c.exact?'Yes':'No'])],
 'A separate control suite checks multiline fields, absent names and NR values. The small convenience sample limits generalization.',
 'Source: NHTSA Part 573 reports, fresh-filing-evaluation.json');
let s=page('Semantic retrieval now runs offline','MiniLM embeddings combine with word and character retrieval over 211 local passages.',null,
 'Source pages support review. A retrieved passage alone does not establish that every generated claim is correct.',
 'Source: RippleRisk semantic RAG implementation and development retrieval evaluation');
box(s,'Retrieval details','Cached normalized vectors avoid repeat encoding. Diversity reranking reduces overlapping passages.',285,90,24);
box(s,'Evaluation scope','Five development questions found the expected source within four results. These are smoke checks, not held-out accuracy evidence.',415,110,24);
s=page('Prospective scoring waits for real market outcomes','The local ledger starts with 46 baseline disclosures. Existing records do not count as forward predictions.',null,
 'Deployment is excluded. Future independent outcomes and larger event samples remain necessary for model validation.',
 'Source: RippleRisk prospective ledger, end-to-end tests and GitHub CI');
box(s,'Pipeline','Discovery records a filing and event. The system freezes a forecast and scores it after 20 complete later sessions.',280,110,24);
box(s,'Software verification','GitHub verifies backend tests, the frontend and a container with empty local storage. Synthetic prices test the complete event-to-score path.',415,115,24);
s=page('Release checks exposed and fixed answer errors','Source guards preserve part names, negation, missing figures and the limits of historical documents',
 [['Check','Scope','Outcome'],['Real browser','1366 / 390 px','Passed'],['Separate install','Python and RAG','Passed'],['Local OCR','Generated scan','Passed'],['Answer replay','Six cases','Reviewed']],
 'The replay uses five source-backed replies and one generated reply. These checks do not establish general answer accuracy.',
 'Source: RippleRisk browser, clean-setup, OCR and live-answer review records');
await fs.mkdir('.local/release-review',{recursive:true});
for(const [i,slide] of p.slides.items.entries()) {const b=await p.export({slide,format:'png',scale:1});await fs.writeFile(`.local/release-review/slide-${i+1}.png`,new Uint8Array(await b.arrayBuffer()));}
await(await PresentationFile.exportPptx(p)).save('.local/release-review/candidate.pptx');
const result=await finalizePresentation({workspaceDir:root,candidatePath:path.join(root,'.local/release-review/candidate.pptx'),finalPath:path.join(root,'documentation/RippleRisk-final.pptx'),sourcePresentationPath:path.join(root,source),requestedSlideCount:13,pythonExecutable:`${runtime}/python/python.exe`,integrityValidatorPath:`${skill}/container_tools/inspect_presentation_package_integrity.py`,layoutValidatorPath:`${skill}/container_tools/inspect_presentation_layout_geometry.py`,layoutArgs:['--expected-slide-size-emu','12192000,6858000','--cover-role','preserve',...[2,3,5,6,7,9,10,13].flatMap(n=>['--require-native-table-slide',String(n)])],requiredNativeTableOwnerSlides:[2,3,5,6,7,9,10,13],fontPolicy:{basis:'reference',families:['Arial'],referencePath:path.join(root,source),referenceSha256:createHash('sha256').update(await fs.readFile(source)).digest('hex')},verifyArtifactToolImport:true,receiptPath:path.join(root,'.local/release-review/final-validation.json')});
console.log(JSON.stringify(result));
