from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import desktop
from windowfit import fit_rect

def main():
    work=(0,0,1920,1040)
    full=(100,100,660,900)
    assert fit_rect(full,work,480,106,compact=True)==(100,100,480,106)
    assert fit_rect(full,work,480,106)==(100,100,480,300)
    assert fit_rect(full,work,480,100,1.25,compact=True)==(100,100,600,125)
    assert fit_rect((1800,1000,2280,1110),work,480,110,compact=True)==(1432,922,480,110)
    assert fit_rect((1432,922,1912,1032),work,560,800)==(1352,232,560,800)
    with TemporaryDirectory() as d,patch.object(desktop,'CONFIG',Path(d)/'settings.json'):
        b=desktop.Backend();b.pid=42;b.flags['road']=[True,False,True];b.on_top=True
        original=b.flags['road'].copy()
        with patch.object(desktop,'fit_window',return_value=(100,100,480,110)) as fit:
            assert b.call('fit_window',dict(width=480,height=110,scale=1,compact=True))['ok']
            fit.assert_called_once_with(480.,110.,1.,compact=True)
        with patch.object(desktop,'fit_window',return_value=(100,100,560,800)) as fit:
            assert b.call('fit_window',dict(width=560,height=800,scale=1))['ok']
            fit.assert_called_once_with(560.,800.,1.,compact=False)
        assert b.pid==42 and b.flags['road']==original and b.on_top
    print('COMPACT PASS: DPI, screen edges, compact/full height, bridge forwarding, game state unchanged.')
if __name__=='__main__':main()
