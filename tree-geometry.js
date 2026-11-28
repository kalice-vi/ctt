(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.CTTGeometry=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
'use strict';
function edge(a,b){
 const dx=b.x-a.x,dy=b.y-a.y,length=Math.hypot(dx,dy);
 if(!length)throw new Error(`Coincident nodes: ${a.id} and ${b.id}`);
 // Intersect the centre-to-centre segment with each card's rectangular boundary.
 const exit=Math.min((a.w/2)/(Math.abs(dx)||Infinity),(a.h/2)/(Math.abs(dy)||Infinity));
 const entry=Math.min((b.w/2)/(Math.abs(dx)||Infinity),(b.h/2)/(Math.abs(dy)||Infinity));
 const ax=a.x+dx*exit,ay=a.y+dy*exit,bx=b.x-dx*entry,by=b.y-dy*entry;
 return {ax,ay,bx,by,length:Math.hypot(bx-ax,by-ay)};
}
function point(g,t){const u=Math.max(0,Math.min(1,t));if(!g.points)return {x:g.ax+(g.bx-g.ax)*u,y:g.ay+(g.by-g.ay)*u};let distance=g.length*u;for(let i=1;i<g.points.length;i++){const a=g.points[i-1],b=g.points[i],len=Math.hypot(b.x-a.x,b.y-a.y);if(distance<=len||i===g.points.length-1){const v=len?Math.min(1,distance/len):0;return {x:a.x+(b.x-a.x)*v,y:a.y+(b.y-a.y)*v};}distance-=len;}}
function dot(model,layout,item,time,routes){
 if(item.phase!=='moving'&&item.phase!=='contact')return null;
 const visualId=id=>layout.alias.get(id)||id;
 const task=model.tasks[item.id-1];
 const routeFor=seg=>routes.get(`${visualId(seg.from)}>${visualId(seg.to)}`);
 if(item.phase==='moving'){
  const route=routes.get(`${visualId(item.from)}>${visualId(item.to)}`);
  return route?point(route,item.progress):null;
 }
 const segmentIndex=task.segments.findIndex(seg=>time<seg.start);
 const incoming=segmentIndex===-1?task.segments.at(-1):task.segments[segmentIndex-1];
 const outgoing=segmentIndex===-1?null:task.segments[segmentIndex];
 const startRoute=incoming&&routeFor(incoming),endRoute=outgoing&&routeFor(outgoing);
 const start=startRoute?point(startRoute,1):endRoute&&point(endRoute,0);
 const end=endRoute?point(endRoute,0):start;
 if(!start||!end)return null;
 const contactStart=incoming?incoming.end:task.arrival;
 const progress=Math.max(0,Math.min(1,(time-contactStart)/model.contactSeconds));
 return {x:start.x+(end.x-start.x)*progress,y:start.y+(end.y-start.y)*progress};
}
function lighting(model,snapshot){
 const node=new Set();
 for(const item of snapshot.items)if(item.phase==='contact')node.add(item.node);
 return {node,edge:new Map()};
}
function route(a,b,nodes){
 const dx=b.x-a.x,dy=b.y-a.y,side=Math.abs(dx)>=Math.abs(dy)?'x':'y',sign=Math.sign(side==='x'?dx:dy)||1;
 const start=side==='x'?{x:a.x+sign*a.w/2,y:a.y}:{x:a.x,y:a.y+sign*a.h/2};
 const end=side==='x'?{x:b.x-sign*b.w/2,y:b.y}:{x:b.x,y:b.y-sign*b.h/2};
 const obstacles=nodes.filter(n=>n!==a&&n!==b);
 const clear=(p,q)=>!obstacles.some(n=>segmentHits(p,q,n,5));
 if(clear(start,end))return polyline([start,end]);
 const candidates=[start,end];
 for(const n of obstacles){
  const x=n.x+n.w/2+14,X=n.x-n.w/2-14,y=n.y+n.h/2+14,Y=n.y-n.h/2-14;
  candidates.push({x,y},{x,y:Y},{x:X,y},{x:X,y:Y});
 }
 const adjacency=candidates.map(()=>[]);
 for(let i=0;i<candidates.length;i++)for(let j=i+1;j<candidates.length;j++){
  if(!clear(candidates[i],candidates[j]))continue;
  const distance=Math.hypot(candidates[j].x-candidates[i].x,candidates[j].y-candidates[i].y);
  adjacency[i].push([j,distance]);adjacency[j].push([i,distance]);
 }
 const dist=[...candidates].map(()=>Infinity),prev=new Map();dist[0]=0;
 const open=[[0,0]];
 while(open.length){open.sort((u,v)=>u[0]-v[0]);const [cost,i]=open.shift();if(cost!==dist[i])continue;if(i===1)break;
  for(const [j,w] of adjacency[i]){const next=cost+w;if(next<dist[j]){dist[j]=next;prev.set(j,i);open.push([next,j]);}}
 }
 if(!Number.isFinite(dist[1]))throw new Error(`No clear connector: ${a.id}>${b.id}`);
 const points=[];for(let i=1;i!==undefined;){points.push(candidates[i]);if(i===0)break;i=prev.get(i);}return polyline(points.reverse());
}
function segmentHits(p,q,n,pad){const left=n.x-n.w/2-pad,right=n.x+n.w/2+pad,top=n.y-n.h/2-pad,bottom=n.y+n.h/2+pad;
 let lo=0,hi=1;for(const [u,v,min,max] of [[p.x,q.x,left,right],[p.y,q.y,top,bottom]]){
  const d=v-u;if(!d){if(u<=min||u>=max)return false;continue;}
  const a=(min-u)/d,b=(max-u)/d;lo=Math.max(lo,Math.min(a,b));hi=Math.min(hi,Math.max(a,b));if(lo>=hi)return false;
 }return true;
}
function polyline(points){const kept=[];for(const p of points){if(!kept.length||kept.at(-1).x!==p.x||kept.at(-1).y!==p.y)kept.push(p);}
 const simple=[];for(const p of kept){simple.push(p);while(simple.length>=3){const [a,b,c]=simple.slice(-3);if((b.x-a.x)*(c.y-b.y)===(b.y-a.y)*(c.x-b.x))simple.splice(-2,1);else break;}}
 const length=simple.slice(1).reduce((sum,p,i)=>sum+Math.hypot(p.x-simple[i].x,p.y-simple[i].y),0);
 return {ax:simple[0].x,ay:simple[0].y,bx:simple.at(-1).x,by:simple.at(-1).y,points:simple,length};
}

function layout(model){
 const alias=new Map(),nodes=model.nodes.filter(n=>!n.id.startsWith('workflow:')).map(n=>({...n}));
 model.catalog.forEach((f,i)=>{const x=90+i*180;nodes.push({id:'slot:'+f.id,title:'WORKFLOW',sub:`${f.choices.length} options · click to inspect`,x,y:810,w:166,h:58,kind:'workflow-slot'});
  f.choices.forEach(w=>alias.set('workflow:'+w.id,'slot:'+f.id));
 });
 const edges=new Map();for(const e of model.edges){const from=alias.get(e.from)||e.from,to=alias.get(e.to)||e.to,key=`${from}>${to}`;
  if(!edges.has(key))edges.set(key,{from,to,keys:[]});edges.get(key).keys.push(`${e.from}>${e.to}`);
 }
 return {nodes,edges:[...edges.values()],alias};
}
return {edge,point,dot,lighting,layout,route};
});
