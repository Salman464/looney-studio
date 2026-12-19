"""Small, atomic progress snapshots. No prompts, paths or credentials in the API."""
import json,time,os,tempfile
from pathlib import Path

class Reporter:
 def __init__(self):
  self.state={'marks':{}}
 def mark(self,stage,done=0,total=0):
  self.state['marks'].setdefault(stage,time.time())
  if total:self.state['lines']=[done,total]
  try:
   with tempfile.NamedTemporaryFile(mode='w',dir='.',delete=False) as tmp:
    json.dump(self.state,tmp)
   os.replace(tmp.name,'stage.json')
  except OSError:pass

def snapshot(folder):
 result={'marks':{}}
 try:
  p=folder/'stage.json'
  if p.is_symlink() or not p.is_file() or p.stat().st_size>512:return result
  state=json.loads(p.read_text())
  for stage in ['voice','render','encode']:
   stamp=state['marks'].get(stage)
   if isinstance(stamp,(float,int)) and 0<stamp<=time.time()+1:result['marks'][stage]=stamp
  if state.get('revision') in (1,2):result['revision']=state['revision']
  done,total=state.get('lines',[0,0])
  if type(done)==type(total)==int and 0<=done<=total<=10000 and total:result['lines']=[done,total]
 except (KeyError,ValueError,TypeError,OSError,AttributeError):pass
 return result
