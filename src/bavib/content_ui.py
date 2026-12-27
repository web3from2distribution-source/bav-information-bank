# 52A no standalone recovery secret; 53C/55A send/receive custody yes, no exchange path, no NFT-use transfer
# 54A local unsigned simulation first; signature only final submission. 56A enrollment/storage/BAV UI.
from dataclasses import dataclass,field
import hashlib,math,time
CHUNK=262144; PRICE=0.45
def simulate_unsigned(action): return {"action":action,"unsigned":True,"local":True,"signature_exposed":False}
def storage_quote(gb,years=1): return round(gb*PRICE*years,6)
@dataclass
class Upload:
 account:str; name:str; size:int; chunks:dict=field(default_factory=dict); trashed:bool=False; version:int=1
 @property
 def total(self): return max(1,math.ceil(self.size/CHUNK))
 def put(self,i,data):
  assert 0<=i<self.total and len(data)<=CHUNK
  self.chunks[i]=hashlib.sha256(data).hexdigest(); return self.missing()
 def missing(self): return [i for i in range(self.total) if i not in self.chunks]
 def complete(self): return not self.missing()
 def resume_token(self): return {"account":self.account,"missing":self.missing(),"version":self.version}
@dataclass
class SharingPermit:
 owner:str; recipient:str; file_id:str; expiry:int; max_downloads:int; used:int=0; revoked:bool=False
 def use(self,now=None):
  now=int(time.time()) if now is None else now
  if self.revoked or now>self.expiry or self.used>=self.max_downloads: raise PermissionError("permit bound exceeded")
  self.used+=1; return simulate_unsigned("download")
def enrollment_gate(enrolled): return {"can_create_vault":bool(enrolled),"can_fund":bool(enrolled),"can_store":bool(enrolled)}
PREVIEW=False; DOWNLOAD_ONLY=True; SEND_RECEIVE_CUSTODY=True
