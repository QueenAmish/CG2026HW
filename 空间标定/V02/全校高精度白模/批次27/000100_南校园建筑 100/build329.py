"""Blender 5.2 -b -t 2 --disable-autoexec -P 本文件，自 V01 实面直接放样。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-neighbours'))
from parts import *
def entrance_and_terrace(h):
 # Corner-to-corner balustrade below the left-hand pair of classical windows.
 s=h.s;z=h.z
 m=h.batch('Raised.Terrace','balcony',walk='both',src='ALBUM')
 outline=[(1.143,5.36),(6.687,5.36),(6.687,4.416),(9.126,4.416),(9.126,7.182),(1.143,7.182)]
 quad(m,outline,z-.214,z-.024,'stone')
 quad(m,outline,z-.024,z,'tile')
 w=h.batch('Terrace.Airwell','wall',src='ALBUM R17')
 # Base vents are true openings with a second set of windows behind; the sloped ground stays in place.
 low=12.719
 m1=side_axis(w.offset(z=low),'N',7.049)
 vents=[opening(u,.869,1.694,1.114,'vent')for u in [2.572,5.016]]
 pieces(m1,1.143,9.126,.266,z-low-.214,vents,'plinth','plinth')
 for u,width,b,Z,*r in vents:
  m1.box(u-.565,u+.565,-.141,.221,b-.088,b,'stone')
  m1.box(u-.536,u+.536,.132,.194,Z,Z+.084,'cap')
  for v in np.linspace(u-.399,u+.399,8):m1.tube((v,.0,b),(v,.0,Z),.016,'iron',7)
 w.box(8.866,9.126,4.416,6.916,low,z-.214,'plinth')
 w.box(1.143,1.391,5.36,6.916,low,z-.214,'plinth')
 for x in [1.318,3.907,6.384,8.933]:
  w.box(x-.103,x+.103,7.182,7.269,s.z(x,7.212)-.12,z-.214,'stone')
 # Broad masonry cap between squat end standards. The narrow slots are empty to daylight.
 v=h.batch('Terrace.Balusters','rail',src='ALBUM').offset(z=z)
 for a,b in [(1.148,3.945),(3.945,6.417),(6.417,9.124)]:
  v.box(a,b,6.977,7.20,0,.137,'sill')
  v.box(a-.008,b+.008,6.95,7.224,.801,.919,'band')
  v.box(a,b,6.984,7.195,.756,.801,'cap')
  for c in np.linspace(a+.243,b-.243,9):
   v.stanchion(c,7.086,.126,.105,.149,.641,'stone')
   for h0 in [.132,.683]:v.cube(c,7.086,h0,.156,.157,.077,'band')
 for x in [1.26,3.945,6.417,8.996]:
  v.cube(x,7.082,0,.251,.262,.971,'stone')
  v.cube(x,7.082,.971,.309,.296,.064,'sill')
 v.box(8.914,9.103,4.416,6.955,0,.131,'sill')
 v.box(8.892,9.122,4.416,6.956,.791,.89,'cap')
 for y in np.linspace(4.557,6.842,10):
  v.stanchion(9.011,y,.116,.167,.098,.689,'band')
  for h0 in [.128,.733]:v.cube(9.011,y,h0,.185,.119,.06,'stone')
 # Pair of porch piers, raised seat, beam, open verge and tiled front gable, from the same photograph.
 k=h.batch('Penn.GablePorch','canopy',src='ALBUM ORTHO').offset(z=z)
 mid=-.611
 for x in [-1.912,.692]:
  k.cube(x,7.336,.0,.345,.326,.187,'stone')
  k.cube(x,7.336,.187,.279,.294,2.541,'brick')
  k.cube(x,7.336,2.728,.313,.334,.097,'cap')
  k.cube(x,7.336,2.825,.379,.365,.107,'band')
  k.cube(x,6.543,2.932,.194,2.366,.143,'teak')
  k.tube((x,7.283,2.413),(x,6.804,2.935),.049,'walnut')
  k.tube((x,7.387,2.439),(x,7.682,2.915),.041,'teak')
 k.box(mid-1.584,mid+1.584,7.562,7.711,2.906,3.055,'teak')
 for sign in [-1,1]:
  x=mid+sign*1.743
  rolled(k,(x,5.36,3.018),(x,7.897,3.018),(mid,5.36,3.861),(mid,7.897,3.861),col='glaze')
  k.tube((mid,7.908,3.85),(x,7.908,2.998),.052,'teak',8)
 prism(k,[(mid-1.35,3.05),(mid+1.35,3.05),(mid,3.703)],7.564,7.689,'walnut')
 k.tube((mid,5.351,3.892),(mid,7.962,3.892),.088,'patina',10)
 # The small separate hood shelters the gallery door in the east return.
 rolled(k,(6.901,5.478,2.647),(9.584,5.478,2.647),(6.901,4.416,3.161),(9.584,4.416,3.161),col='glaze')
 for x in (7.408,8.838):
  k.tube((x,4.418,2.217),(x,5.286,2.668),.043,'teak')
def walls(h,k,H):
 t=.318
 if k=='B1':
  north=[arch(x,.875,2.069,2.556,.0,2)for x in [-5.234,-2.935,2.834,5.044]]
  south=[arch(x,.897,2.181,2.61,.0,2)for x in [1.874,4.822]]
  west=[];east=[arch(y,1.136,1.364,2.369,.184,2)for y in [-2.496,.0,2.58]]
  wn=[];en=[arch(7.653,.995,1.411,2.344,.11,2)]
  ws=[];es=[arch(8.017,1.2,1.66,2.388,.13,2)]
 elif k=='L1':
  north=[arch(-5.318,1.007,.971,2.754,.157,2),arch(-2.875,.741,1.012,2.72,.13,1),
   door(-.611,1.672,2,'main',2.842),arch(2.084,.651,.973,2.79,.097,1),
   arch(3.404,1.476,.918,2.963,.304,3),arch(4.724,.654,.947,2.791,.096,1)]
  south=[arch(x,b,.962,2.766,.212,3 if b>1.38 else 2)for x,b in [(-5.091,1.762),(-2.936,1.128),(-.166,1.173),(2.733,1.339),(4.934,1.742)]]
  west=[arch(y,1.50,.986,2.771,.213,3)for y in [-2.353,2.378]]
  east=[arch(1.097,1.296,1.0,2.827,.228,2)]
  wn=[arch(-8.169,1.19,.91,2.765,.168,2)];en=[door(8.053,1.163,1,'roofdoor',2.559,'inside')]
  ws=[arch(-8.13,1.411,.927,2.725,.16,3)];es=[arch(8.19,1.441,.918,2.768,.161,3)]
 else:
  north=[arch(x,w,.868,2.741,a,b)for x,w,a,b in [(-5.761,.81,.157,2),(-4.524,.81,.157,2),(-1.953,.812,.103,2),(.624,.819,.138,2),(2.084,.651,.097,1),(3.404,1.476,.292,3),(4.724,.654,.096,1)]]
  south=[arch(x,w,.893,2.724,.146,3 if w>1.303 else 2)for x,w in [(-5.103,1.616),(-2.872,1.133),(-.281,1.005),(2.728,1.176),(5.028,1.521)]]
  west=[arch(y,1.392,.985,2.637,.265,3)for y in [-2.481,2.498]]
  east=[arch(1.097,1.296,.873,2.807,.335,2)]
  wn=[arch(-8.234,1.288,.886,2.657,.139,3)];en=[arch(8.133,1.348,.865,2.692,.123,3)]
  ws=[arch(-8.082,1.454,.964,2.691,.14,2)];es=[arch(8.114,1.656,.952,2.699,.141,3)]
 for id,side,plane,L,R,ops in [('Front','N',5.201,-6.687,6.687,north),('Garden','S',-5.201,-6.687,6.687,south),
  ('West','W',-9.527,-4.098,4.098,west),('East','E',9.527,-4.098,4.098,east),
  ('NW','N',4.257,-9.686,-6.369,wn),('NE','N',4.257,6.369,9.686,en),('SW','S',-4.257,-9.686,-6.369,ws),('SE','S',-4.257,6.369,9.686,es)]:
  elevation(h,id,side,plane,L,R,H,ops,t,'plinth'if k=='B1'else None)
 m=h.part('Cheeks','wall',src='ALBUM')
 for sign in [-1,1]:
  for j in [-1,1]:m.box(sign*6.369,sign*6.687,j*4.416,j*5.042,0,H,'brickX')
 # Vertical reveals at the stair window and masonry strips separating the historic north window group.
 if k!='B1':
  m=side_axis(h.part('North.Medallions','trim',src=h.source),'N',5.36)
  for x in [-6.48,-3.72,1.303,5.786]:
   m.cube(x,.028,0,.17,.056,H-.187,'red')
   for j in range(32):m.cube(x,.062,.196+.086*j,.171 if j%2 else .214,.016,.061,'clay' if j%4 else'red')
  for x in [-3.501,5.635]:
   m.cube(x,.074,1.739,.181,.089,.353,'stone')
   m.tube((x,.118,1.91),(x,.135,1.91),.064,'green',8)
def layout_hall(h,q,k,H):
 # One long transverse hall and a north vestibule. The main stairs return against the rear wall.
 partition(h,'SouthCross','X',-.963- .068,-9.368,-1.732,H,[door(-3.224,1.052,-1)],-1)
 partition(h,'SouthReturn','X',-1.031,1.501,9.368,H,[door(3.336,1.033,-1)],-1)
 for x in [-1.662,1.431]:partition(h,'Stair'+str(x),'Y',x,-5.042,-.961,H)
 # L2 landing jambs stand in the solids between the high paired lights
 # and the flanking banks. They do not terminate in the window reveals.
 left,right=(-1.339,1.294) if k=='L2' else (-1.909,.786)
 partition(h,'NorthWest','X',.823,-9.368,left+.07,H,[door(-3.636,1.075,-1)],1)
 partition(h,'NorthEast','X',.823,right-.07,9.368,H,[door(3.271,1.068,1)],1)
 partition(h,'LeftEntry','Y',left,.893,5.042,H)
 partition(h,'RightEntry','Y',right,.893,5.042,H)
 if k!='L1':
  partition(h,'Washroom','Y',7.213,.893,4.098,H,[door(2.341,.974,-1)],1)
  q.path('Bath',[(3.271,2.046),(3.271,2.341),(8.348,2.341),(8.348,2.853)])
 for id,x,y in [('W',-3.224,-2.308),('E',3.336,-2.308),('NW',-3.636,1.941),('NE',3.271,2.046)]:
  q.path(id,[(-.611,.011),(x,.011),(x,y)])
 q.path('stair',[(-.90875,-.453),(-.611,.011),(.67775,-.343)])
 if k=='L1':
  q.path('entry.hall',[(-.611,4.511),(-.611,.011)])
  q.path('loggia',[(3.271,2.046),(3.271,2.336),(4.577,2.336),(7.83,2.126),(8.053,2.812),(8.053,5.712),(8.053,5.882),(1.677,5.882),(1.22,6.677),(-.611,6.743)])
 if k!='L2':seat_core(h,0,9 if k=='B1'else 10)
def range_sink(m):
 # Historical residential use, inferred iron range and timber sink base.
 # The shelf, legs, waste, drainboard and wall return can be read independently.
 for u in (.102,1.298):
  for v in (.085,.612):m.cube(u,v,0,.067,.065,.808,'teak')
 m.box(.076,1.326,.055,.642,.172,.202,'oak')
 for x,X in [(.024,.348),(.918,1.387)]:m.box(x,X,0,.674,.808,.865,'stone')
 for y,Y in [(0,.135),(.506,.674)]:m.box(.348,.918,y,Y,.808,.865,'stone')
 sink(m.offset(.633,0,.005))
 for x in np.linspace(.975,1.319,7):m.cube(x,.32,.865,.018,.419,.008,'sill')
 m.box(.027,1.386,.0,.047,.865,1.224,'tile')
 m.box(.03,1.393,0,.241,1.631,1.675,'teak')
 for u in (.107,1.313):
  m.tube((u,.022,1.452),(u,.196,1.643),.018,'iron')
  m.tube((u,.0,1.452),(u,.031,1.452),.033,'iron')
 for j in range(5):
  m.spindle(.187+j*.211,.119,[(.081,1.675),(.086,1.714),(.070,1.834),(.042,1.857)],'china',14)
  m.spindle(.187+j*.211,.119,[(.056,1.857),(.047,1.87),(.024,1.878)],'teak',10)
 for z in (.212,.244,.276):m.spindle(.968,.376,[(.104,z),(.144,z+.025),(.125,z+.031)],'china',14)
 for x in (1.653,2.529):
  for y in (.146,.651):
   m.cube(x,y,0,.092,.093,.189,'iron')
   m.cube(x,y,0,.125,.125,.041,'steel')
 m.soft(1.527,2.659,.08,.714,.189,.806,'iron')
 m.soft(1.485,2.712,.043,.771,.806,.857,'steel')
 for x in (1.83,2.365):
  for r,z in [(.205,.857),(.153,.871),(.082,.886)]:
   m.tube((x,.422,z),(x,.422,z+.016),r,'iron' if r!=.153 else 'steel',20)
 for z,Z in [(.241,.367),(.416,.727)]:
  m.box(1.647,2.543,.714,.752,z,Z,'steel')
  m.box(1.677,2.513,.752,.769,z+.025,Z-.025,'shade')
  for x in (1.956,2.24):m.tube((x,.765,Z-.066),(x,.791,Z-.066),.026,'bronze',16)
  fab.tube(m,[(1.956,.781,Z-.066),(1.956,.829,Z-.066),(2.24,.829,Z-.066),(2.24,.781,Z-.066)],.014,'teak',bend=.021,n=16,name='cast-handle')
 for z in (.958,1.523,2.075):m.tube((2.577,.154,z),(2.577,.154,z+.057),.101,'steel',14)
 fab.tube(m,[(2.577,.154,.841),(2.577,.154,2.318),(2.577,.018,2.318)],.088,'iron',bend=.104,n=24,name='stove-mitre',mitre=True)
 m.tube((2.577,.032,2.318),(2.577,0,2.318),.139,'steel',16)
 m.spindle(1.83,.422,[(.130,.901),(.174,.951),(.17,1.068),(.125,1.131),(.123,1.146)],'bronze',20)
 m.tube((1.83,.422,1.146),(1.83,.422,1.193),.029,'teak')
 m.tube((1.696,.422,1.013),(1.561,.422,1.149),.048,'bronze',10,.022)
 handle=[(1.83,.422+.164*math.cos(a),1.059+.218*math.sin(a))for a in np.linspace(0,math.pi,13)]
 fab.tube(m,handle,.014,'teak',bend=.045,n=12,name='kettle')
def washboard(m):
 legs(m.offset(y=.492),.609,.512,0,.55,.069,'teak')
 m.soft(-.399,.399,.106,.881,.55,.601,'teak')
 m.spindle(0,.484,[(.263,.601),(.31,.846),(.286,.846),(.244,.62)],'oak',24)
 for r,h in [(.277,.662),(.306,.812)]:m.loop(0,.484,h,r,.018,'iron',24)
 for x in [-.133,.133]:m.tube((x,.561,.625),(x,.284,1.221),.024,'teak',24)
 for t in np.linspace(.2,.94,16):
  y=.561-.277*t;z=.625+.596*t
  fab.tube(m,[(-.133,y,z),(.133,y,z)],.0125,'steel',n=12,name='washboard-bar',sockets=(((0,-.277,.596),.024),((0,-.277,.596),.024)))
def furnishings(h,q,k,H):
 for r,x,y in [('NW',-4.987,3.127),('NE',4.152,3.029),('W',-4.113,-2.867),('E',4.688,-3.044)]:lamp(h,r,x,y,H)
 if k=='B1':
  q('NW',range_sink,-9.368,3.978,-90,eq=True)
  q('NW',kitrobe,-4.531,5.011,180,2.04)
  q('NW',bookcase,-2.01,3.098,90,1.754)
  q('NE',wash,.856,3.456,-90)
  q('NE',washboard,.963,2.193,-90,eq=True)
  q('Bath',shower,9.368,3.554,90);q('Bath',towel,7.283,3.541,-90)
  q('Bath',toilet,9.368,1.521,90)
  ceiling(q.f('Bath','Globe',8.428,2.592,0,True),H)
  q('NE',kitrobe,4.108,4.981,180,2.215)
  q('W',bookcase,-9.342,-2.683,-90,2.35)
  q('W',bookcase,-4.772,-5.009,0,2.36,2,key='northStore')
  q('W',desk,-1.746,-3.632,90,1.879,'teak',False)
  q('E',desk,5.262,-5.011,0,1.721,'walnut',False)
  q('E',kitrobe,8.951,-3.946,0,.679)
  q('E',bookcase,1.531,-3.781,-90,2.04)
  q('E',bookcase,8.06,-1.128,180,1.877,4,key='Tools')
 elif k=='L1':
  q('NW',couch,-5.231,5.019,180,'rose',2.22)
  q('NW',reading,-2.726,4.135,147,'mint')
  q('NW',bookcase,-8.23,4.043,180,1.773,3)
  q('NW',kitrobe,-6.74,.921,0,1.76)
  q('NW',framed,-1.979,2.414,90)
  q('W',desk,-4.078,-5.002,0,1.96,'walnut',False)
  q('W',bookcase,-1.744,-3.305,90,1.976)
  q('W',bookcase,-7.713,-1.118,180,2.24,4,key='WestBooks')
  q('W',reading,-7.456,-3.39,-21,'mint')
  q('W',art,-5.988,-1.101,180)
  m=q.f('E','Table',4.973,-2.986)
  m.soft(-1.566,1.566,-.625,.625,.687,.759,'teak')
  legs(m,2.769,1.064,0,.687,.077,'walnut')
  for j,x in enumerate([-1.061,.0,1.061]):
   for s in [-1,1]:
    chair(m.oriented(x,s*.939,angle=180 if s>0 else 0),'wool')
    m.spindle(x,s*.416,[(.104,.759),(.139,.781),(.116,.785)],'china',14)
  vase(m,0,0,.76)
  q('E',kitrobe,8.204,-1.135,180,1.767)
  q('E',wall_shelf,1.501,-3.618,-90,1.326,1.481)
  q('NE',reading,5.578,4.194,169,'mint')
  q('NE',desk,2.902,5.009,180,1.329,'walnut',False)
  q('NE',bookcase,.891,2.932,-90,1.759)
  q('NE',bookcase,6.022,.912,0,1.853,2,key='Stack')
  q('Hall',plant,2.97,6.673)
  q('Hall',reading,5.144,6.625,177,'rose')
 else:
  q('W',bed,-5.543,-4.996,0,1.56,'linen',1)
  q('W',wardrobe,-7.716,-1.131,180,2.211,'teak')
  q('W',reading,-8.341,-3.37,-35,'rose')
  q('W',kitrobe,-1.774,-3.683,90,1.487)
  q('E',bed,5.104,-4.968,0,1.443,'mint',-1)
  q('E',wardrobe,8.151,-1.119,180,1.977,'teak')
  q('E',desk,1.522,-3.875,-90,1.43,'walnut',False)
  q('E',framed,5.28,-1.103,180)
  q('NW',desk,-4.667,4.998,180,1.833,'teak',False)
  q('NW',bookcase,-8.286,.925,0,1.934)
  q('NW',reading,-7.223,3.009,217,'olive')
  q('NW',kitrobe,-1.452,3.851,90,1.844)
  q('NE',couch,4.181,5.008,180,'olive',2.232)
  q('NE',bookcase,5.791,.916,0,1.664,3)
  q('NE',reading,6.322,3.467,104,'mint')
  q('NE',kitrobe,1.396,3.394,-90,1.697)
  q('NE',framed,1.364,3.483,-90)
  q('Bath',wash,9.368,3.467,90);q('Bath',towel,7.283,3.541,-90)
  q('Bath',toilet,9.368,2.186,90)
  ceiling(q.f('Bath','Globe',8.428,2.592,0,True),H)

def chimney(m,x,y,high):
 m.cube(x,y,.672,.743,.689,high-.672-.487,'brick')
 for j in range(12):
  m.cube(x,y,high-1.579+j*.083,.753,.701,.061,'red' if j%3 else'clay')
 m.cube(x,y,high-.487,.861,.794,.076,'cap')
 for sx in [-1,1]:
  for sy in [-1,1]:m.cube(x+sx*.317,y+sy*.275,high-.411,.119,.134,.422,'red')
  for k in range(3):m.cube(x,y+sx*.285,high-.371+k*.119,.524,.047,.059,'teak')
  roofplate(m,[(x-.524,y,high+.363),(x+.524,y,high+.363),(x+.524,y+sx*.523,high+.108),(x-.524,y+sx*.523,high+.108)],.123,'roof')
 for side in [-1,1]:
  q=m.offset(x=x+side*.411,y=y,r=(0,1),n=(side,0))
  prism(q,[(-.411,high),(.411,high),(0,high+.188)],-.121,0,'brickX')
 m.tube((x-.553,y,high+.361),(x+.556,y,high+.361),.069,'patina',10)
def upper(h):
 h.stamp='Roof';h.o=22.958
 cap=h.part('TrussBed','roof',src='ALBUM ORTHO')
 quad(cap,h.a.body,0,.171,'band')
 cap.box(-6.687,6.687,-5.36,5.36,.171,.599,'brick')
 cap.box(-6.806,6.806,-5.504,5.504,.595,.672,'sill')
 # Tall axial roof with genuine holes in the north plane for the two illuminated dormer boxes.
 m=h.part('Penn.Roof','roof',src='ALBUM ORTHO')
 h.witness('Penn.Roof')
 apex=3.603;low=.756;run=6.161
 def z(y):return apex-(apex-low)*abs(y)/run
 # Keep all battens and rolls clear of both chimney seats and both dormers.
 # The ridge, flashing, cut roof and penetrations can be checked separately.
 def slices(a,b,gaps):
  for L,R in sorted(gaps):
   if L>a:yield a,L
   a=max(a,R)
  if a<b:yield a,b
 stacks=[-5.958,5.958]
 seats=[(x-.382,x+.382,0.,.356)for x in stacks]
 windows=[(x-1.576,x+1.576,1.838,4.112)for x in (-3.349,3.349)]
 def roof_slope(sign):
  holes=seats+(windows if sign==1 else [])
  def pt(x,y,d=0):return (x,y*sign,z(y)+d)
  limits=sorted({0.,run,*[k for r in holes for k in r[2:]]})
  def x_intervals(y):return slices(-7.418,7.418,[(a,b)for a,b,c,d in holes if c<=y<=d])
  for y,Y in zip(limits,limits[1:]):
   for x,X in x_intervals((y+Y)/2):
    roofplate(m,[pt(x,y),pt(X,y),pt(X,Y),pt(x,Y)],.131,'glaze')
  for j,x in enumerate(np.linspace(-7.418,7.418,77)):
   for y,Y in slices(.0,run,[(c,d) for a,b,c,d in holes if a-.042<x<b+.042]):
    m.tube(pt(x,y,.026),pt(x,Y,.026),.048,'patina' if j%7==0 else 'glaze',8)
    if Y==run:m.tube(pt(x,Y-.161,.032),pt(x,Y,.032),.054,'glaze',8)
  for y in np.linspace(.385,run-.357,15):
   for x,X in x_intervals(y):m.tube(pt(x,y,.012),pt(X,y,.012),.017,'glaze',6)
  m.tube(pt(-7.418,run),pt(7.418,run),.067,'glaze',9)
  for x in stacks:
   for side in [-1,1]:
    l=x+side*.371;u=x+side*.511
    roofplate(m,[pt(l,0,.11),pt(u,0,.094),pt(u,.491,.094),pt(l,.491,.11)],.113,'patina')
   roofplate(m,[pt(x-.371,.344,.11),pt(x+.371,.344,.11),pt(x+.371,.491,.089),pt(x-.371,.491,.089)],.115,'patina')
 for sg in [-1,1]:roof_slope(sg)
 for j,xx in enumerate([-3.349,3.349]):
  L,R=xx-1.576,xx+1.576
  dormer=h.part('Dormer.'+str(j),'window',src='ALBUM ORTHO')
  front=z(4.112)-.07;top=z(1.838)-.131
  side=side_axis(dormer,'N',4.044)
  side.box(L,R,-.088,.123,front-.027,front+.165,'cap')
  def under(y):return top-.134+(4.538-y)*(z(1.728)+.048-top)/(4.538-1.728)
  side.box(L,R,-.09,.105,top-.259,under(3.95)+.005,'teak')
  for k in range(5):side.cube(L+k*.788,.011,front+.16,.086,.156,top-front-.411,'walnut')
  for k in range(4):
   x=L+.394+k*.788
   side.cube(x,.006,front+.165,.694,.053,top-front-.422,'glass')
   side.cube(x,.037,front+.449,.707,.025,.033,'green')
   side.cube(x,.037,front+.166,.023,.026,top-front-.422,'green')
  for sg in [-1,1]:
   ax=xx+sg*1.571;u=dormer.offset(x=ax,r=(0,1),n=(sg,0))
   prism(u,[(1.808,z(1.808)-.136),(4.132,z(4.132)-.131),(4.132,under(4.132)+.005),(1.808,under(1.808)+.005)],-.106,.051,'teak')
   u.tube((1.823,.054,z(1.823)+.04),(4.213,.054,z(4.213)+.04),.072,'patina',8)
  dormer.box(L,R,1.804,1.876,z(1.838)-.141,under(1.804)+.01,'teak')
  rolled(dormer,(L-.211,4.538,top-.003),(R+.211,4.538,top-.003),(L-.211,1.728,z(1.728)+.045),(R+.211,1.728,z(1.728)+.045),.167,'patina')
  dormer.box(L-.21,R+.21,4.379,4.51,top-.214,top-.102,'walnut')
 for sg in [-1,1]:
  cheek=m.offset(x=sg*6.687,r=(0,1),n=(sg,0))
  prism(cheek,[(-5.36,.664),(5.36,.664),(5.36,z(5.36)-.126),(0,apex-.126),(-5.36,z(5.36)-.126)],-.286,.0,'brickX')
  for sign in [-1,1]:
   cheek.tube((0,.041,apex-.245),(sign*5.34,.041,z(5.34)-.237),.067,'teak')
   q0=sign*2.176
   cheek.cube(q0,.056,.798,.095,.085,z(q0)-1.145,'walnut')
  for v in np.linspace(-5.421,5.421,19):cheek.box(v-.044,v+.044,.006,.643,z(v)-.262,z(v)-.094,'walnut')
  m.tube((sg*7.373,0,apex+.022),(sg*7.372,run,low+.014),.095,'glaze',10)
  m.tube((sg*7.373,0,apex+.022),(sg*7.372,-run,low+.014),.095,'glaze',10)
  # Lower two-storey wings with a closed half-gable and paired plate returns.
  wing=h.part('LowerWing.'+str(sg),'roof',src='ALBUM ORTHO')
  x=sg*6.687;X=sg*10.276
  for side in [-1,1]:
   rolled(wing,(x,side*5.17,.187),(X,side*5.17,.187),(x,0,2.216),(X,0,2.216),.188,'glaze')
   wing.tube((X,side*5.17,.217),(X,0,2.231),.073,'patina')
  g=wing.offset(x=sg*9.686,r=(0,1),n=(sg,0))
  prism(g,[(-4.416,.171),(4.416,.171),(4.416,.354),(0,2.089),(-4.416,.354)],-.291,0,'brickX')
  wing.tube((x,0,2.281),(X,0,2.281),.088,'glaze')
  for y in [-4.778,4.778]:
   wing.box(x,X,y-.392,y+.392,-.016,.119,'teak')
  chimney(h.part('Stack.'+str(sg),'chimney',src='ALBUM'),sg*5.958,.0,4.649 if sg>0 else 4.564)
 for x,X in slices(-7.607,7.607,[(x-.3715,x+.3715)for x in stacks]):
  m.tube((x,0,apex+.059),(X,0,apex+.059),.122,'glaze',14)
  for u in np.arange(x+.097,X-.044,.342):m.tube((u,0,apex+.059),(u+.031,0,apex+.059),.131,'patina')
 for y in [-5.772,5.772]:
  m.box(-7.41,7.41,y-.383,y+.383,.578,.673,'teak')
  for x in np.arange(-7.194,7.237,.399):m.box(x-.041,x+.041,y-.367,y+.367,.472,.589,'walnut')
def grade_belts(h):
 m=h.batch('Stone.Eastern','trim',src='ALBUM R17')
 # Bed joints follow each window sill. The lowest row is stepped into the actual slope.
 for side,c,L,R,Z,cuts in [('E',9.686,-4.39,4.416,16.112,[(-3.19,-1.806),(-.689,.686),(1.884,3.256)]),('N',7.182,1.143,9.126,16.11,[(2.049,3.085),(4.489,5.551)]),('N',7.867,-2.329,1.129,16.223,[])]:
  q=side_axis(m,side,c)
  for j in range(13):
   ztop=Z-j*.219;low=ztop-.206
   for u in np.arange(L-.337*(j%2),R,.694):
    x=max(u,L)+.004;X=min(u+.694,R)-.004
    if min(X-x,.34)<.043:continue
    if any(v<X and w>x for v,w in cuts) and ((side=='E' and low<15.824 and ztop>14.65) or (side=='N' and low<15.626 and ztop>14.331)):continue
    if h.s.z(*q.at((x+X)*.5,0,0)[:2])>ztop:continue
    q.box(x,X,0,.021,low,ztop,'pebble'if j%3 else'plinth')
 # The side of the stone retaining plinth returns to the existing wing at the old photograph's corner.
 e=side_axis(m,'E',9.126)
 for j in range(14):
  Z=16.084-j*.218
  for x in np.arange(4.42-.293*(j%2),7.182,.597):
   L=max(x,4.42);R=min(x+.597,7.182)
   if R-L>.018:e.box(L+.004,R-.004,0,.022,Z-.201,Z,'plinth'if j%3 else'pebble')
 for z in [14.503,15.686,16.057]:
  e.box(4.418,7.236,.022,.059,z,z+.053,'cap')
  m.box(5.627,9.181,7.204,7.241,z,z+.053,'cap')
 m.box(9.126,9.214,4.416,4.668,13.239,16.114,'stone')
 m.box(9.126,9.225,6.911,7.249,12.758,16.114,'stone')
 # Return the brick arch hood around the paired central three-light casements. 
 for z,peak,rise in [(16.328,2.963,.304),(19.841,2.741,.292)]:
  hood=side_axis(m,'N',5.36).offset(x=3.404,z=z)
  for j in range(25):
   def arc(q,dr):
    t=pi*q/25;return (-.738*cos(t)-dr*cos(t),peak-rise+(rise+dr)*sin(t))
   prism(hood,[arc(j,.137),arc(j+1,.137),arc(j+1,.188),arc(j,.188)],.0,.054,'red')
  for end in [-1,1]:
   hood.cube(end*.797,.043,peak-rise-.117,.181,.089,.141,'stone')
 # Barge boards at the recessed ends.
 m2=h.batch('Eave.Edges','trim',src='ALBUM')
 for s in [-1,1]:
  q=side_axis(m2,'E'if s==1 else'W',s*9.686)
  q.box(-4.497,4.497,.0,.106,22.856,22.948,'sill')
  for a in [-1,1]:
   q.tube((0,.078,24.819),(4.173*a,.078,23.211),.064,'walnut')
   for j in range(4):
    u=a*(1.147+j*.61)
    q.cube(u,.049,23.206,.074,.089,1.546-.392*abs(u),'teak')
def build():
 h=new(100);mount(h)
 base(h,h.a.body,12.464,h.levels['B1'],'BaseStrip')
 entrance_and_terrace(h)
 for k,H in [('B1',16.328-13.397-.16),('L1',19.841-16.328-.16),('L2',22.958-19.841)]:
  q=level(h,k);walls(h,k,H);layout_hall(h,q,k,H);furnishings(h,q,k,H)
 upper(h);grade_belts(h);h.flush()
if __name__=='__main__':build()

