"""Two local stdio MCP services. No arbitrary file, shell or Blender code tools."""
from mcp.server.fastmcp import FastMCP
from pathlib import Path
import os,json,sys,urllib.request,subprocess,uuid,contextlib,shutil
P=Path(__file__).resolve().parent
D=P.parents[1]/'work'
jobs=Path(os.getenv('COLONY_JOBS',P.parent/'Renders'))
mode=sys.argv[1]
m=FastMCP('colony-'+mode)
def template():
 return json.loads((P/'ants.json').read_text())
def plan_for(raw):
 rows=json.loads(raw) if raw else template()
 if not isinstance(rows,list) or not 1<=len(rows)<=24:raise ValueError('Use 1 to 24 shots')
 for r in rows:
  if not isinstance(r,list) or len(r)!=3 or not all(isinstance(x,str) and x.strip() for x in r) or r[0] not in [x[0] for x in template()] or len(r[1])>21 or len(r[2])>260:raise ValueError('Expected [scene ID, label <=21 characters, spoken line <=260 characters]')
 return rows
def job():
 p=jobs/uuid.uuid4().hex[:12];p.mkdir(parents=True)
 return p
def execute(p,args):
 with (p/'log.txt').open('w') as log:
  result=subprocess.run(args,cwd=P,stdout=log,stderr=subprocess.STDOUT,timeout=900)
 if result.returncode:raise RuntimeError((p/'log.txt').read_text()[-750:])
if mode=='story':
 @m.tool()
 def draft_story(topic:str)->str:
  """Use the local Ollama Qwen model to brainstorm a short science story. Check factual claims before production."""
  if len(topic)>1000:raise ValueError('Keep the brief under 1000 characters')
  payload=dict(model=os.getenv('COLONY_MODEL','qwen3.5:2b'),prompt='Write a vivid second-person science story about '+topic+'. Return only six short narration lines. Open with danger, explain the mechanism, finish with a memorable payoff. No invented numbers.',think=False,stream=False,options={'num_predict':360})
  req=urllib.request.Request(os.getenv('COLONY_OLLAMA','http://127.0.0.1:11434')+'/api/generate',json.dumps(payload).encode(),{'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=180) as res:return json.load(res)['response']
 @m.tool()
 def narrate(text:str)->str:
  """Render a short English line (up to 260 characters) to a local Kokoro WAV."""
  if not 0<len(text.strip())<=len(text)<=260:raise ValueError('Provide a short line')
  from voice import speak
  with contextlib.redirect_stdout(sys.stderr):f=speak([['demo','',text]])[0]
  return str(shutil.copy(f,job()/'voice.wav'))
elif mode=='film':
 @m.tool()
 def shot_template()->str:
  """Get the editable ant episode as JSON rows of scene ID, title, narration. Only these twelve visual templates are supported."""
  return json.dumps(template(),ensure_ascii=False)
 @m.tool()
 def render_episode(plan_json:str='',storyboard_only:bool=True)->str:
  """Render a contact sheet or a narrated ant episode from shot_template JSON. Blank uses the default. Each run creates a new folder."""
  rows=plan_for(plan_json);p=job();f=p/'shots.json';f.write_text(json.dumps(rows))
  dest=p/('preview.jpg' if storyboard_only else 'episode.mp4')
  execute(p,[sys.executable,str(P/'film.py'),str(f),str(dest)]+(['--preview'] if storyboard_only else []))
  return str(dest)
 @m.tool()
 def rebuild_ant()->str:
  """Regenerate the 24 Blender walk-cycle images and a new project copy from the procedural model."""
  p=job()
  execute(p,[os.getenv('COLONY_BLENDER',str(D/'blender/bin/python')),str(P/'ant.py'),str(p)])
  for f in p.glob('ant??.png'):shutil.copy(f,D/f.name)
  return str(p/'Worker.blend')
 @m.tool()
 def inspect_render(job_id:str)->str:
  """Read FFprobe stream details for an episode by its 12-character render folder ID."""
  if len(job_id)!=12 or any(c not in '0123456789abcdef' for c in job_id):raise ValueError('Invalid job')
  return subprocess.check_output([shutil.which('ffprobe') or '/usr/local/bin/ffprobe','-v','error','-show_entries','stream=codec_name,width,height,duration','-of','json',str(jobs/job_id/'episode.mp4')],text=True)
else:raise ValueError('Choose story or film')
if __name__=='__main__':m.run()
