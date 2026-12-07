"""Additional version-specific live functions. No code injection or patching."""
from core import *
# Getter bodies and client team getter verified against supplied DLL.
EXTRA_SIGS={0x1154a0:'48895c240848896c2410574883ec20488bd9',0x1ed900:'4883ec384c8b81e0030000498bc8498b4008',0x1ed990:'4883ec384c8b81e0030000498bc8498b4008',0xe55a0:'40534883ec30498bc9'}
# RTTI and constructors: GM2_CGameManager_ProCyclist and CFitnessProfile_ProCyclist.
# The latter is allocated only when the map key equals the selected ProCyclist ID.
# The base constructor stores that key at +0x10; the derived class stores its
# owning fitness process at +0x98. Map insertion stores the same key at node+0x20.
PLAYER_GM=0xb55d18
PLAYER_PROFILE=0xb53290
CAREER_KEYS=('root','gm','fitness','head','node','obj','cid')
EXTRA_SIGS.update({0x1ed243:'8b88780e000083f901742a83f9027425',0x1ed278:'443b75677431',0x1ed2e1:'488d05a85f9600488906',0x1ed30f:'4c89ae98000000',0x1dce8b:'44894110',0x217ded:'488d0524df9300488907',0x1ed3ad:'4489702048897028'})
# GameManager_GetCyclistFreshness reads profile+0x28, then divides by 100.
EXTRA_SIGS.update({0xe5620:'f30f104828f30f5e0deb1fa800',0xb67618:'0000c842'})
class Live(Resolver):
    def verify(self):
        super().verify()
        self.verify_group(EXTRA_SIGS)
    def energy(self,expected,mask):
        s=self.snapshot();require(session_key(s)==session_key(expected),'Гонка изменилась.')
        for i,((cur,mx),(a,_)) in enumerate(zip(s['values'],OFFSETS)):
            if mask[i] and cur<mx:
                require(session_key(self.snapshot())==session_key(s),'Гонка изменилась.')
                self.m.write(s['phys']+a,struct.pack('<f',mx))
        return self.snapshot()
    def career(self,cid):
        require(isinstance(cid,int) and 0<cid<2**31,'Укажи ID гонщика.')
        root=self.ptr(self.base+self.rva(0xd5c788));gm=self.ptr(root+0xb08);fitness=self.ptr(gm+0x1f88);head=self.ptr(fitness+0x3e0);node=self.ptr(head+8)
        seen=set();found=None
        while node!=head and self.m.read(node+0x19,1)==b'\0':
            require(node not in seen and len(seen)<128,'Неизвестная структура дерева.')
            seen.add(node);key=self.i(node+0x20)
            if key==cid:found=node;break
            node=self.ptr(node+(0 if cid<key else 0x10))
        require(found is not None,'Гонщик не найден в текущей карьере.')
        obj=self.ptr(found+0x28);raw=self.m.read(obj+0x20,0x30);form,fresh,fatigue=(struct.unpack_from('<f',raw,off)[0] for off in (0,8,0x2c))
        require(self.ptr(found+0x28)==obj,'Карьера изменилась.')
        require(all(math.isfinite(v) and -0.1<=v<=100.1 for v in (form,fatigue)) and math.isfinite(fresh),'Показатели карьеры вне диапазона; запись запрещена.')
        return dict(root=root,gm=gm,fitness=fitness,head=head,node=found,obj=obj,cid=cid,form=form,fatigue=fatigue,fresh=fresh)
    def player_context(self):
        root=self.ptr(self.base+self.rva(0xd5c788));gm=self.ptr(root+0xb08)
        require(self.ptr(gm)==self.base+self.rva(PLAYER_GM) and self.i(gm+0xe78)==2,'Загрузи одиночную карьеру Pro Cyclist.')
        fitness=self.ptr(gm+0x1f88);head=self.ptr(fitness+0x3e0)
        require(self.m.read(head+0x19,1)==b'\x01','Дерево профилей ещё не готово.')
        count=struct.unpack('<Q',self.m.read(fitness+0x3e8,8))[0]
        require(0<count<=20000,'Список профилей ещё не готов.')
        return root,gm,fitness,head,count
    def career_player(self,previous=None):
        ctx=self.player_context();root,gm,fitness,head,count=ctx
        def validate(cid):
            s=self.career(cid)
            require((s['root'],s['gm'],s['fitness'],s['head'])==ctx[:4],'Карьера изменилась.')
            obj=s['obj']
            require(self.ptr(obj)==self.base+self.rva(PLAYER_PROFILE) and self.i(obj+0x10)==cid and self.ptr(obj+0x98)==fitness,'Профиль игрока не подтверждён.')
            require(self.player_context()==ctx,'Список профилей изменился.')
            return s
        if previous and tuple(previous[k] for k in CAREER_KEYS[:4])==ctx[:4]:
            try:return validate(previous['cid'])
            except TrainerError:pass
        todo=[self.ptr(head+8)];seen=set();players=[]
        while todo:
            node=todo.pop()
            if node==head:continue
            require(node not in seen and len(seen)<count and 0x10000<=node<0x800000000000,'Дерево профилей изменилось.')
            seen.add(node);raw=self.m.read(node,0x30)
            require(raw[0x19]==0,'Некорректный узел профиля.')
            left,_,right=struct.unpack_from('<QQQ',raw);cid=struct.unpack_from('<i',raw,0x20)[0];obj=struct.unpack_from('<Q',raw,0x28)[0]
            require(0<cid<2**31 and 0x10000<=obj<0x800000000000,'Некорректный профиль.')
            if self.ptr(obj)==self.base+self.rva(PLAYER_PROFILE):
                require(self.i(obj+0x10)==cid and self.ptr(obj+0x98)==fitness,'ID или владелец профиля не совпадает.')
                players.append(cid)
            todo.extend((left,right))
        require(len(seen)==count and self.player_context()==ctx,'Список профилей изменился.')
        require(len(players)==1,'Ожидание единственного профиля Pro Cyclist.')
        return validate(players[0])
    def set_career(self,expected,form=False,fatigue=False,player_only=False,fresh=False):
        def current():return self.career_player(expected) if player_only else self.career(expected['cid'])
        s=current();keys=CAREER_KEYS;require(all(s[k]==expected[k] for k in keys),'Карьера изменилась.')
        if fresh:
            require(0<=s['fresh']<=100.1,'Свежесть вне диапазона.')
            server=struct.unpack('<Q',self.m.read(s['root']+0xb10,8))[0]
            if server:
                mgr=struct.unpack('<Q',self.m.read(server+0x710,8))[0]
                if mgr:require(self.ptr(mgr)-self.base not in tuple(self.rva(v) for v in (0xb7a288,0xb7a5a0,0xb7a470)),'Удержание команды приостановлено на время гонки.')
        # The getters return these fields directly. Experimental, explicitly user-confirmed.
        if form:self.m.write(s['obj']+0x20,struct.pack('<f',100.0))
        if fatigue:
            r=current();require(all(r[k]==s[k] for k in keys),'Карьера изменилась.');self.m.write(s['obj']+0x4c,struct.pack('<f',0.0))
        if fresh:
            r=current();require(all(r[k]==s[k] for k in keys),'Карьера изменилась.');require(0<=r['fresh']<=100.1,'Свежесть вне диапазона.');self.m.write(r['obj']+0x28,struct.pack('<f',100.0))
        return current()
