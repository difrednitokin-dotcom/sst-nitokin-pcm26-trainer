import struct as S, zlib, tempfile, sys, math
from pathlib import Path
from core import Resolver, SIGS, OFFSETS, RaceSession, TrainerError, sessiontest, selftest
from live import Live, EXTRA_SIGS
from cdb import DB, CDBError, ATTR

def pack_i(*v):return S.pack('<'+'I'*len(v),*v)
def chunk(t,body=b'',name=None):
    desc=(name.encode()+b'\0') if name is not None else b''
    h=pack_i(0,1 if name else 0,len(desc)) if name else pack_i(0,0)
    data=h+desc+b'\0'*(-len(desc)%4)+b'\xbb'*4+body+b'\xcc'*4
    assert len(data)%4==0
    return b'\xaa'*4+pack_i(len(data)+12,t)+data

def col(n,typ,vals):
    if typ==2:
        ss=[s.encode()+b'\0' for s in vals];pool=b''.join(ss);data=pack_i(*(len(s) for s in ss));extra=chunk(0x23,pack_i(len(pool))+pool+b'\0'*(-len(pool)%4))
    else:
        fmt={0:'I',1:'f',4:'B',5:'H'}[typ];data=S.pack('<'+fmt*len(vals),*vals);extra=b''
    data+=b'\0'*(-len(data)%4)
    return chunk(0x20,chunk(0x21,pack_i(typ),n)+chunk(0x22,data)+extra,n)
def table(n,cols):
    count=len(cols[0][2]);assert all(len(x[2])==count for x in cols)
    return chunk(0x10,chunk(0x11,pack_i(count))+chunk(0x12,b'\xdd'*4+pack_i(len(cols))+b''.join(col(*c) for c in cols)+b'\xee'*4),n)
def fixture(firstname='Vadim',lastname='Prenskiy'):
    tables=[table('GAM_config',[('fkIDgamemode',0,[2]),('gene_f_punctureFrequency',1,[1.0]),('gene_f_fallAdjustment',1,[1.0])]),table('DYN_cyclist',[('IDcyclist',0,[7052,7]),('gene_sz_lastname',2,[lastname,'Other']),('gene_sz_firstname',2,[firstname,'Test']),('fkIDteam',0,[168,12]),('fkIDcontract',0,[3,4]),('gene_i_birthdate',0,[19990101,20000101]),('value_f_potentiel',1,[.5,.6])]+[(prefix+k,4,[70,60]) for _,k in ATTR for prefix in ('charac_i_','limit_i_')]),table('DYN_procyclist',[('fkIDcyclist',0,[7052]),('value_i_pcomp',4,[3]),('value_i_xp',0,[500])]),table('DYN_cyclist_fitness',[('IDcyclist',0,[7052,7]),('value_f_FIT',1,[97,85]),('value_f_fat_phy',1,[37,18]),('value_f_freshness',1,[75,85])]),table('DYN_team',[('IDteam',0,[168,12]),('gene_sz_name',2,['Team A','Team B']),('value_i_budget',0,[1000,2000])]),table('DYN_contract_cyclist',[('IDcontract_cyclist',0,[3,4]),('fkIDcyclist',0,[7052,7]),('finan_i_period_wage',0,[500,600])]),table('DYN_team_sponsor',[('fkIDteam',0,[168]),('value_i_budget',0,[50000])])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');p=zlib.compress(raw);return pack_i(0xffffffff,len(raw),len(p))+p

def cdbtest():
    packed=fixture();d=DB(packed);assert len(d.tables)==7
    assert d.vals('DYN_cyclist','gene_sz_lastname')==['Prenskiy','Other']
    r=d.row('DYN_cyclist','IDcyclist',7052);assert r==0
    d.set('DYN_cyclist','charac_i_mountain',r,85);d.set('DYN_procyclist','value_i_pcomp',0,127,True);d.set('DYN_cyclist_fitness','value_f_FIT',0,100.0);d.set('DYN_team','value_i_budget',0,1_000_000)
    q=DB(d.packed());assert q.vals('DYN_cyclist','charac_i_mountain')==[85,60];assert q.vals('DYN_procyclist','value_i_pcomp',True)==[127];assert q.vals('DYN_cyclist_fitness','value_f_FIT')==[100,85];assert q.vals('DYN_team','value_i_budget')==[1000000,2000]
    assert q.vals('DYN_cyclist','gene_sz_lastname')==['Prenskiy','Other']
    with tempfile.TemporaryDirectory() as td:
        a=Path(td)/'original.cdb';b=Path(td)/'modified.cdb';a.write_bytes(packed);d.save_copy(a,b);assert a.read_bytes()==packed;assert DB(b.read_bytes()).b==d.b
        for dest in (a,b):
            try:d.save_copy(a,dest);raise AssertionError('overwrite accepted')
            except CDBError:pass
    try:DB(packed[:-1]);raise AssertionError('corrupt accepted')
    except CDBError:pass
    print('CDBTEST PASS: numeric editing, text preservation, row isolation, CDB round-trip, original preservation, overwrite/corrupt-file rejection (synthetic fixture).')

def livemock():
    class Mock:
        def __init__(self):self.d={}
        def write(self,a,b):self.d.update({a+i:x for i,x in enumerate(b)})
        def read(self,a,n):return bytes(self.d.get(a+i,0) for i in range(n))
        def q(self,a,v):self.write(a,S.pack('<Q',v))
        def i(self,a,v):self.write(a,S.pack('<i',v))
        def f(self,a,v):self.write(a,S.pack('<f',v))
    m=Mock();b=0x180000000;r=0x200000000;c=r+0x2000;s=r+0x4000;arr=r+0x8000;u=r+0xa000;mgr=r+0x100000;cy=mgr+0xce90;ph=r+0x400000
    gm=r+0x500000;fit=r+0x510000;head=r+0x520000;node=r+0x530000;obj=r+0x540000
    for a,v in [(b+0xd5c788,r),(r+0xb18,c),(r+0xb10,s),(c+0x170,u),(c+0x38,arr),(c+0x40,arr+8),(arr,u),(u,b+0xb73660),(s+0x710,mgr),(mgr,b+0xb7a288),(mgr+0x5170,cy),(cy,b+0xb7aa88),(cy+0x490,ph),(ph,b+0xb175a0),(r+0xb08,gm),(gm+0x1f88,fit),(fit+0x3e0,head),(head+8,node),(node+0x28,obj),(node,head),(node+0x10,head)]:m.q(a,v)
    for a,v in [(u+0x290,0),(u+0x28c,7052),(mgr+0x5168,1),(cy+0x450,0),(node+0x20,7052)]:m.i(a,v)
    m.write(u+0x240,b'Prenskiy');m.q(u+0x250,8);m.q(u+0x258,15)
    for a,mx in OFFSETS:m.f(ph+a,50);m.f(ph+mx,100)
    for a,v in [(0x20,97),(0x4c,37),(0x28,75)]:m.f(obj+a,v)
    for rva,sig in {**SIGS,**EXTRA_SIGS}.items():m.write(b+rva,bytes.fromhex(sig))
    x=Live(m,b);x.verify();a=x.snapshot();assert x.energy(a,[False,True,False])['values']==[(50,100),(100,100),(50,100)];s=x.career(7052);assert (s['form'],s['fatigue'])==(97,37);s=x.set_career(s,True,True);assert (s['form'],s['fatigue'])==(100,0)
    m.q(node+0x28,obj+0x1000)
    try:x.set_career(s,True,False);raise AssertionError('stale career pointer accepted')
    except TrainerError:pass
    try:x.career(999);raise AssertionError('wrong rider accepted')
    except TrainerError:pass
    # ITT uses a different manager, array offset, stride and concrete rider type.
    # Nonzero index checks stride calculation, not merely first array element.
    oldcy=cy;ittcy=mgr+0xce80+2*0x910
    m.q(mgr,b+0xb7a5a0);m.q(ittcy,b+0xb7c908);m.q(ittcy+0x490,ph)
    m.i(ittcy+0x3e8,7052);m.i(ittcy+0x450,1)
    m.i(u+0x290,2);m.q(c+0x40,arr+24);m.q(arr+16,u)
    m.i(mgr+0x5168,3);m.q(mgr+0x5170,oldcy);m.q(mgr+0x5178,0);m.q(mgr+0x5180,ittcy)
    for a,mx in OFFSETS:m.f(ph+a,30);m.f(ph+mx,100)
    itt=x.snapshot();assert itt['mode']=='itt' and itt['rider']==ittcy and itt['id']==7052
    assert x.energy(itt,[True,False,True])['values']==[(100,100),(30,100),(100,100)]
    # Regression: v0.4 rejected valid ITT type 1 and accepted invalid road type 0.
    for invalid in (0,2,99):
        m.i(ittcy+0x450,invalid)
        try:x.energy(itt,[True]*3);raise AssertionError('invalid ITT physics accepted')
        except TrainerError as e:assert 'тип физики' in str(e)
    m.i(ittcy+0x450,1);m.q(ph,b+0xb175a8)
    try:x.energy(itt,[True]*3);raise AssertionError('unknown ITT physiology accepted')
    except TrainerError as e:assert 'тип физиологии' in str(e)
    m.q(ph,b+0xb175a0)
    m.i(ittcy+0x3e8,999)
    try:x.energy(itt,[True]*3);raise AssertionError('wrong ITT ID accepted')
    except TrainerError:pass
    m.i(ittcy+0x3e8,7052);m.q(mgr+0x5180,0)
    try:x.snapshot();raise AssertionError('missing ITT participant accepted')
    except TrainerError:pass
    m.q(mgr+0x5180,ittcy);m.q(mgr,b+0xb7a470)
    try:x.snapshot();raise AssertionError('TTT accepted')
    except TrainerError:pass
    tttcy=mgr+0xce80+2*0x928
    m.q(mgr+0x5180,tttcy);m.q(tttcy,b+0xb7c2f0);m.q(tttcy+0x490,ph);m.i(tttcy+0x3e8,7052);m.i(tttcy+0x450,2)
    for a,mx in OFFSETS:m.f(ph+a,30);m.f(ph+mx,100)
    ttt=x.snapshot();assert ttt['mode']=='ttt' and ttt['rider']==tttcy
    assert x.energy(ttt,[False,True,False])['values']==[(30,100),(100,100),(30,100)]
    print('TTTTEST PASS: distinct stride and vtable, physics type 2, individual energy writes (mock).')
    print('ITTTEST PASS: physics type 1, rejection of 0/2/99 and wrong physiology, nonzero index, independent fields, mismatched ID, absent participant, invalid TTT layout rejection (mock only).')
    print('LIVETEST PASS: independent energy, exact-ID tree resolution, form/fatigue writes, rejection of stale pointer and unknown ID (mock only).')
if __name__=='__main__':selftest();sessiontest();cdbtest();livemock()
