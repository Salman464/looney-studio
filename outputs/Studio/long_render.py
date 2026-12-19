"""Run inside the isolated production directory with the authored scenes."""
import time
begin=time.monotonic()
import json, subprocess, sys
from pathlib import Path
import soundfile as sf
import voice, scenes
plan=json.loads(Path('shots.json').read_text())
target=int(sys.argv[1])
from progress import Reporter
report=Reporter()
report.mark('voice',0,len(plan))
from pacing import window
if not plan or any(not row[2].strip() for row in plan):raise ValueError('Give every shot meaningful narration.')
paths=voice.speak(plan,natural=True,progress=lambda n,total:report.mark('voice',n,total))
dur=[sf.info(p).duration for p in paths]
low,high=window(target,True)
if not low<=sum(dur)<=high:raise ValueError(f'Revise the story and actions. Natural speech is {sum(dur):.1f}s. Aim for {low} to {high}s.')
total=round(sum(dur)*30)
Path('list.txt').write_text(''.join("file '"+Path(p).name+"'\n" for p in paths))
cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-f','concat','-i','list.txt','-af','highpass=f=65,loudnorm=I=-16:TP=-1.5:LRA=9','-ar','48000','-c:a','aac','-b:a','192k','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','final.mp4']
start=0
elapsed=0
chapters=[]
report.mark('render')
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
 for i,((key,chapter,line),d) in enumerate(zip(plan,dur)):
  if chapter:chapters.append([start//30,chapter])
  elapsed+=d
  end=round(elapsed*30)
  for frame in range(start,end):
   img=scenes.draw(key,(frame-start)/max(1,end-start-1),frame/30).convert('RGB')
   assert img.size==(1920,1080)
   proc.stdin.write(img.tobytes())
   if frame%12==0 or frame+1==total:Path('meter.json').write_text(json.dumps([frame+1,total,time.monotonic()-begin]))
  start=end
 report.mark('encode')
if proc.returncode:sys.exit(1)
Path('chapters.json').write_text(json.dumps(chapters))
