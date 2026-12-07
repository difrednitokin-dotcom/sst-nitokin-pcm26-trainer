import ctypes
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import core,desktop,system_features
from system_features import NativeWindow

def main():
    n=NativeWindow('test');n.hwnd=lambda:123
    calls=[];n._fn=lambda name,args,result:lambda *a: calls.append((name,a)) or True
    n.set_topmost(True);n.set_topmost(False)
    for (_,a),z in zip(calls,(-1,-2)):
        assert a[0]==123 and a[1].value==ctypes.c_void_p(z).value
        assert a[-1]&0x4000 and a[-1]&0x0010 and a[-1]&3==3 and not a[-1]&4
    n._fn=lambda *a:lambda *b:False
    with patch.object(system_features.C,'get_last_error',lambda:5,create=True):
        try:n.set_topmost(True)
        except OSError:pass
        else:raise AssertionError('native failure must propagate')
    signatures={**desktop.SIGS,**desktop.EXTRA_SIGS,**desktop.TEAM_SIGS,**desktop.TEAM_CAREER_SIGS,**desktop.DAYFORM_SIGS,**desktop.MORALE_SIGS}
    base=0x180000000
    class Probe:
        instances=[]
        match=True
        def __init__(self,pid):self.closed=False;self.writes=0;self.instances.append(self)
        def read(self,a,n):return bytes.fromhex(signatures[a-base]) if self.match else bytes(n)
        def close(self):self.closed=True
        def write(self,*a):self.writes+=1;raise AssertionError('write forbidden')
    with TemporaryDirectory() as d:
        p=Path(d)/'unknown.dll';p.write_bytes(b'unknown version');cfg=Path(d)/'settings.json'
        with patch.object(desktop,'CONFIG',cfg),patch.object(desktop,'os',SimpleNamespace(name='nt')),patch.object(core,'discover',lambda:(123,base,p),create=True),patch.object(core,'WinMem',Probe,create=True):
            for match,status in [(True,'unverified'),(False,'unsupported')]:
                Probe.match=match;a=desktop.Backend();a.tick();info=a.state()['gameInfo']
                assert info['compatibility']==status and info['pid']==123
                assert info['signatureMatched']==(len(signatures) if match else 0) and info['signatureTotal']==len(signatures)
                assert a.live is None and a.mem is None and a.pid is None
                assert Probe.instances[-1].closed and Probe.instances[-1].writes==0
                assert not a.call('career_hold',{})['ok']
    print('SYSTEM 0.9.1 PASS: asynchronous native topmost flags, error handling, unknown DLL matching/mismatching signature diagnostics, no live writer, handle closed.')
if __name__=='__main__':main()
