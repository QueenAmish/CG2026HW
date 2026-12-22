"""Blender 5.2 -b -t 2 --disable-autoexec -P 本文件，自 V01 实面直接放样。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-neighbours'))
from parts import *
def fronts(h,i,H):
 # CAD 56574 has a central projection at both long elevations and short end rooms.
 facade(h,'N',-6.72,6.72,4.5305,.243,H,[
   opening(-5.773,.924,1.341,.974,'sash',2,'m'),
   opening(-3.904,.891,1.467,.823,'privacy',2),opening(-2.211,.728,1.118,1.178,'sash',1,'g'),
   opening(-.036,1.361,.89,1.387,'sash',3,'mg')if i else door(-.036,1.526,2,'main',2.389),
   opening(2.278,.786,1.063,1.211,'sash',1,'m'),opening(3.884,.995,1.446,.832,'privacy',2),
   opening(5.633,1.072,1.331,.983,'sash',2,'h'if i==3 else'g')])
 facade(h,'S',-6.72,6.72,-4.5925,.243,H,[
   opening(-5.572,1.364,.927,1.408,'sash',2,'hmg'if i else'b'),
   opening(-2.436,3.051,.68,1.743,'sash',5,'g'if i==2 else'm'),
   opening(2.355,2.973,.68,1.743,'sash',5,'g'if i==1 else'm'),
   opening(5.471,1.588,.904,1.466,'sash',2,'hg'if i==3 else'bg')])
 # Both returns retain the 3.3 m shoulder; no body extends over the rear service opening.
 for side,sgn in [('E',1),('W',-1)]:
  lo,hi=sorted([6.477*sgn,10.061*sgn])
  facade(h,'N',lo,hi,3.0965,.243,H,[opening(8.24*sgn,1.518,.982,1.296,'sash',3,'gm'if i else'bg')],cid=side+'.North')
  facade(h,'S',lo,hi,-3.0965,.243,H,[opening(8.285*sgn,1.677,.95,1.375,'sash',3,('b','m','g','h')[(i+int(sgn>0))%4])],cid=side+'.South')
  windows=[opening(-1.577,.849,1.104,1.167,'sash',2,'mg'),opening(1.369,1.293,1.075,1.248,'sash',2,'g')]
  facade(h,side,-2.975,2.975,sgn*9.9395,.243,H,windows)
  facade(h,side,3.218,4.409,sgn*6.5985,.243,H,[opening(3.893,.549,1.546,.603,'vent')],cid=side+'.Vent')
  facade(h,side,-4.471,-3.218,sgn*6.5985,.243,H,[],cid=side+'.Panel')
 k=side_axis(h.part('South.Sunshade','trim',src='A21 ORTHO'),'S',-4.714)
 for x in [-2.436,2.355]:
  k.box(x-1.788,x+1.788,0,.401,2.537,2.619,'band')
  k.box(x-1.819,x+1.819,.377,.453,2.519,2.639,'cap')
  for u in [-1,1]:bracket(k.offset(x=x+1.673*u,z=2.537),.091,.346,.197)
  # Window safety rail returns onto the sill and side plates.
  for u in [-1,1]:k.box(x+1.642*u-.027,x+1.642*u+.027,0,.26,.803,.946,'iron')
  k.box(x-1.661,x+1.661,.211,.268,.891,.946,'green')
  k.box(x-1.672,x+1.672,.182,.284,.573,.629,'frame')
  for u in [-1,1]:k.box(x+1.634*u-.027,x+1.634*u+.027,0,.244,.565,.639,'iron')
  for xx in np.linspace(x-1.616,x+1.616,24):
   k.stanchion(xx,.232,.617,.014,.017,.287,'green')
   for z in [.628,.877]:k.cube(xx,.232,z,.022,.024,.016,'iron')
 m=side_axis(h.part('Stair.Bands','trim',src='A21 CAD'),'N',4.652)
 for u in [-1.339,1.251]:endpier(m,u,H,.231,.094,'red')
 if i==0:
  mailbox(m.offset(-3.973,0,.298))
  m.box(-1.408,1.308,0,1.486,2.478,2.608,'band')
  m.box(-1.435,1.336,1.484,1.541,2.438,2.632,'sill')
  for v in [-1.107,1.03]:
   m.tube((v,.019,1.899),(v,1.171,2.492),.047,'green')
   m.box(v-.071,v+.071,0,.112,1.838,1.931,'iron')
  numbers_here(m)
  q=h.part('Threshold','floor',walk='both',src='CAD DES')
  q.box(-.789,.717,4.427,4.691,-.026,.004,'sill')
 else:
  for v in [2.417,.627]:m.box(-.98,.927,0,.103,v,v+.066,'sill')
  for x in np.arange(-.629,.691,.147):
   fab.tube(m,[(x,.105,.891),(x,.105,1.109)],.011,'green',n=12,name='guard-post')
   for z in [.905,1.083]:m.tube((x,.105,z),(x,.105,z+.015),.016,'iron',12)
  m.box(-.869,.789,0,.129,1.096,1.146,'iron')
 for face,c,along in [('W',-10.061,2.291),('E',10.061,-2.499)]:
  if not(i==1 and face=='W'):condenser(h,face+'.end',face,c,along,.311)
 if i in [0,2]:condenser(h,'W.Living','S',-4.714,-5.553,.216)
 if i in [1,2,3]:condenser(h,'E.Living','S',-4.714,5.513,.247)
def numbers_here(m):
 # A candidate enamel marker. North viewing direction reverses the sign's local horizontal axis.
 q=m.offset(-.036,1.543,2.531,(-1,0));q.box(-.294,.294,-.004,.026,-.157,.157,'enamel')
 for j,digit in enumerate(['abcdg','abdeg','abcdefg']):
  x=(j-1)*.14
  for k,x1,y1,x2,y2 in [('a',-.037,.09,.037,.102),('b',.037,.008,.052,.092),('c',.037,-.09,.052,-.008),('d',-.037,-.103,.037,-.09),('e',-.052,-.09,-.037,-.008),('f',-.052,.008,-.037,.09),('g',-.037,-.006,.037,.006)]:
   if k in digit:q.box(x+x1,x+x2,.026,.037,y1,y2,'letter')
def inside(h,H):
 partition(h,'StairLeft','Y',-1.52,-.255,4.409,H,[door(3.747,1.03,1)],-1)
 partition(h,'StairRight','Y',1.448,-.255,4.409,H,[door(3.747,1.019,1)],1)
 partition(h,'StairBack','X',-.325,-1.59,1.518,H)
 partition(h,'LeftWet','X',-.271,-6.477,-2.987,H,[door(-5.58,.939,1),door(-3.955,.933,1)],1)
 partition(h,'LeftHall','Y',-3.057,-.201,4.409,H)
 partition(h,'LeftKitchen','Y',-4.81,-.201,4.409,H)
 partition(h,'RightWet','X',-.217,3.026,6.477,H,[door(3.891,.942,-1),door(5.621,.946,-1)],1)
 partition(h,'RightHall','Y',3.096,-.147,4.409,H)
 partition(h,'RightKitchen','Y',4.766,-.147,4.409,H)
 partition(h,'Living.W','X',-1.554,-6.477,-.07,H,[door(-1.068,1.024,1)],-1)
 partition(h,'Living.E','X',-1.524,.07,6.477,H,[door(.989,1.062,-1)],-1)
 partition(h,'Divider','Y',0,-4.471,-.395,H)
 partition(h,'End.W','Y',-6.547,-2.975,2.975,H,[door(-.914,.989,-1)],-1)
 partition(h,'End.E','Y',6.547,-2.975,2.975,H,[door(-.897,.988,-1)],1)
def decorate(q,i,H):
 light_list(q,H,[('WB',-8.179,1.01),('EB',8.078,.971),('WK',-5.667,2.16),('EK',5.677,2.181),('WT',-3.952,2.056),('ET',3.881,2.144),('WL',-3.245,-3.041),('EL',3.323,-3.024)])
 q('WK',kitchen,-6.477,3.506,-90,2.153)
 q('WK',fridge,-5.24,4.295,180)
 q('WK',power,-4.88,2.669,90,1.034)
 q('EK',kitchen,6.477,1.088,90,2.206);q('EK',fridge,5.232,4.344,180)
 q('EK',power,4.836,2.04,-90,.949)
 q('WT',wash,-4.74,1.377,-90);q('WT',toilet,-3.127,2.416,90)
 q('WT',shower,-4.74,3.813,-90);q('WT',towel,-4.74,2.366,-90)
 q('WT',laundry,-3.467,4.409,180,eq=True)
 q('ET',wash,4.696,1.389,90);q('ET',toilet,3.166,2.426,-90)
 q('ET',shower,4.696,3.844,90);q('ET',towel,4.696,2.163,90)
 q('ET',laundry,3.493,4.409,180,eq=True)
 q('WB',bed,-8.297,2.952,180,1.464,['mint','linen','rose','wool'][i],1)
 q('WB',wardrobe,-9.103,-2.959,0,1.23,'teak')
 q('WB',kitrobe,-7.422,-2.933,0,1.175)
 q('WB',split,-6.617,1.946,90,2.191);q('WB',power,-6.617,1.238,90,.419)
 q.curtain('WB',-8.24,2.975,1.518,180,.279,1.072)
 q('EB',bed,8.112,2.953,180,1.49,['linen','wool','olive','mint'][i],-1)
 q('EB',wardrobe,7.482,-2.949,0,1.459)
 q('EB',reading,9.032,-2.253,34,'mint')
 q('EB',split,6.617,1.831,-90,2.061)
 q.curtain('EB',8.24,2.975,1.518,180,.24,1.056)
 q('WL',couch,-2.713,-4.283,0,['olive','mint','blue','rose'][i],1.999)
 q('WL',tv,-2.772,-1.647,180,1.329);q('WL',dining,-5.303,-3.124,90,2)
 q('WL',power,-1.992,-1.624,180,.341)
 q('WL',art,-6.477,-3.738,-90)
 q('WL',wall_shelf,-4.795,-1.624,180,1.196,1.342)
 q.curtain('WL',-2.436,-4.471,3.051,0,.235,.996)
 q('EL',couch,2.508,-4.279,0,['rose','olive','wool','mint'][i],1.84)
 q('EL',tv,2.541,-1.617,180,1.253)
 q('EL',foldtable,6.444,-2.957,90,'wool')
 q('EL',wall_shelf,6.477,-2.516,90,.782,1.269)
 q('EL',kitrobe,4.231,-1.636,180,1.527)
 q('EL',power,3.418,-1.594,180,.35)
 q.curtain('EL',2.355,-4.471,2.973,0,.231,.898)
def foot(q):
 w=[(-.036,3.747),(-2.319,3.747),(-2.319,-.917)]
 e=[(-.036,3.747),(2.275,3.747),(2.275,-.89)]
 for r,x,y in [('WT',-3.955,.811),('WK',-5.58,.791),('WL',-1.068,-2.815)]:q.path(r,w+[(x,-.917),(x,y)])
 for r,x,y in [('ET',3.891,.849),('EK',5.621,.82),('EL',.989,-2.761)]:q.path(r,e+[(x,-.89),(x,y)])
 q.path('WB',w+[(-7.914,-.914),(-8.069,.242)])
 q.path('EB',e+[(7.989,-.897),(8.11,.227)])
 q.path('landing',[(-.798,3.605),(-.036,3.747),(.726,3.715)])
 if q.i==0:q.path('inside',[(-.036,3.803),(-.036,3.747)])
def top(h):
 pos(h,'R');h.room('Access','屋面检修','circulation')
 m=h.part('RoofPlate','floor',walk='both',src='CAD A21');h.witness('RoofPlate')
 for row in h.surfaces['slabs']['R']['tris']:quad(m,row,-.16,0,'roof')
 m=h.part('Stepped.Parapet','roof',src='CAD A21')
 for a,b in zip(h.a.body,h.a.body[1:]+h.a.body[:1]):
  m.bar(*a,*b,-.17,.196,.204,'band');m.bar(*a,*b,.026,.721,.126,'pebble');m.bar(*a,*b,.747,.076,.189,'sill')
 for x,y in h.a.body:
  m.cube(x,y,-.17,.203,.203,.196,'band');m.cube(x,y,.026,.125,.125,.721,'pebble');m.cube(x,y,.747,.188,.188,.076,'sill')
 facade(h,'S',-1.59,1.518,-.325,.14,2.443,[opening(-.036,1.207,1.131,.916,'sash',2,'g')],cid='R.End')
 facade(h,'N',-1.59,1.518,4.211,.14,2.443,[opening(-.036,1.138,1.087,.672,'vent',1)],cid='R.Front')
 facade(h,'E',-.255,4.141,1.448,.14,2.443,[opening(1.784,1.375,1.206,.863,'sash',2,'g')],cid='R.E')
 facade(h,'W',-.255,4.141,-1.52,.14,2.443,[door(3.617,.963,1,'roofdoor',2.328)],cid='R.W')
 m.box(-1.777,1.692,-.562,4.46,2.443,2.591,'band')
 m.box(-1.755,1.669,-.54,4.437,2.591,2.633,'roof')
 for x,y in [(5.023,3.76),(-4.71,3.89),(-6.324,-3.772),(8.832,2.571)]:
  m.tube((x,y,0),(x,y,.641),.066,'pipe');m.tube((x,y,.64),(x,y,.733),.097,'steel',8,.045)
 h.route('roof.top',[(.726,3.715,h.o),(-2.91,3.617,h.o),(-2.961,1.251,h.o)],.189)
def build():
 h=new(112);mount(h);base(h,h.a.body,17.346,h.z)
 for i,levelid in enumerate(('L1','L2','L3','L4')):
  H=h.a.FLOORS[i]-.16
  q=level(h,levelid);fronts(h,i,H);inside(h,H);decorate(q,i,H);foot(q)
  seat_core(h,0,9)
 h.stamp='Site';h.o=0.
 for nm,y,sign,x in [('NorthW',4.652,1,-6.501),('NorthE',4.652,1,6.474),('SouthW',-4.714,-1,-6.49),('SouthE',-4.714,-1,6.442)]:
  leader(h,nm,'N'if sign==1 else'S',y,x,h.Z-.458,h.s.z(x,y))
 top(h);h.flush()
if __name__=='__main__':build()

