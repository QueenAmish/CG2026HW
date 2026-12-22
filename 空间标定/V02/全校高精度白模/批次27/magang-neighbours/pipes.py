"""Continuous formed tubes, mitred bends and fitted fishmouth ends.
All collars belong to the fabricated part. No automatic mesh welding or booleans.
"""
import math
from mathutils import Vector,Quaternion
PI=math.pi
UP=(0,0,1)
def V(v):return Vector(tuple(float(i)for i in v))
def D(a,b):return (V(b)-V(a)).normalized()
def canonical(m,v):
 x,y=m.xy(v[0],v[1]);return (float(x),float(y),float(v[2]))
def tube(m,path,r,k,bend=None,n=16,sockets=(None,None),name='formed',mitre=False,cap=(False,False)):
 """Sweep one indexed tube over tangent circular arcs. No disks inside elbows.
 A socket is (host axis,host radius). Cut the end ring to the outside of
 the receiving post, with a short weld flare and a sub-millimetre root.
 """
 q=[V(p)for p in path]
 if bend is None:bend=2.64*r
 rows=[];bends=[];ports=[]
 def add(point,tangent,rad=None,custom=None):
  if rows and (point-rows[-1][0]).length<.000003:return
  rows.append((point,tangent,rad if rad is not None else r,custom))
 start=D(q[0],q[1]);end=D(q[-2],q[-1])
 def ring_end(j):
  p=q[0]if j==0 else q[-1]
  inward=start if not j else -end
  socket=sockets[j]
  if socket:
   v,R=socket;axis=V(v).normalized();c=inward.dot(axis)
   sin=math.sqrt(max(.0,1.-c*c))
   if sin<.15 or R<r*1.023:raise ValueError(('invalid branch',name,r,R,c))
   flare=min(R*.977,r*1.165)
   def notch(dir0,r0,p=p):
    cross=dir0*r0
    radial=inward-axis*c
    h=cross-axis*axis.dot(cross)
    dot=radial.dot(h);ss=radial.length_squared
    # Orient the cut edge toward the pipe centre. The root lies inside
    # the receiving wall, well short of its diameter.
    t=(-dot+math.sqrt(max(.0,dot*dot+ss*(R*R-h.length_squared))))/ss
    return p+cross+inward*(t-min(.00094,R*.05))
   rings=[(p,flare,notch),(p+inward*((R+r*abs(c))/sin+.002),r,None)]
   ports.append(dict(end=j,axis=canonical(m,axis),radius=float(R),center=m.at(*p)))
  elif cap[j]:
   rings=[(p-inward*(r*math.sin(t)),r*math.cos(t),None)for t in (1.477,1.25,.98,.67,.33,.0)]
  else:rings=[(p,r,None)]
  if j:rings.reverse()
  for pt,rr,fun in rings:add(pt,(end if j else start),rr,fun)
 ring_end(0)
 for i in range(1,len(q)-1):
  a,p,b=q[i-1:i+2];u=D(a,p);v=D(p,b)
  cosine=min(1.,max(-1.,u.dot(v)))
  if cosine>.99998:continue
  angle=math.acos(cosine);bis=(u+v).normalized();normal=u.cross(v).normalized()
  assert cosine>-.999,(name,a,p,b)
  R=min(bend,.42*min((p-a).length,(b-p).length)/math.tan(.5*angle))
  if mitre or R<1.16*r:
   # True ellipse obtained by the bisecting plane through the corner.
   side=normal.cross(bis)
   def corner(direction,r0,pt=p,side=side,coshalf=math.cos(.5*angle)):
    return pt+r0*(direction+side*(direction.dot(side)*(1/coshalf-1)))
   bends.append(dict(kind='mitre',at=len(rows),degrees=math.degrees(angle)))
   add(p,bis,r,corner);continue
  tangent=p-u*(R*math.tan(.5*angle))
  centre=tangent+normal.cross(u)*R;radius=tangent-centre
  count=max(5,math.ceil(angle/.1222))
  bends.append(dict(kind='radius',first=len(rows),segments=count,radius=R,degrees=math.degrees(angle)))
  for j in range(count+1):
   rotation=Quaternion(normal,angle*j/count)
   add(centre+rotation@radius,(rotation@u).normalized())
 ring_end(1)
 # Additional tangent stations avoid very long, thin triangles in the
 # saved tessellation. They also make fillet/receiver distance tests stable.
 original=rows;rows=[];old_indices={}
 for i,row in enumerate(original):
  if i:
   a0,t0,r0,c0=original[i-1];a1,t1,r1,c1=row
   segments=math.ceil((a1-a0).length/.135)
   if segments>1 and t0.dot(t1)>.9998 and not(c0 or c1):
    for j in range(1,segments):
     rows.append((a0.lerp(a1,j/segments),t0,r0,None))
  old_indices[i]=len(rows);rows.append(row)
 for t in bends:
  idx='first'if t['kind']=='radius'else'at';t[idx]=old_indices[t[idx]]
 first=len(m.data.vertices);face0=len(m.data.faces)
 ax=rows[0][1];seed=V((1,0,0))if abs(ax.x)<.8 else V((0,1,0))
 side=ax.cross(seed).normalized();geom=[]
 for p,t,rad,cut in rows:
  if ax.dot(t)<.9999999:side=ax.rotation_difference(t)@side
  other=t.cross(side).normalized();side=other.cross(t).normalized()
  dirs=[side*math.cos(j*2*PI/n)+other*math.sin(j*2*PI/n)for j in range(n)]
  geom.append([tuple(cut(d,rad)if cut else p+d*rad)for d in dirs])
  ax=t
 m.bands(geom,k)
 m.data.smooth.append((face0,len(m.data.faces)-2))
 m.data.fittings.append(dict(label=name,first=first,n=n,r=float(r),rings=len(rows),bends=bends,ports=ports,face0=face0))
def post(m,foot,at,axis,r=.019,R=.032,k='green'):
 tube(m,[foot,at],r,k,n=16,sockets=(None,(axis,R)),name='saddle-post')
def rail(m,ps,r,k,host=.019):
 tube(m,ps,r,k,bend=.049,n=14,sockets=((UP,host),(UP,host)),name='between-posts')
def loop(m,curve,rad,k,n=9):
 pts=[V(t)for t in curve];count=len(pts);geom=[]
 normal=D(pts[0],pts[1]).cross(D(pts[1],pts[2])).normalized()
 for i,p in enumerate(pts):
  t=D(pts[i-1],pts[(i+1)%count]);side=t.cross(normal).normalized()
  geom.extend([tuple(p+rad*(normal*math.cos(j*math.tau/n)+side*math.sin(j*math.tau/n)))for j in range(n)])
 first=len(m.data.vertices);face0=len(m.data.faces)
 faces=[(i*n+j,i*n+(j+1)%n,((i+1)%count)*n+(j+1)%n,((i+1)%count)*n+j)for i in range(count)for j in range(n)]
 m.poly(geom,faces,k);m.data.smooth.append((face0,len(m.data.faces)))
 m.data.fittings.append(dict(label='closed-hoop',first=first,n=n,r=rad,rings=count,bends=[],ports=[],closed=True,face0=face0))
