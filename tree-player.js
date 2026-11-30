/* Explanatory browser player; all decisions/events come from synthetic CTTTree model. */
(()=>{'use strict';
const m=CTTTree,g=CTTGeometry,canvas=document.getElementById('scene'),ctx=canvas.getContext('2d');
const layout=g.layout(m),byId=new Map(layout.nodes.map(n=>[n.id,n]));
const visualId=id=>layout.alias.get(id)||id;
const routes=new Map(layout.edges.map(e=>[`${e.from}>${e.to}`,g.route(byId.get(e.from),byId.get(e.to),layout.nodes)]));
const $=id=>document.getElementById(id),buttons={play:$('play'),replay:$('replay'),speed:$('speed'),scrub:$('scrub'),fit:$('fit'),follow:$('follow'),zoomIn:$('zoom-in'),zoomOut:$('zoom-out')};
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v)),pad=n=>String(n).padStart(3,'0');
let time=0,playing=!matchMedia('(prefers-reduced-motion: reduce)').matches,last=null,selectedId=null,selectedNode=null,autoFollow=true;
// Fit the whole map inside the 1200x760 viewport with a small margin. The old
// fixed centre sat ~115px above the content, which clipped the bottom row of
// nodes even in Overview.
const cam={x:874,y:994,z:.40},target={x:874,y:994,z:.40};
const palette={navy:'#0b1427',panel:'#18283f',dark:'#101e32',gold:'#f3c96a',mint:'#75eccb',ink:'#edf5ff',muted:'#afc2d7',line:'#38516b',warn:'#ffad8f',purple:'#b9a4ff'};
function rounded(x,y,w,h,r,fill,stroke,lineWidth=1){ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=lineWidth;ctx.stroke();}}
function line(route){ctx.beginPath();ctx.moveTo(route.ax,route.ay);for(const p of route.points.slice(1))ctx.lineTo(p.x,p.y);ctx.strokeStyle=palette.line;ctx.lineWidth=1.3;ctx.globalAlpha=.55;ctx.stroke();ctx.globalAlpha=1;}
function textFit(text,max=28){return text.length>max?text.slice(0,max-1)+'…':text;}
function nodeDraw(n,s,highlight=false){const w=n.w,h=n.h,x=n.x-w/2,y=n.y-h/2,kind=n.kind,border=highlight?palette.gold:palette.line;
 rounded(x,y,w,h,10,kind==='decision'?'#282e3c':kind==='wait'?'#302437':palette.panel,border,highlight?2.7:1.2);
 ctx.fillStyle=highlight?palette.gold:kind==='wait'?palette.warn:palette.line;ctx.fillRect(x+11,y+10,3,h-20);ctx.fillStyle=palette.ink;ctx.font='700 14px system-ui, sans-serif';ctx.textAlign='left';ctx.fillText(textFit(n.title,Math.floor((w-28)/8)),x+22,y+25);ctx.fillStyle=palette.muted;ctx.font='11px system-ui, sans-serif';ctx.fillText(textFit(n.sub,Math.floor((w-28)/6)),x+22,y+43);
 if(s.visits[n.id]){const badge=String(s.visits[n.id]);rounded(x+w-25,y-12,Math.max(27,badge.length*8+13),19,8,highlight?palette.gold:palette.line);ctx.textAlign='center';ctx.fillStyle=highlight?palette.navy:palette.ink;ctx.font='700 11px ui-monospace,monospace';ctx.fillText(badge,x+w-25+Math.max(27,badge.length*8+13)/2,y+2);}
}
function pos(n){return {x:(n.x-cam.x)*cam.z+600,y:(n.y-cam.y)*cam.z+380};}
function focus(s){let item=selectedId?s.items[selectedId-1]:null;if(item&&item.status==='pending')item=null;if(!item){const eligible=s.items.filter(t=>t.status==='active');item=eligible.at(-1)||s.items.filter(t=>t.status!=='pending').at(-1);}const path=item&&m.tasks[item.id-1];let n=selectedNode?byId.get(selectedNode):item&&byId.get(visualId(item.node));
 if(autoFollow&&!selectedNode&&n){const to=item.to&&byId.get(visualId(item.to));target.x=n.x+(to?(to.x-n.x)*item.progress:0);target.y=n.y+(to?(to.y-n.y)*item.progress:0);target.z=.95;}
 const highlighted=g.lighting(m,s);return {item,path,highlighted};}
function updateText(s,view){for(const k of ['submitted','active','done','waiting'])$(k).textContent=s[k];$('decisions').textContent=s.decisionVisits;
 $('clock').textContent=String(Math.floor(time/60)).padStart(2,'0')+':'+String(Math.floor(time%60)).padStart(2,'0')+' / 00:44';buttons.scrub.value=String(time);buttons.play.textContent=playing?'Pause':'Play';buttons.play.setAttribute('aria-label',playing?'Pause animation':'Play animation');buttons.follow.setAttribute('aria-pressed',String(autoFollow));
 const targetNode=selectedNode&&byId.get(selectedNode),t=view.path;
 $('selected').textContent=targetNode?targetNode.title:t?'Task '+pad(t.id):'No tasks yet';$('gate-info').textContent=t?t.gate.toUpperCase():'—';$('tier-info').textContent=t&&t.gate!=='uncertain'?t.tier.toUpperCase():'—';$('family-info').textContent=t&&t.outcome!=='waiting'?t.family:'—';$('workflow-info').textContent=t&&t.outcome!=='waiting'?t.workflow:'—';$('result-info').textContent=t?(view.item.status==='active'?'IN PROGRESS':view.item.status==='pending'?'NOT ARRIVED':t.outcome.toUpperCase()+(t.rework?' · fix/recheck':'')):'—';$('location').textContent=targetNode?targetNode.title:view.item?byId.get(visualId(view.item.node))?.title||view.item.node:'Intake gate';
 $('path').replaceChildren(...(t?t.path.filter((id,index)=>index===0?t.arrival<=s.time:t.segments[index-1]?.end<=s.time || view.item?.node===id).map(id=>{const e=document.createElement('span');e.textContent=m.nodes.find(n=>n.id===id)?.title||id;e.title=id;if(view.item&&view.item.phase==='contact'&&view.item.node===id)e.style.borderColor=palette.gold;return e;}):[]));
 const recent=s.events.slice(-12).reverse();$('log').replaceChildren(...recent.map(e=>{const li=document.createElement('li'),b=document.createElement('b');b.textContent=pad(e.id)+' ';li.append('00:'+String(e.time.toFixed(1)).padStart(4,'0')+'  ',b,(byId.get(e.node)?.title||e.node));return li;}));
 for(const el of $('ledger').children){const q=s.items[Number(el.dataset.id)-1];el.className=q.status+(Number(el.dataset.id)===selectedId?' selected':'');el.title='Task '+pad(q.id)+' · '+q.status;}
}
function draw(){const s=m.snapshot(time),v=focus(s);cam.x+=(target.x-cam.x)*.17;cam.y+=(target.y-cam.y)*.17;cam.z+=(target.z-cam.z)*.17;
const nodeVisits={...s.visits};for(const [original,slot] of layout.alias)nodeVisits[slot]=(nodeVisits[slot]||0)+(s.visits[original]||0);
const displayState={...s,visits:nodeVisits};
const litNodes=new Set([...v.highlighted.node].map(visualId));
ctx.clearRect(0,0,1200,760);ctx.fillStyle=palette.navy;ctx.fillRect(0,0,1200,760);ctx.save();ctx.translate(600,380);ctx.scale(cam.z,cam.z);ctx.translate(-cam.x,-cam.y);
// horizontal stage bands share the same navy/gold/mint visual vocabulary.
for(const [y,label] of [[75,'01  INTAKE'],[375,'02  ROUTE'],[605,'03  PICK A WORKFLOW'],[1030,'04  FOLLOW PAGES'],[1152,'05  CHECK / REPAIR'],[1320,'06  REVIEW / CLOSE']]){ctx.strokeStyle='#223d57';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(10,y);ctx.lineTo(1790,y);ctx.stroke();ctx.font='700 12px ui-monospace,Consolas,monospace';ctx.fillStyle=palette.muted;ctx.fillText(label,26,y+18);}
for(const e of layout.edges){const route=routes.get(`${e.from}>${e.to}`);if(route)line(route);}
for(const n of layout.nodes)nodeDraw(n,displayState,litNodes.has(n.id));
for(const item of s.items){const at=g.dot(m,layout,item,s.time,routes);if(!at)continue;const x=at.x,y=at.y,r=item.id===selectedId?10:6;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=palette.gold;ctx.shadowColor=palette.gold;ctx.shadowBlur=item.id===selectedId?20:9;ctx.fill();ctx.shadowBlur=0;if(item.id===selectedId){ctx.fillStyle=palette.ink;ctx.font='700 13px ui-monospace,monospace';ctx.textAlign='left';ctx.fillText('#'+pad(item.id),x+14,y-8);}}
ctx.restore();rounded(12,12,250,51,9,'#101f35','#47627b');ctx.fillStyle=palette.gold;ctx.font='700 13px ui-monospace,monospace';ctx.textAlign='left';ctx.fillText(v.item?'TASK #'+pad(v.item.id)+' · '+(v.item.status==='active'?'MOVING':v.item.status.toUpperCase()):'AWAITING TASKS',25,33);ctx.fillStyle=palette.muted;ctx.font='11px ui-monospace,monospace';ctx.fillText('Synthetic paths · no live decisions',25,49);
updateText(s,v);return s;}
function frame(stamp){if(last===null)last=stamp;const dt=Math.max(0,Math.min(.12,(stamp-last)/1000));last=stamp;if(playing){time=clamp(time+dt*Number(buttons.speed.value),0,m.duration);if(time===m.duration)playing=false;}draw();requestAnimationFrame(frame);}
function seek(value){time=m.snapshot(value).time;playing=false;last=null;focus(m.snapshot(time));if(autoFollow){cam.x=target.x;cam.y=target.y;cam.z=target.z;}draw();return m.snapshot(time);}
function zoom(dir){autoFollow=false;target.z=clamp(target.z*dir,.29,1.8);draw();}
function overview(){autoFollow=false;selectedNode=null;target.x=874;target.y=994;target.z=.40;cam.x=874;cam.y=994;cam.z=.40;draw();}
buttons.play.onclick=()=>{if(time>=m.duration)time=0;playing=!playing;last=null;draw();};buttons.replay.onclick=()=>{time=0;playing=true;last=null;draw();};buttons.speed.onchange=draw;buttons.scrub.oninput=()=>seek(Number(buttons.scrub.value));buttons.fit.onclick=overview;buttons.follow.onclick=()=>{autoFollow=!autoFollow;if(autoFollow)selectedNode=null;draw();};buttons.zoomIn.onclick=()=>zoom(1.3);buttons.zoomOut.onclick=()=>zoom(1/1.3);
for(let id=1;id<=100;id++){const el=document.createElement('button');el.type='button';el.textContent=pad(id);el.dataset.id=String(id);el.setAttribute('aria-label','Trace task '+pad(id));el.onclick=()=>{selectedId=id;selectedNode=null;autoFollow=true;draw();};$('ledger').append(el);}
let drag=null;canvas.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,cx:cam.x,cy:cam.y,moved:false};canvas.setPointerCapture(e.pointerId);};canvas.onpointermove=e=>{if(!drag)return;const rect=canvas.getBoundingClientRect(),dx=(e.clientX-drag.x)*1200/rect.width,dy=(e.clientY-drag.y)*760/rect.height;if(Math.abs(dx)+Math.abs(dy)>4){drag.moved=true;autoFollow=false;cam.x=target.x=drag.cx-dx/cam.z;cam.y=target.y=drag.cy-dy/cam.z;canvas.classList.add('dragging');draw();}};canvas.onpointerup=e=>{if(drag&&!drag.moved){const r=canvas.getBoundingClientRect(),x=((e.clientX-r.left)*1200/r.width-600)/cam.z+cam.x,y=((e.clientY-r.top)*760/r.height-380)/cam.z+cam.y;const n=[...layout.nodes].reverse().find(n=>Math.abs(n.x-x)<n.w/2&&Math.abs(n.y-y)<n.h/2);if(n){selectedNode=n.id;selectedId=null;autoFollow=false;draw();}}drag=null;canvas.classList.remove('dragging');};canvas.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.12:1/1.12);};
document.onkeydown=e=>{if(['INPUT','SELECT','BUTTON'].includes(document.activeElement.tagName))return;if(e.code==='Space'){e.preventDefault();buttons.play.click();}if(e.key.toLowerCase()==='r')buttons.replay.click();};
window.CTTTreeDemo={model:m,seek,state:()=>m.snapshot(time),camera:cam,overview,draw};draw();requestAnimationFrame(frame);
})();