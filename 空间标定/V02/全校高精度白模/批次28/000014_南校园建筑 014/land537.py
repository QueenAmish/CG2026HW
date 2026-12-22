"""Read a local window of the independently saved campus public triangles; no mesh writes outside this directory."""
import sys,json,hashlib
from pathlib import Path
import numpy as np,shapely as sh
from shapely.geometry import Polygon,LineString,mapping
from shapely.geometry.polygon import orient
P=Path(__file__).parent.resolve()
R=P.parents[2]/'M3-R17全校白模区环境提升'
sys.argv+=['current'];sys.dont_write_bytecode=True;sys.path.insert(0,str(R))
import floor_after171 as f
f.set_mode(False)
def read(name):return json.loads((P/name).read_text('utf8'))
def write(name,d):(P/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def sha(path):return hashlib.sha256((P/path).read_bytes()).hexdigest()
s=read('施工图量读.json')
c=np.array(s['center']);basis=np.array(s['basis'])
def xy(local):return np.asarray(local)@basis+c
def xyz(x,y,z=None):
    point=xy([x,y])
    if z is None:z=land.sample([point])[0][0]
    return [*point.tolist(),float(z)]
def loop(shape):return xy([*shape,shape[0]]).tolist()
def rect(x0,x1,y0,y1):return loop([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
land=f.Ground([[-118,25],[-23,109]])
labels=f.probe.INDEXED
def sample(pts):
    h,i=land.sample(xy(pts));return [[round(float(v),3),int(land.obj[j]),int(land.mat[j])]for v,j in zip(h,i)]
if __name__=='__main__':
    for y in [7.8,9.93,12.3,13.3,14.3,15.3,16.3,17.3,18.3,19.3,20.3,21.3,22.3,23.3]:
        print('N',y,sample([[-2.32,y],[0,y],[2.32,y]]))
    for x in [23.24,25.1,28.3,29.3,30.3,31.3,32.3,33.3,34.3,35.3,36.3,37.3,38.3]:
        print('E',x,sample([[x,-.89],[x,.11],[x,1.1]]))
    for y in [6.5,-6.5,0]:
        print('wall',y,sample([[x,y]for x in np.arange(-23,24,4)]))
    for k in np.unique(land.obj):
        print('surface',k,labels['objects'][k]['slots'][:4])
    trees=np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz')
    for name,t in zip(trees['id'],trees['plants']):
        x,y=(t[:2]-c)@basis.T
        if abs(x)<24.8 and abs(y)<9.2 or abs(x)<5 and 7<y<24 or 22<x<42 and abs(y)<3:
            print('tree',name,round(x,3),round(y,3))
