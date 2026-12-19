import json,sys,re,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'ColonyFilm'))
from voice import speak
import soundfile as sf
script,voice,marks,seconds=json.loads(Path('lines.json').read_text())
lines=[s.strip() for s in re.split(r'\n+|(?<=[.!?])\s+',script) if s.strip()]
files=speak([(i,'',s) for i,s in enumerate(lines)],voice)
length=sum(sf.info(f).duration for f in files)
speed=length/seconds
if not .60<=speed<=1.55:raise ValueError('Check narration length')
Path('clips.txt').write_text(''.join("file '"+f+"'\n" for f in files))
subprocess.run(['ffmpeg','-v','error','-f','concat','-safe','0','-i','clips.txt','-af',f'atempo={speed},apad','-t',str(seconds),'dub.wav'],check=True)
