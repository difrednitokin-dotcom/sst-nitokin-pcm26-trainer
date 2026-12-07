"""Read-only day-form indicator for road races. Server log prints rider+0x818.
Not a writer: changing it after race initialization may not update cached abilities.
"""
from core import require
SIGS={0x5d05f3:'8b9718080000488bc8',0x57b5e0:'8b871808000083e805660f6ec0'}
def read_day_form(x,s):
    try:
        require(s['mode']=='road','Road only')
        x.verify_group(SIGS)
        p=s['rider'];require(x.ptr(p)==x.base+x.rva(0xb7aa88) and x.i(p+0x3e8)==s['id'] and x.i(p+0x450)==0,'Rider mismatch')
        v=x.i(p+0x818);require(-5<=v<=5,'Unconfirmed form range')
        require(x.ptr(p)==x.base+x.rva(0xb7aa88) and x.i(p+0x3e8)==s['id'],'Rider changed')
        return v
    except Exception:return None
