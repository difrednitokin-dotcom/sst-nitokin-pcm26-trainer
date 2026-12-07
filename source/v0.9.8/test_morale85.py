from pathlib import Path
from tempfile import TemporaryDirectory
from test_career_auto import Memory,reject
from live import Live
from teamcareer import TeamCareer, CAREER_PROFILE, file_key
from morale import read_morale_details,neutralize_penalties,SIGS
import struct

def main():
    m=Memory();b=0x180000000;r=0x200000000;gm=r+0x1000;fit=r+0x5000;head=r+0x6000;mgr=r+0xf000;arr=r+0x10000
    nodes=[r+0x7000,r+0x8000,r+0x9000];objs=[r+0xa000,r+0xb000,r+0xc000];ids=[7,7052,7053]
    for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+0xb551c8),(gm+0x1f88,fit),(fit+0x3e0,head),(fit+0x3e8,3),(head+8,nodes[1]),(gm+0x2030,mgr),(mgr+0x3b8,arr)]:m.q(a,v)
    m.write(head+0x19,b'\x01');m.i(gm+0xe78,1)
    for i,(n,o,cid) in enumerate(zip(nodes,objs,ids)):
        m.q(n,nodes[0] if i==1 else head);m.q(n+0x10,nodes[2] if i==1 else head);m.q(n+0x28,o);m.i(n+0x20,cid);m.q(o,b+CAREER_PROFILE);m.i(o+0x10,cid);m.q(o+0x98,fit)
        for off,v in [(0x20,80),(0x4c,20),(0x28,90)]:m.f(o+off,v)
    for a,h in SIGS.items():m.write(b+a,bytes.fromhex(h))
    events=[(7052,-8,1,0),(7052,4,1,0),(7052,-6,0,0),(7052,-7,1,2),(7053,-9,1,0),(7,-10,1,0)]
    ptrs=[]
    for i,(cid,v,enabled,delay) in enumerate(events):
        p=r+0x11000+i*0x100;ptrs.append(p);m.q(arr+i*8,p);m.i(p+4,cid);m.write(p+0xc,struct.pack('<b',v));m.write(p+0xe,bytes([delay]));m.write(p+0x14,bytes([enabled]))
    m.q(mgr+0x3c0,arr+len(events)*8);x=Live(m,b);a=TeamCareer()
    def v(i):return struct.unpack('<b',m.read(ptrs[i]+0xc,1))[0]
    riders=[dict(id=cid,name=str(cid),teamId=168 if cid!=7 else 12) for cid in ids]
    with TemporaryDirectory() as td:
        p=Path(td)/'career.cdb';p.write_bytes(b'roster');stamp=file_key(p)
        def poll():a.observe(x,p,stamp,168,riders,True)
        m.writes.clear();poll();assert not m.writes;token=a.token
        assert read_morale_details(x,ids)==({7:-10,7052:-4,7053:-9},{7:1,7052:1,7053:1})
        reject(lambda:a.configure(token,{'7':[False,False,False,True]},True))
        reject(lambda:a.configure(token,{'7052':[False,False,False,True]},False))
        a.configure(token,{'7052':[False,False,False,True]},True);poll()
        assert m.writes==[(ptrs[0]+0xc,b'\0')];assert [v(i) for i in range(6)]==[0,4,-6,-7,-9,-10];assert a.members[7052]['morale']==4 and a.members[7052]['moralePenalties']==0
        m.writes.clear();poll();assert not m.writes
        # newly revealed event is neutralized; positives, unselected team member, rivals untouched
        m.write(ptrs[3]+0xe,b'\0');m.writes.clear();poll();assert m.writes==[(ptrs[3]+0xc,b'\0')]
        a.configure(token,{},True);m.writes.clear();poll();assert not m.writes and v(0)==0
        # stale roster, wrong mode and corrupted signature refuse all writes
        a.configure(token,{'7052':[False,False,False,True]},True);m.write(ptrs[0]+0xc,b'\xf8');p.write_bytes(b'changed');m.writes.clear();poll();assert not a.token and not m.writes and v(0)==-8
        m.i(gm+0xe78,2);m.writes.clear();reject(lambda:neutralize_penalties(x,[7052],lambda:None));assert not m.writes
        m.i(gm+0xe78,1);m.write(b+next(iter(SIGS)),b'\0');m.writes.clear();reject(lambda:neutralize_penalties(x,[7052],lambda:None));assert not m.writes
    print('MORALE PASS: opt-in per rider; active negative only, positive/inactive/delayed/unselected/rival preserved; newly revealed event, stop, stale save, wrong mode, bad signature.')
if __name__=='__main__':main()
