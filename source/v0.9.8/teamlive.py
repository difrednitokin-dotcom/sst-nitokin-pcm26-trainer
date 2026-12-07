"""Read-only roster discovery and explicit per-rider energy writes (build 26323369)."""
import struct, math
from core import require, TrainerError, OFFSETS, session_key
from live import PLAYER_GM, Live, CAREER_KEYS

GM_MODES={PLAYER_GM:'pro',0xb551c8:'team',0xb55ed0:'quick'}
# IRC_SetUserTeam stores a pointer from the client team vector at +0x92b8.
# IRC_GetCyclistTeamIndexFromIndex reads cyclist+0x278 and team+0xc.
TEAM_SIGS={0x114bd2:'488b8b900100008bd0488b8398010000',0x114bee:'488b04d1488983b8920000',0x115502:'488b80780200004885c074038b780c',0x11534a:'8b5208',0x20edea:'488d05d7639400',0x2197cc:'488d05fdc69300'}

def scope(x):
    root=x.ptr(x.base+x.rva(0xd5c788));gm=x.ptr(root+0xb08)
    mode={x.rva(k):v for k,v in GM_MODES.items()}.get(x.ptr(gm)-x.base)
    require(mode is not None,'Режим игры не поддерживается (или не загружен).')
    if mode=='pro':require(x.i(gm+0xe78)==2,'Ожидание карьеры гонщика.')
    if mode=='team':require(x.i(gm+0xe78)==1,'Ожидание карьеры команды.')
    return mode,root,gm

def vector(x,a,b,limit):
    start=x.ptr(a);end=x.ptr(b);require(0<end-start<=limit*8 and (end-start)%8==0,'Список участников не готов.')
    return start,tuple(struct.unpack('<'+'Q'*((end-start)//8),x.m.read(start,end-start)))

def roster(x):
    game,root,gm=scope(x);require(game in ('team','quick'),'Нужен командный режим или быстрая гонка.')
    client=x.ptr(root+0xb18);server=x.ptr(root+0xb10);mgr=x.ptr(server+0x710);kind=x.ptr(mgr)-x.base
    if kind==x.rva(0xb7a288):mode,start,stride,rtype,ptype='road',0xce90,0xbb8,x.rva(0xb7aa88),0
    elif kind==x.rva(0xb7a5a0):mode,start,stride,rtype,ptype='itt',0xce80,0x910,x.rva(0xb7c908),1
    elif kind==x.rva(0xb7a470):mode,start,stride,rtype,ptype='ttt',0xce80,0x928,x.rva(0xb7c2f0),2
    else:raise TrainerError('Неизвестная физика: запись отключена.')
    _,teams=vector(x,client+0x190,client+0x198,200);team=x.ptr(client+0x92b8)
    require(teams.count(team)==1 and x.i(team+0xc)==teams.index(team),'Команда игрока не подтверждена.')
    tid=x.i(team+8);require(tid>0,'ID команды недоступен.')
    arr,clients=vector(x,client+0x38,client+0x40,200);count=x.i(mgr+0x5168);require(0<count<=200,'Список сервера не готов.')
    active=set(struct.unpack('<'+'Q'*count,x.m.read(mgr+0x5170,count*8)))
    members=[];ids=set()
    for idx,obj in enumerate(clients):
        if not obj:continue
        require(x.ptr(obj)==x.base+x.rva(0xb73660),'Неизвестный тип клиентского гонщика.')
        # Direct team pointer (not camera focus, not name, not selected rider).
        t=struct.unpack('<Q',x.m.read(obj+0x278,8))[0]
        if t!=team:continue
        cid=x.i(obj+0x28c);require(cid>0 and cid not in ids and x.i(obj+0x290)==idx,'ID/индекс гонщика не подтверждён.');ids.add(cid)
        name=x.string(obj+0x240);rider=mgr+start+idx*stride
        member=dict(mode=mode,root=root,client=client,server=server,rider=rider,id=cid,index=idx,name=name,team=tid,obj=obj,available=False,values=None,phys=None)
        try:
            require(rider in active and x.ptr(rider)==x.base+rtype,'Гонщик не активен.')
            require(x.i(rider+0x3e8)==cid,'Серверный ID не совпадает.')
            require(x.i(rider+0x450)==ptype,'Тип физики не совпадает.')
            phys=x.ptr(rider+0x490);require(x.ptr(phys)==x.base+x.rva(0xb175a0),'Тип физиологии не совпадает.')
            v=[(x.f(phys+a),x.f(phys+b)) for a,b in OFFSETS]
            require(all(math.isfinite(c) and math.isfinite(mx) and 0<mx<1e12 and -mx*.05<=c<=mx*1.25 for c,mx in v),'Некорректная энергия.')
            member.update(available=True,phys=phys,values=v)
            from dayform import read_day_form
            member['dayForm']=read_day_form(x,member)
        except TrainerError as e:member['error']=str(e)
        members.append(member)
    require(0<len(members)<=30,'Состав команды не подтверждён.')
    require(scope(x)==(game,root,gm) and x.ptr(root+0xb18)==client and x.ptr(root+0xb10)==server and x.ptr(server+0x710)==mgr and x.ptr(client+0x92b8)==team,'Гонка изменилась.')
    return dict(game=game,mode=mode,root=root,gm=gm,client=client,server=server,mgr=mgr,team=team,tid=tid,arr=arr,members=members)

def key(r):return tuple(r[k] for k in ('game','mode','root','gm','client','server','mgr','team','tid','arr'))
def member_key(s):return session_key(s)+(s['team'],s['obj'])

def energy(x,expected,member,mask):
    fresh=roster(x);require(key(fresh)==key(expected),'Команда или этап изменились.')
    s=next((r for r in fresh['members'] if r['id']==member['id']),None)
    require(s and s['available'] and member_key(s)==member_key(member),'Гонщик или физиология изменились.')
    for i,((cur,mx),(off,_)) in enumerate(zip(s['values'],OFFSETS)):
        if not mask[i] or cur>=mx:continue
        # Revalidate the exact target directly before each write, including team membership.
        require(scope(x)==(fresh['game'],fresh['root'],fresh['gm']) and x.ptr(fresh['root']+0xb18)==fresh['client'] and x.ptr(fresh['root']+0xb10)==fresh['server'] and x.ptr(fresh['server']+0x710)==fresh['mgr'] and x.ptr(fresh['client']+0x92b8)==fresh['team'],'Контекст изменился.')
        require(x.ptr(fresh['client']+0x38)==fresh['arr'] and x.ptr(fresh['arr']+s['index']*8)==s['obj'] and x.ptr(s['obj']+0x278)==fresh['team'] and x.i(s['obj']+0x28c)==s['id'] and x.i(s['rider']+0x3e8)==s['id'] and x.ptr(s['rider']+0x490)==s['phys'] and x.ptr(s['phys'])==x.base+x.rva(0xb175a0),'Гонщик изменился.')
        x.m.write(s['phys']+off,struct.pack('<f',mx))
    return s

class TeamSession:
    """All selections are stage scoped. No automatic transfer to another team/race."""
    def __init__(self):self.clear()
    def clear(self):self.roster=None;self.samples=0;self.token=None;self.masks={};self.once={};self.active={};self.confirmed={}
    def observe(self,r):
        import time
        if not self.roster or key(self.roster)!=key(r):
            self.clear();self.token=str(time.time_ns())
        else:
            old={s['id']:member_key(s) for s in self.roster['members']};new={s['id']:member_key(s) for s in r['members']}
            for cid in list(self.masks):
                if old.get(cid)!=new.get(cid) or self.confirmed.get(cid)!=new.get(cid):self.masks.pop(cid,None);self.once.pop(cid,None);self.confirmed.pop(cid,None)
            for cid in list(self.once):
                if self.confirmed.get(cid)!=new.get(cid):self.once.pop(cid,None);self.confirmed.pop(cid,None)
        self.roster=r;self.samples+=1
    def configure(self,token,changes,once=False):
        require(self.roster and self.samples>=2 and token==self.token,'Состав изменился. Обнови список.')
        items={s['id']:s for s in self.roster['members']};clean={}
        for cid,mask in changes.items():
            cid=int(cid);require(cid in items and items[cid]['available'],'Гонщик недоступен.')
            require(isinstance(mask,list) and len(mask)==3 and all(type(v) is bool for v in mask),'Неверная маска.')
            clean[cid]=mask
        for cid,mask in clean.items():
            if once:self.once[cid]=mask
            else:self.masks[cid]=mask
            self.confirmed[cid]=member_key(items[cid])
    def apply(self,x):
        self.active={}
        if self.samples<2:return
        for s in self.roster['members']:
            cid=s['id'];mask=[a or b for a,b in zip(self.masks.get(cid,[False]*3),self.once.get(cid,[False]*3))]
            if not any(mask) or not s['available'] or self.confirmed.get(cid)!=member_key(s):continue
            energy(x,self.roster,s,mask);self.active[cid]=mask;self.once.pop(cid,None)
    def public(self):
        if not self.roster:return None
        return dict(mode=self.roster['mode'],game=self.roster['game'],tid=self.roster['tid'],token=self.token,ready=self.samples>=2,members=[{**{k:s.get(k) for k in ('id','name','index','values','available','error','dayForm')},'mask':self.masks.get(s['id'],[False]*3),'active':self.active.get(s['id'],[False]*3)} for s in self.roster['members']])
