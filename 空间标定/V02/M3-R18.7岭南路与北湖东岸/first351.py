from night25 import *
if task('entry27',[0],'campus351'):
 for i,k in enumerate(['顺客隆','校园快递站','351南门','15','13','14','351低空']):
    if not task('streetsview27',[k],'first351_%02d'%i):
        note('查相机',name=k)
        if i==0:break
 note('首轮351西片巡览完毕')
else:note('检查351总图入口')
