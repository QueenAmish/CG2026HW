"""Geometry kernel for No.335. Coordinates (u,v,z) are in metres; all z are V01 display heights."""
from pathlib import Path
from math import *
import json, os, random, gzip
from collections import defaultdict
import numpy as np
import shapely as sp
from shapely.geometry import Polygon, LineString, Point, box as rect
from shapely.ops import unary_union
P=Path(__file__).resolve().parent
C=json.loads((P/'campus_input.json').read_text('utf8'))
G=C['frozen_plan']['coordinates'][0]; O=np.array(G[23]); east=np.array(G[22])-O;east/=np.linalg.norm(east)
T=np.array([east,[-east[1],east[0]]])
def to_uv(q):return (np.asarray(q)[...,:2]-O)@T.T
def xyz(q):return [*(np.array(q[:2])@T+O).tolist(),float(q[2])]
F=25.65
Z={'B1':21.55,'L1':F,'K2':27.94,'L2':30.23,'K4':32.36,'L3':34.49,'K6':36.59,'L4':38.69,'K8':40.78,'L5':42.87}
ZP=[F,30.23,34.49,38.69,42.87,47.17]
W,A=18.35,68.50
WALL,BRICK,TRIM,GLASS,METAL,STONE,WOOD,PAPER,PAVE,SOIL,LEAF,IRON,GLAZE,TILE,DARK,BOOK,EDGE,WATER=range(18)
# sRGB reflectances, all neutral. Translucent surfaces are represented separately.
PALETTE=[('Plaster',.878,.87,.843),('Masonry',.773,.752,.72),('Coping',.95,.943,.91),('Glass',.526,.580,.598),('Frame',.378,.407,.418),('Granite',.795,.796,.782),('Timber',.699,.664,.61),('Paper',.967,.963,.945),('Paving',.738,.736,.707),('Grade',.716,.729,.698),('Plant',.524,.569,.533),('Steel',.278,.299,.31),('Enamel',.738,.78,.79),('Roof',.60,.633,.626),('Recess',.407,.424,.431),('Binding',.573,.551,.524),('Joint',.63,.625,.60),('GlassBlock',.76,.8,.805)]
OUT=[(0,0),(26.05,0),(26.05,9.46),(70.52,9.46),(70.52,27.02),(75.22,27.02),(75.22,57.84),(79.40,57.84),(79.40,82.58),(73.4,82.58),(73.4,98.24),(57.5,98.24),(57.5,110.12),(62.98,110.12),(62.98,128.22),(57.56,128.22),(57.56,130.63),(55.69,130.63),(55.69,138.15),(10.75,138.15),(10.75,106.42),(31.4,106.42),(31.4,109.02),(39.08,109.02),(39.08,81.64),(26.9,81.64)]
OUT+=list(map(tuple,to_uv(G[41:29:-1])))
OUT+=[(24.4,68.31),(0,68.31),(0,47.56),(8.23,47.56),(8.23,33.33),(0,33.33)]
COURT=[(24.33,27.9),(28.25,27.9),(28.25,24.82),(61.78,24.82),(61.78,53.52),(43.79,53.52),(43.79,47.57),(24.33,47.57)]
BASE=Polygon(OUT,[COURT]); assert BASE.is_valid
KBOX=rect(.32,48,22.72,67.92)
BBASE=rect(25.0,55.3,58.7,80.6)
# The fifth-floor reading wing stops at its stepped terrace and the lower northern eave.
HIGH=BASE.intersection(unary_union([rect(17.8,105,57.5,127.65),rect(39.08,81.62,57.5,110.12),rect(56.9,82.58,73.4,98.24),rect(39.08,63.4,79.4,82.58),rect(67.8,57.84,79.4,64),rect(63.8,56.5,75.22,63.4)]))
def write_json(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8')
groups={};rooms={};paths=[];contacts=[];controls=[];seats=defaultdict(int);role_records=[];glass_names=[];portal_tests=[];stakes=[];rise=[];targets={};rooms2d={};doors=[];bands={};support_records=[]
def polys(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        if g.area>1e-7:yield sp.orient_polygons(g)
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from polys(p)
def room(i,l,n,use='reading',src='DESIGN',state='documented',bounds=None):
    assert i not in rooms,i
    rooms[i]=dict(id=i,level=l,name=n,use=use,state=state,fixture_ids=[],source_ids=src.split())
    if bounds is not None:rooms[i]['assigned_uv_m']=list(bounds); rooms2d[i]=bounds
    return i
def path(i,l,ps,w=.25,**kw):
    row=dict(id=i,level=l,points=[xyz(p) for p in ps],clearance_m=w,**kw);paths.append(row)
def contact(i,u,v,z):contacts.append({'id':i,'xyz':xyz((u,v,z))})
def anchor(g,i=0):
    controls.append({'component_id':g.id,'vertex_index':i,'expected_xyz':xyz(g.v[i])})
def target(i,eye,look,lens=30,**meta):
    targets[i]=dict(eye=xyz(eye),look=xyz(look),lens=lens,**meta)
def V(x,y,z):return np.array([x,y,z],dtype=float)
def unit(v):return v/np.linalg.norm(v)
def cross(a,b):
    x,y,z=a;u,v,w=b
    return V(y*w-z*v,z*u-x*w,x*v-y*u)
cube_f=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
class Mesh:
    def __init__(self,key,role='wall',source='DESIGN',state=None,walk=None,level='SHELL',rid=None,detail=''):
        assert key not in groups and len(key)<=60,key
        self.id=key;self.v=[];self.f=[];self.m=[];self.splits=[]
        if state is None:state=('inferred' if ('DESIGN' in source or 'EARTH' in source) else 'photo_estimated')
        self.meta=dict(component_id=key,role=role,source_ids_json=json.dumps(source.split(),ensure_ascii=False),evidence_state=state,group=level)
        if walk is None:walk='both' if role in ('floor','stair','site','ramp') else 'obstacle'
        self.meta['walk_role']=walk
        if rid:
            self.meta['room_id']=rid;rooms[rid]['fixture_ids'].append(key)
        if detail:self.meta['detail']=detail
        groups[key]=self
    def add(self,vs,fs,m):
        n=len(self.v);self.v.extend(vs);self.splits.append(n)
        for f in fs:self.f.append(tuple(i+n for i in f));self.m.append(m)
    def box(self,a,b,c,d,e,f,m=WALL):
        x,X=sorted((a,d));y,Y=sorted((b,e));z,Z1=sorted((c,f))
        if X-x<1e-6 or Y-y<1e-6 or Z1-z<1e-6:return
        self.add([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z1),(X,y,Z1),(X,Y,Z1),(x,Y,Z1)],cube_f,m)
    def block(self,x,y,z,w,d,h,m=WALL):self.box(x-w/2,y-d/2,z,x+w/2,y+d/2,z+h,m)
    def prism(self,low,high,m=WALL):
        n=len(low)
        self.add([*low,*high],[tuple(reversed(range(n))),tuple(range(n,2*n)),*((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))],m)
    def footprint(self,pts,z,h,m=WALL):
        if h<=0:return
        area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))
        pts=pts if area>0 else pts[::-1]
        self.prism([(x,y,z) for x,y in pts],[(x,y,z+h) for x,y in pts],m)
    def plate(self,poly,z,h,m=WALL):
        for pp in polys(poly):
            tri=sp.constrained_delaunay_triangles(pp)
            pts=[];look={};fs=[];sides=[]
            def index(p):
                if p not in look:look[p]=len(pts);pts.append(p)
                return look[p]
            for t in tri.geoms:
                q=tuple(index(xy) for xy in list(sp.orient_polygons(t).exterior.coords)[:3]);fs.append(q)
            for ring in [pp.exterior,*pp.interiors]:
                ids=[index(xy) for xy in ring.coords];sides.extend(zip(ids,ids[1:]))
            n=len(pts)
            self.add([(x,y,z) for x,y in pts]+[(x,y,z+h) for x,y in pts],[*(f[::-1] for f in fs),*(tuple(j+n for j in f) for f in fs),*((i,j,j+n,i+n) for i,j in sides)],m)
    def rod(self,a,b,r,m=METAL,n=12,r2=None):
        if r2 is None:r2=r
        a=np.asarray(a,dtype=float);b=np.asarray(b,dtype=float);u=b-a
        if np.linalg.norm(u)<1e-6:return
        u=unit(u);v=unit(cross(u,(0,0,1) if abs(u[2])<.95 else (0,1,0)));w=cross(u,v)
        pts=[v*cos(t*tau/n)+w*sin(t*tau/n) for t in range(n)]
        self.prism([(a+r*p).tolist() for p in pts],[(b+r2*p).tolist() for p in pts],m)
    def cyl(self,x,y,z,r,h,m=METAL,n=16,r2=None):self.rod((x,y,z),(x,y,z+h),r,m,n,r2)
    def beam(self,a,b,w,h=None,m=METAL):
        if h is None:h=w
        x,y,z=a;X,Y,Z1=b;u=V(X-x,Y-y,Z1-z);d=np.linalg.norm(u)
        if d<1e-6:return
        u=u/d
        v=unit(cross(u,(0,0,1) if abs(u[2])<.97 else (0,1,0)));k=cross(u,v)
        d1=v*w*.5;d2=k*h*.5;ps=[-d1-d2,d1-d2,d1+d2,-d1+d2]
        self.prism([(a+p).tolist() for p in ps],[(b+p).tolist() for p in ps],m)
    def wall(self,a,b,z,h,t,m=WALL):
        x,y=a;X,Y=b;dx=X-x;dy=Y-y;d=hypot(dx,dy)
        if d<.0001 or h<.0001:return
        xx=-dy/d*t*.5;yy=dx/d*t*.5
        self.footprint([(x-xx,y-yy),(X-xx,Y-yy),(X+xx,Y+yy),(x+xx,y+yy)],z,h,m)
    def sheet(self,pts,t,m=TILE):
        # Top vertices have varying z; extrusion vertically down.
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1]))<0:pts=pts[::-1]
        self.prism([(x,y,z-t) for x,y,z in pts],pts,m)
    def ellipse(self,x,y,z,rx,ry,rz,m=STONE,n=12,lat=6):
        vs=[(x+rx*cos(a)*cos(t),y+ry*cos(a)*sin(t),z+rz*sin(a)) for a in np.linspace(-1.44,1.44,lat) for t in np.arange(n)*tau/n]
        fs=[tuple(reversed(range(n))),tuple(range((lat-1)*n,lat*n))]
        for i in range(lat-1):
            for j in range(n):
                a=i*n+j;b=i*n+(j+1)%n;fs.append((a,b,b+n,a+n))
        self.add(vs,fs,m)
    def curve(self,ps,r=.02,m=METAL,n=8):
        for a,b in zip(ps,ps[1:]):self.rod(a,b,r,m,n)
def fixture(rid,kind,role='furniture',source=None,state='inferred'):
    return Mesh(rid+'-'+kind,role,source or ' '.join(rooms[rid]['source_ids'])+' DESIGN',state,level=rooms[rid]['level'],rid=rid)
def dump(quick=False):
    import orjson
    keys=('part_id','entity_id','geometry_revision')
    doc={k:C[k] for k in keys};doc.update(dict(design_revision='335-Independent-20261210-R01',coordinates=C['coordinates'],scene='SYSU 335 | Main Library',collection='Campus_Model',name='南校园图书馆',official_building_number='335',frame={'origin_xy':O.tolist(),'axes':T.tolist()},levels=[dict(id=k,floor_z_m=z,state='inferred') for k,z in Z.items()],rooms=list(rooms.values()),paths=paths,control_points=controls,site_contacts=contacts,seat_count_by_room=dict(seats),doorways=doors,portal_tests=portal_tests,stairs=rise,support_tests=support_records,design_notes='Level elevations and stack-to-floor correspondence are inferred. See the source register.',preview=quick))
    write_json(P/'model.json',doc);write_json(P/'views.json',targets)
    records=[];nv=nf=0
    with gzip.open(P/'fabric.ndjson.gz','wb',compresslevel=2) as out:
        for k,g in groups.items():
            if not g.v:raise ValueError('empty '+k)
            vs=np.asarray(g.v,dtype=np.float64);vs[:,:2]=vs[:,:2]@T+O;vs=np.round(vs,6)
            out.write(orjson.dumps([g.meta,vs,g.f,g.m],option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
            nv+=len(g.v);nf+=len(g.f)
    print('335 geometry',len(groups),'objects',nv,'vertices',nf,'faces',len(rooms),'rooms',len(paths),'paths',flush=True)

