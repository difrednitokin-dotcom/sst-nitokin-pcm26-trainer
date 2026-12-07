"""Team-career morale events, matching the DLL's signed-byte accumulator.
Only neutralizes an existing, active, revealed negative event. No event creation,
no flag or duration writes. All operations fail closed on context changes.
"""
import struct
from core import require
from teamlive import scope
SIGS={0xf0396:'488b80080b0000488b88302000004c8b89c00300004c8b81b8030000',0xf03b7:'498b00395804751280781401750c80780e0075060fbe400c03d0'}

def _snapshot(x,ids):
    x.verify_group(SIGS)
    mode,root,gm=scope(x);require(mode=='team','Только карьера команды.')
    manager=x.ptr(gm+0x2030)
    def bounds():return struct.unpack('<QQ',x.m.read(manager+0x3b8,16))
    start,end=bounds();require((start==end==0) or (0x10000<=start<=end<0x800000000000 and (end-start)%8==0 and end-start<=8*100000),'Некорректный список морали.')
    raw=x.m.read(start,end-start) if end>start else b''
    ptrs=struct.unpack('<'+'Q'*(len(raw)//8),raw);require(len(set(ptrs))==len(ptrs),'Повтор события морали.')
    totals=dict.fromkeys(ids,0);penalties=dict.fromkeys(ids,0);relevant=[]
    for p in ptrs:
        require(0x10000<=p<0x800000000000,'Некорректное событие морали.')
        data=x.m.read(p,0x15);cid=struct.unpack_from('<i',data,4)[0]
        if cid not in totals:continue
        relevant.append((p,data));require(data[0x14] in (0,1),'Некорректный флаг морали.')
        if data[0x14]==1 and data[0xe]==0:
            v=struct.unpack_from('<b',data,0xc)[0];totals[cid]+=v
            if v<0:penalties[cid]+=1
    def validate():
        require(scope(x)==(mode,root,gm) and x.ptr(gm+0x2030)==manager and bounds()==(start,end) and (not raw or x.m.read(start,len(raw))==raw) and all(x.m.read(p,len(v))==v for p,v in relevant),'Список морали изменился.')
    validate()
    return totals,penalties,relevant,validate

def read_morale_details(x,ids):
    try:
        a,b,_,_=_snapshot(x,ids);return a,b
    except Exception:return {},{}

def read_morale(x,ids):return read_morale_details(x,ids)[0]

def neutralize_penalties(x,ids,guard):
    """One signed byte per event, only after caller verifies roster & menu.
    Refresh the complete snapshot after each write; never restore expired events.
    A failed guard aborts further writes. Not a guaranteed maximum morale.
    """
    ids=set(ids);require(ids and all(type(i) is int and i>0 for i in ids),'Гонщики не подтверждены.')
    guard();_,_,events,_=_snapshot(x,ids)
    targets=[(p,d) for p,d in events if d[0x14]==1 and d[0xe]==0 and struct.unpack_from('<b',d,0xc)[0]<0]
    for p,old in targets:
        guard();_,_,fresh,validate=_snapshot(x,ids)
        require(any(q==p and d==old for q,d in fresh),'Событие морали изменилось.')
        guard();validate();x.m.write(p+0xc,b'\0')
        require(x.m.read(p+0xc,1)==b'\0','Проверка записи морали не пройдена.')
    return len(targets)
