from tennis28 import *
from counter27 import Paving
from math import cos,sin,tau,pi
from shapely.geometry import box
from scipy.spatial import cKDTree
sys.path.insert(0,str(HALL))
import kit
surface=np.load(SR/'singles28.npz')
T=surface['v'][surface['f']].astype(float);T[:,:,:2]=indoor(T[:,:,:2]);table=triindex(T)
def level(x,y):return float(trun(table,np.array([[x,y]]))[0])
class Model:
 def __init__(self,name):
    self.name=name;self.v=[];self.f=[];self.m=[];self.wires=[];self.anchors=[];self.meta=[]
 def add(self,kind,src):
    v,f=src;k=len(self.v)
    self.v.extend(v);self.f.extend([(k+q[0],k+q[j],k+q[j+1])for q in f for j in range(1,len(q)-1)])
    self.m.extend([kind]*(len(self.f)-len(self.m)))
 def rect(self,m,x,y,z,l,w,h):
    self.add(m,kit.cube(x-l/2,y-w/2,x+l/2,y+w/2,z,z+h))
 def rod(self,m,path,r,n=12):self.add(m,kit.rod(path,r,n))
 def lathe(self,m,x,y,profile,n=18):self.add(m,kit.revolve(x,y,profile,n))
 def thread(self,a,b,r):self.wires.append([*a,*b,r])
 def support(self,x,y,foot,kind):
    q=np.array([[x+u*foot,y+v*foot]for u,v in [(-1,-1),(1,-1),(1,1),(-1,1),(0,0)]])
    z=trun(table,q);assert min(z)>14
    start=len(self.v);base=min(z)-.046;top=max(z)+.041
    self.rect('foot',x,y,base,foot*2,foot*2,top-base)
    self.rect('zinc',x,y,top-.003,foot*1.43,foot*1.43,.016)
    for sign in [-1,1]:
        for s2 in [-1,1]:self.lathe('zinc',x+sign*foot*.525,y+s2*foot*.525,[(top+.008,.011),(top+.022,.011)],6)
    self.anchors.append(dict(kind=kind,iv=start,local=[x,y],pad=foot,contact=z.tolist(),top=top,bottom=base))
    return top
 def out(self):
    v=np.array(self.v);v[:,:2]=cartesian(v[:,:2]);f=np.array(self.f,'i')
    m=np.array(self.m);names=sorted(set(self.m));slots={k:i for i,k in enumerate(names)};imp=np.asarray([slots[k]for k in self.m],'i')
    n=len(v)
    if self.wires:
        if 'wire' not in names:names.append('wire')
        q=np.array(self.wires);a,b,r=q[:,:3],q[:,3:6],q[:,6]
        a[:,:2]=cartesian(a[:,:2]);b[:,:2]=cartesian(b[:,:2])
        u=b-a;u/=np.linalg.norm(u,axis=1)[:,None]
        up=np.repeat([[0.,0.,1.]],len(u),axis=0);up[abs(u[:,2])>.96]=np.array([1.,0.,0.])
        side=np.cross(u,up);side/=np.linalg.norm(side,axis=1)[:,None];Y=np.cross(u,side)
        off=np.stack([-side-Y,side-Y,side+Y,-side+Y],axis=1)*r[:,None,None]
        wv=np.c_[a[:,None,:]+off,b[:,None,:]+off].reshape(-1,3)
        wf=np.array([[3,2,1],[3,1,0],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
        wf=(wf[None,:,:]+(8*np.arange(len(a))[:,None,None])).reshape(-1,3).astype('i')
        v=np.r_[v,wv];f=np.r_[f,wf+n];imp=np.r_[imp,np.full(len(wf),names.index('wire'),'i')]
    v=v.astype('f');d=v[f]
    area=np.linalg.norm(np.cross(d[:,1]-d[:,0],d[:,2]-d[:,0]),axis=1)
    assert area.min()>1e-9,(self.name,area.min(),np.argmin(area))
    np.savez_compressed(SR/(self.name+'.npz'),v=v,f=f,mi=imp)
    print(self.name,len(v),len(f),len(self.wires),len(self.anchors),flush=True)
    return dict(name=self.name,verts=len(v),faces=len(f),threads=len(self.wires),wirestart=n,materials=names,anchors=self.anchors,meta=self.meta)
def nets():
 m=Model('service')
 for x in CENTER:
    y=Y0;L=5.485+.914;z=level(x,y)
    # Net heights at centre and posts, centre strap and tapered fabric tape above the physical cords.
    endpoints=[]
    for sign in [-1,1]:
        u=x+sign*L
        top=m.support(u,y,.092,'net post')
        m.lathe('green',u,y,[(top+.008,.051),(top+.042,.051),(top+.047,.043),(z+1.083,.043),(z+1.101,.047),(z+1.118,.033)],18)
        m.lathe('plate',u,y,[(top+.017,.056),(top+.084,.056),(top+.117,.046)],18)
        m.rect('zinc',u+sign*.044,y,z+.862,.046,.085,.092)
        m.rod('black',[(u+sign*.059,y,z+.901),(u+sign*.121,y,z+.901),(u+sign*.121,y,z+.81)],.009,9)
        endpoints.append([u,y,z+1.070])
    s=np.linspace(-L+.031,L-.031,243)
    topcurve=z+.914+.156*(s/L)**2
    m.add('tape',kit.loft([[(x+u,y+d,h+v)for d,v in [(-.008,-.064),(.008,-.064),(.008,0),(-.008,0)]]for u,h in zip(s,topcurve)]))
    m.rod('black',[(x-L+.03,y,z+.029),(x+L-.03,y,z+.029)],.0045,7)
    for u,h in zip(s[1:-1],topcurve[1:-1]):m.thread([x+u,y,z+.028],[x+u,y,h-.055],.00135)
    for sign in [-1,1]:
        m.rect('black',x+sign*(L-.046),y,z+.016,.025,.018,1.018)
    # Horizontal cords follow the net catenary, including its central belly.
    for f in np.arange(1,18)/18:
        pts=[[x+u,y+.001,z+.029+f*(h-.061-z-.029)] for u,h in zip(s[::2],topcurve[::2])]
        m.rod('wire',pts,.00143,5)
    m.rect('tape',x,y,z+.006,.047,.02,.911)
    m.rect('zinc',x,y,z-.008,.064,.078,.024)
    m.meta.append(dict(loc=[x,y,z],height=.914,post_height=1.07,ends=endpoints))
 return m.out()
gates=[(19.26,21.57),(56.51,58.71)]
def fences():
 m=Model('fence');postset={};checks=[]
 def side(p,q):
    a=np.array(p);b=np.array(q);N=int(np.ceil(np.linalg.norm(b-a)/2.63))
    X=np.linspace(a,b,N+1);Z=trun(table,X);H=3.948
    for pos,z in zip(X,Z):
        x,y=pos;key=tuple(pos.round(4))
        if key in postset:continue
        top=m.support(x,y,.111,'screen')
        postset[key]=top
        m.rect('green',x,y,top+.007,.085,.085,z+H-top+.002)
        m.rect('green',x,y,z+H-.003,.103,.103,.037)
        m.rect('plate',x,y,top+.006,.097,.097,.086)
    for u,v,za,zb in zip(X[:-1],X[1:],Z[:-1],Z[1:]):
        D=v-u;l=np.linalg.norm(D);e=D/l;perp=np.array([-e[1],e[0]])
        profile=np.linspace(0,1,13);diff=trun(table,u+D*profile[:,None])-np.interp(profile,[0,1],[za,zb])
        assert max(abs(diff))<.091,(u,v,max(abs(diff)))
        start=np.r_[u,za];end=np.r_[v,zb];span=end-start
        for h in [.129,1.939,H-.047]:
            delta=np.array([0,0,h])
            m.rod('green',[start+span*(.026/l)+delta,end-span*(.026/l)+delta],.0245,10)
        for i in range(1,int(round(l/.068))):
            x,y,z=start+span*(i/round(l/.068))
            m.thread([x,y,z+.127],[x,y,z+H-.044],.00181)
        for h in np.linspace(.199,H-.106,55):
            delta=np.r_[perp*.0027,h]
            m.thread(start+span*(.03/l)+delta,end-span*(.03/l)+delta,.00188)
        m.meta.append(dict(a=start.tolist(),b=end.tolist(),residual=float(max(abs(diff))),socket=.0165))
 for a,b in [(.238,gates[0][0]),(gates[0][1],gates[1][0]),(gates[1][1],76.538)]:side([a,.236],[b,.236])
 side([76.538,.236],[76.538,33.45]);side([76.538,33.45],[.238,33.45]);side([.238,33.45],[.238,.236])
 return m.out()
def fittings():
 m=Model('court_canopies')
 for x in (CENTER[:-1]+CENTER[1:])/2:
    y=Y0;z=level(x,y)
    for a in [-1,1]:
        for c in [-1,1]:
            u=x+a*1.536;v=y+c*1.491;top=m.support(u,v,.125,'shelter')
            m.rect('plate',u,v,top+.004,.105,.105,z+2.467-top)
            m.rod('plate',[(u,v,z+2.064),(u-.402*a,v,z+2.432)],.025,10)
        m.rect('green',x,y+a*1.49,z+2.397,3.231,.098,.125)
        m.rect('green',x+a*1.53,y,z+2.397,.087,3.032,.125)
    # Four inclined canopy facets with a compact ridge and bonded perimeter.
    m.add('white_roof',kit.loft([[(x+w*a,y+d*b,z+h)for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                           for h,w,d in [(2.51,1.916,1.852),(2.565,1.916,1.852),(2.942,.591,.202),(2.981,.591,.202)]]))
    for y0 in [y-.85,y+.85]:
        for a in [-1,1]:
            u=x+a*.84;t=level(u,y0);m.rect('plate',u,y0,t-.024,.088,.329,z+.441-t)
        for k in range(5):m.rect('wood',x,y0+(k-2)*.075,z+.389,2.32,.067,.061)
    m.meta.append(dict(x=float(x),y=y,roof_z=z+2.981))
 return m.out()
def lights():
 m=Model('lamps')
 for x in [2.015,20.42,38.98,57.57,74.68]:
    for sign in [-1,1]:
        y=Y0+sign*13.45
        top=m.support(x,y,.167,'light')
        m.lathe('plate',x,y,[(top+.011,.118),(top+.18,.118),(top+.29,.096),(top+7.46,.061),(top+7.54,.074)],20)
        m.rect('green',x,y,top+7.43,.865,.078,.099)
        for k in (-1,1):
            x1=x+k*.309
            m.rect('plate',x1,y,top+7.49,.053,.091,.224)
            m.rect('green',x1,y-sign*.084,top+7.644,.444,.268,.125)
            m.rect('light',x1,y-sign*.112,top+7.63,.401,.198,.027)
        m.meta.append(dict(p=[x,y,top+7.6],sign=sign))
 return m.out()
def onto():
 ground=np.vstack([raw(6),raw(12)]);pads=Paving(ground)
 for a,b in gates:
    depth=-2.244-.08358*a
    v=box(a-.023,depth-.46,b+.023,-.112)
    pads.sub(v,0,.002)
    for y in np.arange(-.112,depth-.35,-.482):
        for i in range(4):
            low=a+(b-a)*i/4;high=low+(b-a)/4
            pads.sub(box(low+.003,y-.479,high-.003,y-.003).intersection(v),1+(i%2),.0066)
 stat=pads.write('tennis-entry')
 f=TEMP/'tennis-entry.npz';d=np.load(f)
 v=d['v'].astype(float);v[:,:2]=cartesian(v[:,:2])
 np.savez_compressed(SR/'fore.npz',v=v.astype('f'),f=d['f'],mi=d['mi'])
 polys=sh.union_all(sh.polygons(v[d['f'][d['mi']==0],:2])).buffer(.00006).buffer(-.00006)
 avoidance(ext.union(polys),'tennis')
 print('access',polys.area)
 return dict(name='fore',verts=len(v),faces=len(d['f']),threads=0,materials=['joint','grey','granite'],anchors=[],meta=[])
if __name__=='__main__':
 stats=[nets(),fences(),fittings(),lights(),onto()]
 write(TALK/'球场器械.json',dict(parts=stats,gate=gates,orientation=frame,origin=o))
