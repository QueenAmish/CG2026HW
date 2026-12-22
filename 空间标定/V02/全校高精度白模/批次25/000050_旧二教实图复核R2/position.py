"""B25 050 R2. Original source remains fixed. Local east at the azimuth shared with the north frontage of building 336."""
from pathlib import Path
import json,math,hashlib
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'000050_第二教学楼'
def load(p):return json.loads((HERE/p).read_text(encoding='utf-8-sig'))
def write(p,d):(HERE/p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
C=load('campus_input.json')
ID={k:C[k]for k in ('part_id','entity_id','geometry_revision')}
REV='B25-050-LH-R2'
SURFACE='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
P=C['frozen_plan']['coordinates'][0][:4]
RX,RY=[sum(p[i]for p in P)/4 for i in range(2)]
ALPHA=math.atan2(P[1][1]-P[0][1],P[1][0]-P[0][0])
CS,SN=math.cos(ALPHA),math.sin(ALPHA)
DU,DV=-1.05,-.94
OX=RX+CS*DU-SN*DV;OY=RY+SN*DU+CS*DV
BASE=18.94087;FLOOR=19.85
X,Y,T=9.20,9.88,.32
A,B=X-T,Y-T
EW,NS=9.949,11.185
S_EXT=.651;S_LENGTH=7.238
YS=Y+S_EXT
G_WIDTH=1.438
G_EDGE=13.493
Y336=13.6185
WEST_MID,EAST_MID=.947,.634
MAIN,SECOND,SIDE=.839,.817,.898
STAIRS={
 'W':dict(x=-10.383,lower=-1.686,upper=.045,end=1.891,n=7,clear=1.185,wall=X,door=WEST_MID,maxw=1.976),
 'E':dict(x=11.139,lower=-1.939,upper=-.301,end=1.606,n=6,clear=1.366,wall=X,door=EAST_MID,maxw=2.897)}
CROSS=-11.956
GATES={'S-W':(-2.944,-1.,6,1.368),'S-E':(2.653,1.,4,1.368)}
REAR=[(-8.09,1.681),(-5.091,1.91),(-2.123,1.857),(3.866,1.928),(6.719,1.873),(8.727,.952)]
EAST=[(-8.081,1.706),(-5.199,1.931),(-2.346,1.819),(3.286,1.771),(5.936,1.749),(8.371,1.346)]
SOUTH=[(-5.793,1.755),(-2.824,1.798),(2.824,1.798),(5.793,1.755)]
NORTH=[(-7.031,1.726),(7.031,1.726)]
BRACKETS=[-8.917,-6.612,-3.692,-.551,2.386,5.044,7.524,8.992]
TRUSSES=[-9.286,-6.69,-3.758,-.674,2.401,5.163,7.617,9.30]
BANKS=[(-5.854,5),(0,10),(5.854,5)]
STEP_Y=.558
ROWS=[5.707-1.009*i for i in range(5)]+[-.773-1.048*i for i in range(7)]
PASS_Y=3.626
# Geometric aisle minimum is controlled by the actual fold-up desktops, 0.538 m width.
def xyz(x,y,z):return [float(OX+CS*x-SN*y),float(OY+SN*x+CS*y),float(z+FLOOR)]
def xy(x,y):return xyz(x,y,0)[:2]
def coord(a,b,z):return [*xy(a,b),float(z)]
def inv(x,y,z):return [(x-OX)*CS+(y-OY)*SN,-(x-OX)*SN+(y-OY)*CS,z-FLOOR]
def row_banks(row):
 if row==1:return [(-5.126,3),(0,10),(5.126,3)]
 if row>=9:return [(-5.854,5),(0,11),(5.854,5)]
 return list(BANKS)
def seat_points():
 for row,y in enumerate(ROWS,1):
  for bank,(xc,n)in enumerate(row_banks(row),1):
   for j in range(n):yield row,bank,j+1,xc+STEP_Y*(j-(n-1)/2),y
def live_body():
 return [(-X,Y),(X,Y),(X,-Y),(S_LENGTH,-Y),(S_LENGTH,-YS),(-S_LENGTH,-YS),(-S_LENGTH,-Y),(-X,-Y)]
def outline(x,u,y,v):return [(x,y),(u,y),(u,v),(x,v)]
def apron(k):
 d=STAIRS[k];r=d['clear']/2+.117;x=d['x'];lo=d['lower'];y=d['upper'];end=d['end']
 sg=1 if k=='E'else -1
 return [(x+sg*r,lo),(x-sg*r,lo),(x-sg*r,y),(sg*X,y),(sg*X,end),(x+sg*r,end)]
def steps_s(k):
 x,sg,_,w=GATES[k]
 return outline(x,G_WIDTH*sg,CROSS-w/2-.066,CROSS+w/2+.066)
def external_areas():
 return dict(main=live_body(),south_link=outline(-G_WIDTH,G_WIDTH,-YS,-G_EDGE),west_flight=apron('W'),east_flight=apron('E'),south_west=steps_s('S-W'),south_east=steps_s('S-E'),eaves=outline(-EW,EW,-NS,NS))

