"""Conforming base, individually dimensioned paired stairs and the independent four-column cover."""
from position import *
import cad,math
from cad import Kit,IN,OUT
SRC=('CAD21','FIT','R171','DESIGN')
def stepwork():
 for name,row in cad.ground['contact'].items():
  kind=row['kind'];x,y,u,v=row['local_xy'];z=row['top'];n=len(row['vertices'])
  role='site'if kind in ['cheek','footing']else'floor'if kind in ['gallery','landing']else'stair'
  k=Kit(name,role,refs=SRC,walk='both')
  k.vert(row['vertices']);k.vert([(l,r,z)for l,r,_ in row['vertices']])
  edges={}
  for tri in row['triangles']:
   k.face(tuple(reversed(tri)),'basalt')
   k.face(tuple(j+n for j in tri),'stone'if kind in ['footing','cheek']else'step')
   for i,j in zip(tri,tri[1:]+tri[:1]):
    if (j,i)in edges:del edges[(j,i)]
    else:edges[i,j]=True
  for i,j in edges:k.face((i,j,j+n,i+n),'basalt'if kind!='cheek'else'stone')
  # Controlled recessed joints on actual treads and front-edge anti-slip nibs.
  if kind in ['step','landing']:
   for d in [.046,.071,.096]:k.box(x+.026,u-.026,y+d,y+d+.009,z,z+.0019,'grout')
   k.box(x+.009,u-.009,y-.011,y+.002,z-.032,z-.005,'sill')
   if kind=='landing':
    for j in range(1,4):
     a0=x+(u-x)*j*.25;k.box(a0-.002,a0+.002,y+.115,v-.03,z,z+.0008,'grout')
  if kind=='side_step':
   sgn=1 if name.startswith('south_east')else-1
   edge=u if sgn==1 else x
   for q in [.044,.068,.092]:k.box(edge-sgn*q,edge-sgn*(q+.008),y+.02,v-.02,z,z+.0016,'grout')
   k.box(edge+sgn*.011,edge-sgn*.003,y+.007,v-.007,z-.026,z-.002,'sill')
  if kind=='gallery':
   for j in range(1,6):
    q=x+(u-x)*j/6;k.box(q-.002,q+.002,y+.011,v-.012,z,z+.0011,'grout')
    r=y+(v-y)*j/6;k.box(x+.007,u-.007,r-.002,r+.002,z,z+.001,'grout')
  k.finish(check=[n,n+1]if name in ('west.granite.01','east.granite.01','bearing.bed','gallery.pavement')else(),attrs={'bearing':'R171_actual','embed_m':row['embed_m'],'support_type':kind})
 for side,rows in cad.ground['toes'].items():
  k=Kit('bearing.toe.'+side,'site',refs=SRC,walk='both')
  for (a,b),(c,d)in zip(rows,rows[1:]):
   # Encased below the active public triangles, not a replacement surface.
   p=[a,b,d,c]
   k.sweep([[(x,y,z+h)for x,y,z in p]for h in [-.103,.016]],'stone')
  k.finish()
def grips():
 paths={e['id']:e for e in load('contacts_R172.json')['paths']}
 for key,data in STAIRS.items():
  k=Kit('grip.'+key,'rail',refs=SRC)
  n=data['n'];x=data['x'];base=data['lower'];upper=data['upper'];end=data['end']
  going=(upper-base)/(n-1);out=1 if key=='E'else -1
  q=paths[key]['flight']
  for side in [-1,1]:
   a=x+side*(data['clear']*.5+.0585)
   ys=[]
   for j in range(n):
    t=base+(j+.5)*going if j<n-1 else upper+.14
    zz=q[j]['top_z']-FLOOR
    yy=t;top=zz+.973
    if not j or j==n-1 or j%2==0:
     k.tube((a,t,zz+.087),(a,t,zz+.113),.054,'steel',12)
     k.tube((a,t,zz+.113),(a,t,top),.024,'steel',14)
     for s in [-.031,.031]:k.tube((a,t+s,zz+.113),(a,t+s,zz+.121),.007,'brass',6)
    ys.append((a,yy,top))
   for dy,r,mat in [(0.,.031,'joinery'),(-.431,.014,'steel')]:
    lower=ys[0][1];low=ys[0][2]+dy
    rail=[(a,lower+.037,low-.154),(a,lower-.01,low-.123),(a,lower-.026,low-.039),(a,lower,low),(a,ys[-1][1],ys[-1][2]+dy)]
    if side==out:rail.append((a,end-.068,.973+dy))
    else:rail.extend([(a,upper+.177,.973+dy-.021),(a,upper+.19,.973+dy-.127)])
    k.elbow(rail,r,mat,(1,0,0),14)
  # Top guard is across the outer edge and blind end only, leaving the turn fully open.
  y=end-.068;start=x+out*(data['clear']*.5+.0585);stop=out*(X+.356)
  for a in [start,.5*(start+stop),stop]:
   h=.087 if a==start else 0
   k.tube((a,y,h),(a,y,h+.032),.051,'steel')
   k.tube((a,y,h+.032),(a,y,.973),.023,'steel')
  for z,r in [(.973,.031),(.542,.014)]:k.tube((start,y,z),(stop,y,z),r,'joinery'if z>.7 else'steel')
  k.finish()
 for name,(toe,sg,n,width)in GATES.items():
  k=Kit('grip.'+name,'rail',refs=SRC)
  q=paths[name]['flight']
  for end in [-1,1]:
   y=CROSS+end*(width*.5+.033)
   u=[]
   for j,step in enumerate(q):
    x=inv(*step['center_xyz'])[0];z=step['top_z']-FLOOR
    if j in (0,n-1,n//2):
     k.tube((x,y,z+.066),(x,y,z+.087),.032,'steel',12)
     k.tube((x,y,z+.087),(x,y,z+.943),.019,'steel')
    u.append((x,y,z+.943))
   for dz,r in [(0,.027),(-.46,.011)]:
    p=[(x,t,z+dz)for x,t,z in (u[0],u[-1])]
    k.tube(p[0],p[1],r,'joinery')
  k.finish()
def gallery():
 k=Kit('gallery.columns','column',refs=SRC)
 for a in [-1.25,1.25]:
  for b in [-10.902,-13.112]:
   k.cub(a,b,.073,.359,.359,.146,'basalt')
   k.cub(a,b,.178,.337,.337,.064,'stone')
   k.sweep([[(a+u*q,b+v*q,z)for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]for z,q in [(.21,.175),(.28,.145),(.331,.135)]],'sill')
   k.cub(a,b,1.793,.268,.268,2.924,'stone')
   for sx in [-1,1]:
    k.cub(a+sx*.139,b,1.807,.01,.203,2.778,'trim');k.cub(a,b+sx*.139,1.807,.203,.01,2.778,'trim')
   k.cub(a,b,3.298,.316,.316,.086,'sill')
   k.sweep([[(a+u*q,b+v*q,z)for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]for z,q in [(3.341,.15),(3.468,.165),(3.526,.179)]],'stone')
   k.cub(a,b,3.557,.363,.362,.062,'trim')
   k.cub(a,b,3.593,.209,.224,.010,'stone')
 k.finish(check=[0,7])
 m=Kit('gallery.beams','beam',refs=SRC)
 for x in [-1.25,1.25]:
  m.box(x-.12,x+.12,-13.319,-YS,3.598,3.821,'case')
  m.box(x-.135,x+.135,-13.318,-YS,3.613,3.652,'jade')
 for y in [-10.902,-13.112]:
  m.box(-1.13,1.13,y-.108,y+.108,3.773,3.821,'case')
  m.box(-1.13,1.13,y-.133,y+.133,3.766,3.802,'jade')
 for y in [-11.376,-11.78,-12.184,-12.588]:m.box(-1.13,1.13,y-.039,y+.039,3.694,3.821,'oak')
 m.finish()
 m=Kit('gallery.cover','canopy',refs=('CAD21','WALL336','DESIGN'))
 a=1.467;y=-13.391
 m.box(-a,a,y,-YS,3.409,3.52,'sill')
 # The measured north wall has a central window. The closure bears above its head, clear of all trim.
 m.box(-1.428,1.428,-13.609,y,3.409,3.526,'stone')
 m.box(-1.426,1.426,-13.616,-13.609,3.435,3.546,'pipe')
 m.box(-1.425,1.425,-13.615,-13.596,3.546,3.695,'pipe')
 for sign in [-1,1]:
  m.front([(0,3.52),(sign*a,3.52),(sign*a,3.55),(0,3.779)],y,-YS,'roof.bed')
  for j in range(12):
   p=y+.083+.232*j
   m.bar((0,p,3.793),(sign*1.493,p,3.565),.091,.045,'jade')
   m.tube((sign*.016,p,3.808),(sign*1.508,p,3.576),.043,'stud',10)
   if j<11:m.bar((0,p+.116,3.766),(sign*1.493,p+.116,3.538),.155,.045,'crackle')
  m.box(sign*(a-.023),sign*(a+.036),y,-YS,3.413,3.562,'jade')
 m.tube((0,y-.04,3.79),(0,-YS,3.79),.078,'jade',14)
 m.v=[(u,v,z+.412)for u,v,z in m.v]
 m.finish(check=[0])
 # A drain and a waist-level stop below the existing window. No entry or cutting into 336.
 m=Kit('gallery.rear_joint','trim',refs=('CAD21','WALL336','DESIGN'))
 m.box(-1.36,1.36,-13.61,-G_EDGE,-.103,-.024,'basalt')
 for i in range(20):
  x=-1.32+i*.136;m.box(x-.051,x+.051,-13.592,-G_EDGE,-.024,.002,'steel')
 for x in [-1.27,0,1.27]:m.cub(x,-13.374,.466,.056,.062,.932,'steel')
 for i in range(17):
  x=-1.18+i*.1475;m.cub(x,-13.374,.47,.019,.023,.714,'joinery')
 for z in [.115,.835,.931]:m.cub(0,-13.374,z,2.61,.059,.051,'oak'if z>.9 else'steel')
 m.finish()
 s=Kit('gallery.wall_light','equipment',refs=SRC)
 s.cub(0,-11.983,3.349,.102,.084,.12,'brass')
 s.cub(0,-11.983,3.227,.278,.276,.159,'light')
 for x in [-.133,.133]:
  for y in [-12.117,-11.849]:s.cub(x,y,3.224,.017,.016,.177,'case')
 s.cub(0,-11.983,3.133,.296,.294,.022,'case')
 s.v=[(u,v,3.821+(z-3.409)*.275)for u,v,z in s.v]
 s.finish()

