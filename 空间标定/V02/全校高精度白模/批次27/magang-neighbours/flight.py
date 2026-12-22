from craft import *
import pipes as fab
def handrails(h):
 # One formed handrail through the half-turns, full landings and final
 # return. The level-to-level centreline includes the actual last riser.
 m=h.batch('Continuous','railing',outer=False,level='Stair')
 path=[];x,X,y,n,p=h.a.CORE
 for i,(z,height,D,R,left,right)in enumerate(h.handrails):
  if not i:
   m.cube(left,n+D/2,z,.077,.077,.032,'steel')
   path.extend([(left,n+D/2,z+.018),(left,n+D/2,z+.924)])
  else:path.append((left,n+D/2,z+.924))
  path.extend([(left,p-D/2,z+height/2+.924),(right,p-D/2,z+height/2+.924),(right,n+D/2,z+height+.924)])
 z+=height
 xx=x+.132;a=n+D/2
 path.extend([(xx,a,z+.924),(xx,a,z+.018)])
 fab.tube(m,path,.032,'teak',bend=.102,n=24,name='landing-to-landing')
 m.cube(xx,a,z,.076,.076,.033,'steel')
 posts=np.linspace(xx+.146,left+.036,9)
 for q in posts:
  m.cube(q,a,z,.061,.061,.026,'steel')
  fab.post(m,(q,a,z+.016),(q,a,z+.924),(1,0,0),r=.0165,R=.032,k='iron')
 for v,w in zip(posts,posts[1:]):
  for zh in [.196,.523]:fab.rail(m,[(v,a,z+zh),(w,a,z+zh)],.010,'iron',host=.0165)
def stair(h,height,flight=9):
 x,X,y,n,p=h.a.CORE;x+=.07;X-=.07
 c=(x+X)*.5;l=c-.11;r=c+.11
 west=(x+l)/2;east=(r+X)/2;R=height/(flight*2);D=(n-p)/(flight-1)
 assert .14<R<.189 and .24<D<.345,(R,D)
 m=h.part('Landing','stair',outer=False,walk='both')
 mid=height/2;lo=y+.07
 m.box(x,X,lo,p,mid-.164,mid,'stone')
 m.box(x,X,lo,lo+.149,mid-.32,mid-.164,'band')
 m.box(x,X,lo,lo+.085,mid,mid+.065,'cap')
 rr=h.part('Rails','railing',outer=False)
 if not hasattr(h,'handrails'):h.handrails=[]
 h.handrails.append((h.o,height,D,R,l-.046,r+.046))
 steps=h.part('Flights','stair',outer=False,walk='both')
 way=[(west,n+.51,h.o)];bands=[]
 for j,(u,v,a,b,xx,k)in enumerate([(x,l,n,p,west,l-.046),(r,X,p,n,east,r+.046)]):
  sign=(-1,1)[j]
  def yy(t):return a+sign*t*D
  centers=[]
  for i in range(flight-1):
   z=j*mid+(i+1)*R;d=yy(i);e=yy(i+1)
   # Single wedge: horizontal tread above a continuous soffit.
   zlow=z-R-.183;zhigh=z-.183
   row=[(u,min(d,e),zlow if d<e else zhigh),(v,min(d,e),zlow if d<e else zhigh),(v,max(d,e),zhigh if d<e else zlow),(u,max(d,e),zhigh if d<e else zlow)]
   steps.bands([row,[(a0,b0,z-.037)for a0,b0,_ in row]],'stone')
   steps.box(u,v,d,e,z-.037,z,'sill')
   steps.box(u+.035,v-.035,d+sign*.025,d+sign*.043,z,z+.001,'pebble')
   way.append((xx,(d+e)*.5,h.o+z))
   if i%2==0 or i==flight-2:
    fab.post(rr,(k,(d+e)*.5,z+.016),(k,(d+e)*.5,z+.924),(0,sign*D,R),k='iron')
    centers.append((k,(d+e)*.5,z+.47))
    rr.cube(k,(d+e)*.5,z,.075,.075,.033,'steel')
  # A riser apron closes the last exposed edge below the destination slab.
  steps.box(u,v,b,b+sign*.08,(j+1)*mid-R-.18,(j+1)*mid-.164,'band')
  # Posts and a continuous rising guard on both flights.
  for a0,b0 in zip(centers,centers[1:]):fab.rail(rr,[a0,b0],.013,'iron')
  if j==0:
   way.extend([(west,p-.33,h.o+mid),(west,(p+lo)/2,h.o+mid),(east,(p+lo)/2,h.o+mid),(east,p-.33,h.o+mid)])
  else:way.extend([(east,n+.28,h.o+height),(east,n+.62,h.o+height)])
 level=list(h.levels)[list(h.levels).index(h.stamp)+1]
 h.route('ascend.from.'+h.stamp,way,.265,level=level)
 h.manifest['stairs'].append(dict(source=h.stamp,level=level,flight_risers=flight,rise=R,depth=D,clear_span=min(l-x,X-r)-.078,mid_z=h.o+mid,points=[h.s.w(*q) for q in way]))

