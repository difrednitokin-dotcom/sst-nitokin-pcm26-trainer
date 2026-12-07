import {useEffect,useMemo,useRef,useState} from 'react';
import {Check,ChevronDown,Search} from 'lucide-react';
import {t} from '../i18n';
export type Choice={id:number,name:string,detail?:string,search?:string,disabled?:boolean};
const normalize=(s:string)=>s.normalize('NFD').replace(/\p{Diacritic}/gu,'').toLocaleLowerCase();
export function SearchSelect({items,value,onChange,label,disabled=false}:{items:Choice[],value:number,onChange:(id:number)=>void,label:string,disabled?:boolean}){
 const [open,setOpen]=useState(false),[query,setQuery]=useState(''),[page,setPage]=useState(0);
 const root=useRef<HTMLDivElement>(null),trigger=useRef<HTMLButtonElement>(null),search=useRef<HTMLInputElement>(null);
 const current=items.find(r=>r.id===value);
 const filtered=useMemo(()=>{const words=normalize(query.trim()).split(/\s+/).filter(Boolean);return items.filter(r=>{const hay=normalize(`${r.name} ${r.id} ${r.detail??''} ${r.search??''}`);return words.every(w=>hay.includes(w));});},[items,query]);
 const pageSize=60, pageIndex=Math.min(page,Math.max(0,Math.ceil(filtered.length/pageSize)-1));
 const close=()=>{setOpen(false);setQuery('');setPage(0);};
 useEffect(()=>{if(!open)return;search.current?.focus();const listener=(e:PointerEvent)=>{if(!root.current?.contains(e.target as Node))close();};document.addEventListener('pointerdown',listener);return()=>document.removeEventListener('pointerdown',listener);},[open]);
 useEffect(()=>{if(disabled)close();},[disabled]);
 return <div ref={root} className="min-w-0 w-full space-y-1" onKeyDown={e=>{if(e.key==='Escape'){e.stopPropagation();close();trigger.current?.focus();}}}>
  <button ref={trigger} type="button" aria-label={label} aria-expanded={open} disabled={disabled||!items.length} className="flex items-center justify-between gap-2 w-full rounded-lg border border-slate-200/80 dark:border-white/[0.1] liquid-glass-sub px-2.5 py-2 text-xs text-left disabled:opacity-50" onClick={()=>{if(open)close();else setOpen(true);}}><span className="min-w-0 truncate">{current?`${current.name} · ID ${current.id}`:label}</span><ChevronDown className={'w-3.5 h-3.5 shrink-0 text-slate-400 '+(open?'rotate-180':'')}/></button>
  {open&&<div className="rounded-xl border border-white/70 dark:border-white/[0.1] liquid-glass-card p-2 space-y-2">
   <div className="flex items-center gap-2 rounded-lg border border-slate-200/80 dark:border-white/[0.1] liquid-glass-sub px-2"><Search className="w-3.5 h-3.5 text-slate-400 shrink-0"/><input ref={search} value={query} onChange={e=>{setQuery(e.target.value);setPage(0);}} aria-label={t('Поиск по имени или ID')} placeholder={t('Поиск по имени или ID')} className="w-full min-w-0 py-2 text-xs outline-none bg-transparent"/></div>
   <div className="text-[10px] text-slate-500 px-1">{t('Найдено: {0}',filtered.length.toLocaleString())}</div>
   <div className="max-h-[224px] overflow-y-auto trainer-scroll space-y-0.5">{filtered.slice(pageIndex*pageSize,(pageIndex+1)*pageSize).map(r=><button key={r.id} type="button" disabled={r.disabled} className={'flex gap-2 items-center w-full rounded-lg p-2 text-left text-xs disabled:opacity-40 '+(r.id===value?'bg-blue-50 dark:bg-[#1c2b42] text-[#2563eb]':'hover:bg-slate-100 dark:hover:bg-[#1B263E]')} onClick={()=>{close();onChange(r.id);trigger.current?.focus();}}><span className="min-w-0 flex-1"><span className="block break-words">{r.name} · ID {r.id}</span>{r.detail&&<span className="block text-[10px] text-slate-500 dark:text-slate-400">{r.detail}</span>}</span>{r.id===value&&<Check className="w-3.5 h-3.5 shrink-0"/>}</button>)}{!filtered.length&&<p className="p-2 text-xs text-slate-500">{t('Ничего не найдено')}</p>}</div>
   {filtered.length>pageSize&&<div className="flex items-center justify-between text-xs"><button type="button" disabled={pageIndex===0} className="px-2 py-1 rounded liquid-glass-sub disabled:opacity-40" onClick={()=>setPage(pageIndex-1)}>←</button><span>{pageIndex+1} / {Math.ceil(filtered.length/pageSize)}</span><button type="button" disabled={(pageIndex+1)*pageSize>=filtered.length} className="px-2 py-1 rounded liquid-glass-sub disabled:opacity-40" onClick={()=>setPage(pageIndex+1)}>→</button></div>}
  </div>}
 </div>;
}
