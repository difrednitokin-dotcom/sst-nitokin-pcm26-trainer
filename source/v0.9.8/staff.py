"""CDB personnel editor, only recognized fields and selected-team rows."""
from cdb import check
ROLES={
 'coach':('DYN_coach','IDcoach',{'wage':('finan_i_wage',0,100000000),'end':('gene_i_contract_end',0,2100),'work':('gene_i_work_amount',0,32767)}),
 'physician':('DYN_physician','IDphysician',{'wage':('finan_i_wage',0,100000000),'end':('gene_i_contract_end',0,2100),'talent':('gene_i_talent',1,9)}),
 'scout':('DYN_scout','IDscout',{'wage':('finan_i_wage',0,100000000),'end':('gene_i_contract_end',0,2100),'talent':('gene_i_TR',1,7)}),
}
def members(d,tid,role):
    check(type(tid) is int and tid>0 and role in ROLES,'Недоступный персонал')
    d.row('DYN_team','IDteam',tid)
    t,idcol,spec=ROLES[role]
    if t not in d.tables:return []
    ids=d.vals(t,idcol);teams=d.vals(t,'fkIDteam');first=d.vals(t,'gene_sz_firstname');last=d.vals(t,'gene_sz_lastname')
    check(len(set(ids))==len(ids)==len(teams)==len(first)==len(last),'Некорректный список персонала')
    cols={k:d.vals(t,c) for k,(c,lo,hi) in spec.items() if c in d.tables[t]}
    return [dict(id=i,name=first[j]+' '+last[j],fields={k:v[j] for k,v in cols.items()},limits={k:spec[k][1:] for k in cols}) for j,i in enumerate(ids) if i>0 and teams[j]==tid]

def update(d,tid,role,id,values):
    check(role in ROLES and isinstance(values,dict) and values,'Недоступные параметры персонала')
    row=next((x for x in members(d,tid,role) if x['id']==id),None);check(row is not None,'Сотрудник не принадлежит выбранной команде')
    t,idcol,spec=ROLES[role];r=d.row(t,idcol,id)
    clean=[]
    for k,v in values.items():
        check(k in row['fields'],'Недоступное поле');c,lo,hi=spec[k];v=int(str(v));check(lo<=v<=hi,'Вне диапазона');clean.append((c,v))
    for c,v in clean:d.set(t,c,r,v)
    check(d.changes,'Нет изменений')
