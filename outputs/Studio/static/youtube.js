const ytLogo='<svg width="23" height="17" viewBox="0 0 24 17" aria-hidden="true"><rect width="24" height="17" rx="5" fill="#e62427"/><path d="M10 4.5v8l7-4z" fill="white"/></svg>'
function ytConnect(){
 const q=S.youtube
 return q.ready?'<a class="btn" href="'+esc(new URL(q.webSetup?'/youtube/start?studio=1':'/youtube/start',q.callback).href)+'">'+ytLogo+'Connect YouTube</a>':'<b class="error">Google OAuth client file unavailable</b>'
}
function ytConnection(){
 const q=S.youtube,a=q.account
 return '<section class="card stack yt-box"><div class="spread"><div class="row">'+ytLogo+'<h2>YouTube</h2>'+pill(a?'Connected':'Disconnected')+'</div>'+(a?B('Disconnect','ytdisconnect'):ytConnect())+'</div>'+
 (a?'<div class="spread"><a target="_blank" rel="noopener" href="https://www.youtube.com/channel/'+esc(a.id)+'">'+esc(a.title)+'</a>'+B('View videos','go:Videos','link','right')+'</div>':'<p class="muted">Continue with Google to select a channel and allow Studio to read channel information and upload videos. You choose when each upload starts.</p>')+
 (q.webSetup&&!a?'<div class="yt-warning"><b>Google sign-in setup</b><p>The original callback is unavailable. In <a href="https://console.cloud.google.com/auth/clients" target="_blank" rel="noopener">Google Cloud → Clients</a>, open your web client and add this authorized redirect URI if needed. Keep the existing entries.</p><div class="row wrap"><code style="user-select:all">'+esc(q.callback)+'</code>'+B('Copy URI','ytcopy','link')+'</div><p>After saving in Google Cloud, click Connect YouTube. You can keep the same JSON file.</p></div>':'')+'</section>'
}
function ytButton(s){return s.media?B(ytLogo+'Upload to YouTube','youtube:'+s.id,'yt-action'):''}
function ytDate(v){return new Date(v).toLocaleString('en-US',{timeZone:S.zone,month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit'})}
function ytReceipt(j){
 const link=j.video?'https://studio.youtube.com/video/'+encodeURIComponent(j.video)+'/edit':'https://studio.youtube.com/'
 return '<div class="yt-receipt"><span>'+esc(j.status)+(j.status==='Scheduled'?' for '+ytDate(j.release)+' · '+esc(S.zone):' · '+ytDate(j.created))+'</span> <a href="'+link+'" target="_blank" rel="noopener">YouTube Studio ↗</a></div>'
}
const ytTransfers=new Map()
function ytMeter(t){
 if(t.error)return '<span class="error" role="alert">'+esc(t.error)+'</span>'
 const label=t.percent===100?'Uploaded':t.percent===99?'Finalizing':'Uploading'
 return '<div style="width:100%;max-width:420px"><div class="spread"><strong>'+label+'</strong><span>'+t.percent+'%</span></div><progress aria-label="YouTube upload" style="width:100%;accent-color:#097753" max="100" value="'+t.percent+'"></progress></div>'
}
function ytVideos(){
 const list=S.stories.filter(s=>s.media)
 return ytConnection()+'<div class="stack">'+list.map(s=>{
 const entries=S.youtube.posts.filter(j=>j.story===s.id)
 const canRegenerate=!s.longform&&s.media.endsWith('.mp4')&&s.script?.trim()
 const regenerating=S.jobs.some(j=>['Queued','Running'].includes(j.status)&&S.workflows?.[j.id]?.regeneratedFrom===s.id)
 const regen=canRegenerate?(regenerating?B('Regenerating…','go:Activity','link','clock'):B('Regenerate','regenerate:'+s.id,'','refresh')):''
 return '<section class="card yt-video"><button type="button" class="yt-cover" data-a="play:'+s.id+'" aria-label="Watch '+esc(s.title)+'"><video muted preload="metadata" playsinline src="/asset/'+esc(encodeURI(s.media))+'#t=0.5"></video>'+icon('play')+'</button><div class="stack"><div><div class="row">'+pill(s.status)+(s.longform?' YouTube · Landscape ':'')+esc(s.label||'')+'<small>'+fmt(s.created)+'</small></div><h2 style="margin-top:12px">'+esc(s.title)+'</h2></div><div id="transfer-'+s.id+'">'+(ytTransfers.has(s.id)?ytMeter(ytTransfers.get(s.id)):'')+'</div><div class="row wrap">'+(ytTransfers.has(s.id)&&!ytTransfers.get(s.id).error?'':ytButton(s))+regen+B('Audio & versions','versions:'+s.id)+B('Story','edit:'+s.id,'link','file')+'</div>'+(canRegenerate?'<small>Regenerate creates a new 2D version at 30 fps with natural narration. Uses Codex. Your original stays available.</small>':'')+entries.map(ytReceipt).join('')+'</div></section>'
 }).join('')+(list.length?'':'<div class="empty">Rendered videos will appear here.</div>')+'</div><p class="muted divide">Receipts show YouTube’s response at upload time. Check YouTube Studio for current visibility and scheduling changes.</p>'
}
function ytCompose(s){
 const q=S.youtube,a=q.account
 if(!a){show('Connect your channel','<div class="stack">'+ytConnection()+'<p>After signing in, return to Videos to upload or schedule this short.</p></div>');return}
 const prior=q.posts.filter(j=>j.story===s.id&&j.status!=='Failed')
 const cache=ytDefaults(s),saved=JSON.parse(localStorage.getItem('yt-'+s.id)||'{}')
 for(const k of Object.keys(cache))if(saved[k]?.trim())cache[k]=saved[k]
 show(ytLogo+' Upload to YouTube','<form class="stack" id="ytform"><input type="hidden" name="story" value="'+s.id+'"><input type="hidden" name="channel" value="'+esc(a.id)+'"><input type="hidden" name="request" value="'+crypto.randomUUID()+'"><div class="row"><video muted preload="metadata" style="width:54px;height:82px;object-fit:cover" src="/asset/'+esc(encodeURI(s.media))+'#t=0.5"></video><div><small>Channel</small><h3>'+esc(a.title)+'</h3><p class="muted">'+esc(s.title)+'</p></div></div>'+
 (prior.length?'<div class="yt-warning">Previous upload activity for this video. Check before sending another copy.'+ytReceipt(prior[0])+'</div>':'')+
 '<label>Title<input name="title" required maxlength="100" value="'+esc(cache.title??s.title.slice(0,100))+'"></label><label>Description<textarea name="description" rows="3" placeholder="Tell viewers about this video">'+esc(cache.description||'')+'</textarea></label><label>Hashtags<input name="hashtags" placeholder="#Science #Shorts" value="'+esc(cache.hashtags||'')+'"></label><small>Separate with commas or spaces. Hashtags appear at the end of the description. <span id="ytCount"></span></small>'+
 '<div class="two"><label>Visibility<select name="visibility"><option value="private">Private</option><option value="unlisted">Unlisted</option><option value="public" selected>Public now</option>'+(s.longform?'':'<option value="schedule">Schedule on YouTube</option>')+'</select></label><label id="ytWhen" hidden>Publish time · '+esc(S.zone)+'<input type="datetime-local" name="publish" min="'+S.today+'T00:00"></label></div>'+
 '<p class="yt-info" id="ytExplain"></p><div class="two"><label>Made for kids?<select name="kids" required><option value="">Choose audience</option><option value="no" selected>No</option><option value="yes">Yes</option></select></label><label>Realistic altered or synthetic content?<select name="synthetic" required><option value="">Choose disclosure</option><option value="no" selected>No</option><option value="yes">Yes</option></select></label></div>'+
 '<label class="yt-inline"><input type="checkbox" name="notify" checked>Notify subscribers when published</label><div id="ytError" class="error" role="alert"></div><div class="spread">'+B('Save details','ytsave')+'<button class="primary" id="ytSend">Upload private video</button></div><small>By uploading, you agree to the <a href="https://www.youtube.com/t/terms" target="_blank" rel="noopener">YouTube Terms of Service</a> and confirm you have the rights to this content.</small></form>')
 const f=$('#ytform')
 f.addEventListener('input',ytUpdate);f.addEventListener('change',ytUpdate);ytUpdate()
}
function ytUpdate(){
 const f=$('#ytform'),x=Object.fromEntries(new FormData(f)),later=x.visibility==='schedule'
 $('#ytWhen').hidden=!later;f.elements.publish.required=later
 $('#ytSend').textContent=({private:'Upload private video',public:'Publish now',unlisted:'Upload unlisted video',schedule:'Upload & schedule'})[x.visibility]
 $('#ytExplain').textContent=later?'Studio uploads the file now as private. YouTube publishes it at your chosen time, even if this Mac is off.':'The file uploads immediately with the visibility you select.'
 const tags=new Map()
 for(let w of x.hashtags.split(/[\s,]+/).filter(Boolean)){let t='#'+w.replace(/^#+/,'');if(!tags.has(t.toLowerCase()))tags.set(t.toLowerCase(),t)}
 const n=new TextEncoder().encode([x.description.trim(),[...tags.values()].join(' ')].filter(Boolean).join('\n\n')).length
 $('#ytCount').textContent=n.toLocaleString()+' / 5,000 bytes'
 f.elements.description.setCustomValidity(n>5000?'Shorten the description or hashtags.':'')
}
function ytSave(f){
 const {story,title,description,hashtags}=Object.fromEntries(new FormData(f))
 localStorage.setItem('yt-'+story,JSON.stringify({title,description,hashtags}))
}
async function ytPost(op,data){
 const r=await fetch('/youtube/'+op,{method:'POST',headers:{'X-Colony':'1','Content-Type':'application/json'},body:JSON.stringify(data)})
 const v=await r.json();if(!r.ok)throw Error(v.error||'Check YouTube Studio for a receipt.');return v
}
async function ytSubmit(f){
 const x=Object.fromEntries(new FormData(f))
 const label=x.visibility==='schedule'?'Upload now and schedule public release on '+x.publish.replace('T',' ')+' ('+S.zone+')':'Upload now as '+x.visibility
 if(!confirm(label+' on '+S.youtube.account.title+'?\n\n'+x.title))return
 ytSave(f);x.confirm=true;x.notify=x.notify==='on'
 const t={percent:0}
 ytTransfers.set(x.story,t)
 modal.close()
 go('Videos')
 const card=()=>document.getElementById('transfer-'+x.story)
 card()?.closest('section').scrollIntoView({block:'nearest'})
 let active=true
 async function poll(){
  try{
   const response=await fetch('/youtube/progress?id='+encodeURIComponent(x.request))
   const {percent}=await response.json()
   if(active&&Number.isInteger(percent)){
    t.percent=percent
    if(card())card().innerHTML=ytMeter(t)
   }
  }catch{}
  if(active)setTimeout(poll,350)
 }
 setTimeout(poll,200)
 try{
  const result=await ytPost('upload',x)
  t.percent=100
  toast(result.status)
  setTimeout(()=>{
   if(ytTransfers.get(x.story)===t){
    ytTransfers.delete(x.story)
    if(page==='Videos')render()
   }
  },3500)
 }catch(e){
  t.error=e.message
  toast(t.error)
 }finally{
  active=false
  if(page==='Videos')render()
  await refresh()
 }
}
async function ytDisconnect(){
 if(!confirm('Disconnect this channel and revoke Studio access? Videos already sent to YouTube will remain there.'))return
 const result=await ytPost('disconnect',{});await refresh();toast(result.message)
}
function ytFeedback(){
 const status=new URLSearchParams(location.search).get('youtube')
 if(!status)return
 history.replaceState(null,'',location.pathname+location.hash)
 const msg={connected:'Channel connected. Open Videos to choose an upload.',cancelled:'Google sign-in cancelled.',permission:'Reconnect and allow channel access and uploads.',exchange:'Google sign-in could not finish. Try connecting again.',api:'Google rejected the channel lookup. Try connecting again to get the specific reason.',vault:'Keychain could not save access. Allow access and reconnect.',channel:'No YouTube channel was found for that account.'}
 const lookup=/^lookup-([a-z]+)-(\d{3})$/.exec(status)
 const reasons={channel:'Google could not find a linked YouTube channel. Create or select one on the same Google account and try again.',service:'Google reports the service is disabled for this OAuth project. Check the project selected in Google Cloud and allow time for recent changes to take effect.',scope:'Google reports insufficient permission. Reconnect and grant both channel read access and uploads.',quota:'Google reports a quota or rate limit. Check Google Cloud quotas before retrying.',auth:'Google rejected the access token. Reconnect your account.',denied:'Google denied access to the channel. Confirm that the selected account owns an active channel and that its organization allows access.',temporary:'Google’s servers did not respond successfully. Try again shortly.',blocked:'YouTube restricted access to this account or channel. Review the channel in YouTube Studio.',unexpected:'Google could not complete the channel lookup. Verify the selected channel and retry.'}
 if(lookup)msg[status]='Channel lookup · HTTP '+lookup[2]+' · '+(reasons[lookup[1]]||reasons.unexpected)
 const link=status==='channel'||lookup?.[1]==='channel'?'<a href="https://www.youtube.com/channel_switcher" target="_blank" rel="noopener">Choose or create a YouTube channel ↗</a>':''
 show('YouTube','<div class="stack"><p>'+esc(msg[status]||'Sign-in expired or failed. Start again from Connections.')+'</p>'+link+'<div>'+B(status==='connected'?'Open videos':'Close',status==='connected'?'go:Videos':'close','primary')+'</div></div>')
}

function ytDefaults(s){
 const notes=(s.notes||'').split(/\r?\n/)
 const field=k=>notes.find(x=>x.startsWith('YouTube '+k+':'))?.split(':').slice(1).join(':').trim()
 const title=(field('title')||s.title.replace(/ · cut$/,'')).slice(0,100)
 let description,hashtags
 if(s.id==='pilot'){
  description='When floodwater rises, fire ants grab onto each other to form a living raft. How do the ants underneath breathe? Look closely at the tiny pockets of air.'
  hashtags='#FireAnts #AnimalSurvival #NatureFacts #Shorts'
 }else if(s.media?.endsWith('Why-the-tiny-table.mp4')){
  description='That tiny plastic table keeps the pizza box from stealing your cheese. But who ordered the chairs?'
  hashtags='#Pizza #PizzaSaver #FoodFacts #Comedy #Shorts'
 }else{
  description=(s.script||'').replace(/[<>]/g,'').replace(/\s+/g,' ').trim().split(/(?<=[.!?])\s+/).slice(0,2).join(' ').slice(0,400)||title+' — an animated story from Plot Glitch.'
  const words=title.match(/[\p{L}\p{N}]+/gu)||[]
  const topics=[...new Set(words.filter(w=>w.length>2&&!/^(how|why|what|who|are|was|does|did|the|and|from|this|that|when|where|which|can|you|your|would|could|with|into|for|they|their|have|happens|really|ever|about|there|these|our)$/i.test(w)).map(w=>'#'+w[0].toUpperCase()+w.slice(1)))]
  hashtags=[...topics.slice(0,3),'#Animation','#Shorts'].join(' ')
 }
 if(s.longform)return {title,description:(field('description')||description)+(s.chapters?'\n\n'+s.chapters:''),hashtags:(field('hashtags')||hashtags).replace(/#Shorts\b/ig,'').trim()}
 return {title,description:field('description')||description,hashtags:field('hashtags')||hashtags}
}
