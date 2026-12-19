import asyncio,json,uuid,httpx,shutil,subprocess
from pathlib import Path
from datetime import date,timedelta,datetime
from starlette.responses import JSONResponse
from youtube import metadata

class Weekly:
 def __init__(self,db,creator,yt,port):
  self.db,self.creator,self.yt,self.port=db,creator,yt,port
  self.task=None
  self.note=''
  self.mode=''
 def save(self,w):
  self.db('insert or replace into settings values(?,?)',('weekly/'+w['start'],json.dumps(w)))
 def view(self,w):
  for r in w['rows']:
   j=self.db('select status,result from jobs where id=?',(r.get('job'),))
   r['state']=j[0]['status'] if j else 'Waiting'
   r['error']=j[0]['result'] if j and r['state']=='Failed' else ''
   p=self.db("select status,video from yt_posts where story=? and status!='Failed' order by rowid desc limit 1",(r.get('job'),))
   r['post']=p[0] if p else None
  return dict(w,busy=self.busy(),note=self.note,mode=self.mode)
 def busy(self):return self.task is not None and not self.task.done()
 async def generate(self,w):
  async with httpx.AsyncClient(trust_env=False) as client:
   for r in w['rows']:
    if r['state']=='Done' or r['post']:continue
    while self.creator.tasks:await asyncio.sleep(2)
    data=dict(source='idea',style='Auto',seconds='20',renderer='illustrated',brief=r['idea']+' Keep the exact title before the em dash including part number if supplied. Make an original vertical animated short with expressive action and natural narration.')
    idx=w['rows'].index(r)
    if idx%3==2:
     first=w['rows'][idx-2]
     script=self.db('select title,script from stories where id=?',(first.get('job'),))
     if not script:continue
     data['brief']+=' Match this Part 1 and resolve it. Use the same series title with Part 2. '+str(script[0])
    if idx%3==0:data['brief']+=' End on an unresolved cliffhanger. No punchline or resolution yet. Include Part 1 in title.'
    res=await client.post(f'http://127.0.0.1:{self.port}/make/create',headers={'X-Colony':'1'},data=data)
    if res.status_code!=200:raise ValueError(res.json().get('error','Cannot start render'))
    r.update(job=res.json()['id'],selected=False)
    self.save(w)
    while r['job'] in self.creator.tasks:await asyncio.sleep(2)
 async def publish(self,items):
  async with self.yt.lock:
   for item in items:
    result=await self.yt.upload(item)
    if result['status']!='Scheduled':raise ValueError('Verify the release in YouTube Studio before continuing.')
 def launch(self,coro):
  self.note=''
  async def run():
   awake=None
   try:
    if shutil.which('caffeinate'):
     awake=subprocess.Popen(['caffeinate','-i'])
    await coro
   except Exception as e:self.note=str(e)[:300]
   finally:
    if awake:awake.terminate()
  self.task=asyncio.create_task(run())
 async def api(self,req):
  x=await req.json()
  start=date.fromisoformat(x['start'])
  if start.weekday()!=0:raise ValueError('Choose a Monday')
  key=start.isoformat()
  saved=self.db('select val from settings where key=?',('weekly/'+key,))
  ideas=['The Elevator Under the Ocean | Part 1 — Pip, a yellow raincoat mouse, presses B in a red elevator. Fish drift past the window. At the seabed a tiny diver knocks from outside holding Pip’s missing key. End as the door opens.', 'A Cloud on a Leash — A snail walks a pet storm cloud. Every time it rains he slides faster until the cloud has to chase him.', 'The Elevator Under the Ocean | Part 2 — Pip the yellow raincoat mouse opens the red elevator underwater. The tiny diver with his key is a hermit crab. The key winds a toy ocean in a snow globe. Pull back to reveal Pip inside.', 'The Moon Has a Zipper | Part 1 — A teal moth tugs a brass zipper down the moon. The sky starts leaking daylight and a huge sleepy eye opens behind it.', "The World's Worst Camouflage — A pink chameleon hides perfectly against a flamingo until the flamingo lifts one leg. He improvises with a pink umbrella.", 'The Moon Has a Zipper | Part 2 — The teal moth discovers the eye behind the unzipped moon belongs to a sleeping giant wearing the sky as a sleep mask. Zip it shut to bring back night.', 'The Last Train to Yesterday | Part 1 — A red fox boards a clockwork train to save a dropped ice cream. Time reverses but an older fox blocks his seat with a warning.', 'The Sandwich That Fought Back — A pickle uses a toothpick as a lever to launch a sandwich out of a lunchbox, directly into a picnic basket.', 'The Last Train to Yesterday | Part 2 — Older red fox stops his younger self catching a falling ice cream. The scoop lands on a lonely hedgehog’s birthday cone. Now they share a sundae every year.', 'The Snowman Inside the Fridge | Part 1 — A purple penguin discovers a tiny snowman inside his fridge frantically building a wall against a glowing orange crack.', 'The Gift That Wrapped Itself — A roll of wrapping paper swallows a present, a table, then the room. A cat claims the only empty box.', 'The Snowman Inside the Fridge | Part 2 — Purple penguin follows the orange glow through the snowman’s ice wall. A fridge bulb stays on when closed. A pea wedges the switch. The snowman opens a ski resort.', 'The Bell Nobody Rang | Part 1 — A white rabbit finds a silent gold bell in a snowy forest. Every shake makes a distant mountain jump closer. It has ears.', 'Reindeer Driving Test — A tiny reindeer parallel parks a sleigh on a chimney. His proud examiner slides down the chimney with the clipboard.', 'The Bell Nobody Rang | Part 2 — White rabbit shakes the silent gold bell. The snowy mountain unfolds into a giant lost puppy. The bell belongs on its collar. One shake buries the forest in snow.', 'A Door in My Shadow | Part 1 — An orange kitten spots a blue door in her shadow. A black paw pushes out a drawing of the sun crossed out. Sunset begins.', 'The Bubble That Refused to Pop — A frog tries a cactus and a pin on a stubborn bubble. It politely splits into two smaller frogs’ helmets.', 'A Door in My Shadow | Part 2 — Orange kitten’s shadow door vanishes at sunset trapping the black paw. She switches on a lamp. A shadow kitten emerges carrying a surprise birthday cake with glowing candles.', 'The Lighthouse in a Puddle | Part 1 — A green duck sees a miniature lighthouse flashing in a drying puddle. A paper boat circles the tower with a tiny copy of him aboard.', 'A Very Small Earthquake — An ant seismologist tracks rhythmic quakes to a sleeping beetle snoring under the city. A leaf pillow saves the skyline.', 'The Lighthouse in a Puddle | Part 2 — Green duck pours water into the shrinking puddle to rescue his paper boat double. Rain falls on his own head. Above the clouds an even bigger duck tips a watering can.'] if key=='2026-12-21' else [
   f"Invent a fresh {theme} short for {start+timedelta(days=i)}. {beat}" for i,theme in enumerate(['underwater detective','tiny space chef','runaway clock','forest magician','sky pirates','robot gardener','dream railway']) for beat in ('Begin a two-part mystery. Specify hero, setting and cliffhanger.','Standalone absurd visual gag with an unexpected payoff.','Resolve the morning mystery with a twist.')]
  w=json.loads(saved[0]['val']) if saved else dict(start=key,rows=[dict(idea=b,selected=False,time=['09:00','14:00','20:00'][i%3],day=str(start+timedelta(days=i//3))) for i,b in enumerate(ideas)])
  self.view(w)
  op=x.get('op')
  if op=='get':return JSONResponse(self.view(w))
  if self.busy() and op!='stop':raise ValueError('Wait for the batch to finish')
  if op=='stop':
   if self.busy() and self.mode=='generate':self.task.cancel();self.note='Paused after current render'
  elif op=='generate':
   if self.creator.tasks:raise ValueError('Wait for the current render')
   for r,b in zip(w['rows'],x['ideas'],strict=True):
    if r['state']!='Done':
     if not b.strip():raise ValueError('Fill every idea')
     r['idea']=b.strip()
   self.save(w);self.mode=op;self.launch(self.generate(w))
  elif op=='edit':
   for other,b in zip(w['rows'],x['ideas'],strict=True):
    if other['state']!='Done':other['idea']=b
   r=w['rows'][int(x['i'])]
   if r['post'] or r.get('job')!=x.get('job'):raise ValueError('Refresh queue')
   datetime.strptime(x['time'],'%H:%M')
   r.update(time=x['time'],selected=bool(x['selected'] and r['state']=='Done'))
   self.save(w)
  elif op=='upload':
   items=[]
   if self.yt.lock.locked():raise ValueError('YouTube busy')
   for r in w['rows']:
    if not r['selected'] or r['post']:continue
    s=self.db('select title from stories where id=?',(r['job'],))[0]
    item=dict(story=r['job'],title=s['title'],channel=x['channel'],kids=x['kids'],synthetic=x['synthetic'],visibility='schedule',publish=r['day']+'T'+r['time'],request=str(uuid.uuid4()),confirm=True)
    metadata(item,self.yt.zone)
    items.append(item)
   if not items or x['confirm']!=[[a['story'],a['publish'],a['title']] for a in items]:raise ValueError('Refresh and confirm the selection')
   if len(set(a['publish'] for a in items))!=len(items):raise ValueError('Choose distinct times')
   for a in items:
    if any(r['post'] and r['day']+'T'+r['time']==a['publish'] for r in w['rows']):raise ValueError('That slot was already submitted')
   self.mode=op;self.launch(self.publish(items))
  return JSONResponse(self.view(w))
