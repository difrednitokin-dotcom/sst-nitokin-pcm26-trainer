from windowfit import fit_rect

def main():
    assert fit_rect((100,100,660,880),(0,0,1920,1040),560,480)==(100,100,560,480)
    assert fit_rect((1500,900,1800,1000),(0,0,1920,1040),690,800)==(1222,232,690,800)
    assert fit_rect((10,10,400,500),(0,0,1280,720),560,1800)==(10,8,560,704)
    assert fit_rect((-900,50,-400,600),(-1920,0,0,1040),690,500,1.25)==(-900,50,863,625)
    assert fit_rect((0,0,100,100),(0,0,1920,1040),560,100,1,(2,4))==(8,8,562,304)
    for args in [(560,float('nan'),1),(560,500,0),(0,500,1)]:
        try:fit_rect((0,0,1,1),(0,0,1920,1080),*args)
        except ValueError:pass
        else:raise AssertionError(args)
    print('WINDOW FIT PASS: shrink/grow, work area cap, position, secondary monitor, DPI and invalid dimensions.')
if __name__=='__main__':main()
