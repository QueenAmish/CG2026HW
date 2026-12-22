from checkrun19 import *
for j in range(240):
 if 'aerialFinal192' in (D/'verified192.log').read_text('utf8'):break
 time.sleep(4)
assert 'aerialFinal192' in (D/'verified192.log').read_text('utf8')
task('views192','color v192latest 860 5 facade photo median walk','spineFinal192')
