from pathlib import Path
from tempfile import TemporaryDirectory
import zlib
import desktop
from cdb import DB
from test_trainer import chunk,table,pack_i

def fixture():
    tables=[table('GAM_config',[('fkIDgamemode',0,[1])]),table('GAM_user',[('fkIDteam_duplicate',0,[168]),('game_i_active',0,[1])]),table('DYN_cyclist',[('IDcyclist',0,[7052,7]),('gene_sz_firstname',2,['Vadim','Other']),('gene_sz_lastname',2,['Prenskiy','Rider']),('fkIDteam',0,[168,12]),('fkIDcontract',0,[3,4]),('gene_b_will_retire',4,[1,1]),('fkIDinjury',0,[9,10]),('gene_i_size',5,[180,175]),('gene_i_weight',4,[70,65]),('fkIDtype_rider',0,[1,2]),('value_f_potentiel',1,[.5,.6])]+[(k,0,[0,0]) for k in ('fkIDrace','fkIDnextcontract','fkIDstaff_trainer','fkIDcyclist_leader','fkIDworkplan','fkIDtraining_camp')]),table('DYN_injury',[('IDinjury',0,[9,10]),('gene_f_timeleft',1,[12.0,20.0])]),table('STA_type_rider',[('IDtype_rider',0,[1,2]),('CONSTANT',2,['tour','mountain'])]),table('DYN_team',[('IDteam',0,[168,12]),('gene_sz_name',2,['Team A','Team B'])]),table('DYN_contract_cyclist',[('IDcontract_cyclist',0,[3,4]),('fkIDcyclist',0,[7052,7]),('fkIDteam',0,[168,12]),('fkIDprevteam',0,[168,12]),('gene_b_active_contract',4,[1,1]),('finan_i_period_wage',0,[500,600]),('iYearBegin',5,[2025,2025]),('iYearEnd',5,[2027,2028]),('gene_i_hierarchy',4,[10,20])]),table('DYN_coach',[('IDcoach',0,[1,2]),('fkIDteam',0,[168,12]),('gene_sz_firstname',2,['A','B']),('gene_sz_lastname',2,['Coach','Coach']),('finan_i_wage',0,[100,200]),('gene_i_contract_end',5,[2028,2029]),('gene_i_work_amount',5,[20,40])])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');p=zlib.compress(raw);return pack_i(0xffffffff,len(raw),len(p))+p

def main():
    with TemporaryDirectory() as td:
        p=Path(td);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';raw=fixture();src.write_bytes(raw)
        def call(action,**args):
            r=a.call(action,args);assert r['ok'],r;return r['data']
        call('open',path=str(src));f=call('fields',cid=7052,tid=168);assert f['first']['value']=='Vadim' and len(f['specialty']['options'])==2 and 'transfer' in f
        args=dict(cid=7052,tid=168,values={'first':'Александр','last':'Very Long Name','height':'190','weight':'80','specialty':'2','contract_end':'2030','transfer':'12'},filename='edited.cdb',limit=False)
        changes=call('compare',**args);assert len(changes)==8 and not (p/'edited.cdb').exists();out=Path(call('save',**args));d=DB(out.read_bytes());assert d.vals('DYN_cyclist','gene_sz_firstname')==['Александр','Other'];assert d.vals('DYN_cyclist','gene_sz_lastname')==['Very Long Name','Rider'];assert d.vals('DYN_cyclist','gene_i_size')==[190,175];assert d.vals('DYN_cyclist','fkIDteam')==[12,12];assert d.vals('DYN_contract_cyclist','fkIDteam')==[12,12];assert d.vals('DYN_contract_cyclist','iYearEnd')==[2030,2028];assert src.read_bytes()==raw
        hist=call('cdb_history');assert len(hist)==1 and hist[0]['backup'] and hist[0]['changes']==changes
        restored=Path(call('cdb_restore',copy=out.name,filename='restored.cdb'));assert restored.read_bytes()==raw
        assert not a.call('cdb_restore',dict(copy=out.name,filename=src.name))['ok']
        (p/'edited.cdb.nitokin.bak').write_bytes(b'bad');assert not a.call('cdb_restore',dict(copy=out.name,filename='bad.cdb'))['ok']
        assert not a.call('save',dict(args,values={'specialty':'9'},filename='bad.cdb'))['ok'];assert not a.call('save',dict(args,values={'contract_start':'2040'},filename='bad.cdb'))['ok']
        assert call('coaches',tid=168)[0]['id']==1;assert not a.call('coach_save',dict(tid=168,coach=2,values={'wage':'999'},filename='bad.cdb'))['ok'];staff=Path(call('coach_save',tid=168,coach=1,values={'wage':'999','end':'2031'},filename='staff.cdb'));assert DB(staff.read_bytes()).vals('DYN_coach','finan_i_wage')==[999,200]
        assert f['retire']['value']==1 and f['injury_time']['value']==12
        care=Path(call('save',**dict(args,values={'retire':'0','injury_time':'1'},filename='care.cdb')))
        cd=DB(care.read_bytes());assert cd.vals('DYN_cyclist','gene_b_will_retire')==[0,1];assert cd.vals('DYN_injury','gene_f_timeleft')==[1,20]
        assert not a.call('save',dict(args,values={'injury_time':'0'},filename='invalid.cdb'))['ok']
        shared=DB(raw);shared.set('DYN_cyclist','fkIDinjury',1,9);src.write_bytes(shared.packed());call('open',path=str(src));assert 'injury_time' not in call('fields',cid=7052,tid=168)
        # Transfer refuses a rider with a pending contract and does not touch source.
        blocked=DB(raw);blocked.set('DYN_cyclist','fkIDnextcontract',0,4);src.write_bytes(blocked.packed());call('open',path=str(src));assert 'transfer' not in call('fields',cid=7052,tid=168)
    print('CDB EXPANSION PASS: variable-length Unicode, typed fields, contract dates, bounded transfer, coach isolation, exact preview, backup hash, history, restore copy, refusal of overwrite.')
if __name__=='__main__':main()
