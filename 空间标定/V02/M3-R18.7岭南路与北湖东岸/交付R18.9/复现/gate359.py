from pylon28 import *
from counter27 import Paving
import ast,random
from math import tau,cos,sin,pi
import shapely.affinity as aff
sys.path.insert(0,str(HALL))
import kit
D=SCHOOLS/'批次17/000278_松涛园'
tree=ast.parse((D/'songtao_geometry.py').read_text('utf8'))
bow=next(ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id=='SOUTH_BOW')
p=np.array([bow[0],*bow,bow[-1]]);v=[]
for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):
 for t0 in [0.,.25,.5,.75]:
    v.append(.5*(2*b+(-a+c)*t0+(2*a-5*b+4*c-d)*t0**2+(-a+3*b-3*c+d)*t0**3))
v.append(np.array(bow[-1]));line=LineString(v);unit=line.length/12
def basis(d):
 a=np.asarray(line.interpolate(d).coords[0]);u=np.asarray(line.interpolate(d+.009).coords[0])-a;u/=np.linalg.norm(u)
 return a,u,u[::-1]*[-1.,1.]
def tile():
 r=np.load(TEMP/'surf73.npz');t=r['t'][r['mi']==6].astype(float);c=t.mean(1)
 t=t[(c[:,0]>358)&(c[:,0]<445)&(c[:,1]>289)&(c[:,1]<323)]
 q=sh.polygons(t[:,:,:2]);field=sh.union_all(q).buffer(.00016).buffer(-.00016)
 g=Paving(t);rng=random.Random(62091)
 steps=sh.union_all([edge(z)for z in (12.77,12.92,13.07,13.20)]).buffer(.009)
 def xy(u,z):
    p,a,r=basis(u)
    return p+z*r
 # Radial joints inherit each bay. Keep runout free and align the long light-grey return against the side walls.
 for stripe in range(14):
    near=.048+.46*stripe;far=near+.454
    shift=.0 if stripe%2==0 else .5
    for j in range(3,128):
        start=unit*(j+shift)/11;end=start+unit/11
        if end>line.length-.02:continue
        start+=.0037;end-=.0037
        # local normal at a joint is measured over a full course to remove fan gaps at spline knots.
        def f(x,d):
            a=np.array(line.interpolate(x).coords[0]);u=np.asarray(line.interpolate(min(line.length,x+.91)).coords[0])-np.asarray(line.interpolate(max(.001,x-.91)).coords[0]);u/=np.linalg.norm(u)
            return a+d*u[::-1]*[-1.,1.]
        slab=Polygon([f(start,near),f(end,near),f(end,far),f(start,far)])
        if not slab.is_valid:slab=slab.buffer(0)
        if slab.area<.001 or not slab.intersects(field):continue
        plate=slab.difference(steps)
        g.sub(plate,2 if stripe in (5,12)else rng.choice([1,1,1,3,3,4,5]),rng.uniform(.0041,.00476))
 stat=g.write('ARC359_tiles')
 write(TALK/'松涛门前实铺.json',stat)
def plantwork():
 # Four small forecourt planters from the south-facing image. Interior lighting and mobile displays are separate inferred details.
 mesh=[];faces=[];mat=[];smooth=[]
 def add(src,k,sm=False):
    v,f=src;o=len(mesh);mesh.extend(v)
    faces.extend([(o+q[0],o+q[j],o+q[j+1])for q in f for j in range(1,len(q)-1)])
    mat.extend([k]*(len(faces)-len(mat)));smooth.extend([sm]*(len(faces)-len(smooth)))
 def twig(v,r,k,n=8):add(kit.rod(v,r,n),k,True)
 def revol(x,y,z,h,k):add(kit.revolve(x,y,[(z+v,r)for v,r in h],36),k,True)
 site=[]
 for i,d in enumerate([5*unit+.26,6*unit-.52,6*unit+.46,7*unit-.26]):
    a,u,n=basis(d);x,y=a+n*.53;z=13.45;idx=len(mesh)
    revol(x,y,z,[(-.003,.132),(.032,.148),(.068,.15),(.327,.184),(.362,.194),(.4,.194),(.405,.175),(.365,.161)],'pot')
    revol(x,y,z,[(.351,.169),(.367,.168)],'soil')
    for m in range(3):
        h=.294+.018*m;revol(x,y,z,[(h,.18),(h+.006,.189),(h+.013,.18)],'band')
    rng=random.Random(2723+i);U=rng.uniform
    cb=np.array([x,y,z+.359])
    for j in range(12):
        angle=tau*j/12+U(-.21,.21);v=np.array([cos(angle),sin(angle),0]);w=np.array([-v[1],v[0],0])
        spread=U(.193,.435);H=U(.68,1.12)+(1-spread/.45)*.24;side=U(-.09,.09)
        def center(m):return cb+v*(.038+m**1.45*spread)+w*(m*side)+np.array([0.,0.,H*(m+.22*math.sin(m*pi))-.15*m**4])
        twig([center(f)for f in np.linspace(0,1,12)],.0058,'stem',7)
        for sign in [-1,1]:
            for k in range(10):
                t=.305+.061*k+(.016 if sign<0 else 0.)
                o=center(t);reach=U(.143,.244)*(1.-.5*(t-.30))
                a1=w*sign+v*(.22+.24*t);a1/=np.linalg.norm(a1)
                normal=np.array([-a1[1],a1[0],0])
                color=rng.choice(['dark','olive','palm','palm'])
                points=[];fs=[]
                tip=U(-.14,.01)
                for j0,t0 in enumerate(np.linspace(0,1,7)):
                    mid=o+a1*reach*t0+np.array([0,0,.052*sin(pi*t0)+tip*t0*.71])
                    w0=.001+.019*sin(pi*t0)**.76
                    points.extend([mid-normal*w0,mid+np.array([0.,0.,w0*.36]),mid+normal*w0])
                    if j0:
                        for a2 in [j0*3-3,j0*3-2]:fs.append([a2,a2+3,a2+4,a2+1])
                add((points,fs),color,True)
    site.append(dict(x=float(x),y=float(y),z=z,start=idx,at=d))
 for i,d in enumerate([unit*5.25,unit*6.75]):
    a,u,n=basis(d);origin=a+n*.477;theta=math.atan2(u[1],u[0]);z=13.45
    def item(x,y,z,u,v,h,k):
        add(kit.shift(kit.cube(x-u/2,y-v/2,x+u/2,y+v/2,z,z+h),*origin,0.,theta),k)
    item(0,0,z-.002,.391,.378,.034,'frame')
    item(0,0,z+.027,.063,.061,.911,'frame')
    item(0,0,z+.826,.511,.062,.759,'frame')
    item(0,.033,z+.855,.457,.012,.705,'paper')
    item(0,.042,z+1.368,.455,.011,.195,'blue')
    for j in range(7):item(-.142+.002*j,.041,z+.919+j*.057,.128,.008,.013,'ink')
    for j in range(6):item(.077,.041,z+.917+j*.062,.212,.008,.006,'ink')
 labels=sorted(set(mat));mi=np.array([labels.index(m)for m in mat],'i')
 v=np.array(mesh,'f');f=np.array(faces,'i');q=v[f]
 valid=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-10
 np.savez_compressed(SR/'359planters.npz',v=v,f=f[valid],mi=mi[valid],sm=np.asarray(smooth,'?')[valid])
 write(TALK/'松涛门前盆栽.json',dict(samples=site,labels=labels,source='ST359-S / 开业旧照的南弧玻璃门、盆栽和立牌。数量、位置细部与展牌内容均为推定。',faces=int(valid.sum())))
 print(len(v),site,flush=True)
if __name__=='__main__':tile();plantwork()
