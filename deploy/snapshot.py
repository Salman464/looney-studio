"""Copy an idle Mac library into a fresh state folder. Never overwrite an installation."""
from pathlib import Path
import sqlite3,shutil,os,sys,contextlib
os.umask(0o077)
root=Path(__file__).resolve().parents[1]
out=root/'outputs'
data=out/'Studio/data'
target=Path(sys.argv[1]).resolve()
if target.is_relative_to(out):sys.exit('Choose a directory outside outputs.')
with contextlib.closing(sqlite3.connect((data/'studio.sqlite').as_uri()+'?mode=ro',uri=True)) as src:
 if src.execute("select 1 from jobs where status in ('Running','Queued')").fetchone() or src.execute("select 1 from yt_posts where status='Uploading'").fetchone() or any((root/'work/daily').glob('*/*/active.render')):
  sys.exit('Wait for jobs and transfers to finish.')
 target.mkdir(mode=0o700)
 def skip(folder,files):
  return [f for f in files if (Path(folder)/f).is_symlink() or f.startswith(('studio.sqlite','.youtube.enc'))]
 shutil.copytree(data,target/'data',ignore=skip)
 for name in ['Daily','Renders']:
  if (out/name).is_dir():shutil.copytree(out/name,target/name,ignore=skip)
  else:(target/name).mkdir()
 for name in ['Fire-Ants.mp4','Fire-Ants.jpg']:
  if (out/name).is_file():shutil.copy2(out/name,target/'data'/name)
 with contextlib.closing(sqlite3.connect(target/'data/studio.sqlite')) as dst:
  src.backup(dst)
  assert dst.execute('pragma integrity_check').fetchone()==('ok',)
  for (rel,) in dst.execute("select media from stories where media is not null and media!=''"):
   prefix,sub=rel.split('/',1)
   file=target/'data'/sub if prefix=='data' or sub=='Fire-Ants.mp4' else target/sub
   if not file.is_file():sys.exit('Missing media. Check the original library before moving.')
print('Verified SQLite and story media. Keep this snapshot private.')
