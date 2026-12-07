export type EditOp={kind:'edit',cid:number,tid:number,values:Record<string,string>,limit:boolean,bulkHeal?:boolean};
export type StaffOp={kind:'staff',tid:number,role:string,id:number,values:Record<string,string>};
export type CreateOp={kind:'create',template:number,first:string,last:string};
export type Operation=EditOp|StaffOp|CreateOp;
export type Draft=Record<string,Operation>;
export type DraftHistory={draft:Draft,undo:Draft[]};
export function fieldGroup(k:string,cid:number,tid:number){return ['budget','sponsor'].includes(k)?`team:${tid}`:['balance','flat','fall'].includes(k)?`global:${k}`:`rider:${cid}`;}
export function valueOf(d:Draft,k:string,cid:number,tid:number){const op=d[fieldGroup(k,cid,tid)];return op?.kind==='edit'?op.values[k]:undefined;}
export function patchField(d:Draft,cid:number,tid:number,k:string,v:string,baseline:string|undefined,limit:boolean,bulkHeal=false):Draft{
 const key=fieldGroup(k,cid,tid),prev=d[key];const op:EditOp=prev?.kind==='edit'?{...prev,values:{...prev.values}}:{kind:'edit',cid,tid,values:{},limit};
 op.limit=limit;
 if(v===baseline)delete op.values[k];else op.values[k]=v;
 if(k==='injury_recover'){delete op.values.injury_time;op.bulkHeal=bulkHeal;}
 if(k==='injury_time'){delete op.values.injury_recover;op.bulkHeal=false;}
 const next={...d};if(Object.keys(op.values).length)next[key]=op;else delete next[key];return next;
}
export function patchStaff(d:Draft,tid:number,role:string,id:number,k:string,v:string,baseline:string):Draft{
 const key=`staff:${tid}:${role}:${id}`,prev=d[key];const op:StaffOp=prev?.kind==='staff'?{...prev,values:{...prev.values}}:{kind:'staff',tid,role,id,values:{}};
 if(v===baseline)delete op.values[k];else op.values[k]=v;
 const next={...d};if(Object.keys(op.values).length)next[key]=op;else delete next[key];return next;
}
export const countDraft=(d:Draft)=>Object.values(d).reduce((n,op)=>n+(op.kind==='create'?1:Object.keys(op.values).length),0);
export function pushDraft(h:DraftHistory,next:Draft):DraftHistory{return {draft:next,undo:[...h.undo.slice(-99),h.draft]};}
