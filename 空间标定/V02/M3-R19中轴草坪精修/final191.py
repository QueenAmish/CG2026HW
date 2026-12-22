from checkrun19 import *
import time
for j in range(35):
 if 'R19 saved' in (D/'new191b.log').read_text('utf8'):break
 time.sleep(3)
assert 'R19 saved' in (D/'new191b.log').read_text('utf8')
if not task('check191','','checks191'):
 task('visual19','color v191b 960 8 walk photo eastwalk viewbell','vis191')
 task('visual19','color v191b 900 7 facade lowfork hall','facade191')
 task('visual19','color v191b 1120 4 wide','wide191')
