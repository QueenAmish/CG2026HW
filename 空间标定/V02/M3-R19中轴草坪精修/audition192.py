from checkrun19 import *
for i in range(35):
 if 'R19 done' in (D/'assemble192.log').read_text('utf8'):break
 time.sleep(2)
assert 'R19 done' in (D/'assemble192.log').read_text('utf8')
task('views192','color v192 900 7 eSouth eNorth eCrown stoneCorner','east192')
task('views192','color v192 900 7 median round xingSide statBack statSide','center192')
task('views192','color v192 900 6 westLawn westHall redCorner','west192')
