"""在本单栋目录执行 Blender -b --factory-startup --disable-autoexec -t 2 -P 本文件。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from placement import *
def outside(h,i,H):
 # Long superstructure aligned to the screened east-west roof. The street side is west.
 front=[opening(-7.814,2.071,.937,1.396,'sash',3,'gh'if i==3 else'mg'),
  opening(-5.278,.982,1.245,1.087,'sash',2,'m'),
  opening(-3.354,.687,1.174,1.053,'sash',1,'g'),
  door(-1.02,1.47,2,'main',2.449)if not i else opening(-1.02,1.862,.718,1.71,'sash',3,'m'),
  opening(1.321,.775,1.12,1.297,'sash',1,'g'),
  opening(3.132,.97,1.458,.898,'privacy',2),opening(5.326,1.455,.941,1.41,'sash',2,'b'if not i else'm'),
  opening(7.933,1.568,1.181,1.198,'sash',2,'hg'if i%2 else'm')]
 facade(h,'N',-9.63,9.63,5.255,.27,H,front)
 face=side_axis(h.part('NorthStairPanel','trim',src='B21'),'N',5.39)
 for x in [-2.279,.239]:endpier(face,x,H,.193,.055,'clay')
 if i>0:
  for k in range(3):face.cube(-1.02,.044,.22+k*.124,2.136,.088,.057,'clay'if k==1 else'cap')
  face.cube(-1.02,.145,2.539,2.456,.29,.081,'sill')
 if i==0:
  mailbox(face.offset(1.49,0,.148))
  for x in [-2.1,.063]:
   for j in range(7):face.cube(x,.039,.037+j*.264,.154,.078,.224,'red'if j%2 else'clay')
 facade(h,'S',-9.63,9.63,-5.255,.27,H,[
  door(-7.622,1.735,2,'glassdoor',2.422,'glide'if i!=2 else''),opening(-4.49,.842,1.411,.839,'privacy',2,'g'),
  opening(-2.114,1.662,.894,1.45,'sash',2,'hb'if i==0 else'm'),
  opening(.884,1.866,.862,1.519,'sash',3,'mg'),opening(3.004,1.67,.862,1.519,'sash',3,'m'),
  door(6.757,1.835,2,'glassdoor',2.413,'glide'),opening(8.514,1.075,.997,1.285,'sash',2,'m')])
 # The paired long casements share a sun-breaker, supported by three separate concrete arms.
 m=side_axis(h.part('Sunbreak','canopy',src='A21'),'S',-5.39)
 m.box(-.357,4.062,0,.356,2.531,2.61,'band')
 m.box(-.378,4.083,.356,.406,2.508,2.638,'cap')
 for x in [-.223,1.949,3.974]:bracket(m.offset(x=x,z=2.531),.115,.322,.219)
 for j,(x,X,depth)in enumerate(h.a.TERRACES):
  balcony(h,'Western'if not j else'Main','S',-5.39,x,X,depth,['bars','apron','breeze','bars'][(2*j+i)%4])
 if i in [0,1,3]:planter(h,'Outer',-6.149,-6.132)
 if i%2:drying(h,'East','S',-5.39,8.648,.989,col='rose' if i==1 else'linen')
 if i==2:
  planter(h,'Inner',8.243,-5.952);planter(h,'FarWest',-8.671,-6.171)
 facade(h,'W',-5.12,5.12,-9.495,.27,H,[opening(-3.82,1.52,1.049,1.276,'sash',2,'bg'if i<2 else'h'),
  opening(-1.962,1.241,1.049,1.276,'sash',2,'bm' if i==0 else'm'),
  opening(-.303,.871,1.252,1.008,'sash',1,'m'),opening(2.234,1.44,1.067,1.28,'sash',2,'mg')])
 facade(h,'E',-5.12,5.12,9.495,.27,H,[
  opening(-2.845,2.09,1.008,1.338,'sash',3,'g'),opening(-.214,1.094,1.138,1.294,'sash',2,'m'),
  opening(4.14,.746,1.444,.78,'vent',1)])
 # End returns use a deeper outer rebate on this street corner.
 m=side_axis(h.part('West.Turn','trim'),'W',-9.63)
 for x in [-4.877,.458,4.729]:endpier(m,x,H,.173,.064,'clay')
 if i in [0,2,3]:condenser(h,'WMaster','W',-9.63,3.777,.272)
 if i!=0:condenser(h,'WestLiving','W',-9.63,-3.892,.235)
 if i in [1,3]:condenser(h,'EStudy','N',5.39,5.38,.284)
 if i!=2:condenser(h,'EastDining','S',-5.39,.937,.212)
 if i in [0,1]:condenser(h,'Main','E',9.63,-3.652,.206)
def inside(h,H):
 # The west apartment crosses behind the stair. The thicker north vestibule feeds separate wet zones.
 partition(h,'WestThreshold','Y',-2.57,.363,5.12,H,[door(4.413,1.042,1)],-1)
 partition(h,'EastThreshold','Y',.53,.363,5.12,H,[door(4.413,1.039,1)],1)
 partition(h,'StairBack','X',.293,-2.64,.60,H)
 partition(h,'WestFoyer','Y',-4.06,.686,5.12,H)
 partition(h,'EastFoyer','Y',2.087,.804,5.12,H)
 partition(h,'WestNorth','X',.616,-9.36,-3.99,H,[door(-6.967,.962,1),door(-5.069,.95,1)],1)
 partition(h,'EastNorth','X',.734,2.017,9.36,H,[door(3.138,.947,-1),door(5.008,.975,-1),door(7.464,1.04,-1)],1)
 partition(h,'WestKitchen','Y',-6.208,.686,5.12,H)
 partition(h,'BathLibrary','Y',4.185,.804,5.12,H);partition(h,'KitchenLibrary','Y',6.53,.804,5.12,H)
 partition(h,'Split','Y',-.657,-5.12,.223,H)
 partition(h,'ServiceSouth','X',-1.144,-9.36,-.727,H,[door(-6.615,1.022,1),door(-4.542,.945,1),door(-1.498,1.018,1)],-1)
 partition(h,'EastDay','X',-1.209,-.587,9.36,H,[door(2.10,1.081,-1),door(6.18,1.027,1)],-1)
 for k,x in [('WestWet',-5.501),('WestStudy',-3.449)]:partition(h,k,'Y',x,-5.12,-1.214,H)
 partition(h,'Master','Y',4.34,-5.12,-1.279,H)
def furnished(q,H,i):
 light_list(q,H,[('WN',-7.945,2.819),('WK',-5.186,2.939),('WL',-7.001,-3.393),('WH',-4.387,-3.03),('WW',-2.123,-2.923),('EH',3.02,2.98),('EW',5.314,2.695),('EK',7.835,3.07),('EL',1.18,-3.04),('EM',6.7,-2.911)])
 q('WN',bed,-7.729,5.081,180,1.53,['linen','wool','mint','olive'][i],1)
 q('WN',wardrobe,-8.551,.712,0,1.31)
 q('WN',framed,-6.278,2.281,90)
 q('WN',split,-6.278,3.41,90,2.14)
 q.curtain('WN',-7.814,5.12,2.071,180,.219,1.04)
 q('WK',kitchen,-6.135,4.901,-90,2.463)
 q('WK',fridge,-4.578,5.069,180)
 q('WK',power,-4.13,2.943,90,1.088)
 q('WL',couch,-8.018,-1.237,180,['blue','wool','mint','olive'][i],1.851)
 q('WL',tv,-5.586,-3.543,90,1.14)
 q('WL',reading,-8.87,-4.302,-38)
 q('WL',art,-8.053,-1.214,180)
 q('WL',power,-5.572,-2.419,90,.388)
 q('WL',split,-8.32,-1.214,180,2.214)
 q.curtain('WL',-7.622,-5.12,1.735,0,.306,.227)
 q('WH',wash,-5.429,-1.893,-90);q('WH',toilet,-3.519,-3.311,90);q('WH',shower,-5.428,-4.519,-90);q('WH',towel,-5.431,-3.134,-90)
 q('WW',desk,-3.364,-3.864,-90,1.386,'birch')
 q('WW',bookcase,-.748,-3.847,90,1.611,4-i)
 q('WW',kitrobe,-2.693,-1.245,180,1.122)
 q.curtain('WW',-2.114,-5.12,1.662,0,.206,1.04)
 q('EH',wash,4.113,1.612,90);q('EH',shower,2.161,4.491,-90);q('EH',toilet,4.113,2.887,90);q('EH',towel,2.157,2.423,-90)
 q('EW',desk,5.403,5.118,180,1.53,'oak',i!=2)
 q('EW',bookcase,6.439,2.504,90,1.767,i+5)
 q('EW',wall_shelf,4.256,3.174,-90,1.46,1.33)
 q('EW',power,6.46,3.797,90,.829)
 q.curtain('EW',5.326,5.12,1.455,180,.209,1.229)
 q('EK',kitchen,9.356,1.19,90,2.238);q('EK',fridge,7.058,5.057,180)
 q('EK',wall_shelf,6.602,2.63,-90,1.044,1.434)
 q('EL',couch,-.569,-3.515,-90,['rose','mint','olive','wool'][i],2.073)
 q('EL',tv,2.33,-3.471,90,1.458)
 q('EL',dining,3.254,-3.452,0,2)
 q('EL',power,-.587,-2.043,-90,.42)
 q('EL',art,-.587,-3.542,-90);q('EL',split,-.587,-2.365,-90,2.211)
 q('EL',skirting,-.587,-3.20,-90,3.781,H)
 q('EL',wall_shelf,4.266,-3.449,90,1.042,1.295)
 q.curtain('EL',1.951,-5.12,3.975,0,.288,.15)
 q('EM',bed,9.327,-3.3,90,1.548,['olive','wool','blue','mint'][i],-1)
 q('EM',wardrobe,8.021,-1.307,180,1.798,'teak')
 q('EM',desk,4.428,-3.591,-90,1.299,'teak',False)
 q('EM',lost_books,4.417,-3.609,-90,.873)
 q('EM',art,4.41,-2.139,-90)
 q.curtain('EM',6.757,-5.12,1.835,0,.277,.27)
def routes(q):
 p=[(-1.02,4.413),(-3.37,4.413),(-3.37,-.411)]
 e=[(-1.02,4.413),(1.28,4.413),(1.28,-.411)]
 for key,x,y in [('WN',-6.967,1.889),('WK',-5.069,1.986),('WL',-6.615,-2.306),('WH',-4.542,-1.979),('WW',-1.498,-1.994)]:q.path(key,p+[(x,-.411),(x,y)])
 for key,x,y in [('EH',3.138,1.761),('EW',5.008,1.984),('EK',7.464,1.828),('EL',2.10,-2.397),('EM',6.18,-2.298)]:q.path(key,e+[(x,-.411),(x,y)])
 q.path('WL.terrace',[(-6.615,-2.306),(-6.615,-3.661),(-7.622,-3.966),(-7.622,-5.864)])
 q.path('EM.terrace',[(6.18,-2.298),(6.18,-3.79),(6.757,-4.253),(6.757,-5.781)])
def build():
 h=House(55);entrance(h)
 for label,side,c,x in [('NE','N',5.39,9.185),('NW','N',5.39,-9.241),('SW','W',-9.63,-4.975),('SE','S',-5.39,9.452)]:
  leader(h,label,side,c,x,h.Z-.428,h.s.z(c,x)if side=='W'else h.s.z(x,c))
 conduit(h,'Kitchen','N',5.39,-6.31,h.Z-.415,h.z+.252)
 for i in range(4):
  q,H=begin_level(h,i);outside(h,i,H);inside(h,H);furnished(q,H,i);routes(q);landing(q)
 to_roof(h);roof_access(h,2.637,(-.322,.44),'W',.65,'pebble')
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 m=h.part('SouthBends','roof',src='ORTHO')
 for x,y,H in [(-8.46,-4.649,.465),(-4.47,-4.491,.71),(.681,-4.738,.428),(5.112,-4.771,.642),(7.795,-4.571,.433),(8.828,4.537,.641)]:
  vent(m,x,y,H)
 m.bar(.16,1.04,8.914,-4.675,.007,.016,.069,'cap')
 m.bar(1.861,-.067,1.861,-4.968,.007,.016,.043,'pebble')
 drainage(h,[(-9.32,9.313,-5.089,-5.001),(-9.177,-2.838,4.84,4.909),(.865,9.33,4.911,4.986)],[(9.272,-4.896),(-9.09,4.96)])
 h.flush()
if __name__=='__main__':build()

