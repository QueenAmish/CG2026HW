from night25 import *
if task('entry27',[0],'gate28',700):
 for j,shot in enumerate(['R07','7_369_47','7_394_130','7_379_55','7_389_140']):
    if not task('patrol28',['redo',shot],'after28_%d'%j,720):break
 task('streetsview27',['树池净宽'],'pitTreeR',650)
 note('松园实走首轮结束')
else:note('松园入口报错')
