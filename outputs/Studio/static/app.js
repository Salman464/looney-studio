const paths={
 Overview:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
 Stories:'M4 5h16v15H4z M7 2h10 M10 10l5 3-5 3z',
 Calendar:'M3 5h18v16H3z M7 3v4m10-4v4M3 10h18M8 14h1m5 0h1M8 17h1',
 Analytics:'M4 20V10m6 10V4m6 16v-8m5 8H2',
 Connections:'M8 7V3m8 4V3M5 8h14v3a7 7 0 0 1-14 0zM12 18v4',
 Workflow:'M3 3h6v6H3zM15 15h6v6h-6zM9 6h6a3 3 0 0 1 3 3v6M3 15h6v6H3zM9 18h6',
 Activity:'M2 12h5l3-9 4 18 3-9h5',
 play:'M7 4l13 8-13 8Z',plus:'M12 5v14M5 12h14',x:'M6 6l12 12M18 6L6 18',right:'M9 6l6 6-6 6',left:'M15 6l-6 6 6 6',
 check:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M8 12l3 3 5-6',
 clock:'M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M12 7v5l3 2',
 arrow:'M4 12h16m-6-6 6 6-6 6',
 up:'M12 16V3m-5 5 5-5 5 5M4 15v5h16v-5',
 file:'M5 3h10l4 4v14H5zM9 11h6m-6 4h6M14 3v5h5',
 eye:'M2 12Q12-3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-3-3 3 3 0 0 1 3 3',
 refresh:'M20 11a8 8 0 0 0-14-5L3 9m0-6v6h6m-5 4a8 8 0 0 0 14 5l3-3m0 6v-6h-6',
 film:'M3 5h18v14H3zM3 10h18M8 5l-3 5M14 5l-3 5M20 5l-3 5',
}
const icon=k=>'<svg class="icon" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="'+(k==='play'?'currentColor':'none')+'"><path d="'+paths[k]+'"/></svg>'
const $=q=>document.querySelector(q), rail=$('#rail'), main=$('#main'),modal=$('#modal')
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')
const B=(s,a,c='',i='')=>'<button type="button" class="'+c+'" data-a="'+a+'">'+(i?icon(i):'')+s+'</button>'
const I=(k,a,title)=>'<button type="button" aria-label="'+title+'" class="plain" data-a="'+a+'">'+icon(k)+'</button>'
const pill=s=>'<span class="pill '+esc(s)+'">'+esc(s)+'</span>'
const fmt=(s,opts={month:'short',day:'numeric',year:'numeric'})=>new Date(s.slice(0,10)+'T12:00').toLocaleDateString('en-US',opts)
const num=n=>Number(n).toLocaleString('en-US')
const story=id=>S.stories.find(s=>s.id===id)
const title=id=>esc(story(id)?.title||'Untitled')
const ant='<img alt="" class="ant" src="/static/ant.png">'
paths.Settings='M12 3v2m0 14v2M3 12h2m14 0h2M6 6l1 1m10 10l1 1M6 18l1-1M17 7l1-1M19 12a7 7 0 1 1-7-7 7 7 0 0 1 7 7M15 12a3 3 0 1 1-3-3 3 3 0 0 1 3 3';paths.Limits='M3 18a10 10 0 1 1 18 0M12 15l5-6M5 13h1m6-7v1m6 6h1M10 16a2 2 0 1 0 4 0 2 2 0 1 0-4 0';paths.Videos=paths.film;paths.Create=paths.plus;paths.Weekly=paths.Calendar;const pages=['Overview','Create','Weekly','Videos','Stories','Calendar','Analytics','Limits','Activity','Workflow','Connections','Settings']
let S,page,month,selected,range=30,noticeTimer,checks={},filter='All',search='',pending=false
function toast(s){const n=$('#notice');(modal.open?modal:document.body).append(n);n.textContent=s;n.style.display='block';clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>n.style.display='none',4000)}
function show(t,h){document.body.append($('#notice'));modal.innerHTML='<div class="spread"><h2>'+t+'</h2>'+I('x','close','Close')+'</div>'+h;modal.showModal();modal.scrollTop=0}
modal.onclose=()=>{document.body.append($('#notice'));modal.querySelectorAll('video,audio').forEach(a=>a.pause())}
async function api(a,data){
 let r=await fetch(data?'/api/'+a:'/state',data?{method:'POST',headers:{'Content-Type':'application/json','X-Colony':'1'},body:JSON.stringify(data)}:{}),v=await r.json();if(!r.ok)throw Error(v.error||'Request failed');return v
}
async function refresh(){S=await api();month??=S.today.slice(0,7);render()}
function stat(items){return '<div class="stats">'+items.map(([k,n,v],i)=>'<div class="stat"><span class="sq" style="background:'+['#e0f5eb','#fff1d9','#ede9ff','#e3efff'][i]+';color:'+['#06805b','#b97515','#7651cb','#3475ca'][i]+'">'+icon(k)+'</span><div><small>'+n+'</small><strong>'+num(v)+'</strong></div></div>').join('')+'</div>'}
function table(list){
 return '<div class="list"><div class="entry titles"><div>Story</div><div>Created</div><div>Status</div><div>Uploads</div><div></div></div>'+list.map(s=>'<div class="entry" data-a="edit:'+s.id+'"><div class="row">'+(s.id==='pilot'?'<div class="thumb">'+ant+'</div>':s.media?'<video class="thumb" muted preload="metadata" src="/asset/'+encodeURI(s.media)+'#t=0.5"></video>':'<span class="sq" style="background:#edf4f1">'+icon('file')+'</span>')+'<b>'+esc(s.title)+'</b></div><span class="muted">'+fmt(s.created)+'</span><div>'+pill(s.status)+'</div><div>'+S.uploads.filter(u=>u.story===s.id).length+'</div>'+I('right','edit:'+s.id,'View story')+'</div>').join('')+(list.length?'':'<div class="empty">No matching stories</div>')+'</div>'
}
function calendar(compact){
 const first=new Date(month+'-01T12:00'),start=new Date(first);start.setDate(1-(first.getDay()+6)%7)
 let cells=''
 for(let i=0;i<42;i++){
  let d=new Date(start);d.setDate(start.getDate()+i)
  const day=d.toLocaleDateString('sv-SE'),count=S.uploads.filter(u=>u.day===day).length
  if(i>=28&&i%7===0&&day.slice(0,7)>month)break
  cells+='<button title="'+day+' · '+count+' uploads" data-a="day:'+day+'" class="day '+(day.startsWith(month)?'':'other ')+(day===(selected||S.today)?'chosen ':'')+(count?'marked':'')+'">'+d.getDate()+'</button>'
 }
 return '<div class="card"><div class="spread"><h2>Upload calendar</h2>'+(compact?I('right','go:Calendar','Open calendar'):B('Today','today','link'))+'</div><div class="spread calhead"><b>'+fmt(month+'-01',{month:'long',year:'numeric'})+'</b><div>'+I('left','month:-1','Previous month')+I('right','month:1','Next month')+'</div></div><div class="cal">'+['Mo','Tu','We','Th','Fr','Sa','Su'].map(d=>'<small>'+d+'</small>').join('')+cells+'</div><div class="spread divide"><small><span class="dot" style="background:#ea9a33"></span>'+S.uploads.filter(u=>u.day.startsWith(month)).length+' uploads this month</small>'+B('Log upload','log','link','plus')+'</div></div>'
}
function uploads(list){return list.map(u=>'<div class="spread divide"><div><b>'+title(u.story)+'</b><p class="muted">'+esc(u.platform)+' · '+fmt(u.day)+' · '+num(u.views)+' views</p>'+(u.url?'<a target="_blank" rel="noopener" href="'+esc(u.url)+'">Open post</a>':'')+'</div>'+B('Edit','post:'+u.id)+'</div>').join('')||'<div class="empty">No uploads logged for this period.</div>'}
function overview(){
 const review=S.stories.filter(s=>s.status==='In review'),s=review.find(s=>s.media)||S.stories.find(s=>s.media)
 let hero=s?'<div class="poster" '+(s.id==='pilot'?'':'style="background:#143629"')+'>'+(s.id==='pilot'?ant:'<video style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-2" muted preload="metadata" src="/asset/'+encodeURI(s.media)+'#t=1"></video>')+'<div class="spread"><span class="tag"><i class="dot"></i>'+esc(s.status)+'</span>'+I('arrow','edit:'+s.id,'Story details')+'</div><div class="spread"><div><small>Latest video</small><h2>'+esc(s.title)+'</h2><small>'+(s.id==='pilot'?'0:53 &nbsp; • &nbsp; 9:16 &nbsp; • &nbsp; ':s.media.endsWith('Why-the-tiny-table.mp4')?'0:12 &nbsp; • &nbsp; 9:16 &nbsp; • &nbsp; ':'')+fmt(s.created)+'</small></div><button class="play" data-a="play:'+s.id+'" aria-label="Play video">'+icon('play')+'</button></div></div>':'<div class="card empty">Your latest video will appear here.</div>'
 return stat([['Stories','Total stories',S.stories.length],['clock','In review',review.length],['up','Uploads',S.uploads.length],['eye','Total views',S.uploads.reduce((v,u)=>v+u.views,0)]])+'<div class="grid">'+hero+calendar(true)+'</div><div class="card"><div class="spread"><h2>Recent stories</h2>'+B('View all '+icon('arrow'),'go:Stories','link')+'</div>'+table(S.stories.slice(0,5))+'</div>'
}
function analytics(){
 let rows=S.uploads.filter(u=>!range||Math.round((new Date(S.today)-new Date(u.day))/86400000)<range)
 const sum=(k,r=rows)=>r.reduce((a,u)=>a+u[k],0)
 return stat([['up','Uploads',rows.length],['eye','Views',sum('views')],['check','Likes',sum('likes')],['Activity','Comments',sum('comments')]])+'<div class="grid"><div class="card stack"><h2>Views by platform</h2>'+['YouTube','Instagram'].map(n=>{let v=sum('views',rows.filter(u=>u.platform===n));return '<div><div class="spread"><p>'+n+'</p><b>'+num(v)+'</b></div><div class="bar"><div style="width:'+100*v/Math.max(1,sum('views'))+'%"></div></div></div>'}).join('')+'</div><div class="card stack"><h2>Production</h2>'+['Draft','In review','Approved','Archived'].map(n=>'<div class="spread">'+pill(n)+'<b>'+S.stories.filter(s=>s.status===n&&(!range||(new Date(S.today)-new Date(s.created.slice(0,10)))/86400000<range)).length+'</b></div>').join('')+'</div></div><div class="card"><h2>Top posts by views</h2>'+uploads(rows.sort((a,b)=>b.views-a.views))+'</div>'
}
function services(){return '<div class="two">'+['story','film'].map(m=>'<div class="card stack"><div class="spread"><h2>Colony '+(m==='story'?'Story':'Film')+'</h2>'+pill(S.modes[m]?'Remote':'Local')+'</div><p class="muted">'+(m==='story'?'Draft scripts with Ollama and preview voices with Kokoro.':'Render scenes, rebuild the Blender ant model and check videos with FFmpeg.')+'</p><label>Worker<select id="'+m+'"><option value="local">This machine</option><option value="remote" '+(S.modes[m]?'selected':'')+'>SSH tunnel · port '+S.port+'</option></select></label><div id="'+m+'result">'+(checks[m]||'')+'</div><div class="row wrap">'+B('Test','test:'+m,'','refresh')+B('Test & save','connect:'+m,'primary')+'</div></div>').join('')+'</div><div class="card stack" style="margin-top:20px"><h2>Private worker connection</h2><p>This server runs on '+esc(S.host.replace('Darwin · arm64','Mac · Apple Silicon'))+'. You can route either service to another Colony Studio installation through a local SSH tunnel. The remote worker must be running before you save. A test checks the tool list, model availability and required files.</p><p class="muted">For a VPS, see the setup guide in the Studio folder. YouTube uploads are recorded automatically. Log other posts from Calendar.</p><div>'+B('Rebuild ant model','rebuild')+'</div></div>'}
const jobnames={create_video:'Original video',narrate:'Voice preview',draft_story:'Story draft',render_episode:'Scene render',rebuild_ant:'Blender model',inspect_render:'Video checks'}
function activity(){return '<div class="card"><h2>Studio jobs</h2>'+S.jobs.map(j=>'<div class="stack divide"><div class="spread"><h3>'+(S.workflows?.[j.id]?.regeneratedFrom?'Regenerate':jobnames[j.tool])+' · '+(j.story?title(j.story):S.workflows?.[j.id]?.regeneratedFrom?title(S.workflows[j.id].regeneratedFrom):'Studio')+'</h3>'+pill(j.status)+'</div><small>'+fmt(j.created)+' · '+j.created.slice(11,16)+'</small>'+output(j)+(j.tool==='create_video'&&j.status==='Failed'?'<div>'+B('Retry','retryCreation:'+j.id,'','refresh')+'</div>':'')+'</div>').join('')+(S.jobs.length?'':'<div class="empty">New drafts, voice previews and renders will appear here.</div>')+'</div>'}
function output(j){
 if(!j.result)return ''
 const detail=S.workflows?.[j.id]?B('View workflow','workflow:'+j.id,'link','Workflow'):''
 if(j.status==='Failed')return '<p class="error">'+esc(j.result)+'</p>'+detail
 if(j.tool==='create_video')return j.status==='Done'?B('Watch video','play:'+j.story)+detail:renderMeter(j)
 const f='/asset/'+j.result
 if(j.tool==='draft_story')return '<div class="jobtxt">'+esc(j.result)+'</div><div>'+B('Review draft','use:'+j.id)+'</div>'
 if(j.tool==='narrate')return '<audio controls src="'+f+'"></audio>'
 if(j.tool==='render_episode'&&f.endsWith('.jpg'))return '<a target="_blank" href="'+f+'">View storyboard</a>'
 return '<a download href="'+f+'">Download result</a>'
}
function render(){
 page=location.hash.slice(1);if(!pages.includes(page))page='Overview'
 rail.innerHTML='<div class="brand"><svg class="logo" viewBox="0 0 24 24" fill="currentColor"><path d="M2 3Q18 1 18 14Q6 18 2 3" fill="#c4f67c"/><path d="M5 22Q7 9 23 7Q21 22 5 22"/><path d="M4 22L17 12" stroke="#097753" stroke-width="1.8"/></svg>Colony Studio</div><nav>'+pages.map((n,i)=>(i===0?'<div class="section">Workspace</div>':i===7?'<div class="section">System</div>':'')+'<a class="'+(n===page?'on':'')+'" href="#'+n+'">'+icon(n)+n+'</a>').join('')+'</nav><div class="foot"><b><span class="dot"></span>Studio online</b><p>'+esc(S.host.replace('Darwin · arm64','Mac · Apple Silicon'))+'</p></div>'
 let h=page,sub='',act=B('New story','new','primary','plus'),body=''
 if(page==='Weekly'){h='Weekly queue';sub='Three Shorts per day · illustrated · 20 seconds';act=B('Refresh','refresh','','refresh');body='<div id="weekly" class="stack"></div>';queueMicrotask(()=>weekly())}
 if(page==='Overview'){h='Studio overview';sub=fmt(S.today,{weekday:'long',month:'long',day:'numeric',year:'numeric'});body='<div class="card spread" style="margin-bottom:16px"><b>Direct publishing · '+(S.direct.enabled?esc(S.direct.times.join(' / ')+' '+S.zone):'Off')+'</b>'+B('Settings','go:Settings','link','Settings')+'</div>'+schedule()+overview()}
 if(page==='Videos'){sub='Review videos, upload now or schedule publication on YouTube.';act=B('Refresh','refresh','','refresh');body=ytVideos()}
 if(page==='Stories'){sub='Manage scripts, videos and review status.';body='<div class="card"><div class="spread"><input style="max-width:280px" type="search" id="search" placeholder="Search stories" value="'+esc(search)+'"><select id="filter" style="width:auto">'+['All','Draft','In review','Approved','Archived'].map(v=>'<option '+(filter===v?'selected':'')+'>'+v+'</option>').join('')+'</select></div><div id="results">'+filtered()+'</div></div>'}
 if(page==='Calendar'){h='Upload calendar';sub='Track posts you published on Instagram and YouTube.';act=B('Log upload','log','primary','plus');body='<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr))">'+calendar(false)+'<div class="card"><div class="spread"><h2>'+(selected?fmt(selected):'This month')+'</h2>'+B('Show month','all','link')+'</div>'+uploads(S.uploads.filter(u=>selected?u.day===selected:u.day.startsWith(month)))+'</div></div>'}
 if(page==='Analytics'){sub=S.stats?.error?'YouTube sync failed. Showing saved counts.':S.stats?.at?'YouTube stats checked at '+S.stats.at.slice(11,16)+' · '+S.zone+' · Updates every 5 minutes':'YouTube stats update automatically for Studio uploads.';act='<select style="width:auto" id="range">'+[7,30,90,0].map(n=>'<option value="'+n+'" '+(n===range?'selected':'')+'>'+(n?'Last '+n+' days':'All time')+'</option>').join('')+'</select>';body=analytics()}
 if(page==='Limits'){h='Usage & limits';sub='Subscription windows, API quotas and local capacity · '+esc(S.zone);act='<button disabled id="limitsReload" data-a="limitRefresh">'+icon('refresh')+'Checking…</button>';body='<div id="limits">'+(usageState?limitsBody():'Checking connected services…')+'</div>';queueMicrotask(()=>loadLimits())}
 if(page==='Workflow'){sub='Follow each video from planning to review.';act=B('Refresh','refresh','','refresh');body=workflowPage()}
 if(page==='Activity'){sub='Track work started in this app. Daily videos appear in Stories.';act=B('Refresh','refresh','','refresh');body=activity()}
 if(page==='Connections'){sub='Choose where your story and film tools run.';act='';body=ytConnection()+services()}
 if(page==='Settings'){sub='Daily production and creative direction';act='';body=directSettings()+schedule()+ytConnection()+settings()}
 if(page==='Create'){h='Create video';sub='Create on demand. Your daily schedule stays unchanged.';act='';body=createForm()}
 if(['Overview','Videos'].includes(page))act='<div class="row">'+act+B('Create video','go:Create','primary','plus')+'</div>'
 if(['Overview','Videos','Activity'].includes(page)){
  const jobs=page==='Activity'?[]:S.jobs.filter(j=>j.tool==='create_video'&&['Queued','Running'].includes(j.status))
  const live=jobs.concat(S.dailyRenders||[])
  if(live.length)body='<section class="card stack" style="margin-bottom:18px"><h2>Generating videos</h2>'+live.map(renderMeter).join('')+'</section>'+body
 }
 main.innerHTML='<header><div><h1>'+h+'</h1><p class="muted">'+sub+'</p></div>'+act+'</header>'+body
}
function filtered(){return table(S.stories.filter(s=>(filter==='All'||s.status===filter)&&s.title.toLowerCase().includes(search.toLowerCase())))}
let retryDraft
window.onhashchange=()=>{
 render();window.scrollTo(0,0)
 const fields=retryDraft
 retryDraft=null
 if(fields&&page==='Create'){
  const f=$('#createVideo').elements
  const change=(el,value)=>{el.value=value;el.dispatchEvent(new Event('change',{bubbles:true}))}
  if(fields.source){
   change(f.format,fields.source==='import'?'import':fields.format||'short')
   change(f.source,fields.source)
   for(const k of ['style','seconds','brief','renderer'])if(fields[k])f[k].value=fields[k]
   f.clip.focus()
  }else f.brief.focus()
 }
}
refresh().then(ytFeedback).catch(e=>main.textContent=e.message)
function schedule(){return '<div class="spread card" style="padding:13px 17px;margin-bottom:20px;background:#eff8f3;border-color:#d7e9df"><div class="row">'+icon('clock')+'<div><b>Separate Codex draft batch · '+esc(S.schedule.time)+'</b><p style="font-size:12px;color:#467361">3 shorts · '+(S.direction.renderer==='blender'?'3D':'2D')+' · '+esc(S.direction.mode)+' · '+S.direction.seconds+'s target · '+esc(S.zone)+' · Codex '+esc(S.schedule.status.toLowerCase())+'</p></div></div>'+B('Settings','go:Settings','link','Settings')+'</div>'}
function lengthLabel(n,long=false){
 const margin=n>=20?5:2
 return long?`${n} min · ${n*8/10}–${n*14/10} min`:`${n} s · ${n-margin}–${n+margin} s`
}
function settings(){
 const d=S.direction
 return '<form class="card stack" id="settings"><h2>Creative direction</h2>'+rendererPicker(true)+'<label>Style<select name="mode">'+['Rotate','Informative','Absurd comedy','Dark humor','Brainrot','What if?'].map(v=>'<option '+(v===d.mode?'selected':'')+'>'+v+'</option>').join('')+'</select></label><div><b>Include in rotation</b><div class="row wrap" style="margin-top:12px">'+['Informative','Absurd comedy','Dark humor','Brainrot','What if?'].map(v=>'<label style="display:flex;align-items:center"><input style="width:auto" type="checkbox" name="mix" value="'+v+'" '+(d.mix.includes(v)?'checked':'')+'>'+v+'</label>').join('')+'</div></div><label>Approximate duration<select name="seconds">'+[10,12,15,20,30].map(v=>'<option value="'+v+'" '+(v===d.seconds?'selected':'')+'>'+lengthLabel(v)+'</option>').join('')+'</select></label><label>Reference link<input type="url" name="reference" value="'+esc(d.reference)+'"></label><label>Creative brief<textarea rows="3" name="brief" maxlength="1200">'+esc(d.brief)+'</textarea></label><p class="muted">Informative shorts open on a visible mystery, reveal a surprising step midway and end with a comparison worth sharing. Comedy builds toward a visual twist. These settings apply on the next run.</p><div><button class="primary">Save direction</button></div><p class="divide muted">Codex runs the schedule on this Mac. Change its time or pause it in Codex Scheduled. Studio tracks your videos and manual uploads.</p></form>'
}
function player(s){show(esc(s.title),'<div class="stack"><video playsinline controls autoplay src="/asset/'+encodeURI(s.media)+'"></video><div class="spread"><a class="btn" download href="/asset/'+encodeURI(s.media)+'">Download MP4</a>'+ytButton(s)+B('Log upload','log:'+s.id)+'</div></div>')}
function editor(s={},copy){
 show(s.id?'Story details':'New story','<form id="story" class="stack"><input type="hidden" name="story" value="'+(s.id||'')+'"><label>Story title<input required name="title" maxlength="150" placeholder="What’s the hook?" value="'+esc(s.title)+'"></label>'+(s.id?'<label>Review status<select name="status">'+['Draft','In review','Approved','Archived'].map(n=>'<option '+(n===s.status?'selected':'')+'>'+n+'</option>').join('')+'</select></label>':'')+'<label>Narration<textarea rows="6" name="script" placeholder="Write your script or save the title to draft with Ollama.">'+esc(copy??s.script)+'</textarea></label><label>Review notes<textarea rows="3" name="notes">'+esc(s.notes)+'</textarea></label><div class="row wrap"><button class="primary">Save story</button>'+ytButton(s)+(s.media?B('Watch','play:'+s.id,'','play'):'')+(s.id?B('Log upload','log:'+s.id):'')+'</div>'+(s.id?'<div class="row wrap divide">'+B('Draft with Qwen','draft:'+s.id)+B('Voice preview','voice:'+s.id)+B('Ant scene editor','scenes:'+s.id)+'</div><small>Drafting uses the title and current style. Preview reads the first 260 characters. Save edits before changing panels. Media stays unchanged.</small>':'')+'</form>')
}
function logpost(u={}){
 show(u.id?'Edit upload':'Log upload','<form id="post" class="stack"><input type="hidden" name="id" value="'+(u.id||'')+'"><label>Story<select required name="story">'+S.stories.map(s=>'<option value="'+s.id+'" '+(s.id===u.story?'selected':'')+'>'+esc(s.title)+'</option>').join('')+'</select></label><div class="two"><label>Platform<select name="platform"><option>YouTube</option><option '+(u.platform==='Instagram'?'selected':'')+'>Instagram</option></select></label><label>Published on<input type="date" name="day" max="'+S.today+'" required value="'+(u.day||((selected&&selected<=S.today)?selected:S.today))+'"></label></div><label>Post URL (optional)<input type="url" name="url" placeholder="https://" value="'+esc(u.url)+'"></label><div class="two">'+['views','likes','comments'].map(k=>'<label>'+k[0].toUpperCase()+k.slice(1)+'<input type="number" min="0" name="'+k+'" value="'+(u[k]||0)+'"></label>').join('')+'</div><p class="muted">Studio refreshes YouTube uploads automatically. Other posts use manual totals.</p><div class="spread"><button class="primary">Save upload</button>'+(u.id?B('Remove record','remove:'+u.id):'')+'</div></form>')
}
function go(p){if(modal.open)modal.close();location.hash=p;render()}
async function job(mode,tool,args={},story=''){await api('job',{mode,tool,args,story});await refresh();go('Activity');toast('Added to the production queue')}
document.onclick=async e=>{
 const btn=e.target.closest('[data-a]');if(!btn)return
 const [a,id]=btn.dataset.a.split(':')
 try{
 if(a==='workflow'){
  workflowId=id
  workflowStep=btn.dataset.node||''
  go('Workflow')
  return
 }
 if(a==='regenerate'){
  btn.disabled=true
  try{
   const form=new FormData()
   form.set('source','regenerate')
   form.set('base',id)
   const jobInfo=await makeRequest('create',form)
   workflowId=jobInfo.id
   workflowStep=''
   await refresh()
   go('Workflow')
   toast('New version queued for review. Original preserved.')
  }finally{btn.disabled=false}
  return
 }
 if(a==='retryCreation'){
  btn.disabled=true
  try{
   const fields=await makeRequest('retry',JSON.stringify({id}))
   if(!fields.source||['file','import'].includes(fields.source)){
    retryDraft=fields
    go('Create')
    toast(fields.source?'Select the original file again.':'This older job has no saved inputs. Enter your brief again.')
   }else{
    const form=new FormData()
    if(fields.source==='idea'&&fields.format!=='long')fields.renderer=S.direction.renderer||'illustrated'
    form.set('retryFrom',id)
    for(const [key,value] of Object.entries(fields))form.set(key,value)
    await makeRequest('create',form)
    await refresh()
    toast('Retry queued for review')
   }
  }finally{btn.disabled=false}
  return
 }
 if(a==='versions')versionsDialog(story(id))
 if(a==='youtube')ytCompose(story(id))
 if(a==='ytsave'){ytSave($('#ytform'));toast('Details saved in this browser')}
 if(a==='ytcopy'){await navigator.clipboard.writeText(S.youtube.callback);toast('Redirect URI copied')}
 if(a==='ytdisconnect')await ytDisconnect()
 if(a==='limitRefresh'){btn.disabled=true;btn.textContent='Checking…';await loadLimits(true)}
 if(a==='limitYT')limitsForm(null,false,true)
 if(a==='limitClaude')limitsForm(null,true)
 if(a==='limitEdit')limitsForm(id)
 if(a==='limitRemove'&&confirm('Remove this manual reading?'))await saveLimit({id,remove:true})
 if(a==='close')modal.close()
 if(a==='cancelCreate'){await makeRequest('stop',JSON.stringify({id}));await refresh()}
 if(a==='go')go(id)
 if(a==='refresh')await refresh()
 if(a==='day'){selected=id;month=id.slice(0,7);go('Calendar')}
 if(a==='month'){let d=new Date(month+'-01T12:00');d.setMonth(d.getMonth()+Number(id));month=d.toLocaleDateString('sv-SE').slice(0,7);selected=null;render()}
 if(a==='all'||a==='today'){selected=a==='today'?S.today:null;if(selected)month=S.today.slice(0,7);render()}
 if(a==='play')player(story(id))
 if(a==='edit'||a==='new')editor(story(id))
 if(a==='log')logpost({story:id})
 if(a==='post')logpost(S.uploads.find(v=>v.id===id))
 if(a==='remove'&&confirm('Remove this upload from the private log?')){await api('remove',{id});modal.close();await refresh()}
 if(a==='draft')await job('story','draft_story',{topic:$('#story [name=title]').value+' — '+S.direction.mode+', '+S.direction.seconds+' seconds. '+S.direction.brief},id)
 if(a==='voice')await job('story','narrate',{text:$('#story textarea').value.trim().slice(0,260)},id)
 if(a==='use'){const j=S.jobs.find(j=>j.id===id);editor(story(j.story),j.result)}
 if(a==='scenes')sceneEditor(id)
 if(a==='rebuild')await job('film','rebuild_ant')
 if(a==='test'||a==='connect')await check(id,a==='connect')
 if(a==='drop')btn.closest('.shot').remove()
 if(a==='preview'||a==='cut'){
 const rows=[...modal.querySelectorAll('.shot')].map(el=>[...el.querySelectorAll('select,input,textarea')].map(x=>x.value))
 if(!rows.length||rows.flat().some(v=>!v.trim()))throw Error('Complete all shots first.')
 await job('film','render_episode',{plan_json:JSON.stringify(rows),storyboard_only:a==='preview'},id)
 }
 }catch(e){toast(e.message)}
}
document.onsubmit=async e=>{
 e.preventDefault()
 const f=e.target,d=new FormData(f),v=Object.fromEntries(d)
 try{
 if(f.id==='directTimer'){
  const a=S.youtube.account,enabled=d.has('enabled'),times=d.getAll('times').filter(Boolean)
  if(enabled&&!a)throw Error('Connect YouTube first')
  if(enabled&&(!v.kids||!v.synthetic||!times.length))throw Error('Choose a time and answer both questions')
  if(enabled&&!confirm('Generate daily at '+times.join(', ')+' '+S.zone+' and publish publicly to '+a.title+' without review?'))return
  await api('direct',{...v,times,channel:a?.id,enabled,confirm:enabled})
  await refresh();toast(enabled?'Direct publishing enabled':'Direct publishing off');return
 }
 if(f.id==='createVideo'||f.id==='versionForm'){
  const b=f.querySelector('button[type=submit]');b.disabled=true
  try{await makeRequest('create',d);go('Activity');await refresh();toast('Video queued')}finally{b.disabled=false}
  return
 }
 if(f.getAttribute('id')==='limitForm'){if(v.reset)v.reset=Math.floor(new Date(v.reset).getTime()/1000);await saveLimit(v);return}
 if(f.getAttribute('id')==='ytform'){await ytSubmit(f);return}
 if(f.getAttribute('id')==='settings'){v.mix=d.getAll('mix');v.seconds=Number(v.seconds);await api('settings',v);await refresh();toast('Saved for the next daily run');return}
 if(f.getAttribute('id')==='post'){await api('upload',v);selected=v.day;month=selected.slice(0,7);modal.close();await refresh();go('Calendar');toast('Upload saved');return}
 if(f.getAttribute('id')==='story'){const r=await api('save',v);modal.close();await refresh();if(!v.story)editor(story(r.id));toast('Story saved')}
 }catch(e){toast(e.message)}
}
document.onchange=e=>{let t=e.target;if(t.id==='range'){range=Number(t.value);render()}if(t.id==='filter'){filter=t.value;$('#results').innerHTML=filtered()}}
document.oninput=e=>{if(e.target.id==='search'){search=e.target.value;$('#results').innerHTML=filtered()}}
function sceneEditor(id){show('Ant scene editor','<div class="stack"><p class="muted">Starts with the fire ant template. Keep only relevant shots. Rendering creates a separate cut.</p>'+S.scenes.map(([k,l,s])=>'<div class="shot"><select>'+S.scenes.map(([v])=>'<option '+(k===v?'selected':'')+'>'+v+'</option>').join('')+'</select><input maxlength="21" value="'+esc(l)+'">'+I('x','drop','Remove scene')+'<textarea maxlength="260">'+esc(s)+'</textarea></div>').join('')+'<div class="row">'+B('Storyboard','preview:'+id)+B('Render MP4','cut:'+id,'primary')+'</div></div>')}
async function check(mode,save){
 let r=$('#'+mode+'result');r.textContent='Checking tools…'
 try{let remote=$('#'+mode).value==='remote',o=await api('check',{mode,remote,save})
 checks[mode]=Object.entries(o).map(([k,[v,ok]])=>'<div class="divide"><b><span class="dot" style="background:'+(ok?'#139365':'#e88b29')+'"></span>'+esc(k)+'</b><p class="muted">'+esc(v)+'</p></div>').join('')
 r.innerHTML=checks[mode];if(save){await refresh();toast('Connection saved')}
 }catch(e){r.textContent='Connection failed. '+e.message}
}
setInterval(async()=>{if(!S||modal.open||pending||!['Activity','Workflow','Overview','Stories','Videos','Analytics','Calendar'].includes(page))return;pending=true;try{let n=await api();if(JSON.stringify(S)!==JSON.stringify(n)||(['Workflow','Activity'].includes(page)&&n.jobs.some(j=>j.status==='Running'))){if(document.activeElement?.id==='wf-picker')return;const focus=document.activeElement?.dataset.node;S=n;render();if(focus)main.querySelector('[data-node="'+focus+'"]')?.focus({preventScroll:true})}}finally{pending=false}},3000)

function createForm(){
 const mode=S.direction?.mode
 return `<form class="card stack" id="createVideo" style="max-width:760px">
 <label>Format<select name="format" id="formatChoice"><option value="short">Short · vertical</option><option value="long">YouTube episode · 5–20 minutes</option><option value="import">Import finished YouTube video</option></select></label>
 <div id="rendererPicker">${rendererPicker()}</div>
 <small id="shortHint">1080 × 1920 · 2D 30 fps · 3D 24 fps</small>
 <small id="longHint"  hidden>Landscape · manual only. Opens with a mystery, builds through escalating chapters and ends with a reveal. YouTube timestamps are included.</small>
 <label>Start with<select name="source" id="inspiration"><option value="idea">My idea or transcript</option><option value="link">Instagram Reel or YouTube link</option><option value="file">Upload a reference video</option></select></label>
 <label hidden style="display:none" id="linkField">Public link<input name="url" type="url" disabled placeholder="https://…"></label>
 <label hidden style="display:none" id="fileField">Reference clip · up to 200 MB<input name="clip" type="file" accept="video/mp4,video/quicktime,video/webm" disabled></label>
 <label><span id="briefLabel">Your idea</span><textarea required name="brief" maxlength="30000" rows="4" placeholder="What if an octopus had to pass a lie detector test?"></textarea></label>
 <div class="two"><label>Style<select name="style">${['Auto','Informative','Absurd comedy','Dark humor','Brainrot','What if?'].map(x=>'<option '+(mode===x?'selected':'')+'>'+x+'</option>').join('')}</select></label>
 <label>Approximate length<select name="seconds">${[10,12,15,20,30].map(n=>'<option value="'+n+'" '+(n===15?'selected':'')+'>'+lengthLabel(n)+'</option>').join('')}</select></label></div>
 <small>Length follows natural narration. Studio can revise the story up to twice if it falls outside the range, using additional Codex allowance.</small>
 <small>What if? · Put the viewer inside an impossible everyday choice. Show the rule, raise the stakes and end with a twist.</small>
 <p class="muted">Auto follows the reference’s tone. The new story borrows the timing of the hook, middle and ending while changing the premise, characters and payoff.</p>
 <small>Uses your Codex allowance. For references, sampled frames and any local transcript go to Codex. Temporary clips are deleted. Failed jobs keep their inputs locally for retries. Attach files again when retrying. If a link is blocked, upload a clip you can use or describe it.</small>
 <div class="spread"><small>Saved in Videos for review. No automatic posting.</small><button class="primary" type="submit">Create video</button></div></form>`
}
document.addEventListener('change',e=>{
 if(e.target.id==='formatChoice'){
  const f=e.target.form,long=e.target.value==='long',ready=e.target.value==='import'
  $('#longHint').hidden=!long
  $('#rendererPicker').style.display=ready?'none':''
  $('#shortHint').hidden=ready||long
  const source=f.elements.source
  source.parentElement.style.display=ready?'none':''
  if(ready)source.add(new Option('Finished video','import'))
  else source.querySelector('[value=import]')?.remove()
  source.value=ready?'import':'idea'
  f.elements.seconds.innerHTML=(long?Array.from({length:16},(_,i)=>i+5):[10,12,15,20,30]).map(n=>'<option value="'+(long?n*60:n)+'" '+(n===(long?10:15)?'selected':'')+'>'+lengthLabel(n,long)+'</option>').join('')
  f.elements.seconds.closest('.two').style.display=ready?'none':''
  f.elements.brief.maxLength=long?30000:1400
  f.elements.clip.accept=ready?'video/mp4':'video/mp4,video/quicktime,video/webm'
  $('#fileField').firstChild.textContent=ready?'Finished landscape MP4 · up to 4 GB':'Reference clip · up to 200 MB'
  f.querySelector('button[type=submit]').textContent=ready?'Import video':'Create video'
  for(const el of f.querySelectorAll('p.muted,small:not(#longHint)'))el.style.display=ready?'none':''
  source.dispatchEvent(new Event('change',{bubbles:true}))
  return
 }
 if(e.target.id!=='inspiration')return
 const mode=e.target.value,f=e.target.form
 for(const key of ['link','file']){
  const wrap=$('#'+key+'Field'),input=wrap.querySelector('input')
  wrap.hidden=input.disabled=(mode==='import'?'file':mode)!==key
  wrap.style.display=wrap.hidden?'none':''
  input.required=!wrap.hidden
 }
 f.elements.brief.required=mode==='idea'
 f.elements.brief.placeholder=mode==='import'?'Defaults to file name':'Describe your story or paste a reference transcript…'
 $('#briefLabel').textContent=mode==='import'?'Video title (optional)':mode==='idea'?'Your idea':'New topic or creative direction (optional)'
})
async function makeRequest(op,body){
 const r=await fetch('/make/'+op,{method:'POST',headers:{'X-Colony':'1'},body})
 if(!r.ok)throw Error((await r.json()).error||'Request failed')
 return r.json()
}
function versionsDialog(s){
 const versions=S.stories.filter(v=>v.media&&v.family===s.family).reverse()
 const name=(v,i)=>'V'+(i+1)+' · '+esc(v.label||'Original')+' · '+esc(v.created.slice(0,16).replace('T',' '))
 show('Audio & versions',`<form class="stack" id="versionForm">
 <input type="hidden" name="base" value="${s.id}"><input type="hidden" name="seconds" value="15"><input type="hidden" name="style" value="Auto">
 <strong>${esc(s.title)} · V${versions.indexOf(s)+1}</strong>
 <label>New version<select name="source"><option value="polish">Enhance mix · level volume and soften peaks</option><option value="voice">Replace narration · voice only</option><option value="reuse">Use audio from another version</option><option value="visual">Regenerate visuals · keep selected audio</option></select></label>
 <div id="versionRenderer" style="display:none">${rendererPicker()}</div>
 <label>Audio source<select name="audio">${versions.map((v,i)=>'<option value="'+v.id+'" '+(v.id===s.id?'selected':'')+'>'+name(v,i)+'</option>').join('')}</select></label>
 <audio controls preload="none" style="width:100%" src="/asset/${esc(encodeURI(s.media))}"></audio>
 <label style="display:none">Voice<select name="voice">${['af_heart','af_bella','am_michael','am_onyx','am_puck'].map(v=>'<option value="'+v+'">'+v.split('_')[1]+'</option>').join('')}</select><small>Uses your Story script. Replaces music and effects too. Timing may shift.</small></label>
 <label style="display:none">Visual direction<textarea name="brief" placeholder="Change the framing, color palette or movement…"></textarea><small>Uses Codex. The selected video is available locally to the renderer for timing.</small></label>
 <button class="primary" type="submit">Create new version</button><small>Earlier versions stay available. Nothing is published.</small></form>
 <h3 class="divide">Version history</h3>${versions.map((v,i)=>'<div class="spread divide"><small>'+name(v,i)+'</small><div class="row">'+B('Watch','play:'+v.id)+B('Use','versions:'+v.id)+'</div></div>').join('')}`)
 const f=$('#versionForm')
 f.onchange=()=>{
  const mode=f.elements.source.value
  $('#versionRenderer').style.display=mode==='visual'?'':'none'
  f.elements.voice.parentElement.style.display=mode==='voice'?'':'none'
  f.elements.brief.parentElement.style.display=mode==='visual'?'':'none'
  f.elements.audio.parentElement.style.display=mode==='voice'?'none':''
  const a=f.querySelector('audio')
  a.hidden=mode==='voice'
  a.src='/asset/'+encodeURI(story(f.elements.audio.value).media)
 }
}
function rendererPicker(settings=false){
 const is3d=S.direction?.renderer==='blender'
 return `<label>${settings?'Default animation':'Animation'}<select name="renderer"><option value="illustrated" ${is3d?'':'selected'}>2D illustration</option><option value="blender" ${is3d?'selected':''}>3D Blender</option></select></label><small>2D uses 30 fps at Full HD. 3D uses 24 fps and can take hours.${settings?' Applies to daily Shorts and new videos. Override it in Create.':''}</small>`
}

function directSettings(){
 const d=S.direct,a=S.youtube.account
 const question=(k,q)=>'<label>'+q+'<select name="'+k+'"><option value="">Choose</option>'+['yes','no'].map(v=>'<option '+(d[k]===v?'selected':'')+' value="'+v+'">'+(v==='yes'?'Yes':'No')+'</option>').join('')+'</select></label>'
 return '<form class="card stack" id="directTimer" style="margin-bottom:20px"><div class="spread"><h2>Generate & publish daily</h2><b>'+(d.enabled?'On':'Off')+'</b></div>'+
 '<p>One Short starts at each time in '+esc(S.zone)+'. Clear unused times. Studio uses your saved creative direction and uploads publicly as soon as rendering finishes, without review or YouTube scheduling.</p>'+
 '<div class="row">'+[0,1,2].map(i=>'<label>Start '+(i+1)+'<input type="time" name="times" value="'+esc(d.times[i]||'')+'"></label>').join('')+'</div>'+
 '<p>Keep Studio running and the computer awake. Closed or busy slots are skipped. Weekly generation stays manual.</p>'+
 '<b>'+esc(a?'YouTube · '+a.title:'Connect YouTube to enable publishing')+'</b>'+
 question('kids','Are all these videos made for kids?')+question('synthetic','Will all videos include realistic altered or synthetic content?')+
 '<label><input type="checkbox" style="width:auto" name="enabled" '+(d.enabled?'checked':'')+'> Enable automatic public uploads</label><button type="submit" class="btn primary">Save daily schedule</button>'+
 (d.runs.length?'<h3>Recent runs</h3>'+d.runs.map(r=>'<div class="spread"><span>'+esc(r.slot)+'</span><b>'+esc(r.status)+'</b></div>').join(''):'')+'</form>'
}
