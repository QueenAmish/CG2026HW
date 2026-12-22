"""Room-scale editable furnishings. Each landing is supplied by the building drawing."""
from craft import *
import pipes as fab
def piece(h,room,key,x,y,angle=0,equipment=False):
 rid=h.name+'.'+h.stamp+'.'+room
 src={112:'STAFF RES DES',87:'DEPT DES',100:'ALBUM DES'}[h.n]
 return h.part(room+'.'+key,'equipment' if equipment else 'furniture',room=rid,outer=False,src=src).oriented(x,y,0,angle)
def legs(m,w,d,z,h,rr=.046,k='teak'):
 for x in [-w/2,w/2]:
  for y in [-d/2,d/2]:m.cube(x,y,z,rr,rr,h,k)
def chair(m,k='mint'):
 legs(m,.376,.343,0,.409,.038)
 m.roundbox(-.232,.232,-.216,.216,.409,.465,k,.026,2)
 for x in [-.193,.193]:m.cube(x,-.181,.465,.036,.055,.386,'teak')
 m.roundbox(-.213,.213,-.228,-.132,.645,.862,'oak',.036,2)
def desk(m,w=1.31,col='teak',computer=True):
 m.box(-w/2,w/2,0,.61,.716,.766,col)
 for x in [-w*.5+.049,w*.5-.049]:m.cube(x,.304,0,.058,.544,.716,'oak')
 m.box(-w/2+.08,w/2-.08,.029,.07,.31,.689,col)
 m.cube(w/2-.194,.385,.528,.272,.436,.188,'birch')
 m.cube(w/2-.194,.608,.59,.107,.029,.026,'bronze')
 m.box(-.33,-.04,.23,.44,.766,.783,'paper')
 if computer:
  m.cube(-.087,.136,.766,.231,.15,.019,'steel')
  m.cube(-.087,.136,.785,.057,.05,.11,'rubber')
  m.soft(-.363,.19,.103,.15,.889,1.224,'rubber',.012)
  m.box(-.344,.171,.15,.158,.91,1.205,'glass')
  m.cube(-.049,.484,.766,.435,.133,.025,'frame')
  m.cube(.254,.454,.766,.056,.099,.029,'iron')
 m.cube(-w/2+.144,.104,.766,.139,.108,.031,'green')
 m.tube((-w/2+.143,.105,.793),(-w/2+.143,.105,.822),.026,'bronze',16)
 fab.tube(m,[(-w/2+.143,.105,.807),(-w/2+.181,.144,1.201),(-w/2+.283,.273,1.25)],.014,'steel',bend=.054,n=16,name='desk-lamp-arm')
 m.tube((-w/2+.283,.273,1.272),(-w/2+.283,.273,1.228),.031,'bronze',18)
 m.tube((-w/2+.283,.273,1.239),(-w/2+.249,.296,1.122),.043,'green',18,.097)
 chair(m.oriented(-.055,1.04,angle=180),'mint'if computer else'rose')
def bookcase(m,w=1.12,alt=0,rows=5):
 height=.08+.372*rows
 m.box(-w/2,w/2,0,.038,0,height,'teak')
 for x in [-w/2,w/2-.044]:m.box(x,x+.044,.038,.315,0,height,'oak')
 for i in range(rows+1):
  z=.037+.372*i;m.box(-w/2+.044,w/2-.044,.038,.325,z,z+.038,'oak')
  if i==rows:continue
  x=-w/2+.056
  for j in range(int(w/.075)):
   if (i+alt+j)%11==0:x+=.087
   bw=.036+.011*((i*3+j*7+alt)%5)
   if x+bw>=w/2-.059:break
   H=.211+.018*((j*5+i+alt)%6);k=['book','book2','book3','linen','green','walnut'][(j*5+i+alt)%6]
   m.box(x,x+bw,.068,.257,z+.038,z+.038+H,k)
   if j%3==0:m.box(x+.006,x+bw-.006,.257,.263,z+.084,z+.094,'paper')
   x+=bw+.005
def wardrobe(m,w=1.24,col='oak'):
 m.box(-w/2+.07,w/2-.07,.04,.492,0,.08,'walnut')
 m.box(-w/2,w/2,0,.511,.08,2.02,col)
 for u in [-1,1]:
  m.box(u*.005,u*(w/2-.035),.511,.544,.139,1.964,'birch'if col=='oak'else'oak')
  m.box(u*.057,u*.073,.544,.574,.906,1.15,'bronze')
 m.box(-w/2-.013,w/2+.013,-.012,.561,2.02,2.059,col)
def bed(m,w=1.46,col='mint',side=-1):
 a=w/2
 legs(m.offset(y=1.065),w-.14,1.832,0,.208,.069)
 m.soft(-a,a,.064,2.078,.19,.334,'walnut',.029)
 m.soft(-a-.027,a+.027,.0,.073,0,.93,'oak',.035)
 m.soft(-a+.024,a-.024,.08,2.044,.334,.525,'linen',.055)
 m.soft(-a+.013,a-.013,.715,2.047,.525,.62,col,.071)
 m.soft(-a+.018,a-.018,.629,.892,.604,.645,'paper',.042)
 for i in [-1,1]if w>=1.36 else[0]:
  hw=.29 if i else .351;x=i*w*.221
  m.oriented(x,.359,.0,-4 if i==1 else 2).roundbox(-hw,hw,-.174,.174,.52,.666,'paper',.072,3,.013)
 if side:
  x=(a+.281)*side
  m.cube(x,.241,0,.393,.395,.076,'walnut')
  m.cube(x,.241,.076,.441,.432,.394,'oak')
  for z in [.091,.28]:
   m.cube(x,.47,z,.408,.026,.169,'birch')
   m.cube(x,.496,z+.068,.097,.027,.021,'bronze')
  m.cube(x,.24,.47,.468,.46,.038,'teak')
  m.spindle(x,.244,[(.084,.508),(.094,.518),(.024,.551),(.023,.713)],'bronze')
  m.spindle(x,.244,[(.119,.711),(.071,.872)],'lamp')
def couch(m,col='olive',width=1.895,table=True):
 a=width/2;legs(m.offset(y=.398),width-.20,.541,0,.102,.07,'walnut')
 m.roundbox(-a,a,.055,.806,.102,.30,'wool',.048,2)
 for x in [-a,a-.157]:m.roundbox(x,x+.157,.029,.795,.29,.612,col,.068)
 for u in [-1,1]:
  lo,hi=sorted([u*.008,u*(a-.157)])
  m.roundbox(lo,hi,.208,.792,.30,.465,col,.069,3,.008)
  m.roundbox(lo,hi,.045,.241,.299,.867,col,.086,3,.012)
  for t in [.26,.74]:
   m.tube((lo+(hi-lo)*t,.246,.643),(lo+(hi-lo)*t,.257,.643),.017,'wool')
 m.oriented(-a+.364,.347,.45,-8).roundbox(-.175,.175,-.082,.082,0,.354,'linen',.081,4,.012)
 m.oriented(a-.421,.356,.455,7).roundbox(-.203,.203,-.092,.092,0,.309,'rose' if col!='rose'else'mint',.073,4,.012)
 if table:
  m0=m.offset(y=1.464)
  legs(m0,.89,.411,0,.365,.041,'walnut')
  m0.roundbox(-.537,.537,-.266,.266,.365,.412,'oak',.026,2)
  m0.cube(-.21,.028,.412,.235,.296,.037,'book2')
  q=m0.oriented(-.21,.021,.449,11)
  q.cube(0,0,0,.22,.288,.023,'paper');q.cube(0,0,.023,.227,.294,.006,'book')
  for y in [.018,.044,.07]:q.cube(0,y,.029,.138,.012,.002,'letter')
  m0.spindle(.262,-.04,[(.123,.412),(.153,.453),(.141,.454),(.116,.423)],'china',12)
def tv(m,w=1.403):
 m.cube(0,.224,0,w-.162,.346,.104,'teak')
 m.cube(0,.218,.104,w,.427,.326,'oak')
 for u in [-1,1]:m.cube(u*w/4,.446,.132,w/2-.019,.032,.267,'birch')
 m.cube(0,.24,.43,.439,.186,.035,'iron');m.cube(0,.196,.465,.108,.079,.111,'rubber')
 m.soft(-.545,.545,.155,.222,.559,1.19,'rubber',.014)
 m.box(-.524,.524,.222,.228,.586,1.164,'glass')
def dining(m,chairs=2):
 legs(m,.93,.574,0,.703,.047)
 m.soft(-.540,.540,-.359,.359,.703,.75,'birch')
 for sign in [-1,1]:
  chair(m.oriented(0,.635*sign,angle=180 if sign>0 else 0),'wool')
  if chairs==4:chair(m.oriented(.831*sign,0,angle=90*sign),'mint')
  m.spindle(.00,sign*.209,[(.085,.75),(.121,.763),(.093,.77)],'china',12)
 m.spindle(.285,0,[(.046,.75),(.058,.847),(.029,.919)],'mint')
def sink(m,w=.57,z=.86):
 # Four ceramic sides, a recessed basin, running rim and brass mixer.
 a=w/2
 m.box(-a,a,.135,.506,z-.173,z-.154,'sink')
 for x in [-a,a-.028]:m.box(x,x+.028,.135,.506,z-.154,z+.006,'sink')
 for y in [.135,.478]:m.box(-a+.028,a-.028,y,y+.028,z-.154,z+.006,'sink')
 m.tube((0,.325,z-.154),(0,.325,z-.146),.036,'shade')
 for x in [-.016,0,.016]:m.box(x-.003,x+.003,.306,.341,z-.146,z-.143,'steel')
 m.tube((0,.325,z-.164),(0,.325,z-.204),.043,'steel',18)
 fab.tube(m,[(0,.325,z-.19),(0,.325,z-.317),(0,.05,z-.317)],.034,'pipe',bend=.055,n=16,name='waste-bend')
 m.tube((0,.00,z-.317),(0,.068,z-.317),.042,'steel',18)
 m.tube((0,.082,z-.004),(0,.082,z+.032),.031,'steel',18)
 fab.tube(m,[(0,.082,z+.021),(0,.082,z+.211),(0,.239,z+.211),(0,.239,z+.151)],.017,'steel',bend=.043,n=18,name='mixer-spout')
 m.tube((0,.239,z+.163),(0,.239,z+.137),.021,'steel',18)
 m.tube((0,.239,z+.14),(0,.239,z+.135),.014,'shade',18)
 m.tube((0,.082,z+.051),(0,.082,z+.101),.023,'steel',18)
 for side in [-1,1]:fab.tube(m,[(side*.013,.082,z+.076),(side*.076,.082,z+.076)],.012,'steel',n=12,cap=(False,True),name='lever')
def kitchen(m,width=2.43,upper=True):
 m.box(0,width,.056,.508,0,.096,'green')
 m.box(0,width,.033,.539,.096,.645,'frame')
 for x,X in [(0,.128),(.706,width)]:m.box(x,X,.033,.539,.645,.805,'frame')
 m.box(.128,.706,.033,.126,.645,.805,'frame')
 m.box(.128,.706,.515,.539,.645,.805,'frame')
 for j in range(5):
  x=width*j/5
  m.box(x+.007,x+width/5-.007,.539,.577,.115,.805,'mint')
  m.box(x+.1,x+width/5-.117,.577,.603,.693,.716,'steel')
 # top cut out around sink
 m.box(0,.131,.0,.622,.805,.86,'stone')
 m.box(.701,width,.0,.622,.805,.86,'stone')
 for a,b in [(.0,.135),(.506,.622)]:m.box(.131,.701,a,b,.805,.86,'stone')
 sink(m.offset(x=.416))
 k=width-.51
 m.box(k-.402,k+.398,.094,.517,.86,.889,'shade')
 for u in [-.19,.19]:
  m.tube((k+u,.313,.889),(k+u,.313,.906),.125,'steel',12)
  m.loop(k+u,.313,.906,.103,.018,'rubber',12)
  m.tube((k+u,.313,.906),(k+u,.313,.916),.062,'iron',10)
 m.box(k-.43,k+.43,0,.454,1.70,1.794,'sink')
 m.box(k-.284,k+.284,0,.334,1.794,2.054,'steel')
 m.box(k-.125,k+.125,.042,.295,2.054,2.477,'steel')
 m.box(k-.104,k+.104,0,.044,2.271,2.476,'steel')
 m.spindle(k-.597,.181,[(.058,.86),(.062,.98),(.045,.998),(.045,1.026)],'green')
 m.tube((k-.597,.181,1.026),(k-.597,.181,1.051),.048,'bronze')
 m.spindle(k-.798,.177,[(.048,.86),(.052,.96),(.038,.99)],'china')
 m.box(.79,1.04,.224,.463,.860,.884,'birch')
 if not upper:return
 m.box(.026,k-.48,.0,.321,1.55,2.299,'frame')
 for j in range(2):
  a=.031+(k-.509)*j*.5;m.box(a,a+(k-.509)*.5-.01,.321,.35,1.574,2.284,'mint')
  m.cube(a+(k-.509)*.25,.362,1.625,.127,.026,.019,'steel')
def fridge(m):
 m.cube(0,.332,0,.58,.493,.055,'rubber')
 m.soft(-.317,.317,.031,.595,.055,1.748,'ac',.029)
 for z,Z in [(.076,.673),(.686,1.737)]:
  m.soft(-.308,.308,.595,.649,z,Z,'frame',.02)
  m.cube(-.241,.664,z+.124,.036,.061,.295,'steel')
def wash(m):
 m.cube(0,.24,0,.584,.419,.124,'iron')
 m.cube(0,.248,.124,.695,.47,.519,'mint')
 m.cube(0,.49,.174,.660,.028,.441,'frame')
 for a,b in [(-.397,-.285),(.285,.397)]:m.box(a,b,0,.571,.643,.81,'tile')
 for y,Y in [(.0,.135),(.506,.571)]:m.box(-.285,.285,y,Y,.643,.81,'tile')
 sink(m,z=.81)
 m.cube(0,.004,1.22,.634,.008,.621,'steel')
 m.cube(0,.032,1.13,.724,.057,.871,'frame')
 m.cube(0,.064,1.151,.663,.015,.829,'glass')
def toilet(m):
 m.roundbox(-.122,.122,.054,.406,.0,.224,'china',.066)
 profile=[(.106,.0),(.101,.067),(.089,.139),(.11,.194),(.151,.222),(.184,.268),(.196,.315),(.193,.371),(.178,.376),(.156,.373),(.147,.323),(.096,.281),(.066,.244)]
 start=len(m.data.faces)
 m.spindle(0,.415,profile,'china',24,1.305)
 m.data.smooth.append((start,len(m.data.faces)-2))
 m.loop(0,.415,.376,.195,.032,'frame',24,1.303)
 m.spindle(0,.415,[(.178,.409),(.196,.41),(.197,.426),(.188,.434)],'china',20,1.306)
 m.cube(0,.189,.389,.294,.084,.043,'steel')
 fab.tube(m,[(.145,.008,.166),(.145,.071,.166),(.145,.071,.418)],.014,'pipe',bend=.03,n=14,name='cistern-supply')
 m.tube((.145,0,.166),(.145,.027,.166),.029,'steel',16)
 m.tube((.145,.071,.379),(.145,.071,.431),.026,'steel',16)
 m.roundbox(-.195,.195,.001,.187,.194,.439,'china',.059)
 m.roundbox(-.214,.214,.0,.158,.411,.777,'china',.047)
 m.roundbox(-.229,.229,.0,.166,.777,.811,'frame',.019)
 m.cube(0,.082,.811,.073,.043,.009,'steel')
def shower(m):
 m.cube(0,.464,0,.824,.859,.027,'wet')
 m.box(-.408,.408,.034,.068,.027,.061,'tile')
 for x in [-.14,.14]:
  m.tube((x,0,1.03),(x,.077,1.03),.033,'steel')
  m.tube((x,.077,1.03),(x,.105,1.03),.028,'frame')
 m.cube(.265,.145,.027,.114,.114,.007,'steel')
 for x in [.224,.247,.270,.293]:m.box(x,x+.01,.104,.186,.034,.035,'shade')
 m.tube((-.139,.071,1.03),(.139,.071,1.03),.031,'steel',20)
 for z in [1.03,1.92]:
  m.tube((0,.0,z),(0,.052,z),.023,'steel',16)
  m.tube((0,.071,z-.039),(0,.071,z+.039),.028,'steel',18)
 fab.tube(m,[(0,.071,1.051),(0,.071,2.032),(0,.343,2.032),(0,.343,1.984)],.013,'steel',bend=.042,n=18,name='shower-return')
 m.tube((0,.343,1.998),(0,.343,1.964),.034,'steel',20,.112)
 m.tube((0,.343,1.969),(0,.343,1.958),.11,'shade',20)
 fab.tube(m,[(0,.071,1.011),(0,.071,.923),(0,.198,.923),(0,.198,.864)],.017,'steel',bend=.033,n=16,name='shower-tap')
 m.tube((0,.198,.873),(0,.198,.852),.021,'steel',16)
 for z in [1.03,1.92]:m.tube((0,0,z),(0,.008,z),.045,'steel')
 # Cast elbow and handle, then a glazed soap shelf on two short wall pins.
 for x in [-.302,-.164]:
  m.tube((x,0,1.231),(x,.112,1.231),.016,'steel',12)
  m.cube(x,.076,1.236,.043,.069,.015,'iron')
 m.box(-.361,-.111,.012,.146,1.246,1.261,'wet')
 for x,k in [(-.295,'blue'),(-.197,'green')]:
  m.tube((x,.081,1.261),(x,.081,1.385),.034,k,10)
  m.tube((x,.081,1.385),(x,.081,1.414),.019,'frame',8)
def mailbox(m):
 m.box(-.585,.585,0,.124,.05,.865,'green')
 for j in range(4):
  for i in range(2):
   x=(j-1.5)*.282;z=.094+i*.379
   m.cube(x,.132,z,.271,.023,.368,'frame')
   m.cube(x,.15,z+.282,.201,.019,.035,'iron')
   m.cube(x+.078,.151,z+.092,.024,.019,.024,'bronze')
def ceiling(m,H):
 m.spindle(0,0,[(.185,H-.073),(.214,H-.046),(.209,H)],'frame',18)
 m.spindle(0,0,[(.12,H-.118),(.178,H-.087),(.183,H-.073)],'lamp',18)
def framed(m,size=1):
 m.cube(0,.009,1.29,.692*size,.018,.515*size,'walnut')
 m.cube(0,.025,1.316,.64*size,.018,.454*size,'linen')
 for x,k,z,h in [(-.17,'olive',1.38,.268),(.0,'mint',1.44,.182),(.17,'rose',1.359,.296)]:
  m.cube(x,.037,z,.136,.006,h,k)

def curtain(m,w,col='linen',base=.162,rod=2.529,spread=.284):
 # heading, finials, hanging loops, gathered folds, bottom hem
 a=w*.5
 fab.tube(m,[(-a-.16,.138,rod),(a+.16,.138,rod)],.017,'steel',n=18,name='curtain-rod')
 for side in [-1,1]:
  m.tube((side*(a+.142),.138,rod),(side*(a+.203),.138,rod),.032,'bronze',18)
  xx=side*(a+.097)
  m.tube((xx,0,rod),(xx,.034,rod),.033,'iron',16)
  m.tube((xx-.021,.138,rod),(xx+.021,.138,rod),.025,'steel',16)
  fab.tube(m,[(xx,.018,rod),(xx,.128,rod)],.014,'iron',n=16,name='curtain-stay')
  def panel(h,spread,phase):
   seq=[]
   for j in range(21):
    u=j/20
    x=(a+.093-u*spread)*side;y=.131+.045*sin(u*8*pi+phase)+.014*u
    seq.append((x,y,h+(.009*sin(u*10*pi)if h<.5 else 0)))
   return seq
  rows=[panel(base,spread+.08,.19),panel(base+.047,spread+.072,.158),panel(rod*.445+.555*base,spread-.012,.06),panel(rod-.13,spread,.0),panel(rod-.042,spread,0)]
  for i in range(len(rows)-1):
   main=rows[i];up=rows[i+1];faces=[(j,j+1,j+22,j+21)for j in range(20)]
   m.poly(main+up,faces,col if i else 'wool')
  for j in [1,6,11,16,20]:
   x,y,z=rows[-1][j]
   m.tube((x,y,z),(x,.14,rod+.008),.012,'frame',6)
def power(m,z=.31):
 m.box(-.083,.083,.0,.012,z,z+.081,'frame')
 for x in [-.04,.04]:
  for u in [-1,1]:m.box(x+u*.013-.003,x+u*.013+.003,.012,.015,z+.032,z+.056,'shade')
def split(m,z=2.136):
 m.roundbox(-.456,.456,.008,.207,z,z+.297,'frame',.051,3)
 m.box(-.407,.407,.205,.216,z+.054,z+.118,'shade')
 for h in [.063,.088]:m.box(-.393,.393,.216,.239,z+h,z+h+.009,'ac')
 m.cube(.314,.211,z+.194,.153,.013,.029,'green')
 m.box(-.369,.369,0,.033,z+.021,z+.263,'steel')
 fab.tube(m,[(-.442,.104,z+.074),(-.56,.087,z+.071),(-.56,.021,z+.061)],.020,'pipe',bend=.038,n=16,name='AC-feed')
 m.tube((-.56,.035,z+.061),(-.56,0,z+.061),.026,'steel',16)
def art(m):
 m.cube(0,.026,1.29,1.125,.052,.769,'walnut')
 m.cube(0,.055,1.316,1.068,.015,.713,'paper')
 m.cube(0,.066,1.371,.956,.009,.601,'linen')
 m.tube((.241,.071,1.79),(.241,.077,1.79),.086,'book',18)
 for j,(c,h,col)in enumerate([(-.29,.39,'mint'),(.048,.274,'blue'),(.319,.189,'olive')]):
  q=.078+.007*j;w=.188 if j!=2 else .154
  m.poly([(c-w,q,1.382),(c+w,q,1.382),(c+w*.23,q,1.382+h)],[(0,1,2)],col)
def vase(m,x=0,y=0,z=0):
 q=m.offset(x,y,z)
 q.spindle(0,0,[(.063,0),(.083,.037),(.095,.142),(.096,.161),(.063,.163),(.043,.243)],'mint',12,.94)
 for i in range(7):
  a=i*pi*2/7;dx=cos(a);dy=sin(a)
  q.tube((.014*dx,.014*dy,.242),(.119*dx,.119*dy,.404+.056*cos(3*a)),.004,'green',5)
  q.tube((.11*dx,.11*dy,.379+.056*cos(3*a)),(.15*dx,.15*dy,.43+.056*cos(3*a)),.032,'olive'if i%2 else'rose',6,.017)
def plant(m,x=0,y=0,z=0):
 q=m.offset(x,y,z)
 q.spindle(0,0,[(.093,0),(.122,.184),(.134,.185),(.134,.214),(.104,.214),(.105,.187)],'clay')
 q.tube((0,0,.178),(0,0,.19),.111,'walnut',10)
 for j in range(9):
  a=j*2.39;u=cos(a);v=sin(a);h=.312+.166*cos(2*a)**2;r=.150+.041*sin(3*a);k='green'if j%3 else'olive'
  q.tube((0,0,.19),(r*.48*u,r*.48*v,h),.005,k,5)
  q.poly([(r*.48*u,r*.48*v,h),(.76*r*u-.045*v,.76*r*v+.045*u,h+.067),(.91*r*u,.91*r*v,h+.094),
          (.76*r*u+.045*v,.76*r*v-.045*u,h+.067),(1.36*r*u,1.36*r*v,h+.067)],[(0,1,2),(0,2,3),(1,4,2),(3,2,4)],k)
def wall_shelf(m,w=1.09,z=1.31):
 m.cube(0,.145,z,w,.290,.037,'oak')
 for s in [-1,1]:
  xx=(w*.5-.127)*s;m.cube(xx,.014,z-.18,.034,.028,.18,'iron')
  fab.tube(m,[(xx,.014,z-.157),(xx,.193,z+.012)],.012,'iron',n=12,name='shelf-brace')
 for i in range(5):m.cube(-w*.5+.111+i*.072,.12,z+.037,.069,.189,.196+.028*(i%3),'book'if i%2 else'book2')
 vase(m,.221,.186,z+.037)
def wireless(m):
 m.cube(0,.068,0,.123,.12,.164,'paper')
 for i in range(3):m.cube((i-1)*.024,.129,.068,.008,.005,.011,'green')
def sconces(m,H=1.82):
 m.cube(0,.032,H,.115,.064,.23,'bronze')
 m.tube((0,.064,H+.086),(0,.214,H+.086),.014,'bronze')
 m.spindle(0,.211,[(.081,H+.099),(.097,H+.255)],'lamp',10)

