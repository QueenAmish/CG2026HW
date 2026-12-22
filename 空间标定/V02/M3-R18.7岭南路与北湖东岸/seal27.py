from night25 import *
from sector27 import NEXT,RELEASE,LIB,VIZ
def main():
 note("主入口与三株复验")
 if not task('check27',[0],'surveyEnd0',720):note('主入口重开退回');return
 for j,k in enumerate(['园东商街','棕带与梯口','树池净宽','对街晨光']):
    if not task('streetsview27',[k],'market-trees%d'%j,700):note('商店树池相机反馈',view=k)
 if not (W/'暂停队列').exists():
    checked=[0]
    for i in [3,4,1,2,5,6,7,8]:
        p=RELEASE/'复核/重开'/f'{i}.json'
        if not NEXT[i].exists()or NEXT[i].stat().st_mtime<(W/'entry27.py').stat().st_mtime:
            if not task('entry27',[i],'editionF%d'%i,680):note('区域装配反馈',sector=i);break
        if task('check27',[i],'surveyEnd%d'%i,780):checked.append(i)
        else:note('分区检查反馈',sector=i);break
    note('分区核对阶段',passed=checked)
if __name__=='__main__':main()
