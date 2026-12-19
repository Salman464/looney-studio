let workflowId='',workflowStep=''
const flowLabels={
 reference:['Reference','eye','Inspect the reference and extract pacing and dialogue.'],
 plan:['Story & scenes','Stories','Write the story, shot list and scene designs.'],
 voice:['Narration','Activity','Synthesize each spoken line and calculate shot timing.'],
 render:['Rendering','film','Draw and encode each frame at the target resolution.'],
 encode:['Final mix','Analytics','Finish encoding and combine picture and sound.'],
 check:['Quality check','check','Check the export and save it for review.']
}
function flowTime(s){
 s=Math.max(0,Math.round(s))
 return s>=3600?Math.floor(s/3600)+'h '+Math.floor(s%3600/60)+'m':s>=60?Math.floor(s/60)+'m'+(s%60?' '+s%60+'s':''):s+'s'
}
function flowRange(a,b){return flowTime(a)+'–'+flowTime(b)}
function flowModel(j){
 const r=j.trace||S.workflows?.[j.id]||{}, marks=r.marks||{}, m=j.meter||S.generation?.[j.id]||r.meter
 const known=!!r.seconds,seconds=r.seconds||S.direction?.seconds||20,k=seconds/30
 const three=known?r.renderer==='blender':j.result?.includes('3D')||S.direction?.renderer==='blender'
 const scale=Math.max(.65,k), ranges={reference:[10,120],plan:r.reused?[0,1]:three?[300*scale,720*scale]:[240*scale,480*scale],voice:[5*scale,15*scale],render:three?[5400*k,10800*k]:[60*k,180*k],encode:[5*scale,15*scale],check:[5*scale,15*scale]}
 const ids=[...(r.reference?['reference']:[]),'plan','voice','render','encode','check']
 const queued=j.preview||j.status==='Queued',ended=j.status==='Done',failed=j.status==='Failed'
 let current=ids.filter(id=>marks[id]).pop()
 if(!current&&!queued&&!ended&&!failed){
  current=m?(m.done===m.total?'encode':'render'):j.daily?'voice':/Checking/.test(j.result)?'check':/Preparing|Rendering/.test(j.result)?'render':'plan'
 }
 const now=r.ended||Date.now()/1000
 let low=0,high=0
 const stages=ids.map((id,i)=>{
  const start=marks[id],next=ids.slice(i+1).map(key=>marks[key]).find(Boolean)
  const state=ended?'done':queued?'waiting':id===current?(failed?'failed':'active'):i<ids.indexOf(current)?'done':'waiting'
  const elapsed=start?Math.max(0,(next||now)-start):null
  const [a,b]=ranges[id]
  let detail='',ratio=null
  if(id==='render'&&m?.total){detail=m.done.toLocaleString()+' / '+m.total.toLocaleString()+' frames';ratio=m.done/m.total}
  if(id==='voice'&&r.lines){detail=r.lines.join(' / ')+' lines';ratio=r.lines[0]/r.lines[1]}
  if(id==='voice'&&r.revision){detail='Revising story for natural timing · '+r.revision+'/2';ratio=null}
  if(id==='plan'&&r.files!=null){detail=r.reused?'Saved plan':r.files+' / 3 files written'}
  let eta=flowRange(a,b),minLeft=a,maxLeft=b
  if(state==='active'){
   const measured=id==='render'&&m?.done>=3&&Number.isFinite(m.eta)
   const l=measured?m.eta:Math.max(0,a-(elapsed||0)),h=measured?m.eta:Math.max(0,b-(elapsed||0))
   low+=l;high+=h;minLeft=l;maxLeft=h
   eta=measured?(h?'~'+flowTime(h)+' left':'Finishing frames'):!h?'Past estimate':(l?flowRange(l,h):'Up to '+flowTime(h))+' left'
  }else if(state==='waiting'){low+=a;high+=b}
  else eta=elapsed==null?(state==='done'?'Complete':'Stopped'):flowTime(elapsed)+' elapsed'
  return {id,state,low:minLeft,high:maxLeft,elapsed,eta,detail,ratio,estimate:flowRange(a,b),start,next,name:flowLabels[id][0],icon:flowLabels[id][1],description:flowLabels[id][2]}
 })
 const live=stages.find(s=>s.state==='active')
 const summary=j.preview?'Estimated '+flowRange(low,high):ended?'In review':failed?(j.result==='Cancelled'?'Cancelled':'Failed'):queued?'Queued · '+flowRange(low,high)+' after start':live?.eta==='Past estimate'?'Updating estimate':high?'~'+(low===high?flowTime(high):flowRange(low,high))+' left':'Finishing'
 return {stages,live,summary,format:(three?'3D Blender':'2D illustration')+' · '+seconds+'s'+(known?'':' · estimated settings')}
}
function flowAction(j){
 return !j.daily&&['Queued','Running'].includes(j.status)?B('Cancel','cancelCreate:'+j.id):j.status==='Failed'?B('Retry','retryCreation:'+j.id,'','refresh'):j.story?B('Watch video','play:'+j.story,'','play'):''
}
function flowBadge(s){
 return '<span class="wf-symbol">'+icon(s.state==='done'?'check':s.state==='failed'?'x':s.icon)+'</span>'
}
function flowInfo(s){
 return '<small>'+esc(s.eta)+'</small>'+(s.detail?'<small>'+esc(s.detail)+'</small>':'')+(s.state==='active'&&s.ratio!=null?'<span class="wf-track"><i style="width:'+100*s.ratio+'%"></i></span>':'')
}
function renderMeter(j){
 if(!j.daily&&!S.workflows?.[j.id]&&!S.generation?.[j.id]&&!/writing|rendering|preparing|checking|queued/i.test(j.result))return '<div class="spread"><b>'+esc(j.result)+'</b>'+flowAction(j)+'</div>'
 const f=flowModel(j)
 return '<div class="wf"><div class="spread"><div><strong>'+esc(j.daily?j.result:f.live?.name||j.status)+'</strong><p>'+esc(f.format)+' · '+esc(f.summary)+'</p></div><div class="row">'+B('View workflow','workflow:'+j.id,'','Workflow')+flowAction(j)+'</div></div><div class="wf-strip">'+f.stages.map(s=>'<button class="wf-stage '+s.state+'" data-a="workflow:'+j.id+'" data-node="'+s.id+'">'+flowBadge(s)+'<span><b>'+s.name+'</b>'+(s.state==='active'?'<small>Running'+(s.elapsed!=null?' · '+flowTime(s.elapsed):'')+'</small>':'')+flowInfo(s)+'</span></button>').join('')+'</div></div>'
}
function workflowPage(){
 const jobs=[...(S.dailyRenders||[]),...S.jobs.filter(j=>j.tool==='create_video'&&(S.workflows?.[j.id]||['Running','Queued'].includes(j.status)))]
 const preview={id:'preview',preview:true,status:'Preview',trace:{seconds:S.direction.seconds,renderer:S.direction.renderer,marks:{}}}
 const j=jobs.find(j=>j.id===workflowId)||jobs.find(j=>j.status==='Running')||jobs[0]||preview
 const f=flowModel(j),selected=f.stages.find(s=>s.id===workflowStep)||f.live||f.stages.find(s=>s.state==='failed')||f.stages[j.status==='Done'?f.stages.length-1:0]
 const clock=t=>new Date(t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'})
 const finish=f.live&&f.summary.startsWith('~')?f.stages.reduce((range,s)=>{
  if(!['waiting','active'].includes(s.state))return range
  return [range[0]+s.low,range[1]+s.high]
 },[0,0]):null
 const finishClock=t=>new Date(Date.now()+t*1000).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'})
 const label=item=>item.daily?item.result:item.created.slice(0,16).replace('T',' ')+' · '+(item.story?story(item.story)?.title||'Video':S.workflows?.[item.id]?.regeneratedFrom?'Regenerate · '+(story(S.workflows[item.id].regeneratedFrom)?.title||'Short'):flowModel(item).format)+' · '+item.status
 return `<section class="wf wf-page">
 <div class="spread wf-toolbar">${j.preview?'<b>Preview · Daily Short</b>'+B('Create video','go:Create','primary','plus'):`<select aria-label="Production run" id="wf-picker">${jobs.map(item=>'<option value="'+esc(item.id)+'" '+(j===item?'selected':'')+'>'+esc(label(item))+'</option>').join('')}</select>${flowAction(j)}`}</div>
 <div class="wf-board">
 <div class="spread"><div><small>PRODUCTION FLOW</small><h2>${esc(f.format)}</h2>${finish?`<p>Estimated finish · ${finishClock(finish[0])}${finishClock(finish[0])===finishClock(finish[1])?'':' – '+finishClock(finish[1])}</p>`:''}</div><div class="wf-eta">${icon('clock')} ${esc(f.summary)}</div></div>
 <div class="wf-graph">${f.stages.map((s,i)=>`<button class="wf-node ${s.state}" aria-pressed="${s===selected}" data-a="workflow:${j.id}" data-node="${s.id}"><span class="wf-top">${flowBadge(s)}<small>${s.state==='active'?'Running':s.state==='done'?'Done':s.state==='failed'?'Stopped':'Waiting'}</small></span><b>${s.name}</b>${flowInfo(s)}</button>`).join('')}</div>
 <div class="spread"><small>Select a node for timing and details.</small>${workflowStep&&f.live?B('Follow active stage','workflow:'+j.id,'link','Activity'):''}</div></div>
 <div class="wf-detail"><div><small>STAGE ${f.stages.indexOf(selected)+1} OF ${f.stages.length}</small><h2>${selected.name}</h2><p>${selected.description}</p><p>${esc(selected.detail)} ${selected.ratio!=null?Math.floor(selected.ratio*100)+'%':''}</p></div>
 <div><small>Estimated duration</small><b>${selected.estimate}</b></div>
 <div><small>Started</small><b>${selected.start?clock(selected.start):'—'}</b></div>
 <div><small>Elapsed</small><b>${selected.elapsed==null?'—':flowTime(selected.elapsed)}</b></div></div>
 ${j.status==='Failed'?'<p class="error">'+esc(j.result)+'</p>':''}
 <small>Time ranges are estimates. Rendering time updates from measured frame speed. Planning file counts indicate drafts, not completion.</small></section>`
}
document.addEventListener('change',e=>{if(e.target.id==='wf-picker'){workflowId=e.target.value;workflowStep='';render()}})

