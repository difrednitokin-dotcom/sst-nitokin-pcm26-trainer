"""Independent menu identity tests; no live Windows process is required."""
import struct
from pathlib import Path
import tempfile
import desktop
from core import TrainerError, SIGS
from live import Live, PLAYER_GM, PLAYER_PROFILE, EXTRA_SIGS

class Memory:
    def __init__(self):self.d={};self.writes=[]
    def write(self,a,b):self.writes.append((a,b));self.d.update({a+i:x for i,x in enumerate(b)})
    def read(self,a,n):return bytes(self.d.get(a+i,0) for i in range(n))
    def q(self,a,v):self.write(a,struct.pack('<Q',v))
    def i(self,a,v):self.write(a,struct.pack('<i',v))
    def f(self,a,v):self.write(a,struct.pack('<f',v))

def reject(fn):
    try:fn()
    except TrainerError:return
    raise AssertionError('invalid context accepted')

def main():
    m=Memory();b=0x180000000;r=0x200000000;gm=r+0x1000;fit=r+0x5000;head=r+0x6000;n1=r+0x7000;n2=r+0x8000;o1=r+0x9000;o2=r+0xa000
    for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+PLAYER_GM),(gm+0x1f88,fit),(fit+0x3e0,head),(fit+0x3e8,2),(head+8,n1),(n1,head),(n1+0x10,n2),(n1+0x28,o1),(n2,head),(n2+0x10,head),(n2+0x28,o2),(o1,b+0xb53058),(o2,b+PLAYER_PROFILE),(o2+0x98,fit)]:m.q(a,v)
    m.write(head+0x19,b'\x01');m.i(gm+0xe78,2);m.i(n1+0x20,101);m.i(n2+0x20,7052);m.i(o2+0x10,7052)
    for a,v in [(0x20,87),(0x4c,31),(0x28,92)]:m.f(o2+a,v)
    for rva,sig in {**SIGS,**EXTRA_SIGS}.items():m.write(b+rva,bytes.fromhex(sig))
    x=Live(m,b);x.verify();reject(x.snapshot) # menu: no race pointers at all
    s=x.career_player();assert s['cid']==7052 and s['form']==87 and s['fatigue']==31
    assert x.career_player(s)==s
    m.i(o2+0x10,999);reject(x.career_player);m.i(o2+0x10,7052)
    m.q(o2+0x98,gm);reject(x.career_player);m.q(o2+0x98,fit)
    m.q(o1,b+PLAYER_PROFILE);m.i(o1+0x10,101);m.q(o1+0x98,fit);reject(x.career_player);m.q(o1,b+0xb53058)
    m.i(gm+0xe78,1);reject(x.career_player);m.i(gm+0xe78,2)
    m.q(fit+0x3e8,3);reject(x.career_player);m.q(fit+0x3e8,2)
    with tempfile.TemporaryDirectory() as td:
        desktop.CONFIG=Path(td)/'settings.json';a=desktop.Backend();a.live=x;a.pid=123
        m.writes.clear();a.tick();assert a.state()['race'] is None and a.state()['career']['cid']==7052 and not m.writes
        token=a.state()['career']['token'];assert token
        def write(**kw):return a.call('career_write',dict(cid=7052,token=token,confirmed=True,form=True,fatigue=True,**kw))
        assert not a.call('career_write',dict(cid=7052,token='bad',confirmed=True,form=True))['ok'];assert not m.writes
        assert write()['ok'];assert x.career_player()['form']==100 and x.career_player()['fatigue']==0;assert len(m.writes)==2
        # New hold: requires explicit consent; re-applies only changed values on next day.
        assert not a.call('career_hold',dict(mask=[True,True],token='bad',confirmed=True))['ok']
        assert not a.call('career_hold',dict(mask=[True,True],token=token,confirmed=False))['ok']
        assert a.call('career_hold',dict(mask=[True,True],token=token,confirmed=True))['ok']
        m.f(o2+0x20,93);m.f(o2+0x4c,2);m.writes.clear()
        a.poll_career(force=True);assert x.career_player()['form']==100 and x.career_player()['fatigue']==0 and len(m.writes)==2
        m.writes.clear();a.poll_career(force=True);assert not m.writes
        assert a.call('career_hold',dict(mask=[False,True],token=token,confirmed=True))['ok']
        m.f(o2+0x20,94);m.f(o2+0x4c,3);m.writes.clear();a.poll_career(force=True)
        assert x.career_player()['form']==94 and x.career_player()['fatigue']==0 and len(m.writes)==1
        # Freshness independently maintained and reset after a day change.
        assert a.call('career_hold',dict(mask=[False,False,True],token=token,confirmed=True))['ok']
        m.f(o2+0x28,77);m.writes.clear();a.poll_career(force=True)
        assert x.career_player()['fresh']==100 and [addr for addr,_ in m.writes]==[o2+0x28]
        assert a.call('career_write',dict(cid=7052,token=token,confirmed=True,fresh=True))['ok']
        server=r+0xd000;mgr=r+0xe000;m.q(r+0xb10,server);m.q(server+0x710,mgr);m.q(mgr,b+0xb7a288);m.writes.clear()
        assert not a.call('career_write',dict(cid=7052,token=token,confirmed=True,fresh=True))['ok'] and not m.writes
        m.q(r+0xb10,0)
        assert a.call('career_hold',dict(mask=[False,True],token=token,confirmed=True))['ok']
        # While racing, no career hold writes.
        a.snap={'id':7052,'name':'Prenskiy'};m.f(o2+0x4c,4);m.writes.clear();a.poll_career(force=True);assert not m.writes
        a.snap=None;a.poll_career(force=True);assert x.career_player()['fatigue']==0
        # Change the live profile address under the same ID and before next poll.
        o3=r+0xb000
        m.q(n2+0x28,o3);m.q(o3,b+PLAYER_PROFILE);m.q(o3+0x98,fit);m.i(o3+0x10,7052)
        for off,v in [(0x20,75),(0x4c,20),(0x28,95)]:m.f(o3+off,v)
        m.writes.clear();assert not write()['ok'];assert not m.writes
        a.poll_career(force=True);assert a.state()['career']['token']!=token and not any(a.state()['careerHold']);assert x.career_player()['form']==75 and x.career_player()['fatigue']==20
        m.q(r+0xb08,0);a.poll_career(force=True);assert a.state()['career'] is None and not write()['ok']
        a.drop();assert a.state()['career'] is None
    print('CAREER AUTO PASS: menu without race, own profile type, exact ID and owner, ambiguity, mode, map integrity, no implicit writes, stale confirmation, career unload (mock).')
if __name__=='__main__':main()
