from checkrun19 import task
from center194 import *
import time
def main():
 for label,ids0 in [('east','11f 11c 11h 11a'),('west','07f 07e'),('south','10e 10f 10c'),('north','04d 04e')]:
    if (job/'defer').exists():break
    ret=task('shoot194','review 896 6 '+ids0,'final194_'+label)
    if ret:raise ValueError(label)
if __name__=='__main__':main()
