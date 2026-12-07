"""PCM26 standalone trainer, version-specific prototype. Windows x64 / Python 3.11."""
import ctypes as C, struct, math, hashlib, os, sys, time
from ctypes import wintypes as W
from pathlib import Path
from compatibility import HASHES,NEW_RVAS,NEW_GUARDS,select_profile,profile_for_file
SIGS={0x9c150:'40534883ec30488b0d2b06cc004883b9',0x114820:'488b01baffffffff4885c07428488b80180b00004885c0741c488b80700100004885c074068b9090020000',0x560ded:'4869c3b80b0000488b5c24404881c790ce00004803c7',0xc67b0:'4585c074194183f8017525f30f59495cf30f5e0d500eaa00f30f11494c',0xc6480:'4883ec58f30f1051540f57c9f30f1041',0xc6510:'4883ec58f30f10515c0f57c9f30f1041',0xc65a0:'4883ec58f30f1051600f57c9f30f1041'}
SIGS.update({0x56516d:'4869c310090000488b5c24404881c780ce00004803c7',0x581320:'40534883ec20488d05dbb55f00488bd9'})
# ITT constructor passes type 1 to common constructor; road uses 0.
SIGS.update({0x581290:'40534883ec20ba01000000488bd9e82d710800',0x6083e7:'e894a3f4ff',0x552791:'8bfa488bf1',0x5528c4:'89be50040000'})
SIGS.update({0x564439:"488d0530606100488901",0x564461:"488d8b80ce00004c8d0d51c60100ba28090000",0x56452d:"4869c328090000488b5c24404881c780ce00004803c7",0x580a39:"e852080000488d05abb85f00488903",0x580aa1:"c7835004000002000000"})
OFFSETS=((0x48,0x54),(0x4c,0x5c),(0x50,0x60))
class TrainerError(Exception):pass
def require(cond,msg):
    if not cond: raise TrainerError(msg)
class Resolver:
    def __init__(self,mem,base,profile='legacy'):
        require(profile in ('legacy','patch8'),'Неизвестный профиль DLL.')
        self.m=mem;self.base=base;self.profile=profile
    def rva(self,address):
        return NEW_RVAS[address] if self.profile=='patch8' else address
    def verify_group(self,signatures):
        for addr,h in signatures.items():
            r,expected=NEW_GUARDS[addr] if self.profile=='patch8' else (addr,h)
            b=bytes.fromhex(expected);require(self.m.read(self.base+r,len(b))==b,'Сигнатура кода не совпала: '+hex(r))
    def ptr(self,a):
        v=struct.unpack('<Q',self.m.read(a,8))[0];require(0x10000<=v<0x800000000000,'Указатель недоступен: вероятно, 3D-гонка не загружена.');return v
    def i(self,a):return struct.unpack('<i',self.m.read(a,4))[0]
    def f(self,a):return struct.unpack('<f',self.m.read(a,4))[0]
    def string(self,a):
        b=self.m.read(a,32);n,cap=struct.unpack_from('<QQ',b,16);require(0<n<=128 and n<=cap<1048576,'Некорректная строка имени.');raw=b[:n] if cap<=15 else self.m.read(self.ptr(a),n)
        try:return raw.decode('utf-8')
        except UnicodeDecodeError:return raw.decode('cp1252',errors='replace')
    def verify(self):
        self.verify_group(SIGS)
    def snapshot(self):
        base=self.base;root=self.ptr(base+self.rva(0xd5c788));client=self.ptr(root+0xb18);server=self.ptr(root+0xb10)
        player=self.ptr(client+0x170);idx=self.i(player+0x290)
        arr=self.ptr(client+0x38);end=self.ptr(client+0x40);require((end-arr)%8==0 and 0<(end-arr)//8<=200 and 0<=idx<(end-arr)//8,'Индекс игрока вне списка. Нужна 3D-гонка Pro Cyclist.')
        obj=self.ptr(arr+idx*8);require(obj==player,'Указатель игрока не совпал со списком клиентских гонщиков.')
        require(self.ptr(obj)==base+self.rva(0xb73660),'Неизвестный тип клиентского гонщика.')
        name=self.string(obj+0x240);cid=self.i(obj+0x28c);require(cid>0,'Некорректный ID гонщика.')
        mgr=self.ptr(server+0x710);kind=self.ptr(mgr)-base
        if kind==self.rva(0xb7a288):mode='road';start=0xce90;stride=0xbb8;rtype=self.rva(0xb7aa88)
        elif kind==self.rva(0xb7a5a0):mode='itt';start=0xce80;stride=0x910;rtype=self.rva(0xb7c908)
        elif kind==self.rva(0xb7a470):mode='ttt';start=0xce80;stride=0x928;rtype=self.rva(0xb7c2f0)
        else:raise TrainerError('Неизвестный тип менеджера гонки: '+hex(kind))
        count=self.i(mgr+0x5168);require(0<count<=200,'Некорректное число серверных гонщиков.')
        rider=mgr+start+idx*stride
        require(self.ptr(rider)==base+rtype,'Неизвестный тип серверного гонщика.')
        active=struct.unpack('<'+'Q'*count,self.m.read(mgr+0x5170,count*8));require(rider in active,'Серверный гонщик не найден среди участников.')
        if mode in ('itt','ttt'):require(self.i(rider+0x3e8)==cid,'TT: серверный ID не совпадает с ID игрока; запись запрещена.')
        physics=self.i(rider+0x450);expected_type={'road':0,'itt':1,'ttt':2}[mode]
        require(physics==expected_type,f'{mode}: тип физики {physics}, ожидался {expected_type}; запись запрещена.')
        try:phys=self.ptr(rider+0x490);phys_type=self.ptr(phys)-base
        except TrainerError as e:raise TrainerError(f'{mode}: тип физики {physics}, физиология ещё недоступна: {e}') from e
        require(phys_type==self.rva(0xb175a0),f'{mode}: неизвестный тип физиологии RVA {phys_type:#x}; запись запрещена.')
        v=[(self.f(phys+a),self.f(phys+b)) for a,b in OFFSETS]
        require(all(math.isfinite(c) and math.isfinite(mx) and 0<mx<1e12 and -mx*.05<=c<=mx*1.25 for c,mx in v),f'{mode}: энергия вне диапазона {[(round(c,3),round(mx,3)) for c,mx in v]}; запись запрещена.')
        return {'mode':mode,'name':name,'id':cid,'index':idx,'count':count,'root':root,'client':client,'server':server,'rider':rider,'phys':phys,'values':v}
    def restore(self,expected):
        s=self.snapshot();require(all(s[k]==expected[k] for k in ('root','client','server','rider','phys','id','index','mode')),'Гонка или объект изменились. Запись пропущена.')
        if any(cur<mx for cur,mx in s['values']):
            self.m.write(s['phys']+0x48,struct.pack('<fff',*(max(cur,mx) for cur,mx in s['values'])))
        return self.snapshot()
if os.name=='nt':
    K=C.WinDLL('kernel32',use_last_error=True)
    class PE(C.Structure):
        _fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('th32ProcessID',W.DWORD),('th32DefaultHeapID',C.c_size_t),('th32ModuleID',W.DWORD),('cntThreads',W.DWORD),('th32ParentProcessID',W.DWORD),('pcPriClassBase',W.LONG),('dwFlags',W.DWORD),('szExeFile',W.WCHAR*260)]
    class ME(C.Structure):
        _fields_=[('dwSize',W.DWORD),('th32ModuleID',W.DWORD),('th32ProcessID',W.DWORD),('GlblcntUsage',W.DWORD),('ProccntUsage',W.DWORD),('modBaseAddr',C.c_void_p),('modBaseSize',W.DWORD),('hModule',W.HMODULE),('szModule',W.WCHAR*256),('szExePath',W.WCHAR*260)]
    def proto(n,args,ret):
        f=getattr(K,n);f.argtypes=args;f.restype=ret;return f
    snap=proto('CreateToolhelp32Snapshot',[W.DWORD,W.DWORD],W.HANDLE)
    pfirst=proto('Process32FirstW',[W.HANDLE,C.POINTER(PE)],W.BOOL);pnext=proto('Process32NextW',[W.HANDLE,C.POINTER(PE)],W.BOOL)
    mfirst=proto('Module32FirstW',[W.HANDLE,C.POINTER(ME)],W.BOOL);mnext=proto('Module32NextW',[W.HANDLE,C.POINTER(ME)],W.BOOL)
    wait=proto('WaitForSingleObject',[W.HANDLE,W.DWORD],W.DWORD)
    close=proto('CloseHandle',[W.HANDLE],W.BOOL);op=proto('OpenProcess',[W.DWORD,W.BOOL,W.DWORD],W.HANDLE)
    rpm=proto('ReadProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)],W.BOOL)
    wpm=proto('WriteProcessMemory',[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)],W.BOOL)
    def snapshot_iter(flags,pid,T,first,nxt):
        h=snap(flags,pid);require(h not in (None,0,C.c_void_p(-1).value),'Не удалось перечислить процессы/модули.')
        try:
            e=T();e.dwSize=C.sizeof(T);ok=first(h,C.byref(e))
            while ok:
                yield e;ok=nxt(h,C.byref(e))
        finally:close(h)
    def discover():
        found=[]
        for p in snapshot_iter(2,0,PE,pfirst,pnext):
            if not p.szExeFile.lower().startswith('pcm'):continue
            pid=p.th32ProcessID
            try:
                for m in snapshot_iter(0x18,pid,ME,mfirst,mnext):
                    if m.szModule.lower()=='gamecyclingdll_master.dll':found.append((pid,int(m.modBaseAddr),str(m.szExePath)));break
            except TrainerError:continue
        require(len(found)==1,'Нужен один запущенный процесс PCM с загруженной GameCyclingDLL_Master.dll.')
        return found[0]
    class WinMem:
        def __init__(self,pid):
            self.pid=pid;self.h=op(0x100410,False,pid);self.wh=None;require(self.h,'Нет доступа для чтения процесса. Запусти игру и трейнер с одинаковыми правами.')
        def alive(self):return bool(self.h and wait(self.h,0)==0x102)
        def read(self,a,n):
            require(self.alive(),'Игровой процесс завершён.')
            b=C.create_string_buffer(n);got=C.c_size_t();require(rpm(self.h,a,b,n,C.byref(got)) and got.value==n,'Чтение памяти не удалось: '+hex(a));return b.raw
        def write(self,a,b):
            require(self.alive(),'Игровой процесс завершён.')
            if not self.wh:self.wh=op(0x100028,False,self.pid);require(self.wh,'Нет доступа на запись.')
            require(self.alive() and wait(self.wh,0)==0x102,'Игровой процесс завершён.')
            got=C.c_size_t();buf=C.create_string_buffer(b);require(wpm(self.wh,a,buf,len(b),C.byref(got)) and got.value==len(b),'Запись не удалась: '+hex(a))
        def close(self):
            if self.h:close(self.h);self.h=None
            if self.wh:close(self.wh);self.wh=None

def selftest():
    class Mock:
        def __init__(self):self.d={}
        def write(self,a,b):self.d.update({a+i:x for i,x in enumerate(b)})
        def read(self,a,n):return bytes(self.d.get(a+i,0) for i in range(n))
        def q(self,a,v):self.write(a,struct.pack('<Q',v))
        def i(self,a,v):self.write(a,struct.pack('<i',v))
        def f(self,a,v):self.write(a,struct.pack('<f',v))
    m=Mock();b=0x180000000;r=0x200000000;c=r+0x2000;s=r+0x4000;arr=r+0x8000;u=r+0xa000;mgr=r+0x100000;cy=mgr+0xce90;ph=r+0x400000
    for a,v in [(b+0xd5c788,r),(r+0xb18,c),(r+0xb10,s),(c+0x170,u),(c+0x38,arr),(c+0x40,arr+8),(arr,u),(u,b+0xb73660),(s+0x710,mgr),(mgr,b+0xb7a288),(mgr+0x5170,cy),(cy,b+0xb7aa88),(cy+0x490,ph),(ph,b+0xb175a0)]:m.q(a,v)
    for a,v in [(u+0x290,0),(u+0x28c,123),(mgr+0x5168,1),(cy+0x450,0)]:m.i(a,v)
    m.write(u+0x240,b'Prenskiy');m.q(u+0x250,8);m.q(u+0x258,15)
    for a,mx in OFFSETS:m.f(ph+a,50);m.f(ph+mx,100)
    for rva,sig in SIGS.items():m.write(b+rva,bytes.fromhex(sig))
    x=Resolver(m,b);x.verify();state=x.snapshot();assert state['name']=='Prenskiy';assert x.restore(state)['values']==[(100,100)]*3
    m.q(ph,b+0xb175a8)
    try:x.restore(state);raise AssertionError('wrong vtable accepted')
    except TrainerError:pass
    print('SELFTEST PASS: signatures, pointer resolver, per-rider cap restoration, invalid-type rejection (mock only).')

# Process attachment is independent from transient race objects.
SESSION_KEYS=('root','client','server','rider','phys','id','index')
def session_key(s):return (s.get('mode','road'),)+tuple(s[k] for k in SESSION_KEYS)
class RaceSession:
    def __init__(self):self.reset_process()
    def reset_process(self):
        self.current=None;self.samples=0;self.confirmed=None
    def clear_race(self):self.current=None;self.samples=0
    def observe(self,s):
        if self.current is not None and session_key(s)==session_key(self.current):self.samples+=1
        else:self.samples=1
        self.current=s
        return self.samples>=2
    def confirm(self):
        require(self.current is not None and self.samples>=2,'Гонщик ещё не определён.')
        self.confirmed=(self.current['id'],self.current['name'],self.current.get('mode','road'))
    def can_write(self):
        return self.current is not None and self.samples>=2 and self.confirmed==(self.current['id'],self.current['name'],self.current.get('mode','road'))

def sessiontest():
    t=RaceSession()
    a=dict(root=1,client=2,server=3,rider=4,phys=5,id=7052,index=134,name='Prenskiy')
    assert not t.observe(a) and not t.can_write()
    assert t.observe(a) and not t.can_write()
    t.confirm();assert t.can_write()
    t.clear_race();assert not t.can_write()
    b=dict(a,root=11,client=12,server=13,rider=14,phys=15,index=18)
    assert not t.observe(b) and not t.can_write()
    assert t.observe(b) and t.can_write()
    c=dict(b,id=1234,name='Other')
    t.observe(c);t.observe(c);assert not t.can_write()
    t.reset_process();t.observe(a);t.observe(a);assert not t.can_write()
    print('SESSIONTEST PASS: waiting, stable race, confirmation, race transition, same rider, different rider, process reset.')

def gui():
    import tkinter as tk
    from tkinter import ttk,messagebox
    root=tk.Tk();root.title('SST Ξ NITOKIN — PCM 26 Trainer 0.2');root.geometry('650x465');root.resizable(False,False)
    root.configure(bg='#202226');style=ttk.Style(root);style.theme_use('clam');style.configure('TFrame',background='#202226');style.configure('TLabel',background='#202226',foreground='#e4e4e4');style.configure('TButton',padding=8);style.configure('TCheckbutton',background='#202226',foreground='#e4e4e4');style.configure('TProgressbar',troughcolor='#34373a',background='#8dac80',bordercolor='#34373a')
    f=ttk.Frame(root,padding=18);f.pack(fill='both',expand=True)
    ttk.Label(f,text='PCM 26  /  ENERGY',font=('Segoe UI',18,'bold')).pack(anchor='w');ttk.Label(f,text='v1.11.3.694 · одиночный Pro Cyclist · обычная 3D-гонка').pack(anchor='w',pady=(1,8))
    process=tk.StringVar(value='Процесс: поиск игры…');ttk.Label(f,textvariable=process).pack(anchor='w')
    status=tk.StringVar(value='Можно включить удержание энергии в меню.');identity=tk.StringVar(value='Гонщик: ожидание этапа');ttk.Label(f,textvariable=identity,font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(5,0))
    labels=[];bars=[]
    for i,(a,mx) in enumerate(OFFSETS):
        label=tk.StringVar(value=f'Запас {i+1}: —');ttk.Label(f,textvariable=label).pack(anchor='w',pady=(8,2));bar=ttk.Progressbar(f,maximum=100);bar.pack(fill='x');labels.append(label);bars.append(bar)
    state={'mem':None,'r':None,'next_attach':0,'pending':False,'last_status':'','auto':True};session=RaceSession();freeze=tk.BooleanVar(value=False)
    def report(msg):
        status.set(msg)
        if msg!=state['last_status']:log('status',msg);state['last_status']=msg
    def empty():
        identity.set('Гонщик: ожидание поддерживаемого этапа')
        for i in range(3):labels[i].set(f'Запас {i+1}: —');bars[i]['value']=0
    def drop():
        session.reset_process();state['r']=None
        if state['mem']:state['mem'].close();state['mem']=None
        empty()
    def show(s):
        identity.set(f"Гонщик: {s['name']}  |  ID {s['id']}  |  индекс {s['index']}")
        for i,(cur,mx) in enumerate(s['values']):
            labels[i].set(f'Запас {i+1}  ·  {cur:.3f} / {mx:.3f}  ({100*cur/mx:.1f}%)');bars[i]['value']=max(0,min(100,100*cur/mx))
    def attach():
        state['next_attach']=time.monotonic()+2
        try:
            pid,b,path=discover();h=hashlib.sha256(Path(path).read_bytes()).hexdigest();profile=profile_for_file(path,h);require(profile is not None,'Неизвестная версия DLL. Запись запрещена.');m=WinMem(pid);state['mem']=m;r=Resolver(m,b,profile);r.verify();state['r']=r;session.reset_process();process.set(f'Процесс: подключён · PID {pid}');report('Ожидание 3D-гонки. Настройки сохраняются.');log('attach',pid)
        except Exception as e:drop();process.set('Процесс: ожидание игры / DLL');report(str(e))
    def connect():
        drop();state['auto']=True;state['next_attach']=0;attach()
    def confirm_rider():
        require(session.current is not None and session.samples>=2,'Дождись определения гонщика.')
        s=session.current;expected=session_key(s)
        require(messagebox.askyesno('Подтверждение одиночной игры',f"Подтверди, что {s['name']} (ID {s['id']}) — твой гонщик и ты играешь в одиночном режиме.\n\nДля этого гонщика в данном процессе следующие этапы будут подключаться автоматически. Запись в память экспериментальна."),'Запись отменена.')
        fresh=state['r'].snapshot();require(session_key(fresh)==expected,'Гонщик изменился во время подтверждения.')
        session.confirm()
    def fill():
        state['pending']=True
        report('Восстановление запланировано на ближайшую поддерживаемую гонку.')
    def toggle():
        if freeze.get():report('Удержание включено: ожидание подходящей гонки.')
        else:report('Удержание выключено.')
    buttons=ttk.Frame(f);buttons.pack(fill='x',pady=(12,5));ttk.Button(buttons,text='Переподключить',command=connect).pack(side='left');ttk.Button(buttons,text='Восстановить энергию',command=fill).pack(side='left',padx=8);ttk.Checkbutton(buttons,text='Не расходовать',variable=freeze,command=toggle).pack(side='left')
    def cancel_pending():state['pending']=False;report('Разовое восстановление отменено.')
    ttk.Button(f,text='Отменить разовое восстановление',command=cancel_pending).pack(anchor='w',pady=(0,4))
    ttk.Label(f,textvariable=status,wraplength=600).pack(anchor='w',pady=(4,0));ttk.Label(f,text='Только одиночная игра. Закрытие тренера прекращает запись.',font=('Segoe UI',9)).pack(anchor='w',pady=(7,0))
    def poll():
        try:
            if state['mem'] and not state['mem'].alive():
                drop();process.set('Процесс: игра закрыта');report('Ожидание нового запуска. Выбор функций сохранён.')
            if not state['r'] and state['auto'] and time.monotonic()>=state['next_attach']:attach()
            if not state['r']:return
            try:s=state['r'].snapshot()
            except Exception as e:
                session.clear_race();empty();report('Ожидание обычной 3D-гонки. Запись приостановлена.');return
            stable=session.observe(s);show(s)
            if not stable:report('Новый этап: проверка объекта гонщика…');return
            if not (freeze.get() or state['pending']):report('Гонщик определён. Режим чтения.');return
            try:
                if not session.can_write():confirm_rider()
                s=state['r'].restore(session.current);session.observe(s);show(s)
                state['pending']=False
                report('Удержание энергии активно.' if freeze.get() else 'Запасы восстановлены.')
            except Exception as e:
                # A write/confirmation failure must never cause repeated writes or dialogs.
                freeze.set(False);state['pending']=False;session.clear_race();session.confirmed=None;report('Запись остановлена: '+str(e));log('write_error',str(e))
        finally:root.after(350,poll)
    def quit_():state['auto']=False;drop();root.destroy()
    root.protocol('WM_DELETE_WINDOW',quit_);root.after(100,poll);root.mainloop()

def log(event,s):
    try:
        with open(Path(sys.executable if getattr(sys,'frozen',False) else __file__).with_name('trainer.log'),'a',encoding='utf-8') as f:f.write(time.strftime('%Y-%m-%d %H:%M:%S')+' '+event+' '+str(s)+'\n')
    except OSError:pass
if __name__=='__main__':
    if '--selftest' in sys.argv:selftest();sessiontest()
    elif os.name!='nt' or C.sizeof(C.c_void_p)!=8:sys.exit('Windows x64 / Python x64 required')
    else:gui()
