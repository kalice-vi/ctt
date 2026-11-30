/* CTT map: explanatory catalog and synthetic choices, never runtime telemetry. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.CTTTree=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
const catalog=[{"id": "app-development", "title": "Application development", "choices": [{"id": "build-app", "title": "Build app", "kind": "workflow"}, {"id": "design-2d-game", "title": "Design 2D game", "kind": "workflow"}, {"id": "fix-app", "title": "Fix app", "kind": "workflow"}, {"id": "website-api", "title": "Website API integration", "kind": "workflow"}, {"id": "app-development-generic", "title": "App development fallback", "kind": "workflow"}]}, {"id": "marketing", "title": "Marketing", "choices": [{"id": "marketing-report", "title": "Marketing brief", "kind": "workflow"}, {"id": "marketing-generic", "title": "Marketing fallback", "kind": "workflow"}]}, {"id": "research", "title": "Research", "choices": [{"id": "research-report", "title": "Research report", "kind": "workflow"}, {"id": "research-generic", "title": "Research fallback", "kind": "workflow"}]}, {"id": "data-processing", "title": "Data processing", "choices": [{"id": "data-transform", "title": "Data transform", "kind": "workflow"}, {"id": "reconcile-data", "title": "Data reconciliation", "kind": "workflow"}, {"id": "data-processing-generic", "title": "Data processing fallback", "kind": "workflow"}]}, {"id": "accounting", "title": "Accounting", "choices": [{"id": "account-reconcile", "title": "Account reconciliation", "kind": "workflow"}, {"id": "accounting-generic", "title": "Accounting fallback", "kind": "workflow"}]}, {"id": "documents", "title": "Documents", "choices": [{"id": "document-draft", "title": "Document draft", "kind": "workflow"}, {"id": "documents-generic", "title": "Documents fallback", "kind": "workflow"}]}, {"id": "operations", "title": "Operations", "choices": [{"id": "process-audit", "title": "Process audit", "kind": "workflow"}, {"id": "operations-generic", "title": "Operations fallback", "kind": "workflow"}]}, {"id": "education", "title": "Education", "choices": [{"id": "lesson-plan", "title": "Lesson plan", "kind": "workflow"}, {"id": "education-generic", "title": "Education fallback", "kind": "workflow"}]}, {"id": "creative", "title": "Creative", "choices": [{"id": "creative-asset", "title": "Creative asset", "kind": "workflow"}, {"id": "creative-generic", "title": "Creative fallback", "kind": "workflow"}]}, {"id": "general", "title": "General", "choices": [{"id": "general", "title": "General work", "kind": "workflow"}, {"id": "json-data-task", "title": "Local JSON data task", "kind": "workflow"}, {"id": "general-json-check", "title": "JSON check with reviewed helper", "kind": "workflow"}]}];
const duration=44,W=1800,H=1880,contactSeconds=.15;
const nodes=[],edges=[];
function node(id,title,sub,x,y,w=210,kind='code'){nodes.push({id,title,sub,x,y,w,h:58,kind});}
function edge(from,to,label=''){if(!edges.some(e=>e.from===from&&e.to===to))edges.push({from,to,label});}
node('queue','100 TASKS','Sequential arrivals',250,205,220,'entry');
node('gate','INTAKE GATE','NEW / CONTINUE / uncertain',660,205,250,'decision');
node('new','NEW','Start a separate task',1020,167,230,'choice');
node('continue','CONTINUE','Resume known progress',1020,237,230,'choice');
node('uncertain','UNCERTAIN','No usable decision',1020,307,230,'choice');
node('evidence-wait','WAIT FOR EVIDENCE','Do not force a route',1450,307,260,'wait');
node('router','TIER ROUTER','Code-owned · not an LLM call',1450,205,280,'code');
node('lite','LITE','Small, verifiable local task',450,405,250,'choice');
node('standard','STANDARD','Multi-step work',800,405,250,'choice');
node('controlled','CONTROLLED','More authority safeguards',1150,405,250,'choice');
node('permission-wait','WAIT FOR APPROVAL','No permission, no execution',1510,405,290,'wait');
node('workflow-gate','WORKFLOW DECISION','Current eligible menu only',800,517,300,'decision');
node('join','WORKFLOW SELECTED','One page at a time',800,940,260,'code');
node('wcontract','CONTRACT PAGE','Freeze criteria and a measurable proxy',800,1040,360,'check');
node('pages','PROGRESSIVE PAGES','Read one node → do work → next',800,1120,320,'work');
node('material-decision','REPLAN IF NEEDED','Optional material judgment',420,1120,290,'decision');
node('research','TARGETED RESEARCH','Fresh evidence, then resume',80,1120,250,'work');
node('check','ARTIFACT CHECKS','Actual files, tests and readback',800,1215,320,'check');
node('fix','FIX / RECHECK','One illustrative loop, bounded',1220,1215,300,'work');
node('verify-decision','VERIFY DECISION','Standard / Controlled only',1220,1300,300,'decision');
node('review','ARTIFACT REVIEW','Separate reviewer, read-only',800,1380,340,'review');
node('keep','KEEP','No finding left open',400,1465,250,'choice');
node('proposal','PROPOSE IMPROVEMENT','Passive local guide',980,1465,270,'main');
node('candidate-check','CANDIDATE CHECKS','Observed, hash-bound',1260,1465,250,'check');
node('independent-review','SEPARATE REVIEW','Real substantive review',1570,1465,250,'review');
node('activate','ACTIVATE OR RETAIN','Not guaranteed automatic reuse',1570,1650,280,'review');
node('delivery','DELIVERY','Evidence table, gaps named',600,1560,320,'check');
node('lite-close','LITE CLOSE','Deterministic, evidence-linked',330,1740,300,'code');
node('close-decision','CLOSE DECISION','done / partial / blocked',860,1740,280,'decision');
node('done','DONE WITH EVIDENCE','Completed work and current checks',860,1820,310,'done');
node('retained','RETAIN PROPOSAL','Unvalidated changes stay partial',1570,1820,280,'wait');
node('chat','ORDINARY CHAT BYPASS','No task · outside these 100 IDs',250,307,300,'entry');
catalog.forEach((f,i)=>{const x=90+i*180;node('family:'+f.id,f.title.replace('Application development','App development'),f.choices.length+' choices',x,655,160,'family');f.choices.forEach((w,j)=>node('workflow:'+w.id,w.title.replace('Application','App').replace('development','dev').replace('reconciliation','reconcile').replace('Website API integration','Website API').replace('JSON check with reviewed helper','JSON check helper'),w.id,x,750+j*58,166,'workflow'));edge('workflow-gate','family:'+f.id);for(const w of f.choices){edge('family:'+f.id,'workflow:'+w.id);edge('workflow:'+w.id,'join');}});
for(const pair of [['queue','gate'],['gate','new'],['gate','continue'],['gate','uncertain'],['uncertain','evidence-wait'],['new','router'],['continue','router'],['router','lite'],['router','standard'],['router','controlled'],['controlled','permission-wait'],['lite','family:general'],['standard','workflow-gate'],['controlled','workflow-gate'],['join','wcontract'],['wcontract','pages'],['pages','check'],['pages','material-decision'],['material-decision','research'],['research','pages'],['check','fix'],['fix','pages'],['check','verify-decision'],['verify-decision','fix'],['verify-decision','review'],['check','review'],['review','keep'],['review','proposal'],['proposal','candidate-check'],['candidate-check','independent-review'],['independent-review','activate'],['activate','retained'],['activate','delivery'],['keep','delivery'],['delivery','lite-close'],['delivery','close-decision'],['lite-close','done'],['close-decision','done']])edge(...pair);
function makeTasks(){return Array.from({length:100},(_,i)=>{
const id=i+1,arrival=.5+i*.352,uncertain=id%20===0,approval=id%20===10;
const gate=uncertain?'uncertain':id%4===0?'continue':'new';let tier=approval?'controlled':id%3===0?'lite':id%3===1?'standard':'controlled';
const family=tier==='lite'?'general':catalog[(id-1)%10].id;
const fam=catalog.find(f=>f.id===family);const workflow=tier==='lite'?'json-data-task':fam.choices[Math.floor((id-1)/10)%fam.choices.length].id;
const rework=!uncertain&&!approval&&id%7===0,improve=!uncertain&&!approval&&tier!=='lite'&&id%11===0;
const path=['queue','gate',gate];let outcome='done';
if(uncertain){path.push('evidence-wait');outcome='waiting';}
else {path.push('router',tier);if(approval){path.push('permission-wait');outcome='waiting';}else{if(tier==='lite')path.push('family:general','workflow:'+workflow,'join','wcontract','pages');else path.push('workflow-gate','family:'+family,'workflow:'+workflow,'join','wcontract','pages');if(tier!=='lite'&&id%17===0)path.push('material-decision','research','pages');path.push('check');if(tier!=='lite')path.push('verify-decision');if(rework){path.push('fix','pages','check');if(tier!=='lite')path.push('verify-decision');}path.push('review');if(improve)path.push('proposal','candidate-check','independent-review','activate');else path.push('keep');path.push('delivery',tier==='lite'?'lite-close':'close-decision','done');}}
let t=arrival+contactSeconds;const segments=path.slice(0,-1).map((from,j)=>{const to=path[j+1],length=from==='pages'?.46:from==='gate'||from==='workflow-gate'||from.includes('decision')?.35:.22;const s={from,to,start:t,end:t+length};t=s.end+contactSeconds;return s;});
return {id,arrival,gate,tier,family,workflow,rework,improve,path,segments,finish:segments.at(-1).end,outcome};
});}
const tasks=makeTasks();
const events=tasks.flatMap(t=>[{time:t.arrival,id:t.id,node:'queue',from:null},...t.segments.map(s=>({time:s.end,id:t.id,node:s.to,from:s.from}))]).sort((a,b)=>a.time-b.time||a.id-b.id);
function snapshot(value){const time=typeof value==='number'&&Number.isFinite(value)?Math.min(duration,Math.max(0,value)):0;
const items=tasks.map(t=>{
 if(time<t.arrival)return {id:t.id,status:'pending',phase:'pending',node:'queue',from:null,to:null,progress:0};
 for(const seg of t.segments){
  if(time<seg.start)return {id:t.id,status:'active',phase:'contact',node:seg.from,from:null,to:null,progress:0};
  if(time<seg.end)return {id:t.id,status:'active',phase:'moving',node:seg.from,from:seg.from,to:seg.to,progress:(time-seg.start)/(seg.end-seg.start)};
 }
 return {id:t.id,status:t.outcome,phase:time<t.finish+contactSeconds?'contact':'settled',node:t.path.at(-1),from:null,to:null,progress:1};
});
const count=k=>items.filter(t=>t.status===k).length;const pending=count('pending'),active=count('active'),done=count('done'),waiting=count('waiting');
const occurred=events.filter(e=>e.time<=time),visits=Object.fromEntries(nodes.map(n=>[n.id,0]));for(const e of occurred)visits[e.node]++;
const decisionVisits=occurred.filter(e=>nodes.find(n=>n.id===e.node).kind==='decision').length;
return {time,items,pending,active,done,waiting,submitted:100-pending,events:occurred,visits,decisionVisits};}
return {W,H,duration,contactSeconds,catalog,nodes,edges,tasks,events,makeTasks,snapshot};
});
