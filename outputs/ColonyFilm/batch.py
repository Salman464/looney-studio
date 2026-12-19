"""Run a date's illustrated plans. Pass one folder per short with shots.json and sets.json."""
import sys,subprocess,json,os,shutil
from pathlib import Path
from datetime import date
P=Path(__file__).resolve().parent
def make(folder):
 src=Path(folder).resolve()
 plan=json.loads((src/'shots.json').read_text())
 assert all(len(row)==3 and all(isinstance(s,str) and s.strip() for s in row) for row in plan)
 out=P.parent/'Daily'/date.today().isoformat()/src.name
 out.mkdir(parents=True,exist_ok=True)
 if (out/'final.mp4').exists():
  print('Already delivered',out);return
 if shutil.disk_usage(out).free < 1_000_000_000:raise OSError('Low disk space')
 studio=P.parent/'Studio'
 prefs=json.loads((studio/'data/direction.json').read_text())
 seconds=prefs['seconds']
 if not (src/'sets.json').exists():raise ValueError('Create sets.json as described in ColonyFilm/README.md')
 (src/'meter.json').unlink(missing_ok=True)
 (src/'stage.json').unlink(missing_ok=True)
 (src/'active.render').write_text(str(os.getpid()))
 try:
  subprocess.run([sys.executable,'-I',str(studio/'production.py'),str(seconds),'short','new',prefs.get('renderer','illustrated')],cwd=src,check=True)
  (src/'final.mp4').replace(src/'cut.mp4')
 finally:(src/'active.render').unlink(missing_ok=True)
 subprocess.run([sys.executable,str(P/'review.py'),str(src/'cut.mp4')],check=True)
 for ext in ['json','jpg','mp4']:shutil.copy2(src/('cut.'+ext),out/('final.'+ext))
 print(out)
if __name__=='__main__':
 errors=[]
 for f in sys.argv[1:]:
  try:make(f)
  except Exception as e:print(f,e);errors.append(f)
 if errors:sys.exit(1)
