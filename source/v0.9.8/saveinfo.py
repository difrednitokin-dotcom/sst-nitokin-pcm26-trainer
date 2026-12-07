"""Read-only, bounded CDB metadata cache. Never replaces the open editor DB."""
from functools import lru_cache
from pathlib import Path
from cdb import DB, check
import struct

@lru_cache(maxsize=512)
def _counts(path, size, mtime, ctime):
    try:
        p=Path(path)
        with p.open('rb') as f:
            header=f.read(12)
            check(len(header)==12,'Invalid CDB')
            magic,raw,packed=struct.unpack('<III',header)
            check(magic==0xffffffff and packed==size-12 and 0<raw<600_000_000 and size<=200_000_000,'Invalid CDB')
            d=DB(header+f.read(size-12))
        r=d.col('DYN_cyclist','IDcyclist').count
        t=d.col('DYN_team','IDteam').count
        return dict(ridersCount=r,teamsCount=t,statsStatus='ok')
    except Exception:
        return dict(statsStatus='unavailable')

def preview(path):
    try:
        p=Path(path).resolve();check(p.is_file() and p.suffix.lower()=='.cdb','Invalid CDB')
        s=p.stat()
        info=_counts(str(p),s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        after=p.stat()
        if (after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(s.st_size,s.st_mtime_ns,s.st_ctime_ns):
            return dict(statsStatus='unavailable')
        return dict(sizeBytes=s.st_size,**info)
    except Exception:
        return dict(statsStatus='unavailable')
