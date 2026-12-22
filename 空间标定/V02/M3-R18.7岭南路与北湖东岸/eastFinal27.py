from night25 import *
from sector27 import VIZ
angles=['校园快递站','顺客隆','园东商街','351南门','园东路口','蒲园上空','园西球场边','351低空','松园路低处']
if __name__=='__main__':
 if not task('entry27',[0],'campusMarket'):note('装配待查');raise SystemExit(1)
 ok=[]
 for i,k in enumerate(angles):
    if not task('streetsview27',[k],'market_%02d'%i):
        note('查相机',name=k)
        if i==0:break
    else:ok.append(k)
 note('两栋和周边初检完毕',angles=ok)
