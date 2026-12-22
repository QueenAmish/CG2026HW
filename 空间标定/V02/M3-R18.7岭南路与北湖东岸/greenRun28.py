from night25 import *
passed=task('check27',[0],'newplayCheck',720)
for i,k in enumerate(['球场上方','英东沿场','球场南门','球场边线','沿边树下']):
 task('spot28',['redo',k],'groveCourt%d'%i)
note('修后球场绿化轮次结束',passed=passed)
