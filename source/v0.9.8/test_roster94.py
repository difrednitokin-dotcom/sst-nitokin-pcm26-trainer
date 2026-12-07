from pathlib import Path
from tempfile import TemporaryDirectory
import zlib,time
from test_trainer import chunk,table,pack_i
from career_roster import read_roster
from test_career_auto import Memory
from teamcareer import TeamCareer,CAREER_PROFILE,file_key
from live import Live
import desktop

def fixture():
    tables=[table('GAM_config',[('fkIDgamemode',0,[1]),('gene_i_seed',0,[45])]),table('GAM_user',[('fkIDteam_duplicate',0,[168]),('game_i_active',0,[1])]),table('DYN_team',[('IDteam',0,[168,212,12]),('gene_sz_name',2,['Main','Youth','Other'])]),table('DYN_u23_link',[('fkIDmain_team',0,[168]),('fkIDu23team',0,[212])]),table('DYN_cyclist',[('IDcyclist',0,[7052,7053,7]),('gene_sz_lastname',2,['Main','Youth','Other']),('gene_sz_firstname',2,['A','B','C']),('fkIDteam',0,[168,212,12])])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');p=zlib.compress(raw);return pack_i(0xffffffff,len(raw),len(p))+p

def main():
    with TemporaryDirectory() as td:
        p=Path(td)/'career.cdb';p.write_bytes(fixture());c=read_roster(p)
        assert [r['id'] for r in c['riders']]==[7052,7053] and c['youth']==[212] and c['riders'][1]['group']=='u23';assert c['key']==read_roster(p)['key']
        q=Path(td)/'other.cdb';q.write_bytes(p.read_bytes());assert read_roster(q)['key']!=c['key']
        desktop.CONFIG=Path(td)/'settings.json';backend=desktop.Backend();backend.presets[c['key']]={'__last__':{'changes':{'7052':[True,False,True,False]},'targets':{'7052':[90,0,95]}}};backend.store();restarted=desktop.Backend();assert restarted.presets==backend.presets
        restarted.roster_candidate=c;assert restarted.team_career_public()['lastSettings']['targets']['7052']==[90,0,95];assert not restarted.team_career.masks
    print('ROSTER 0.9.4 PASS: main and linked U23 only, independent career keys, persistent settings, no automatic writes after restart (synthetic CDB).')
if __name__=='__main__':main()
