/* Illustrative timeline only. No model calls, telemetry or benchmark data. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.CTTModel=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
 'use strict';
 const duration=28;
 function makeTasks(){return Array.from({length:100},(_,i)=>{
  const id=i+1,arrival=.75+i*.21,waits=id%10===0,rework=id%7===0;
  const plan=[['inbox',.28],['choose',.42],['work',.8+(id%3)*.12],['check',.48]];
  if(rework)plan.push(['fix',.5],['recheck',.42]);
  plan.push(['review',.4]);let t=arrival;
  const segments=plan.map(([stage,length])=>{const segment={stage,start:t,end:t+length};t+=length;return segment;});
  return {id,arrival,waits,rework,segments,finish:t};
 });}
 const tasks=makeTasks();
 function snapshot(value){let time=typeof value==='number'&&Number.isFinite(value)?Math.min(duration,Math.max(0,value)):0;
  const items=tasks.map(t=>{
   if(time<t.arrival)return {id:t.id,stage:'pending',progress:0};
   const segment=t.segments.find(s=>time>=s.start&&time<s.end);
   return {id:t.id,stage:segment?segment.stage:t.waits?'waiting':'done',progress:segment?(time-segment.start)/(segment.end-segment.start):1};
  });
  const count=stage=>items.filter(t=>t.stage===stage).length;
  const pending=count('pending'),done=count('done'),waiting=count('waiting'),active=100-pending-done-waiting;
  return {time,items,pending,done,waiting,active,submitted:100-pending,counts:Object.fromEntries(['inbox','choose','work','check','fix','recheck','review','done','waiting'].map(stage=>[stage,count(stage)]))};
 }
 return {duration,tasks,makeTasks,snapshot};
});
