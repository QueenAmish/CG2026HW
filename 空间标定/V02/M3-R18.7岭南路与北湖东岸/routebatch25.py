from night25 import *
shots=[(15,0),(14,0),(13,0),(11,0),(9,1),(7,0),(0,1),(17,0),(12,0),(19,0),(16,1),(5,0),(11,1),(18,0),(8,0),(10,0),(4,0),(2,0),(1,0),(6,0),(13,1),(20,0),(21,0),(22,0),(3,0),(16,0),(9,0),(0,0)]
if __name__=='__main__':
 out=VIEW/'路线抽查';out.mkdir(exist_ok=True)
 for i,h in shots:
    if (W/'暂停巡览').exists() or seconds()<3600:break
    name='低空' if h else '步行'
    if list(out.glob('%02d_*_%s_R187.json'%(i,name))):continue
    if not task('traverse25',[i,h],'route_%02d_%d'%(i,h)):note('本视点需复查',station=i,air=h)
 note('巡览阶段已保存',images=len(list(out.glob('*.png'))))
