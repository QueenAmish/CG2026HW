from base19 import *
import numpy as np
S=np.array([53.63302785,-1.35117353]);P=np.array([66.86174555,80.35397017]);N=(P-S)/np.linalg.norm(P-S);E=np.array([N[1],-N[0]])
def uv(v,c=S):return (np.array(v)[:,:2]-c)@np.array([E,N]).T
from shapely.geometry import Point,LineString,shape
from shapely.ops import unary_union
from shapely.prepared import prep
from scipy.spatial import cKDTree
r=np.random.default_rng(190027);U=r.uniform
f=read(TMP/'field.json')
foot=unary_union([shape(t['shape'])for t in read('evidence.json')['parts']])
paths=unary_union([LineString(np.array(o['pts'])[:,:2])for o in read(TMP/'tour.json')])
q=read('evidence.json')['landmarks']
def world(x,y):return S+x*E+y*N
def active(o,k):return not any(('guard'in a or 'hold'in a or 'retire'in a) and v[k][0]for a,v in o['attrs'].items())
trees=[];ids=[];sizing=[];offsets=[]
for j,o in enumerate(f):
 if not any(t in o['name']for t in ('fig_forked','rounded_broadleaf','tall_broadleaf','open_canopy','small_dappled','林缘乔木'))and j not in (68,69,70,71):continue
 for i,pt in enumerate(o['v']):
    if not active(o,i):continue
    trees.append(pt);ids.append((j,i))
v=np.asarray(trees);u,y=uv(v).T;tree=cKDTree(v[:,:2])
for l,(x,t) in enumerate(zip(u,y)):
 j,i=ids[l];o=f[j];px=Point(v[l,:2]);dist=foot.distance(px)
 if abs(x)>53 or t< -128 or t>124 or abs(x)<7 or dist<3.9:continue
 # Select projected flanks, never fill the lawn. Keep the old stem positions.
 scale=np.array(o['attrs']['plant_scale'][i]);height=scale[2]
 spacing=tree.query(px.coords[0],k=2)[0][1]
 if height<.12 or height>1.88 or spacing<1.35:continue
 var=float(U(.66,1.17));power=var*min(1.,(dist-3.7)/4)*min(1.,spacing/4.3)
 if 'small_dappled'in o['name']:power*=.62
 wide=1+power*(.65 if abs(x)<33 else .38)
 tall=1+power*(.38 if height<1.2 else .25)
 after=np.minimum(scale*np.array([wide,wide*U(.91,1.06),tall]),[2.15,2.,1.83])
 after=np.maximum(after,scale)
 if np.max(after/scale)<1.049:continue
 sizing.append([j,i,v[l],scale,after])
more=[];starts=[]
for side in [-1,1]:
 for i in range(190):
    t=U(-116,119);x=side*U(18,38)
    if i<8:t=U(110.,118.);x=side*U(8.7,16.4)
    p=world(x,t);pt=Point(p)
    if abs(t-21)<6 or pt.y>118.5 or pt.y< -123 or foot.distance(pt)<7.7 or paths.distance(pt)<4.3 or tree.query(p)[0]<5.6 or any(np.linalg.norm(p-k)<6.5 for k in starts):continue
    j=int(r.choice([2,3,4,5,7,8,9,10,11]))
    factor=U(.74,1.30)
    more.append([j,p,[factor*1.38,factor*1.28,factor*1.24],U(0,6.28),int(r.integers(4))])
    starts.append(p)
    if len(starts)>=(14 if side<0 else 28):break
plants=[]
# Small asymmetric understorey beds on the wooded side. The gap between lawn and promenade stays open.
for l,(x,t) in enumerate(zip(u,y)):
 if abs(x)<23.8 or abs(x)>46 or t< -119 or t>114 or abs(t-21)<5.8:continue
 p=v[l,:2];pt=Point(p)
 if foot.distance(pt)<3.35 or paths.distance(pt)<3.9 or U()>.83:continue
 az=U(0,6.28);rr=U(1.35,3.1);w=np.array([np.cos(az),np.sin(az)])
 species=[int(r.choice(a)) for a in ((41,42),(44,47,48),(45,46,50,49))]
 for _ in range(int(U(27,66))):
    u0=U(-1,1);v0=r.normal()*.63
    q=p+w*rr*u0+np.array([-w[1],w[0]])*v0
    sp=Point(q)
    if foot.distance(sp)<1.4 or paths.distance(sp)<3. or tree.query(q)[0]<.43:continue
    dst=u0**2+.62*v0**2+U(-.26,.26)
    j=species[0 if dst<.24 and U()<.55 else 1 if dst<.8 else 2]
    h=U(.46,1.02)*(1.09 if j in (41,42)else .94)
    plants.append([j,q,[h*U(.84,1.25),h*U(.90,1.21),h*U(.78,1.11)],U(0,6.28),int(r.integers(3))])
dump(TMP/'garden.json',dict(growth=sizing,trees=more,low=plants))
print('trees',len(trees),'resized',len(sizing),'candidate',len(more),'low',len(plants))
