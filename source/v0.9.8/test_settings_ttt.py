import tempfile
from pathlib import Path
import desktop
from test_team import model
from teamlive import TeamSession,roster

def main():
    with tempfile.TemporaryDirectory() as d:
        old=desktop.CONFIG;desktop.CONFIG=Path(d)/'settings.json'
        try:
            a=desktop.Backend();assert a.call('language',{'language':'de'})['ok']
            b=desktop.Backend();assert b.state()['language']=='de';assert not b.call('language',{'language':'bad'})['ok']
            assert b.call('flags',{'mode':'ttt','mask':[True,False,True]})['ok']
            c=desktop.Backend();assert c.flags['ttt']==[True,False,True] and not any(c.flags['itt'])
            m,x,_=model('ttt','team');r=roster(x);s=TeamSession();s.observe(r);s.observe(roster(x));token=s.token;s.configure(token,{'101':[True]*3});s.apply(x)
            m2,x2,_=model('itt','team');s.observe(roster(x2));assert s.token!=token and not s.masks and not s.once
        finally:desktop.CONFIG=old
    print('TTT settings PASS: independent masks, language persistence and TTT-to-ITT stage isolation.')
if __name__=='__main__':main()
