from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import desktop
from cdb import DB, CDBError
from recovery import T,I,F,recovery_plan

def main(path):
    raw=path.read_bytes();original=DB(raw)
    ids=original.vals(T,'IDcyclist');eligible=[];racing=[]
    for cid,inj,race in zip(ids,original.vals(T,'fkIDinjury'),original.vals(T,'fkIDrace')):
        if not inj:continue
        if race:racing.append(cid)
        try:recovery_plan(original,cid);eligible.append(cid)
        except CDBError:pass
    assert eligible and racing
    # choose injured rider with nonzero residual fitness injury to test both fields
    cid=next(c for c in eligible if original.get(F,'value_f_injury',original.row(F,'IDcyclist',c))>0)
    r,ir,fr,inj,free=recovery_plan(original,cid);tid=original.get(T,'fkIDteam',r)
    with TemporaryDirectory() as td:
        p=Path(td);desktop.CONFIG=p/'settings.json';src=p/'career.cdb';src.write_bytes(raw);a=desktop.Backend()
        assert a.call('open',{'path':str(src)})['ok']
        def call(action,**args):
            resp=a.call(action,args);assert resp['ok'],resp;return resp.get('data')
        args=dict(cid=cid,tid=tid,values={'injury_recover':'1'})
        assert 'injury_recover' in call('fields',cid=cid,tid=tid)
        diff=call('compare',**args);assert len(diff)==5 and any(x['column']=='-row' for x in diff)
        assert not a.call('save',dict(args,values={'injury_recover':'1','injury_time':'1'},filename='bad.cdb'))['ok']
        for c in racing[:3]:
            team=original.get(T,'fkIDteam',original.row(T,'IDcyclist',c));assert 'injury_recover' not in call('fields',cid=c,tid=team);assert not a.call('save',dict(args,cid=c,tid=team,filename='bad.cdb'))['ok']
        healthy=next(c for c,i in zip(ids,original.vals(T,'fkIDinjury')) if not i);team=original.get(T,'fkIDteam',original.row(T,'IDcyclist',healthy));assert not a.call('save',dict(args,cid=healthy,tid=team,filename='bad.cdb'))['ok']
        for mode in (2,1):
            a.mode=mode;name=f'recovered_{mode}.cdb';dest=Path(call('save',**args,filename=name));out=DB(dest.read_bytes())
            assert out.get(T,'fkIDinjury',r)==0 and out.get(T,'fkIDcyclist_state',r)==free and out.get(F,'value_f_injury',fr)==0 and out.get(F,'value_i_injury_num_days',fr)==0
            for table,cols in original.tables.items():
                for col,c in cols.items():
                    nc=out.col(table,col)
                    if table==I:
                        before=original.vals(table,col);assert out.vals(table,col)==before[:ir]+before[ir+1:];continue
                    if (table,col) in {(T,'fkIDinjury'),(T,'fkIDcyclist_state'),(F,'value_f_injury'),(F,'value_i_injury_num_days')}:
                        before=original.vals(table,col);after=out.vals(table,col);idx=r if table==T else fr;assert all(x==y for j,(x,y) in enumerate(zip(before,after)) if j!=idx);continue
                    assert c.count==nc.count and original.b[c.start:c.end]==out.b[nc.start:nc.end],(table,col)
                    if c.pool:assert original.b[c.pool[0]:c.pool[1]]==out.b[nc.pool[0]:nc.pool[1]],(table,col)
            assert src.read_bytes()==raw
            restored=Path(call('cdb_restore',copy=name,filename=f'restored_{mode}.cdb'));assert restored.read_bytes()==raw
        # Team mode simulation on actual career data, mixed healthy and injured.
        a.mode=1
        by_team={}
        for c in eligible:
            team=original.get(T,'fkIDteam',original.row(T,'IDcyclist',c));by_team.setdefault(team,[]).append(c)
        team,targets=next((tt,cs) for tt,cs in by_team.items() if len(cs)>=2 and any(original.get(T,'fkIDteam',original.row(T,'IDcyclist',c))==tt for c in racing))
        healthy=next(c for c,tt,i in zip(ids,original.vals(T,'fkIDteam'),original.vals(T,'fkIDinjury')) if tt==team and not i)
        active=next(c for c in racing if original.get(T,'fkIDteam',original.row(T,'IDcyclist',c))==team)
        req=dict(tid=team,ids=targets[:2]+[healthy],values={'injury_recover':'1'},filename='batch.cdb')
        assert not a.call('team_save',dict(req,ids=targets[:2]+[active],filename='bad.cdb'))['ok']
        dest=Path(call('team_save',**req));out=DB(dest.read_bytes());removed={original.get(T,'fkIDinjury',original.row(T,'IDcyclist',c)) for c in targets[:2]}
        assert set(original.vals(I,'IDinjury'))-set(out.vals(I,'IDinjury'))==removed
        for c,old,new in zip(ids,original.vals(T,'fkIDinjury'),out.vals(T,'fkIDinjury')):assert new==(0 if c in targets[:2] else old)
        assert src.read_bytes()==raw
        assert not (p/'bad.cdb').exists()
    assert path.read_bytes()==raw
    print(f'REAL RECOVERY PASS: {len(eligible)} eligible off-race riders, {len(racing)} racing injured; both editor modes, preview, unrelated cells and pools unchanged, invalid requests rejected, backup restores byte-exact source.')
if __name__=='__main__':
    if len(sys.argv)>1:main(Path(sys.argv[1]))
