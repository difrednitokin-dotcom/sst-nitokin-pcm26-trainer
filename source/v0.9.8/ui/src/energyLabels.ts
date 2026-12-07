import {t} from './i18n';
import type {EnergyChannelId,EnergyChannel} from './types/trainer';
export type RaceMode='road'|'itt'|'ttt';
// Memory order (core.OFFSETS): green 0x48, yellow 0x4c, red 0x50.
// Confirmed by the original DLL's physiology diagnostics at RVA 0xc6870–0xc69d7.
// Keep index stable: persisted flags and Python masks use this order.
export const ENERGY_SLOTS=[
 {index:0,id:'green',accentColor:'emerald',label:'Общая выносливость',description:'Общий запас сил на дистанции'},
 {index:1,id:'yellow',accentColor:'amber',label:'Запас сил и темп',description:'Энергия для длительного высокого усилия'},
 {index:2,id:'red',accentColor:'red',label:'Рывок и атака',description:'Атаки, спринт и максимальные усилия'},
] as const satisfies readonly {index:number,id:EnergyChannelId,accentColor:EnergyChannel['accentColor'],label:string,description:string}[];
const descriptions:Record<RaceMode,readonly string[]>={
 road:ENERGY_SLOTS.map(s=>s.description),
 itt:['Общий резерв на дистанции ITT','Высокое усилие в индивидуальной разделке','Резерв для максимального усилия ITT'],
 ttt:['Общий резерв на дистанции TTT','Высокое усилие при командной работе','Резерв для максимального усилия TTT'],
};
const titles:Record<RaceMode,readonly string[]>={
 road:ENERGY_SLOTS.map(s=>s.label),
 itt:['Общая выносливость','Гоночный темп','Максимальное усилие'],
 ttt:['Общая выносливость','Командный темп','Максимальное усилие'],
};
export function energyLabel(mode:RaceMode,index:number){const slot=ENERGY_SLOTS[index];return {...slot,label:t(titles[mode][index]),description:t(descriptions[mode][index])};}
// Visual order follows the in-game bars (yellow, red, green), not memory order.
export const ENERGY_DISPLAY_ORDER=[1,2,0] as const;
