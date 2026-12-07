import raw from './translations.tsv?raw';
export const languages=[['ru','Русский'],['en','English'],['uk','Українська'],['de','Deutsch'],['es','Español'],['it','Italiano'],['pl','Polski'],['da','Dansk'],['nb','Norsk bokmål'],['nl','Nederlands'],['pt','Português'],['cs','Čeština'],['sv','Svenska']] as const;
export type Language=typeof languages[number][0];
const dictionaries=new Map<string,string[]>();
for(const line of raw.trim().split(/\r?\n/)){const [key,...values]=line.split('\t');if(key&&values.length===languages.length-1)dictionaries.set(key,values);}
const newEnglish:Record<string,string>={"Идеальная форма": "Perfect condition", "Восстановление команды": "Team recovery", "Основной состав": "Main squad", "Недоступные профили": "Unavailable profiles", "Название пресета": "Preset name", "Сохранить пресет": "Save preset", "Загрузить пресет": "Load preset", "Последние настройки": "Last settings", "Активировать удержание": "Activate hold", "Настроить выбранных": "Configure selected", "Во время гонки удержание приостанавливается. После гонки оно возобновляется только при совпадении подтверждённой карьеры и профилей.": "Holds are paused during races and resume only if the confirmed career and profiles are unchanged.", "Состав из CDB · подтвердите текущую карьеру": "CDB roster · confirm current career", "Ни один профиль команды не подтверждён.": "No team profile verified."};
Object.assign(newEnglish,{
 "Редактор CDB":"CDB editor","Копия сохранена, но не открылась в редакторе. Выбери её вручную.":"The copy was saved, but could not be opened in the editor. Select it manually.","Личные данные и потенциал":"Personal details & potential","Форма, здоровье и развитие":"Fitness, health & development","Финансы команды":"Team finances","Настройки карьеры":"Career settings","Очередь изменений":"Pending changes","Удалить из очереди":"Remove from queue","Оригинал не изменяется":"Original remains unchanged","Добавить в очередь":"Add to queue","Изменения выбранных гонщиков добавляются в общую очередь.":"Selected riders' changes are added to the shared queue.","При открытии другого CDB очередь изменений будет сброшена. Продолжить?":"Opening another CDB will discard pending changes. Continue?","Закрыть редактор без сохранения изменений?":"Close without saving pending changes?","Сбросить всю очередь изменений?":"Discard all pending changes?","Сначала сохрани или сбрось очередь изменений.":"Save or discard pending changes first.","Открыто другое сохранение":"A different save file is open","Нет изменений или превышен лимит операций":"No changes or operation limit exceeded","Гонщик не принадлежит выбранной команде":"Rider does not belong to selected team","Баланс доступен только для команды игрока":"Balance is available only for the player's team","Неизвестная операция CDB":"Unknown CDB operation"
});
Object.assign(newEnglish,{'Авторство':'Author','Размер':'Size','Выбор объекта редактирования':'Select editing target','Удерживать':'Hold','Журнал событий':'Event log','Разделка (ITT)':'Individual time trial (ITT)','Командная разделка (TTT)':'Team time trial (TTT)'});
Object.assign(newEnglish,{'Осн.':'Main','Автопоиск сохранения':'Find save automatically','Средние показатели команды':'Team averages','Сортировка':'Sort riders','Не применено':'Pending changes','Настройки удержания · примените изменения':'Hold settings · activate to apply changes','Гонщики не найдены':'No riders found','Техническая информация':'Technical information'});
const supported=(v:string|null|undefined):v is Language=>languages.some(([id])=>id===v);
let lang:Language='ru';
try{const saved=localStorage.getItem('nitokin-language');const rawSystem=navigator.language.split('-')[0];const system=['no','nn'].includes(rawSystem)?'nb':rawSystem;lang=supported(saved)?saved:supported(system)?system:'en';}catch{}
export function currentLanguage(){return lang;}
export function setLanguage(value:Language){if(!supported(value))return;lang=value;document.documentElement.lang=value;try{localStorage.setItem('nitokin-language',value);}catch{}}
export function t(source:string,...args:unknown[]):string{
 const key=source.trim();if(!key)return source;const index=languages.findIndex(([id])=>id===lang)-1;
 const value=index<0?key:dictionaries.get(key)?.[index]??newEnglish[key]??key;
 const result=value.replace(/\{(\d+)\}/g,(m,i)=>Number(i)<args.length?String(args[Number(i)]):m);
 return source.slice(0,source.indexOf(key))+result+source.slice(source.indexOf(key)+key.length);
}
// Backend returns Russian technical diagnostics; translate known patterns without touching IDs/names.
export function diagnostic(source:string):string{
 if(lang==='ru'||!source)return source;
 if(dictionaries.has(source.trim())||newEnglish[source.trim()])return t(source);
 const patterns:[RegExp,string][]=[
 [/^Подтверди гонщика (.+) \(ID (\d+)\) и одиночный режим (\w+)\. Сверь показатели с игрой\.$/,'Подтверди гонщика {0} (ID {1}) и одиночный режим {2}. Сверь показатели с игрой.'],
 [/^Карьера подключена · (.*)ID (\d+) · ожидание гонки$/,'Карьера подключена · {0}ID {1} · ожидание гонки'],
 [/^Команда (\d+) · (\d+) гонщиков · (\w+) · активных: (\d+)$/,'Команда {0} · {1} гонщиков · {2} · активных: {3}'],
 [/^Энергия активна \((\w+)\): (.*)$/,'Энергия активна ({0}): {1}'],
 [/^Гонщик определён \((\w+)\)\. Режим чтения\.$/,'Гонщик определён ({0}). Режим чтения.'],
 [/^Восстановление ожидает гонку (\w+)$/,'Восстановление ожидает гонку {0}'],
 ];
 for(const [re,key] of patterns){const m=source.match(re);if(m)return t(key,...m.slice(1));}
 for(const prefix of ['Ожидание гонки: ','Ожидание состава: ','Ожидание режима: ','Ожидание карьеры: ','Запись остановлена: '])if(source.startsWith(prefix))return t(prefix)+diagnostic(source.slice(prefix.length));
 return source;
}
