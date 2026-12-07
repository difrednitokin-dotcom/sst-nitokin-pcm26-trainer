from runtime_check import *
from system_features import LANGUAGES
from contextlib import nullcontext
class Registry:
    HKEY_LOCAL_MACHINE=1; HKEY_CURRENT_USER=2
    KEY_WOW64_32KEY=512;KEY_WOW64_64KEY=256;KEY_READ=1;REG_SZ=1
    def __init__(self, entries):self.entries=entries
    def OpenKey(self,root,key,reserved,access):
        assert key==CLIENT_KEY
        k=(root,access & ~self.KEY_READ)
        if k not in self.entries:raise FileNotFoundError()
        return nullcontext(k)
    def QueryValueEx(self,key,name):
        assert name=='pv'
        return self.entries[key]
def main():
    assert set(MESSAGES)==set(LANGUAGES)
    for v in [None,'','0.0.0.0','invalid','1.2','-1.0.0.0',1]:assert not valid_version(v)
    assert installed_version(Registry({})) is None
    assert installed_version(Registry({(1,512):('0.0.0.0',1),(2,256):('140.0.1.2',1)}))=='140.0.1.2'
    assert installed_version(Registry({(1,512):('140.0.1.2',1),(2,256):('141.0.0.0',1)}))=='141.0.0.0'
    assert installed_version(Registry({(1,512):('140.0.1.2',2)})) is None
    calls=[]
    def message(text,flags):calls.append(('message',text,flags));return 6
    def browser(url):calls.append(('browser',url));return True
    assert ensure_runtime('ru',lambda:'140.0.1.2',message,browser) and not calls
    assert not ensure_runtime('ru',lambda:None,message,browser)
    assert calls[1]==('browser',DOWNLOAD_URL) and 'Компонент не найден' in calls[0][1]
    calls.clear();assert not ensure_runtime('en',lambda:None,lambda *_:7,browser) and not calls
    assert not ensure_runtime('invalid',lambda:None,message,lambda _:False)
    assert len(calls)==2 and calls[1][1]==DOWNLOAD_URL
    print('PASS: registry views, missing/invalid values, all 13 languages, installed/decline/accept/browser-failure paths.')
if __name__=='__main__':main()
