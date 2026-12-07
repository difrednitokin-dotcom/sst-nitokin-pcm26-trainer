"""Read-only name resolution and stale-context regression tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import threading
import desktop
from career_name import find_name,name_from_save
from test_trainer import fixture

def main():
    with TemporaryDirectory() as t:
        root=Path(t);cloud=root/'Cloud'/'profile';cloud.mkdir(parents=True)
        p=cloud/'career.cdb';p.write_bytes(fixture());original=p.read_bytes()
        assert name_from_save(p,7052)=='Vadim Prenskiy'
        assert name_from_save(p,7) is None # Another rider is not the player.
        assert find_name(7052,root)=='Vadim Prenskiy'
        q=cloud/'second.cdb';q.write_bytes(fixture('Different','Rider'))
        assert find_name(7052,root) is None
        q.unlink();q.write_bytes(b'invalid')
        assert find_name(7052,root)=='Vadim Prenskiy';assert p.read_bytes()==original
        desktop.CONFIG=root/'settings.json';a=desktop.Backend()
        a.career=dict(cid=7052,form=91,fatigue=.26,fresh=95);a.career_token='career1'
        with patch('desktop.find_name',lambda cid:find_name(cid,root)):
            a.update_name();a.name_worker.join(3);assert not a.name_worker.is_alive()
        assert a.state()['career']['name']=='Vadim Prenskiy' and a.state()['career']['nameSource']=='cdb'
        a.snap={'id':7052,'name':'Prenskiy'};a.update_name();assert a.career_name=='Prenskiy' and a.name_source=='race'
        a.snap=None;a.update_name();assert a.career_name=='Prenskiy'
        # An in-flight search from another context may not override current name.
        a.career_token='career2';ready=threading.Event();release=threading.Event()
        def delayed(cid):ready.set();release.wait(3);return 'Old name'
        with patch('desktop.find_name',delayed):
            a.update_name();assert ready.wait(3);assert a.career_name is None
            a.career_token='career3';a.snap={'id':7052,'name':'New live name'};a.update_name();release.set();a.name_worker.join(3)
        assert a.career_name=='New live name' and a.name_source=='race'
        a.snap=None;a.drop();assert a.career_name is None and a.state()['career'] is None
    print('CAREER NAME PASS: read-only CDB, own ID, conflicting names, corrupt file, live priority, context change, asynchronous stale result, disconnect.')
if __name__=='__main__':main()
