"""在本单栋目录执行 Blender -b --factory-startup --disable-autoexec -t 2 -P 本文件。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from placement import *
def elevations(h,q,i,H):
 # At 07:12 this is the partly visible rear building immediately left of 328 in the view.
 g='glide';n=5.43
 north=[door(-7.375,1.859,2,'glassdoor',2.391,g),opening(-4.335,.898,1.274,1.008,'privacy',2,'m'),
  opening(-2.438,.741,1.045,1.246,'sash',1,'mg'),
  door(-.04,1.58,2,'main',2.454)if i==0 else opening(-.04,1.306,1.128,.966,'sash',2,'mg'),
  opening(2.366,.813,.956,1.348,'sash',1,'m'),opening(4.138,.911,1.263,1.004,'privacy',2,'g'),
  door(7.444,1.864,2,'glassdoor',2.391,g)]
 facade(h,'N',-9.55,9.55,5.30,.26,H,north)
 m=side_axis(h.part('NorthReturns','trim',src='B21'),'N',n)
 for x in [-5.288,-1.332,1.168,4.975]:endpier(m,x,H,.186,.069)
 for x in [-4.335,4.138]:
  m.cube(x,.054,.831,1.106,.108,.065,'red')
  for j in range(3):m.cube(x,.037,.93+j*.099,1.05,.074,.036,'clay')
 if i>0:
  m.box(-.878,.794,0,.116,2.098,2.176,'cap')
  for x in [-.769,.684]:bracket(m.offset(x=x,z=2.098),.1,.113,.177)
 for j,(a,b,d)in enumerate(h.a.BACK):
  balcony(h,'service'+str(j),'N',n,a,b,d,'apron'if i==0 or (i==3 and j==0)else 'bars')
  p=a+.082 if not j else b-.082
  # slender upright on the exposed corner, continuous from rail to slab
  m.box(p-.041,p+.041,d-.118,d-.043,1.102,H+.016,'green')
  if i==1+j:drying(h,'N'+str(j),'N',n,b-.472 if j==0 else a+.406,d,col=['olive','rose'][j])
  if (i+2*j)%3==1:planter(h,'N'+str(j),a+.48,n+.443)
 facade(h,'S',-9.55,9.55,-5.30,.26,H,[door(-7.32,1.832,2,'glassdoor',2.414,g if i in[0,2]else''),
  opening(-4.04,1.544,.853,1.525,'sash',2,['mb','m','m','h'][i]),
  opening(-1.396,1.518,.931,1.37,'sash',2,'bg'if not i else'g'),
  opening(2.012,2.548,.674,1.674,'sash',4,['bg','m','m','hg'][i]),
  opening(5.31,1.267,.924,1.425,'sash',2,'bm'if i<2 else'h'),
  door(7.85,1.76,2,'glassdoor',2.39,g if i!=2 else'')])
 for j,(a,b,d)in enumerate(h.a.TERRACES):
  balcony(h,'south'+str(j),'S',-5.43,a,b,d,['breeze','bars','bars','apron'][(i+j)%4])
 if i in [1,3]:drying(h,'SE','S',-5.43,6.43,1.07,col='mint')
 if i in [0,2]:planter(h,'SW',-8.646,-5.946)
 facade(h,'E',-5.17,5.17,9.42,.26,H,[opening(-1.906,1.188,.94,1.375,'sash',2,'hg'),opening(-.329,.829,1.054,1.24,'sash',1,'m'),opening(3.408,1.31,1.177,1.145,'sash',2,'g')])
 facade(h,'W',-5.17,5.17,-9.42,.26,H,[opening(-3.262,1.98,.942,1.37,'sash',3,'bg'if i==0 else'm'),opening(-.139,.764,1.159,1.087,'sash',1,'g'),opening(3.92,.884,1.488,.696,'vent')])
 if i!=2:condenser(h,'EM','E',9.55,-3.603,.21)
 if i:condenser(h,'WM','S',-5.43,-4.136,.164)
 if i!=1:condenser(h,'ES','S',-5.43,5.076,.187)
 if i in [0,3]:condenser(h,'WL','W',-9.55,-3.477,.223)
def structure(h,H):
 partition(h,'StairLeft','Y',-1.56,.413,5.17,H,[door(4.465,1.043,1)],-1)
 partition(h,'StairRight','Y',1.48,.413,5.17,H,[door(4.465,1.037,1)],1)
 partition(h,'StairRear','X',.343,-1.63,1.55,H)
 partition(h,'Party','Y',0,-5.17,.273,H)
 # Slightly offset front walls follow the unequal entrance vestibules.
 partition(h,'W.Service','X',.653,-9.29,-3.11,H,[door(-7.434,.976,1),door(-4.34,.963,-1)],1)
 partition(h,'W.Pantry','Y',-5.58,.723,5.17,H)
 partition(h,'W.Vestibule','Y',-3.18,.723,5.17,H)
 partition(h,'W.Southern','X',-1.054,-9.29,-.07,H,[door(-6.331,1.079,1),door(-3.478,.982,1),door(-1.821,.975,-1)],-1)
 partition(h,'W.Bedside','Y',-5.40,-5.17,-1.124,H);partition(h,'W.Library','Y',-2.74,-5.17,-1.124,H)
 partition(h,'E.Service','X',.413,3.0,9.29,H,[door(4.086,.928,-1),door(6.907,1.035,-1)],1)
 partition(h,'E.Pantry','Y',5.226,.483,5.17,H);partition(h,'E.Vestibule','Y',3.07,.483,5.17,H)
 partition(h,'E.Southern','X',-.986,.07,9.29,H,[door(3.236,1.078,1),door(4.877,.964,-1),door(7.292,.996,-1)],-1)
 for j,x in enumerate([4.16,6.44]):partition(h,'E.Bedside.'+str(j),'Y',x,-5.17,-1.056,H)
def rooms(q,H,i):
 light_list(q,H,[('WK',-7.626,2.94),('WH',-4.35,2.986),('WL',-7.42,-3.116),('WM',-4.111,-3.132),('WS',-1.359,-3.456),('EK',7.169,2.778),('EH',4.096,2.967),('EL',2.13,-3.189),('EW',5.35,-3.079),('EM',7.931,-2.931)])
 q('WK',kitchen,-9.288,4.736,-90,2.34)
 q('WK',fridge,-8.781,.745)
 q('WK',foldtable,-5.652,2.789,90,'blue')
 q('WK',power,-9.29,1.769,-90,1.083)
 q('WH',wash,-3.249,1.56,90);q('WH',shower,-5.502,4.42,-90);q('WH',toilet,-3.249,3.52,90)
 q('WH',towel,-5.509,2.68,-90);q('WH',radiator_tile,-3.25,1.56,90,.97,.966)
 q('WL',couch,-9.266,-3.212,-90,['mint','wool','rose','blue'][i],1.875)
 q('WL',tv,-5.489,-3.219,90,1.34)
 q('WL',lost_books,-8.577,-1.127,180)
 q('WL',power,-5.474,-2.276,90,.43)
 q('WL',split,-5.47,-3.732,90,2.215)
 q('WL',skirting,-5.47,-3.123,90,3.811,H)
 q('WL',switch,-5.47,-2.312,90)
 q.curtain('WL',-7.32,-5.17,1.832)
 q.curtain('WL',-9.29,-3.262,1.98,-90,.213,1.049)
 q('WM',bed,-4.01,-5.156,0,1.421,['wool','blue','mint','rose'][i],-1)
 q('WM',wardrobe,-4.709,-1.142,180,1.137,'teak')
 q('WM',art,-5.328,-2.52,-90)
 q.curtain('WM',-4.04,-5.17,1.544,0,.275,1.023)
 q('WS',desk,-.084,-3.73,90,1.35,'oak',i!=2)
 q('WS',bookcase,-2.649,-3.856,-90,1.493,i)
 q('WS',kitrobe,-.622,-1.143,180,.85)
 q('WS',art,-.07,-2.059,90)
 q.curtain('WS',-1.396,-5.17,1.518,0,.222,.994)
 q('EK',kitchen,9.287,.702,90,2.287)
 q('EK',fridge,5.789,5.077,180)
 q('EK',foldtable,5.305,2.774,-90,'olive')
 q('EK',wall_shelf,5.296,2.774,-90,1.021,1.589)
 q('EH',wash,5.154,1.162,90);q('EH',toilet,5.154,2.676,90);q('EH',shower,3.15,4.378,-90);q('EH',towel,3.14,2.695,-90)
 q('EL',couch,.091,-3.024,-90,['rose','olive','mint','wool'][i],2.037)
 q('EL',tv,4.072,-3.226,90,1.471)
 q('EL',art,.069,-3.019,-90);q('EL',power,.069,-4.275,-90,.451)
 q('EL',skirting,.072,-3.112,-90,4.066,H);q('EL',split,.07,-2.46,-90,2.215)
 q('EL',wall_shelf,1.222,-1.055,180,1.322,1.279)
 q.curtain('EL',2.012,-5.17,2.548,0,.335,.702)
 q('EL',reading,2.961,-4.508,26,'mint')
 q('EW',bed,5.18,-5.139,0,1.086,'mint',1)
 q('EW',kitrobe,5.844,-1.076,180,.806);q('EW',wall_shelf,6.364,-2.284,90,1.403,1.202)
 q.curtain('EW',5.31,-5.17,1.267,0,.209,.997)
 q('EM',bed,9.265,-3.122,90,1.399,'rose' if i==1 else'wool',1)
 q('EM',kitrobe,8.484,-1.073,180,1.22)
 q('EM',split,9.29,-3.7,90,2.173)
 q.curtain('EM',7.85,-5.17,1.76,0,.188,.251)
 if i==0:mailbox(q.h.part('Buzzer','equipment',src='RES').offset(-3.21,5.43,.052))
def walk(q):
 g=4.465
 west=[(-.04,g),(-2.37,g),(-2.37,-.297)]
 east=[(-.04,g),(2.28,g),(2.28,-.297)]
 for k,x,y in [('WK',-7.434,1.655),('WH',-4.34,1.479),('WL',-6.331,-1.89),('WM',-3.478,-1.998),('WS',-1.821,-1.887)]:
  q.path(k,west+[(x,-.297),(x,y)])
 for k,x,y in [('EK',6.907,1.454),('EH',4.086,1.487),('EL',3.236,-1.894),('EW',4.877,-1.941),('EM',7.292,-1.89)]:
  q.path(k,east+[(x,-.297),(x,y)])
 q.path('W.service',[(-7.434,1.655),(-7.375,4.281),(-7.375,5.83)])
 q.path('E.service',[(6.907,1.454),(7.444,1.864),(7.444,5.83)])
 q.path('W.balcony',[(-6.331,-1.89),(-6.321,-4.361),(-7.32,-4.523),(-7.32,-5.884)])
 q.path('E.balcony',[(7.292,-1.89),(7.292,-2.221),(6.861,-2.221),(6.861,-4.362),(7.85,-4.446),(7.85,-5.846)],.18)
def build():
 h=House(54);entrance(h)
 for k,side,c,u in [('SN','E',9.55,4.936),('SS','E',9.55,-4.915),('WS','W',-9.55,-4.86),('WN','W',-9.55,4.814)]:
  leader(h,k,side,c,u,h.Z-.45,h.s.z(c,u))
 conduit(h,'Tower','N',5.43,1.795,h.Z-.426,h.z+.314)
 for i in range(4):
  q,H=begin_level(h,i);elevations(h,q,i,H);structure(h,H);rooms(q,H,i);walk(q);landing(q)
 to_roof(h);roof_access(h,2.606,(.195,.36),'E',.73,'sill')
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 for a,b,d in h.a.BACK:shade_slab(h,a,b,d,'N')
 m=h.part('WestServiceHood','roof',src='ORTHO B21')
 for x in [-8.711,-6.336]:
  for y in [4.305,4.962]:m.cube(x,y,0,.078,.078,.922,'green')
 m.box(-8.862,-6.205,4.145,5.069,.922,.983,'frame')
 for j in range(9):m.cube(-8.77+j*.307,4.612,.983,.032,.921,.025,'steel')
 for x,y,z in [(8.02,-4.769,.481),(-4.37,4.604,.516),(4.297,4.37,.633),(4.8,4.37,.432)]:vent(m,x,y,z)
 drainage(h,[(-8.947,8.926,-5.213,-5.153),(-9.218,-9.127,-5.1,5.166)],[(9.184,-4.773),(-9.137,4.891)])
 h.flush()
if __name__=='__main__':build()

