"""Desktop-only helpers. Never writes to the game process."""
import ctypes as C
from ctypes import wintypes as W
import os, hashlib, threading
from pathlib import Path
LANGUAGES=('ru','en','uk','de','es','it','pl','da','nb','nl','pt','cs','sv')
ALIASES={'no':'nb','nn':'nb','ua':'uk'}
def normalize_language(tag):
    code=str(tag or '').replace('_','-').split('-')[0].lower()
    code=ALIASES.get(code,code)
    return code if code in LANGUAGES else 'en'
def windows_language():
    if os.name=='nt':
        try:
            name=C.create_unicode_buffer(85)
            if C.windll.kernel32.GetUserDefaultUILanguage():
                lcid=C.windll.kernel32.GetUserDefaultUILanguage()
                if C.windll.kernel32.LCIDToLocaleName(lcid,name,len(name),0):return normalize_language(name.value)
        except (OSError,AttributeError):pass
    import locale
    return normalize_language(locale.getlocale()[0])
def version_of(path):
    if os.name!='nt' or not path:return None
    try:
        v=C.WinDLL('version',use_last_error=True);dummy=W.DWORD()
        v.GetFileVersionInfoSizeW.argtypes=[W.LPCWSTR,C.POINTER(W.DWORD)];v.GetFileVersionInfoSizeW.restype=W.DWORD
        n=v.GetFileVersionInfoSizeW(str(path),C.byref(dummy))
        if not n or n>16*1024*1024:return None
        buf=C.create_string_buffer(n);v.GetFileVersionInfoW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p];v.GetFileVersionInfoW.restype=W.BOOL
        if not v.GetFileVersionInfoW(str(path),0,n,buf):return None
        p=C.c_void_p();size=W.UINT();v.VerQueryValueW.argtypes=[C.c_void_p,W.LPCWSTR,C.POINTER(C.c_void_p),C.POINTER(W.UINT)];v.VerQueryValueW.restype=W.BOOL
        if not v.VerQueryValueW(buf,'\\',C.byref(p),C.byref(size)) or size.value<52:return None
        f=C.cast(p,C.POINTER(W.DWORD));
        if f[0]!=0xFEEF04BD:return None
        a,b=f[2],f[3];return f'{a>>16}.{a&65535}.{b>>16}.{b&65535}'
    except (OSError,ValueError,AttributeError):return None
def process_path(pid):
    if os.name!='nt':return None
    k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE;k.CloseHandle.argtypes=[W.HANDLE]
    h=k.OpenProcess(0x1000,False,pid)
    if not h:return None
    try:
        b=C.create_unicode_buffer(32768);n=W.DWORD(len(b));k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)];k.QueryFullProcessImageNameW.restype=W.BOOL
        return b.value if k.QueryFullProcessImageNameW(h,0,b,C.byref(n)) else None
    finally:k.CloseHandle(h)
def game_info(pid,path,hashes):
    digest=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    known=digest in hashes
    from compatibility import describe
    version,build=describe(digest) if known else (None,None)
    if known and version is None:version,build='1.11.3.694','26323369'
    return dict(pid=pid,version=version_of(process_path(pid)),dllVersion=version_of(path),supportedVersion=version,supportedBuild=build,compatibility='checking' if known else 'unsupported',sha256=digest)

def position(value):
    if isinstance(value,(list,tuple)) and len(value)==2 and all(type(x) is int and -100000<x<100000 for x in value):return list(value)
    return None

def clamp_position(x,y,width,height,work):
    l,t,r,b=work
    return max(l,min(x,r-min(width,r-l))),max(t,min(y,b-min(height,b-t)))

class NativeWindow:
    def __init__(self,title):self.title=title;self.icons=[]
    def _fn(self,name,args,result):
        f=getattr(C.WinDLL('user32',use_last_error=True),name);f.argtypes=args;f.restype=result;return f
    def hwnd(self):
        h=self._fn('FindWindowW',[W.LPCWSTR,W.LPCWSTR],W.HWND)(None,self.title)
        if not h:return None
        p=W.DWORD();self._fn('GetWindowThreadProcessId',[W.HWND,C.POINTER(W.DWORD)],W.DWORD)(h,C.byref(p))
        return h if p.value==os.getpid() else None
    def set_topmost(self,enabled):
        h=self.hwnd()
        if not h:raise RuntimeError('Window unavailable')
        # Asynchronous cross-thread Z-order request; do not call WebView's
        # synchronous property setter while handling a JS bridge request.
        z=C.c_void_p(-1 if enabled else -2)
        flags=0x0001|0x0002|0x0010|0x0200|0x4000
        if not self._fn('SetWindowPos',[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT],W.BOOL)(h,z,0,0,0,0,flags):
            raise OSError(C.get_last_error(),'SetWindowPos failed')
    def rect(self,h):
        r=W.RECT()
        if not self._fn('GetWindowRect',[W.HWND,C.POINTER(W.RECT)],W.BOOL)(h,C.byref(r)):return None
        return r.left,r.top,r.right,r.bottom
    def get_position(self):
        h=self.hwnd()
        if not h or self._fn('IsIconic',[W.HWND],W.BOOL)(h):return None
        r=self.rect(h);return list(r[:2]) if r else None
    def restore_position(self,xy):
        h=self.hwnd();xy=position(xy)
        if not h or xy is None:return
        r=self.rect(h)
        if not r:return
        class MI(C.Structure):_fields_=[('cbSize',W.DWORD),('rcMonitor',W.RECT),('rcWork',W.RECT),('dwFlags',W.DWORD)]
        pt=W.POINT(*xy);monitor=self._fn('MonitorFromPoint',[W.POINT,W.DWORD],W.HANDLE)(pt,2);mi=MI();mi.cbSize=C.sizeof(mi)
        if not self._fn('GetMonitorInfoW',[W.HANDLE,C.POINTER(MI)],W.BOOL)(monitor,C.byref(mi)):return
        w=mi.rcWork;x,y=clamp_position(*xy,r[2]-r[0],r[3]-r[1],(w.left,w.top,w.right,w.bottom))
        self._fn('SetWindowPos',[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT],W.BOOL)(h,None,x,y,0,0,0x0001|0x0004|0x0010|0x4000)
    def icon(self,path):
        h=self.hwnd()
        if not h:return
        load=self._fn('LoadImageW',[W.HINSTANCE,W.LPCWSTR,W.UINT,C.c_int,C.c_int,W.UINT],W.HANDLE)
        send=self._fn('SendMessageW',[W.HWND,W.UINT,W.WPARAM,W.LPARAM],C.c_ssize_t)
        for kind,size in ((0,16),(1,32)):
            icon=load(None,str(path),1,size,size,0x0010)
            if icon:self.icons.append(icon);send(h,0x0080,kind,icon)
    def release(self):
        for h in self.icons:self._fn('DestroyIcon',[W.HANDLE],W.BOOL)(h)
        self.icons.clear()

TRAY_TEXT={
'ru':('Открыть трейнер','Выход'),'en':('Open trainer','Exit'),'uk':('Відкрити трейнер','Вихід'),'de':('Trainer öffnen','Beenden'),'es':('Abrir trainer','Salir'),'it':('Apri trainer','Esci'),'pl':('Otwórz trainer','Zakończ'),'da':('Åbn trainer','Afslut'),'nb':('Åpne trainer','Avslutt'),'nl':('Trainer openen','Afsluiten'),'pt':('Abrir trainer','Sair'),'cs':('Otevřít trainer','Ukončit'),'sv':('Öppna trainer','Avsluta')}
class Tray:
    def __init__(self,window,image,language):self.window=window;self.image=image;self.language=language;self.icon=None;self.hidden=False
    def hide(self):
        import pystray
        from PIL import Image
        if self.icon is None:
            a,b=TRAY_TEXT.get(self.language(),TRAY_TEXT['en'])
            self.icon=pystray.Icon('nitokin-pcm26',Image.open(self.image).copy(),'SST Ξ NITOKIN · PCM 26',pystray.Menu(pystray.MenuItem(a,self.show,default=True),pystray.MenuItem(b,self.exit)))
            ready=threading.Event();errors=[]
            def setup(icon):
                try:icon.visible=True
                except Exception as e:errors.append(e)
                finally:ready.set()
            self.icon.run_detached(setup=setup)
            if not ready.wait(4) or errors:
                self.stop();raise RuntimeError('Системный трей недоступен')
        self.window.hide();self.hidden=True
    def show(self,*args):
        self.window.show();self.window.restore();self.hidden=False
        self.stop()
    def exit(self,*args):
        self.stop();self.window.destroy()
    def stop(self):
        icon=self.icon;self.icon=None
        if icon:icon.stop()
