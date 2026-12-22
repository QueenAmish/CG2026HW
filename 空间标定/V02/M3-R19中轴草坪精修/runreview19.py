from checkrun19 import *
import time
if __name__=='__main__':
 for k in range(60):
    if 'eyeFinal' in (D/'checkrun19.log').read_text('utf8'):break
    time.sleep(3.)
 task('verify19','','accept19')
