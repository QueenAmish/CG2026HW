from night25 import *
watch=time.time()+840
while time.time()<watch and not (logdir/'slope28.log').is_file():time.sleep(8)
while time.time()<watch and working():time.sleep(9)
if task('testwalk28',[],'testwalk28'):
 note('新增十三条进楼路线通过相机测试')
angles=['R07','7_394_130','7_369_47','7_277_22','4_141_2','6_409_1','13_1142_0','19_217_13','7_0_-12','R17','R11','23_34_3','24_14_0','26_17_2','28_38_1','31_0_-4','3_110_-20','16_289_0']
checked=[]
for i,key in enumerate(angles):
 if seconds()<10900 or (W/'暂停抽样28').exists():break
 if task('patrol28',[key],'field28_%02d'%i,680):checked.append(key)
 else:
    if i==0:break
    note('抽样失败',name=key)
note('沿途初检完成',checked=checked)
