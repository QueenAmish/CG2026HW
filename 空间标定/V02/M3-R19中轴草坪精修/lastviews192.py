from checkrun19 import *
for j in range(120):
 if 'spineFinal192' in (D/'spine192.log').read_text('utf8'):break
 time.sleep(3)
assert 'spineFinal192' in (D/'spine192.log').read_text('utf8')
task('views192','color v192latest 900 6 round xingSide statBack statSide','otherFinal192')
