/* Illustrative timeline only. No model calls, telemetry or benchmark data. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.CTTModel=api;})(typeof globalThis!=='undefined'?globalThis:this,function(){
 'use strict';
 /* Five phases in the order the current creative-asset workflow runs them:
      contract  freeze the bar (mandatory criteria + a measurable proxy each)
      design    one signature choice a viewer can point at in the render
      build     runnable baseline first, then measured checks
      review    a separate reviewer given only brief + criteria + handle
      delivery  evidence table, including what stayed unverified
    check/fix/recheck is the measured loop inside build; hold is a task that
    cannot close because approval or evidence is genuinely missing. */
 const stages=['contract','design','build','check','fix','recheck','review','hold','delivery'];
 const duration=28;
 function makeTasks(){return Array.from({length:100},(_,i)=>{
  const id=i+1;
  const waits=id%10===0;                 // 10 tasks never close: missing approval/evidence
  const selfAssessed=waits&&id%20===10;  // half of those never reached a reviewer
  const rework=id%7===0;                 // 14 tasks fail a measured check once
  const plan=[['contract',.22+((id%3)*.04)],['design',.20],['build',.46+(id%3)*.10]];
  plan.push(['check',.34]);
  if(rework)plan.push(['fix',.30],['recheck',.26]);
  if(!selfAssessed)plan.push(['review',.34]);
  plan.push(waits?['hold',.26]:['delivery',.30]);
  let t=.75+(i*.21);const arrival=t;
  const segments=plan.map(([stage,length])=>{const segment={stage,start:t,end:t+length};t+=length;return segment;});
  return {id,arrival,waits,selfAssessed,rework,segments,finish:t,reviewed:!selfAssessed};
 });}
 const tasks=makeTasks();
 function snapshot(value){let time=typeof value==='number'&&Number.isFinite(value)?Math.min(duration,Math.max(0,value)):0;
  const items=tasks.map(t=>{
   if(time<t.arrival)return {id:t.id,stage:'pending',progress:0,reviewed:t.reviewed,waits:t.waits};
   const segment=t.segments.find(s=>time>=s.start&&time<s.end);
   const stage=segment?segment.stage:(t.waits?'waiting':'done');
   return {id:t.id,stage,progress:segment?(time-segment.start)/(segment.end-segment.start):1,
           reviewed:t.reviewed,waits:t.waits};
  });
  const count=stage=>items.filter(t=>t.stage===stage).length;
  const pending=count('pending'),done=count('done'),waiting=count('waiting'),active=100-pending-done-waiting;
  /* Only work that actually sat in front of a reviewer counts as reviewed. */
  const unreviewed=items.filter(t=>t.stage!=='pending'&&t.stage!=='done'&&!t.reviewed).length;
  return {time,items,pending,done,waiting,active,unreviewed,submitted:100-pending,
          counts:Object.fromEntries([...stages,'pending','waiting','done'].map(stage=>[stage,count(stage)]))};
 }
 return {duration,tasks,makeTasks,snapshot,stages};
});
