from night25 import *
steps=[('look27',['351'],'mass351'),('neighborhood27',['terrain','turf','green','east'],'join351')]
for n,a,f in steps:
 if not task(n,a,f):note('接合复查',name=f);break
else:note('更新351地表及西片群落')
