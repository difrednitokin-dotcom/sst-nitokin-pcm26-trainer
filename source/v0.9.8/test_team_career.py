from pathlib import Path
from tempfile import TemporaryDirectory
from test_career_auto import Memory,reject
from live import Live
from teamcareer import TeamCareer,CAREER_PROFILE,file_key,context
import desktop
from test_cdb_expansion import fixture

def main():
    m=Memory();b=0x180000000;r=0x200000000;gm=r+0x1000;fit=r+0x5000;head=r+0x6000
    nodes=[r+0x7000,r+0x8000,r+0x9000];objs=[r+0xa000,r+0xb000,r+0xc000]
    for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+0xb551c8),(gm+0x1f88,fit),(fit+0x3e0,head),(fit+0x3e8,3),(head+8,nodes[1])]:m.q(a,v)
    m.write(head+0x19,b'\x01');m.i(gm+0xe78,1)
    ids=[7,7052,7053]
    for i,(n,o,cid) in enumerate(zip(nodes,objs,ids)):
        m.q(n,nodes[0] if i==1 else head);m.q(n+0x10,nodes[2] if i==1 else head);m.q(n+0x28,o);m.i(n+0x20,cid);m.q(o,b+CAREER_PROFILE);m.i(o+0x10,cid);m.q(o+0x98,fit)
        for off,v in [(0x20,80),(0x4c,20),(0x28,90)]:m.f(o+off,v)
    x=Live(m,b);a=TeamCareer();riders=[dict(id=cid,name=str(cid),teamId=168 if cid!=7 else 12) for cid in ids]
    with TemporaryDirectory() as td:
        p=Path(td)/'career.cdb';p.write_bytes(b'roster');stamp=file_key(p)
        def poll():a.observe(x,p,stamp,168,riders,True)
        m.writes.clear();poll();assert set(a.members)=={7052,7053} and not m.writes;token=a.token
        reject(lambda:a.configure(token,{'7':[True,True]},True));reject(lambda:a.configure(token,{'7052':[True,True]},False));reject(lambda:a.configure('old',{'7052':[True,True]},True))
        a.configure(token,{'7052':[True,False],'7053':[False,True]},True);poll();assert x.f(objs[1]+0x20)==100 and x.f(objs[1]+0x4c)==20 and x.f(objs[2]+0x20)==80 and x.f(objs[2]+0x4c)==0 and x.f(objs[0]+0x20)==80 and x.f(objs[0]+0x4c)==20
        assert {addr for addr,_ in m.writes}=={objs[1]+0x20,objs[2]+0x4c}
        m.f(objs[1]+0x20,92);m.writes.clear();poll();assert x.f(objs[1]+0x20)==100 and len(m.writes)==1
        a.configure(token,{'7052':[False,False,True]},True);m.f(objs[1]+0x28,83);m.writes.clear();poll()
        assert x.f(objs[1]+0x28)==100 and x.f(objs[0]+0x28)==90 and x.f(objs[2]+0x28)==90 and [addr for addr,_ in m.writes]==[objs[1]+0x28]
        # Changing a profile invalidates all masks before writing.
        m.q(objs[2]+0x98,gm);m.writes.clear();poll();assert a.token!=token and not a.masks and not m.writes and [r['id'] for r in a.unavailable]==[7053]
        m.q(objs[2]+0x98,fit);poll();assert a.token!=token and not a.masks
        token=a.token;a.configure(token,{'7052':[True,True]},True);server=r+0xd000;mgr=r+0xe000;m.q(r+0xb10,server);m.q(server+0x710,mgr);m.q(mgr,b+0xb7a288);m.writes.clear();poll();assert a.paused and a.token==token and not m.writes
        m.q(r+0xb10,0);m.f(objs[1]+0x20,65);m.writes.clear();poll();assert a.token==token and not a.paused and a.masks and x.f(objs[1]+0x20)==100
        token=a.token;a.configure(token,{'7052':[True,True,True]},True,{'7052':[92,12,87]});poll();assert x.f(objs[1]+0x20)==92 and x.f(objs[1]+0x4c)==12 and x.f(objs[1]+0x28)==87
        reject(lambda:a.configure(token,{'7052':[True,True]},True,{'7052':[101,0,100]}));assert a.targets[7052]==(92,12,87)
        p.write_bytes(b'changed roster');m.writes.clear();poll();assert not a.token and not m.writes
        # Backend: actual owner obtained from CDB, never arbitrary team filter.
        desktop.CONFIG=Path(td)/'settings.json';backend=desktop.Backend();backend.live=x;backend.pid=123;p.write_bytes(fixture());assert backend.call('open',dict(path=str(p)))['ok'];backend.tick();state=backend.state()['teamCareer'];assert state['tid']==168 and [v['id'] for v in state['members']]==[7052]
        assert not backend.call('team_career_apply',dict(token=state['token'],changes={'7':[True,True]},confirmed=True))['ok']
        assert backend.call('team_career_apply',dict(token=state['token'],changes={'7052':[True,True]},confirmed=True))['ok'];assert x.f(objs[1]+0x4c)==0
        assert backend.call('team_career_preset',dict(token=state['token'],name='Test',changes={'7052':[True,False,True]},targets={'7052':[90,0,95]}))['ok'];assert backend.state()['teamCareer']['presets']['Test']['targets']['7052']==[90,0,95]
        assert backend.team_career.targets[7052]==(100,0,100)
        assert backend.call('team_career_stop')['ok'];assert not backend.team_career.masks
    print('TEAM CAREER PASS: live profile IDs, individual masks, rival exclusion in confirmed CDB, wrong mode/owner, file change, race transition, no implicit writes, backend API (mock).')
if __name__=='__main__':main()
