"""Optional regression test on a private PCM26 career passed as a path; no bundled save."""
import sys,hashlib,struct as S
from pathlib import Path
from tempfile import TemporaryDirectory
from cdb import DB
from ridercreate import find_template,create_rider
import desktop

def raw_prefix(d,t,k,n):
    c=d.col(t,k);b=d.b
    if n==0:return b''
    if c.typ==3:return tuple(c.values(b)[:n])
    if c.typ in (2,11):
        if c.pool is None:return bytes(b[c.start:c.end])
        lengths=bytes(b[c.start:c.start+n*4]);ls=S.unpack('<'+'I'*n,lengths);start,_=c.pool;return lengths,bytes(b[start:start+sum(ls)*(1 if c.typ==2 else 4)])
    w=S.calcsize(c.fmt());return bytes(b[c.start:c.start+w*n])

def main(path):
    raw=path.read_bytes();original=DB(raw);cid=original.vals('DYN_procyclist','fkIDcyclist')[0];r=original.row('DYN_cyclist','IDcyclist',cid);tid=original.get('DYN_cyclist','fkIDteam',r)
    with TemporaryDirectory() as td:
        p=Path(td);desktop.CONFIG=p/'settings.json';src=p/'career.cdb';src.write_bytes(raw);a=desktop.Backend()
        def call(action,**kw):
            response=a.call(action,kw);assert response['ok'],response;return response['data']
        info=call('open',path=str(src));assert info['ownerCid']==cid and info['ownerTid']==tid
        fields=call('fields',cid=cid,tid=tid);assert fields['potential']['max']==6 and fields['potential']['value']==original.get('DYN_cyclist','value_f_potentiel',r)
        assert len([k for k in fields if k.startswith('skilltree_')])==12
        assert fields['retire']['value'] in (0,1)
        skills={k:'3' for k in fields if k.startswith('skilltree_')}
        edited=Path(call('save',cid=cid,tid=tid,values={'first':'Тест','last':'Гонщик','potential':'6',**skills,'skill':'127','retire':str(1-fields['retire']['value'])},filename='edited.cdb',limit=False))
        d=DB(edited.read_bytes());assert d.get('DYN_cyclist','gene_sz_firstlastname',r)=='Гонщик Т.' and d.get('DYN_cyclist','value_f_potentiel',r)==6
        assert d.get('DYN_procyclist','value_i_pcomp',0)==127
        assert all(x==3 for x in d.vals('DYN_procyclist_skilltree','value_i_level'))
        oldbits=original.vals('DYN_cyclist','gene_b_will_retire');newbits=d.vals('DYN_cyclist','gene_b_will_retire');assert [i for i,(x,y) in enumerate(zip(oldbits,newbits)) if x!=y]==[r]
        assert src.read_bytes()==raw
        template=call('rider_template');result=call('rider_create',template=template['id'],first='Тестовый',last='Гонщик',filename='new.cdb');new=DB(Path(result['path']).read_bytes());newid=result['id'];assert newid not in original.vals('DYN_cyclist','IDcyclist')
        assert new.get('DYN_cyclist','gene_sz_firstname',new.row('DYN_cyclist','IDcyclist',newid))=='Тестовый'
        increased={'DYN_cyclist','DYN_cyclist_progression','DYN_cyclist_national_selection','DYN_palmares_cyclist','DYN_palmares'}
        assert set(new.tables)==set(original.tables)
        for t,cols in original.tables.items():
            assert set(cols)==set(new.tables[t])
            for k,c in cols.items():
                assert new.col(t,k).count==c.count+(t in increased),(t,k)
                if c.typ in (0,1,2,3,4,5,11):
                    assert raw_prefix(original,t,k,c.count)==raw_prefix(new,t,k,c.count),(t,k)
                else:assert bytes(original.b[c.start:c.end])==bytes(new.b[new.col(t,k).start:new.col(t,k).end]),(t,k)
        assert src.read_bytes()==raw and path.read_bytes()==raw
        hist=call('cdb_history');assert len(hist)==2 and all(x['backup'] for x in hist)
        restored=Path(call('cdb_restore',copy='new.cdb',filename='restored.cdb'));assert restored.read_bytes()==raw
        assert not a.call('rider_create',dict(template=cid,first='A',last='B',filename='bad.cdb'))['ok']
        assert not a.call('rider_create',dict(template=template['id'],first='A',last='B',filename=src.name))['ok']
        print(f'REAL CAREER PASS: {len(original.tables)} tables, {info["info"]["ridersCount"]} -> {len(new.vals("DYN_cyclist","IDcyclist"))} riders, {info["info"]["teamsCount"]} team records; new ID {newid}, five linked rows, original cells unchanged, bit isolation, skill tree, name sync, backup/restore and overwrite refusal. Game load not tested.')
if __name__=='__main__':
    if len(sys.argv)==2:main(Path(sys.argv[1]))
    else:print('REAL CAREER: skipped; pass a local career.cdb path')
