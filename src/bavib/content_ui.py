# 52A no standalone recovery secret; 53C/55A send/receive custody yes, no exchange path, no NFT-use transfer
# 54A local unsigned simulation first; signature only final submission. 56A enrollment/storage/BAV UI.
from dataclasses import dataclass,field
import hashlib,math,time
from .pricing import quote_usd

CHUNK=262144
def simulate_unsigned(action): return {"action":action,"unsigned":True,"local":True,"signature_exposed":False}
def storage_quote(gb,years=1):
 if years != 1: raise ValueError("only the ruled one-year term is supported")
 return quote_usd(gb)["annual_usd"]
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
# 61A enroll minimum 10: at least 3 Body, 2 Device, 2 Context
def enrollment_ok(counts):
 return sum(counts.values())>=10 and counts.get("body",0)>=3 and counts.get("device",0)>=2 and counts.get("context",0)>=2
# 63A grace90 export-only90 then deletion eligible; recovery core never lapses
def file_state(days_overdue):
 return "grace" if days_overdue<=90 else "export_only" if days_overdue<=180 else "deletion_eligible"
RECOVERY_CORE_LAPSES=False
