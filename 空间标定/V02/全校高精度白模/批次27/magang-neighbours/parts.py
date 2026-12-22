"""Masonry, low brick arches, timber panels and individual contact profiles."""
from items import *
from flight import stair
import pipes as fab
from intent import layout,ring
import math
from math import sin,cos,pi
def pos(h,k):
 h.stamp=k;h.o=h.levels[k]
def new(n):
 h=House(n);h.a.CORE=h.surfaces['core']
 h.a.FLOORS=list(np.diff(list(h.levels.values())))
 h.manifest['outer_edges']=h.a.body;h.manifest['portals']=[];h.manifest['approach_routes']=[]
 h.source='ALBUM ORTHO B21'if n!=112 else'CAD B21'
 return h
def level(h,k):
 pos(h,k)
 for code,id,name,use in h.surfaces['rooms']:
  if k==code:h.room(id,name,use)
 h.room('Hall','梯间、走廊与平台','circulation')
 m=h.part('Plate','floor',walk='both',src='R17 DES');h.witness('Plate')
 for row in h.surfaces['slabs'][k]['tris']:
  pts=row
  area=sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(pts,pts[1:]+pts[:1]))
  if area<0:pts=pts[::-1]
  m.bands([[(x,y,z)for x,y in pts]for z in [-.16,0]],['band','band','band','plaster','tile'if k!='R'else 'roof'])
 return Draw(h,list(h.levels).index(k))
def quad(m,arr,z,Z,k):
 pts=list(arr)
 if sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts=pts[::-1]
 m.bands([[(x,y,z)for x,y in pts],[(x,y,Z)for x,y in pts]],k)
def contour(h):
 """A narrow projecting foot moulding scribed along every edge. The ground stays unaltered."""
 m=h.batch('Toe','site',walk='both',src='R17 BEND'if h.n==100 else'R17')
 h.witness('Toe');s=h.grade;h.manifest['footing_pairs']=[]
 vertices=h.a.body
 for j,(a,b)in enumerate(zip(vertices,vertices[1:]+vertices[:1])):
  u,v=np.array(a),np.array(b);length=math.dist(a,b);e=(v-u)/length;out=np.array([e[1],-e[0]])
  assert length>.35
  N=math.ceil(length/(.055 if h.n==100 and j in (9,10,11)else .192))
  for t in range(N):
   start=(t+.0)*length/N;end=(t+1)*length/N
   points=[u+start*e,u+end*e,u+end*e+out*.088,u+start*e+out*.088]
   points=points[::-1]
   bottom=[s.z(*p)for p in points]
   m.bands([[(x,y,z+h0)for (x,y),z in zip(points,bottom)]for h0 in [-.138,.014]],'stone')
   mid=u+(start+end)*.5*e+out*.054
   h.manifest['footing_pairs'].append([str(j),*s.w(*mid,s.z(*mid))])
   if t==N//3:h.contact('toe.'+str(j),*mid,s.z(*mid)+.014)
def mount(h):
 s=h.s;contour(h)
 contact=read(s.home/'contacts_R172.json')
 for edge,d in enumerate(h.a.stairs):
  cr=contact['paths'][edge];a,e,P,reach,r,toe,pad=layout(d);key=d['key']
  z=h.z;rise=cr['treads'][0]['rise_m']
  markers=[];m=h.batch('Step.'+key,'site',walk='both',src='R17 '+h.source);h.witness('Step.'+key)
  rail=h.batch('Rail.'+key,'railing')
  for j in range(d['number']):
   hi=reach-j*d['depth'];lo=hi-d['depth'];top=z-(d['number']-1-j)*rise
   poly=[P(hi,r),P(lo,r),P(lo,-r),P(hi,-r)]if j<d['number']-1 else pad
   bed=min(s.z(*q)for q in poly)-.126
   quad(m,poly,bed,top-.053,'plinth');quad(m,poly,top-.053,top,'stone')
   q=P((lo+hi)/2,0)if j<d['number']-1 else P(-.338,0)
   markers.append((*q,top))
   for k in [-1,0,1]:h.contact(f'{key}.{j+1}.{k+1}',*P(hi-.154,k*(r-.041)),top)
   for val in [.038,.061]:
    m.bar(*P(hi-val,-r+.033),*P(hi-val,r-.033),top,.0013,.008,'cap')
  # Continue each inclined rail round its own measured landing. Posts
  # contact straight tangents. No post is placed at an arc apex.
  for sign in [-1,1]:
   u=(r-.058)*sign
   corner=P(-.5*d['depth'],u)
   if h.n==87 and key=='N':
    turns=[(.946,7.791),(.946,6.142)] if sign<0 else [(-1.743,6.136)]
   elif h.n==87:turns=[(corner[0],-6.944)]
   elif h.n==100:
    turns=[(corner[0],7.769),(.981,7.769),(.981,7.292)] if sign<0 else [(corner[0],5.481)]
   else:turns=[(corner[0],4.797)]
   start=P(reach-.05,u);rise_axis=(-a[0]*d['depth'],-a[1]*d['depth'],rise)
   begin=(*start,z+.97-(d['number']-.5-.05/d['depth'])*rise)
   line=np.array([corner,*turns])
   upper=[begin,*[(*p,z+.97)for p in line]]
   # Form a rounded downward termination, socketed into the slab.
   end=(*turns[-1],z+.021)
   fab.tube(rail,upper+[end],.035,'teak',bend=.068,n=24,cap=(True,False),name='entry-return')
   rail.cube(*turns[-1],z,.089,.089,.049,'steel')
   anchor=[]
   for j in range(d['number']-1):
    x,y=P(reach-(j+.5)*d['depth'],u);zz=z-(d['number']-1-j)*rise
    rail.cube(x,y,zz,.094,.094,.034,'cap')
    fab.post(rail,(x,y,zz+.019),(x,y,zz+.97),rise_axis,.022,.035)
    anchor.append((x,y,zz+.511))
   for last,following in zip(anchor,anchor[1:]):fab.rail(rail,[last,following],.014,'green',.022)
   last=anchor[-1]
   for i,(first,following)in enumerate(zip(line,line[1:])):
    corner_mid=(*first,z+.511);vec=following-first;length=np.linalg.norm(vec);vec=vec/length
    xs=np.linspace(.106,length-.106,max(2,math.ceil((length-.212)/.151)+1)) if length>.286 else [length*.5]
    prior=last
    lower=None
    for j,t in enumerate(xs):
     x,y=first+t*vec;pt=(x,y,z+.511)
     rail.cube(x,y,z,.083,.083,.045,'steel')
     fab.post(rail,(x,y,z+.023),(x,y,z+.97),(*vec,0),.018,.035)
     guides=[last,corner_mid,pt]if not j else[last,pt]
     fab.tube(rail,guides,.011,'green',bend=.03,n=14,sockets=((fab.UP,.022 if not i and not j else .018),(fab.UP,.018)),name='entry-crossbar')
     if lower is not None:fab.rail(rail,[lower,(x,y,z+.157)],.011,'green',host=.018)
     elif i:fab.rail(rail,[(*prior[:2],z+.157),(*first,z+.157),(x,y,z+.157)],.011,'green',host=.018)
     lower=(x,y,z+.157);last=pt
   fab.tube(rail,[last,(*turns[-1],z+.511)],.011,'green',n=14,sockets=((fab.UP,.018),(fab.UP,.035)),name='entry-end-socket')
  # A clear turn at the head of the oblique or end-on stair.
  x,y=d['door']
  last=(x,y+.737 if key=='N'else y-.655,z)
  if h.n==100:last=(x,6.743,z)
  markers.extend([last,(x,y,z),(x,y+(-.849 if key=='N'else .849),z)])
  h.route('entry.'+key,markers,.239,level='L1')
  line=cr['existing_ground_only_xyz'];walk=h.grade.route([s.loc(*q[:2])for q in line])
  h.manifest['approach_routes'].append([s.w(*p)for p in walk])
  if not edge:h.manifest['approach']=[s.w(*p)for p in walk]
def base(h,outline,z,top,name='Stonework'):
 m=h.batch(name,'wall',src='R17 DES')
 quad(m,outline,z,top-.218,'plinth')
 quad(m,outline,top-.218,top-.16,'stone')
def seat_core(h,z,f=9):
 k=list(h.levels);idx=k.index(h.stamp)
 assert idx<len(k)-1
 stair(h,h.levels[k[idx+1]]-h.o,f)
def prism(m,ps,ya,yb,k):
 """Extrude a counterclockwise x,z profile toward y, with a real back return."""
 pts=list(ps)
 if sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts.reverse()
 ya,yb=sorted([ya,yb]);u=len(pts)
 v=[(x,y,z)for y in (ya,yb)for x,z in pts]
 faces=[tuple(range(u)),tuple(range(2*u-1,u-1,-1))]
 for j in range(u):faces.append((j,j+u,(j+1)%u+u,(j+1)%u))
 m.poly(v,faces,k)
def historic_panel(m,w,z,top,t,rise=.0,leaves=3,screen=False):
 """Full thickness, curved masonry return, recessed glazed/screen sash and fanlights."""
 R=w*.5;B=t*.5;spring=top-rise
 fr='teak'if screen else'green';glass='tint' if screen else'glass'
 m.box(-R-.083,R+.083,-B-.024,B+.139,z-.081,z,'sill')
 m.box(-R-.064,R+.064,B+.058,B+.116,z-.112,z-.081,'stone')
 if rise>0:
  steps=32 if w>2.0 else 20
  def point(i,off=0):
   f=pi*i/steps
   return -(R+off)*cos(f),spring+(rise+off)*sin(f)
  for j in range(steps):
   l,h0=point(j);r,h1=point(j+1)
   # Fill rectangular head to the elliptical soffit, no planar impostor.
   rim=top+.121
   prism(m,[(l,h0),(r,h1),(r,rim),(l,rim)],-B,B,'brick')
   prism(m,[point(j+.021),point(j+1-.021),point(j+1-.021,.137),point(j+.021,.137)],B,B+.037,'clay'if j%2 else'red')
   prism(m,[point(j),point(j+1),point(j+1,-.051),point(j,-.051)],-.035,.038,fr)
   f0=point(j,-.051);f1=point(j+1,-.051)
   verts=[(f0[0],spring),(f1[0],spring)]
   if j<steps-1:verts.append(f1)
   if j:verts.append(f0)
   if not screen:prism(m,verts,-.014,-.004,glass)
  for j in range(1,leaves):
   xx=-R+.051+j*(w-.102)/leaves
   peak=spring+(rise-.051)*math.sqrt(max(0.,1-(xx/(R-.051))**2))
   m.box(xx-.019,xx+.019,-.033,.027,spring,peak,fr)
  if not screen:
   for a in (.24,.5,.76):
    x,q=point(steps*a,-.049)
    m.tube((0,.04,spring),(x,.04,q),.013,fr)
 else:
  m.box(-R-.109,R+.109,B,B+.106,top,top+.101,'sill')
  m.box(-R-.061,R+.061,B,B+.062,top+.101,top+.153,'cap')
 for u in [-R,R-.057]:m.box(u,u+.057,-.051,.054,z,spring,fr)
 for v in [z,spring-.061]:m.box(-R+.057,R-.057,-.047,.048,v,v+.061,fr)
 for i in range(leaves):
  x=-R+.057+i*(w-.114)/leaves;X=x+(w-.114)/leaves
  if screen:
   # The historical photo has shadow in the deep pass-through gallery.
   # Keep it open and provide a physical low guard and thin screen stiles.
   m.box(x+.013,X-.013,-.012,.023,1.001,1.044,'teak')
   for u in np.linspace(x+.063,X-.063,max(2,round((X-x)/.125))):
    m.stanchion(u,.002,z+.05,.014,.023,1.012-z-.05,'green')
    for zz in [z+.059,.988]:m.cube(u,.002,zz,.022,.028,.015,'teak')
   m.stanchion((x+X)/2,.006,1.033,.013,.023,spring-1.083,'green')
  else:m.box(x,X,-.012,-.003,z+.061,spring-.061,glass)
  for c in [x+.012,X-.012]:m.cube(c,.015,z+.061,.024,.053,spring-z-.122,fr)
  for rr in ([.48]if screen else[.345,.672]):
   z1=z+(spring-z)*rr;m.box(x,X,.003,.035,z1-.011,z1+.011,fr)
  if not screen:m.cube(X-.06,-.038,z+.36,.037,.056,.108,'bronze')
def arch(x,width,base,peak,rise=.45,n=3,screen=False):
 return (x,width,base,peak+(.121 if rise else 0.),'screen'if screen else'arch',n,rise)
def elevation(h,id,side,c,lo,hi,H,ops=(),th=.28,finish=None,mould=True):
 m=side_axis(h.part('Wall.'+id,'wall',src=h.source),side,c)
 pieces(m,lo,hi,th,H,ops,finish or ('brick'if side in 'NS' else'brickX'))
 B=th*.5
 if mould:
  m.box(lo,hi,B,B+.073,H-.128,H-.021,'band')
  m.box(lo,hi,B+.011,B+.093,H-.158,H-.128,'cap')
  # True recessed courses at the stone base, interrupted at every opening.
  p=lo
  for x,w,b,k,*_ in sorted(ops)+[(hi,0,0,0)]:
   if b>.333:continue
   l=x-w*.5
   if p+.025<l:
    m.box(p,l,B,B+.061,.022,.209,'cap');m.box(p,l,B,B+.08,.209,.249,'sill')
   p=x+w*.5
 for i,(x,w,z,Z,kind,j,r)in enumerate(ops):
  tag=f'{id}.{i+1:02d}';isdoor=not z
  a=side_axis(h.part(('Door.'if isdoor else'Window.')+tag,'door'if isdoor else'window',src=h.source),side,c).offset(x=x)
  if isdoor:
   if r=='inside':a=a.offset(n=(0,-1))
   swing(a,w,Z,th,kind,j,r)
   h.manifest['portals'].append(dict(id=h.stamp+'.'+tag,kind=kind,side=side,xyz=h.s.w(*m.at(x,0,0)),raw=w,level=h.stamp))
  elif kind in ('arch','screen'):historic_panel(a,w,z,Z-(.121 if r else 0),th,r,j,kind=='screen')
  else:window(a,w,z,Z,th,kind,j,r)
def roofplate(m,corners,th,k):
 pts=corners
 if sum(a[0]*b[1]-b[0]*a[1]for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts=pts[::-1]
 m.bands([[(x,y,z-th)for x,y,z in pts],pts],k)
def rolled(m,a,b,p,q,spacing=.195,col='green'):
 """Sloping glazed pan and roll field; eave endpoints a,b, ridge endpoints p,q."""
 aa,bb,pp,qq=[np.array(v,dtype=float)for v in (a,b,p,q)]
 corner=[a,b,q,p]if p!=q else [a,b,p]
 roofplate(m,corner,.131,col)
 count=max(2,round(np.linalg.norm(bb-aa)/spacing))
 for i in range(count+1):
  t=i/count
  low=aa+t*(bb-aa);up=pp+t*(qq-pp)
  m.tube(low+[0,0,.026],up+[0,0,.026],.048,col if i%7 else 'patina',7)
  m.tube(low+[0,0,.03],low+(up-low)*.031+[0,0,.03],.054,'glaze',8)
 rows=max(3,round(np.linalg.norm(pp-aa)/.461))
 for t in np.linspace(.06,.934,rows):
  m.tube(aa+(pp-aa)*t+[0,0,.012],bb+(qq-bb)*t+[0,0,.012],.017,col,6)
 m.tube(aa,bb,.067,'glaze',9)
def hip(m,x,X,y,Y,z,Z,u,v,cy,col='glaze'):
 a=(x,y,z);b=(X,y,z);c=(X,Y,z);d=(x,Y,z);l=(u,cy,Z);r=(v,cy,Z)
 for p,q,s,t in [(a,b,l,r),(b,c,r,r),(c,d,r,l),(d,a,l,l)]:rolled(m,p,q,s,t,col=col)
 for p,q in [(a,l),(b,r),(c,r),(d,l),(l,r)]:
  start=np.array(p)+[0,0,.066];end=np.array(q)+[0,0,.066]
  m.tube(start,end,.122,'glaze',12)
  for t in np.arange(0,.989,.064):m.tube(start+t*(end-start),start+(t+.006)*(end-start),.136,'patina',10)
def casing(m,x,X,y,Y,z,wall=.147):
 for a,b in [(y,y+wall),(Y-wall,Y)]:m.box(x,X,a,b,z-.177,z,'teak')
 for a,b in [(x,x+wall),(X-wall,X)]:m.box(a,b,y+wall,Y-wall,z-.177,z,'teak')
 for a,b in [(y+.203,Y-.203)]:
  for u in np.arange(x+.26,X-.19,.442):
   m.box(u-.039,u+.039,y+.132,y+1.221,z-.239,z-.085,'walnut')
   m.box(u-.039,u+.039,Y-1.221,Y-.132,z-.239,z-.085,'walnut')
 for v in np.arange(y+.44,Y-.4,.474):
  for l,r in [(x+.129,x+.985),(X-.985,X-.129)]:m.box(l,r,v-.047,v+.047,z-.241,z-.071,'walnut')
def lamp(h,room,x,y,H):
 m=piece(h,room,'Pendant',x,y,0,True)
 m.spindle(0,0,[(.119,H-.061),(.143,H)],'bronze')
 fab.tube(m,[(0,0,H-.044),(0,0,H-.438)],.012,'bronze',n=16,name='pendant')
 m.spindle(0,0,[(.182,H-.562),(.15,H-.452),(.075,H-.423)],'lamp',16)
def vent_cap(m,x,y,z,Z,w=.69,d=.788):
 m.cube(x,y,z,w,d,Z-z-.437,'red')
 m.cube(x,y,Z-.437,w+.086,d+.085,.065,'sill')
 for u in [-1,1]:
  for v in [-1,1]:m.cube(x+u*w*.417,y+v*d*.422,Z-.372,.098,.099,.372,'brick')
 for side in [-1,1]:
  for j in range(2):m.cube(x,y+side*d*.446,Z-.264+j*.095,w-.057,.036,.043,'green')
 for sign in [-1,1]:
  roofplate(m,[(x-w*.756,y,Z+.225),(x+w*.756,y,Z+.225),(x+w*.756,y+sign*d*.756,Z+.07),(x-w*.756,y+sign*d*.756,Z+.07)],.11,'glaze')
 m.tube((x-w*.813,y,Z+.233),(x+w*.813,y,Z+.233),.057,'glaze')

