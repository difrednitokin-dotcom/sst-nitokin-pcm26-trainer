"""Read-only career display-name lookup. Never used to authorize memory writes."""
import os
from pathlib import Path
from cdb import DB

def name_from_save(path, cid):
    try:
        p=Path(path); before=p.stat()
        if not 0<before.st_size<=64*1024*1024:return None
        d=DB(p.read_bytes()); after=p.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):return None
        if d.get('GAM_config','fkIDgamemode',0)!=2 or d.vals('DYN_procyclist','fkIDcyclist')!=[cid]:return None
        row=d.row('DYN_cyclist','IDcyclist',cid)
        first=d.get('DYN_cyclist','gene_sz_firstname',row);last=d.get('DYN_cyclist','gene_sz_lastname',row)
        name=' '.join(x.strip() for x in (first,last) if x.strip())
        return name if 0<len(name)<=128 and all(c.isprintable() and c!='\ufffd' for c in name) else None
    except Exception:return None

def find_name(cid, root=None):
    root=Path(root) if root is not None else Path(os.environ.get('APPDATA',str(Path.home())))/'Pro Cycling Manager 2026'
    files=[]
    for folder in ('Cloud','WeeklySaves','Users','Saves'):
        p=root/folder
        if not p.is_dir():continue
        try:
            for f in p.rglob('*'):
                if f.suffix.lower()!='.cdb' or not f.is_file():continue
                try:files.append((f.stat().st_mtime_ns,f))
                except OSError:continue
        except OSError:continue
    # Bounded work in background. Do not pick arbitrarily between different names.
    names=set()
    for _,p in sorted(files,key=lambda x:x[0],reverse=True)[:24]:
        n=name_from_save(p,cid)
        if n:names.add(n)
        if len(names)>1:return None
    return next(iter(names)) if len(names)==1 else None
