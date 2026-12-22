"""346. Site datum held at the V01 barycentre; geometry derived from the two 2021 engineering sheets."""
from pathlib import Path
import math,json,hashlib
HERE=Path(__file__).resolve().parent
def load(p):return json.loads((HERE/p).read_text('utf8'))
def write(p,d):(HERE/p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
C=load('campus_input.json')
ID={k:C[k] for k in ('part_id','entity_id','geometry_revision')}
REV='SC346-2021-CAD-B2B3-R1'
P=C['frozen_plan']['coordinates'][0][:4]
OX,OY=[sum(p[i]for p in P)/4 for i in range(2)]
ALPHA=math.atan2(P[1][1]-P[0][1],P[1][0]-P[0][0])
CS,SN=math.cos(ALPHA),math.sin(ALPHA)
# CAD zero at the western wing's southwestern corner.
DX=18.57550029225898;DY=4.673089641558501
FLOOR=19.065
SURFACE='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
L1,L2,L3=0.,3.62,6.94
T=.30
MAIN=[(0,0),(18.85,0),(18.85,-3.18),(30.75,-3.18),(30.75,13.70),(18.85,13.70),(18.85,8.25),(7.52,8.25),(7.52,6.7),(0,6.7)]
STAIR=(7.68,18.65,8.25,10.95)
PORTAL=13.12
def xyz(x,y,z=0.):
    return [OX+CS*(x-DX)-SN*(y-DY),OY+SN*(x-DX)+CS*(y-DY),FLOOR+z]
def xy(x,y):return xyz(x,y)[:2]
def coord(a,b,z):return [*xy(a,b),z]
def inv(x,y,z=0.):return [(x-OX)*CS+(y-OY)*SN+DX,-(x-OX)*SN+(y-OY)*CS+DY,z-FLOOR]

