"""Opt-in local daily timer. One durable claim per wall-clock minute."""
import asyncio, json, uuid, httpx, logging
from datetime import datetime
from contextlib import asynccontextmanager, suppress

class Direct:
 def __init__(self,db,creator,weekly,yt,prefs,port,zone):
  self.db,self.creator,self.weekly,self.yt=db,creator,weekly,yt
  self.prefs,self.port,self.zone=prefs,port,zone
  self.active=None
  db('create table if not exists direct_runs(slot text primary key, job text, status text)')
  db("update direct_runs set status='Interrupted · check Videos and YouTube Studio' where status in ('Rendering','Uploading')")
 def config(self):
  rows=self.db("select val from settings where key='direct_timer'")
  return json.loads(rows[0]['val']) if rows else dict(enabled=False,times=['09:00','14:00','20:00'])
 def state(self):
  return dict(self.config(),runs=self.db('select * from direct_runs order by slot desc limit 6'))
 def save(self,x):
  enabled=x.get('enabled') is True
  times=sorted(t for t in x.get('times',[]) if t)
  if len(times)>3 or len(times)!=len(set(times)) or any(datetime.strptime(t,'%H:%M').strftime('%H:%M')!=t for t in times):
   raise ValueError('Choose up to three distinct times')
  if enabled:
   if not times:raise ValueError('Set a start time')
   account=self.yt.account()
   if not account or x.get('channel')!=account['id'] or x.get('confirm') is not True:raise ValueError('Confirm the connected channel')
   if any(x.get(k) not in ('yes','no') for k in ('kids','synthetic')):raise ValueError('Answer both disclosure questions')
  cfg=dict(enabled=enabled,times=times,channel=x.get('channel'),kids=x.get('kids'),synthetic=x.get('synthetic'),revision=uuid.uuid4().hex)
  self.db("insert or replace into settings values('direct_timer',?)",(json.dumps(cfg),))
 def tick(self,now):
  cfg=self.config()
  if not cfg['enabled'] or now.strftime('%H:%M') not in cfg['times']:return
  slot=now.strftime('%Y-%m-%d %H:%M')
  if not self.db("insert or ignore into direct_runs values(?,'','Rendering') returning slot",(slot,)):return
  if self.creator.tasks or self.weekly.busy() or (self.active and not self.active.done()):
   self.status(slot,'Skipped · Studio busy')
   return
  self.active=asyncio.create_task(self.run(slot,cfg,now))
 def status(self,slot,msg):
  self.db('update direct_runs set status=? where slot=?',(msg,slot))
 async def run(self,slot,cfg,now):
  try:
   if (self.yt.account() or {}).get('id')!=cfg['channel']:
    self.status(slot,'Skipped · reconnect original channel')
    return
   p=self.prefs()
   styles=p['mix'] if p['mode']=='Rotate' else [p['mode']]
   index=now.toordinal()*len(cfg['times'])+cfg['times'].index(slot[-5:])
   recent=self.db('select title from stories order by rowid desc limit 10')
   brief=p['brief']+' Make one original self-contained Short. Edition '+slot+'. Avoid repeating these titles or topics: '+json.dumps([r['title'] for r in recent])
   async with httpx.AsyncClient(trust_env=False) as client:
    res=await client.post(f'http://127.0.0.1:{self.port}/make/create',headers={'X-Colony':'1'},data=dict(source='idea',format='short',renderer=p['renderer'],seconds=str(p['seconds']),style=styles[index%len(styles)],brief=brief))
    res.raise_for_status()
    job=res.json()['id']
   self.db('update direct_runs set job=? where slot=?',(job,slot))
   while job in self.creator.tasks:await asyncio.sleep(2)
   rows=self.db("select s.title from jobs j join stories s on s.id=j.story where j.id=? and j.status='Done'",(job,))
   if not rows:
    self.status(slot,'Generation failed · see Activity')
    return
   async with self.yt.lock:
    if self.config()!=cfg or self.db("select id from yt_posts where story=?",(job,)):
     self.status(slot,'Auto-upload skipped · check Videos')
     return
    self.status(slot,'Uploading')
    result=await self.yt.upload(dict(channel=cfg['channel'],story=job,title=rows[0]['title'],kids=cfg['kids'],synthetic=cfg['synthetic'],visibility='public',request=str(uuid.uuid4()),confirm=True))
    self.status(slot,result['status'])
  except Exception:
   self.status(slot,'Stopped · check Activity and YouTube Studio')
 @asynccontextmanager
 async def lifespan(self,app):
  async def loop():
   while True:
    try:self.tick(datetime.now(self.zone))
    except Exception:logging.exception('Direct timer failed')
    await asyncio.sleep(10)
  timer=asyncio.create_task(loop())
  try:yield
  finally:
   for task in (timer,self.active):
    if task:
     task.cancel()
     with suppress(asyncio.CancelledError):await task
