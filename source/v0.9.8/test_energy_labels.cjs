// Run from project root after npm install in ui: node test_energy_labels.cjs
const assert=require('node:assert/strict');
const fs=require('node:fs');
const ts=require(require.resolve('typescript',{paths:[require('node:path').resolve('ui'),...require('node:module').globalPaths]}));
const src=fs.readFileSync('ui/src/energyLabels.ts','utf8');
const compiled=ts.transpileModule(src,{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2022},reportDiagnostics:true});
assert.equal(compiled.diagnostics.length,0);
const rows=new Map(fs.readFileSync('ui/src/translations.tsv','utf8').trim().split(/\r?\n/).map(r=>{const [k,...v]=r.split('\t');return [k,[k,...v]]}));
let language=0;
const mod={exports:{}};
new Function('require','exports','module',compiled.outputText)(id=>{assert.equal(id,'./i18n');return {t:key=>{assert.ok(rows.has(key),key);return rows.get(key)[language];}}},mod.exports,mod);
const {ENERGY_SLOTS,ENERGY_DISPLAY_ORDER,energyLabel}=mod.exports;
assert.deepEqual(ENERGY_SLOTS.map(x=>[x.index,x.id,x.accentColor]),[[0,'green','emerald'],[1,'yellow','amber'],[2,'red','red']]);
assert.deepEqual(ENERGY_DISPLAY_ORDER,[1,2,0]);
for(language=0;language<13;language++)for(const mode of ['road','itt','ttt']){
 const labels=ENERGY_DISPLAY_ORDER.map(i=>energyLabel(mode,i));
 assert.deepEqual(labels.map(s=>s.id),['yellow','red','green']);
 assert.equal(new Set(labels.map(s=>s.label)).size,3);
 assert.ok(labels.every(s=>s.label&&s.description));
 // Each UI-selected channel must change only its original memory slot.
 for(const slot of labels){const before=[false,false,false];const after=ENERGY_SLOTS.map(s=>s.id===slot.id?!before[s.index]:before[s.index]);assert.equal(after.filter(Boolean).length,1);assert.equal(after[slot.index],true);}
}
console.log('ENERGY LABELS PASS: 13 languages × 3 race modes, color mapping and original mask indices.');
