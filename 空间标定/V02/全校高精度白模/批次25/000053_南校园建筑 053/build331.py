"""原位首栋。先运行 ../magang-courts/site_map.py 与 evidence.py 53。
blender -b -t 2 --factory-startup -P build331.py
"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-courts'))
from roofing import *
from interiors import *
def envelope(h,i,H):
 a=h.a;w,d,t=h.w,h.d,h.t
 north=[opening(-7.42,1.86,.88,1.58,'sash',3,'hm' if i in [0,3] else 'g'),
  opening(-4.49,.79,1.48,.86,'privacy',2),opening(-1.75,1.50,1.06,1.34,'sash',2,'bg' if i==0 else''),
  opening(.42,.78,1.11,1.25,'sash',1,'m'),
  door(2.66,1.48,2,'main',2.45) if i==0 else opening(2.66,1.73,.76,1.61,'sash',3,'mg'),
  opening(7.18,1.82,1.01,1.38,'sash',3,('gb','g','h','mb')[i])]
 facade(h,'N',-w,w,d-t/2,t,H,north)
 south=[opening(-7.20,2.31,.79,1.68,'sash',3,['bh','g','m','hg'][i]),
        opening(-4.04,1.74,.87,1.58,'sash',2,'b' if i<2 else'h'),
        door(-.59,1.77,2,'glassdoor',2.395,'glide'if i!=1 else''),door(3.26,1.82,2,'glassdoor',2.395,'glide'if i%2 else''),
        opening(7.16,2.17,.81,1.66,'sash',3,'b'if i==0 else'mg')]
 facade(h,'S',-w,w,-d+t/2,t,H,south)
 facade(h,'W',-d+t,d-t,-w+t/2,t,H,[opening(-1.71,.965,1.03,1.33,'sash',2,'m'),
  opening(.11,.99,.94,1.43,'sash',2,'g'),opening(2.15,1.074,1.056,1.31,'sash',2,'hg'if i%2 else'b')])
 facade(h,'E',-d+t,d-t,w-t/2,t,H,[opening(-2.077,1.106,1.058,1.299,'sash',2,'hg'),
  opening(1.219,.93,1.47,.82,'privacy',2),opening(2.996,.706,1.68,.55,'vent',1)])
 for j,(u,r,l)in enumerate(a.TERRACES):
  balcony(h,str(j+1),'S',-d,u,r,l,[['apron','bars','breeze','bars'],['breeze','apron','bars','bars']][j][i])
 if i in (1,3):drying(h,'W','S',-d,-2.025,1.03,col='mint' if i==3 else'linen')
 if i in (0,2):drying(h,'E','S',-d,4.553,1.03,col='blue' if i==2 else'linen')
 if i in (0,2,3):
  m=h.part('Terrace.Pots','fixture',src='RES')
  plant(m,-2.123,-5.951)
  if i==2:plant(m,1.874,-5.863)
 # Equipment traced to the appropriate rooms. The exact mountings are inferred.
 if i in [0,1,3]:condenser(h,'study','S',-d,-4.10,.196)
 if i in [1,2,3]:condenser(h,'n-bed','N',d,-7.056,.208)
 if i in [0,2]:condenser(h,'e-bed','E',w,-3.846,.274)
 if i in [0,1,2]:condenser(h,'sw-bed','W',-w,-1.62,.282)
 # Three slender rebates on the landing shaft and two continuous exposed end returns.
 course=h.part('Pilaster','trim',src='B21')
 for x in [1.36,3.96]:
  course.cube(x,d+.034,0,.136,.068,H,'clay')
  for z in [.204,H-.21]:course.cube(x,d+.077,z,.159,.019,.083,'red')
 # Local masonry returns only at the entrance. Staggered stretchers turn the corner.
 if i==0:
  jamb=h.part('Recess.Brickwork','trim')
  for j in range(34):
   for sg in [-1,1]:
    x=2.66+sg*1.09;t=.119 if j%2 else .231
    jamb.cube(x,d+.010,.014+j*.073,t,.02,.062,'red' if j%4 else'clay')
def inside(h,i,H):
 a=h.a
 for rn,cn,t,bounds in a.ROOMS:h.room(rn,cn,t,bounds)
 h.room('H','北梯厅及各户通道','circulation')
 # West flat turns south at the narrow vestibule, its service rooms face north.
 partition(h,'West.Demise','Y',1.16,-5.16,5.16,H,[door(4.456,1.02,1)],-1)
 partition(h,'East.Entry','Y',4.16,.47,5.16,H,[door(4.456,1.02,1)],1)
 partition(h,'Behind.Stairs','X',.40,1.23,4.23,H)
 partition(h,'WN','X',.90,-8.94,-.47,H,[door(-6.31,.967,1),door(-4.42,.936,-1),door(-1.623,.943,-1)],1)
 for j,(x,y)in enumerate([(-5.48,.97),(-3.44,.97),(-.40,.83)]):partition(h,'Service.'+str(j),'Y',x,y,5.16,H)
 partition(h,'WS','X',-.72,-8.94,1.09,H,[door(-6.38,.994,1),door(-3.57,.96,1),door(-.265,1.088,1)],-1)
 for j,x in enumerate([-5.56,-2.64]):partition(h,'WBedrooms.'+str(j),'Y',x,-5.16,-.79,H)
 # East apartment. Wet zone lies against the east wall; stagger its doors off the stair mouth.
 partition(h,'ES','X',-.87,1.23,8.94,H,[door(4.43,1.088,1),door(6.255,.999,-1)],-1)
 partition(h,'BedroomReturn','Y',5.51,-5.16,-.94,H)
 partition(h,'WetDoor','Y',5.64,.33,5.16,H,[door(1.64,.911,1),door(3.789,.935,-1)],1)
 partition(h,'WetSouth','X',.40,5.71,8.94,H)
 partition(h,'WetMiddle','X',2.40,5.71,8.94,H)
 v=['mint','rose','olive','blue']
 def f(r,k,x,y,angle=0,eq=False):return piece(h,r,k,x,y,angle,eq)
 bed(f('WN','Bed',-8.92,3.53,-90),1.42,v[(i+2)%4],1)
 wardrobe(f('WN','Chest',-8.01,1.00),1.278)
 desk(f('WN','WritingTable',-5.57,4.38,90),1.195,computer=i%2==1)
 shower(f('WB','Shower',-5.406,4.60,-90,True))
 wash(f('WB','Washstand',-3.512,1.525,90,True))
 toilet(f('WB','WC',-3.512,3.29,90,True))
 kitchen(f('WK','Counter',-3.367,4.791,-90,True),2.51)
 fridge(f('WK','Cold',-.94,5.14,180,True))
 bed(f('WS','Bed',-8.913,-3.57,-90),1.53,v[i],1)
 wardrobe(f('WS','Chest',-8.051,-.816,180),1.59)
 framed(f('WS','Print',-5.636,-3.772,90))
 desk(f('WW','WritingTable',-5.471,-3.47,-90),1.456)
 bookcase(f('WW','Archive',-2.723,-3.37,90),1.437,i)
 bookcase(f('WW','Catalogue',-4.778,-.80,180),1.067,i+2)
 couch(f('WL','Settee',-2.558,-2.803,-90),v[(i+1)%4])
 tv(f('WL','LowCabinet',1.073,-2.738,90,True))
 m=f('WL','FoldTable',-2.535,-4.567,-90)
 m.box(-.459,.459,0,.557,.697,.742,'oak');m.cube(0,.457,0,.057,.057,.697,'walnut')
 m.cube(0,.052,.41,.756,.057,.287,'teak');chair(m.oriented(0,.865,angle=180),'rose')
 kitchen(f('EK','Counter',8.937,2.566,90,True),2.438,upper=False)
 fridge(f('EK','Cold',6.22,2.493,0,True))
 shower(f('EB','Shower',6.272,.475,0,True));toilet(f('EB','WC',8.936,1.75,90,True));wash(f('EB','Washstand',7.56,.473,0,True))
 couch(f('EL','Settee',1.248,-2.931,-90),v[(i+3)%4])
 tv(f('EL','LowCabinet',5.428,-2.978,90,True),1.30)
 m=f('EL','TeaShelf',1.263,-4.448,-90);m.cube(0,.216,0,.827,.405,.627,'oak')
 m.cube(0,.216,.627,.913,.45,.046,'birch')
 m.spindle(0,.226,[(.068,.673),(.089,.841),(.035,.941)],'china')
 bed(f('ES','Bed',8.923,-3.66,90),1.467,v[(3-i)%4],1)
 wardrobe(f('ES','Chest',8.01,-.966,180),1.491)
 framed(f('ES','Print',5.584,-3.46,-90))
 for rid,cn,t,(x,X,y,Y)in a.ROOMS:ceiling(f(rid,'Light',(x+X)/2,(y+Y)/2,0,True),H)
 for rid,x,y,w,ang in [('WL',-.59,-5.16,1.77,0),('EL',3.26,-5.16,1.82,0),('WS',-7.20,-5.16,2.31,0),('ES',7.16,-5.16,2.17,0),('WW',-4.04,-5.16,1.74,0),('WN',-7.42,5.16,1.86,180)]:
  curtain(f(rid,'Curtain',x,y,ang),w,'linen'if i%2 else'mint',base=.129 if rid in ['EL','WL']else .909,spread=.272+.067*i)
 for rid,x,y,A in [('WL',-2.57,-2.85,-90),('EL',1.23,-2.947,-90)]:
  wall=f(rid,'WallKit',x,y,A,True)
  art(wall);power(wall.offset(x=1.257),.97)
  split(wall.offset(x=-.856),2.225)
  wall.box(-1.834,2.205,0,.019,.0,.095,'oak')
  wall.box(-1.834,2.205,0,.032,H-.059,H,'frame')
  wall.box(-1.834,2.205,.032,.086,H-.028,H,'frame')
 wall_shelf(f('WL','Travel',-2.566,-4.492,-90),.865,1.442)
 m=f('WL','Breakfast',-2.361,-4.319)
 vase(m,0,0,.742)
 m.spindle(.133,-.427,[(.041,.742),(.048,.847),(.039,.847),(.04,.771)],'china')
 m=f('WL','SouthSkirting',-.59,-5.16)
 m.box(-1.96,-.904,0,.019,0,.095,'oak');m.box(.904,1.68,0,.019,0,.095,'oak')
 m.box(-1.96,1.68,0,.081,H-.061,H,'frame')
 wall_shelf(f('EL','Literature',5.44,-4.07,90),.812,1.359)
 for r,x,y,A in [('WN',-8.94,2.424,-90),('WS',-8.94,-3.45,-90),('ES',8.94,-3.86,90),('WW',-5.49,-3.56,-90)]:
  m=f(r,'Power',x,y,A,True);power(m,.643 if r!='WW'else .981)
  if r!='WN':split(m,2.144)
 for r,x,y,A in [('WB',-5.41,2.32,-90),('EB',7.62,2.328,180)]:
  m=f(r,'Towel',x,y,A,True)
  for xx in [-.292,.292]:m.tube((xx,0,1.356),(xx,.12,1.356),.021,'steel')
  m.tube((-.303,.12,1.356),(.303,.12,1.356),.015,'steel')
  m.roundbox(-.197,.185,.103,.161,.799,1.382,'linen',.021,2)
 if not i:mailbox(h.part('Buzzer','equipment',src='RES').offset(.041,5.42,.096))
def circulation(h,i):
 def go(k,pts):h.route(k,[(x,y,h.o)for x,y in pts],.22)
 w=[(2.66,4.456),(1.16,4.456),(.328,4.456),(.328,.02)]
 e=[(2.66,4.456),(4.16,4.456),(4.92,4.456),(4.92,-.235)]
 for key,x,y in [('WN',-6.31,1.67),('WB',-4.42,1.687),('WK',-1.623,1.672),('WS',-6.38,-1.584),('WW',-3.57,-1.52),('WL',-.265,-1.574)]:
  go(key,w+[(x,.02),(x,y)])
 go('EB',e[:3]+[(4.92,1.64),(6.705,1.64)])
 go('EK',e[:3]+[(4.92,3.789),(6.625,3.789)])
 for key,x in [('EL',4.43),('ES',6.255)]:go(key,e+[(x,-.235),(x,-1.804)])
 go('west.loggia',w+[(-.265,.02),(-.265,-4.411),(-.59,-4.411),(-.59,-5.886)])
 go('east.loggia',e+[(4.43,-.235),(4.43,-4.40),(3.26,-4.40),(3.26,-5.895)])
 go('connected.landing',[(1.882,4.32),(2.66,4.456),(3.404,4.43)])
def build():
 h=House(53)
 foundation(h);approach=steps(h)
 h.route('Entry',approach+[(2.66,4.456,h.z),(1.88,4.32,h.z)],level='L1')
 for key,s,c,x in [('NE','N',5.42,8.901),('NW','N',5.42,-8.84),('SW','S',-5.42,-8.823),('SE','S',-5.42,8.825)]:
  leader(h,key,s,c,x,h.Z-.425,h.s.z(x,c))
 for i,height in enumerate(h.a.FLOORS):
  h.stamp=f'L{i+1}';h.o=h.levels[h.stamp]
  slab(h);envelope(h,i,height-.16);inside(h,i,height-.16);stair(h,height);circulation(h,i)
 h.stamp='R';h.o=h.Z
 roof_access(h,2.64,(.429,.463),parapet=.93)
 for a,b,d in h.a.TERRACES:shade_slab(h,a,b,d)
 drainage(h,[(-8.96,8.96,-5.20,-5.107),(-8.95,1.05,5.003,5.10),(4.27,8.95,5.003,5.10)],[(x,y)for x in [-8.816,8.82]for y in [-5.10,5.02]])
 m=h.part('Grouped.Vents','roof',src='ORTHO')
 for x,y,k in [(-8.63,-4.73,.49),(-7.98,-4.77,.69),(-4.796,3.94,.371),(8.553,1.687,.462)]:vent(m,x,y,k)
 h.flush()
if __name__=='__main__':build()

