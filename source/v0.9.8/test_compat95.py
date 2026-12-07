"""Static checks using user-provided DLLs plus remapped synthetic process tests."""
import sys,hashlib,struct
from pathlib import Path
from compatibility import HASHES,NEW_RVAS,NEW_GUARDS,select_profile,exact_aob_diagnostics
from core import SIGS,TrainerError
from live import Live,EXTRA_SIGS
from teamlive import TEAM_SIGS,roster,energy
from teamcareer import TEAM_CAREER_SIGS,TeamCareer,file_key
from dayform import SIGS as DAY
from morale import SIGS as MORALE
from test_team import model
from test_career_auto import Memory,reject
from tempfile import TemporaryDirectory
ALL={**SIGS,**EXTRA_SIGS,**TEAM_SIGS,**TEAM_CAREER_SIGS,**DAY,**MORALE}
class DiskMemory:
 def __init__(self,path):
  self.raw=Path(path).read_bytes();p=struct.unpack_from('<I',self.raw,60)[0];o=p+24+struct.unpack_from('<H',self.raw,p+20)[0];self.sections=[]
  for i in range(struct.unpack_from('<H',self.raw,p+6)[0]):
   _,vs,va,size,pos=struct.unpack_from('<8sIIII',self.raw,o+40*i);self.sections.append((va,size,pos))
 def read(self,a,n):
  r=a-0x180000000
  for va,size,pos in self.sections:
   if va<=r and r+n<=va+size:return self.raw[pos+r-va:pos+r-va+n]
  raise TrainerError('unmapped')
def remap(m,b):
 # Rewrite the model's absolute vtable pointer values and root address, not field offsets.
 for a,v in list(m.writes):
  if len(v)==8:
   value=struct.unpack('<Q',v)[0]
   if value-b in NEW_RVAS:m.q(a,b+NEW_RVAS[value-b])
 m.write(b+NEW_RVAS[0xd5c788],m.read(b+0xd5c788,8));m.q(b+0xd5c788,0)
 for _,(addr,h) in NEW_GUARDS.items():m.write(b+addr,bytes.fromhex(h))
 m.writes.clear();return Live(m,b,'patch8')
def main(paths):
 for p in paths:
  mem=DiskMemory(p);h=hashlib.sha256(mem.raw).hexdigest();profile=select_profile(h);assert profile; x=Live(mem,0x180000000,profile);x.verify_group(ALL);print(Path(p).name,profile,'43/43 guards match')
 for mode in ('road','itt','ttt'):
  for game in ('team','quick'):
   m,x,p=model(mode,game);x=remap(m,x.base);x.verify_group(ALL);r=roster(x);assert r['mode']==mode and [s['id'] for s in r['members']]==[101,103];energy(x,r,r['members'][0],[True,False,True]);assert len(m.writes)==2;assert roster(x)['members'][0]['values']==[(100,100),(30,100),(100,100)];assert x.f(p['root']+0x351000+0x48)==30
   m.q(p['gm'],x.base+0xb551c8);reject(lambda:roster(x))
 # New career type and root: test user-confirmed selected rider; no opponent writes.
 b=0x180000000;r=0x200000000;gm=r+0x1000;fit=r+0x5000;head=r+0x6000;n=r+0x7000;o=r+0x8000;m=Memory()
 for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+0xb551c8),(gm+0x1f88,fit),(fit+0x3e0,head),(fit+0x3e8,1),(head+8,n),(n,head),(n+0x10,head),(n+0x28,o),(o,b+0xb53058),(o+0x98,fit)]:m.q(a,v)
 m.write(head+0x19,b'\1');m.i(gm+0xe78,1);m.i(n+0x20,7052);m.i(o+0x10,7052)
 for off,v in [(0x20,80),(0x4c,20),(0x28,90)]:m.f(o+off,v)
 x=remap(m,b);a=TeamCareer();riders=[dict(id=7052,name='Test',teamId=168)]
 with TemporaryDirectory() as td:
  path=Path(td)/'test.cdb';path.write_bytes(b'fixture');stamp=file_key(path)
  def poll():a.observe(x,path,stamp,168,riders,True)
  poll();assert a.token and not m.writes;a.configure(a.token,{'7052':[True,True,True]},True,{'7052':[95,10,98]});poll();assert (x.f(o+0x20),x.f(o+0x4c),x.f(o+0x28))==(95,10,98);assert len(m.writes)==3
 # Signature corruption rejects the new profile.
 addr,h=next(iter(NEW_GUARDS.values()));m.write(b+addr,b'\0');reject(lambda:x.verify_group(ALL))
 assert select_profile('0'*64) is None
 print('PATCH8 PASS: 6 team race models, career target writes, opponent isolation, bad signature rejection. Runtime not tested.')
if __name__=='__main__':main(sys.argv[1:])
