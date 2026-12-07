"""Experimental free prospect cloning for verified PCM26 career schemas only.
Never overwrite source; raw append preserves existing cells and unknown tables.
"""
import struct as S,zlib
from collections import Counter
from cdb import DB,check,chunk,children,u,AA,BB,CC,DD
SKILL_LABELS={
'Sk_Perf_FitPeak':'Навык: пик формы','Sk_Perf_Mental':'Навык: психология','Sk_Perf_Training':'Навык: тренировки','Sk_Perso_Charism':'Навык: харизма','Sk_Perso_Learning':'Навык: обучение','Sk_Perso_Connections':'Навык: связи','Sk_Explo_Info':'Навык: информация','Sk_Explo_Passion':'Навык: увлечённость','Sk_Explo_Observation':'Навык: наблюдение','Sk_InRace_Technic':'Навык: техника','Sk_InRace_Stealth':'Навык: скрытность','Sk_InRace_SuperLead':'Навык: лидерство'}

def sync_name(d,cid):
    t='DYN_cyclist';r=d.row(t,'IDcyclist',cid);first=d.get(t,'gene_sz_firstname',r);last=d.get(t,'gene_sz_lastname',r)
    if 'gene_sz_firstlastname' in d.tables[t]:d.set(t,'gene_sz_firstlastname',r,last+(' '+first[0]+'.' if first else ''))
    if 'DYN_palmares_cyclist' in d.tables and 'fkIDcyclist' in d.tables['DYN_palmares_cyclist']:
        t='DYN_palmares_cyclist';rows=[i for i,x in enumerate(d.vals(t,'fkIDcyclist')) if x==cid]
        for i in rows:d.set(t,'gene_sz_full_name',i,first+' '+last)

def _repack(raw):
    p=zlib.compress(raw,6);return S.pack('<III',0xffffffff,len(raw),len(p))+p

def append_clone(d,table,row,overrides):
    """Append one row; preserve raw cells, string and int-list pools, and padding alignment."""
    b=d.b;cols=d.tables[table];n=next(iter(cols.values())).count
    check(0<=row<n and set(overrides)<=set(cols),'Некорректный шаблон')
    def rebuild(p,k,e,body):
        head=bytearray(b[p:k]);S.pack_into('<I',head,4,len(head)+len(body)+4);return bytes(head)+body+CC
    def padded(x):return x+b'\0'*(-len(x)%4)
    def parts(p,k,e):
        nodes=list(children(b,k,e-4));pos=k;out=[]
        for q,t,a,z in nodes:
            out.append(bytes(b[pos:q]));out.append(rewrite(q,t,a,z));pos=z
        out.append(bytes(b[pos:e-4]));return rebuild(p,k,e,b''.join(out))
    def rewrite(p,t,k,e):
        if t in (0,1):return parts(p,k,e)
        if t==0x10:
            name=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii')
            if name!=table:return bytes(b[p:e])
            return parts(p,k,e)
        if t==0x11:
            check(e-k==8 and u(b,k)==n,'Неверный счётчик строк');return rebuild(p,k,e,S.pack('<I',n+1))
        if t==0x12:return parts(p,k,e)
        if t!=0x20:return bytes(b[p:e])
        name=bytes(b[p+24:k-4]).split(b'\0')[0].decode('ascii');c=cols[name];v=overrides.get(name);pool=None
        if c.typ in (0,1,4,5):
            f=c.fmt();w=S.calcsize(f);check(0<=c.end-c.start-n*w<4,'Размер столбца');data=bytes(b[c.start:c.start+n*w]);cell=S.pack('<'+f,v) if name in overrides else data[row*w:(row+1)*w];data=padded(data+cell)
        elif c.typ==3:
            c.values(b);data=bytearray(b[c.start:c.start+(n+7)//8]);bit=((data[row//8]>>(row%8))&1) if name not in overrides else v;check(bit in (0,1),'Неверный бит')
            if n%8==0:data.append(0)
            mask=1<<(n%8);data[n//8]=(data[n//8]&~mask)|(bit<<(n%8));data=padded(bytes(data))
        elif c.typ in (2,11):
            check(c.pool and c.end-c.start==n*4,'Неизвестный формат пула');lengths=list(S.unpack_from('<'+'I'*n,b,c.start));unit=1 if c.typ==2 else 4;start,end=c.pool;check(sum(lengths)*unit==end-start,'Неверная длина пула');off=start+sum(lengths[:row])*unit;cell=bytes(b[off:off+lengths[row]*unit]);length=lengths[row]
            if name in overrides:
                check(c.typ==2 and isinstance(v,str) and '\0' not in v and len(v.encode())<=255,'Некорректная строка');cell=v.encode()+b'\0';length=len(cell)
            data=bytes(b[c.start:c.end])+S.pack('<I',length);raw=bytes(b[start:end])+cell;pool=S.pack('<I',len(raw))+padded(raw)
        else:raise ValueError('Неподдерживаемый тип столбца: '+name)
        out=[];pos=k
        for q,tt,a,z in children(b,k,e-4):
            out.append(bytes(b[pos:q]));out.append(rebuild(q,a,z,data) if tt==0x22 else rebuild(q,a,z,pool) if tt==0x23 and pool is not None else bytes(b[q:z]));pos=z
        out.append(bytes(b[pos:e-4]));return rebuild(p,k,e,b''.join(out))
    t,k,e=chunk(b,0,len(b));raw=rewrite(0,t,k,e);new=DB(_repack(raw));check(next(iter(new.tables[table].values())).count==n+1,'Счётчик не увеличился');d.b=new.b;d.tables=new.tables
    for name,value in overrides.items():check(d.get(table,name,n)==value,'Ошибка нового поля: '+name)
    d.changes.append((table,'+row',n,None,overrides.get(next(iter(cols)), 'new')))
    return n

# A deliberately narrow template: inactive unsigned prospect, no contract, scout,
# selection or race references, one progression, one national selection and one
# zero-result palmares placeholder. No existing rider or history is replaced.
T='DYN_cyclist';P='DYN_cyclist_progression';N='DYN_cyclist_national_selection';PC='DYN_palmares_cyclist';PR='DYN_palmares'
def _template_data(d):
    # Resolve unassigned sentinel from the actual team table rather than assume ID 119.
    tid=[i for i,n in zip(d.vals('DYN_team','IDteam'),d.vals('DYN_team','gene_sz_name')) if n.strip()=='-'];check(len(tid)==1,'Не определена команда свободных гонщиков');tid=tid[0]
    keys=('IDcyclist','fkIDteam','fkIDcontract','fkIDprevcontract','fkIDnextcontract','fkIDrace','fkIDlaststage','fkIDinjury','fkIDstaff_trainer','fkIDcyclist_leader','fkIDtraining_camp','gene_i_nb_total_victory','fkIDyear_progression','fkIDcyclist_state','gene_sz_photo','gene_sz_soundname','gene_sz_firstname','gene_sz_lastname','gene_i_birthdate','fkIDregion')
    v={k:d.vals(T,k) for k in keys};zero=keys[2:12];ids=v['IDcyclist'];progress=Counter(d.vals(P,'fkIDcyclist'));national=Counter(d.vals(N,'IDcyclist_national_selection'));palids=d.vals(PC,'IDpalmares_cyclist');palc=d.vals(PC,'fkIDcyclist');palmap={c:i for c,i in zip(palc,palids)};palcount=Counter(palc);results=Counter(d.vals(PR,'fkIDpalmares_cyclist'))
    forbidden=set()
    for table,cols in d.tables.items():
        if table in (T,P,N,PC,PR):continue
        for col in ('fkIDcyclist','fkIDcyclist_chief','IDcyclist','IDcyclist_season','IDcyclist_satisfaction','IDtransfer_available_cyclist','IDcareer_precontract_cyclist'):
            if col in cols:forbidden.update(d.vals(table,col))
    forbidden.update(v['fkIDcyclist_leader']);prog_ids=dict(zip(d.vals(P,'fkIDcyclist'),d.vals(P,'IDcyclist_progression')))
    resultids=d.vals(PR,'fkIDpalmares_cyclist');safe_pal={x for x,ra,rank,val,ty in zip(resultids,d.vals(PR,'fkIDrace'),d.vals(PR,'value_i_rank'),d.vals(PR,'gene_i_value'),d.vals(PR,'fkIDpalmares_type')) if ra==rank==val==0 and ty==6}
    return [dict(id=cid,name=v['gene_sz_firstname'][i]+' '+v['gene_sz_lastname'][i],birth=v['gene_i_birthdate'][i],region=v['fkIDregion'][i]) for i,cid in enumerate(ids) if v['fkIDteam'][i]==tid and v['fkIDcyclist_state'][i]==3 and all(v[k][i]==0 for k in zero) and not v['gene_sz_photo'][i] and not v['gene_sz_soundname'][i] and cid not in forbidden and progress[cid]==national[cid]==palcount[cid]==1 and v['fkIDyear_progression'][i]==prog_ids.get(cid) and results[palmap.get(cid)]==1 and palmap.get(cid) in safe_pal]
def find_template(d):
    xs=_template_data(d);check(xs,'Подходящий свободный гонщик не найден');return xs[-1]
def create_rider(d,template,first,last):
    check(type(template) is int and any(x['id']==template for x in _template_data(d)),'Шаблон больше не подходит');check(all(isinstance(x,str) and x.strip() and '\0' not in x and len(x.strip().encode())<=100 for x in (first,last)),'Некорректное имя');first,last=first.strip(),last.strip()
    r=d.row(T,'IDcyclist',template);p=d.row(P,'fkIDcyclist',template);n=d.row(N,'IDcyclist_national_selection',template);pc=d.row(PC,'fkIDcyclist',template);pr=d.row(PR,'fkIDpalmares_cyclist',d.get(PC,'IDpalmares_cyclist',pc))
    cid=max(d.vals(T,'IDcyclist'))+1;pid=max(d.vals(P,'IDcyclist_progression'))+1;pal=max(d.vals(PC,'IDpalmares_cyclist'))+1;record=max(d.vals(PR,'IDpalmares'))+1
    check(cid<2**31 and pid<2**31 and pal<2**31 and record<2**31,'ID вне диапазона')
    append_clone(d,T,r,{'IDcyclist':cid,'gene_sz_firstname':first,'gene_sz_lastname':last,'gene_sz_firstlastname':last+' '+first[0]+'.','fkIDyear_progression':pid})
    append_clone(d,P,p,{'IDcyclist_progression':pid,'fkIDcyclist':cid});append_clone(d,N,n,{'IDcyclist_national_selection':cid});append_clone(d,PC,pc,{'IDpalmares_cyclist':pal,'fkIDcyclist':cid,'gene_sz_full_name':first+' '+last});append_clone(d,PR,pr,{'IDpalmares':record,'fkIDpalmares_cyclist':pal})
    # Confirm complete cross-table links after parsing the final container.
    final=DB(d.packed());check(final.get(T,'fkIDyear_progression',final.row(T,'IDcyclist',cid))==pid and final.get(P,'fkIDcyclist',final.row(P,'IDcyclist_progression',pid))==cid and final.get(PC,'fkIDcyclist',final.row(PC,'IDpalmares_cyclist',pal))==cid and final.get(PR,'fkIDpalmares_cyclist',final.row(PR,'IDpalmares',record))==pal,'Связи нового гонщика не подтверждены');final.row(N,'IDcyclist_national_selection',cid)
    return cid
