import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from grass21 import *
from mathutils import Vector
import eyelevel172 as eye
CAMS={
 '北草坪跨片':([100,245.15,18.47],[100,253.3,17.24],32.,74.),
 '北草坪近草':([101.3,248.2,17.765],[100.45,249.55,17.32],46.,49.),
 '图书馆林下':([105.9,76.1,21.24],[108.2,77.64,20.61],32.,65.),
 '岭南路草缘':([164.,-1.,23.34],[165.5,-3.22,22.78],33.,65.),
 '园东路树脚':([606.65,-99.2,16.59],[608.85,-95.65,16.02],36.,65.),
 '马岗院落':([365.95,253.,19.2],[384.,247.,19.28],30.,70.),
 '南区路肩':([-119.5,-496.2,16.14],[-123.2,-492.15,15.35],32.,75.),
 '北草坪俯读':([111.,244.,53.],[107.,250.,17.0],39.,73.),
 '林缘行人':([606.11,-98.78,17.51],[602.7,-79.9,16.35],34.,133.),
 '西径入馆':([105.9,76.1,22.1],[115.5,72.1,21.7],31.,79.),
}
for stage,keys in [('微距改进',['J04','J03','45','C02']),('五修图',['J14'])]:
 for key in keys:
    r=read(R16/'预览'/stage/'出图记录.json')['views'][key];a=np.array(r['view']).reshape(4,4)
    CAMS[key]=(a[:3,3].tolist(),(a[:3,3]-a[:3,2]*2.0).tolist(),r['lens'],52. if key!='45'else 75.)
eye.EXTRA.update(CAMS);eye.FIELD=VIS21
# The dynamic bands can evaluate to an empty bound when the saved aerial camera is high.
# Keep both ground sources during the in-memory window cut, then evaluate at the close-up camera.
_base=eye.limited
def local(s,cam,r,k):
 hosts=[o for o in s.objects if cid(o) in ('R171/TURF/DISPERSION','R183/TURF')]
 for o in hosts:o.use_fake_user=True
 result=_base(s,cam,r,k)
 for o in hosts:
    if o.name not in s.objects:s.collection.objects.link(o)
 s.view_layers[0].update()
 result['ground_sources']=[cid(q)for q in hosts]
 print('ground',result['ground_sources'],flush=True)
 return result
if __name__=='__main__':
 a=sys.argv[sys.argv.index('--')+1:]
 eye.MASTER=MASTER20 if a[0]=='原场'else SCENE
 if a[0]!='原场':eye.limited=local
 if a[0].startswith('试'):
    eye.FIELD=WORK21/'试拍'
 for k in a[3:]:
    eye.take(k,int(a[1]),int(a[2]),a[0])
