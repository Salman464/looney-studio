"""Offline verification inside a disposable instance of the built image."""
import os,sys,tempfile,subprocess,json,asyncio
from pathlib import Path
root=Path('/studio')
sys.path.insert(0,str(root/'outputs/Studio'))
with tempfile.TemporaryDirectory() as tmp:
 os.environ.update(COLONY_DATA=tmp,COLONY_VAULT_KEY=tmp+'/key')
 from cryptography.fernet import Fernet
 Path(tmp+'/key').write_bytes(Fernet.generate_key())
 from container_vault import ContainerVault
 store=ContainerVault()
 store.set_password('','','sample')
 assert store.get_password('','')=='sample'
 store.delete_password('','')
 import app
 from httpx import AsyncClient,ASGITransport
 async def probe():
  async with AsyncClient(transport=ASGITransport(app=app.app),base_url='http://127.0.0.1:8787') as client:
   for path in ('/','/state','/static/app.js'):
    assert (await client.get(path)).status_code==200,path
   assert not (await client.get('/state')).json()['direct']['enabled']
   week=(await client.post('/weekly',headers={'X-Colony':'1'},json={'op':'get','start':'2026-12-21'})).json()
   assert len(week['rows'])==21 and not week['busy']
   assert (await client.post('/make/create')).status_code==403
 asyncio.run(probe())
 from faster_whisper import WhisperModel
 WhisperModel('work/whisper-tiny',device='cpu',compute_type='int8',local_files_only=True)
 sys.path.insert(0,str(root/'outputs/ColonyFilm'))
 import voice
 assert Path(voice.speak([['test','','The light came on.']])[0]).is_file()
 os.chdir(tmp)
 Path('timeline.json').write_text(json.dumps(dict(size=[108,192],shots=[['test',0,2,'Light']])))
 obj=dict(shape='ball',scale=[.4]*3,color='ffcc55')
 Path('sets.json').write_text(json.dumps(dict(test=dict(sky='334455',camera=[0,-5,2],target=[0,0,1],objects=[dict(obj,at=[0,0,i]) for i in range(3)]))))
 subprocess.run([root/'work/blender/bin/python','-I',root/'outputs/Studio/stage.py'],check=True,stdout=subprocess.DEVNULL)
 assert Path('replacement.mp4').stat().st_size>0
 print('Studio, vault, transcription model, voice, Blender and FFmpeg passed.')
