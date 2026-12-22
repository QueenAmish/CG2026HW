from night25 import *
for i,k in enumerate(['蒲园上空','园西球场边','园东路口','园东商街','松园路低处']):
 if not task('streetsview27',[k],'surveyCam%d'%i,580):
    note('待查摄像机',index=i);continue
note('现状航片结束')
