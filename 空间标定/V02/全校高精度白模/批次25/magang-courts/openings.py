"""Single jamb, sash, sill and void constructors; each building supplies all bay extents."""
from craft import *
def axis(m,kind,c,fwd=1):
 return m.offset(0,c,n=(0,fwd))if kind=='X'else m.offset(c,0,r=(0,1),n=(fwd,0))
def side_axis(m,side,c):return axis(m,'X'if side in 'NS'else'Y',c,1 if side in 'NE'else -1)
def opening(x,width,bottom,height,kind='sash',leaf=2,detail=''):
 return (x,width,bottom,bottom+height,kind,leaf,detail)
def door(x,width=1.02,leaf=1,kind='flat',height=2.18,detail=''):return opening(x,width,0,height,kind,leaf,detail)
def pieces(m,lo,hi,t,h,holes,k,finish='plaster',z0=0):
 x=lo
 def part(a,b,z,Z):
  if b-a>.0005 and Z-z>.0005:m.box(a,b,-t*.5,t*.5,z,Z,[finish,k,finish,k,k,k])
 for u,w,d,D,*_ in sorted(holes):
  L=u-w/2;R=u+w/2
  if not (L>=x-.0002 and R<=hi+.0002 and z0<=d<D<=h+.0002):raise ValueError(('invalid opening',x,lo,hi,u,w,d,D,h))
  part(x,L,z0,h);part(L,R,z0,d);part(L,R,D,h);x=R
 part(x,hi,z0,h)
def window(m,w,z,H,t,kind,leaf,detail):
 a=w*.5;b=t*.5;fr='green' if 'g' in detail else'frame'
 m.box(-a-.086,a+.086,-b-.014,b+.145,z-.085,z+.016,'sill')
 m.box(-a-.08,a+.08,b+.092,b+.133,z-.111,z-.085,'cap')
 m.box(-a-.056,a+.056,b,b+.056,H,H+.09,'band')
 j=.055
 for x in [-a,a-j]:m.box(x,x+j,-.051,.051,z+.016,H,fr)
 for h in [z+.016,H-j]:m.box(-a+j,a-j,-.051,.051,h,h+j,fr)
 y=.030
 if kind in ['vent','acvent']:
  count=max(3,round((H-z-.12)/.097))
  for h in np.linspace(z+.097,H-.09,count):
   m.bands([[(-a+j,-y,h-.025),(a-j,-y,h-.025),(a-j,y,h+.027),(-a+j,y,h+.027)],[(-a+j,-y,h),(a-j,-y,h),(a-j,y,h+.052),(-a+j,y,h+.052)]],fr)
 else:
  head=H-j;low=z+j+.016
  if H-z>1.22 and 'o'not in detail:
   top=H-.36
   m.box(-a+j,a-j,-.044,.045,top-.027,top+.027,fr)
   m.box(-a+j,a-j,-.019,-.007,top+.027,head,'tint')
   if leaf>1:m.box(-.017,.017,-.005,.031,top+.027,head,fr)
   head=top-.027
  span=(w-2*j)/leaf
  for i in range(leaf):
   L=-a+j+i*span;R=L+span;y=-.021 if i%2 else .021
   for u in [L,R-.026]:m.box(u,u+.026,y-.018,y+.018,low,head,fr)
   for d in [low,head-.027]:m.box(L+.026,R-.026,y-.018,y+.018,d,d+.027,fr)
   m.box(L+.026,R-.026,y-.006,y+.006,low+.027,head-.027,'tint'if kind=='privacy'or i%3==2 else'glass')
   if 'm'in detail:m.box(L+.026,R-.026,y+.007,y+.018,(low+head)/2-.012,(low+head)/2+.012,fr)
   if i and H-z>1.12:m.box(L-.006,L+.035,y-.031,y-.017,low+.45,low+.584,'iron')
 if 'h'in detail:
  m.box(-a-.139,a+.139,b,b+.43,H+.114,H+.183,'band')
  m.box(-a-.146,a+.146,b+.416,b+.456,H+.09,H+.206,'sill')
  for q in [-a+.10,a-.10]:
   m.tube((q,b,H-.15),(q,b+.326,H+.114),.024,'iron')
 if 'b'in detail:
  for d in [z+.12,z+.90 if H-z>1.18 else H-.10]:
   m.box(-a-.053,a+.053,b+.012,b+.052,d,d+.032,'iron')
   for x in [-a-.033,a+.033]:m.box(x-.016,x+.016,b,b+.012,d,d+.032,'iron')
  for x in np.linspace(-a+.044,a-.044,max(5,round(w/.127))):
   m.tube((x,b+.059,z+.088),(x,b+.059,z+(.966 if H-z>1.18 else H-z-.064)),.012,'green',6)
def swing(m,w,H,t,kind,leaf=1,detail=''):
 a=w/2;b=t*.5
 front=kind=='main';f='iron'if front else'green' if kind in ['glassdoor','roofdoor']else'walnut'
 d=.057 if front else .045
 for x in [-a,a-d]:
  m.box(x,x+d,-b-.01,b+.01,.0,H,f)
  for v in [-1,1]:m.box(x-.013,x+d+.013,v*(b+.011),v*(b+.026),.0,H,'reveal'if front else'teak')
 m.box(-a+d,a-d,-b-.01,b+.01,H-d,H,f)
 # A real open leaf. The stiles are measured away from passage, fully swung into their room.
 twos=abs(leaf)==2
 lh=H-.056
 if kind in ('main','glassdoor','roofdoor'):
  lh=H-.31
  m.box(-a+d,a-d,-.045,.043,lh,lh+.056,f)
  m.box(-a+d,a-d,-.01,.004,lh+.056,H-d,'tint')
  m.box(-.021,.021,.004,.042,lh+.056,H-d,f)
 if detail=='glide':
  for sign in (-1,1):
   s=m.offset(r=(sign,0))
   for j in (0,1):
    xx=a-d-j*.046;L=(a-d)*.49;dx=(j-.5)*.046
    for u in [xx-L,xx-.039]:s.box(u,u+.039,dx-.019,dx+.019,.010,lh,'green')
    for z in [.010,.45,lh-.049]:s.box(xx-L+.039,xx-.039,dx-.018,dx+.018,z,z+.049,'green')
    for z,Z,k in [(.059,.45,'wool'),(.499,lh-.049,'glass')]:s.box(xx-L+.039,xx-.039,dx-.008,dx+.008,z,Z,k)
  m.box(-a+d,a-d,-.058,.058,0,.01,'steel')
  return
 for u in ((-1,1)if twos else (int(leaf),)):
  q=u*(a-d-.027);length=(w-d*2-.037)/(2 if twos else 1)
  leaf_path=m.offset(q,b+.015,0,r=(0,1),n=(-u,0))
  # Avoid the opposing jamb and the exterior weather strip.
  for h in [.15,lh-.29]:m.tube((q,b+.019,h),(q,b+.019,h+.144),.019,'steel')
  if kind in ('glassdoor','main'):
   for x in [.0,length-.068]:leaf_path.box(x,x+.068,-.024,.024,.018,lh,f)
   for h in [.018,.31,lh-.06]:
    leaf_path.box(.068,length-.068,-.024,.024,h,h+.06,f)
   leaf_path.box(.068,length-.068,-.017,.017,.078,.31,'green')
   leaf_path.box(.068,length-.068,-.008,.008,.37,lh-.06,'glass')
   if front:
    for x in np.linspace(.119,length-.119,4):leaf_path.tube((x,.016,.37),(x,.016,lh-.06),.008,'iron',6)
  else:
   leaf_path.box(0,length,-.021,.021,.018,lh,'teak' if kind=='flat'else f)
   for y in [-1,1]:
    for z,Z in [(.15,.68),(.8,lh-.125)]:leaf_path.box(.095,length-.094,y*.021,y*.029,z,Z,'oak'if kind=='flat'else'green')
  leaf_path.tube((length-.09,-.079,.97),(length-.09,.079,.97),.019,'bronze',8)
  for y in [-.079,.079]:leaf_path.tube((length-.20,y,.97),(length-.081,y,.97),.016,'bronze',8)
def facade(h,side,lo,hi,c,th,H,holes,material_name=None,cid=None,src='A21 B21 ORTHO',base=0,exterior=True):
 key=cid or side
 m=side_axis(h.part('Masonry.'+key,'wall',outer=exterior,src=src),side,c)
 k=material_name or ('brick' if side in 'NS'else 'brickX')
 pieces(m,lo,hi,th,H,holes,k,z0=base)
 for i,(x,w,bot,top,kind,leaf,detail)in enumerate(holes):
  isdoor=bot==0
  sub=f'{key}.{i+1:02d}'
  n=side_axis(h.part(('Door.'if isdoor else'Window.')+sub,'door'if isdoor else'window',outer=exterior,src=src),side,c).offset(x=x)
  if not isdoor:window(n,w,bot,top,th,kind,leaf,detail)
  else:
   if detail=='inside':n=n.offset(n=(0,-1))
   swing(n,w,top,th,kind,leaf,detail)
   h.manifest['portals'].append(dict(id=h.stamp+'.'+sub,kind=kind,side=side,xyz=h.s.w(*m.at(x,0,0)),raw=w,clear=(w*.51-.14 if detail=='glide' else w-(.216 if abs(leaf)==2 else .15)),level=h.stamp))
def partition(h,key,along,c,lo,hi,H,doors=(),side=1,t=.14,outer=False):
 s=axis(h.part('Wall.'+key,'wall',outer=outer),along,c,side)
 pieces(s,lo,hi,t,H,doors,'plaster')
 for j,(x,w,z,Z,k,leaf,det)in enumerate(doors):
  m=axis(h.part(f'Door.{key}.{j+1}','door',outer=outer),along,c,side).offset(x=x)
  swing(m,w,Z,t,k,leaf,det)
  h.manifest['portals'].append(dict(id=h.stamp+'.'+key+'.'+str(j+1),kind=k,side=along,xyz=h.s.w(*s.at(x,0,0)),raw=w,clear=w-.15,level=h.stamp))
def balcony(h,key,side,c,a,b,depth,k='bars',at=0):
 m=side_axis(h.part('Loggia.'+key,'balcony',walk='both',src='A21 ORTHO'),side,c).offset(z=at)
 m.box(a,b,0,depth,-.144,-.014,'band')
 m.box(a-.02,b+.02,depth-.037,depth+.025,-.172,-.023,'cap')
 m.box(a+.027,b-.027,.0,depth-.037,-.014,0,'tile')
 for x in [a+.06,b-.06]:
  m.box(x-.06,x+.06,.014,depth-.037,0,.154,'sill')
  m.box(x-.036,x+.036,.015,depth-.043,1.015,1.079,'green')
  for y in np.linspace(.068,depth-.087,max(4,round(depth/.116))):m.tube((x,y,.154),(x,y,1.015),.011,'iron',6)
  # Cantilever end corbels under the slab run up from the exposed wall.
  x+=.02 if x<(a+b)*.5 else -.02
  m.bands([[(x-.075,0,-.441),(x+.075,0,-.441),(x+.075,.132,-.441),(x-.075,.132,-.441)],[(x-.075,0,-.144),(x+.075,0,-.144),(x+.075,.72*depth,-.144),(x-.075,.72*depth,-.144)]],'band')
 y=depth-.062
 for x in [a+.054,(a+b)*.5,b-.054]:
  m.box(x-.053,x+.053,y-.061,y+.061,-.014,1.064,'band')
  m.cube(x,y,1.064,.132,.144,.038,'sill')
 for x,X in [(a+.107,(a+b)*.5-.053),((a+b)*.5+.053,b-.107)]:
  m.box(x,X,y-.06,y+.053,-.014,.15,'sill')
  m.box(x,X,y-.037,y+.036,1.015,1.084,'green')
  bh=.15
  if k in {'apron','breeze'}:
   bh=.54
   if k=='apron':m.box(x,X,y-.047,y+.045,.15,.54,'clay')
   else:
    for t in np.linspace(x+.06,X-.06,max(4,round((X-x)/.18))):m.box(t-.044,t+.044,y-.05,y+.05,.15,.50,'clay')
    m.box(x,X,y-.057,y+.057,.50,.54,'band')
  for t in np.linspace(x+.059,X-.059,max(5,round((X-x)/.118))):
   m.tube((t,y,bh),(t,y,1.015),.011,'iron',6)
  m.box(x,X,y+.009,y+.03,.82,.848,'green')
def condenser(h,idx,side,c,x,z,line=1):
 m=side_axis(h.part('OutdoorAC.'+idx,'equipment',src='A21 ORTHO'),side,c).offset(x=x,z=z)
 for u in [-.277,.277]:
  m.box(u-.022,u+.022,0,.415,-.044,0,'iron')
  m.box(u-.025,u+.025,0,.036,-.348,-.044,'iron')
  m.tube((u,.036,-.321),(u,.371,-.044),.018,'iron',6)
 m.soft(-.407,.407,.065,.398,0,.519,'ac',.022)
 m.tube((-.121,.398,.259),(-.121,.414,.259),.212,'shade',18)
 for r in [.063,.127,.191]:
  q=[(-.121+r*cos(i*pi/7),.421,.259+r*sin(i*pi/7))for i in range(14)]
  for a,b in zip(q,q[1:]+q[:1]):m.tube(a,b,.0052,'frame',5)
 for s in [-1,1]:m.tube((-.258,.426,.259+s*.138),(.017,.426,.259-s*.138),.007,'frame',5)
 for j in range(8):m.box(.157,.351,.398,.412,.098+j*.042,.11+j*.042,'steel')
 m.tube((.407,.13,.15),(.546,.116,.072),.024,'pipe')
 m.tube((.546,.116,.072),(.571,0,.052),.024,'pipe')
def leader(h,key,side,c,x,high,low):
 m=side_axis(h.batch('Drain.'+key,'pipe',src='ORTHO B21'),side,c).offset(x=x)
 m.tube((0,.092,low+.156),(0,.092,high),.057,'pipe',10)
 m.tube((0,.092,low+.156),(0,.273,low+.045),.059,'pipe',10)
 m.tube((0,.273,low+.045),(0,.273,low+.034),.048,'shade',10)
 m.box(-.113,.113,0,.191,high,high+.217,'cap')
 for z in np.arange(high-.40,low+.40,-2.93):
  m.box(-.085,.085,0,.08,z,z+.048,'iron')
  m.tube((0,.092,z),(0,.092,z+.05),.067,'steel',10)

def drying(h,key,side,c,u,depth,H=.0,col='blue'):
 # Retractable wall bracket with a single folded towel, avoiding the passage to the terrace.
 m=side_axis(h.part('Rack.'+key,'fixture',src='RES'),side,c).offset(x=u,z=H)
 for j in [-.264,.264]:
  m.box(j-.034,j+.034,0,.038,1.763,2.012,'steel')
  m.tube((j,.019,1.794),(j,depth*.787,1.991),.013,'iron')
  m.tube((j,.027,1.991),(j,depth*.796,1.991),.016,'steel')
 m.tube((-.289,depth*.777,1.991),(.289,depth*.777,1.991),.013,'steel')
 m.box(-.221,.211,depth*.777-.029,depth*.777-.013,1.589,2.015,col)
 m.box(-.221,.211,depth*.777+.013,depth*.777+.031,1.449,2.015,col)
 m.box(-.221,.211,depth*.777-.013,depth*.777+.013,1.997,2.015,col)
 for k in range(2):m.box(-.221,.211,depth*.777+.031,depth*.777+.035,1.497+k*.036,1.514+k*.036,'paper')

