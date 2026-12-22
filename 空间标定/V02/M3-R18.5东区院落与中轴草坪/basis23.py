from base23 import *
from top20 import F,BASE0,sh,shape,Point,Polygon,LineString,box,BLOCKS,WATER,trees,routes
from collections import Counter,defaultdict
from scipy.spatial import cKDTree
from interface22 import trun,triindex
from plan22 import height
cfg=read(HALL/'model.json')['design_representation']['campus_basis_transform']
O=np.array(cfg['origin']);A=np.array([cfg['x_hat'],cfg['y_hat']])
def local(x):return (np.asarray(x)[...,:2]-O)@A.T
def xy(x):return np.asarray(x)[...,:2]@A+O
def toworld(g):return sh.transform(g,xy)
def tolocal(g):return sh.transform(g,local)
def mesh(i):
 d=np.load(BASE0/F[i]['file']);return d['v'][d['f']].astype(float),d['i']
def area(t):
 return np.abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])*.5
def clean(g):return sh.make_valid(sh.set_precision(sh.make_valid(g),.0001))
def union(shapes):
 return sh.union_all(shapes,grid_size=.0001)
def surface(t):
 if not len(t):return Polygon()
 return union(sh.polygons(t[:,:,:2]))
def solid(t):
 return t[abs(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2])>1e-7]
def tops(t):
 return t[np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]>1e-7]
def raw(i):
 d=np.load(WORK/('old-%d.npz'%i));return d['t'].astype(float),d['m']
def outline(t):
 return surface(solid(t))
def pathmatch(t):
 return t['key'].startswith(('CAMPUS/PAVE','R18/NETWORK/','CAMPUS/R06/','R182/FLAGS/paths'))
east=box(558.,25.,712.,327.)
axis=box(-115.,-25.,320.,317.)
hall=box(-11,-167,77,-67)
surv=read(WORK/'old.json.gz');old=surv['surfaces']
def grayname(s):return s.startswith('全校 · ') and any(z in s.lower()for z in ('grade','ground','terrain','land','site','field'))
def probe(pts,idx,tag='old'):
 db=read(WORK/(tag+'.json.gz'))['surfaces']
 res=[[]for p in pts]
 for i,r in enumerate(db):
    if not idx(i,r) or 'file'not in r:continue
    d=np.load(WORK/r['file']);t=d['t'].astype(float);mi=d['m']
    a,b=sh.STRtree(sh.polygons(t[:,:,:2])).query(sh.points(pts),predicate='intersects')
    if not len(a):continue
    z=height(t[b],pts[a])
    for j,k,f in zip(a,b,z):res[j].append((float(f),i,int(mi[k]),r['slots'][mi[k]]if r['slots']else 'UNTITLED'))
 return [sorted(row,reverse=True) for row in res]
def report():
 pts=xy([[0,y]for y in np.arange(2.5,54,1.)]);r=probe(pts,lambda i,z:True)
 for j,row in enumerate(r):
    if j<10 or j%6==0:print('H',j+2.5,' '.join(f'{i}/{m}={z:.3f}'for z,i,m,s in row[:7]))
 for i in [9,10,106,126]:
    t,m=raw(i)
    for j in np.unique(m):
        a=t[m==j];ar=area(a).sum()
        if ar<13:continue
        p=local(a).reshape(-1,2)
        print('ext',i,j,old[i]['slots'][j][:24],round(ar),p.min(0).round(2),p.max(0).round(2))
 for j,r in enumerate(old):
    if 'file' not in r or not r['key'].startswith('R17/DISPLAY/R17_Out_'):continue
    if not any(i in r['key'] for i in ('000015','000016','000027')):continue
    a,m=raw(j)
    print(r['key'],[(x,n[:28],round(area(a[m==x]).sum())) for x,n in enumerate(r['slots'])if area(a[m==x]).sum()>160][:6])
if __name__=='__main__':report()
