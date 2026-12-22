from checkrun19 import task
from center194 import *
import time
lst=[('east','11f 11c 11a 11h 11d'),('west','07e 07b 07f'),('south','10e 10f 10b 10c'),('north','04d 04e')]
if __name__=='__main__':
 for k,q in lst:
    if (job/'pause').exists():break
    run=task('shoot194','current 832 6 '+q,'series194_'+k)
    if run:
        print('check',k,flush=True);break
