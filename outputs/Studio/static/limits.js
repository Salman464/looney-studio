let usageState=null,usageRequest=0
const stampText=ts=>new Date(ts*1000).toLocaleString('en-US',{timeZone:S.zone,month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})
const usageLink=(link,label)=>'<a class="usage-link" target="_blank" rel="noopener noreferrer" href="'+link+'">'+label+' ↗</a>'
function quotaMeter(label,value,cap,reset,options={}){
 const expired=reset&&reset<=Date.now()/1000,r=Math.min(100,value/cap*100),left=Math.max(0,cap-value)
 const color=expired?'#aab4bb':r>=95?'#cc5341':r>=80?'#d68b27':'#10976d'
 const amount=options.percent?num(value)+'% used':num(value)+' / '+num(cap)+' '+esc(options.unit||'')
 return '<div class="quota"><div class="spread"><b>'+esc(label)+'</b><span>'+amount+'</span></div><div class="usage-track" role="meter" aria-label="'+esc(label)+'" aria-valuemin="0" aria-valuemax="100" aria-valuenow="'+Math.round(r)+'"><div style="width:'+r+'%;background:'+color+'"></div></div><div class="spread"><small>'+(expired?'Reading expired':options.note||num(+left.toFixed(2))+(options.percent?'%':'')+' left')+'</small><small>'+(reset?(expired?'Ended ':'Resets ')+stampText(reset):'')+'</small></div></div>'
}
function usageHead(iconName,label,source,shade){
 return '<div class="spread"><div class="row"><span class="sq '+shade+'">'+(iconName==='youtube'?ytLogo:icon(iconName))+'</span><h2>'+esc(label)+'</h2></div><span class="source">'+esc(source)+'</span></div>'
}
function manualCard(v){
 return '<div class="usage-card card">'+usageHead('file',v.name,'Manual','lblue')+quotaMeter(v.unit==='%'?'Usage':v.unit,v.used,v.cap,v.reset,{percent:v.unit==='%'&&v.cap===100})+'<div class="spread"><small>Recorded '+stampText(v.stamp)+'</small>'+B('Edit','limitEdit:'+v.id,'link')+'</div></div>'
}
function limitsBody(){
 const {codex:c,claude:a,yt:y,disk,tools,workers,entries}=usageState
 let cCard=usageHead('Activity','Codex'+(c.plan?' · '+c.plan:''),c.failed?'Last check failed':c.stamp?'Provider':'Checking','lgreen')
 const windows=c.windows||[]
 for(const w of windows){
  let m=w.minutes,n=m===10080?'Weekly limit':m===300?'5-hour limit':m&&m%60===0?m/60+'-hour limit':m?m+'-minute limit':'Current limit'
  cCard+=quotaMeter((w.label?w.label+' · ':'')+n,w.used,100,w.reset,{percent:true})
 }
 if(c.allowed===false)cCard+='<p class="error">Codex reported that included usage is currently blocked.</p>'
 if(c.failed)cCard+='<p class="muted">Could not refresh through Codex CLI. Check your sign-in or try again.</p>'
 if(!windows.length&&!c.failed)cCard+='<p class="muted">Requesting usage windows…</p>'
 cCard+='<div class="spread"><small>'+(c.stamp?'Checked '+stampText(c.stamp):'No reading yet')+'</small>'+usageLink('https://chatgpt.com/codex/settings/usage','Codex usage')+'</div>'
 const claude=usageHead('Stories','Claude'+(a.plan?' · '+a.plan:''),a.failed?'Check failed':a.connected?'Signed in':a.stamp?'Signed out':'Checking','llilac')+
 '<div><b>Session and weekly limits</b><p class="muted">Claude Code reports account status only. Open Usage and record each percentage and reset time below.</p></div><div class="spread">'+usageLink('https://claude.ai/settings/usage','Claude usage')+B('Record usage','limitClaude','','plus')+'</div><small>'+(a.stamp?'Account checked '+stampText(a.stamp):'Checking Claude Code…')+' · Studio uses Ollama for drafts.</small>'
 const totals=y.counts
 const limits=[['upload','Video uploads',totals['videos.insert']||0,100],['read','Other API units',(totals['channels.list']||0)+(totals['videos.list']||0),10000],['search','API searches',totals['search.list']||0,100]]
 const cloud=usageHead('youtube','YouTube Data API',y.connected?'Channel connected':'Channel disconnected','lred')+
 '<p class="muted">Calls made by Studio today, including failed attempts. Google Cloud shows the full project’s usage. The daily reset is midnight Pacific.</p>'+
 limits.map(([k,label,n,cap])=>quotaMeter(label,n,y.limits[k]||cap,y.reset,{note:y.limits[k]?'Custom quota · Studio count':'Default quota · Studio count'})).join('')+
 '<div class="spread">'+usageLink('https://console.cloud.google.com/apis/api/youtube.googleapis.com/quotas','Google Cloud quotas')+B('Edit quotas','limitYT','link')+'</div><small>Tracking since '+stampText(y.since)+' · '+usageLink('https://developers.google.com/youtube/v3/determine_quota_cost','Quota guide')+'</small>'
 const diskUsed=100*(1-disk.free/disk.total),gb=n=>(n/1073741824).toFixed(1)+' GB'
 const rows=[['Ollama','draft_story','drafts','story'],['Kokoro','narrate','voice previews','story'],['Blender','rebuild_ant','model rebuilds','film'],['FFmpeg','render_episode','render jobs','film']]
 const local=usageHead('Connections','Production tools','Studio activity','lblue')+'<p class="muted">Completed dashboard jobs today. Scheduled production runs separately. Local tools have no subscription meter.</p><div>'+rows.map(([n,k,v,m])=>'<div class="spread usage-row"><b>'+n+'</b><small>'+num(tools[k]||0)+' '+v+' · '+(workers[m]?'Remote':'Local')+'</small></div>').join('')+'</div>'+quotaMeter('Studio drive',Math.round(diskUsed*10)/10,100,null,{percent:true,note:gb(disk.free)+' free of '+gb(disk.total)})
 const alerts=windows.filter(w=>w.used>=80&&(!w.reset||w.reset>Date.now()/1000))
 const summary=alerts.length?'<div class="limit-alert">'+icon('clock')+'<span>Codex has used '+num(Math.max(...alerts.map(w=>w.used)))+'% of a usage window'+(c.failed?' at the last successful check':'')+'. You can draft locally with Ollama while you wait for the reset.</span></div>':''
 return summary+'<div class="limit-grid"><section class="card usage-card">'+cCard+'</section><section class="card usage-card">'+claude+'</section><section class="card usage-card">'+cloud+'</section><section class="card usage-card">'+local+'</section></div><div class="spread limit-heading"><h2>Manual readings</h2>'+B('Add limit','limitEdit','','plus')+'</div><div class="limit-grid">'+entries.map(manualCard).join('')+'</div>'+(entries.length?'':'<p class="muted">Track another subscription, monthly credits or account-specific caps here.</p>')
}
async function loadLimits(force=false){
 const n=++usageRequest
 function paint(){if(n===usageRequest&&page==='Limits'&&$('#limits'))$('#limits').innerHTML=limitsBody()}
 try{
  const res=await fetch('/limits');const data=await res.json()
  if(n!==usageRequest)return
  usageState=data;paint()
  await Promise.all(['codex','claude'].map(async k=>{
   try{
    const reply=await fetch('/limits?service='+k+(force?'&force=1':''))
    if(!reply.ok)throw Error()
    data[k]=await reply.json()
   }catch{data[k].failed=true}
   paint()
  }))
 }catch{if(n===usageRequest&&$('#limits'))$('#limits').textContent='Could not load usage. Refresh to retry.'}
 finally{if(n===usageRequest&&$('#limitsReload')){$('#limitsReload').disabled=false;$('#limitsReload').innerHTML=icon('refresh')+'Refresh'}}
}
function limitsForm(id,claude=false,yt=false){
 const v=usageState.entries.find(r=>r.id===id)||{name:claude?'Claude · 5-hour limit':'',unit:claude?'%':'credits',cap:claude?100:''}
 const entry='<input type="hidden" name="id" value="'+(v.id||'')+'"><label>Service and window<input name="name" required maxlength="55" value="'+esc(v.name)+'" placeholder="Claude · Weekly"></label><div class="two"><label>Used<input type="number" min="0" step="any" name="used" value="'+(v.used??'')+'" required></label><label>Limit<input name="cap" type="number" min="0.0001" step="any" required value="'+v.cap+'"></label></div><label>Unit<input name="unit" required maxlength="18" value="'+esc(v.unit)+'"></label><label>Reset time (optional, browser time)<input type="datetime-local" name="reset" value="'+(v.reset?new Date((v.reset-new Date(v.reset*1000).getTimezoneOffset()*60)*1000).toISOString().slice(0,16):'')+'"></label><small>For percentages, enter 100 as the limit. Readings are marked expired after the reset.</small>'
 const caps='<input type="hidden" name="youtube" value="yes"><p class="muted">Use the daily limits in Google Cloud. Leave fields empty to restore Google’s defaults.</p>'+[['upload','Video uploads',100],['read','Other API units',10000],['search','Search calls',100]].map(([k,title,n])=>'<label>'+title+'<input type="number" name="'+k+'" min="1" placeholder="'+n+'" value="'+(usageState.yt.limits[k]||'')+'"></label>').join('')
 show(yt?'YouTube daily quotas':'Manual reading','<form class="stack" id="limitForm">'+(yt?caps:entry)+'<div class="spread"><button class="primary">Save</button>'+(v.id?B('Remove reading','limitRemove:'+v.id,'link'):'')+'</div></form>')
}
async function saveLimit(x){
 const r=await fetch('/limits',{method:'POST',headers:{'X-Colony':'1','Content-Type':'application/json'},body:JSON.stringify(x)})
 if(!r.ok)throw Error((await r.json()).error)
 modal.close();render();toast('Limits updated')
}
setInterval(()=>{if(page==='Limits'&&!modal.open&&!document.hidden)loadLimits()},120000)
