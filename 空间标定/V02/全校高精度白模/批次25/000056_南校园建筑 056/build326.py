"""在本单栋目录执行 Blender -b --factory-startup --disable-autoexec -t 2 -P 本文件。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from placement import *
def shell(h,i,H):
 g='glide'
 # Narrow north slots and two distinct dark returns, as seen between 330 and the east trees.
 north=[door(-7.396,1.731,2,'glassdoor',2.396,g),opening(-5.148,.958,1.147,1.13,'sash',2,'gm'),
        opening(-3.084,.657,1.288,1.007,'sash',1,'m'),
        opening(-.70,1.028,1.259,.818,'sash',2,'mg')if i else door(-.70,1.569,2,'main',2.421),
        opening(1.624,.704,1.188,1.09,'sash',1,'m'),opening(3.561,.822,1.327,.918,'privacy',2,'g'),
        door(7.149,1.877,2,'glassdoor',2.377,g),opening(8.913,.731,1.311,.954,'sash',1,'m')]
 facade(h,'N',-9.84,9.84,5.109,.256,H,north)
 m=side_axis(h.part('Central.Projecting_Brickwork','trim',src='B21'),'N',5.237)
 for xx in [-5.875,-2.178,.764,4.517]:endpier(m,xx,H,.277,.108,'clay')
 if i:
  m.box(-1.424,.023,0,.187,2.18,2.247,'cap')
  for j in range(5):m.box(-1.263,-.137,0,.039,.312+j*.149,.358+j*.149,'red')
 else:
  for x in [-1.881,.507]:
   for j in range(27):
    m.cube(x,.018,.148+.082*j,.137 if j%2 else .21,.036,.068,'red')
  mailbox(m.offset(3.514,0,.331))
 # Open ends: individual upright rods and an opaque band only on shaded lower levels.
 for j,(a,b,d)in enumerate(h.a.BACK):
  balcony(h,'rear'+str(j),'N',5.237,a,b,d,['bars','apron','bars','bars'][(i+j)%4])
  outer=(a+.04 if not j else b-.045)
  m.cube(outer,d-.066,1.102,.064,.087,H-1.086,'green')
  if i==3 and j==0:
   m.box(a+.119,b-.132,d-.099,d-.035,2.358,2.446,'frame')
   for x in [a+.214,b-.204]:m.tube((x,.0,2.27),(x,d-.079,2.387),.031,'green')
  if not j and i!=1:drying(h,'WN','N',5.237,-8.917,d,col=['blue','mint','linen','rose'][i])
  if j and i in [1,3]:drying(h,'EN','N',5.237,5.671,d,col='linen')
  if i%2==j:planter(h,'service'+str(j),a+.472 if j else b-.453,5.857)
 facade(h,'S',-9.84,9.84,-5.109,.256,H,[
  opening(-8.497,.88,1.361,.949,'privacy',2,'m'),door(-5.074,1.85,2,'glassdoor',2.414,'glide'if i!=3 else''),
  opening(-1.687,1.651,.928,1.452,'sash',3,'mg'),opening(.941,1.508,.985,1.362,'sash',2,'gb' if i==0 else'g'),
  door(4.566,1.878,2,'glassdoor',2.41,'glide'if i%2==1 else''),
  opening(8.104,1.961,.961,1.394,'sash',3,'hg'if i!=1 else'm')])
 for j,(a,b,d)in enumerate(h.a.TERRACES):
  balcony(h,'front'+str(j),'S',-5.237,a,b,d,['apron','bars','breeze','bars'][(i+j)%4])
 if i in [0,3]:planter(h,'FrontE',5.984,-5.681)
 if i==2:drying(h,'W','S',-5.237,-6.671,.954,col='olive')
 facade(h,'E',-4.981,4.981,9.712,.256,H,[opening(-3.509,1.243,1.026,1.266,'sash',2,'b'if i==0 else'm'),
  opening(-1.956,.811,1.033,1.259,'sash',1,'g'),opening(-.29,.931,1.273,1.01,'sash',2,'m'),opening(4.115,1.112,1.268,.991,'vent',1)])
 facade(h,'W',-4.981,4.981,-9.712,.256,H,[opening(-3.759,.867,1.73,.54,'privacy',1),
  opening(-.21,1.29,.968,1.352,'sash',2,'m'),opening(2.412,1.911,1.175,1.207,'sash',3,'hg')])
 # End wall colonnette, separate stone head and projecting narrow side sun-breakers.
 m=side_axis(h.part('EndWall','trim'),'E',9.84)
 for x in [-4.732,1.172,4.741]:endpier(m,x,H,.149,.048)
 m.box(-4.423,-1.297,0,.361,2.418,2.499,'cap')
 for x in [-4.261,-2.586,-1.418]:bracket(m.offset(x=x,z=2.418),.097,.306,.172)
 if i!=1:condenser(h,'West.Sleep','W',-9.84,2.216,.271)
 if i:condenser(h,'West.Study','S',-5.237,-1.725,.243)
 if i in (0,2):condenser(h,'East.Sleep','E',9.84,-3.624,.237)
 if i in (1,2):condenser(h,'East.Inner','S',-5.237,.991,.295)
def masonry(h,H):
 partition(h,'W.Stair','Y',-2.218,.247,4.981,H,[door(4.268,1.052,1)],-1)
 partition(h,'E.Stair','Y',.818,.247,4.981,H,[door(4.268,1.063,1)],1)
 partition(h,'Stair.Return','X',.177,-2.288,.888,H)
 partition(h,'Divider','Y',-.362,-4.981,.107,H)
 partition(h,'W.Side','Y',-3.786,.722,4.981,H);partition(h,'W.Kitchen','Y',-6.412,.722,4.981,H)
 partition(h,'W.North','X',.652,-9.584,-3.716,H,[door(-7.188,.999,1),door(-4.819,.944,1)],1)
 partition(h,'W.South','X',-1.168,-9.584,-.432,H,[door(-8.465,.959,1),door(-4.152,1.075,1),door(-1.186,1.003,1)],-1)
 partition(h,'W.Bath','Y',-7.415,-4.981,-1.238,H);partition(h,'W.Inner','Y',-3.114,-4.981,-1.238,H)
 partition(h,'E.Vestibule','Y',2.455,.579,4.981,H)
 partition(h,'E.Wet','Y',4.632,.579,4.981,H)
 partition(h,'E.North','X',.509,2.385,9.584,H,[door(3.576,.94,-1),door(6.631,1.056,-1)],1)
 partition(h,'E.South','X',-1.12,-.292,9.584,H,[door(1.621,.947,1),door(3.44,1.044,-1),door(7.472,.973,-1)],-1)
 for key,x in [('EastInner',2.423),('EastSleep',6.583)]:partition(h,key,'Y',x,-4.981,-1.19,H)
def furniture(q,i,H):
 light_list(q,H,[('WN',-7.802,2.822),('WK',-5.139,2.629),('WH',-8.532,-2.943),('WL',-5.16,-3.503),('WW',-1.773,-3.089),
                 ('EH',3.516,2.796),('EK',6.894,2.5),('EM',1.148,-3.16),('EL',4.739,-3.052),('ES',8.191,-2.92)])
 q('WN',bed,-9.565,2.655,-90,1.313,'blue'if i%2 else'mint',1)
 q('WN',kitrobe,-8.94,4.968,180,.949)
 q('WN',split,-6.482,2.65,90,2.218)
 q.curtain('WN',-7.572,4.981,1.731,180,.223,.956)
 q('WK',kitchen,-6.339,4.716,-90,2.463)
 q('WK',fridge,-4.356,4.914,180)
 q('WK',power,-3.856,3.153,90,.994)
 q('WH',wash,-9.582,-1.955,-90);q('WH',toilet,-7.488,-2.935,90)
 q('WH',shower,-9.576,-4.369,-90);q('WH',towel,-7.486,-4.241,90)
 q('WL',couch,-7.32,-3.029,-90,['wool','blue','linen','mint'][i],1.829)
 q('WL',tv,-3.213,-3.44,90,1.219);q('WL',art,-7.345,-3.201,-90)
 q('WL',skirting,-7.345,-3.092,-90,3.652,H)
 q('WL',split,-7.345,-2.288,-90,2.18)
 q('WL',power,-7.345,-1.598,-90,.955);q('WL',wall_shelf,-6.17,-1.238,180,1.325,1.367)
 q.curtain('WL',-5.074,-4.981,1.85)
 q('WW',desk,-3.023,-3.808,-90,1.38,'oak')
 q('WW',bookcase,-.454,-3.805,90,1.611,i+1)
 q('WW',lost_books,-2.39,-1.238,180,.877)
 q('WW',power,-3.038,-3.995,-90,1.183)
 q.curtain('WW',-1.687,-4.981,1.651,0,.196,1.003)
 q('EH',toilet,2.527,3.114,-90);q('EH',wash,4.556,1.191,90);q('EH',shower,4.558,4.401,90)
 q('EH',towel,4.562,2.669,90)
 q('EK',kitchen,9.581,.778,90,2.417)
 q('EK',fridge,5.196,4.902,180)
 q('EK',foldtable,4.715,2.511,-90,'rose')
 q('EK',wall_shelf,4.705,2.511,-90,1.24,1.337)
 q('EK',kitrobe,8.084,.619,0,1.406)
 q('EK',power,8.22,.579,0,1.154)
 q('EM',bed,1.014,-4.953,0,1.245,['blue','rose','olive','wool'][i],-1)
 q('EM',wardrobe,.309,-1.207,180,1.153)
 q('EM',art,2.353,-3.295,90);q.curtain('EM',.941,-4.981,1.508,0,.238,1.047)
 q('EL',couch,6.483,-3.04,90,['mint','wool','rose','olive'][i],2.14)
 q('EL',tv,2.518,-3.549,-90,1.377);q('EL',wall_shelf,5.42,-1.191,180,1.351,1.169)
 q('EL',art,6.513,-3.089,90);q('EL',power,6.513,-1.688,90,.547)
 q('EL',split,6.513,-3.58,90,2.166);q('EL',skirting,6.513,-3.06,90,3.689,H)
 q.curtain('EL',4.566,-4.981,1.878)
 q('ES',bed,8.352,-4.968,0,1.417,'rose'if i in [0,2]else'linen',-1)
 q('ES',wardrobe,8.828,-1.212,180,1.267)
 q('ES',framed,6.654,-3.599,-90);q.curtain('ES',8.104,-4.981,1.961,0,.284,1.102)
def passage(q):
 w=[(-.7,4.268),(-3.055,4.268),(-3.055,-.437)]
 e=[(-.7,4.268),(1.577,4.268),(1.577,-.437)]
 for k,x,y in [('WN',-7.188,1.537),('WK',-4.819,1.611),('WH',-8.465,-2.251),('WL',-4.152,-2.185),('WW',-1.186,-2.178)]:q.path(k,w+[(x,-.437),(x,y)])
 for k,x,y in [('EH',3.576,1.423),('EK',6.631,1.68),('EM',1.621,-2.326),('EL',3.44,-2.085),('ES',7.472,-2.131)]:q.path(k,e+[(x,-.437),(x,y)])
 q.path('WN.return',[(-7.188,1.537),(-7.132,3.955),(-7.396,4.37),(-7.396,5.838)])
 q.path('EK.return',[(6.631,1.68),(6.819,2.151),(7.149,3.695),(7.149,5.849)])
 q.path('WL.return',[(-4.152,-2.185),(-4.406,-3.925),(-5.074,-4.242),(-5.074,-5.636)])
 q.path('EL.return',[(3.44,-2.085),(3.836,-3.762),(4.566,-4.321),(4.566,-5.642)])
def build():
 h=House(56);entrance(h)
 for k,s,c,x in [('SE','E',9.84,-4.395),('NW','W',-9.84,4.417),('NE','N',5.237,9.611),('SW','S',-5.237,-9.414)]:
  leader(h,k,s,c,x,h.Z-.482,h.s.z(c,x)if s in'EW'else h.s.z(x,c))
 conduit(h,'WestBath','S',-5.237,-7.727,h.Z-.416,h.z+.117)
 m=h.batch('Slope.Bands','trim',src='R17')
 # Keep the long east toe split into shorter stone courses above the actual grade.
 for j in range(3):
  z=h.z-.34-.184*j
  m.box(9.84,9.869,-5.197,5.197,z,z+.038,'cap')
  m.box(1.053+j*.389,9.84,-5.262,-5.237,z,z+.038,'cap')
 for i in range(4):
  q,H=begin_level(h,i);shell(h,i,H);masonry(h,H);furniture(q,i,H);passage(q);landing(q)
 to_roof(h);roof_access(h,2.614,(-.143,.09),'E',.537,'cap')
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 for a,b,d in h.a.BACK:shade_slab(h,a,b,d,'N')
 m=h.part('LongSeam','roof',src='B21 ORTHO')
 m.box(-9.39,-2.304,-.346,-.265,0,.019,'cap')
 m.box(-5.896,-5.82,-4.934,4.834,0,.015,'pebble')
 for x,y,H in [(8.991,3.873,.472),(9.127,-4.51,.54),(6.27,-4.719,.567),(.87,-4.421,.385),(-8.415,-4.331,.658),(-7.23,-4.59,.458)]:vent(m,x,y,H)
 drainage(h,[(-9.496,9.402,-5.036,-4.955),(9.407,9.489,-4.927,4.775)],[(9.443,-4.877),(-9.364,-4.87)])
 h.flush()
if __name__=='__main__':build()

