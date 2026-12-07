import React, {useState} from 'react';
import {t as tr,languages,type Language} from '../i18n';
import {
  GripVertical,
  Minus,
  Moon,
  PanelTopClose,
  Pin,
  Settings,
  Sun,
  X,
} from 'lucide-react';
import type { ThemeMode } from '../types/trainer';

interface WindowHeaderProps {
 theme:ThemeMode;onToggleTheme:()=>void;isMinimized:boolean;minimizeDisabled?:boolean;onToggleMinimize:()=>void;onMinimize:()=>void;onCloseWindow:()=>void;version:string;language:Language;onLanguage:(v:Language)=>void;onTop:boolean;onToggleTop:()=>void;trayMinimize:boolean;onToggleTray:()=>void;onHideTray:()=>void;
}
export function TitleBar({theme,onToggleTheme,isMinimized,minimizeDisabled,onToggleMinimize,onMinimize,onCloseWindow,version,language,onLanguage,onTop,onToggleTop,trayMinimize,onToggleTray,onHideTray}:WindowHeaderProps){
 const [settings,setSettings]=useState(false);
 const isPinned=onTop;
 const onThemeChange=(next:ThemeMode)=>{if(next!==theme)onToggleTheme();};
 const onTogglePin=onToggleTop,onEnterCompact=onToggleMinimize,onClose=onCloseWindow;
 const t={header:{settings:tr('Настройки окна'),lightTheme:tr('Светлая тема'),darkTheme:tr('Тёмная тема'),pinTop:tr('Поверх всех окон'),compactMode:tr('Свернуть'),minimize:tr('Свернуть окно'),close:tr('Закрыть окно')}};
  return (
    <header className="flex items-center justify-between gap-2 px-3 py-2 border-b border-slate-200/70 dark:border-white/[0.08] liquid-glass-bar rounded-t-2xl select-none relative z-30">
      {/* Left: 6 drag dots + PCM 26 icon + SST Ξ NITOKIN */}
      <div className="pywebview-drag-region flex flex-1 items-center gap-2 min-w-0 cursor-move">
        <span
          className="text-slate-400 dark:text-slate-500 cursor-grab active:cursor-grabbing shrink-0"
          title="Drag window"
          aria-hidden="true"
        >
          <GripVertical className="w-3.5 h-3.5" />
        </span>

        <div className="w-7 h-7 rounded-md flex items-center justify-center shrink-0 overflow-hidden"><img src="./trainer.png" alt="PCM 26" className="w-6 h-6 object-contain" draggable={false}/></div>

        <div className="flex flex-col min-w-0 leading-tight">
          <div className="flex items-baseline gap-1.5 min-w-0">
            <span className="font-display text-sm font-bold tracking-tight text-slate-900 dark:text-white whitespace-nowrap shrink-0">SST Ξ NITOKIN</span>
            <span className="text-[11px] font-mono-num text-slate-500 dark:text-slate-400 whitespace-nowrap shrink-0">{version}</span>
          </div>
          {!isMinimized&&<span className="text-[11px] font-semibold text-amber-600 dark:text-yellow-400 whitespace-nowrap truncate">PCM 26 Trainer</span>}
        </div>
      </div>

      {/* Right: Language, Settings, Theme switcher, Pin, Compact, Minimize, Close */}
      <div className="flex items-center gap-1.5 shrink-0">
        {!isMinimized&&<><label htmlFor="lang-select" className="sr-only">
          Language
        </label>
        <select
          id="lang-select"
          value={language}
          onChange={(e) => onLanguage(e.target.value as Language)}
          aria-label="Language"
          className="w-28 h-7 px-1.5 text-[11px] font-semibold rounded-md border border-slate-200 dark:border-slate-700/80 bg-white dark:bg-[#162035] text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
        >
          {languages.map(([id,name])=><option key={id} value={id} title={name}>{id.toUpperCase()} · {name}</option>)}
        </select>

        <button
          type="button"
          onClick={()=>setSettings(v=>!v)}
          aria-label={t.header.settings}
          title={t.header.settings}
          className="w-7 h-7 rounded-md flex items-center justify-center text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        >
          <Settings className="w-3.5 h-3.5" />
        </button></>}
        {settings&&!isMinimized&&<><button className="fixed inset-0 z-30 cursor-default" tabIndex={-1} aria-hidden="true" onClick={()=>setSettings(false)}/><div className="trainer-dialog absolute right-3 top-full z-40 w-56 p-2 space-y-1 rounded-xl border border-white/70 dark:border-white/[0.1] liquid-glass-card shadow-lg"><p className="text-xs font-semibold px-2 py-1">{tr('Настройки окна')}</p>{([[tr('Поверх всех окон'),onTop,onToggleTop],[tr('Сворачивать в системный трей'),trayMinimize,onToggleTray]] as const).map(([label,checked,action])=><button key={label} role="switch" aria-checked={checked} onClick={action} className="w-full flex items-center justify-between gap-2 p-2 text-xs rounded-md hover:bg-slate-100 dark:hover:bg-slate-800"><span>{label}</span><span className={'w-8 h-4 rounded-full p-0.5 flex '+(checked?'bg-blue-600 justify-end':'bg-slate-400')}><span className="w-3 h-3 bg-white rounded-full"/></span></button>)}<button className="w-full p-2 text-left text-xs" onClick={()=>{setSettings(false);onHideTray();}}>{tr('Свернуть в трей сейчас')}</button></div></>}

        {/* Sun / Moon segmented pill switch matching reference screenshot */}
        <div
          role="group"
          aria-label="Theme"
          className="flex items-center p-0.5 rounded-full border border-slate-200 dark:border-slate-700/80 bg-slate-200/70 dark:bg-[#162035]"
        >
          <button
            type="button"
            onClick={() => onThemeChange('light')}
            aria-label={t.header.lightTheme}
            title={t.header.lightTheme}
            className={`w-6 h-5 rounded-full flex items-center justify-center transition-colors cursor-pointer ${
              theme === 'light'
                ? 'bg-blue-600 text-white shadow-xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <Sun className="w-3 h-3" />
          </button>
          <button
            type="button"
            onClick={() => onThemeChange('dark')}
            aria-label={t.header.darkTheme}
            title={t.header.darkTheme}
            className={`w-6 h-5 rounded-full flex items-center justify-center transition-colors cursor-pointer ${
              theme === 'dark'
                ? 'bg-blue-600 text-white shadow-xs'
                : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
            }`}
          >
            <Moon className="w-3 h-3" />
          </button>
        </div>

        <button
          type="button"
          onClick={onTogglePin}
          aria-pressed={isPinned}
          aria-label={t.header.pinTop}
          title={t.header.pinTop}
          className={`w-7 h-7 rounded-md flex items-center justify-center transition-colors cursor-pointer ${
            isPinned
              ? 'bg-blue-600/15 text-blue-600 dark:bg-blue-500/20 dark:text-blue-400 border border-blue-500/40'
              : 'text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-slate-800'
          }`}
        >
          <Pin className="w-3.5 h-3.5" />
        </button>

        {isPinned && !isMinimized && (
          <button
            type="button"
            onClick={onEnterCompact}
            disabled={minimizeDisabled}
            aria-label={t.header.compactMode}
            title={t.header.compactMode}
            className="h-7 px-2 rounded-md flex items-center gap-1 text-[11px] font-medium bg-blue-600 text-white hover:bg-blue-500 transition-colors cursor-pointer whitespace-nowrap shrink-0"
          >
            <PanelTopClose className="w-3.5 h-3.5" />
            
          </button>
        )}

        <div className="w-px h-4 bg-slate-200 dark:bg-slate-800 mx-0.5" />

        <button
          type="button"
          onClick={isMinimized?onToggleMinimize:onMinimize}
          disabled={minimizeDisabled}
          aria-label={t.header.minimize}
          title={t.header.minimize}
          className="w-7 h-7 rounded-md flex items-center justify-center text-slate-500 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white hover:bg-slate-200/70 dark:hover:bg-slate-800 transition-colors cursor-pointer"
        >
          {isMinimized?<PanelTopClose className="w-3.5 h-3.5 rotate-180"/>:<Minus className="w-3.5 h-3.5" /> }
        </button>

        <button
          type="button"
          onClick={onClose}
          aria-label={t.header.close}
          title={t.header.close}
          className="w-7 h-7 rounded-md flex items-center justify-center text-slate-500 hover:text-white hover:bg-rose-600 dark:text-slate-400 dark:hover:text-white dark:hover:bg-rose-600 transition-colors cursor-pointer"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>
    </header>
  );
};
