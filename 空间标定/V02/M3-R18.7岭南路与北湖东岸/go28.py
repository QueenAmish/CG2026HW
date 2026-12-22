from night25 import *
from sites28 import TALK
def run():
 while read(state)['worker']==32544 and read(state)['job']!='补充校道走查':time.sleep(9)
 if not task('court28',[],'tennislib'):return
 for mode,f in [('earth','网球地形.json'),('grass','排除面.json'),('grove','门口锚点.json'),('hall','')]:
    if f and (TALK/f).exists():continue
    if not task('meshattach28',[mode],'match28'+mode):return
 if not task('entry27',[0],'match28master',690):return
 for i,k in enumerate(['球场上方','英东沿场','球场南门','球场边线','沿边树下','球场西望','水池南回望']):
    if not task('spot28',['redo',k],'finalCourt%d'%i,650):note('球场视角需复看',name=k)
 for i,k in enumerate(['R07','7_379_55','7_369_47']):
    task('patrol28',['redo',k],'springFinal%d'%i)
 return True
if __name__=='__main__':
 ok=run();note('网球与春晖园复装',ok=ok)
