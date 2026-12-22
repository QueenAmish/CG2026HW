import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope19 import *
import eyelevel172 as eye
eye.EXTRA.update({
 '逸夫东梯':([-91.,-127.25,16.8],[-114.0,-135.,23.8],27.,86.),
 '中山楼东门':([-32.,-314.,18.85],[-67.7,-307.9,27.8],29.,106.),
 '宿舍窗内':([598.55,418.72,14.30],[599.06,414.7,14.14],19.5,33.),
 '宿舍窗外':([614.1,396.4,18.9],[639.0,420.4,20.5],31.,88.),
 '生科东入口':([-100.38,-555.42,17.13],[-127.4,-548.7,20.62],24.,89.),
 '生科北侧':([-133.12,-482.6,16.93],[-146.9,-514.37,22.96],29.,111.),
 '熊德龙':([598.,-29.12,17.], [565.43,-31.96,21.3],30.,88.),
 '教学楼西侧':([106.2,271.76,16.25],[147.4,263.,21.8],33.,96.),
 '紫荆园':([72.38,-453.91,17.52],[98.09,-451.8,20.72],25.,73.),
})
initial=eye.sky17.look
def compensate(scene,*args):
 power=initial(scene,*args)
 if k=='宿舍窗内':
    # Only metering changes for this dark window-facing view. No new scene lights.
    cam=scene.view_settings
    ev=cam.exposure
    cam.driver_remove('exposure')
    cam.exposure=ev+3.15
 return power
eye.sky17.look=compensate
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:]
 eye.FIELD=VIEW/'现场';eye.FIELD.mkdir(exist_ok=True,parents=True)
 for k in a[3:]:
    eye.MASTER=CAMPUS if k!='宿舍窗内'else OUT19/'连片分区/02_四墩与东区院落.blend'
    if a[0]=='原版':eye.MASTER=OLD/eye.MASTER.relative_to(OUT19) if k=='宿舍窗内' else TARGET
    eye.take(k,int(a[1]),int(a[2]),a[0])
