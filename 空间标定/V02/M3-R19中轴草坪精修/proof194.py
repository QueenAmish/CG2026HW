from checkrun19 import task
from center194 import *
import time
lst=[('east','11f 11a 11h 11c 11d 11k'),('south','10e 10f 10c 10b'),('north','04d 04e'),('west','07e 07f')]
if __name__=='__main__':
 for k,q in lst:
    if (job/'pause').exists():break
    run=task('shoot194','final 864 6 '+q,'proof194_'+k)
    if run:
        print('check',k,flush=True);break
