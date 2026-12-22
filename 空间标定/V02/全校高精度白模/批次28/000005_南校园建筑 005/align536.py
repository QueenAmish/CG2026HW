"""Locked 536 coordinates. XY use the V01 drawing frame, Z is the project display elevation."""
from pathlib import Path
import hashlib,math,json
HERE=Path(__file__).resolve().parent
def load(path):return json.loads((HERE/path).read_text('utf8'))
def write(path,contents):(HERE/path).write_text(json.dumps(contents,ensure_ascii=False,allow_nan=False,indent=2)+'\n','utf8')
def sha(path):
    with open(path,'rb')as h:return hashlib.file_digest(h,'sha256').hexdigest()
C=load('campus_input.json');control=load('底图实读.json')
ID={key:C[key]for key in ('part_id','entity_id','geometry_revision')}
REV='B28-StraightHall-Physics-02'
OX,OY=control['frozen_center'];CS,SN=control['axes'][0];ALPHA=math.atan2(SN,CS)
X,Y=26.35,8.2
T=.405
SURFACE='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
B1,NORTH,FLOOR,F2,F3,ATT=15.465,17.798,18.935,23.035,27.135,31.235
RIDGE=35.56;TOP=36.82;EAVES=30.872
LEVELS={'B1':B1,'L1':FLOOR,'L2':F2,'L3':F3,'ATT':ATT}
def xy(x,y):return [OX+CS*x-SN*y,OY+SN*x+CS*y]
def xyz(x,y,z=0):return [*xy(x,y),z]
def uv(x,y,z=0):return [(x-OX)*CS+(y-OY)*SN,(y-OY)*CS-(x-OX)*SN,z]
def orient(x,y,z):return xyz(x,y,z)
def ring(a,b,c,d):return [xy(x,y)for x,y in [(a,c),(b,c),(b,d),(a,d),(a,c)]]
BODY=ring(-X,X,-Y,Y)
CUT=ring(-X+T/2,X-T/2,-Y+T/2,Y-T/2)
ROOF=ring(-27.938,27.938,-9.826,9.826)
ENTRIES={
 'north':dict(width=6.22,axis=9.962,apron=9.012,wall=Y,z=NORTH,n=4,first=17.378,road=[12.685,12.181,11.459,10.763,10.312]),
 'east':dict(width=2.4,axis=29.486,apron=27.836,wall=X,z=FLOOR,n=6,first=18.123,road=[33.685,33.126,32.701,31.772,30.696,30.179]),
 'west':dict(width=2.246,axis=30.201,apron=27.721,wall=X,z=FLOOR,n=9,first=17.587,road=[38.931,38.321,37.711,36.077,34.755,33.115,31.653,30.725])}
def loc(key,u,v):
    if key=='north':return u,v
    if key=='east':return v,u
    return -v,u
def outline(key):
    d=ENTRIES[key];w=d['width']/2
    if key=='north':return ring(-w,w,Y,d['axis'])
    if key=='east':return ring(X,d['axis'],-w,w)
    return ring(-d['axis'],-X,-w,w)
