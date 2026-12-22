"""Bradley House 324 · world alignment, historically derived single-house geometry parameters."""
from pathlib import Path
import math,json,hashlib
HERE=Path(__file__).resolve().parent
def load(p):return json.loads((HERE/p).read_text(encoding='utf8'))
def write(p,d):(HERE/p).write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def sha(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
C=load('campus_input.json')
ID={k:C[k]for k in ('part_id','entity_id','geometry_revision')}
# R1 defines the original strip, stoops and public routes. R2 refines the same house in place.
REV='B27-Bradley-1927-R2.1'
P=C['frozen_plan']['coordinates'][0][:4]
OX,OY=[sum(p[i]for p in P)/4 for i in range(2)]
ALPHA=math.atan2(P[0][1]-P[1][1],P[0][0]-P[1][0])
CS,SN=math.cos(ALPHA),math.sin(ALPHA)
SURFACE='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
FLOOR=16.63
X=7.36;Y=4.54;V=-3.115;WL=-13.22;WE=-10.02;WA=1.92;WB=4.32
UP=.631;F2=3.36;TH=.305;SERVICE=-11.711
LINK=-8.33
# Main chimney inner face, gable return and wall recess.
CH=6.8505; CH_S=-1.025; CH_N=0.
LIMITS=[(-X,X,-Y,Y),(WL,LINK,-WA,WA),(WL,WE,WA,WB),(LINK,-X,-.81,WA)]
DECK=[(-1.51,1.51,-5.635,-Y),(SERVICE-.793,SERVICE+.793,WB,5.60)]
ROOFS=[(-7.49,7.49,-5.06,4.956),(-13.339,LINK,-2.329,2.329),(-13.61,-9.64,1.93,4.77),(LINK,-X,-1.14,2.19)]
def xyz(x,y,z=0.):return [OX+CS*x-SN*y,OY+SN*x+CS*y,FLOOR+z]
def xy(x,y):return xyz(x,y)[:2]
def coord(x,y,Z):return [*xy(x,y),Z]
def inv(x,y,z=0.):return [(x-OX)*CS+(y-OY)*SN,-(x-OX)*SN+(y-OY)*CS,z-FLOOR]

MAIN=[(-X,-Y),(X,-Y),(X,Y),(-X,Y),(-X,WA),(WE,WA),(WE,WB),(WL,WB),(WL,-WA),(LINK,-WA),(LINK,-.81),(-X,-.81)]

