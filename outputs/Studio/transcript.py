"""Extract speech locally. No downloads or cloud transcription."""
import sys,json
from faster_whisper import WhisperModel
model=WhisperModel(sys.argv[1],device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
parts,_=model.transcribe(sys.argv[2],beam_size=2,condition_on_previous_text=False,vad_filter=True)
print(json.dumps([[round(p.start,1),round(p.end,1),p.text.strip()] for p in parts]))
