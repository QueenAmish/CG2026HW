"""Blender 5.2 -b -t 2 --disable-autoexec -P 本文件，自 V01 实面直接放样。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'magang-neighbours'))
from parts import *
def lower(h):
 q=level(h,'B1')
 base(h,ring(1.46,7.15,-6.79,7.345),15.967,h.o,'EastFloorBed')
 H=h.levels['L1']-h.o-.16
 elevation(h,'Low.S','S',-6.65,1.46,7.15,H,[arch(2.275,.698,1.715,2.296,0,2),arch(3.32,.765,1.715,2.296,0,2),arch(5.613,.813,1.715,2.296,0,2),arch(6.498,.635,1.715,2.296,0,1)],finish='plinth')
 elevation(h,'Low.N','N',7.205,1.46,7.15,H,[arch(2.487,.97,1.721,2.322,0,2),arch(5.603,.934,1.721,2.322,0,2)],finish='plinth')
 elevation(h,'Low.E','E',7.01,-6.51,7.065,H,[arch(y,1.18,1.754,2.348,0,2)for y in [-4.923,-1.026,2.836,5.566]],finish='plinth')
 elevation(h,'Low.W','W',1.60,-6.51,7.065,H,[],finish='plinth')
 partition(h,'Store.Cross','X',-2.326,1.74,6.87,H,[door(5.734,1.024,1)],-1)
 partition(h,'Store.Side','Y',4.523,-2.256,.75,H,[door(-.815,1.023,-1)],-1)
 partition(h,'Lower.Back','X',.82,1.74,4.75,H)
 partition(h,'Lower.Screen','Y',4.68,.89,4.574,H)
 q('A',bookcase,1.761,-.741,-90,1.978,2)
 q('A',kitrobe,3.441,.713,180,1.428)
 q('B',bookcase,2.167,-6.478,0,.774,2,rows=4)
 q('B',bookcase,3.653,-6.478,0,1.904,1,key='Maps',rows=4)
 q('B',bookcase,6.848,-4.857,90,1.87,5,key='Registers',rows=4)
 q('B',bookcase,3.449,-2.416,180,2.985,2,key='Survey')
 q('B',desk,1.748,-4.033,-90,1.864,'teak',False)
 ceiling(q.f('A','Lamp',3.284,-.655,0,True),H);ceiling(q.f('B','Lamp',4.318,-4.235,0,True),H)
 q.path('A',[(3.934,5.33),(5.73,5.33),(5.73,-.815),(3.699,-.815)])
 q.path('B',[(3.934,5.33),(5.734,5.33),(5.734,-3.825)])
 q.path('landing',[(2.425,5.101),(3.934,5.33)])
 seat_core(h,0,8)
def screen(h,H,upper):
 # Two perpendicular verandas in the historic view. Only the upper large opening has a segmental arch.
 south=[arch(-6.684,.903,.287,3.006,.582 if upper else 0,2,True),
  arch(-3.817,4.108,.287,3.01,.574 if upper else 0,4,True),
  arch(-.319,1.747,.287,2.987,.568,3,True)if upper else door(-.319,1.74,2,'glassdoor',2.861,'inside'),
  arch(.925,.438,.287,2.984,0,1,True)]
 west=[arch(-5.813,.937,.287,2.972,.52 if upper else 0,2,True),
       arch(-3.214,3.522,.287,3.012,.58 if upper else 0,4,True)]
 elevation(h,'FrontGallery','S',-6.675,-7.55,1.46,H,south,.23,'red',False)
 elevation(h,'SideGallery','W',-7.435,-6.56,-1.199,H,west,.23,'red',False)
 # Turn the solid head bands round the verges. Perforated spandrel screen and inset medallions.
 band=h.part('Gallery.Caps','trim',src='ALBUM')
 for face,c,L,R in [('S',-6.79,-7.605,1.46),('W',-7.55,-6.79,-1.199)]:
  m=side_axis(band,face,c)
  for l,r in ([(L,-1.19),(.55,R)]if face=='S'and not upper else[(L,R)]):
   m.box(l,r,0,.093,.046,.154,'stone')
  if not upper:
   for l,r in ([(L,-1.19),(.55,R)]if face=='S'else[(L,R)]):m.box(l,r,0,.136,.15,.232,'sill')
  else:m.box(L,R,0,.136,.148,.229,'sill')
  m.box(L,R,0,.067,H-.135,H+.107,'band');m.box(L,R,0,.113,H-.183,H-.135,'cap')
  if not upper:
   # Perforated waist panel. The open quatrefoils sit between continuous upper and lower returns.
   for z0 in [H-.152,H+.101]:m.box(L,R,.061,.146,z0,z0+.039,'sill')
   N=round((R-L)/.344)
   for ix in range(N):
    width=(R-L)/N;x=L+(ix+.5)*width;zz=H-.008
    m.box(x-width*.5,x-width*.5+.019,.083,.134,H-.114,H+.101,'cap')
    p=m.offset(x,.127,zz)
    for j in range(4):
     ang=pi*j/2;ux,uz=cos(ang),sin(ang)
     # Curved leaf rings; each lumen remains open between the mouldings.
     tips=[(ux*(.0615+.0465*cos(t))-uz*.032*sin(t),0,uz*(.0615+.0465*cos(t))+ux*.032*sin(t))for t in np.linspace(0,2*pi,22,endpoint=False)]
     fab.loop(p,tips,.009,'stone',7)
    p.tube((0,-.017,0),(0,.017,0),.021,'cap',12)
    for u in [-1,1]:
     p.tube((u*.108,0,0),(u*width*.497,0,0),.012,'stone',5)
     fab.tube(p,[(u*.058,0,.031),(u*.117,0,.089),(u*width*.494,0,.097)],.009,'cap',bend=.024,n=8,name='flower-return')
  for u in ([-7.389,-5.998,-1.492,.672,1.316]if face=='S'else[-6.406,-5.065,-1.356]):
   m.cube(u,.037,.0,.131,.074,H-.184,'red')
   m.cube(u,.071,H-.265,.208,.126,.082,'cap')
 # Inner walls make the covered gallery a continuous usable through-space.
 elevation(h,'InnerGallery','S',-4.244,-5.338,1.63,H,[arch(-3.313,2.031,.752,2.838,.272,3),door(-.211,1.343,2,'glassdoor',2.746,'glide')],.18,'plaster',False)
 elevation(h,'InnerTurn','W',-5.247,-4.154,-1.199,H,[arch(-2.707,1.866,.856,2.803,.285,3)],.182,'plaster',False)
 if upper:elevation(h,'Return','S',-1.061,-7.55,-5.157,H,[arch(-6.389,1.275,1.164,2.774,.405,2)])
 else:elevation(h,'Annex.Return','S',-1.059,-11.04,-5.157,H,[arch(-9.355,1.882,.99,2.929,.324,3),arch(-6.447,1.174,1.27,2.696,.375,2)])
def outside(h,H,upper):
 screen(h,H,upper)
 elevation(h,'EastPair','S',-6.65,1.46,7.15,H,[arch(3.028,1.347,.826,2.826,.0 if upper else .751,3),arch(5.781,1.362,.826,2.826,0 if upper else .751,3)])
 elevation(h,'Eastern','E',7.01,-6.51,7.065,H,[arch(y,w,.918,2.884,.358 if not upper else .0,b) for y,w,b in [(-4.723,1.545,3),(-1.893,1.474,3),(1.621,1.091,2),(4.31,1.191,2),(6.131,.767,2)]])
 elevation(h,'RearEast','N',7.205,1.46,7.15,H,[arch(2.923,1.562,.88,2.916,.28,3),arch(5.682,1.319,.941,2.737,.0,2)])
 elevation(h,'Offset','W',1.60,5.965,7.065,H,[])
 elevation(h,'North','N',5.825,-7.13,1.46,H,[arch(-5.76,1.747,.893,2.858,.297,3),arch(-2.972,1.549,.893,2.858,.297,3),
    arch(-.056,1.572,.854,2.89,.524,3)if upper else door(-.056,1.632,2,'main',2.957)])
 m=h.part('Corner.Brick','wall',src='CAD')
 quad(m,[(-7.55,5.27),(-7.13,5.965),(-6.83,5.965),(-7.189,5.27)],0,H,'brick')
 elevation(h,'WestStudy','W',-7.41,-.919,5.27,H,[arch(.595,.796,1.706,2.689,.136,2),arch(3.669,1.508,.912,2.846,.0,3)]if upper else[door(3.118,1.056,1,'flat',2.465)],.28)
 if not upper:
  elevation(h,'Annex.W','W',-10.9,-.919,4.99,H,[arch(.44,1.564,.836,2.82,.343,3),arch(3.392,1.464,.855,2.82,.343,3)])
  elevation(h,'Annex.N','N',5.13,-11.04,-7.55,H,[arch(-9.212,1.849,.864,2.837,.402,3)])
 # Real horizontal courses and base return on the exposed east wing.
 k=h.part('Wing.Bond','trim',src='ALBUM')
 for x in (1.758,4.39,6.854):
  for j in range(34):k.cube(x,-6.801,.281+j*.084,.194 if j%2 else .324,.022,.071,'red'if j%3 else'clay')
  if not upper:
   k.cube(x,-6.812,2.963,.242,.044,.235,'stone')
   k.tube((x,-6.837,3.081),(x,-6.866,3.081),.089,'green',8)
 if not upper:
  m=side_axis(k,'N',5.965)
  m.box(-1.176,1.104,0,.753,2.988,3.096,'teak')
  for x in [-1.021,.909]:bracket(m.offset(x=x,z=2.988),.138,.641,.327,'teak')
def inside(h,q,H,i):
 partition(h,'StairWall','Y',1.70,-6.51,5.965,H,[door(-.346,1.178,-1,'flat',2.434),door(5.145,1.017,1,'flat',2.426,'inside'if i else '')],1)
 partition(h,'StairEast','Y',4.68,.891,4.588,H)
 partition(h,'StairBack','X',.82,1.77,6.87,H)
 partition(h,'WestWall','Y',-1.056,-4.154,5.685,H,[door(-1.644,1.06,-1),door(3.304,1.084,1)],-1)
 partition(h,'WestCross','X',1.68,-7.27,-1.126,H)
 partition(h,'WetDoor','Y',-5.227,-.919,1.61,H,[door(.199,.937,1)],-1)
 q('T',wash,-7.27,-.299,-90);q('T',toilet,-7.27,1.037,-90)
 q('T',towel,-6.306,1.61,180)
 q('W',desk,-3.239,-4.062,0,1.438,'teak',bool(i))
 q('W',bookcase,-5.128,-2.707,-90,1.26,i,rows=2)
 q('W',desk,-3.335,1.597,180,1.728,'oak',True,key='writing')
 q('W',art,-1.126,.034,90)
 q('N',desk,-4.505,5.672,180,1.811,'oak',True)
 q('N',bookcase,-6.131,1.764,0,1.66,3)
 q('N',bookcase,-2.736,1.765,0,1.774,5,key='books2')
 q('N',reading,-6.141,4.614,217,'wool')
 q('N',kitrobe,-1.169,4.929,90,1.154)
 if not i:
  q('A',desk,-9.447,4.927,180,1.601,'teak',False)
  q('A',bookcase,-10.673,1.535,-90,1.94,6)
  q('A',wall_shelf,-10.76,3.994,-90,.842,1.376)
  q('A',couch,-8.637,-.884,0,'olive',1.821,False)
  lamp(h,'A',-9.184,2.042,H)
 # Seminar table and individual spindle-backed chairs. Keep door end free.
 m=q.f('E','Table',4.228,-3.221)
 legs(m,1.209,3.856,0,.698,.073,'walnut');m.soft(-.843,.843,-2.146,2.146,.698,.783,'oak')
 for a in [-1,1]:
  for j in range(4):
   C=chair(q.f('E',f'Chair.{a}.{j}',4.228+1.309*a,-4.781+1.009*j,90*a),'olive' if i else'wool')
  chair(q.f('E','End.'+str(a),4.228,-3.221+a*2.588,180 if a>0 else 0),'mint')
 for y in [-1.54,-.501,.627,1.488]:
  for x in [-.581,.573]:m.cube(x,y,.783,.245,.329,.015,'paper');m.cube(x,y+.113,.799,.172,.015,.011,'green')
 # Small teaching relief, free of identifying labels or claims about the actual collection.
 mm=q.f('E','Relief',4.228,-3.241)
 mm.soft(-.358,.358,-.612,.612,.783,.815,'birch',.011)
 mm.box(-.343,.343,-.595,.595,.815,.826,'linen')
 for x,y,r,rows,angle in [(-.083,.263,.208,7,-.3),(.056,-.278,.248,9,.61)]:
  for j in range(rows):
   line=[]
   for t in np.arange(20)*math.tau/20:
    d=r*(1-j/(rows+.2))*(1+.092*cos(3*t+angle)+.053*sin(5*t-angle))
    line.append((x+d*cos(t)+j*.002,y+d*sin(t)*1.15+j*.006))
   quad(mm,line,.826+j*.012,.838+j*.012,('olive','mint','birch','oak')[(j//2)%4])
 for j in range(6):mm.cube(-.276+.037*j,-.545,.826,.035,.009,.004,'paper' if j%2 else 'teak')
 q('E',bookcase,2.452,-6.455,0,1.212,4,rows=2)
 q('E',bookcase,6.094,-6.455,0,1.297,5,key='archive',rows=2)
 q('E',wall_shelf,6.87,-3.291,90,.868,1.42)
 m=q.f('E','Board',4.272,.750,180,True)
 m.cube(0,.033,1.078,3.267,.064,1.639,'teak');m.cube(0,.077,1.142,3.13,.031,1.51,'green')
 m.cube(0,.133,1.071,3.195,.171,.053,'oak')
 for r,x,y in [('W',-3.084,-1.317),('N',-4.119,3.515),('E',4.25,-3.241),('T',-6.207,.513)]:lamp(h,r,x,y,H)
 if i:
  q('Hall',reading,-6.191,-2.044,160,'mint')
  q('Hall',kitrobe,-4.184,-6.351,0,1.518)
 else:
  q('Hall',plant,-6.769,-3.1)
  q('Hall',reading,-6.256,-2.251,155,'rose')
 q.path('E',[(.533,5.145),(.533,-.346),(2.605,-.346)])
 q.path('W',[(.533,.079),(.533,-1.644),(-2.107,-1.644)])
 q.path('T',[(-2.107,-1.644),(-3.792,-1.611),(-3.992,.199),(-6.146,.199)])
 q.path('N',[(.533,5.145),(.533,3.304),(-2.167,3.304)])
 if not i:q.path('A',[(-2.167,3.304),(-6.07,3.304),(-6.526,3.118),(-8.457,3.118)])
 q.path('south_gallery',[(.533,-1.644),(.513,-3.467),(-.211,-3.47),(-.211,-5.446),(-5.924,-5.446)])
 q.path('stair',[(.533,5.145),(2.425,5.101),(3.955,5.211),(5.63,5.145),(5.63,1.584)])
 if not i:q.path('cross',[(-.056,5.116),(.533,5.145),(.533,-1.644),(.533,-3.179),(-.211,-3.483),(-.211,-5.667),(-.319,-5.941)])
def stone_courses(h):
 m=h.batch('Sockle.Courses','trim',src='ALBUM CAD R17')
 for face,c,L,R,skip in [('S',-6.79,-7.55,1.46,[]),('W',-7.55,-6.79,-1.199,[]),('S',-1.199,-11.04,-7.55,[]),('W',-11.04,-1.199,5.27,[]),('N',5.27,-11.04,-7.55,[]),('S',-6.79,1.46,7.15,[(1.84,2.713),(2.829,3.772),(5.109,6.901)]),('E',7.15,-6.79,7.345,[(y-.708,y+.708)for y in [-4.923,-1.026,2.836,5.566]])]:
  q=side_axis(m,face,c)
  for j in range(6):
   z=17.934+j*.173
   for u in np.arange(L-.355*(j%2),R,.716):
    a=max(L,u)+.005;b=min(R,u+.716)-.005
    if b-a<.034:continue
    if j in range(1,5) and any(lo<b and hi>a for lo,hi in skip):continue
    q.box(a,b,0,.022,z,z+.164,'stone'if j%3 else'cap')
   if j==5:q.box(L,R,.021,.056,z+.113,z+.157,'sill')
def lantern(m,x,y):
 m.cube(x,y,2.127,1.011,.921,.726,'red')
 m.cube(x,y,2.853,1.104,.977,.082,'stone')
 for sx in [-1,1]:
  for sy in [-1,1]:m.cube(x+sx*.423,y+sy*.349,2.935,.141,.146,.659,'brick')
  for k in range(5):
   level=2.964+k*.122
   m.cube(x,y+sx*.341,level,.752,.164,.063,'green')
   m.cube(x+sx*.442,y,level,.158,.637,.051,'teak')
  prism(m,[(x-.518,3.575),(x+.518,3.575),(x,3.959)],y+sx*.404,y+sx*.452,'red')
  m.cube(x,y+sx*.449,3.532,1.211,.107,.087,'sill')
  for s in [-1,1]:m.tube((x,y+sx*.513,3.978),(x+s*.674,y+sx*.513,3.549),.057,'glaze',9)
  a=x+sx*.724
  rolled(m,(a,y-.595,3.581),(a,y+.595,3.581),(x,y-.595,4.057),(x,y+.595,4.057),spacing=.126,col='glaze')
 m.tube((x,y-.65,4.088),(x,y+.65,4.088),.086,'patina',10)
def finish(h):
 h.stamp='Roof';h.o=26.046
 m=h.part('Ceiling','roof',src=h.source)
 quad(m,h.surfaces['slabs']['L2']['outline'],0,.161,'band')
 # Eaves bear on a continuous stepped timber plate. The horizontal underside is closed up to the roof bed.
 quad(m,h.surfaces['slabs']['L2']['outline'],.161,.314,'teak')
 m.box(-8.164,7.833,-7.478,7.96,.146,.239,'walnut')
 m.box(-7.544,7.148,-6.778,7.31,.307,.396,'teak')
 m=h.part('Hipped.Tiles','roof',src=h.source);h.witness('Hipped.Tiles')
 hip(m,-8.285,7.956,-7.589,8.08,.319,2.687,-4.272,4.361,.147)
 casing(m,-8.285,7.956,-7.589,8.08,.30)
 for x in [-4.113,4.199]:lantern(m,x,.145)
 m=h.part('Low.Return','roof',src='CAD ORTHO')
 # Match the 160 mm floor zone precisely. This soffit also takes the pendant.
 m.box(-11.04,-7.55,-1.199,5.27,h.levels['L2']-.16-h.o,-3.388,'band')
 rolled(m,(-11.512,-1.681,-3.22),(-11.512,5.802,-3.22),(-7.55,-1.681,-2.51),(-7.55,5.802,-2.51),col='glaze')
 m.box(-11.118,-7.55,-1.236,5.319,-3.388,-3.213,'cap')
 # The slope first meets the top of the cap within its outer overhang.
 # End both closing cheeks at that intersection, without a folded return.
 start=-11.512+(-3.213+3.22+.131)*3.962/.71
 for v in [-1.186,5.156]:prism(m,[(start,-3.213),(-7.55,-3.213),(-7.55,-2.641)],v,v+.106,'brick')
def build():
 h=new(87);mount(h)
 base(h,[(-7.55,-6.79),(1.46,-6.79),(1.46,5.965),(-7.13,5.965),(-7.55,5.27),(-11.04,5.27),(-11.04,-1.199),(-7.55,-1.199)],17.651,h.z)
 stone_courses(h)
 lower(h)
 for i,k in enumerate(['L1','L2']):
  q=level(h,k);H=(22.658-.16-h.o)if not i else(26.046-h.o)
  outside(h,H,i);inside(h,q,H,i)
  if not i:seat_core(h,0,10)
 finish(h);h.flush()
if __name__=='__main__':build()

