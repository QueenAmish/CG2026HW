"""On-grade foundations and landings, all sampled from the active integrated R17 ground triangles."""
from openings import *
def ring(m,w,d,b,z,Z,k):
 m.box(-w,w,-d,-d+b,z,Z,k);m.box(-w,w,d-b,d,z,Z,k)
 m.box(-w,-w+b,-d+b,d-b,z,Z,k);m.box(w-b,w,-d+b,d-b,z,Z,k)
def foundation(h):
 s=h.s;W,D=h.w,h.d;z=h.z
 b=h.batch('Substructure','wall',src='R17');h.witness('Substructure')
 # The wall toe follows the site and the upper slab is kept level. There is no added paving.
 pad=h.batch('Footplate','site',walk='both',src='R17')
 top=z-.205
 ring(b,W+.024,D+.024,.345,top,z-.16,'cap')
 assert top>max(s.z(x,y)for x in [-W,W]for y in[-D,D])-.002,('low base',top)
 keypoints=[];pairs=[]
 for side,end,edge in [('N',W,D),('S',W,-D),('W',D,-W),('E',D,W)]:
  m=side_axis(b,side,edge);p=side_axis(pad,side,edge)
  lo=-end if side in 'NS' else -end+.32;hi=-lo
  # chamfered toe drip. Inset corners deliberately butt against the adjoining wall.
  l=-end-.11 if side in 'NS'else -end
  ends=np.linspace(l,-l,2*math.ceil(end/.34)+1)
  for j,(a,r)in enumerate(zip(ends,ends[1:])):
   profile=[(a,0),(r,0),(r,.11),(a,.11)]
   heights=[s.z(*p.at(u,v,0)[:2]) for u,v in profile]
   p.bands([[(u,v,zz+off)for (u,v),zz in zip(profile,heights)]for off in [-.115,.014]],'stone')
   # Integral wall, completely bedded below the old soil. Solid ring of stepped depth.
   x=max(lo,a);X=min(hi,r)
   if X>x+.0001:
    bottom=min(heights)-.18
    voids=[(q-w*.5,q+w*.5,z+v,z+t)for k,q,w,v,t in getattr(h.a,'BASE_VENTS',[])if k==side and q+w*.5>x and q-w*.5<X]
    spans=sorted({x,X}|{float(u)for A,B,_,_ in voids for u in [A,B]if x<u<X})
    for u,v in zip(spans,spans[1:]):
     if v-u<.00009:continue
     spans0=[(lower,upper)for A,B,lower,upper in voids if A<=(u+v)*.5<=B]
     if spans0:
      low,high=spans0[0]
      assert bottom<low<high<top
      m.box(u,v,-.32,0,bottom,low,'plinth');m.box(u,v,-.32,0,high,top,'plinth')
     else:m.box(u,v,-.32,0,bottom,top,'plinth')
   u=(a+r)/2;xy=p.at(u,.054,0)[:2]
   z0=s.z(*xy)
   pairs.append([side,*s.w(*xy,z0)])
   if j in [2,len(ends)-4]:
    label=f'{side}.{j}';h.contact(label,*xy,z0+.014);keypoints.append(dict(id=label,ground=s.w(*xy,z0),toe=s.w(*xy,z0+.014)))
 h.manifest['footing_pairs']=pairs;h.manifest['perimeter']=keypoints
def numbers(m,value,x,y,z,height):
 stroke='abcedf','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg'
 k=height/.16
 for j,n in enumerate(str(value)):
  xx=x+.112*k*(j-(len(str(value))-1)/2)
  for name,u,v,p,q in [('a',-.032,.070,.032,.080),('b',.033,.005,.044,.073),('c',.033,-.073,.044,-.005),('d',-.032,-.080,.032,-.070),('e',-.044,-.073,-.033,-.005),('f',-.044,.005,-.033,.073),('g',-.032,-.005,.032,.005)]:
   if name in stroke[int(n)]:m.box(xx+u*k,xx+p*k,y,y+.007,z+v*k,z+q*k,'letter')
def steps(h):
 s=h.s;a=h.a
 x,side,ew,ns,land,dep=a.ENTRY
 c={'N':h.d,'S':-h.d,'E':h.w,'W':-h.w}[side]
 m=side_axis(h.batch('Entry.Stone','site',walk='both',src='R17 MAP24'),side,c).offset(x=x)
 h.witness('Entry.Stone')
 width=ew+.68;hw=width/2
 reach=land+dep*(ns-1)
 def ground(u,v):
  X,Y=m.at(u,v,0)[:2];return (X,Y,s.z(X,Y))
 base=ground(0,reach);rise=(h.z-base[2])/ns
 assert .07<rise<=.184,(rise,base,ns)
 def w(q):return s.w(*q)
 path=s.route(a.ACCESS)
 if math.dist(base,path[-1])>.65:raise ValueError(('route mismatch',base,path[-1]))
 if not s.rd[s.sample(*path[0][:2])[1]]:raise ValueError(('unmapped road',path[0]))
 toe=[ground(dx,reach)for dx in [-hw,0,hw]];bottom=min(t[2]for t in toe)
 result=dict(part_id=s.src['part_id'],school_number=s.school,local_reference='V01 · EPSG32649 · EGM2008 display, m',source_sha=s.context['source_sha256'],
   road_xyz=w(path[0]),existing_ground_only_xyz=[w((u,v,s.z(u,v)))for u,v in a.ACCESS],
   supplied_public_path=False,supplied='只含紧贴建筑的门阶、平台及勒脚，未铺支路至起步点之间的短径。',
   entry_face=side,toe_left_center_right_xyz=[w(t)for t in toe],edges_order='沿本栋局部横坐标从小到大。最外侧第一踏步前缘的公面标高。',
   treads=[],threshold_xyz=w(m.at(0,0,h.z)),contacts=h.manifest['perimeter'],entry_clear_width_m=round(ew-.216,3),apron_width_m=width)
 h.manifest['approach']=[w(p)for p in path]
 walk=[]
 for j in range(ns):
  z=h.z-rise*(ns-1-j)
  hi=reach-j*dep;lo=hi-dep if j<ns-1 else 0
  # The face is embedded at each width station; the dressed stone has a continuous top.
  zs=[ground(u,v)[2]for u in [-hw,0,hw]for v in [lo,hi]]
  bed=min(zs)-.117
  assert max(zs)<z-.018,('invalid step',zs,z)
  m.box(-hw,hw,lo,hi,bed,z-.052,'plinth')
  m.box(-hw-.015,hw+.015,lo,hi,z-.052,z,'stone')
  for u in [-.071,-.042]:m.box(-hw+.11,hw-.11,hi+u,hi+u+.008,z,z+.0018,'pebble')
  if hi-lo>1.1:
   for u in [-.33,.33]:m.box(u-.003,u+.003,lo+.03,hi-.10,z,z+.0016,'cap')
  p=m.at(0,(lo+hi)/2,z);walk.append(p)
  result['treads'].append(dict(index=j+1,center_xyz=w(p),edge_xyz=[w(m.at(u,hi,z))for u in [-hw,0,hw]],width_m=width,depth_m=hi-lo,rise_m=rise))
  for u,title in [(-hw+.028,'A'),(.0,'C'),(hw-.028,'B')]:h.contact(f'entry.{j+1}.{title}',*m.at(u,(hi+lo)*.5,z))
 result['first_rise_range_m']=[min(walk[0][2]-t[2] for t in toe),max(walk[0][2]-t[2] for t in toe)]
 save(s.home/'contacts_R172.json',result)
 m=side_axis(h.batch('Entry.Shelter','canopy',src='MAP24 DES'),side,c).offset(x=x,z=h.z)
 wall=side_axis(h.batch('Entry.Surround','trim'),side,c).offset(x=x,z=h.z)
 for k in [-1,1]:
  wall.box(k*(.5*ew+.028),k*(.5*ew+.205),0,.113,0,2.487,'band')
  wall.box(k*(.5*ew+.018),k*(.5*ew+.225),0,.135,0,.26,'cap')
  wall.box(k*(.5*ew+.018),k*(.5*ew+.225),0,.135,2.344,2.471,'sill')
  # canopy struts and hook
  u=k*(.5*ew+.118)
  m.tube((u,.113,1.984),(u,land*.82,2.482),.033,'iron')
  m.box(u-.057,u+.057,.113,.150,1.893,2.091,'iron')
 m.box(-hw-.23,hw+.23,.0,land+.12,2.487,2.596,'band')
 m.box(-hw-.253,hw+.253,land+.12,land+.178,2.464,2.635,'sill')
 for k in [-1,1]:m.box(k*(hw+.181),k*(hw+.25),0,land+.12,2.464,2.635,'sill')
 m.cube(0,.468,2.419,.405,.243,.068,'steel');m.cube(0,.468,2.401,.35,.197,.018,'lamp')
 m.box(-.26,.26,land+.178,land+.220,2.412,2.696,'enamel')
 numbers(m.offset(r=(-1,0)) if side in 'NW'else m,h.s.school,0,land+.22,2.554,.174)
 for k in [-1,1]:
  xx=k*(hw-.069)
  if ns>2:
   for y,hgt in [(.13,.955),(land-.085,.955),(reach-.12,.955-rise*(ns-1))]:
    a0=hgt-.955
    m.cube(xx,y,a0,.124,.124,.039,'steel')
    m.tube((xx,y,a0+.039),(xx,y,hgt),.024,'green')
   m.tube((xx,.103,.955),(xx,land-.085,.955),.034,'iron')
   m.tube((xx,land-.085,.955),(xx,reach-.12,.955-rise*(ns-1)),.034,'iron')
   m.tube((xx,.129,.48),(xx,land-.085,.48),.015,'green')
   m.tube((xx,land-.085,.48),(xx,reach-.12,.48-rise*(ns-1)),.015,'green')
 return walk+[m.at(0,-.01,0),m.at(0,-.55,0)]
def slab(h):
 w,d=h.w,h.d;x,X,y,n,p=h.a.CORE
 z=h.o;m=h.part('Plate','floor',walk='both',outer=True,src='R17 ORTHO')
 h.witness('Plate')
 k='roof'if h.stamp=='R'else'tile'
 def piece(a,b,c,f):m.box(a,b,c,f,-.16,.0,['plaster',k,'band','band','band','band'])
 if h.stamp=='L1':piece(-w,w,-d,d)
 else:
  piece(-w,x+.07,-d,d);piece(X-.07,w,-d,d)
  piece(x+.07,X-.07,-d,y+.07);piece(x+.07,X-.07,n,d)
 if h.stamp!='L1':
  ring(m,w+.038,d+.038,.038,-.14,-.038,'sill')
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
 steps=h.part('Flights','stair',outer=False,walk='both')
 way=[(west,n+.51,h.o)];bands=[]
 for j,(u,v,a,b,xx,k)in enumerate([(x,l,n,p,west,l-.046),(r,X,p,n,east,r+.046)]):
  sign=(-1,1)[j]
  def yy(t):return a+sign*t*D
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
    rr.tube((k,(d+e)*.5,z),(k,(d+e)*.5,z+.924),.019,'iron')
    rr.cube(k,(d+e)*.5,z,.075,.075,.033,'steel')
  # A riser apron closes the last exposed edge below the destination slab.
  steps.box(u,v,b,b+sign*.08,(j+1)*mid-R-.18,(j+1)*mid-.164,'band')
  # Posts and a continuous rising guard on both flights.
  for zh,rad,metal in [(.47,.013,'iron'),(.924,.032,'teak')]:
   rr.tube((k,yy(.5),j*mid+R+zh),(k,yy(flight-1.5),(j+1)*mid-R+zh),rad,metal)
  if j==0:
   way.extend([(west,p-.33,h.o+mid),(west,(p+lo)/2,h.o+mid),(east,(p+lo)/2,h.o+mid),(east,p-.33,h.o+mid)])
  else:way.extend([(east,n+.28,h.o+height),(east,n+.62,h.o+height)])
 rr.tube((l-.046,yy(.5),mid-R+.924),(r+.046,yy(.5),mid+R+.924),.032,'teak')
 level='L'+str(int(h.stamp[1:])+1)if h.o+height<h.Z-.01 else 'R'
 h.route('ascend.from.'+h.stamp,way,.265,level=level)
 h.manifest['stairs'].append(dict(source=h.stamp,level=level,flight_risers=flight,rise=R,depth=D,clear_span=min(l-x,X-r)-.078,mid_z=h.o+mid,points=[h.s.w(*q) for q in way]))

