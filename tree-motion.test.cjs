'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('./tree-model.js');
const geometry=require('./tree-geometry.js');
const byId=new Map(m.nodes.map(n=>[n.id,n]));
const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,`${a} != ${b}`);

test('every edge is a direct line between node boundaries, not a curved detour',()=>{
 for(const edge of m.edges){const a=byId.get(edge.from),b=byId.get(edge.to),g=geometry.edge(a,b);
  assert.ok(Number.isFinite(g.ax)&&Number.isFinite(g.by));
  assert.ok(g.length>0,`${edge.from}>${edge.to}`);
  assert.ok(Math.abs(g.ax-a.x)<=a.w/2+1e-7 && Math.abs(g.ay-a.y)<=a.h/2+1e-7);
  assert.ok(Math.abs(g.bx-b.x)<=b.w/2+1e-7 && Math.abs(g.by-b.y)<=b.h/2+1e-7);
  const p=geometry.point(g,.5);approx(p.x,(g.ax+g.bx)/2);approx(p.y,(g.ay+g.by)/2);
 }
});

test('gold particles sit exactly on the rendered line for each live branch',()=>{
 for(const t of [1,4,8,15,22,29,36]){
  const s=m.snapshot(t);
  for(const item of s.items.filter(x=>x.status==='active')){
   const g=geometry.edge(byId.get(item.from),byId.get(item.to));
   const dot=geometry.point(g,item.progress),start=geometry.point(g,0),end=geometry.point(g,1);
   approx((dot.x-start.x)*(end.y-start.y)-(dot.y-start.y)*(end.x-start.x),0);
   assert.ok(item.progress>=0 && item.progress<1);
  }
 }
});

test('only currently traversed edges light; neither past nor future route is pre-lit',()=>{
 for(const t of [1,8,20,30,38]){
  const s=m.snapshot(t),lights=geometry.lighting(m,s);
  assert.equal(lights.node.has('done'),false);
  const active=s.items.filter(x=>x.status==='active');
  const expected=new Set(active.map(i=>`${i.from}>${i.to}`));
  assert.deepEqual(new Set(lights.edge.keys()),expected);
  for(const item of active){const key=`${item.from}>${item.to}`;
   assert.ok((lights.edge.get(key)||0)>=item.progress-1e-9);
  }
 }
});

test('later half keeps distinct live branches until the final drain',()=>{
 for(const t of [m.duration*.55,m.duration*.68,m.duration*.78]){
  const s=m.snapshot(t);
  assert.ok(s.pending>0,`no incoming task at ${t}`);
  assert.ok(s.active>=5,`only ${s.active} active at ${t}`);
  const branches=new Set(s.items.filter(x=>x.status==='active').map(x=>`${x.from}>${x.to}`));
  assert.ok(branches.size>=4,`${branches.size} branches at ${t}`);
 }
 const end=m.snapshot(m.duration);
 assert.deepEqual([end.submitted,end.done,end.waiting,end.active,end.pending],[100,90,10,0,0]);
});

test('rendered workflow choices share one readable slot per family, not overlapping leaf cards',()=>{
 const layout=geometry.layout(m);
 assert.equal(layout.nodes.filter(n=>n.kind==='workflow-slot').length,m.catalog.length);
 assert.equal(layout.nodes.some(n=>n.id.startsWith('workflow:')),false);
 for(const f of m.catalog){
  const ids=f.choices.map(w=>'workflow:'+w.id);
  const targets=new Set(ids.map(id=>layout.alias.get(id)));
  assert.deepEqual([...targets],['slot:'+f.id]);
  assert.ok(layout.edges.some(e=>e.from==='family:'+f.id&&e.to==='slot:'+f.id));
 }
});

test('every displayed connector is routable and keeps particles on its own route',()=>{
 const l=geometry.layout(m),by=new Map(l.nodes.map(n=>[n.id,n]));
 for(const e of l.edges){const a=by.get(e.from),b=by.get(e.to),r=geometry.route(a,b,l.nodes);
  assert.ok(r.length>0,`${e.from}>${e.to}`);
  assert.ok(Number.isFinite(r.length),`${e.from}>${e.to}`);
  for(const u of [0,.25,.5,.75,1]){const p=geometry.point(r,u);assert.ok(Number.isFinite(p.x)&&Number.isFinite(p.y));}
 }
});

test('routed segments avoid every unrelated visible card with clearance',()=>{
 const l=geometry.layout(m),by=new Map(l.nodes.map(n=>[n.id,n]));
 for(const e of l.edges){const a=by.get(e.from),b=by.get(e.to),r=geometry.route(a,b,l.nodes);
  for(const n of l.nodes){if(n===a||n===b)continue;
   for(let i=1;i<r.points.length;i++)for(let j=1;j<20;j++){const p=r.points[i-1],q=r.points[i],u=j/20,x=p.x+(q.x-p.x)*u,y=p.y+(q.y-p.y)*u;
    assert.ok(!(Math.abs(x-n.x)<n.w/2-2&&Math.abs(y-n.y)<n.h/2-2),`${e.from}>${e.to} crosses ${n.id}`);
   }
  }
 }
});

test('family workflows fan into a join node below their slots before pages',()=>{
 const l=geometry.layout(m),by=new Map(l.nodes.map(n=>[n.id,n]));
 assert.ok(by.has('join'));
 for(const f of m.catalog){
  assert.ok(l.edges.some(e=>e.from==='slot:'+f.id&&e.to==='join'));
  assert.equal(l.edges.some(e=>e.from==='slot:'+f.id&&e.to==='pages'),false);
 }
 assert.ok(l.edges.some(e=>e.from==='join'&&e.to==='pages'));
 for(const t of m.tasks.filter(t=>t.outcome==='done')){
  const i=t.path.indexOf('workflow:'+t.workflow);
  assert.deepEqual(t.path.slice(i+1,i+3),['join','pages']);
 }
});

test('family-to-workflow-slot connectors do not pass through unrelated card interiors',()=>{
 const l=geometry.layout(m),by=new Map(l.nodes.map(n=>[n.id,n]));
 for(const f of m.catalog){
  const a=by.get('family:'+f.id),b=by.get('slot:'+f.id),r=geometry.edge(a,b);
  for(const n of l.nodes){if(n===a||n===b)continue;
   for(let j=1;j<25;j++){const p=geometry.point(r,j/25);
    assert.ok(!(Math.abs(p.x-n.x)<n.w/2-4&&Math.abs(p.y-n.y)<n.h/2-4),`${a.id}>${b.id} crosses ${n.id}`);
   }
  }
 }
});

test('selected task cannot illuminate future nodes and all live branches light independently',()=>{
 const s=m.snapshot(m.duration*.7),lights=geometry.lighting(m,s,99),baseline=geometry.lighting(m,s);
 const active=s.items.filter(x=>x.status==='active');
 for(const i of active)assert.ok(lights.edge.has(`${i.from}>${i.to}`));
 assert.deepEqual([...lights.node].sort(),[...baseline.node].sort());
 assert.deepEqual([...lights.edge].sort(),[...baseline.edge].sort());
 const next='workflow:json-data-task';
 if(m.tasks[99].arrival>s.time && !s.events.some(e=>e.node===next))assert.equal(lights.node.has(next),false);
});
