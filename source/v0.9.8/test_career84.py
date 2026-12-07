from test_career_auto import Memory
from live import Live
from morale import read_morale,SIGS as M_SIGS
from dayform import read_day_form,SIGS as D_SIGS
from cdb import DB
from pathlib import Path
from tempfile import TemporaryDirectory
import staff,sys,desktop,struct

def live_test():
    b=0x180000000;r=0x200000000;gm=r+0x1000;mgr=r+0x5000;arr=r+0x6000
    m=Memory();x=Live(m,b)
    for a,v in [(b+0xd5c788,r),(r+0xb08,gm),(gm,b+0xb551c8),(gm+0x2030,mgr),(mgr+0x3b8,arr),(mgr+0x3c0,arr+40)]:m.q(a,v)
    m.i(gm+0xe78,1)
    for a,h in {**M_SIGS,**D_SIGS}.items():m.write(b+a,bytes.fromhex(h))
    for i,(cid,v,enabled,delay) in enumerate([(7052,5,1,0),(7052,-3,1,0),(7052,8,0,0),(7052,7,1,2),(7053,4,1,0)]):
        p=r+0x8000+i*0x100;m.q(arr+i*8,p);m.i(p+4,cid);m.write(p+0xc,struct.pack('<b',v));m.write(p+0xe,bytes([delay]));m.write(p+0x14,bytes([enabled]))
    m.writes.clear();assert read_morale(x,[7052,7053,7054])=={7052:2,7053:4,7054:0};assert not m.writes
    m.q(mgr+0x3c0,arr+1);assert read_morale(x,[7052])=={}
    m.q(mgr+0x3c0,arr+40);m.i(gm+0xe78,2);assert read_morale(x,[7052])=={};m.i(gm+0xe78,1)
    p=r+0x10000;m.q(p,b+0xb7aa88);m.i(p+0x3e8,7052);m.i(p+0x450,0);m.i(p+0x818,5);s={'mode':'road','rider':p,'id':7052};m.writes.clear();assert read_day_form(x,s)==5 and not m.writes
    assert read_day_form(x,dict(s,id=7053)) is None and read_day_form(x,dict(s,mode='itt')) is None
    m.i(p+0x818,11);assert read_day_form(x,s) is None
    print('LIVE READ-ONLY PASS: signed morale events, inactive/delayed exclusion, mode/signature/ID guards, day-form range, no writes.')

def staff_test(path):
    raw=path.read_bytes();d=DB(raw)
    teams=d.vals('DYN_team','IDteam');tid=next(t for t in teams if t>0 and all(staff.members(d,t,role) for role in staff.ROLES))
    with TemporaryDirectory() as td:
        # Real personnel tables; only the in-memory backend mode is set to team for API testing.
        p=Path(td);desktop.CONFIG=p/'settings.json';src=p/'career.cdb';src.write_bytes(raw);a=desktop.Backend();assert a.call('open',{'path':str(src)})['ok'];a.mode=1
        for role in staff.ROLES:
            rs=a.call('staff_list',{'tid':tid,'role':role});assert rs['ok'] and rs['data'];item=rs['data'][0];t,key,cols=staff.ROLES[role];row=d.row(t,key,item['id']);v=item['fields']['wage']+100
            args={'tid':tid,'role':role,'id':item['id'],'values':{'wage':str(v)},'filename':role+'.cdb'}
            result=a.call('staff_save',args);assert result['ok'],result
            e=DB(Path(result['data']).read_bytes());old=d.vals(t,'finan_i_wage');new=e.vals(t,'finan_i_wage');assert new[row]==v and [i for i,(x,y) in enumerate(zip(old,new)) if x!=y]==[row]
            other=next(i for i,tt in zip(d.vals(t,key),d.vals(t,'fkIDteam')) if i>0 and tt!=tid)
            assert not a.call('staff_save',dict(args,id=other,filename='wrong.cdb'))['ok']
            assert not a.call('staff_save',dict(args,values={'wage':'-1'},filename='wrong.cdb'))['ok']
            if role!='coach':
                c,lo,hi=cols['talent'];value=hi if item['fields']['talent']!=hi else lo
                result=a.call('staff_save',dict(args,values={'talent':str(value)},filename=role+'_talent.cdb'));assert result['ok'],result
                e=DB(Path(result['data']).read_bytes());assert e.get(t,c,row)==value
            assert src.read_bytes()==raw
        assert path.read_bytes()==raw
    print('REAL STAFF PASS: three roles, salary and talent edits, cross-team and range refusal, original unchanged. Team mode simulated.')
if __name__=='__main__':
    live_test()
    if len(sys.argv)>1:staff_test(Path(sys.argv[1]))
