"""Decode and check a vertical short, emit its storyboard and review statistics."""
import subprocess as sp,json,sys,re,shutil
from pathlib import Path
def run(*args):
 return sp.run(args,check=True,stdout=sp.PIPE,stderr=sp.STDOUT,text=True).stdout
def inspect(path):
 p=Path(path).resolve()
 info=json.loads(run(shutil.which('ffprobe') or '/usr/local/bin/ffprobe','-v','error','-show_streams','-of','json',str(p)))
 v=next(s for s in info['streams'] if s['codec_type']=='video')
 a=next(s for s in info['streams'] if s['codec_type']=='audio')
 sec=float(v['duration']);drift=abs(sec-float(a['duration']))
 tool=shutil.which('ffmpeg') or '/usr/local/bin/ffmpeg'
 log=run(tool,'-hide_banner','-nostats','-xerror','-i',str(p),'-vf','blackdetect=d=0.4:pix_th=0.05,freezedetect=n=-55dB:d=2','-af','silencedetect=n=-45dB:d=2,volumedetect','-f','null','-')
 events=[s.split(']')[-1].strip() for s in log.splitlines() if any(x in s for x in ('black_start','freeze_start','silence_start'))]
 levels=dict(re.findall(r'(mean_volume|max_volume): ([-.\dinf]+) dB',log))
 if v['height']*9!=v['width']*16 or v['width']<720 or drift>.12 or v['codec_name']!='h264' or a['codec_name']!='aac':events.append('Check format and sync')
 if float(levels['mean_volume']) < -32 or float(levels['max_volume'])>=0:events.append('Check audio levels')
 run(tool,'-loglevel','error','-y','-i',str(p),'-vf',f'fps=12/{sec},scale=270:480,tile=4x3','-frames:v','1',str(p.with_suffix('.jpg')))
 report=dict(duration=sec,drift=drift,dimensions=[v['width'],v['height']],audio=levels,flags=events)
 p.with_suffix('.json').write_text(json.dumps(report,indent=2))
 print(report)
 if events:sys.exit(1)
if __name__=='__main__':
 for f in sys.argv[1:]:inspect(f)
