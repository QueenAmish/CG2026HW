from context1910 import *
from checkrun19 import task
def run():
 for arg in sys.argv[1:]:
    if arg in ('make','seal'):
        if arg=='make' and task('assemble1910','','make1910'):raise RuntimeError(arg)
        from public1910 import clean_file
        k=clean_file(T10/'scene.blend',M10)
        keep10('公开路径整理',k);print(k,flush=True)
    elif arg=='verify':
        if task('check1910','','check1910'):raise RuntimeError(arg)
    elif arg=='extract':
        if task('extract1910','','extract1910'):raise RuntimeError(arg)
    else:
        a={'axis':'864 7 P04 P05 P06','court':'864 7 P01 P02 P03','hedge':'810 7 N02 N03 N04 N05','frames':'930 8 L01 L02 L12','wide':'930 8 L05 L09'}[arg]
        if task('photograph1910','new '+a,'proof1910_'+arg):raise RuntimeError(arg)
if __name__=='__main__':run()
