"""Helpers for individual objects and witness stations. No default room or facade layouts."""
from roofing import *
from interiors import *
def place(h,room,kind,func,x,y,A=0,*args,eq=False,key=None,**kwargs):
 m=piece(h,room,key or kind,x,y,A,eq);func(m,*args,**kwargs)
 return m
class Draw:
 def __init__(self,h,index):
  self.h=h;self.i=index
 def f(self,room,kind,x,y,angle=0,equipment=False):
  return piece(self.h,room,kind,x,y,angle,equipment)
 def __call__(self,room,func,x,y,angle=0,*args,key=None,eq=None,**kw):
  if eq is None:eq=func in [fridge,sink,toilet,shower,wash,kitchen,tv,split,power,mailbox,ceiling]
  return place(self.h,room,func.__name__,func,x,y,angle,*args,key=key,eq=eq,**kw)
 def path(self,k,pts,margin=.22):self.h.route(k,[(x,y,self.h.o)for x,y in pts],margin)
 def light(self,k,H,x,y):self(k,ceiling,x,y,0,H)
 def curtain(self,r,x,y,width,angle=0,depth=.252,base=.158):self(r,curtain,x,y,angle,width,['linen','wool','mint','linen'][self.i],base,2.534,depth,key='curtain'+str(angle))
def begin_level(h,i):
 h.stamp=f'L{i+1}';h.o=h.levels[h.stamp];height=h.a.FLOORS[i]
 for rn,cn,t,bounds in h.a.ROOMS:h.room(rn,cn,t,bounds)
 h.room('H','楼梯与分户过厅','circulation')
 slab(h)
 return Draw(h,i),height-.16
def light_list(q,H,stations):
 for r,x,y in stations:q.light(r,H,x,y)
def entrance(h):
 a=h.a
 foundation(h);path=steps(h);x,X,y,n,p=a.CORE
 gate=(a.D-a.T+n)/2;c=a.ENTRY[0]
 path.extend([(c,gate,h.z),(x+.714,gate,h.z)])
 h.route('entry',path,.24,level='L1')
def to_roof(h):
 h.stamp='R';h.o=h.Z
def landing(q):
 h=q.h;a=h.a
 x,X,y,n,p=a.CORE;gate=(a.D-a.T+n)/2
 q.path('landing',[(x+.69,n+.51),(x+.69,gate),(X-.69,gate),(X-.69,n+.62)])
 stair(h,a.FLOORS[q.i])
def bracket(m,width=.176,depth=.527,drop=.19,k='band'):
 a=width/2
 m.bands([[(-a,0,-drop),(a,0,-drop),(a,.12,-drop),(-a,.12,-drop)],[(-a,0,0),(a,0,0),(a,depth,0),(-a,depth,0)]],k)
def conduit(h,key,side,c,x,high,low):
 m=side_axis(h.batch('Service.'+key,'pipe',src='B21 DES'),side,c)
 for u in [x-.037,x+.037]:
  m.tube((u,.086,low),(u,.086,high),.021,'green',8)
  m.tube((u,.086,low),(u,0,low-.032),.021,'green',8)
  m.tube((u,.086,high),(u,0,high+.032),.021,'green',8)
 for z in np.arange(low+.154,high,1.46):m.box(x-.079,x+.079,0,.109,z,z+.029,'steel')
def endpier(m,x,H,w=.327,depth=.077,col='red'):
 m.box(x-w/2,x+w/2,0,depth,0,H,col)
 m.box(x-w/2-.014,x+w/2+.014,depth,depth+.021,.015,.187,'cap')
 m.box(x-w/2-.014,x+w/2+.014,depth,depth+.021,H-.105,H-.025,'sill')
def mullion(m,x,h,v=.255):
 m.box(x-.052,x+.052,0,v,0,h,'band')
 m.box(x-.079,x+.079,0,v+.024,h-.16,h-.058,'sill')
def planter(h,idx,x,y):
 m=h.part('Balcony.Pot.'+idx,'fixture',src='RES')
 plant(m,x,y)
def kitrobe(m,w=.86):
 m.cube(0,.131,0,w,.262,.774,'oak')
 for j in range(4):
  m.cube(0,.278,.027+.181*j,w-.046,.033,.16,'birch')
  m.cube(0,.302,.098+.181*j,.124,.023,.033,'bronze')
 m.cube(0,.146,.774,w+.023,.332,.043,'teak')
 m.cube(.116,.16,.817,.208,.207,.034,'book2')
 m.cube(.122,.173,.851,.217,.215,.022,'paper')
def lost_books(m,w=.72):
 m.box(-w/2,w/2,0,.213,1.042,1.083,'oak')
 for x in [-.29,.29]:
  m.tube((x,0,.924),(x,.198,1.042),.018,'steel')
 for j,k in enumerate(('book','book2','linen','book3','green','mint')):m.cube(-.27+j*.078,.097,1.083,.073,.183,.242-.024*(j%3),k)
def foldtable(m,k='rose'):
 m.box(-.426,.426,0,.532,.708,.752,'birch')
 for x in [-.367,.367]:m.cube(x,.469,0,.044,.044,.708,'teak')
 m.cube(0,.054,.568,.802,.065,.14,'oak')
 m.spindle(.191,.176,[(.044,.752),(.047,.843),(.039,.843),(.033,.773)],'china')
 m.cube(-.141,.17,.752,.186,.235,.025,'book2')
 chair(m.oriented(0,.846,angle=180),k)
def reading(m,k='rose'):
 chair(m,k)
 q=m.offset(x=-.373,y=-.06)
 q.tube((0,0,0),(0,0,.062),.118,'iron',12)
 q.tube((0,0,.062),(0,0,1.47),.018,'bronze')
 q.spindle(0,0,[(.185,1.34),(.106,1.579)],'lamp',12)
def switch(m,z=1.308):
 m.cube(0,.008,z,.092,.017,.095,'frame')
 m.cube(0,.019,z+.018,.053,.012,.058,'tile')
def skirting(m,w,H,k='oak'):
 m.box(-w*.5,w*.5,0,.017,0,.087,k)
 m.box(-w*.5,w*.5,0,.036,H-.079,H,'band')
 m.box(-w*.5,w*.5,.036,.077,H-.042,H,'frame')
def towel(m,w=.53):
 for x in [-w/2,w/2]:m.tube((x,0,1.33),(x,.105,1.33),.018,'steel')
 m.tube((-w/2,.105,1.33),(w/2,.105,1.33),.016,'steel')
 m.roundbox(-w*.366,w*.304,.082,.143,.787,1.353,'linen',.021,2)
def radiator_tile(m,w=1.04,h=1.105):
 # Shallow real joints at the basin wainscot.
 m.box(-w/2,w/2,0,.008,0,h,'wet')
 for z in np.arange(.24,h,.24):m.box(-w/2,w/2,.008,.012,z,z+.004,'frame')
 for x in np.arange(-w/2+.24,w/2,.24):m.box(x,x+.004,.008,.011,0,h,'frame')
def shade_screen(m,w,H):
 for x in [-w*.5,w*.5]:m.box(x-.03,x+.03,0,.044,0,H,'green')
 for z in np.arange(.05,H-.035,.132):m.box(-w*.5,w*.5,.038,.107,z,z+.043,'frame')

def laundry(m,shade='ac'):
 m.cube(0,.306,.0,.536,.535,.043,'iron')
 m.roundbox(-.294,.294,.044,.612,.043,.867,shade,.024,2)
 m.box(-.266,.266,.612,.634,.707,.846,'frame')
 m.box(-.23,-.058,.634,.644,.748,.805,'green')
 m.tube((.18,.631,.776),(.18,.648,.776),.044,'steel',12)
 for r,y,Y,k in [(.227,.61,.648,'iron'),(.195,.648,.658,'steel'),(.172,.658,.667,'glass')]:m.tube((0,y,.403),(0,Y,.403),r,k,20)
 m.tube((.201,.082,.587),(.277,.068,.951),.017,'pipe')
 m.tube((.277,.068,.951),(.277,0,.951),.023,'steel')
 m.tube((.277,0,.951),(.277,.0,1.013),.019,'green')
 m.tube((-.164,.258,.867),(-.164,.258,1.074),.062,'mint',10)
 m.tube((-.164,.258,1.074),(-.164,.258,1.124),.041,'frame')
def ledge(m,w=.955,top=.98):
 m.cube(0,.224,top,w,.449,.042,'sill')
 for x in [-w*.39,w*.39]:bracket(m.offset(x=x,z=top),.083,.393,.331,'cap')
def canopy_post(m,span,depth,ad=.00):
 for x in [-span,span]:
  q=m.offset(x=x,y=depth)
  q.cube(0,0,0,.224,.215,.163,'cap')
  q.cube(0,0,.163,.195,.187,.055,'band')
  q.cube(0,0,.218,.159,.153,2.083+ad,'red')
  q.cube(0,0,2.301+ad,.187,.18,.115,'band')
  q.cube(0,0,2.416+ad,.233,.23,.071,'cap')
  for j in range(9):q.cube(0,0,.29+j*.224,.164,.159,.017,'clay')

