from pathlib import Path
import os,sys,json,hashlib
import numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
D=Path(__file__).resolve().parents[2]/'work'
def speak(script,voice='af_heart',progress=None,natural=False):
    model=None
    result=[]
    for scene,label,line in script:
        f=D/(hashlib.sha256( (('natural-v1:' if natural else '')+voice+line).encode()).hexdigest()[:20]+'.wav')
        if not f.exists():
            if line.strip():
                if model is None:model=Kokoro(str(D/'kokoro.onnx'),str(D/'voices.bin'))
                a,sr=model.create(line,voice=voice,speed=1.0 if natural else 1.04,lang='en-us')
            else:
                # A silent action beat still needs audio samples for the shot timeline.
                a,sr=np.zeros(19100),24000
            assert sr==24000
            if natural:
                active=np.flatnonzero(np.abs(a)>.001)
                if not active.size:raise ValueError('No speech in narration')
                # Preserve soft consonants and internal breaths. Bound only edge silence.
                a=a[max(0,active[0]-720):active[-1]+1441]
                sf.write(f,np.r_[np.zeros(240),a,np.zeros(720)],sr)
            else:
                sf.write(f,np.r_[np.zeros(2400),a,np.zeros(8500)],sr)
        result.append(str(f))
        if progress:progress(len(result),len(script))
        print(scene,round(sf.info(f).duration,2),flush=True)
    return result
if __name__=='__main__':speak(json.loads(Path(__file__).with_name('ants.json').read_text()))
