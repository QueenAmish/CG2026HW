from context199 import *
from checkrun19 import task
def run():
 for it in sys.argv[1:]:
    if it in ('build','probe','audit'):
        f={'probe':'probe199','build':'make199','audit':'check199'}[it]
        if task(f,'',f):raise RuntimeError(it)
    elif it=='panel':
        if task('check199','panel','panel199'):raise RuntimeError(it)
    else:
        tag,framekeys={'A':('810 7','N01 N02 N03 N07'),'B':('810 7','N04 N05 N06 N08'),'C':('840 8','T03 T05'),'D':('930 8','L01 L12 L08 L03'),'E':('930 8','L05 L09 L02')}[it[-1]]
        if it.startswith('old'):stage='pre'
        else:stage='post'
        if task('shoot199',stage+' '+tag+' '+framekeys,'take199_'+it):raise RuntimeError(it)
if __name__=='__main__':run()
