"""Read-only provider checks. Cache only numeric quota fields and plan labels."""
from datetime import datetime,timedelta,timezone
from zoneinfo import ZoneInfo
from pathlib import Path
import asyncio,json,os,shutil,time,uuid,math
from starlette.responses import JSONResponse

PACIFIC=ZoneInfo('America/Los_Angeles')
def executable(name):
 return shutil.which(name) or next((str(p/name) for p in (Path('/usr/local/bin'),Path('/opt/homebrew/bin'),Path.home()/'.local/bin') if (p/name).is_file()),None)

async def cli(args,fn,timeout):
 exe=executable(args[0])
 if not exe:raise RuntimeError()
 p=await asyncio.create_subprocess_exec(exe,*args[1:],stdin=asyncio.subprocess.PIPE,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL,limit=2**20)
 try:return await asyncio.wait_for(fn(p),timeout)
 finally:
  if p.returncode is None:
   try:p.terminate()
   except ProcessLookupError:pass
   try:await asyncio.wait_for(p.wait(),1.5)
   except asyncio.TimeoutError:
    p.kill();await p.wait()

def plan(value):
 return value.replace('_',' ').title() if isinstance(value,str) and value.replace('_','').isalnum() and len(value)<45 else None

async def codex(p):
 async def send(method,i,params):
  msg={'method':method}
  if params is not None:msg['params']=params
  if i:msg['id']=i
  p.stdin.write(json.dumps(msg).encode()+b'\n');await p.stdin.drain()
  if i:
   while line:=await p.stdout.readline():
    obj=json.loads(line)
    if obj.get('id')==i:return obj['result']
   raise RuntimeError()
 await send('initialize',1,dict(clientInfo={'name':'colony_studio','version':'1.0'}))
 await send('initialized',None,None)
 r=await send('account/rateLimits/read',2,dict(excludeResetCreditDetails=True))
 core=r['rateLimits'];windows=[]
 pools=r.get('rateLimitsByLimitId') or {'codex':core}
 for key,pool in pools.items():
  if not pool:continue
  for k in ('primary','secondary'):
   m=pool.get(k)
   if m and m.get('usedPercent') is not None:
    windows.append(dict(label='' if key=='codex' else str(pool.get('limitName') or key)[:64],minutes=m.get('windowDurationMins'),used=float(m['usedPercent']),reset=m.get('resetsAt')))
 if not windows:raise RuntimeError()
 return dict(plan=plan(core.get('planType')),windows=windows,allowed=r.get('ordinaryUsageAllowed'))

async def claude(p):
 raw,_=await p.communicate()
 obj=json.loads(raw)
 return dict(connected=bool(obj.get('loggedIn')),plan=plan(obj.get('subscriptionType')))

class Limits:
 def __init__(self,db,yt,zone,root,remote):
  self.db,self.yt,self.zone,self.root,self.remote=db,yt,zone,root,remote
  self.locks={k:asyncio.Lock() for k in ('codex','claude')}
  self.recent={}
  db('create table if not exists limit_entries(id text primary key,name text,used real,cap real,unit text,reset integer,stamp integer)')
 def setting(self,key,default=None):
  r=self.db('select val from settings where key=?',('limit_'+key,))
  return json.loads(r[0]['val']) if r else default
 def save(self,key,value):
  self.db('insert or replace into settings values(?,?)',('limit_'+key,json.dumps(value)))
 async def check(self,name,force):
  async with self.locks[name]:
   cached=self.setting(name,{})
   if time.time()-self.recent.get(name,0)<(12 if force else 120):return cached
   try:
    if name=='codex':value=await cli(['codex','app-server'],codex,18)
    else:value=await cli(['claude','auth','status','--json'],claude,8)
    value.update(stamp=int(time.time()),failed=False)
   except Exception:value={**cached,'failed':True}
   self.recent[name]=time.time();self.save(name,value)
   return value
 def local(self):
  now=datetime.now(PACIFIC)
  start=now.replace(hour=0,minute=0,second=0,microsecond=0)
  counts={r['method']:r['n'] for r in self.db('select method,count(*) n from yt_calls where stamp>=? group by method',(start.timestamp(),))}
  yt=dict(connected=bool(self.yt.account()),counts=counts,reset=int((start+timedelta(days=1)).timestamp()),limits=self.setting('youtube',{}),since=self.setting('since'))
  if not yt['since']:
   yt['since']=int(time.time());self.save('since',yt['since'])
  disk=shutil.disk_usage(self.root)
  activity=self.db("select tool,count(*) n from jobs where created>=? and status='Done' group by tool",(datetime.now(self.zone).date().isoformat(),))
  return dict(yt=yt,disk=dict(total=disk.total,free=disk.free),tools={r['tool']:r['n'] for r in activity},workers={m:self.remote(m) for m in ('story','film')},entries=self.db('select * from limit_entries order by stamp desc'),now=int(time.time()))
 async def route(self,req):
  if req.method=='POST':
   x=await req.json();key=x.get('id') or uuid.uuid4().hex
   if x.get('remove'):self.db('delete from limit_entries where id=?',(key,))
   elif x.get('youtube'):
    vals={k:int(x[k]) for k in ('upload','read','search') if x.get(k)}
    if any(n<1 or n>10**10 for n in vals.values()):raise ValueError('Enter positive daily limits.')
    self.save('youtube',vals)
   else:
    name=x['name'].strip();unit=x['unit'].strip();used=float(x['used']);cap=float(x['cap'])
    reset=int(x['reset']) if x.get('reset') else None
    if not (0<len(name)<=55 and 0<len(unit)<=18 and 0<=used<=10**12 and 0<cap<=10**12 and (not reset or time.time()<reset<4102444800)):raise ValueError('Check the service, usage and future reset time.')
    self.db('insert or replace into limit_entries values(?,?,?,?,?,?,?)',(key,name,used,cap,unit,reset,int(time.time())))
   return JSONResponse(dict(ok=True))
  k=req.query_params.get('service')
  if k in self.locks:return JSONResponse(await self.check(k,req.query_params.get('force')=='1'))
  return JSONResponse({**self.local(),**{k:self.setting(k,{}) for k in self.locks}})
