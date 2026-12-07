"""Read-only CDB roster discovery. A candidate is not proof of loaded career."""
import hashlib,json
from pathlib import Path
from cdb import DB,check
from teamcareer import file_key
from savefinder import discover

def read_roster(path):
    p=Path(path);stamp=file_key(p);check(stamp[1]<=100_000_000,'CDB too large');d=DB(p.read_bytes());check(file_key(p)==stamp,'CDB changed')
    check(d.get('GAM_config','fkIDgamemode',0)==1,'Not team career')
    tids=set(d.vals('DYN_team','IDteam'));owned={v for v,a in zip(d.vals('GAM_user','fkIDteam_duplicate'),d.vals('GAM_user','game_i_active')) if a and v in tids};check(len(owned)==1,'Unknown owner team');tid=owned.pop()
    youth=set()
    if 'DYN_u23_link' in d.tables:
        youth={u for m,u in zip(d.vals('DYN_u23_link','fkIDmain_team'),d.vals('DYN_u23_link','fkIDu23team')) if m==tid and u in tids and u!=tid}
    rows=[dict(id=i,name=f'{n} {f}',teamId=k,group='main' if k==tid else 'u23') for i,n,f,k in zip(d.vals('DYN_cyclist','IDcyclist'),d.vals('DYN_cyclist','gene_sz_lastname'),d.vals('DYN_cyclist','gene_sz_firstname'),d.vals('DYN_cyclist','fkIDteam')) if k==tid or k in youth]
    check(0<len(rows)<=100 and len({r['id'] for r in rows})==len(rows),'Invalid roster')
    seed=d.get('GAM_config','gene_i_seed',0) if 'gene_i_seed' in d.tables['GAM_config'] else None
    career_key=hashlib.sha256(json.dumps([str(p.resolve()),tid,seed]).encode()).hexdigest()
    return dict(path=p,stamp=stamp,tid=tid,riders=rows,key=career_key,youth=sorted(youth))

def candidates(expected_tid=None):
    files,_=discover()
    for item in files[:12]:
        try:
            r=read_roster(item['path'])
            if expected_tid is None or r['tid']==expected_tid or expected_tid in r['youth']:return r
        except Exception:continue
    return None
