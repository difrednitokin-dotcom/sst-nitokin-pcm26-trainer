import tempfile
from pathlib import Path
from test_career_auto import Memory, reject
from core import OFFSETS
from live import Live
from teamlive import roster,scope,TeamSession,energy,TEAM_SIGS
import desktop

def model(mode='road',game='team'):
    m=Memory();b=0x180000000;r=0x200000000;gm=r+0x1000;c=r+0x2000;server=r+0x20000;mgr=r+0x100000;arr=r+0x300000;teams=r+0x310000;team=r+0x320000;opponent=team+0x1000
    kind,start,stride,rt,pt=(0xb7a288,0xce90,0xbb8,0xb7aa88,0) if mode=='road' else (0xb7a5a0,0xce80,0x910,0xb7c908,1) if mode=='itt' else (0xb7a470,0xce80,0x928,0xb7c2f0,2)
    for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+(0xb551c8 if game=='team' else 0xb55ed0)),(r+0xb18,c),(r+0xb10,server),(server+0x710,mgr),(mgr,b+kind),(c+0x38,arr),(c+0x40,arr+24),(c+0x190,teams),(c+0x198,teams+16),(teams,team),(teams+8,opponent),(c+0x92b8,team)]:m.q(a,v)
    for a,v in [(gm+0xe78,1 if game=='team' else 0),(mgr+0x5168,3),(team+8,168),(team+0xc,0),(opponent+8,12),(opponent+0xc,1)]:m.i(a,v)
    for i,name in enumerate(['Landa','Other','Merlier']):
        obj=r+0x330000+i*0x1000;cy=mgr+start+i*stride;ph=r+0x350000+i*0x1000;cid=101+i
        for a,v in [(arr+i*8,obj),(obj,b+0xb73660),(obj+0x278,opponent if i==1 else team),(mgr+0x5170+i*8,cy),(cy,b+rt),(cy+0x490,ph),(ph,b+0xb175a0),(obj+0x250,len(name)),(obj+0x258,15)]:m.q(a,v)
        for a,v in [(obj+0x28c,cid),(obj+0x290,i),(cy+0x3e8,cid),(cy+0x450,pt)]:m.i(a,v)
        m.write(obj+0x240,name.encode())
        for a,mx in OFFSETS:m.f(ph+a,30);m.f(ph+mx,100)
    return m,Live(m,b),dict(root=r,gm=gm,c=c,mgr=mgr,arr=arr,team=team,opponent=opponent)

def main():
    for mode in ('road','itt','ttt'):
        for game in ('team','quick'):
            m,x,p=model(mode,game);r=roster(x);assert r['game']==game and r['mode']==mode and [s['id'] for s in r['members']]==[101,103] and all(s['available'] for s in r['members'])
            t=TeamSession();t.observe(r);m.writes.clear();reject(lambda:t.configure(t.token,{'101':[True]*3}));t.observe(roster(x));token=t.token
            reject(lambda:t.configure(token,{'102':[True]*3}));assert not m.writes
            t.configure(token,{'101':[True,False,True],'103':[False,True,False]});t.apply(x)
            assert len(m.writes)==3;assert {s['id']:s['values'] for s in roster(x)['members']}=={101:[(100,100),(30,100),(100,100)],103:[(30,100),(100,100),(30,100)]}
            assert x.f(p['root']+0x351000+0x48)==30
            # Another rider and stale ID rejected even if the old index remains valid.
            old=roster(x);target=old['members'][0];m.i(target['rider']+0x3e8,999);m.writes.clear();reject(lambda:energy(x,old,target,[True]*3));assert not m.writes
            t.observe(roster(x));assert 101 not in t.masks;t.apply(x);assert not m.writes
            # Team switch clears selection and token (no auto-application to an opponent).
            m.q(p['c']+0x92b8,p['opponent']);t.observe(roster(x));assert t.token!=token and not t.masks;t.observe(roster(x));reject(lambda:t.configure(token,{'102':[True]*3}));m.writes.clear();t.apply(x);assert not m.writes
            # Unknown/multi manager rejected.
            m.q(p['gm'],x.base+0xb55bb0);reject(lambda:scope(x));reject(lambda:roster(x))
    with tempfile.TemporaryDirectory() as d:
        desktop.CONFIG=Path(d)/'settings.json';m,x,p=model();a=desktop.Backend();a.live=x;a.pid=1;a.flags['road']=[True]*3
        m.writes.clear();a.tick();a.tick();state=a.state();assert state['gameMode']=='team' and state['race'] is None and state['career'] is None and not m.writes
        token=state['teamRace']['token'];assert not a.call('team_flags',{'token':token,'changes':{'101':[True]*3}})['ok'];assert not a.call('flags',{'mode':'road','mask':[True]*3})['ok'];assert not a.call('team_flags',{'token':token,'changes':{'102':[True]*3},'confirmed':True})['ok']
        assert a.call('team_flags',{'token':token,'changes':{'101':[True,False,False]},'confirmed':True})['ok'];a.tick();assert len(m.writes)==1
        assert a.call('team_stop')['ok'];assert not a.team_session.masks
        m.q(p['root']+0xb10,0);a.tick();assert a.state()['teamRace'] is None
    from test_trainer import fixture
    from cdb import DB
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);desktop.CONFIG=p/'settings.json';a=desktop.Backend();d=DB(fixture());d.set('GAM_config','fkIDgamemode',0,1);source=p/'team.cdb';source.write_bytes(d.packed());orig=source.read_bytes()
        assert a.call('open',{'path':str(source)})['data']['saveMode']==1
        args=dict(tid=168,ids=[7052],values={'fit':'100','fat':'0','a_mountain':'85','fresh':'100','potential':'1'},filename='team_copy.cdb',limit=True)
        assert not a.call('team_save',dict(args,ids=[7052,7]))['ok'];r=a.call('team_save',args);assert r['ok'],r;q=DB(Path(r['data']).read_bytes());assert q.vals('DYN_cyclist_fitness','value_f_FIT')==[100,85] and q.vals('DYN_cyclist_fitness','value_f_fat_phy')==[0,18] and q.vals('DYN_cyclist','charac_i_mountain')==[85,60] and q.vals('DYN_cyclist_fitness','value_f_freshness')==[100,85] and q.vals('DYN_cyclist','value_f_potentiel')[0]==1 and abs(q.vals('DYN_cyclist','value_f_potentiel')[1]-.6)<1e-6 and source.read_bytes()==orig
    print('TEAM CDB PASS: selected rider edits only, original preserved, foreign team rejected.')
    print('TEAM PASS: 2 modes × 3 race types, own team list, independent masks, opponent isolation, stale server ID, team change, unknown manager, explicit confirmation, no cross-mode writes (mock).')
if __name__=='__main__':main()
