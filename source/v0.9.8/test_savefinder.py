from pathlib import Path
import os,tempfile
from unittest.mock import patch
import desktop,savefinder

def main():
    with tempfile.TemporaryDirectory() as td:
        home=Path(td);game=home/savefinder.GAME
        a=game/'Cloud'/'123';a.mkdir(parents=True)
        first=a/'Career.cdb';first.write_bytes(b'fixture');os.utime(first,(100,100))
        second=a/'ProCyclist.CDB';second.write_bytes(b'fixture');os.utime(second,(200,200))
        (a/'empty.cdb').touch();(a/'notes.txt').write_text('ignore')
        desktop.CONFIG=home/'settings.json';backend=desktop.Backend()
        with patch('savefinder.roots',return_value=[game,game]):
            result=backend.call('browse',{})
            assert result['ok'],result
            d=result['data'];assert d['path']==str(a) and d['discovery']=='found'
            assert [x['name'] for x in d['items']]==['ProCyclist.CDB','Career.cdb']
            assert d['items'][0]['modified']==200
            b=game/'Cloud'/'456';b.mkdir();third=b/'Team.cdb';third.write_bytes(b'team');os.utime(third,(300,300))
            w=game/'WeeklySaves'/'123';w.mkdir(parents=True);old=w/'Backup.cdb';old.write_bytes(b'backup');os.utime(old,(50,50))
            d=backend.call('browse',{'path':'@saves'})['data'];assert d['path']=='@saves' and len(d['items'])==4
            assert d['items'][0]['folder']==str(b) and d['items'][-1]['name']=='Backup.cdb'
            assert backend.call('browse',{'path':str(b)})['data']['items'][0]['name']=='Team.cdb'
            with patch.object(savefinder,'MAX_FILES',2):
                d=backend.call('browse',{})['data'];assert d['truncated'] and len(d['items'])==2
        with patch('savefinder.roots',return_value=[home/'missing']),patch.dict(os.environ,{'APPDATA':str(home/'missing')}),patch.object(Path,'home',return_value=home):
            d=backend.call('browse',{})['data'];assert d['discovery']=='empty' and d['path']==str(home)
        assert first.read_bytes()==second.read_bytes()==b'fixture' and third.read_bytes()==b'team'
    print('SAVE DISCOVERY PASS: nested profiles, deduplication, newest-first, multi-profile, backups, limit, empty fallback, manual selection, read-only.')
if __name__=='__main__':main()
