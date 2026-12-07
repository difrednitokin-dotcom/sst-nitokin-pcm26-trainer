import tempfile,hashlib,re
from pathlib import Path
import desktop
from system_features import normalize_language,LANGUAGES,position,clamp_position,game_info

def main():
    for tag,expected in [('it-IT','it'),('pt_BR','pt'),('nb-NO','nb'),('nn-NO','nb'),('no','nb'),('sv-SE','sv'),('fr-FR','en'),('uk-UA','uk')]:assert normalize_language(tag)==expected
    assert len(LANGUAGES)==13 and position([-1920,50])==[-1920,50] and position([True,3]) is None
    assert clamp_position(5000,3000,560,600,(0,0,1920,1040))==(1360,440)
    assert clamp_position(-1800,10,560,600,(-1920,0,0,1040))==(-1800,10)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);old=desktop.CONFIG;desktop.CONFIG=d/'settings.json'
        try:
            a=desktop.Backend()
            class W:
                on_top=False
                minimized=False
                destroyed=False
                def minimize(self):self.minimized=True
                def destroy(self):self.destroyed=True
            class N:
                def set_topmost(self,enabled):a.window.on_top=enabled
                def get_position(self):return None
            class T:
                hidden=False
                def hide(self):self.hidden=True
            a.window=W();a.native=N();a.tray=T();a.position=[-1500,50]
            assert a.call('on_top',{'enabled':True})['ok'] and a.window.on_top
            assert a.call('tray_minimize',{'enabled':True})['ok'];assert a.call('minimize')['ok'] and a.tray.hidden and not a.window.minimized
            for lang in LANGUAGES:assert a.call('language',{'language':lang})['ok']
            assert not a.call('language',{'language':'bad'})['ok'];b=desktop.Backend();assert b.on_top and b.tray_minimize and b.position==[-1500,50] and b.language=='sv'
            dll=d/'test.dll';dll.write_bytes(b'synthetic');known={hashlib.sha256(b'synthetic').hexdigest()};assert game_info(1,dll,known)['compatibility']=='checking';assert game_info(1,dll,set())['compatibility']=='unsupported'
        finally:desktop.CONFIG=old
    rows=Path(__file__).with_name('ui').joinpath('src/translations.tsv').read_text('utf-8').splitlines();assert len(rows)==387
    for r in rows:
        cols=r.split('\t');assert len(cols)==13 and all(x.strip() for x in cols),r
        placeholders=lambda s:set(re.findall(r'\{\d+\}',s));assert all(placeholders(x)==placeholders(cols[0]) for x in cols),r
    print('SYSTEM PASS: 13 languages, persisted window settings, mocked tray/topmost, monitor clamping, compatibility classification, translation placeholders.')
if __name__=='__main__':main()
