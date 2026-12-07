"""One-copy transaction, multi-rider, team & personnel changes and safe failures."""
from pathlib import Path
from tempfile import TemporaryDirectory
import desktop
from cdb import DB
from test_cdb_expansion import fixture

def main():
    with TemporaryDirectory() as tmp:
        p=Path(tmp);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';raw=fixture();src.write_bytes(raw)
        def call(action,**args):
            r=a.call(action,args);assert r['ok'],r;return r['data']
        call('open',path=str(src))
        ops=[dict(kind='edit',cid=7052,tid=168,values={'first':'Александр','height':'190','contract_start':'2028','contract_end':'2030'},limit=True),dict(kind='edit',cid=7,tid=12,values={'weight':'79','wage':'900','injury_time':'3'},limit=True),dict(kind='staff',tid=168,role='coach',id=1,values={'wage':'950','end':'2032'}),dict(kind='edit',cid=7052,tid=168,values={'potential':'6'},limit=True)]
        args=dict(source=str(src),operations=ops,filename='all.cdb')
        diff=call('batch_compare',**args);assert len(diff)==10,(len(diff),diff);assert src.read_bytes()==raw and not (p/'all.cdb').exists()
        out=Path(call('batch_save',**args));d=DB(out.read_bytes());assert d.vals('DYN_cyclist','gene_sz_firstname')==['Александр','Other'];assert d.vals('DYN_cyclist','gene_i_size')==[190,175];assert d.vals('DYN_cyclist','gene_i_weight')==[70,79];assert d.vals('DYN_contract_cyclist','finan_i_period_wage')==[500,900];assert d.vals('DYN_contract_cyclist','iYearBegin')==[2028,2025];assert d.vals('DYN_contract_cyclist','iYearEnd')==[2030,2028];assert d.vals('DYN_coach','finan_i_wage')==[950,200];assert d.vals('DYN_injury','gene_f_timeleft')==[12.,3.];assert src.read_bytes()==raw
        hist=call('cdb_history');assert len(hist)==1 and hist[0]['changes']==diff and hist[0]['backup'];assert Path(str(out)+'.nitokin.bak').read_bytes()==raw
        # Any invalid operation aborts all, including after valid edits.
        for name,invalid in [('bad_value',dict(kind='edit',cid=7,tid=12,values={'height':'999'})),('bad_contract',dict(kind='edit',cid=7,tid=12,values={'contract_start':'2040'})),('wrong_team',dict(kind='edit',cid=7,tid=168,values={'wage':'999'})),('wrong_staff',dict(kind='staff',tid=168,role='coach',id=2,values={'wage':'500'})),('unknown',dict(kind='other'))]:
            assert not a.call('batch_save',dict(args,operations=ops+[invalid],filename=name+'.cdb'))['ok'];assert not list(p.glob(name+'.cdb*'));assert src.read_bytes()==raw
        assert not a.call('batch_save',dict(args,source='other.cdb',filename='bad.cdb'))['ok']
        assert not a.call('batch_save',dict(args,filename='career.cdb'))['ok'];assert not a.call('batch_save',args)['ok']
        changed=DB(raw);changed.set('DYN_cyclist','gene_i_size',0,181);src.write_bytes(changed.packed());assert not a.call('batch_save',dict(args,filename='stale.cdb'))['ok'];assert not (p/'stale.cdb').exists()
        call('open',path=str(out));assert call('fields',cid=7,tid=12)['weight']['value']==79
    # Team/global fields and mass edits use one output, even across scopes.
    from test_trainer import fixture as numeric_fixture, table, chunk, pack_i
    import zlib
    with TemporaryDirectory() as tmp:
        p=Path(tmp);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';raw=numeric_fixture();src.write_bytes(raw)
        assert a.call('open',{'path':str(src)})['ok']
        ops=[dict(kind='edit',cid=7052,tid=168,values={'a_mountain':'85','fit':'100'},limit=True),dict(kind='edit',cid=7,tid=12,values={'a_mountain':'80','fit':'90'},limit=True),dict(kind='edit',cid=7052,tid=168,values={'budget':'123456','sponsor':'100000'},limit=True),dict(kind='edit',cid=7,tid=12,values={'budget':'555'},limit=True),dict(kind='edit',cid=7052,tid=168,values={'flat':'2.5'},limit=True)]
        result=a.call('batch_save',dict(source=str(src),operations=ops,filename='numeric.cdb'));assert result['ok'],result
        d=DB(Path(result['data']).read_bytes());assert d.vals('DYN_cyclist','charac_i_mountain')==[85,80];assert d.vals('DYN_cyclist','limit_i_mountain')==[85,80];assert d.vals('DYN_team','value_i_budget')==[123456,555];assert d.vals('DYN_cyclist_fitness','value_f_FIT')==[100,90];assert d.get('GAM_config','gene_f_punctureFrequency',0)==2.5;assert src.read_bytes()==raw
    # Recovery removes rows, so later operations must resolve indices on the staged DB.
    tables=[table('GAM_config',[('fkIDgamemode',0,[1])]),table('GAM_user',[('fkIDteam_duplicate',0,[168]),('game_i_active',0,[1])]),table('DYN_team',[('IDteam',0,[168]),('gene_sz_name',2,['Team'])]),table('DYN_cyclist',[('IDcyclist',0,[1,2,3]),('gene_sz_firstname',2,['A','B','C']),('gene_sz_lastname',2,['One','Two','Three']),('fkIDteam',0,[168]*3),('fkIDinjury',0,[10,20,0]),('fkIDcyclist_state',0,[2,3,1]),('fkIDrace',0,[0]*3)]),table('STA_cyclist_state',[('CONSTANT',2,['FREE','HARD_INJURY','SOFT_INJURY']),('IDcyclist_state',0,[1,2,3])]),table('DYN_injury',[('IDinjury',0,[10,20,30]),('fkIDinjury',0,[1,1,1]),('gene_f_timeleft',1,[12.,20.,30.])]),table('DYN_cyclist_fitness',[('IDcyclist',0,[1,2,3]),('value_f_injury',1,[5.,6.,0.]),('value_i_injury_num_days',0,[5,6,0])])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');packed=zlib.compress(raw);raw=pack_i(0xffffffff,len(raw),len(packed))+packed
    with TemporaryDirectory() as tmp:
        p=Path(tmp);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';src.write_bytes(raw);assert a.call('open',{'path':str(src)})['ok']
        ops=[dict(kind='edit',cid=1,tid=168,values={'injury_recover':'1'},bulkHeal=True),dict(kind='edit',cid=2,tid=168,values={'injury_time':'3'}),dict(kind='edit',cid=3,tid=168,values={'injury_recover':'1'},bulkHeal=True)]
        r=a.call('batch_save',dict(source=str(src),operations=ops,filename='heal.cdb'));assert r['ok'],r
        d=DB(Path(r['data']).read_bytes());assert d.vals('DYN_injury','IDinjury')==[20,30];assert d.vals('DYN_injury','gene_f_timeleft')==[3.,30.];assert d.vals('DYN_cyclist','fkIDinjury')==[0,20,0];assert src.read_bytes()==raw
    # Experimental creation is queued in the same output, after existing edits.
    zeros=('fkIDcontract','fkIDprevcontract','fkIDnextcontract','fkIDrace','fkIDlaststage','fkIDinjury','fkIDstaff_trainer','fkIDcyclist_leader','fkIDtraining_camp','gene_i_nb_total_victory')
    tables=[table('GAM_config',[('fkIDgamemode',0,[1])]),table('DYN_team',[('IDteam',0,[168,119]),('gene_sz_name',2,['Team','-'])]),table('DYN_cyclist',[('IDcyclist',0,[1,2]),('gene_sz_firstname',2,['A','B']),('gene_sz_lastname',2,['One','Prospect']),('gene_sz_firstlastname',2,['One A.','Prospect B.']),('fkIDteam',0,[168,119]),('fkIDyear_progression',0,[1,2]),('fkIDcyclist_state',0,[1,3]),('gene_sz_photo',2,['','']),('gene_sz_soundname',2,['','']),('gene_i_birthdate',0,[19990101,20070101]),('fkIDregion',0,[1,2])]+[(k,0,[0,0]) for k in zeros]),table('DYN_cyclist_progression',[('IDcyclist_progression',0,[1,2]),('fkIDcyclist',0,[1,2])]),table('DYN_cyclist_national_selection',[('IDcyclist_national_selection',0,[1,2])]),table('DYN_palmares_cyclist',[('IDpalmares_cyclist',0,[1,2]),('fkIDcyclist',0,[1,2]),('gene_sz_full_name',2,['A One','B Prospect'])]),table('DYN_palmares',[('IDpalmares',0,[1,2]),('fkIDpalmares_cyclist',0,[1,2]),('fkIDrace',0,[0,0]),('value_i_rank',0,[0,0]),('gene_i_value',0,[0,0]),('fkIDpalmares_type',0,[6,6])])]
    raw=chunk(0,chunk(1,b'\xdd'*4+pack_i(len(tables))+b''.join(tables)+b'\xee'*4),'cyanide database');packed=zlib.compress(raw);raw=pack_i(0xffffffff,len(raw),len(packed))+packed
    with TemporaryDirectory() as tmp:
        p=Path(tmp);desktop.CONFIG=p/'settings.json';a=desktop.Backend();src=p/'career.cdb';src.write_bytes(raw);assert a.call('open',{'path':str(src)})['ok']
        assert a.call('rider_template',{})['data']['id']==2
        ops=[dict(kind='edit',cid=1,tid=168,values={'first':'Changed'}),dict(kind='create',template=2,first='New',last='Rider')]
        r=a.call('batch_save',dict(source=str(src),operations=ops,filename='new.cdb'));assert r['ok'],r
        d=DB(Path(r['data']).read_bytes());assert d.vals('DYN_cyclist','IDcyclist')==[1,2,3];assert d.vals('DYN_cyclist','gene_sz_firstname')==['Changed','B','New'];assert src.read_bytes()==raw
    print('BATCH PASS: two riders, staff, contract pair, shared preview, original backup, invalid operation rollback, source identity, stale source, no overwrite, reopening copy.')
if __name__=='__main__':main()
