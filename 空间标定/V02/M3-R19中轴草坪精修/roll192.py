from checkrun19 import *
import time
def waitfor(tag):
 for i in range(265):
    if tag in (D/'shoot192.log').read_text('utf8'):return
    time.sleep(3.)
 raise TimeoutError(tag)
waitfor('plaza192final')
assert not task('settle192','','settled192')
assert not task('verifying192','','treesFinal192')
waitfor('overview192final')
assert not task('verify192','','verifyFinal192')
assert not task('views192','color v192latest 960 8 eNorth eSouth stoneCorner eCrown','roadsFinal192')
