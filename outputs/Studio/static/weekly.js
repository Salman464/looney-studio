let weekStart,weekTimer
async function weekly(x={op:'get'}){
 clearTimeout(weekTimer)
 if(!weekStart){
  let d=new Date(S.today+'T00:00Z')
  d.setUTCDate(d.getUTCDate()+7-(d.getUTCDay()+6)%7)
  weekStart=d.toISOString().slice(0,10)
 }
 const el=document.querySelector('#weekly')
 if(!el)return
 try{
 el.inert=true
 const res=await fetch('/weekly',{method:'POST',headers:{'X-Colony':'1','Content-Type':'application/json'},body:JSON.stringify({...x,start:weekStart})})
 const w=await res.json()
 if(!res.ok)throw Error(w.error)
 if(w.start!==weekStart||!el.isConnected)return
 if(!w.busy||!el.children.length||w.rows.some(r=>r.state==='Done'&&!S.stories.some(s=>s.id===r.job)))S=await api()
 if(!el.isConnected)return
 const rows=w.rows,a=S.youtube.account,selected=rows.filter(r=>r.selected&&!r.post)
 const disabled=w.busy?'disabled':''
 const done=rows.filter(r=>r.state==='Done').length
 const card=(r,i)=>{
 const s=S.stories.find(t=>t.id===r.job)
 const lock=w.busy||r.post?'disabled':''
 return '<article class="card stack"><div class="spread"><input aria-label="Release time" style="width:110px" type="time" value="'+esc(r.time)+'" '+lock+'><b>'+esc(r.post?.status||r.state)+'</b></div>'+
 (s?'<button class="btn" data-play="'+i+'">▶ Review</button><b>'+esc(s.title)+'</b>':'<textarea rows="6" '+disabled+'>'+esc(r.idea)+'</textarea>')+
 '<p>'+esc(r.error)+'</p><label><input style="width:auto" type="checkbox" '+(r.selected?'checked ':'')+(s?lock:'disabled')+'> '+(r.post?'Submitted':'Include in queue')+'</label></article>'
 }
 el.innerHTML='<div class="card stack"><div class="row"><button class="btn" id="prevWeek">←</button><b>'+w.start+' – '+rows[20].day+' · '+esc(S.zone)+'</b><button class="btn" id="nextWeek">→</button></div><div class="spread"><b>'+done+'/21 rendered · '+selected.length+' selected · '+rows.filter(r=>r.post?.status==='Scheduled').length+' scheduled</b>'+
 (w.busy?w.mode==='upload'?'<span>Uploading to YouTube…</span>':'<span>Batch running · <button class="btn" id="pauseWeek">Pause generation</button></span>':done<21?'<button class="btn primary" id="generateWeek">Generate remaining '+(21-done)+'</button>':'')+'</div><p>'+esc(w.note||'Review each Short and tick the ones to publish. Keep Studio running until all uploads say Scheduled.')+'</p></div>'+
 Array.from({length:7},(_,i)=>'<h2>'+fmt(rows[i*3].day,{weekday:'long',month:'short',day:'numeric'})+'</h2><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(245px,100%),1fr));gap:14px">'+rows.slice(i*3,i*3+3).map((r,j)=>card(r,i*3+j)).join('')+'</div>').join('')+
 '<section class="card stack"><h2>'+esc(a?'Schedule on '+a.title:'Connect YouTube in Connections')+'</h2><p>Apply both answers to all selected videos. Submit separate batches if answers differ.</p>'+['Made for kids?','Realistic altered or synthetic content?'].map(q=>'<label>'+q+' <select><option value="">Choose</option><option value="yes">Yes</option><option value="no">No</option></select></label>').join('')+'<button class="btn primary" id="uploadWeek" '+(!a||!selected.length?'disabled':disabled)+'>Upload & schedule '+selected.length+'</button></section>'
 const on=(id,fn)=>{let b=el.querySelector('#'+id);if(b)b.onclick=fn}
 for(let n of [-7,7])on(n<0?'prevWeek':'nextWeek',()=>{weekStart=new Date(Date.parse(w.start)+86400000*n).toISOString().slice(0,10);weekly()})
 const cards=[...el.querySelectorAll('article')]
 cards.forEach((c,i)=>{
 let r=rows[i],b=c.querySelector('[data-play]')
 if(b)b.onclick=()=>player(S.stories.find(s=>s.id===r.job))
 c.onchange=e=>{if(e.target.tagName==='INPUT')weekly({op:'edit',i,job:r.job,time:c.querySelector('input').value,selected:c.querySelector('[type=checkbox]').checked,ideas:ideas()})}
 })
 const ideas=()=>cards.map((c,i)=>c.querySelector('textarea')?.value||rows[i].idea)
 on('generateWeek',()=>weekly({op:'generate',ideas:ideas()}))
 on('pauseWeek',()=>weekly({op:'stop'}))
 on('uploadWeek',()=>{
 let [kids,synthetic]=[...el.querySelectorAll('select')].map(t=>t.value)
 if(!kids||!synthetic)return toast('Answer both questions first')
 let list=selected.map(r=>[r.job,r.day+'T'+r.time,S.stories.find(s=>s.id===r.job).title])
 if(confirm('Schedule publicly on '+a.title+' · '+S.zone+'?\n'+list.map(t=>t.slice(1).join('  ')).join('\n')))weekly({op:'upload',channel:a.id,kids,synthetic,confirm:list})
 })
 if(w.busy)weekTimer=setTimeout(()=>{if(page==='Weekly'&&!modal.open)weekly();else if(page==='Weekly')weekTimer=setTimeout(()=>weekly(),5000)},5000)
 }catch(e){toast(e.message)}finally{el.inert=false}
}
