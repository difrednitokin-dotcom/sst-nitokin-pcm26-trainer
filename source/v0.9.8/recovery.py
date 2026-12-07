"""Experimental CDB recovery of an off-race rider. Copy-only, no live writes."""
import math, struct as S, zlib
from cdb import DB, check, chunk, children, u, CC

T='DYN_cyclist'; I='DYN_injury'; F='DYN_cyclist_fitness'

def recovery_plan(d,cid):
    r=d.row(T,'IDcyclist',cid)
    states=dict(zip(d.vals('STA_cyclist_state','CONSTANT'),d.vals('STA_cyclist_state','IDcyclist_state')))
    check(all(k in states for k in ('FREE','HARD_INJURY','SOFT_INJURY')),'Неизвестные статусы гонщика')
    injury=d.get(T,'fkIDinjury',r); state=d.get(T,'fkIDcyclist_state',r)
    check(injury>0 and d.vals(T,'fkIDinjury').count(injury)==1,'Травма не подтверждена')
    check(state in (states['HARD_INJURY'],states['SOFT_INJURY']) and d.get(T,'fkIDrace',r)==0,'Восстановление доступно только вне гонки')
    ir=d.row(I,'IDinjury',injury); fr=d.row(F,'IDcyclist',cid)
    check(d.get(I,'fkIDinjury',ir)>0 and math.isfinite(d.get(I,'gene_f_timeleft',ir)),'Некорректная травма')
    # Reject any new schema that introduces another explicit injury reference.
    for table, cols in d.tables.items():
        if table not in (T,I) and not table.startswith('STA_'):
            check('fkIDinjury' not in cols,'Есть неизвестные ссылки на травму')
    return r,ir,fr,injury,states['FREE']

def _remove_numeric_row(d,table,row):
    """Rebuild only the numeric injury table. Preserve all other table bytes."""
    b=d.b; cols=d.tables[table]; n=next(iter(cols.values())).count
    check(n>1 and 0<=row<n,'Нельзя удалить запись травмы')
    check(all(c.count==n and c.typ in (0,1,3,4,5) and c.pool is None for c in cols.values()),'Неизвестная структура травм')
    def rebuild(p,k,e,body):
        head=bytearray(b[p:k]); S.pack_into('<I',head,4,len(head)+len(body)+4)
        return bytes(head)+body+CC
    def padded(data):return data+b'\0'*(-len(data)%4)
    def parts(p,k,e):
        pos=k; out=[]
        for q,t,a,z in children(b,k,e-4):
            out.extend((bytes(b[pos:q]),rewrite(q,t,a,z)));pos=z
        out.append(bytes(b[pos:e-4]));return rebuild(p,k,e,b''.join(out))
    def rewrite(p,t,k,e):
        if t in (0,1,0x12):return parts(p,k,e)
        if t==0x10:
            name=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii')
            return parts(p,k,e) if name==table else bytes(b[p:e])
        if t==0x11:
            check(e-k==8 and u(b,k)==n,'Неверный счётчик строк');return rebuild(p,k,e,S.pack('<I',n-1))
        if t!=0x20:return bytes(b[p:e])
        name=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii');c=cols[name]
        if c.typ==3:
            vals=c.values(b);del vals[row];raw=bytearray((len(vals)+7)//8)
            for i,v in enumerate(vals):raw[i//8]|=v<<(i%8)
            data=padded(bytes(raw))
        else:
            w=S.calcsize(c.fmt());check(0<=c.end-c.start-n*w<4,'Неверная длина столбца');raw=bytes(b[c.start:c.start+n*w]);data=padded(raw[:row*w]+raw[(row+1)*w:])
        pos=k;out=[]
        for q,tt,a,z in children(b,k,e-4):
            out.extend((bytes(b[pos:q]),rebuild(q,a,z,data) if tt==0x22 else bytes(b[q:z])));pos=z
        out.append(bytes(b[pos:e-4]));return rebuild(p,k,e,b''.join(out))
    old={k:c.values(b) for k,c in cols.items()};t,k,e=chunk(b,0,len(b));raw=rewrite(0,t,k,e);packed=zlib.compress(raw,6);new=DB(S.pack('<III',0xffffffff,len(raw),len(packed))+packed)
    for k,vals in old.items():check(new.vals(table,k)==vals[:row]+vals[row+1:],'Ошибка удаления строки '+k)
    d.b=new.b;d.tables=new.tables

def recover(d,cid):
    r,ir,fr,injury,free=recovery_plan(d,cid)
    d.set(T,'fkIDinjury',r,0);d.set(T,'fkIDcyclist_state',r,free)
    d.set(F,'value_f_injury',fr,0);d.set(F,'value_i_injury_num_days',fr,0)
    _remove_numeric_row(d,I,ir);d.changes.append((I,'-row',ir,injury,None))
    check(injury not in d.vals(I,'IDinjury') and injury not in d.vals(T,'fkIDinjury'),'Ссылка на удалённую травму')
    return injury
