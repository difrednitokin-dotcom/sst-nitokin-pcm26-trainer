export type RiderItem={id:number,name:string,teamId?:number};
export type RosterScope='own'|'teams'|'all';
export type RosterData={riders:RiderItem[],teams:RiderItem[],ownerCid:number|null,ownerTid:number|null,cid:number,tid:number};
export function rosterChoices(data:RosterData,scope:RosterScope,tid:number){
 const names=new Map(data.teams.map(x=>[x.id,x.name]));
 const teamId=scope==='own'?data.ownerTid:tid;
 return data.riders.filter(r=>scope==='all'||teamId!==null&&r.teamId===teamId).map(r=>({...r,teamName:names.get(r.teamId??-1)??'',editorTeamId:names.has(r.teamId??-1)?r.teamId!:0}));
}
export function ownSelection(data:RosterData):{cid:number,tid:number}|null{
 if(data.ownerTid===null)return null;
 const members=data.riders.filter(r=>r.teamId===data.ownerTid);
 const member=members.find(r=>r.id===data.ownerCid)??members[0];
 return member?{cid:member.id,tid:data.ownerTid}:null;
}
