import {Database,FolderOpen,Save,Power,FileCheck,HelpCircle} from 'lucide-react';
import {t,currentLanguage} from '../i18n';
import {Accordion} from './GeminiAccordion';
import {sizeLabel} from './SaveList';
import type {CdbFileInfo} from '../types/trainer';

export function CdbGuide({info,onBrowse,connected,careerType,disabled=false}:{info?:CdbFileInfo,onBrowse:()=>void,connected:boolean,careerType?:string,disabled?:boolean}){

 const steps=[
  {Icon:Power,title:'Сохрани карьеру и закрой игру',description:'Редактор работает с локальным файлом, а не с памятью игры.'},
  {Icon:FolderOpen,title:'Открой файл сохранения .cdb',description:'Выбери актуальное сохранение своей карьеры.'},
  {Icon:Save,title:'Измени параметры и сохрани копию',description:'Новый файл появится рядом с оригиналом. Оригинал не изменится.'},
  {Icon:FileCheck,title:'Запусти игру и загрузи новую копию',description:'Изменения появятся после загрузки изменённого сохранения.'},
 ];
 return <div className="space-y-2"><section className="rounded-xl border border-white/70 dark:border-white/[0.1] liquid-glass-card p-3 space-y-2"><div className="flex flex-wrap items-center justify-between gap-2"><div className="flex flex-wrap items-center gap-2 min-w-0"><Database className="w-4 h-4 text-blue-600 dark:text-blue-400 shrink-0"/><strong className="text-xs break-all" title={info?.filePath}>{info?.fileName??t('Редактор сохранений · CDB')}</strong><span className="text-[11px] text-blue-600 dark:text-blue-400">CDB · {t('Редактор CDB')}</span></div><button type="button" disabled={disabled} onClick={onBrowse} className="h-7 px-3 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold flex items-center gap-1.5 disabled:opacity-45"><FolderOpen className="w-3.5 h-3.5"/>{info?t('Выбрать другой CDB'):t('Найти сохранения')}</button></div>
 {info&&<div className="flex flex-wrap items-center gap-x-2.5 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400"><span>{t('Размер')}: <strong className="font-mono-num text-slate-800 dark:text-slate-200">{info.sizeBytes!==undefined?sizeLabel(info.sizeBytes,currentLanguage()):info.sizeLabel}</strong></span><span>·</span><span>{t('{0} гонщиков · {1} команд',info.ridersCount.toLocaleString(currentLanguage()),info.teamsCount.toLocaleString(currentLanguage()))}</span>{careerType&&<><span>·</span><span className="text-blue-600 dark:text-blue-400">{careerType}</span></>}</div>}
 {connected&&<p className="text-[11px] text-amber-600 dark:text-amber-400">{t('Игра сейчас запущена. Перед редактированием сохрани карьеру и закрой игру.')}</p>}
 </section><Accordion key={info?.filePath??'empty'} title={t('Как работает редактор CDB')} icon={<HelpCircle className="w-3.5 h-3.5"/>}><ol className="space-y-2 pl-0.5">{steps.map(({Icon,title,description},i)=><li key={title} className="flex gap-2 items-start"><div className="w-6 h-6 shrink-0 rounded-md liquid-glass-sub flex items-center justify-center text-blue-600 dark:text-blue-400"><Icon className="w-3.5 h-3.5"/></div><div className="min-w-0"><p className="text-xs font-medium">{i+1}. {t(title)}</p><p className="text-[11px] text-slate-500 dark:text-slate-400 leading-snug">{t(description)}</p></div></li>)}</ol></Accordion></div>;
}
