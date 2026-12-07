"""Experimental team career writer. Roster from explicitly confirmed CDB, not race memory.
No file writes; exact live career profile identity is rechecked before each memory write.
The CDB roster is not proof of the currently loaded save: the user must confirm it.
"""
import struct, math, time
from core import require, TrainerError
from live import CAREER_KEYS
from teamlive import scope
from morale import read_morale_details, neutralize_penalties
CAREER_PROFILE=0xb53058
TEAM_CAREER_SIGS={0x1e314b:'488d0506ff9600488906',0x1e31aa:'4889be98000000'}
def identity(s):return tuple(s[k] for k in CAREER_KEYS)
def context(x):
    mode,root,gm=scope(x);require(mode=='team','Только карьера команды.')
    fit=x.ptr(gm+0x1f88);head=x.ptr(fit+0x3e0)
    require(x.m.read(head+0x19,1)==b'\x01','Дерево профилей ещё не готово.')
    count=struct.unpack('<Q',x.m.read(fit+0x3e8,8))[0]
    require(0<count<=20000,'Список профилей ещё не готов.')
    # Suspend while the game exposes a known 3D manager, even if its roster is not initialized.
    server=struct.unpack('<Q',x.m.read(root+0xb10,8))[0]
    if server:
        mgr=struct.unpack('<Q',x.m.read(server+0x710,8))[0]
        if mgr:
            vt=struct.unpack('<Q',x.m.read(mgr,8))[0]-x.base
            require(vt not in tuple(x.rva(v) for v in (0xb7a288,0xb7a5a0,0xb7a470)),'Удержание команды приостановлено на время гонки.')
    return root,gm,fit,head,count

def profile(x,cid,ctx):
    s=x.career(cid)
    require(tuple(s[k] for k in CAREER_KEYS[:4])==ctx[:4],'Карьера изменилась.')
    p=s['obj'];require(x.ptr(p)==x.base+x.rva(CAREER_PROFILE) and x.i(p+0x10)==cid and x.ptr(p+0x98)==ctx[2],'Профиль гонщика команды не подтверждён.')
    require(all(math.isfinite(s[k]) and 0<=s[k]<=100.1 for k in ('form','fatigue','fresh')),'Показатели карьеры вне диапазона; запись запрещена.')
    require(context(x)==ctx,'Карьера изменилась.')
    return s

def file_key(p):
    s=p.stat();return (str(p.resolve()),s.st_size,s.st_mtime_ns)

class TeamCareer:
    def __init__(self):self.clear()
    def clear(self):self.ctx=None;self.token=None;self.members={};self.masks={};self.source_key=None;self.tid=None;self.status='Ожидание карьеры команды.';self.next_poll=0;self.targets={};self.paused=False;self.source_name=None;self.groups={};self.unavailable=[];self.youth=set()
    def suspend(self,x,tid=None):
        # No writes while racing. Preserve consent only for the same live career and owner.
        if not self.ctx:return
        try:
            mode,root,gm=scope(x)
            require(mode=='team' and (root,gm)==self.ctx[:2] and (tid is None or tid==self.tid or tid in getattr(self,'youth',[])),'Карьера изменилась.')
            self.paused=True;self.status='Удержание команды приостановлено на время гонки.';self.next_poll=0
        except Exception:self.clear()
    def observe(self,x,source,source_key,tid,riders,force=False):
        if not force and time.monotonic()<self.next_poll:return
        self.next_poll=time.monotonic()+1.5
        try:
            require(source is not None and source_key is not None and tid is not None,'Открой актуальный CDB команды во вкладке «Команда».')
            require(file_key(source)==source_key,'Сохранение изменилось. Открой заново.')
            ctx=context(x);ids={r['id']:r for r in riders if r['teamId']==tid or r.get('group')=='u23'};require(0<len(ids)<=100,'Состав команды не подтверждён.')
            members={};unavailable=[]
            for cid,r in ids.items():
                try:members[cid]=dict(profile(x,cid,ctx),name=r['name'])
                except Exception:unavailable.append(dict(id=cid,name=r['name'],group=r.get('group','main')))
            require(members,'Ни один профиль команды не подтверждён.')
            require(context(x)==ctx and file_key(source)==source_key,'Карьера изменилась.')
            if (ctx,self.source_key,self.tid)!=(self.ctx,source_key,tid) or set(members)!=set(self.members) or any(identity(s)!=identity(self.members[cid]) for cid,s in members.items()):
                self.masks={};self.targets={};self.token=str(time.time_ns())
            self.ctx=ctx;self.source_key=source_key;self.tid=tid;self.members=members;self.groups={cid:r.get('group','main') for cid,r in ids.items()};self.youth={r['teamId'] for r in ids.values() if r.get('group')=='u23'};self.unavailable=unavailable;self.source_name=source.name;self.paused=False;self.status='Состав из CDB · подтвердите текущую карьеру'
            for cid,mask in self.masks.items():
                old=self.members[cid]
                for flag,key,off,target in zip(mask,('form','fatigue','fresh'),(0x20,0x4c,0x28),self.targets.get(cid,(100.,0.,100.))):
                    if not flag or abs(old[key]-target)<=.001:continue
                    require(file_key(source)==source_key and context(x)==ctx,'Карьера изменилась.')
                    current=profile(x,cid,ctx);require(identity(current)==identity(old),'Профиль гонщика изменился.')
                    x.m.write(current['obj']+off,struct.pack('<f',target))
                self.members[cid]=dict(profile(x,cid,ctx),name=old['name'])
            morale_ids={cid for cid,mask in self.masks.items() if mask[3]}
            if morale_ids:
                def guard():
                    require(file_key(source)==source_key and context(x)==ctx,'Карьера изменилась.')
                    for cid in morale_ids:
                        require(identity(profile(x,cid,ctx))==identity(self.members[cid]),'Профиль гонщика изменился.')
                neutralize_penalties(x,morale_ids,guard)
            morals,penalties=read_morale_details(x,self.members)
            for cid,s in self.members.items():
                s['morale']=morals.get(cid);s['moralePenalties']=penalties.get(cid)
        except Exception as e:
            if 'приостановлено на время гонки' in str(e) and self.ctx:self.suspend(x)
            else:self.clear();self.status=str(e)
            self.next_poll=time.monotonic()+1.5
    def configure(self,token,changes,confirmed,targets=None):
        require(not self.paused and self.token and self.token==token and confirmed is True,'Подтверждение устарело.')
        require(isinstance(changes,dict) and len(changes)<=len(self.members),'Неверная маска')
        clean={}
        for key,mask in changes.items():
            cid=int(key);require(cid in self.members and isinstance(mask,list) and len(mask) in (2,3,4) and all(type(v) is bool for v in mask),'Гонщик или параметры недоступны.')
            if any(mask):clean[cid]=(mask+[False]*4)[:4]
        values={}
        require(targets is None or isinstance(targets,dict),'Неверные цели.')
        for cid in clean:
            v=(targets or {}).get(str(cid),[100,0,100]);require(isinstance(v,list) and len(v)==3 and all(type(n) in (int,float) and math.isfinite(n) and 0<=n<=100 for n in v),'Цели вне диапазона 0–100.')
            values[cid]=tuple(v)
        self.masks=clean;self.targets=values;self.next_poll=0
    def public(self):
        return dict(token=self.token,tid=self.tid,status=self.status,paused=self.paused,source=self.source_name,unavailable=self.unavailable,members=[dict(id=cid,name=s['name'],group=self.groups.get(cid,'main'),targets=list(self.targets.get(cid,(100,0,100))),form=s['form'],fatigue=s['fatigue'],fresh=s['fresh'],morale=s.get('morale'),moralePenalties=s.get('moralePenalties'),mask=self.masks.get(cid,[False,False,False,False])) for cid,s in self.members.items()])
