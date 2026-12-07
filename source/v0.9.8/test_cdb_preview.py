from pathlib import Path
from tempfile import TemporaryDirectory
import zlib
import desktop
from cdb import DB
from test_trainer import fixture,table,chunk,pack_i
from saveinfo import preview

def sample(mode=2,profile=(7052,),owned=(168,)):
    tables=[table('GAM_config',[('fkIDgamemode',0,[mode])]),table('DYN_cyclist',[('IDcyclist',0,[7,7052,9,10]),('gene_sz_firstname',2,['Other','Vadim','Mate','Free']),('gene_sz_lastname',2,['A','Prenskiy','B','C']),('fkIDteam',0,[12,168,168,0])]),table('DYN_team',[('IDteam',0,[12,168,99]),('gene_sz_name',2,['Other Team','My Team','Empty Team'])]),table('DYN_procyclist',[('fkIDcyclist',0,list(profile))]),table('GAM_user',[('fkIDteam_duplicate',0,list(owned)),('game_i_active',0,[1]*len(owned))])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');p=zlib.compress(raw);return pack_i(0xffffffff,len(raw),len(p))+p

def main():
    with TemporaryDirectory() as td:
        p=Path(td);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';src.write_bytes(sample());broken=p/'bad.cdb';broken.write_bytes(b'bad');team=p/'team.cdb';team.write_bytes(sample(1));amb=p/'amb.cdb';amb.write_bytes(sample(2,(7052,7)));ambteam=p/'ambteam.cdb';ambteam.write_bytes(sample(1,owned=(168,12)))
        def call(action,**kw):
            r=a.call(action,kw);assert r['ok'],r;return r['data']
        opened=call('open',path=str(src));assert opened['ownerCid']==7052 and opened['ownerTid']==168 and opened['cid']==7052
        assert [r['id'] for r in opened['riders'] if r['teamId']==opened['ownerTid']]==[7052,9]
        meta=call('save_previews',paths=[str(src),str(broken),str(team)]);assert meta[str(src)]['ridersCount']==4 and meta[str(src)]['teamsCount']==3 and meta[str(src)]['sizeBytes']==src.stat().st_size
        assert meta[str(broken)]['statsStatus']=='unavailable' and a.source==src and a.mode==2
        assert not a.call('save_previews',{'paths':[str(src)]*5})['ok']
        assert set(call('fields',cid=10,tid=0))=={'first','last'} # no accidental team budget for an unassigned rider
        assert call('open',path=str(team))['ownerTid']==168
        assert call('open',path=str(amb))['ownerTid'] is None
        assert call('open',path=str(ambteam))['ownerTid'] is None
        src.write_bytes(fixture());assert preview(src)['ridersCount']==2 and preview(src)['teamsCount']==2
        assert len(call('browse',path=td)['items'])==5
    print('CDB PREVIEW/OWNER PASS: counts, size, invalid file, cache refresh, independent editor, correct own team (not first row), ambiguous profiles, unassigned rider.')
if __name__=='__main__':main()
