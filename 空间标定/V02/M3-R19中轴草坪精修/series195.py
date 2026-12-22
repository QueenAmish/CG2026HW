from checkrun19 import task
from center195 import *
import sys
sets={'interior':'31a 31c 31e 31f 31h 31g 31d 31b','south':'10e 10f 32b 32a','east':'11c 11f 32c 32d 11h 11a','west':'07f 32e'}
if __name__=='__main__':
 for k in sys.argv[1:]or list(sets):
    if (W/'pause').exists():break
    r=task('shoot195','after '+('944 12 'if k=='interior'else '928 8 ')+sets[k],'cover195_'+k)
    if r:sys.exit(r)
