"""Headless single-account OAuth store. The encryption key is mounted separately."""
import os,tempfile
from pathlib import Path
from cryptography.fernet import Fernet

class ContainerVault:
 def __init__(self):
  self.path=Path(os.getenv('COLONY_DATA',Path(__file__).parent/'data'))/'.youtube.enc'
  self.cipher=Fernet(Path(os.environ['COLONY_VAULT_KEY']).read_bytes().strip())
 def set_password(self,service,name,value):
  with tempfile.NamedTemporaryFile(dir=self.path.parent,delete=False) as f:
   f.write(self.cipher.encrypt(value.encode()))
  os.replace(f.name,self.path)
 def get_password(self,service,name):
  if self.path.exists():return self.cipher.decrypt(self.path.read_bytes()).decode()
 def delete_password(self,service,name):
  self.path.unlink(missing_ok=True)
