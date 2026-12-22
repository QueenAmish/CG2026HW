"""在本单栋目录执行 Blender -b --factory-startup --disable-autoexec -t 2 -P 本文件。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from placement import *
def frontage(h,q,i,H):
 # Upper landing pivots around the eastern half of the mid-roof rectangle.
 face=[opening(-7.281,2.103,.988,1.358,'sash',3,'bg'if i==0 else'h'),
       opening(-3.76,.957,1.368,.949,'privacy',2,'g'),opening(-1.687,.723,1.266,.915,'vent',1),
       door(.584,1.49,2,'main',2.414)if not i else opening(.584,1.556,.665,1.711,'sash',3,'mg'),
       opening(2.816,.675,1.149,1.113,'sash',1,'m'),opening(5.208,1.173,1.281,1.029,'sash',2,'mg'),opening(7.856,2.03,.981,1.362,'sash',3,'bh'if i==0 else'g')]
 facade(h,'N',-9.6,9.6,4.8235,.247,H,face)
 m=side_axis(h.part('Step.Gallery','trim',src='B21'),'N',4.947)
 for u in [-.684,1.852]:endpier(m,u,H,.181,.118)
 if i:
  m.box(-.474,1.619,0,.355,.576,.639,'sill')
  for x in [-.388,1.523]:bracket(m.offset(x=x,z=.576),.094,.301,.248)
  for x in np.linspace(-.378,1.522,14):m.box(x-.015,x+.015,.235,.263,.64,1.201,'green')
  m.box(-.42,1.564,.212,.277,1.201,1.26,'cap')
 else:
  canopy_post(m.offset(x=.584),.936,1.085)
  mailbox(m.offset(-3.661,0,.334))
 # Three joined eyebrows stay shallow over the tree-facing rooms.
 for L,U in [(-8.625,-5.946),(4.41,6.002),(6.619,9.126)]:
  m.box(L,U,0,.265,2.508,2.574,'band')
  m.box(L,U,.265,.309,2.478,2.587,'cap')
  for u in [L+.124,U-.124]:bracket(m.offset(x=u,z=2.508),.123,.244,.167)
 facade(h,'S',-9.60,9.60,-4.8235,.247,H,[
  opening(-7.81,1.355,1.21,1.106,'sash',2,'mg'),
  opening(-4.899,1.782,.917,1.415,'sash',3,'hg' if i==2 else'm'),
  door(-1.641,1.795,2,'glassdoor',2.409,'glide'),
  door(2.163,1.824,2,'glassdoor',2.409,'glide'if i!=1 else''),
  opening(5.634,1.687,.991,1.343,'sash',3,'b'if not i else'h'),
  opening(8.291,.934,1.438,.80,'privacy')])
 for j,(u,v,w)in enumerate(h.a.TERRACES):balcony(h,str(j),'S',-4.947,u,v,w,['bars','breeze','apron'][(i+j)%3])
 m=side_axis(h.part('Balcony.Return','wall',src='ORTHO RES'),'S',-4.947)
 m.box(.109,.257,0,.734,0,H,'clay')
 for z in np.arange(.107,H-.07,.168):m.box(.118,.249,.734,1.04,z,z+.097,'cap')
 m.box(.118,.249,1.04,1.108,0,H,'band')
 m.box(.091,.278,0,1.119,H,H+.016,'sill')
 if i!=1:planter(h,'W',-3.227,-5.565)
 if not i:
  q('WL',laundry,-.329,-4.951,180)
  drying(h,'E','S',-4.947,3.614,1.06,col='mint')
 elif i==1:drying(h,'W','S',-4.947,-3.161,1.11,col='linen')
 else:
  q('EL',laundry,.772,-4.95,180)
  planter(h,'E',3.541,-5.537)
 facade(h,'W',-4.7,4.7,-9.4765,.247,H,[opening(-2.172,1.052,1.38,.869,'vent'),opening(-.268,1.031,1.083,1.261,'sash',2,'m'),opening(2.432,1.744,1.082,1.257,'sash',3,'h')])
 facade(h,'E',-4.7,4.7,9.4765,.247,H,[opening(-2.844,.81,1.433,.891,'privacy'),opening(-.337,.931,1.087,1.266,'sash',2,'g'),opening(1.442,.998,.938,1.35,'sash',2,'hm')])
 if i:condenser(h,'WN','W',-9.6,2.822,.304)
 if i!=1:condenser(h,'WS','S',-4.947,-4.924,.227)
 if i!=2:condenser(h,'EM','S',-4.947,5.802,.253)
 if i==1:condenser(h,'EW','E',9.6,1.646,.262)
def divide(h,H):
 partition(h,'West.Entry','Y',-.889,.087,4.70,H,[door(4.04,1.015,1)],-1)
 partition(h,'East.Entry','Y',2.057,.087,4.7,H,[door(4.04,1.028,1)],1)
 partition(h,'Return','X',.017,-.959,2.127,H)
 partition(h,'SouthSplit','Y',.187,-4.7,-.053,H)
 # The two baths are diagonally opposed on independent stacks.
 partition(h,'West.N','X',.450,-9.353,-2.349,H,[door(-5.969,.986,1),door(-3.749,.929,-1)],1)
 partition(h,'BathWall','Y',-5.057,.52,4.7,H);partition(h,'Vestibule','Y',-2.419,.52,4.7,H)
 partition(h,'East.N','X',.403,3.654,9.353,H,[door(5.035,.956,1),door(7.316,.966,-1)],1)
 partition(h,'StudySide','Y',6.368,.473,4.7,H);partition(h,'KitchenSide','Y',3.724,.473,4.7,H)
 partition(h,'West.S','X',-1.226,-9.353,.117,H,[door(-7.163,.962,1),door(-4.248,.972,1),door(-.718,1.051,1)],-1)
 partition(h,'East.S','X',-1.156,.257,9.353,H,[door(1.099,1.039,-1),door(4.796,.981,-1),door(8.37,.923,-1)],-1)
 for k,x,y in [('Kitchen',-6.318,-1.296),('Reading',-3.499,-1.296),('Bedroom',4.043,-1.226),('Shower',7.21,-1.226)]:partition(h,k,'Y',x,-4.70,y,H)
def furnish(q,i,H):
 light_list(q,H,[('WN',-7.377,2.479),('WH',-3.788,2.454),('WK',-7.789,-2.993),('WM',-4.936,-3.284),('WL',-1.644,-3.021),
                 ('EK',5.139,2.994),('EW',7.901,2.434),('EL',2.121,-2.938),('EM',5.71,-2.979),('EH',8.331,-3.116)])
 q('WN',bed,-7.828,4.668,180,1.577,['olive','mint','rose'][i],1)
 q('WN',wardrobe,-8.363,.53,0,1.597,'teak')
 q('WN',desk,-5.143,3.28,90,1.414,'oak',False)
 q('WN',wall_shelf,-5.126,3.293,90,1.198,1.503)
 q('WN',split,-9.351,1.007,-90,2.238)
 q.curtain('WN',-7.281,4.7,2.103,180,.243,1.108)
 q('WH',wash,-2.492,1.331,90);q('WH',toilet,-2.492,2.819,90);q('WH',shower,-4.983,4.126,-90)
 q('WH',towel,-4.987,2.221,-90)
 q('WK',kitchen,-9.35,-1.402,-90,2.419,False)
 q('WK',fridge,-6.821,-4.626);q('WK',power,-6.392,-3.201,90,1.291)
 q('WK',wall_shelf,-6.39,-3.146,90,.961,1.394)
 q('WM',bed,-5.016,-4.667,0,1.368,['wool','blue','mint'][i],-1)
 q('WM',wardrobe,-5.546,-1.312,180,1.156)
 q('WM',framed,-3.571,-3.37,90);q('WM',split,-3.569,-3.73,90,2.153)
 q.curtain('WM',-4.899,-4.70,1.782,0,.194,1.043)
 q('WL',couch,-3.405,-3.105,-90,['rose','wool','mint'][i],1.824)
 q('WL',tv,.091,-3.441,90,1.154)
 q('WL',skirting,-3.427,-3.014,-90,3.346,H)
 q('WL',art,-3.429,-3.105,-90);q('WL',split,-3.426,-2.158,-90,2.238)
 q('WL',switch,-3.429,-1.681,-90);q('WL',wall_shelf,-2.217,-1.296,180,1.28,1.367)
 q.curtain('WL',-1.641,-4.70,1.795)
 q('EK',kitchen,3.797,4.579,-90,2.451)
 q('EK',fridge,5.886,4.658,180)
 q('EK',power,6.296,2.995,90,1.13)
 q('EW',desk,7.93,4.478,180,1.707,'walnut',True)
 q('EW',bookcase,9.332,2.746,90,1.893,i+5)
 q('EW',reading,8.59,1.217,15,'blue')
 q('EW',kitrobe,6.467,2.878,-90,1.373)
 q('EW',art,6.439,2.711,-90);q('EW',power,9.349,3.914,90,.45)
 q('EW',split,6.439,3.688,-90,2.19)
 q.curtain('EW',7.856,4.7,2.03,180,.284,1.021)
 q('EL',couch,3.946,-3.107,90,['mint','linen','olive'][i],1.826)
 q('EL',tv,.272,-3.289,-90,1.139);q('EL',wall_shelf,2.765,-1.225,180,1.261,1.52)
 q('EL',art,3.972,-3.101,90);q('EL',split,3.972,-2.153,90,2.152)
 q('EL',skirting,3.972,-2.941,90,3.396,H)
 q('EL',power,3.971,-1.523,90,.371)
 q.curtain('EL',2.163,-4.7,1.824)
 q('EM',bed,5.788,-4.687,0,1.442,'mint' if i<2 else 'blue',-1)
 q('EM',wardrobe,6.337,-1.236,180,1.363)
 q('EM',framed,4.114,-3.698,-90);q.curtain('EM',5.634,-4.70,1.687,0,.209,1.14)
 q('EH',wash,9.35,-1.896,90);q('EH',toilet,7.283,-2.96,-90);q('EH',shower,9.347,-4.113,90)
 q('EH',towel,7.281,-4.049,-90)
def walk(q):
 w=[(.584,4.04),(-1.662,4.04),(-1.662,-.59)]
 e=[(.584,4.04),(2.872,4.04),(2.872,-.59)]
 for k,x,y in [('WN',-5.969,1.768),('WH',-3.749,1.626),('WK',-7.163,-2.424),('WM',-4.248,-2.276),('WL',-.718,-2.304)]:q.path(k,w+[(x,-.59),(x,y)])
 for k,x,y in [('EK',5.035,1.714),('EW',7.316,1.686),('EL',1.099,-2.484),('EM',4.796,-2.239),('EH',8.37,-2.301)]:q.path(k,e+[(x,-.59),(x,y)])
 q.path('WL.terrace',[(-.718,-2.304),(-.919,-3.63),(-1.641,-4.146),(-1.641,-5.424)])
 q.path('EL.terrace',[(1.099,-2.484),(1.412,-3.799),(2.163,-4.241),(2.163,-5.383)])
def build():
 h=House(57);entrance(h)
 for key,s,c,x in [('WN','N',4.947,-9.176),('EN','N',4.947,9.157),('ES','S',-4.947,9.162),('WS','S',-4.947,-9.089)]:
  leader(h,key,s,c,x,h.Z-.455,h.s.z(x,c))
 conduit(h,'Edge','S',-4.947,-3.945,h.Z-.693,h.z+.255)
 for i in range(3):
  q,H=begin_level(h,i);frontage(h,q,i,H);divide(h,H);furnish(q,i,H);walk(q);landing(q)
 to_roof(h);roof_access(h,2.62,(-.241,.569),'W',.742,'pebble')
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 m=h.part('Bright.RoofStrip','roof',src='ORTHO B21')
 for x in [1.202,2.867,4.536]:
  for y in [-1.589,-.279]:
   m.cube(x,y,0,.201,.204,.148,'cap')
   m.cube(x,y,.148,.068,.068,1.087 if y<-.5 else 1.274,'steel')
  m.tube((x,-1.643,1.235),(x,-.196,1.422),.042,'green')
 for j in range(13):
  x=1.014+j*.298;y0=-1.731;y1=-.163
  m.bands([[(x,y0,1.267),(x+.284,y0,1.267),(x+.284,y1,1.47),(x,y1,1.47)],[(x,y0,1.309),(x+.284,y0,1.309),(x+.284,y1,1.512),(x,y1,1.512)]],'frame')
 m.box(1.0,4.91,-1.768,-1.72,1.199,1.312,'frame')
 # Battens crossing every panel at their true incline.
 for y,z in [(-1.533,1.267),(-.359,1.414)]:m.cube(2.97,y,z-.054,3.94,.062,.083,'steel')
 for x,y,z in [(-7.217,3.91,.551),(-5.186,3.951,.372),(8.179,-3.981,.427),(8.613,-3.981,.391)]:vent(m,x,y,z)
 drainage(h,[(-9.295,9.219,-4.595,-4.487),(-9.289,-1.017,4.506,4.589)],[(9.191,-4.599),(-9.165,4.604)])
 h.flush()
if __name__=='__main__':build()

