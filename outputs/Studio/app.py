"""Colony Studio. Private single-user loopback server."""
from pathlib import Path
from datetime import datetime,date
from zoneinfo import ZoneInfo
import asyncio,json,os,sys,uuid,sqlite3,subprocess,shutil,platform,re,contextlib
import httpx,uvicorn
from starlette.applications import Starlette
from starlette.responses import JSONResponse,FileResponse,Response
from starlette.routing import Route,Mount
from starlette.staticfiles import StaticFiles
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
P=Path(__file__).resolve().parent
O=P.parent
D=O.parent/'work'
C=O/'ColonyFilm'
DATA=Path(os.getenv('COLONY_DATA',P/'data')).resolve()
DATA.mkdir(exist_ok=True,parents=True)
if not (DATA/"direction.json").exists() and (P/"default-direction.json").is_file():shutil.copyfile(P/"default-direction.json",DATA/"direction.json")
ZONE=ZoneInfo(os.getenv('TZ_STUDIO','Asia/Karachi'))
PORT=int(os.getenv('PORT','8787'))
REMOTE=int(os.getenv('COLONY_REMOTE_PORT','18788'))
BASE=f'http://127.0.0.1:{REMOTE}'
tools={'story':['draft_story','narrate'],'film':['shot_template','render_episode','inspect_render','rebuild_ant']}
def now():return datetime.now(ZONE).isoformat(timespec='seconds')
def uid():return uuid.uuid4().hex[:16]
def db(sql,args=()):
 with contextlib.closing(sqlite3.connect(DATA/'studio.sqlite',timeout=10)) as con:
  con.row_factory=sqlite3.Row
  with con:return [dict(x) for x in con.execute(sql,args)]
for schema in ['stories(id text primary key,title text,script text,created text,status text,media text,source text unique,notes text)','uploads(id text primary key,story text,platform text,day text,url text,views integer,likes integer,comments integer)','jobs(id text primary key,story text,tool text,created text,status text,result text)','settings(key text primary key,val text)']:
 db('create table if not exists '+schema)
db("update jobs set status='Failed',result='Server restarted. Please retry.' where status in ('Queued','Running')")
def remote(mode):return bool(db('select * from settings where key=? and val=?',(mode,'remote')))
def schedule():
 import tomllib
 try:
  f=Path.home()/'.codex/automations/3a70cc1c-8b3b-4fab-8897-927c8c98e086/automation.toml'
  item=tomllib.loads(f.read_text())
  hh=re.search('BYHOUR=(\\d+)',item['rrule'])[1]
  mm=re.search('BYMINUTE=(\\d+)',item['rrule'])[1]
  return dict(status=item['status'],time=datetime.strptime(hh+':'+mm,'%H:%M').strftime('%I:%M %p').lstrip('0'))
 except Exception:return dict(status='Unknown',time='Check Codex')
def prefs():
 f=DATA/'direction.json'
 return {'renderer':'illustrated',**json.loads(f.read_text())} if f.exists() else dict(renderer='illustrated',mode='Rotate',seconds=12,reference='https://www.instagram.com/reel/DfZBJdPIlzD/',brief='Start with a visual mystery. Give a real explanation, then an unexpected visual punchline.',mix=['Informative','Absurd comedy','Dark humor','Brainrot'])
def template():return json.loads((C/'ants.json').read_text())
if not (DATA/'direction.json').exists():(DATA/'direction.json').write_text(json.dumps(prefs(),indent=2))
def scan():
 for f in [O/'Fire-Ants.mp4',*sorted((O/'Daily').glob('*/*/*.mp4')),*sorted((O/'Renders').glob('*/episode.mp4'))]:
  if not f.is_file() or not f.resolve().is_relative_to(O):continue
  rel=str(f.relative_to(O))
  if db('select id from stories where source=?',(rel,)):continue
  pilot=f.parent==O
  script='';notes='';title='How fire ants survive floods' if pilot else f.parent.name.replace('-',' ').title()
  src=C/'ants.json' if pilot else f.parent/'shots.json'
  if not src.exists():src=D/'daily'/f.parent.parent.name/f.parent.name/'shots.json'
  try:script='\n'.join(r[2] for r in json.loads(src.read_text()))
  except Exception:pass
  if (f.parent/'story.json').exists():
   try:
    extra=json.loads((f.parent/'story.json').read_text());title=extra['title'];notes=extra['notes']
   except Exception:pass
  if pilot:notes=(O/'Pilot-review.md').read_text()
  stamp=datetime.fromtimestamp(f.stat().st_mtime,ZONE).isoformat(timespec='seconds')
  db('insert or ignore into stories values(?,?,?,?,?,?,?,?)',('pilot' if pilot else uid(),title,script,stamp,'In review','out/'+rel,rel,notes))
def location(rel):
 prefix,_,sub=rel.partition('/')
 root={'out':O,'data':DATA}.get(prefix)
 if not root:return
 if prefix=='out' and sub in ('Fire-Ants.mp4','Fire-Ants.jpg') and (DATA/sub).is_file():root=DATA
 f=(root/sub).resolve()
 if f.is_relative_to(root) and f.suffix in ['.mp4','.jpg','.wav','.blend','.png'] and f.is_file():return f
async def asset(req):
 f=location(req.path_params['path'])
 return FileResponse(f,filename=f.name if f.suffix=='.blend' else None) if f else Response(status_code=404)
from youtube import YouTube
yt=YouTube(db,location,ZONE,PORT,DATA)
import time,progress
stats={'next':0,'at':None,'error':False}
async def sync_stats():
 if not yt.account() or yt.lock.locked() or time.time()<stats['next']:return
 stats['next']=time.time()+300
 try:
  rows=db("select p.video from yt_posts p join uploads u on u.id=p.id where p.channel=? and p.video<>'' and u.platform='YouTube'",(yt.account()['id'],))
  if not rows:return
  async with yt.lock,yt.http() as c:
   headers=await yt.refresh(c)
   for i in range(0,len(rows),50):
    ids=','.join(x['video'] for x in rows[i:i+50])
    r=await yt.counted('videos.list',c.get,'https://www.googleapis.com/youtube/v3/videos',params={'part':'statistics','id':ids},headers=headers)
    r.raise_for_status()
    for item in r.json()['items']:
     v=item.get('statistics',{})
     values=[int(v[k]) if k in v else None for k in ('viewCount','likeCount','commentCount')]
     db("update uploads set views=coalesce(?,views),likes=coalesce(?,likes),comments=coalesce(?,comments) where platform='YouTube' and id in (select id from yt_posts where video=? and channel=?)",(*values,item['id'],yt.account()['id']))
  stats.update(at=now(),error=False)
 except Exception:stats.update(error=True)
def daily_renders():
 rows=[]
 for flag in (D/'daily').glob('*/*/active.render'):
  try:
   pid=int(flag.read_text())
   if pid<=0:continue
   os.kill(pid,0)
   row=dict(result='Daily · '+flag.parent.name,daily=True)
   f=flag.with_name('meter.json')
   if f.is_file():
    n,total,elapsed=json.loads(f.read_text())
    row['meter']=dict(done=n,total=total,eta=round(elapsed*(total-n)/n))
   row.update(id='daily-'+str(pid),status='Running',tool='create_video',trace=dict(seconds=prefs()['seconds'],renderer=prefs()['renderer'],**progress.snapshot(flag.parent)))
   rows.append(row)
  except (OSError,ValueError,TypeError,ArithmeticError):pass
 return rows
async def state(req):
 if time.time()>=stats['next'] and not yt.lock.locked() and yt.account():
  task=asyncio.create_task(sync_stats());pending.add(task);task.add_done_callback(pending.discard)
 scan()
 return JSONResponse(dict(direct=direct.state(),dailyRenders=daily_renders(),generation=creator.meters(),workflows=creator.workflows(),stats=stats,youtube=yt.state(),schedule=schedule(),direction=prefs(),stories=db('select s.*,coalesce(c.family,s.id) family,c.label,c.chapters,c.longform from stories s left join cuts c on s.id=c.id order by s.created desc,s.rowid desc'),uploads=db('select * from uploads order by day desc,rowid desc'),jobs=db('select * from jobs order by created desc,rowid desc limit 50'),today=now()[:10],modes={k:remote(k) for k in tools},port=REMOTE,host=platform.system()+' · '+platform.machine(),zone=str(ZONE),scenes=template()))
def valid(cond,msg):
 if not cond:raise ValueError(msg)
async def local(mode,tool,args):
 params=StdioServerParameters(command=sys.executable,args=[str(C/'server.py'),mode],env={'COLONY_JOBS':str(DATA/'jobs'),**{k:v for k,v in os.environ.items() if k.startswith('COLONY_') and k in ['COLONY_FONT','COLONY_OLLAMA','COLONY_MODEL','COLONY_BLENDER']}})
 async with stdio_client(params) as (r,w):
  async with ClientSession(r,w) as s:
   await s.initialize()
   if tool=='list':return [t.name for t in (await s.list_tools()).tools]
   result=await s.call_tool(tool,args)
   val=result.content[0].text
   valid(not result.isError,val[:350])
   if tool in ['render_episode','narrate','rebuild_ant']:
    f=Path(val).resolve()
    valid(f.is_relative_to(DATA/'jobs') and f.is_file(),'Missing output')
    dest=DATA/(uid()+f.suffix)
    if f.suffix=='.mp4':
     check=await asyncio.create_subprocess_exec(sys.executable,str(C/'review.py'),str(f),stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.STDOUT)
     info=(await check.communicate())[0]
     valid(check.returncode==0,'Review flagged this render. '+info.decode()[-260:])
    shutil.copyfile(f,dest)
    return 'data/'+dest.name
   return val
async def call(mode,tool,args,use_remote):
 if not use_remote:return await local(mode,tool,args)
 async with httpx.AsyncClient(timeout=960,trust_env=False) as c:
  res=await c.post(BASE+'/worker',json=dict(mode=mode,tool=tool,args=args),headers={'X-Colony':'1'})
  obj=res.json();valid('result' in obj,obj.get('error','Remote worker error'))
  val=obj['result']
  if tool in ['render_episode','rebuild_ant','narrate']:
   valid(re.fullmatch(r'data/[a-f0-9]{16}\.(mp4|jpg|wav|blend)',val),'Unexpected worker output')
   r=await c.get(BASE+'/asset/'+val);r.raise_for_status()
   dest=DATA/(uid()+Path(val).suffix);dest.write_bytes(r.content);val='data/'+dest.name
  return val
def why(exc):
 while getattr(exc,'exceptions',None):exc=exc.exceptions[0]
 return (str(exc) or type(exc).__name__)[:420]
async def health(mode):
 names=await asyncio.wait_for(local(mode,'list',{}),20)
 info={mode+' MCP':(', '.join(names),set(tools[mode])<=set(names))}
 if mode=='story':
  model=os.getenv('COLONY_MODEL','qwen3.5:2b')
  try:
   async with httpx.AsyncClient(timeout=3,trust_env=False) as c:
    models=(await c.get(os.getenv('COLONY_OLLAMA','http://127.0.0.1:11434')+'/api/tags')).json()['models']
    ok=model in [m['name'] for m in models]
  except Exception:ok=False
  info['Ollama']=(model,ok);info['Kokoro']=('English · af_heart',all((D/f).exists() for f in ['kokoro.onnx','voices.bin']))
 else:
  info['Blender']=('Python engine · ant walk cycle',Path(os.getenv('COLONY_BLENDER',D/'blender/bin/python')).exists() and (D/'ant00.png').exists())
  info['FFmpeg']=('Encoding and quality checks',all(shutil.which(n) is not None for n in ('ffprobe','ffmpeg')))
 return info
lock=asyncio.Lock()
pending=set()
async def run(j,s,mode,tool,args,use_remote):
 async with lock:
  db("update jobs set status='Running' where id=?",(j,))
  try:
   val=await asyncio.wait_for(call(mode,tool,args,use_remote),1000)
   if tool=='render_episode' and val.endswith('.mp4'):
    row=db('select * from stories where id=?',(s,))[0]
    db('insert into stories values(?,?,?,?,?,?,?,?)',(uid(),row['title']+' · cut','\n'.join(r[2] for r in json.loads(args['plan_json'])),now(),'In review',val,None,''))
   status='Done'
  except Exception as e:status='Failed';val=why(e)
  db('update jobs set status=?,result=? where id=?',(status,val,j))
async def api(req):
 x=await req.json();action=req.path_params.get('action');mode=x.get('mode','story');t=x.get('tool','');s=x.get('story','')
 valid(action=='settings' or mode in tools,'Unknown service')
 if req.url.path=='/worker':
  if t=='health':return JSONResponse(await health(mode))
  valid(t in tools[mode],'Unknown tool')
  async with lock:return JSONResponse({'result':await local(mode,t,x['args'])})
 if action=='direct':
  direct.save(x)
  return JSONResponse({'ok':True})
 if action=='check':
  if x.get('remote'):
   async with httpx.AsyncClient(timeout=25,trust_env=False) as c:
    res=await c.post(BASE+'/worker',json=dict(mode=mode,tool='health'),headers={'X-Colony':'1'})
    info=res.json();valid(mode+' MCP' in info,'Worker unavailable')
  else:info=await health(mode)
  if x.get('save'):db('insert or replace into settings values(?,?)',(mode,'remote' if x.get('remote') else 'local'))
  return JSONResponse(info)
 if action=='settings':
  x.setdefault('renderer',prefs()['renderer'])
  valid(x['renderer'] in ('illustrated','blender'),'Unknown visual style')
  valid(x['seconds'] in [10,12,15,20,30],'Unknown duration')
  modes=['Informative','Absurd comedy','Dark humor','Brainrot','What if?']
  valid(x['mode'] in modes+['Rotate'] and x['mix'] and all(m in modes for m in x['mix']),'Choose at least one style')
  valid(len(x['brief'])<=1200 and (not x['reference'] or x['reference'].startswith('https://')),'Use an HTTPS reference')
  f=DATA/'direction.json';tmp=f.with_suffix('.tmp')
  tmp.write_text(json.dumps({k:x[k] for k in ['seconds','mode','brief','mix','reference','renderer']},indent=2));tmp.replace(f)
  return JSONResponse({'ok':True})
 if action=='save':
  title=x['title'].strip();valid(0<len(title)<=150,'Enter a title')
  if s:
   valid(x['status'] in ['Draft','In review','Approved','Archived'],'Invalid status')
   db('update stories set title=?,script=?,status=?,notes=? where id=?',(title,x['script'],x['status'],x['notes'],s))
  else:
   s=uid();db('insert into stories values(?,?,?,?,?,?,?,?)',(s,title,x['script'],now(),'Draft','',None,x.get('notes','')))
  return JSONResponse({'id':s})
 if action=='upload':
  valid(db('select id from stories where id=?',(s,)),'Choose a story')
  valid(x['platform'] in ('Instagram','YouTube'),'Choose a platform')
  valid(date.fromisoformat(x['day'])<=datetime.now(ZONE).date(),'Use an upload date up to today')
  valid(not x['url'] or x['url'].startswith('https://'),'Use an HTTPS link')
  stats=[int(x[k] or 0) for k in ('views','likes','comments')]
  valid(min(stats)>=0,'Counts cannot be negative')
  db('insert or replace into uploads values(?,?,?,?,?,?,?,?)',(x.get('id') or uid(),s,x['platform'],x['day'],x['url'],*stats))
 elif action=='remove':db('delete from uploads where id=?',(x['id'],))
 elif action=='job':
  valid(t in tools[mode],'Unknown tool')
  j=uid();args=x.get('args',{})
  if t=='render_episode':valid(db('select id from stories where id=?',(s,)),'Save the story first')
  db('insert into jobs values(?,?,?,?,?,?)',(j,s,t,now(),'Queued',''))
  task=asyncio.create_task(run(j,s,mode,t,args,remote(mode)));pending.add(task);task.add_done_callback(pending.discard)
  return JSONResponse({'id':j})
 else:raise ValueError('Unknown action')
 return JSONResponse({'ok':True})
from limits import Limits
meters=Limits(db,yt,ZONE,DATA,remote)
meters.local()
async def index(req):return FileResponse(P/'static/index.html')
from create import Creator
import versions
versions.init(db)
creator=Creator(db,DATA,location,now,lock)
from weekly import Weekly
weekly=Weekly(db,creator,yt,PORT)
from direct import Direct
direct=Direct(db,creator,weekly,yt,prefs,PORT,ZONE)
app=Starlette(lifespan=direct.lifespan,routes=[Route('/weekly',weekly.api,methods=['POST']),Route('/make/{op}',creator.api,methods=['POST']),Route('/limits',meters.route,methods=['GET','POST']),Route('/youtube/{op}',yt.route,methods=['GET','POST']),Route('/',index),Route('/state',state),Route('/asset/{path:path}',asset),Route('/worker',api,methods=['POST']),Route('/api/{action}',api,methods=['POST']),Mount('/static',StaticFiles(directory=P/'static'))])
from starlette.middleware.base import BaseHTTPMiddleware
async def guard(req,next):
 host=req.headers.get('host','')
 if host not in [f'127.0.0.1:{PORT}',f'localhost:{PORT}'] or (req.method=='POST' and (req.headers.get('x-colony')!='1' or req.headers.get('origin','http://'+host)!='http://'+host)):return Response(status_code=403)
 try:r=await next(req)
 except Exception as e:return JSONResponse({'error':why(e)},status_code=400)
 r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
 r.headers['Referrer-Policy']='no-referrer'
 r.headers['Cache-Control']='no-store'
 return r
app.add_middleware(BaseHTTPMiddleware,dispatch=guard)
if __name__=='__main__':uvicorn.run(app,host=os.getenv('COLONY_BIND','127.0.0.1'),port=PORT,access_log=False)
