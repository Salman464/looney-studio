"""Google OAuth and user-initiated YouTube publishing. Never log Google payloads."""
import socket, asyncio, base64, hashlib, json, os, re, secrets, time, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit, parse_qs
import httpx
from starlette.responses import JSONResponse, RedirectResponse

AUTH='https://accounts.google.com/o/oauth2/v2/auth'
TOKEN='https://oauth2.googleapis.com/token'
API='https://www.googleapis.com/youtube/v3/'
UPLOAD='https://www.googleapis.com/upload/youtube/v3/videos'
SCOPES='https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly'
class Issue(Exception):pass
def require(ok,message):
 if not ok:raise Issue(message)
def client():
 try:
  path=Path(os.getenv('COLONY_YOUTUBE_CLIENT',Path.home()/'Library'/'Application Support'/'Colony Studio'/'youtube-client.json')).expanduser()
  obj=json.loads(path.read_text())
  kind='installed' if 'installed' in obj else 'web'
  item=obj[kind]
  if not item.get('client_id') or not item.get('client_secret'):raise ValueError()
  return kind,item
 except Exception:raise Issue('Google OAuth client file unavailable or invalid. Check COLONY_YOUTUBE_CLIENT on the server.') from None
def vault():
 if sys.platform=='linux' and os.getenv('COLONY_VAULT_KEY'):
  from container_vault import ContainerVault
  return ContainerVault()
 if sys.platform=='darwin':
  from keyring.backends.macOS import Keyring
  return Keyring()
 from keyring.backends.SecretService import Keyring
 return Keyring()
def clean(x):return x.strip() if isinstance(x,str) else ''
def metadata(x,zone):
 title=clean(x.get('title'));description=clean(x.get('description'))
 tags={}
 for h in re.split(r'[,\s]+',clean(x.get('hashtags'))):
  if not h:continue
  tag=h.lstrip('#')
  require(re.fullmatch(r'\w+',tag),'Separate hashtags with spaces or commas. Use letters, numbers or underscores.')
  tags.setdefault(tag.casefold(),'#'+tag)
 description='\n\n'.join(filter(None,[description,' '.join(tags.values())]))
 require(0<len(title)<=100 and not re.search(r'[<>]',title),'Title must be 1–100 characters without angle brackets.')
 require(len(description.encode())<=5000 and not re.search(r'[<>]',description),'Description with hashtags must fit 5,000 UTF-8 bytes without angle brackets.')
 vis=x.get('visibility')
 require(vis in ['private','public','unlisted','schedule'],'Choose a visibility.')
 require(x.get('kids') in ['yes','no'] and x.get('synthetic') in ['yes','no'],'Answer the audience and altered content questions.')
 status=dict(privacyStatus='private' if vis=='schedule' else vis,selfDeclaredMadeForKids=x['kids']=='yes',containsSyntheticMedia=x['synthetic']=='yes')
 if vis=='schedule':
  try:
   wall=datetime.strptime(x['publish'],'%Y-%m-%dT%H:%M')
   chosen=wall.replace(tzinfo=zone)
   utc=chosen.astimezone(timezone.utc)
  except Exception:raise Issue('Choose a valid publication date and time.') from None
  require(utc.astimezone(zone).replace(tzinfo=None)==wall and chosen.utcoffset()==chosen.replace(fold=1).utcoffset(),'Choose an unambiguous time outside the daylight saving change.')
  require(utc>datetime.now(timezone.utc),'Choose a future time. Past dates can cause immediate publication.')
  status['publishAt']=utc.isoformat(timespec='seconds').replace('+00:00','Z')
 return {'snippet':{'title':title,'description':description},'status':status}

def channel_error(response):
 try:
  error=response.json()['error']
  reasons={a.get('reason') for a in error.get('errors',[])+error.get('details',[]) if isinstance(a,dict)}
 except Exception:reasons=set()
 for code,group in {
  'channel':('youtubeSignupRequired','channelNotFound','accountNotLinked','noLinkedYouTubeAccount'),
  'service':('accessNotConfigured','SERVICE_DISABLED','API_DISABLED'),
  'scope':('insufficientPermissions','ACCESS_TOKEN_SCOPE_INSUFFICIENT'),
  'quota':('quotaExceeded','dailyLimitExceeded','rateLimitExceeded','userRateLimitExceeded','RATE_LIMIT_EXCEEDED'),
  'blocked':('channelSuspended','authenticatedUserAccountSuspended','youtubeAccountSuspended','accountDelegationForbidden'),
  'auth':('authError','invalidCredentials','UNAUTHENTICATED')
 }.items():
  if reasons.intersection(group):return code
 status=response.status_code
 return 'temporary' if status>=500 else {401:'auth',403:'denied',429:'quota'}.get(status,'unexpected')

def google(r):
 if 200<=r.status_code<300:return r.json()
 try:reason=r.json()['error']['errors'][0]['reason']
 except Exception:reason=''
 messages={'quotaExceeded':'YouTube API quota reached. Check your Google Cloud project.',
 'uploadLimitExceeded':'Your channel has reached its YouTube upload limit.',
 'accessNotConfigured':'Enable YouTube Data API v3 in your Google Cloud project.',
 'youtubeSignupRequired':'Create a YouTube channel for this Google account first.',
 'insufficientPermissions':'Reconnect YouTube and grant both requested permissions.',
 'invalidPublishAt':'YouTube rejected that publication time. Choose a later date.'}
 raise Issue(messages.get(reason,'Google rejected the request. Check channel permissions and API access (HTTP %s).'%r.status_code))

class YouTube:
 def __init__(self,db,location,zone,port,data):
  self.progress={}
  self.db=db;self.location=location;self.zone=zone
  self.callback=f'http://127.0.0.1:{port}/youtube/callback'
  self.service='Colony Studio YouTube '+hashlib.sha256(str(data).encode()).hexdigest()[:16]
  self.last_check=0;self.occupied=False;self.relay=None;self.redirect=self.callback;self.flows={};self.lock=asyncio.Lock()
  db('create table if not exists yt_calls(stamp integer,method text)')
  db('create table if not exists yt_posts(id text primary key,story text,channel text,video text,visibility text,release text,created text,status text)')
  db("update yt_posts set status='Check YouTube Studio' where status='Uploading'")
 async def counted(self,name,send,*args,**kwargs):
  self.db('insert into yt_calls values(?,?)',(int(time.time()),name))
  return await send(*args,**kwargs)
 def account(self):
  if sys.platform=='linux' and os.getenv('COLONY_VAULT_KEY'):
   try:
    if not vault().get_password(self.service,'refresh'):return None
   except Exception:return None
  rows=self.db("select val from settings where key='yt_account'")
  return json.loads(rows[0]['val']) if rows else None
 def candidates(self,kind,conf):
  if kind=='installed' or self.callback in conf.get('redirect_uris',[]):return [self.callback]
  out=[]
  for raw in conf.get('redirect_uris',[]):
   try:
    u=urlsplit(raw)
    if (u.scheme=='http' and u.hostname in ('localhost','127.0.0.1') and u.port and u.port>1023 and
        u.port!=urlsplit(self.callback).port and not u.username and not u.query and not u.fragment):out.append(raw)
   except Exception:continue
  return out
 async def forward(self,reader,writer):
  try:
   data=await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'),5)
   lines=data.decode('ascii').split('\r\n')
   method,target,_=lines[0].split()
   headers={k.lower():v.strip() for k,v in (h.split(':',1) for h in lines[1:] if ':' in h)}
   actual=urlsplit(target);expected=urlsplit(self.redirect)
   query=parse_qs(actual.query,max_num_fields=15)
   nonce=query.get('state',[''])[0]
   if method=='GET' and headers.get('host')==expected.netloc and actual.path==(expected.path or '/') and nonce in self.flows:
    params={k:query[k][0] for k in ('code','state','error') if k in query}
    location=self.callback+'?'+urlencode(params)
    writer.write(('HTTP/1.1 303 See Other\r\nLocation: '+location+'\r\nCache-Control: no-store\r\nReferrer-Policy: no-referrer\r\nContent-Length: 0\r\nConnection: close\r\n\r\n').encode())
   else:writer.write(b'HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n')
   await writer.drain()
  except Exception:pass
  finally:writer.close()
 def stop(self):
  if self.relay:self.relay.close()
  self.relay=None
 async def listen(self,kind,conf):
  self.stop()
  choices=self.candidates(kind,conf)
  if not choices or self.callback in choices:
   self.redirect=self.callback
   return
  for raw in choices:
   try:self.relay=await asyncio.start_server(self.forward,'127.0.0.1',urlsplit(raw).port,limit=16384)
   except OSError:continue
   self.redirect=raw
   asyncio.get_running_loop().call_later(600,self.relay.close)
   return
  self.redirect=self.callback
 def state(self):
  try:
   kind,conf=client();ready=True
   choices=self.candidates(kind,conf)
   needs=not choices
   if choices and self.callback not in choices and not (self.relay and self.relay.is_serving()):
    if time.monotonic()-self.last_check>10 or not self.last_check:
     self.last_check=time.monotonic();self.occupied=True
     for raw in choices:
      with socket.socket() as check:
       try:check.bind(('127.0.0.1',urlsplit(raw).port))
       except OSError:continue
       self.occupied=False
       break
    needs=self.occupied
  except Issue:ready=False;needs=False
  return dict(ready=ready,callback=self.callback,webSetup=needs,account=self.account(),busy=self.lock.locked(),posts=self.db('select * from yt_posts order by created desc'))
 def http(self):return httpx.AsyncClient(timeout=60,trust_env=False,follow_redirects=False)
 async def start(self,standard=False):
  kind,conf=client()
  if standard:self.stop();self.redirect=self.callback
  else:await self.listen(kind,conf)
  state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(64);cookie=secrets.token_urlsafe(32)
  self.flows.clear()
  self.flows[state]=(time.time()+600,verifier,cookie)
  challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
  query=dict(client_id=conf['client_id'],response_type='code',redirect_uri=self.redirect,scope=SCOPES,access_type='offline',prompt='consent select_account',state=state,code_challenge=challenge,code_challenge_method='S256')
  r=RedirectResponse(AUTH+'?'+urlencode(query),303)
  r.set_cookie('yt_flow',cookie,httponly=True,samesite='lax',max_age=600,path='/youtube/callback')
  return r
 async def authorize(self,req):
  q=req.query_params
  flow=self.flows.pop(q.get('state',''),None)
  require(flow and flow[0]>time.time() and secrets.compare_digest(flow[2],req.cookies.get('yt_flow','')),'Expired login')
  self.stop()
  if not q.get('code'):return 'cancelled'
  _,conf=client()
  async with self.http() as c:
   res=await c.post(TOKEN,data=dict(code=q['code'],client_id=conf['client_id'],client_secret=conf['client_secret'],redirect_uri=self.redirect,grant_type='authorization_code',code_verifier=flow[1]))
   if res.status_code!=200:return 'exchange'
   creds=res.json()
   if not creds.get('refresh_token') or not set(SCOPES.split()).issubset(set(creds.get('scope','').split())):return 'permission'
   for attempt in range(2):
    channels=await self.counted('channels.list',c.get,API+'channels',params={'part':'snippet','mine':'true'},headers={'Authorization':'Bearer '+creds['access_token']})
    if channels.status_code==200:break
    code=channel_error(channels)
    if attempt==0 and code in ('service','temporary'):
     await asyncio.sleep(2)
     continue
    return 'lookup-'+code+'-'+str(channels.status_code)
   items=channels.json().get('items',[])
   if not items:return 'channel'
   channel=items[0]
   try:await asyncio.to_thread(vault().set_password,self.service,'refresh',creds['refresh_token'])
   except Exception:return 'vault'
   self.db("insert or replace into settings values('yt_account',?)",(json.dumps({'id':channel['id'],'title':channel['snippet']['title']}),))
   self.flows.clear()
   return 'connected'
 async def refresh(self,c):
  _,conf=client()
  token=await asyncio.to_thread(vault().get_password,self.service,'refresh')
  require(token,'Reconnect YouTube to continue.')
  r=await c.post(TOKEN,data={'client_id':conf['client_id'],'client_secret':conf['client_secret'],'grant_type':'refresh_token','refresh_token':token})
  require(r.status_code==200,'Google access expired or was revoked. Reconnect YouTube.')
  return {'Authorization':'Bearer '+r.json()['access_token']}
 async def disconnect(self):
  store=vault()
  token=await asyncio.to_thread(store.get_password,self.service,'refresh')
  revoked=False
  if token:
   try:
    async with self.http() as c:revoked=(await c.post('https://oauth2.googleapis.com/revoke',data={'token':token})).status_code==200
   except httpx.HTTPError:pass
   await asyncio.to_thread(store.delete_password,self.service,'refresh')
  self.db("delete from settings where key='yt_account'")
  self.flows.clear()
  return dict(message='Disconnected.' if revoked else 'Removed locally. Check Google Account permissions to confirm revocation.')
 async def upload(self,x):
  channel=self.account()
  require(channel and x.get('channel')==channel['id'],'Connect and confirm the YouTube channel first.')
  rows=self.db('select media from stories where id=?',(x.get('story'),))
  path=rows and self.location(rows[0]['media'])
  require(path and path.suffix=='.mp4' and path.stat().st_size,'Choose an available MP4.')
  if x.get('visibility')=='schedule':
   require(not self.db('select id from cuts where id=? and longform=1',(x['story'],)),'Long videos are manual only.')
  story=x['story'];key=x.get('request','')
  require(re.fullmatch('[0-9a-f-]{36}',key),'Reopen the upload form.')
  require(not self.db('select id from yt_posts where id=?',(key,)),'Request already submitted. Check YouTube Studio.')
  require(x.get('confirm') is True,'Confirm the upload first.')
  body=metadata(x,self.zone)
  async with self.http() as c:
   auth=await self.refresh(c)
   mine=google(await self.counted('channels.list',c.get,API+'channels',params={'part':'id','mine':'true'},headers=auth))
   require(any(it['id']==channel['id'] for it in mine.get('items',[])),'Google returned a different channel. Reconnect YouTube.')
   size=path.stat().st_size
   body=metadata(x,self.zone)
   stamp=datetime.now(self.zone).isoformat(timespec='seconds')
   release=body['status'].get('publishAt','')
   self.db('insert into yt_posts values(?,?,?,?,?,?,?,?)',(key,story,channel['id'],'',x['visibility'],release,stamp,'Uploading'))
   self.progress[key]=0
   sent=False
   try:
    first=await self.counted('videos.insert',c.post,UPLOAD,params={'uploadType':'resumable','part':'snippet,status','notifySubscribers':str(x.get('notify') is True).lower()},headers={**auth,'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(size)},json=body)
    if first.status_code not in (200,201):google(first)
    url=first.headers['location'];p=urlsplit(url)
    require(p.scheme=='https' and (p.hostname=='googleapis.com' or (p.hostname or '').endswith('.googleapis.com')),'Unexpected upload destination.')
    metadata(x,self.zone)
    async def stream():
     with path.open('rb') as src:
      while block:=await asyncio.to_thread(src.read,128*1024):
       yield block
       self.progress[key]=min(99,src.tell()*100//size)
    sent=True
    final=await c.put(url,headers={**auth,'Content-Length':str(size),'Content-Type':'video/mp4'},content=stream(),timeout=600)
    video=google(final);vid=video['id']
    require(re.fullmatch(r'[\w-]+',vid),'Check YouTube Studio for the uploaded video.')
    status=video.get('status',{})
    if release and not status.get('publishAt'):
     try:
      result=google(await self.counted('videos.list',c.get,API+'videos',params={'part':'status','id':vid},headers=auth))
      status=result['items'][0]['status']
     except Exception:pass
    visibility=status.get('privacyStatus')
    outcome='Check YouTube Studio'
    if release:
     try:
      if visibility=='private' and datetime.fromisoformat(status['publishAt'])==datetime.fromisoformat(release):outcome='Scheduled'
     except Exception:pass
    elif visibility==x['visibility']:outcome=visibility.title()
    self.db('update yt_posts set video=?,status=? where id=?',(vid,outcome,key))
    self.db('insert or ignore into uploads values(?,?,?,?,?,?,?,?)',(key,story,'YouTube',stamp[:10],'https://www.youtube.com/watch?v='+vid,0,0,0))
    return dict(video=vid,status=outcome)
   except Exception:
    self.db('update yt_posts set status=? where id=?',('Check YouTube Studio' if sent else 'Failed',key))
    if sent:raise Issue('Upload result uncertain. Check YouTube Studio before retrying.') from None
    raise
   finally:self.progress.pop(key,None)
 async def route(self,req):
  op=req.path_params['op']
  if op=='progress' and req.method=='GET':
   return JSONResponse({'percent':self.progress.get(req.query_params.get('id'))})
  if op=='callback' and req.method=='GET':
   try:
    async with self.lock:result=await self.authorize(req)
   except Exception:result='error'
   r=RedirectResponse('/?youtube='+result+'#Connections',303)
   r.delete_cookie('yt_flow',path='/youtube/callback');return r
  try:
   if op=='start' and req.method=='GET':
    require(req.headers['host']==urlsplit(self.callback).netloc,'Open the dashboard on 127.0.0.1.')
    return await self.start(req.query_params.get('studio')=='1')
   require(req.method=='POST' and op in ['upload','disconnect'],'Unknown action.')
   require(not self.lock.locked(),'A YouTube action is already in progress.')
   async with self.lock:
    return JSONResponse(await self.disconnect() if op=='disconnect' else await self.upload(await req.json()))
  except Issue as e:return JSONResponse({'error':str(e)},status_code=400)
  except Exception:return JSONResponse({'error':'YouTube request failed. Check Google permissions, Keychain and network access.'},status_code=502)
