"""Optional host timer entry point. Queue three review drafts, never publish."""
import json,os,datetime,httpx
from pathlib import Path
from zoneinfo import ZoneInfo
data=Path(__file__).parent/'data'
date=datetime.datetime.now(ZoneInfo('Asia/Karachi')).date()
prefs=json.loads((data/'direction.json').read_text())
mix=prefs['mix'] if prefs['mode']=='Rotate' else [prefs['mode']]
with httpx.Client(base_url='http://127.0.0.1:8787',headers={'X-Colony':'1'},trust_env=False,timeout=30) as client:
 for i in range(3):
  stamp=data/f'.daily-{date}-{i}'
  if stamp.exists():continue
  try:stamp.touch(exist_ok=False)
  except FileExistsError:continue
  style=mix[(date.toordinal()*3+i)%len(mix)]
  response=client.post('/make/create',data=dict(source='idea',format='short',renderer=prefs.get('renderer','illustrated'),seconds=prefs['seconds'],style=style,brief=prefs['brief']+' Create an original short about '+['a household object','an animal','a daily routine'][i]+f'. Edition {date}.'))
  if response.status_code==400:
   stamp.unlink()
  response.raise_for_status()
  stamp.write_text(response.json()['id'])
