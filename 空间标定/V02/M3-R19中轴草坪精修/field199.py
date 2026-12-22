"""Site coordinates in metres. Derive a scalar canopy, contact and maintenance grid from the actual display meshes."""
from context199 import *
import math,struct,zlib,binascii,collections
from scipy.ndimage import distance_transform_edt,gaussian_filter,zoom,map_coordinates
from scipy.spatial import cKDTree
S=4096;D0=480.;L=-182.;B=-240.;dx=D0/S
def uv(x,y):return (x-L)/dx-.5,(y-B)/dx-.5
def raster(f,H,x0,y0,step):
 h,w=H.shape
 p=(f[:,:,:2].astype(float)-[x0,y0])/step-.5
 lo=np.maximum(np.ceil(p.min(1)).astype(int),0)
 hi=np.minimum(np.floor(p.max(1)).astype(int),[w-1,h-1])
 size=np.maximum(hi-lo+1,0);num=size[:,0]*size[:,1]
 g=np.cumsum(num)
 for j in range(0,int(g[-1]),750000):
    ix=np.arange(j,min(j+750000,int(g[-1])));it=np.searchsorted(g,ix,side='right')
    pos=ix-(g[it]-num[it]);x=lo[it,0]+pos%size[it,0];y=lo[it,1]+pos//size[it,0]
    d=p[it,1]-p[it,0];a,b=d[:,0],d[:,1];e=p[it,2]-p[it,0];c,r=e[:,0],e[:,1]
    det=a*r-b*c
    with np.errstate(invalid='ignore',divide='ignore'):
        U=x-p[it,0,0];V=y-p[it,0,1];u=(U*r-V*c)/det;v=(a*V-b*U)/det
    take=(np.abs(det)>1.e-10)&(u>=-.00001)&(v>=-.00001)&(u+v<=1.00001)
    idx=it[take];ht=f[idx,:,2];z=ht[:,0]+u[take]*(ht[:,1]-ht[:,0])+v[take]*(ht[:,2]-ht[:,0])
    np.maximum.at(H,(y[take],x[take]),z)
def write_png(f,A):
 # Numerical control data, not colour. The rows are reversed here to follow Blender's UV convention.
 def block(k,data):return struct.pack('>I',len(data))+k+data+struct.pack('>I',binascii.crc32(k+data))
 b=b''.join(b'\x00'+line.tobytes()for line in A[::-1])
 f.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>IIBBBBB',A.shape[1],A.shape[0],8,2,0,0,0))+block(b'IDAT',zlib.compress(b,6))+block(b'IEND',b''))
def sat(q):return np.clip(q,0.,1.)
def soft(x):x=sat(x);return x*x*(3-2*x)
def rect(xx,yy,extent,blend):
 x1,x2,y1,y2=extent
 return soft(np.minimum(np.minimum(xx-x1,x2-xx),np.minimum(yy-y1,y2-yy))/blend+.5)
def local(site,X,Y):
 o,m=frame(site);return (X-o[0])*m[0,0]+(Y-o[1])*m[0,1],(X-o[0])*m[1,0]+(Y-o[1])*m[1,1]
def bed(site,u,v):
 if site=='279':return rect(u,v,(-15.85,-6.84,-5.63,3.32),.93)
 if site=='277':return np.maximum(rect(u,v,(-.98,16.2,11.74,23.8),1.27),rect(u,v,(27.,38.,12.,24.),1.4))
 if site=='305':return np.maximum(rect(u,v,(-11.33,-2.22,5.73,9.37),.74),rect(u,v,(2.27,11.28,5.73,8.51),.91))
 if site=='501':return np.maximum(rect(u,v,(1.66,9.23,5.73,8.25),.63),rect(u,v,(-9.39,-1.65,5.73,7.86),.68))
 if site=='306':return np.maximum(rect(u,v,(-13.8,-5.7,-1.09,7.83),.98),rect(u,v,(-14.36,-6.86,-11.,-3.13),.94))
 if site=='mt':return rect(u,v,(-5.44,-2.72,3.66,13.36),.84)
 return np.zeros_like(u)
def soiltri():
 return np.load(T9/'green.npy',mmap_mode='r')
def tree_list():
 z=np.load(T9/'pts.npz')
 out=[];main=[]
 for ix,(n,h)in enumerate(temp('rootset')):
    if '次级' in n:continue
    p=np.load(T9/f'trunk{ix}.npy')
    trunk=p[p[:,2]>p[:,2].min()+.713]
    centre=np.median(trunk[:,:2],axis=0);rad=float(np.percentile(np.linalg.norm(trunk[:,:2]-centre,axis=1),66))
    # Low stem mass centre, near enough to the collar to account for a leaning stem.
    foot=p[(p[:,2]>p[:,2].min()+.315)&(p[:,2]<p[:,2].min()+.62)]
    if len(foot):centre=centre*.23+.77*np.median(foot[:,:2],axis=0)
    main.append([*centre,float(np.clip(rad,.142,.68)),n,ix])
 for row in readback('分枝与棕榈定位')['palms']:main.append([*row[1][:2],.16,'305 · 蒲葵基部',-1])
 out.extend(main)
 for n,k,g,num,atts,j in temp('objects'):
    if j not in [1,2,3,4,5,*range(7,17),*range(18,34),*range(42,48),*range(69,74),*range(86,91),*range(102,112)]:continue
    r0=.244 if 'fig_forked'in n else .162 if 'small_dappled'in n else .194
    for u,v,h in z['arr_'+str(j)]:
        out.append([float(u),float(v),r0,n,-1])
 for n,k,box,lo,hi,count in temp('trees'):
    if not n.startswith(('冠形 ','分区 '))or any(v in n for v in ['附生','次级','叶','皮纹']):continue
    if np.max(np.subtract(hi[:2],lo[:2]))>4:continue
    x,y=(np.array(lo[:2])+hi[:2])*.5;out.append([x,y,.223,n,-1])
 return out
def main():
 sig=check9('原位预审');assert sig['base']==s198
 # Road geometry is sampled at pixel centres. Building and route checks also run against real triangles later.
 shape=(S,S);terrain=np.zeros(shape,'f');roads=np.zeros(shape,'f');near=np.zeros(shape,'f')
 raster(soiltri(),terrain,L,B,dx);raster(np.load(T9/'road.npy'),roads,L,B,dx)
 for i in range(2):
    q=np.load(T9/f'field{i}.npz');raster(q['v'][q['f']].astype('f'),near,L,B,dx)
 ga=(terrain>3)&(roads<terrain-.006);np.savez_compressed(T9/'surface.npz',z=terrain,road=roads,bed=near)
 d=distance_transform_edt(roads==0).astype('f')*dx
 roots=tree_list();rng=np.random.default_rng(98136)
 seen=set();trunks=[];canopy=np.zeros(shape,'f');scar=canopy.copy()
 for i,(x,y,r,n,ix)in enumerate(roots):
    a,b=uv(x,y);u=int(round(a));v=int(round(b))
    if not (2<=u<S-2 and 2<=v<S-2)or not ga[v,u]:continue
    if (round(x*1.5),round(y*1.5))in seen:continue
    seen.add((round(x*1.5),round(y*1.5)));trunks.append([x,y,r,n,ix])
    canopy[v,u]=min(3.22,4.95*r+.12)
    boxr=min(5.,r*6.44+.386);p=math.ceil(boxr/dx);sl=np.s_[max(0,v-p):v+p+1,max(0,u-p):u+p+1]
    cy,cx=np.ogrid[sl]
    az=np.arctan2(cy-b,cx-a);ph=rng.uniform(0,6.28)
    reach=r*(1.84 if ix<0 else 1.88)+rng.uniform(.048,.144)
    if ix==25:reach=.835
    edge=reach*(1+.194*np.sin(az*3+ph)+.237*np.sin(az*5.0+ph*3)+.114*np.cos(az*9-ph*3)+.067*np.cos(az*13+ph*5))
    dist=np.hypot(cx-a,cy-b)*dx
    scar[sl]=np.maximum(scar[sl],soft((edge+.45*reach-dist)/(.836*reach)))
 canopy=gaussian_filter(canopy,24.0)*2605
 canopy=sat(canopy)
 benches=[(7.9942,-104.99894,1.39),(134.91654,92.5172,-.1686),(121.49033,-81.37436,-.1914),(-77.,-144.43,-.187)]
 for j,(x,y,phi)in enumerate(benches):
    a,b=uv(x,y);u,v=round(a),round(b);sl=np.s_[v-40:v+41,u-40:u+41]
    cy,cx=np.ogrid[sl];U=dx*((cx-a)*math.cos(phi)+(cy-b)*math.sin(phi));V=dx*(-(cx-a)*math.sin(phi)+(cy-b)*math.cos(phi))*(-1 if j==0 else 1)
    sm=.246*np.exp(-((U/.843)**4+((V-.57)/.394)**2))+.342*np.exp(-(((U+.176)/.337)**2+((V-1.03)/.66)**2))
    for e in (-1,1):
        sm+=.501*np.exp(-(((U-e*.54)/.175)**2+(V/.179)**2))
        sm+=.513*np.exp(-(((U-e*.44)/.359)**2+((V-.52-e*.036)/.24)**2))
    scar[sl]=np.maximum(scar[sl],sat(sm))
 full=np.zeros((S,S,3),'u1')
 noise=[rng.standard_normal((a,a)).astype('f') for a in [71,271,900,2460]]
 for row in range(0,S,128):
    sy=np.s_[row:row+128,:];cy,cx=np.mgrid[row:row+128,0:S].astype('f')
    x=L+(cx+.5)*dx;y=B+(cy+.5)*dx
    wave,med,fine,det=[map_coordinates(q,[cy*(len(q)-1)/S,cx*(len(q)-1)/S],order=1,mode='nearest') for q in noise]
    shade=canopy[sy];dist=d[sy];irreg=.56*med+.57*fine+.36*det
    axial=(x-53.63)*.9871-(y+1.35)*.1598
    lawn=rect(axial,y,(-20,19,-109,76),3.)
    lush=np.zeros_like(med)
    for k in ['501','279','277','305','306','mt']:
        a,b=local(k,x,y);lush=np.maximum(lush,bed(k,a,b))
    heel=scar[sy]
    rim=sat(1-dist/.42)
    burden=soft((.35*wave+.55*irreg+.88*shade-.64*lawn-.775)*1.015)
    rub=heel*.943+np.sqrt(heel)*(irreg*.303+wave*.078)
    margin=rim*(.39+.45*irreg+.07*wave+.18*shade)*(1-.31*lawn)
    sparse=.26*burden+.039*irreg+.049*shade
    living=soft(.42+.45*lush+.171*irreg+.097*wave-.148*rim-.31*heel)
    patch=sat(.52+.159*wave+.175*irreg+.123*med+.094*shade)
    matter=sat(np.maximum(rub,np.maximum(margin,sparse))+.092*irreg*lush)
    full[sy]=np.rint(sat(np.stack([matter,living,patch],2))*255).astype('u1')
 save9('地表分布',dict(shape=shape,bounds=[L,B,L+D0,B+D0],pitch=dx,trees=len(trunks),tracked=sum(1 for a in trunks if a[4]>=0),benches=benches,area=float(ga.sum()*dx**2),base=s198,columns=['根脚、磨损及路缘','细叶生境','疏密与枯落']))
 stash('roots',trunks);np.save(T9/'field.npy',full)
 write_png(T9/'field.png',full)
 print(len(trunks),np.percentile(full[ga],[10,50,85,95,99],axis=0),flush=True)
if __name__=='__main__':main()
