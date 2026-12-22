from checkrun19 import task
from context196 import *
def main():
 stage=sys.argv[1]
 assert stage in ('before','after')
 groups={'X':'79c 79b 79a','A':'50a 50b 50c','B':'30a 30b 35a 35b 35c 35d','C':'27a 27b 27c 27d 27e 27f 27g','D':'36a 13e'}
 for g in sys.argv[2:]or list(groups):
    if (temp196/('pause-'+stage)).exists():break
    names=groups[g]
    settings=' 752 4 'if stage=='before'else' 864 6 '
    code=task('shoot196',stage+settings+names,'angle196_'+stage+g)
    if code:raise RuntimeError(g)
if __name__=='__main__':main()
