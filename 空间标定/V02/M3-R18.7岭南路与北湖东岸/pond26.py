from stone26 import *
import math,random
from math import sin,cos,pi,tau
def radial(a,r):return np.array([cp.x+r*cos(a),cp.y+r*sin(a)])
def make():
 angles=np.arange(200)*tau/200
 gz=sampled(np.array([radial(a,4.44)for a in angles]))
 innerMax=sampled(np.array([radial(a,r)for a in angles for r in np.linspace(0,4.03,19)])).max()
 top=max(float(gz.max()+.154),float(innerMax+.225));water=top-.146
 lo=float(gz.min()-.173)
 rows={}
 def group(key):
    row=rows.setdefault(key,dict(v=[],f=[],m=[],smooth=[]))
    def add(m,pair,smooth=False):
        vs,fs=pair
        if not len(vs):return
        i=len(row['v']);row['v'].extend(vs)
        row['m'].extend([m]*len(fs));row['f'].extend([[i+k for k in f]for f in fs]);row['smooth'].extend([smooth]*len(fs))
    return add
 def annular(name,mat,r1,r2,z0,z1,n,gap=0.):
    b=group(name)
    for i in range(n):
        a=(i+.5*gap)*tau/n;d=(i+1-.5*gap)*tau/n
        q=np.linspace(a,d,max(5,math.ceil(300/n)))
        p=Polygon([*map(lambda f:radial(f,r2),q),*map(lambda f:radial(f,r1),q[::-1])])
        b(mat if not isinstance(mat,list)else mat[i%len(mat)],kit.prism(p,z0,z1))
 # The liner is a physical basin above a sloping court. Reserve a flat water surface and an inner shadow course.
 shell=group('liner')
 shell('liner',kit.revolve(cp.x,cp.y,[(lo,4.375),(water-.127,4.375)],256))
 annular('liner','liner',4.037,4.406,lo,top-.084,12)
 annular('cove','shadow',4.013,4.03,water-.019,water+.102,12)
 annular('cove','edge',4.026,4.413,top-.139,top-.107,12)
 annular('rim',['limestone','granite','limestone','stone'],3.992,4.45,top-.097,top,64,.012)
 annular('liner','concrete',4.372,4.426,lo,top-.247,24)
 annular('rim','limestone',4.392,4.438,top-.268,top-.203,48,.008)
 shell('liner',kit.revolve(cp.x,cp.y,[(water-.132,4.05),(water-.117,4.05)],224))
 group('water')('pond',kit.revolve(cp.x,cp.y,[(water-.105,4.019),(water,4.019)],256))
 # Two side benches, sized against the clear ring width. Avoid all four principal approach paths.
 seats=[]
 for i,angle in enumerate([2.182,5.366]):
    xy=radial(angle,5.16);x=np.array([-sin(angle),cos(angle)]);y=np.array([-cos(angle),-sin(angle)])
    B=np.array([x,y])
    pads=np.array([[u,v]for u in [-.734,.734]for v in [-.183,.18]])@B+xy
    if not sh.contains_xy(quiet,*pads.T).all():continue
    bed=grades(pads,sampled(pads))+.01;deck=float(max(bed)+.41)
    b=group('seat%d'%i)
    def add(m,g):
        v,f=g;v=np.array(v,float);v[:,:2]=v[:,:2]@B+xy;b(m,(v.tolist(),f))
    for j in range(5):
        add('oak',kit.eased(-.89,-.239+j*.098,.89,-.149+j*.098,deck,deck+.039,.006))
    for j,u in enumerate([-.734,.734]):
        add('steel',kit.cube(u-.051,-.242,u+.051,.244,deck-.059,deck+.001))
        for l,v in enumerate([-.183,.18]):
            z=bed[2*j+l]
            add('steel',kit.revolve(u,v,[(z-.015,.055),(z+.014,.055),(z+.018,.024),(deck-.05,.024)],12))
    seats.append(dict(xy=xy,foot=tow(pads),h=bed))
 # Forecourt bays follow the west-east service lane, excluding tree wells.
 parking=group('markings');count=0
 t=np.load(DATA/'forecourt.npz');w=t['v'][t['f'][:int(t['top'])]].astype(float);w[:,:,:2]=tod(w[:,:,:2])
 drive=triindex(w)
 for x in list(np.arange(-3.,9.,2.56))+list(np.arange(16.,32.,2.56))+list(np.arange(47.1,59.,2.56)):
    line=box(x-.035,82.12,x+.035,87.06)
    if not park.buffer(-.05).contains(line):continue
    yy=np.linspace(82.12,87.06,35)
    v=[];f=[]
    for j,y in enumerate(yy):
        for u in [x-.034,x+.034]:v.append([u,y])
        if j:f.append([2*j-2,2*j-1,2*j+1,2*j])
    v=np.array(v)
    z=trun(drive,v)
    if min(z)<0:continue
    parking('line',(np.c_[v,z+.0019].tolist(),f));count+=1
 for k,row in rows.items():
    if len(row['v']):row['v']=np.c_[tow(row['v']),np.asarray(row['v'])[:,2]].tolist()
 write(DATA/'pool.json.gz',rows)
 write(CHECK/'庭院水池.json',dict(center=tow([cp.x,cp.y]),rim=top,level=water,low=lo,ground=[float(gz.min()),float(gz.max())],outer=4.45,sides=256,capstones=64,seats=seats,markings=count,status='photo_estimated · CAD21 circle and aerial; material, seats, parking widths inferred'))
 print('pool',top,water,lo,len(seats),count,flush=True)
if __name__=='__main__':make()
