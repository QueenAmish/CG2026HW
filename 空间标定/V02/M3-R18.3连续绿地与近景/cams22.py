import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from detail22 import *
import cams21 as c
import eyelevel172 as eye
cams=c.CAMS.copy()
cams.update({
 '柱脚压边':([463.13,-82.63,15.976],[461.943,-83.351,15.50],43.,38.),
 '步道交口':([469.66,-98.06,16.37],[468.08,-96.16,15.48],32.,53.),
 '球场东门':([467.45,-90.8,17.73],[460.8,-98.55,17.1],33.,92.),
 '球网压脚':([463.62,-84.40,16.47],[461.44,-84.12,16.22],38.,56.),
 '南区雨箅':([-123.11,-493.48,15.96],[-124.88,-493.26,15.245],45.,42.),
 '园东近根':([608.10,-95.39,16.45],[609.68,-93.94,16.14],42.,46.),
 '库旁灌丛':([106.66,77.2,21.05],[108.4,78.51,20.74],44.,48.),
 '场地鸟瞰':([521.,-56.,101.],[438.,-75.,13.],40.,169.),
})
for key,file,r in [('隔湖看球场','湖岸全景_特写',205.),('湖旁道路','园东湖岸_成品',120.)]:
 info=read(DIST/'检查图/环境'/(file+'.json'));a=np.array(info['camera']);cams[key]=(a[:3,3].tolist(),(a[:3,3]-a[:3,2]*2.).tolist(),info['lens'],r)
eye.EXTRA.update(cams)
eye.limited=c.local
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:]
 eye.MASTER=SCENE if a[0]=='之前'else HOST
 eye.FIELD=VIEWS if not a[0].startswith('试') else WD/'草样'
 for k in a[3:]:
    eye.take(k,int(a[1]),int(a[2]),a[0])
