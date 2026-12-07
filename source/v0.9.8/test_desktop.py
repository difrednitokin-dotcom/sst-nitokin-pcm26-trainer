from pathlib import Path
import tempfile
import desktop
from test_trainer import fixture
from cdb import DB

def main():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';src.write_bytes(fixture())
        def call(action,**kw):
            r=a.call(action,kw);assert r['ok'],r;return r['data']
        assert call('state')['pid'] is None
        call('flags',mode='itt',mask=[True,False,True]);call('theme',theme='light');b=desktop.Backend();assert b.flags['itt']==[True,False,True] and b.theme=='light'
        d=call('open',path=str(src));assert d['cid']==7052 and d['tid']==168
        f=call('fields',cid=7052,tid=168);assert f['skill']['value']==3 and f['a_mountain']['value']==70 and f['wage']['value']==500
        assert not a.call('save',dict(cid=7052,tid=168,values={'skill':'128'},filename='bad.cdb',limit=True))['ok']
        assert not a.call('save',dict(cid=7052,tid=168,values={'skill':'4'},filename='career.cdb',limit=True))['ok']
        out=call('save',cid=7052,tid=168,values={'a_mountain':'85','skill':'127','budget':'123456'},filename='copy.cdb',limit=True)
        copy=DB(Path(out).read_bytes());assert copy.get('DYN_cyclist','charac_i_mountain',0)==85 and copy.get('DYN_cyclist','limit_i_mountain',0)==85 and copy.get('DYN_procyclist','value_i_pcomp',0,True)==127 and copy.get('DYN_team','value_i_budget',0)==123456
        assert src.read_bytes()==fixture();assert len(call('browse',path=td)['items'])==2
        # confirmation must use matching token + current snapshot; writes only after confirmation.
        class MockLive:
            def __init__(self):self.s=dict(root=1,client=2,server=3,rider=4,phys=5,id=7052,index=34,name='Prenskiy',mode='itt',values=[(20,100)]*3);self.writes=0
            def snapshot(self):return self.s.copy()
            def energy(self,s,mask):self.writes+=1;assert mask==[True,False,True];return s
        a.live=MockLive();a.tick();a.tick();assert a.live.writes==0;token=call('state')['confirmation']['token'];assert not a.call('confirm',dict(token='bad',yes=True))['ok'];call('confirm',token=token,yes=True);a.tick();assert a.live.writes==1
        a.live.s['id']=123;a.tick();a.tick();assert a.live.writes==1 and call('state')['confirmation']
    print('DESKTOP PASS: settings, CDB fields and safe copy, picker, validation, matching confirmation and rider-change isolation (mock).')
if __name__=='__main__':main()
