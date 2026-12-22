from night25 import *
from sites28 import TALK
from packshops27 import local
while read(state).get('worker')==12484 and read(state)['job']!='沿途初检完成':time.sleep(8)
if not task('surgery28',['street','hall','turf','garden'],'grade28',660):
 note('检查松园路库');raise SystemExit(1)
if not local('walk28')or not task('live27',[],'shopFin28'):note('检查商街收边');raise SystemExit(1)
if task('entry27',[0],'gate28',700):
 for j,shot in enumerate(['R07','7_369_47','7_394_130','7_379_55','7_389_140']):
    if not task('patrol28',['redo',shot],'after28_%d'%j,720):break
 task('streetsview27',['树池净宽'],'pitTreeR',650)
 note('松园实走首轮结束')
else:note('松园入口报错')
