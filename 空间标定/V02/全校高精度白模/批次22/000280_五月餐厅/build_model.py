
"""Build the two occupied levels of SYSU South Campus building 107 from D01 evidence."""
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / 'campus_input.json').read_text(encoding='utf-8'))
PLAN = json.loads((ROOT / '骨架与通行草图.json').read_text(encoding='utf-8'))
PART = INPUT['part_id']
ANGLE = math.radians(PLAN['axis_local_x_from_east_deg'])
OX, OY = PLAN['anchor_v01_xy']
CO, SI = math.cos(ANGLE), math.sin(ANGLE)
SHELL = [(x, y) for _, x, y in PLAN['outline_local']]
A, B, C, D, E, F, G, H = SHELL
L1, L2 = [r['floor_z_m'] for r in PLAN['levels']]
TOP = 22.155
SOURCE_PLAN = ('FROZEN-280', 'INFER-280')
SOURCE_FRONT = ('SOHU-2017-FRONT',)
SOURCE_ROOF = ('SAT-G21', 'SAT-E19')
SOURCE_L1 = ('SYSU-2026-KFC', 'P-2026-107', 'INFER-280')
SOURCE_L2 = ('SYSU-NEWSPAPER-L2', 'INFER-280')
SOURCE_OLD_ROOM = ('SOHU-2017-ROOM', 'INFER-280')

with gzip.open(ROOT/'terrain_input.json.gz', 'rt', encoding='utf-8') as stream:
    FROZEN_TERRAIN = json.load(stream)

bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE = bpy.context.scene
SCENE.name = 'SYSU107_Canteen'
SCENE.unit_settings.system = 'METRIC'
SCENE.unit_settings.scale_length = 1.0
SCENE['V01_origin_utm_e_n'] = [INPUT['coordinates']['origin_v01'][key] for key in ('easting_m', 'northing_m')]
SCENE['CRS'] = 'EPSG:32649 / EGM2008'
SCENE['part_id'] = PART
SCENE['entity_id'] = INPUT['entity_id']
SCENE['geometry_revision'] = INPUT['geometry_revision']
SCENE['display_revision'] = '107-R01'

def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group

CAMPUS = collection('Campus_Model', SCENE.collection)
SITE = collection('01  Site and supports', CAMPUS)
WALLS = collection('02  Envelope and openings', CAMPUS)
ENTRY = collection('03  West double canopy and stair', CAMPUS)
ROOF = collection('04  Roof and rainwater', CAMPUS)
ROOMS1 = collection('05  L1 Qinxin dining and kitchen', CAMPUS)
ROOMS2 = collection('06  L2 historical dining reconstruction', CAMPUS)
REFERENCE = collection('Reference only', SCENE.collection)

PALETTE = {
    'plaster': (0.80, 0.79, 0.74, 1),
    'wall': (0.91, 0.895, 0.86, 1),
    'trim': (0.76, 0.76, 0.72, 1),
    'edge': (0.62, 0.65, 0.63, 1),
    'metal': (0.47, 0.51, 0.50, 1),
    'dark': (0.32, 0.36, 0.34, 1),
    'roof': (0.81, 0.83, 0.81, 1),
    'roof_east': (0.75, 0.76, 0.70, 1),
    'canopy': (0.74, 0.83, 0.82, 1),
    'glass': (0.69, 0.77, 0.76, 1),
    'paving': (0.68, 0.68, 0.635, 1),
    'stone': (0.57, 0.58, 0.53, 1),
    'ground': (0.75, 0.765, 0.707, 1),
    'light': (0.98, 0.98, 0.94, 1),
    'floor': (0.865, 0.848, 0.797, 1),
    'seat': (0.67, 0.70, 0.65, 1),
    'fixture': (0.87, 0.87, 0.82, 1),
    'kitchen': (0.74, 0.78, 0.77, 1),
}
MATERIAL = {}
for name, rgb in PALETTE.items():
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgb
    MATERIAL[name] = mat

OBJECTS = {}
CONTROL = []
FIXTURES = defaultdict(list)
OPENINGS = []
STAIR_POINTS = {}
SITE_CHECKS = []
SEATS = defaultdict(int)

def world(xyz):
    x, y, z = xyz
    return (OX + CO*x - SI*y, OY + SI*x + CO*y, z)

def local(xyz):
    x,y,z = xyz
    return (CO*(x-OX) + SI*(y-OY), -SI*(x-OX) + CO*(y-OY), z)

def create(cid, label, vtx, faces, group, role, mat, state, source, walk='', room='', level=''):
    if cid in OBJECTS:
        raise ValueError(f'Duplicate component {cid}')
    verts = [world(v) for v in vtx]
    mesh = bpy.data.meshes.new(cid)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    ob = bpy.data.objects.new(label, mesh)
    group.objects.link(ob)
    ob.data.materials.append(MATERIAL[mat])
    ob['part_id'] = PART
    ob['entity_id'] = INPUT['entity_id']
    ob['geometry_revision'] = INPUT['geometry_revision']
    ob['component_id'] = cid
    ob['role'] = role
    ob['evidence_state'] = state
    ob['source_ids_json'] = json.dumps(source, ensure_ascii=False)
    ob['display_level'] = level
    if walk:
        ob['walk_role'] = walk
    if room:
        ob['room_id'] = room
        FIXTURES[room].append(cid)
    OBJECTS[cid] = (ob, verts)
    return ob

def control(cid, vertex_index):
    _, design = OBJECTS[cid]
    CONTROL.append({'component_id': cid, 'vertex_index': vertex_index, 'expected_xyz': design[vertex_index]})

class Parts:
    """A mesh composed from finite, editable solids in building axes."""
    def __init__(self):
        self.v = []
        self.f = []

    def add(self, vertices, faces):
        offset = len(self.v)
        self.v.extend(tuple(v) for v in vertices)
        self.f.extend(tuple(offset+k for k in face) for face in faces)

    def extrusion(self, lower, upper):
        n = len(lower)
        faces = [tuple(reversed(range(n))), tuple(range(n,2*n))]
        faces.extend((i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n))
        self.add([*lower,*upper], faces)

    def slab(self, xy, low, high):
        bottom = [low(*p) if callable(low) else low for p in xy]
        top = [high(*p) if callable(high) else high for p in xy]
        self.extrusion([(x,y,z) for (x,y),z in zip(xy,bottom)], [(x,y,z) for (x,y),z in zip(xy,top)])

    def block(self, x0, x1, y0, y1, z0, z1):
        if min(x1-x0,y1-y0,z1-z0) <= .0001:
            raise ValueError((x0,x1,y0,y1,z0,z1))
        self.slab([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1)

    def rod(self, start, finish, radius, sides=8):
        p,q = Vector(start),Vector(finish)
        u = (q-p).normalized()
        up = Vector((0,0,1)) if abs(u.z)<.97 else Vector((1,0,0))
        v = u.cross(up).normalized()*radius
        w = u.cross(v)
        ring = [v*math.cos(2*math.pi*i/sides)+w*math.sin(2*math.pi*i/sides) for i in range(sides)]
        self.extrusion([p+r for r in ring],[q+r for r in ring])

    def pipe(self, pts, radius, sides=8):
        for a,b in zip(pts,pts[1:]):
            d=(Vector(b)-Vector(a)).normalized()
            self.rod(Vector(a)-d*.011,Vector(b)+d*.011,radius,sides)

    def finish(self, cid, label, group, role, mat, state='inferred', source=SOURCE_PLAN, walk='', room='', level=''):
        return create(cid,label,self.v,self.f,group,role,mat,state,source,walk,room,level)

def block(cid, label, bounds, group, role='wall', mat='wall', state='inferred', source=SOURCE_PLAN, walk='', room='', level=''):
    p=Parts()
    p.block(*bounds)
    return p.finish(cid,label,group,role,mat,state,source,walk,room,level)

def slab(cid, label, xy, z0, z1, group, role='floor', mat='floor', state='inferred', source=SOURCE_PLAN, walk='support', level=''):
    p=Parts()
    p.slab(xy,z0,z1)
    return p.finish(cid,label,group,role,mat,state,source,walk,level=level)

def metal_assembly(cid, label, lines, radius, group, mat='metal', role='metalwork', state='inferred', source=SOURCE_PLAN, walk='', room='', level=''):
    p=Parts()
    for row in lines:
        p.pipe(row,radius)
    return p.finish(cid,label,group,role,mat,state,source,walk,room,level)

TRIS = []
for face in FROZEN_TERRAIN['faces']:
    for k in range(1,len(face)-1):
        a,b,c = [FROZEN_TERRAIN['vertices'][i] for i in (face[0],face[k],face[k+1])]
        det=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(det)>1e-9:
            TRIS.append((a,b,c,det))

@lru_cache(None)
def terrain_z(x,y):
    X,Y,_=world((x,y,0))
    for a,b,c,det in TRIS:
        pa=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/det
        pb=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/det
        pc=1.0-pa-pb
        if min(pa,pb,pc)>-1e-8:
            return pa*a[2]+pb*b[2]+pc*c[2]
    raise ValueError(f'Terrain coverage at {(x,y)}')

def blend(a,b,value):
    t=max(0.0,min(1.0,(value-a)/(b-a)))
    return t*t*(3-2*t)

def grade(x,y):
    clipped = (1-blend(.71,5.6,abs(x+5.5)))*(1-blend(3.0,4.8,abs(y+4.7)))
    return terrain_z(x,y)*(1-clipped)+15.253*clipped+.005

SITE_GRID = (-11.0,47.0,-29.75,.61)
SITE_NUM = (116,62)
def build_terrain():
    x0,x1,y0,y1=SITE_GRID
    nx,ny=SITE_NUM
    dx,dy=(x1-x0)/nx,(y1-y0)/ny
    xyz=[(x0+i*dx,y0+j*dy) for j in range(ny+1) for i in range(nx+1)]
    data=[(x,y,grade(x,y)) for x,y in xyz]
    faces=[]
    for j in range(ny):
        for i in range(nx):
            a=j*(nx+1)+i
            faces.extend([(a,a+1,a+nx+2),(a,a+nx+2,a+nx+1)])
    create('SITE-107','局部接地显示面',data,faces,SITE,'site','ground','inferred',SOURCE_PLAN,'support')
    diffs=[grade(x,y)-terrain_z(x,y) for x,y in xyz]
    fill,cut=0,0
    for trio in faces:
        delta=sum(diffs[k] for k in trio)/3*dx*dy/2
        fill+=max(delta,0.0)
        cut+=max(-delta,0.0)
    return {'grid_cell_m':[dx,dy], 'mean_triangle_signed_volume_method':True,'positive_m3_est':fill,
            'negative_m3_est':cut,'max_cut_m':max(0,-min(diffs)),'max_fill_m':max(diffs),
            'bounds_local_xy_m':SITE_GRID,'road_contact_line':[[-10,-2.4,grade(-10,-2.4)],[-6,-2.4,grade(-6,-2.4)]]}

def mesh_grade(x,y):
    x0,x1,y0,y1=SITE_GRID
    nx,ny=SITE_NUM
    dx,dy=(x1-x0)/nx,(y1-y0)/ny
    i,j=min(nx-1,int((x-x0)/dx)),min(ny-1,int((y-y0)/dy))
    px,py=x0+i*dx,y0+j*dy
    fx,fy=(x-px)/dx,(y-py)/dy
    a,b,c,d=grade(px,py),grade(px+dx,py),grade(px+dx,py+dy),grade(px,py+dy)
    if fy<=fx:
        return a*(1-fx)+b*(fx-fy)+c*fy
    return a*(1-fy)+c*fx+d*(fy-fx)

GROUND = build_terrain()
slab('PLINTH','连续石勒脚和实体基础',SHELL,14.07,15.335,SITE,'foundation','stone','inferred',SOURCE_PLAN,'')
slab('FLOOR-L1','首层实体楼板',SHELL,15.335,L1,ROOMS1,level='L1')
slab('FLOOR-L2','二层实体楼板',SHELL,L2-.23,L2,ROOMS2,level='L2')
control('FLOOR-L1',8)
control('FLOOR-L2',12)

def apron(depth, north, south, turn):
    pts=[(0,north),(-depth+turn,north)]
    for i in range(1,13):
        a=math.pi/2+i*math.pi/24
        pts.append((-depth+turn+turn*math.cos(a),north-turn+turn*math.sin(a)))
    pts.append((-depth,south+turn))
    for i in range(1,13):
        a=math.pi+i*math.pi/24
        pts.append((-depth+turn+turn*math.cos(a),south+turn+turn*math.sin(a)))
    pts.append((0,south))
    return pts

APRON_LOWER_Z=15.41
slab('SITE-W-STEP-01','西入口弧形一级石踢面',apron(5.28,-.22,-10.55,1.68),14.98,APRON_LOWER_Z,
     SITE,'stair','stone','photo_estimated',SOURCE_FRONT)
slab('SITE-W-STEP-02','西入口弧形二级台阶及平台',apron(4.90,-.38,-10.31,1.56),APRON_LOWER_Z,L1,
     SITE,'stair','paving','photo_estimated',SOURCE_FRONT)
slab('SITE-W-NOSING-01','外侧前阶石压边',apron(5.285,-.215,-10.555,1.68),15.380,15.403,
     SITE,'detail','trim','photo_estimated',SOURCE_FRONT,'')
slab('SITE-W-NOSING-02','弧形平台石压边',apron(4.905,-.375,-10.315,1.56),15.527,15.554,
     SITE,'detail','trim','photo_estimated',SOURCE_FRONT,'')
block('SITE-W-THRESHOLD','首层门石',(-.21,.36,-3.50,-1.35,L1-.057,L1-.001),SITE,'threshold','trim',
      'photo_estimated',SOURCE_FRONT,'support')

@dataclass
class Opening:
    name: str
    lo: float
    hi: float
    bottom: float
    head: float
    kind: str
    divisions: int = 2
    arch: float = 0.0

    def top(self, s):
        distance=abs(2*(s-self.lo)/(self.hi-self.lo)-1)
        return self.head+self.arch*max(0,1-distance)**.58

class Wall:
    def __init__(self, ap, bp, thickness=.25, inner_start=None, inner_end=None):
        self.a=Vector(ap)
        b=Vector(bp)
        self.u=(b-self.a).normalized()
        self.n=Vector((-self.u.y,self.u.x))
        self.length=(b-self.a).length
        self.t=thickness
        self.ia=Vector(inner_start) if inner_start is not None else self.a+self.n*self.t
        self.ib=Vector(inner_end) if inner_end is not None else b+self.n*self.t

    def xyz(self, s, z, d=0, joins=False):
        if joins and abs(d-self.t)<1e-8:
            if abs(s)<1e-7:
                return (*self.ia,z)
            if abs(s-self.length)<1e-7:
                return (*self.ib,z)
        return (*(self.a+self.u*s+self.n*d),z)

    def band(self, a, b, z0, z1, d0=0, d1=None, sample=1):
        if d1 is None:
            d1=self.t
        seq=[a+(b-a)*i/sample for i in range(sample+1)]
        lo=[(s,z0(s) if callable(z0) else z0) for s in seq]
        hi=[(s,z1(s) if callable(z1) else z1) for s in reversed(seq)]
        poly=list(reversed(lo+hi))
        p=[self.xyz(s,z,d0,True) for s,z in poly]
        q=[self.xyz(s,z,d1,True) for s,z in poly]
        return p,q

    def strip(self,cid,label,ground,top,openings,group,level,source=SOURCE_PLAN,state='inferred',style='wall'):
        shell = Parts()
        s=0
        for op in sorted(openings,key=lambda o:o.lo):
            if op.lo<s or op.hi>self.length or op.head+op.arch>top:
                raise ValueError(f'{cid}: {op}')
            if op.lo>s:
                shell.extrusion(*self.band(s,op.lo,ground,top))
            if op.bottom>ground:
                shell.extrusion(*self.band(op.lo,op.hi,ground,op.bottom))
            shell.extrusion(*self.band(op.lo,op.hi,op.top,top,sample=24 if op.arch else 1))
            self.opening(op,group,level,source,state)
            s=op.hi
        if s<self.length:
            shell.extrusion(*self.band(s,self.length,ground,top))
        return shell.finish(cid,label,group,'wall',style,state,source,'obstacle',level=level)

    def opening(self, op, group, level, source, state):
        cid=op.name
        lo,hi,z0,z1=op.lo,op.hi,op.bottom,op.head
        d=.095 if self.t>.19 else .047
        prof=Parts()
        for s0,s1 in [(lo,lo+.062),(hi-.062,hi)]:
            prof.extrusion(*self.band(s0,s1,z0,z1+.007,d-.047,d+.055))
        if op.arch:
            seq=[lo+(hi-lo)*i/24 for i in range(25)]
            prof.extrusion(*self.band(lo,hi,lambda s:op.top(s)-.062,op.top,d-.06,d+.04,sample=24))
            prof.extrusion(*self.band(lo,hi,z1-.02,z1+.045,d-.051,d+.052))
        else:
            prof.extrusion(*self.band(lo,hi,z1-.060,z1,d-.047,d+.056))
        if op.kind!='door':
            prof.extrusion(*self.band(lo,hi,z0,z0+.055,d-.052,d+.055))
            for k in range(1,op.divisions):
                center=lo+(hi-lo)*k/op.divisions
                prof.extrusion(*self.band(center-.022,center+.022,z0,z1,d-.044,d+.055))
        prof.finish(cid+'-FRAME',cid+' 框扇与暗槽',group,'door_frame' if op.kind=='door' else 'window_frame',
                    'metal',state,source,'obstacle',level=level)
        if op.kind in ('window','grille','vent'):
            if op.kind=='window':
                glass=Parts()
                glass.extrusion(*self.band(lo+.054,hi-.054,z0+.052,z1-.055,d+.008,d+.026))
                glass.finish(cid+'-GLASS',cid+' 内嵌实体玻璃',group,'window','glass',state,source,'obstacle',level=level)
            else:
                louvres=Parts()
                n=math.ceil((z1-z0)/.115) if op.kind=='vent' else math.ceil((hi-lo)/.113)
                for i in range(1,n):
                    if op.kind=='vent':
                        z=z0+(z1-z0)*i/n
                        louvres.extrusion(*self.band(lo+.04,hi-.04,z-.021,z+.023,d-.035,d+.009))
                    else:
                        s=lo+(hi-lo)*i/n
                        louvres.rod(self.xyz(s,z0+.04,d),self.xyz(s,z1-.04,d),.012)
                louvres.finish(cid+'-SCREEN',cid+' 实体格栅',group,'window','edge',state,source,'obstacle',level=level)
            sill=Parts()
            sill.extrusion(*self.band(lo-.047,hi+.047,z0-.039,z0+.006,-.045,self.t+.039))
            sill.finish(cid+'-SILL',cid+' 滴水窗台',group,'sill','trim',state,source,level=level)
        if op.kind=='door':
            if op.arch:
                panel=Parts()
                panel.extrusion(*self.band(lo+.067,hi-.067,z1+.044,lambda s:op.top(s)-.052,d+.004,d+.018,sample=20))
                panel.finish(cid+'-TRANSOM',cid+' 尖拱门上固定窗',group,'window','glass',state,source,level=level)
            self.leaf(op,group,level,source,state)
        OPENINGS.append({'id':cid,'kind':op.kind,'center_world_xyz':world(self.xyz((lo+hi)/2,z0,d)),
                         'clear_width_m':hi-lo-.124,'bottom_z_m':z0,'head_z_m':z1,
                         'state':state,'source_ids':source})

    def leaf(self,op,group,level,source,state):
        d=.132 if self.t>.19 else .082
        opening_width=op.hi-op.lo
        hinge=self.xyz(op.lo+.079,op.bottom+.026,d)
        hinge_xy=Vector(hinge[:2])
        swing=self.n*.995+self.u*.100
        side=Vector((-swing.y,swing.x))
        leaves=Parts()
        leaf_width=min(.91,opening_width-.185)
        def leaf_strip(a,b,low,high):
            xy=[hinge_xy+swing*s+side*w for s,w in [(a,-.017),(b,-.017),(b,.017),(a,.017)]]
            leaves.slab(xy,low,high)
        leaf_strip(0,leaf_width,op.bottom+.029,op.bottom+.20)
        leaf_strip(0,leaf_width,op.head-.15,op.head-.058)
        leaf_strip(0,.064,op.bottom+.19,op.head-.15)
        leaf_strip(leaf_width-.068,leaf_width,op.bottom+.19,op.head-.15)
        leaf_strip(.06,leaf_width-.066,op.bottom+.21,op.head-.154)
        leaves.finish(op.name+'-LEAF',op.name+' 实门扇开启位',group,'door','fixture',state,source,'obstacle',level=level)
        end=hinge_xy+swing*(leaf_width-.115)+side*.046
        metal_assembly(op.name+'-HANDLE',op.name+' 执手',[[(*end,op.bottom+.93),(*end,op.bottom+1.23)]],.016,
                       group,state=state,source=source,level=level)

def inset(verts,thickness):
    inner=[]
    for k,pt in enumerate(verts):
        prev=Vector(pt)-Vector(verts[k-1])
        nex=Vector(verts[(k+1)%len(verts)])-Vector(pt)
        p,q=prev.normalized(),nex.normalized()
        inner.append(Vector(pt)+thickness*(Vector((-p.y,p.x))+Vector((-q.y,q.x))))
    return inner

def win(cid,a,b,level,sill,head,div=2,kind='window'):
    return Opening(cid,a,b,level+sill,level+head,kind,div)

def door(cid,a,b,level,head=2.21,arch=0):
    return Opening(cid,a,b,level,level+head,'door',2,arch)

W1=[
    [door('W-L1-MAIN',1.36,3.48,L1,2.22,.65),win('W-L1-STAIR-SCREEN',6.10,8.83,L1,1.16,2.93,2,'grille')],
    [win('S-L1-01',13.80,15.78,L1,1.78,2.97),win('S-L1-02',20.00,22.38,L1,1.81,2.80,2,'vent')],
    [win('SW-L1-WASH',1.55,3.38,L1,1.82,2.81),win('SW-L1-COLD',6.15,7.78,L1,1.92,2.78,2,'vent')],
    [win('S-L1-TAIL',3.20,5.38,L1,1.71,2.83,2,'grille')],
    [win('E-L1-01',2.07,3.69,L1,1.63,2.61,2,'grille'),win('E-L1-02',8.14,10.08,L1,1.74,2.88,2,'vent'),
     win('E-L1-03',14.88,16.45,L1,1.67,2.83,2,'vent')],
    [win('S-L1-REAR-VENT',2.13,4.06,L1,1.87,2.68,2,'vent'),win('S-L1-REAR-GLASS',5.64,7.21,L1,1.46,2.63,2,'grille')],
    [door('E-L1-SERVICE',4.27,5.64,L1),win('E-L1-HIGH',1.05,2.75,L1,1.75,2.78,2,'grille')],
    [win('N-L1-01',6.29,8.01,L1,2.01,2.81,2,'vent'),win('N-L1-02',16.3,17.82,L1,2.02,2.85,2,'grille'),
     win('N-L1-03',24.24,25.89,L1,2.02,2.89,2,'grille'),win('N-L1-04',33,34.62,L1,2.01,2.80,2,'grille')]
]
W2=[
    [win('W-L2-BAND-N',.62,3.35,L2,.75,2.46,3),win('W-L2-BAND-C',3.49,6.19,L2,.75,2.46,3),
     win('W-L2-BAND-S',6.33,8.98,L2,.75,2.46,3)],
    [door('S-L2-STAIR',2.30,4.03,L2,2.19),win('S-L2-01',5.96,8.49,L2,.81,2.35),
     win('S-L2-02',10.93,13.51,L2,.81,2.35),win('S-L2-03',16.30,19.06,L2,.81,2.35),
     win('S-L2-04',21.43,23.67,L2,.91,2.37)],
    [win('SW-L2-STAIR-SIDE',3.10,4.69,L2,1.72,2.36),win('SW-L2-CORRIDOR',9.70,11.35,L2,1.62,2.29)],
    [win('S-L2-TAIL',3.07,5.9,L2,.91,2.32,3)],
    [win('E-L2-VIP3',1.43,3.54,L2,.75,2.39),win('E-L2-VIP2',6.75,9.39,L2,.76,2.37),
     win('E-L2-VIP1',12.00,14.38,L2,.79,2.38),win('E-L2-RETURN',16.43,17.51,L2,1.44,2.36)],
    [win('S-L2-REAR',2.14,5.82,L2,1.12,2.32,3)],
    [win('E-L2-TAIL',1.54,4.20,L2,1.16,2.45)],
    [win('N-L2-01',4.12,6.45,L2,1.43,2.32,2),win('N-L2-02',14.0,16.51,L2,1.49,2.32,2),
     win('N-L2-03',24.0,26.53,L2,1.47,2.33,2),win('N-L2-04',33.60,36.12,L2,1.40,2.34,2)]
]
EDGES=('W-NARROW','S-MAIN','W-WING','S-WING','E-WING','S-TAIL','E-TAIL','N-CLOSE')
shell_inner=inset(SHELL,.25)
for k,name in enumerate(EDGES):
    ni=(k+1)%len(SHELL)
    w=Wall(SHELL[k],SHELL[ni],.25,shell_inner[k],shell_inner[ni])
    photo=k==0
    s=SOURCE_FRONT if photo else SOURCE_PLAN
    status='photo_estimated' if photo else 'inferred'
    w.strip(f'L1-{name}',f'首层 {name} 外墙实体开洞',L1,L2-.229,W1[k],WALLS,'L1',s,status,'plaster')
    w.strip(f'L2-{name}',f'二层 {name} 外墙实体开洞',L2,TOP,W2[k],WALLS,'L2',s,status)

def facade_strip(cid, name, edge_index, start,end,z0,z1,depth,mat,group=WALLS,state='inferred',source=SOURCE_PLAN,level=''):
    w=Wall(SHELL[edge_index],SHELL[(edge_index+1)%len(SHELL)])
    p=Parts()
    p.extrusion(*w.band(start,end,z0,z1,-depth,.004))
    p.finish(cid,name,group,'trim',mat,state,source,level=level)

facade_strip('W-FASCIA-LOW','西面雨篷靠墙挂梁',0,.03,9.59,18.49,18.67,.19,'trim',ENTRY,'photo_estimated',SOURCE_FRONT,'L1')
facade_strip('W-WINDOW-BASE','二层西面整列窗下压边',0,.26,9.31,20.09,20.17,.16,'trim',WALLS,'photo_estimated',SOURCE_FRONT,'L2')
facade_strip('W-ROOF-FASCIA','西端出挑檐口和滴水边',0,.02,9.63,22.25,22.48,.26,'trim',ROOF,'photo_estimated',SOURCE_FRONT,'ROOF')
facade_strip('W-SIGN-BOARD','西端签牌历史基座与中性面板',0,.18,9.47,22.46,23.02,.19,'edge',ROOF,'photo_estimated',SOURCE_FRONT,'ROOF')
facade_strip('W-BASE-N','正门北侧裙脚',0,.08,1.35,15.56,15.82,.046,'stone',ENTRY,'photo_estimated',SOURCE_FRONT,'L1')
facade_strip('W-BASE-S','正门南侧裙脚',0,3.50,9.60,15.56,15.82,.046,'stone',ENTRY,'photo_estimated',SOURCE_FRONT,'L1')
facade_strip('W-PLAQUE-107','西侧楼号牌底板',0,1.46,1.92,18.13,18.31,.065,'dark',ENTRY,'photo_estimated',SOURCE_FRONT,'L1')

west=Wall(A,B)
arch=Opening('arch',1.36,3.48,L1,L1+2.22,'door',2,.65)
arch_trim=Parts()
arch_trim.extrusion(*west.band(1.21,1.39,L1,L1+2.25,-.076,.005))
arch_trim.extrusion(*west.band(3.45,3.63,L1,L1+2.25,-.076,.005))
arch_trim.extrusion(*west.band(1.31,3.53,lambda y:arch.top(y)-.012,lambda y:arch.top(y)+.147,-.093,.005,sample=24))
arch_trim.finish('W-ARCH-SURROUND','首层尖拱门套、侧立边与收口',ENTRY,'trim','trim','photo_estimated',SOURCE_FRONT,level='L1')



def roof_tile(cid,name,xy,z,mat):
    lower=min(y for x,y in xy)
    upper=max(y for x,y in xy)
    def plane(x,y):
        return z-.15*(upper-y)/(upper-lower)
    slab(cid,name,xy,lambda x,y:plane(x,y)-.22,plane,ROOF,'roof',mat,'photo_estimated',(*SOURCE_ROOF,'INFER-280'),'','ROOF')

roof_tile('ROOF-W1','西横条浅坡首段',[(-.145,-9.80),(15.90,-9.80),(15.90,.185),(-.145,.185)],22.38,'roof')
roof_tile('ROOF-W2','横条较窄独立跨',[(15.90,-9.80),(22.30,-9.80),(22.30,.185),(15.90,.185)],22.34,'roof')
roof_tile('ROOF-W3','西中短跨与转翼接缝',[(22.30,-9.80),(28.45,-9.80),(28.45,.185),(22.30,.185)],22.30,'roof')
roof_tile('ROOF-E','浅色东回头与末端',[(28.45,-9.80),(34.69,-9.80),(34.69,-7.27),(43.216,-7.27),(43.216,.185),(28.45,.185)],22.24,'roof_east')
roof_tile('ROOF-S','南翼分段坡面',[(25.65,-25.73),(34.69,-25.73),(34.69,-9.80),(25.65,-9.80)],22.22,'roof_east')
control('ROOF-E',10)
control('ROOF-S',5)

def roof_seam(cid, x, ya, yb, top):
    p=Parts()
    p.extrusion([(x-.049,ya,top-.165),(x+.048,ya,top-.165),(x+.048,yb,top-.014),(x-.049,yb,top-.014)],
                [(x-.049,ya,top-.118),(x+.048,ya,top-.118),(x+.048,yb,top+.033),(x-.049,yb,top+.033)])
    p.finish(cid,'分跨防水折角压脊',ROOF,'roof_joint','edge','photo_estimated',SOURCE_ROOF,level='ROOF')

for i,(x,z) in enumerate([(15.9,22.38),(22.30,22.34),(28.45,22.30)],1):
    roof_seam(f'ROOF-SEAM-{i}',x,-9.80,.185,z)
# Concealed box gutters, pendant drain crossings, and roof perimeters.
for i,(x0,x1,z) in enumerate([(-.12,15.85,22.20),(15.93,22.26,22.16),(22.34,25.62,22.12),(34.72,43.16,22.06)],1):
    yy=-9.86 if i<4 else -7.32
    gutter=Parts()
    gutter.block(x0,x1,yy-.080,yy+.080,z-.045,z-.013)
    gutter.block(x0,x1,yy-.095,yy-.067,z-.035,z+.075)
    gutter.block(x0,x1,yy+.066,yy+.094,z-.035,z+.057)
    gutter.finish(f'ROOF-GUTTER-{i}','南向檐口成型集水槽',ROOF,'rainwater','metal',source=(*SOURCE_ROOF,'INFER-280'),level='ROOF')

drains=[
    ('N-1',8.25,.012,22.35),('N-2',24.84,.015,22.29),('N-3',37.5,.015,22.23),
    ('S-1',13.28,-9.72,22.22),('S-2',22.8,-9.72,22.12),('S-3',32.9,-25.63,22.05),
    ('E-1',43.10,-6.12,22.09)]
for name,x,y,z in drains:
    sign=1 if y>-.1 else -1
    foot=L1+.12
    pts=[(x,y,z-.015),(x,y+sign*.105,z-.15),(x,y+sign*.11,foot+.22),(x+.09,y+sign*.20,foot+.10)]
    metal_assembly('DOWN-'+name,'弯头连檐沟及落水管',[pts],.046,ROOF,'metal','rainwater',source=(*SOURCE_ROOF,'INFER-280'),level='ROOF')
    if name.startswith('N'):
        brackets=Parts()
        for lo in (16.3,18.50,20.78):
            brackets.block(x-.08,x+.08,.015,.152,lo,lo+.026)
        brackets.finish('DRN-CLIP-'+name,'落水管墙夹及托箍',ROOF,'rainwater','trim',source=SOURCE_PLAN,level='ROOF')

for i,(x,y) in enumerate([(31.65,-19.23),(37.34,-5.14)],1):
    z=22.14
    block(f'EXHAUST-{i}-BASE','排气出屋面泛水座',(x-.38,x+.38,y-.38,y+.38,z-.12,z+.08),ROOF,'mechanical','trim',level='ROOF')
    metal_assembly(f'EXHAUST-{i}-PIPE','后场排气短立管',[[(x,y,z),(x,y,z+.74)]],.22,ROOF,'metal','mechanical',level='ROOF')
    metal_assembly(f'EXHAUST-{i}-HOOD','排气口风帽和滴边',[[(x,y,z+.63),(x,y,z+.70)]],.29,ROOF,'edge','mechanical',level='ROOF')

# The two bows are separate roof sheets over a shared valley, with ribs at four cross frames.
Y_BOW=(-.41,-4.88,-9.37)
X_BOW=(-4.55,.075)
def arch_z(y0,y1,y):
    frac=(y-y0)/(y1-y0)
    return 18.565+.65*math.sin(math.pi*frac)

def curved_cap(part, x0, x1, y0, y1, span0, span1):
    stations=math.ceil((y1-y0)*9)
    vertices=[]
    faces=[]
    for i in range(stations+1):
        y=y0+(y1-y0)*i/stations
        z=arch_z(span0,span1,y)
        vertices.extend([(x0,y,z),(x1,y,z),(x0,y,z-.036),(x1,y,z-.036)])
    faces.append((2,3,1,0))
    for i in range(stations):
        a=4*i
        b=a+4
        faces.extend([(a,a+1,b+1,b),(a+2,b+2,b+3,a+3),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)])
    a=4*stations
    faces.append((a,a+1,a+3,a+2))
    part.add(vertices,faces)

for n,(yn,ys) in enumerate(zip(Y_BOW,Y_BOW[1:]),1):
    panel=Parts()
    if n==1:
        curved_cap(panel,*X_BOW,ys,yn,ys,yn)
    else:
        # The rising stair crosses the south bay at the back. The low roof stops at its hood.
        curved_cap(panel,*X_BOW,-7.31,yn,ys,yn)
        curved_cap(panel,X_BOW[0],-2.95,ys,-7.31,ys,yn)
        curved_cap(panel,-.86,X_BOW[1],ys,-7.31,ys,yn)
    panel.finish(f'BOW-{n}-SKIN','双拱雨棚独立有厚面板',ENTRY,'canopy_skin','canopy',
                 'photo_estimated',SOURCE_FRONT,level='ENTRY')
    for i,xc in enumerate((-4.46,-3.00,-1.56,-.12),1):
        start_y=-7.31 if n==2 and -2.95 < xc < -.86 else ys
        ypts=[start_y+(yn-start_y)*j/36 for j in range(37)]
        xy=[(xc,y,arch_z(ys,yn,y)-.058) for y in ypts]
        parts=Parts()
        parts.pipe(xy,.031,8)
        parts.rod((xc,start_y,18.51),(xc,yn,18.51),.033)
        for y in [start_y+(yn-start_y)*q for q in (.25,.5,.75)]:
            parts.rod((xc,y,18.51),(xc,y,arch_z(ys,yn,y)-.063),.023)
        for k in range(4):
            a=start_y+(yn-start_y)*k/4
            b=start_y+(yn-start_y)*(k+1)/4
            low,high=(a,b) if k<2 else (b,a)
            parts.rod((xc,low,18.51),(xc,high,arch_z(ys,yn,high)-.070),.024)
        parts.finish(f'BOW-{n}-RIB-{i}',f'第 {n} 跨弧肋和腹杆',ENTRY,'canopy_frame','metal',
                     'photo_estimated',SOURCE_FRONT,level='ENTRY')
    rails=[]
    for t in (.12,.32,.50,.68,.88):
        y=ys+(yn-ys)*t
        z=arch_z(ys,yn,y)-.045
        segments=[(X_BOW[0],-2.95),(-.86,X_BOW[1])] if n==2 and y<-7.31 else [X_BOW]
        rails.extend([[(a,y,z),(b,y,z)] for a,b in segments])
    metal_assembly(f'BOW-{n}-PURLINS','弧面纵向檩条',rails,.027,ENTRY,'metal','canopy_frame','photo_estimated',SOURCE_FRONT,level='ENTRY')

for i,y in enumerate(Y_BOW,1):
    column=Parts()
    for x in (-4.42,-.12):
        z=mesh_grade(x,y) if i==1 and x< -2 else L1
        column.block(x-.055,x+.055,y-.055,y+.055,z,18.54)
        column.block(x-.105,x+.105,y-.105,y+.105,z-.04,z+.055)
        if i==1 and x< -2:
            SITE_CHECKS.append(('弧棚西北外柱脚',(x-.14,y,mesh_grade(x-.14,y))))
        column.block(x-.093,x+.093,y-.093,y+.093,18.477,18.535)
        end=x+.43 if x < -2 else x-.42
        column.rod((x,y,18.08),(end,y,18.50),.026)
    column.finish(f'BOW-POST-{i}','弧棚钢立柱、底座、柱头和斜撑',ENTRY,'canopy_column','metal',
                  'photo_estimated',SOURCE_FRONT,'obstacle',level='ENTRY')

split=Parts()
for y in Y_BOW:
    pieces=[(-4.59,-2.95),(-.86,.08)] if y< -8 else [(-4.59,.08)]
    for x0,x1 in pieces:
        split.block(x0,x1,y-.072,y+.072,18.496,18.528)
        split.block(x0,x1,y-.083,y-.061,18.511,18.608)
        split.block(x0,x1,y+.061,y+.083,18.511,18.608)
split.finish('BOW-VALLEY-01','跨间可辨 U 形中沟和两个外收边',ENTRY,'rainwater','edge','photo_estimated',SOURCE_FRONT,level='ENTRY')
metal_assembly('BOW-PIPE-W','双拱棚中沟下弯管与承架',
               [[(-4.49,-4.883,18.52),(-4.49,-4.883,18.24),(-4.58,-4.883,18.12),(-4.58,-4.883,L1+.05)]],
               .039,ENTRY,'metal','rainwater','photo_estimated',SOURCE_FRONT,level='ENTRY')

# "107" is the photographed historic number on an independently editable neutral plaque.
p=Parts()
seven={'1':['b','c'],'0':['a','b','c','d','e','f'],'7':['a','b','c']}
for idx,c in enumerate('107'):
    s=1.495+idx*.119
    z=18.17
    for name in seven[c]:
        xa,xb,za,zb={
            'a':(.015,.090,.105,.119),'b':(.076,.09,.057,.106),'c':(.076,.09,.012,.059),
            'd':(.015,.090,0,.015),'e':(.015,.029,.012,.059),'f':(.015,.029,.057,.106)
        }[name]
        p.extrusion(*west.band(s+xa,s+xb,z+za,z+zb,-.073,-.063))
p.finish('W-PLAQUE-GLYPHS','历史楼号牌 107 浮刻',ENTRY,'sign','light','photo_estimated',SOURCE_FRONT,level='ENTRY')

STEP_HEIGHT=.160
RUN=.278
START_X=-4.35
TURN_X0=START_X+6*RUN
TURN_X1=TURN_X0+1.555
TURN_Y0=-7.42
TURN_Y1=-5.93
TOP_Y=TURN_Y0-18*RUN
UPPER_BRIDGE=[(TURN_X0,TOP_Y-1.52),(3.94,TOP_Y-1.52),(3.94,-9.648),(2.38,-9.648),
              (2.38,TOP_Y),(TURN_X0,TOP_Y)]
def stair_flight(cid,label,start,dirn,width,tread,rises,z,source):
    x,y=start
    a,b=dirn
    side=(-b,a)
    top=[]
    first=[]
    for i in range(rises):
        r0=tread*i
        r1=tread*(i+1)
        z1=z+STEP_HEIGHT*(i+1)
        top.extend([(r0,z1),(r1,z1)])
        first.append((x+a*(r0+r1)/2,y+b*(r0+r1)/2,z1))
    bottom_z=z-.17
    profile=[(0,bottom_z),*top,(tread*rises,z+STEP_HEIGHT*rises-.21)]
    def geom(sign):
        off=sign*width*.5
        return [(x+a*s+side[0]*off,y+b*s+side[1]*off,h) for s,h in profile]
    p=Parts()
    p.extrusion(geom(-1),geom(1))
    p.finish(cid,label,ENTRY,'stair','paving','photo_estimated' if cid.endswith('01') else 'inferred',
             source,'support',level='ENTRY')
    # Anti-slip edge strips are recessed slightly below the tread support plane.
    nosing=Parts()
    for i in range(rises):
        pos=tread*i+.024
        center=(x+a*pos,y+b*pos,z+STEP_HEIGHT*(i+1)-.013)
        nosing.rod((center[0]-side[0]*width*.49,center[1]-side[1]*width*.49,center[2]),
                   (center[0]+side[0]*width*.49,center[1]+side[1]*width*.49,center[2]),.012,6)
    nosing.finish(cid+'-NOSES','梯级实做嵌入止滑边',ENTRY,'trim','edge',source=source,level='ENTRY')
    STAIR_POINTS[cid]=first
    for idx,sign in enumerate((-1,1),1):
        o=sign*(width*.5-.044)
        xa,ya=(x+side[0]*o,y+side[1]*o)
        xe,ye=(xa+a*tread*rises,ya+b*tread*rises)
        line=[[(xa,ya,z+1.059),(xe,ye,z+STEP_HEIGHT*rises+1.06)]]
        for i in range(0,rises,3):
            station=(i+.5)*tread
            z0=z+STEP_HEIGHT*(i+1)
            xy=(xa+a*station,ya+b*station)
            line.append([(*xy,z0),(*xy,z0+.988)])
        for k in (.34,.61):
            line.append([(xa,ya,z+k),(xe,ye,z+STEP_HEIGHT*rises+k)])
        metal_assembly(cid+f'-RAIL-{idx}','坡形栏杆、立柱和中横杆',line,.023,
                       ENTRY,'metal','handrail','photo_estimated' if cid.endswith('01') else 'inferred',
                       source,'obstacle',level='ENTRY')

stair_flight('STAIR-01','西侧抬头六级梯段',(START_X,-6.675),(1,0),1.43,RUN,6,L1,(*SOURCE_FRONT,'INFER-280'))
cheek=Parts()
for k in range(6):
    x=START_X+RUN*k
    cheek.block(x,x+RUN,-7.42,-7.285,L1,L1+STEP_HEIGHT*(k+1)-.006)
cheek.finish('STAIR-01-STONE-CHEEK','前折梯石质梯侧与分步收边',ENTRY,'stair_support','trim',
             'photo_estimated',SOURCE_FRONT,'obstacle',level='ENTRY')
TURN_Z=L1+6*STEP_HEIGHT
block('STAIR-TURN','连接东西向与向南梯段的实体转台',
      (TURN_X0,TURN_X1,TURN_Y0,TURN_Y1,TURN_Z-.188,TURN_Z),ENTRY,'landing','paving',
      'inferred',(*SOURCE_FRONT,'INFER-280'),'support',level='ENTRY')
STAIR2_X=(TURN_X0+TURN_X1)/2
stair_flight('STAIR-02','折转向南的十八级外梯',(STAIR2_X,TURN_Y0),(0,-1),1.43,RUN,18,TURN_Z,(*SOURCE_FRONT,'INFER-280'))
slab('STAIR-UPPER','可走折返桥与二层门前平台',UPPER_BRIDGE,L2-.215,L2,
     ENTRY,'landing','paving','inferred',(*SOURCE_FRONT,'INFER-280'),'support','ENTRY')
control('STAIR-UPPER',7)

def flat_rail(cid,poly,z):
    p=Parts()
    for a,b in zip(poly,poly[1:]):
        for h in (.34,.63,1.074):
            p.rod((*a,z+h),(*b,z+h),.024)
        n=max(1,math.ceil(math.dist(a,b)/1.09))
        for i in range(n+1):
            t=i/n
            x=a[0]+t*(b[0]-a[0])
            y=a[1]+t*(b[1]-a[1])
            p.rod((x,y,z+.005),(x,y,z+1.076),.025)
    p.finish(cid,'转台栏杆及边界防护',ENTRY,'handrail','metal',source=(*SOURCE_FRONT,'INFER-280'),walk='obstacle',level='ENTRY')

flat_rail('STAIR-TURN-RAIL-N',[(TURN_X0,-5.956),(TURN_X1-.035,-5.956),(TURN_X1-.035,TURN_Y0+.015)],TURN_Z)
flat_rail('STAIR-UP-RAIL-OUT',[(TURN_X0+.037,TOP_Y+.01),(TURN_X0+.037,TOP_Y-1.482),
                              (3.899,TOP_Y-1.482),(3.899,-9.77)],L2)
flat_rail('STAIR-UP-RAIL-IN',[(TURN_X1-.061,TOP_Y-.022),(2.412,TOP_Y-.022),(2.412,-9.77)],L2)

for i,(x,y,h) in enumerate([(TURN_X0+.09,-7.29,TURN_Z),(TURN_X1-.10,-6.1,TURN_Z),
                             (TURN_X0+.12,TOP_Y-1.38,L2),(3.76,TOP_Y-1.37,L2),(3.73,-10.08,L2)],1):
    under=L1 if x<0 and y>-10.30 else mesh_grade(x,y)
    p=Parts()
    p.block(x-.143,x+.143,y-.143,y+.143,under-.06,under+.078)
    p.block(x-.061,x+.061,y-.061,y+.061,under+.074,h-.20)
    p.block(x-.114,x+.114,y-.113,y+.113,h-.225,h-.182)
    p.finish(f'STAIR-POST-{i}','折梯和上桥独立落地钢柱与座',ENTRY,'stair_support','metal',
             source=(*SOURCE_FRONT,'INFER-280'),walk='obstacle',level='ENTRY')
    SITE_CHECKS.append((f'外梯{i}',(x+.24,y,under if y>-10.30 and x<0 else mesh_grade(x+.24,y))))

# The sloping cover over the longer outdoor flight returns to the south wall above the bridge.
def stair_cover_z(x,y):
    return 18.72+2.94*(TURN_Y0-y)/(TURN_Y0-TOP_Y)+(.055*(x-TURN_X0))
STAIR_COVER=[(TURN_X0-.28,TOP_Y-.15),(TURN_X1+.28,TOP_Y-.15),
             (TURN_X1+.28,TURN_Y0+.23),(TURN_X0-.28,TURN_Y0+.23)]
slab('STAIR-ROOF','外梯随坡防雨斜板与厚边',STAIR_COVER,lambda x,y:stair_cover_z(x,y)-.036,stair_cover_z,
     ENTRY,'canopy_skin','canopy','photo_estimated',(*SOURCE_FRONT,'INFER-280'),'','ENTRY')
p=Parts()
for x in (TURN_X0-.24,TURN_X1+.24):
    y0=TURN_Y0+.215
    yt=TOP_Y-.115
    p.rod((x,y0,stair_cover_z(x,y0)-.045),(x,yt,stair_cover_z(x,yt)-.045),.035)
for y in (TURN_Y0+.11,-8.96,-10.6,TOP_Y-.09):
    x0,x1=TURN_X0-.21,TURN_X1+.21
    p.rod((x0,y,stair_cover_z(x0,y)-.044),(x1,y,stair_cover_z(x1,y)-.044),.035)
for x in (TURN_X0-.23,TURN_X1+.23):
    for y in (-8.56,-10.3,TOP_Y-.06):
        foot=L1 if x<0 and y>-10.10 else mesh_grade(x,y)
        p.rod((x,y,foot),(x,y,stair_cover_z(x,y)-.055),.036)
p.finish('STAIR-ROOF-BEAMS','外梯斜棚纵梁和横檩',ENTRY,'canopy_frame','metal','photo_estimated',
         (*SOURCE_FRONT,'INFER-280'),level='ENTRY')

# Approach along the east service door, independent of the front visitor route.
east_y=-2.165
side_steps=Parts()
for i in range(6):
    xa=G[0]+.05+i*.29
    za=L1-.192*i
    side_steps.block(xa-.052,xa+.295,east_y-.795,east_y+.795,14.18,za)
side_steps.finish('SITE-E-STEPPED','东端后勤短阶及临地侧面',SITE,'stair','paving',
                  source=SOURCE_PLAN,walk='support',level='ENTRY')

# Historical posts seen from the hall, proportion and continued extent inferred.
for level,zz,zt in [('L1',L1,L2-.229),('L2',L2,21.97)]:
    group=ROOMS1 if level=='L1' else ROOMS2
    for i,x in enumerate((5.42,11.41,17.75,24.39,31.38),1):
        y=-4.28 if i<5 else -5.15
        block(f'{level}-COLUMN-{i}','厅内方柱、柱底与梁带位置',
              (x-.18,x+.18,y-.18,y+.18,zz,zt),group,'column','wall',
              'photo_estimated' if level=='L1' and i<4 else 'inferred',SOURCE_OLD_ROOM,'obstacle',level=level)
        block(f'{level}-COLUMN-BASE-{i}','柱身勒脚套边',(x-.198,x+.198,y-.198,y+.198,zz,zz+.16),group,
              'trim','trim',source=SOURCE_OLD_ROOM,level=level)


def partition(name, pa, pb, zz, zt, group, level, cuts=()):
    w=Wall(pa,pb,.155)
    w.strip(name,name+' 可通行完成墙',zz,zt,cuts,group,level,(*SOURCE_PLAN,), 'inferred','wall')

def x_cuts(tag,base,intervals,z):
    return [door(tag+'-'+ident,x0-base,x1-base,z) for ident,x0,x1 in intervals]

def y_cuts(tag,base,intervals,z):
    return [door(tag+'-'+ident,y0-base,y1-base,z) for ident,y0,y1 in intervals]

# The downstairs kitchen uses a north staff corridor, with a separate slot for public pickup.
partition('L1-W-HOT-WEST',(17.12,-9.395),(17.12,-2.78),L1,L2-.229,ROOMS1,'L1',
          [Opening('L1-SERVING-PASS',.72,4.52,L1+1.06,L1+2.11,'pass')])
partition('L1-W-CHECK-TO-HOT',(20.42,-9.395),(20.42,-2.78),L1,L2-.229,ROOMS1,'L1',
          y_cuts('L1-D',-9.395,[('PREP',-6.38,-5.20)],L1))
partition('L1-W-CORRIDOR',(17.12,-2.78),(42.795,-2.78),L1,L2-.229,ROOMS1,'L1',
          x_cuts('L1-D',17.12,[('STAFF',18.18,19.41),('HOT',22.20,23.6),('SOUTH',25.96,27.91),
                               ('HOT2',29.22,30.58),('REAR',38.16,39.51)],L1))
partition('L1-W-S-WING',(28.18,-25.307),(28.18,-9.393),L1,L2-.229,ROOMS1,'L1',
          y_cuts('L1-D',-25.307,[('SAN',-22.36,-21.11),('COLD',-17.63,-16.37),('WASH',-12.57,-11.30)],L1))
partition('L1-W-WASH-TO-COLD',(28.138,-14.84),(34.269,-14.84),L1,L2-.229,ROOMS1,'L1')
partition('L1-W-COLD-TO-SAN',(28.138,-19.97),(34.269,-19.97),L1,L2-.229,ROOMS1,'L1')
partition('L1-W-TAIL-END',(34.58,-7.05),(34.58,-2.78),L1,L2-.229,ROOMS1,'L1')

# Upstairs zoning is based on the shallow serving hall and three documented historical rooms.
partition('L2-W-FOYER-TO-STORE',(20.79,-9.395),(20.79,-2.94),L2,21.965,ROOMS2,'L2',
          y_cuts('L2-D',-9.395,[('SERVICE-SIDE',-6.88,-5.67)],L2))
partition('L2-W-HALL-RIBBON',(20.79,-2.94),(42.795,-2.94),L2,21.965,ROOMS2,'L2',
          x_cuts('L2-D',20.79,[('FINISH',22.94,24.24),('SOUTH',26.0,28.06),
                                ('BACK-PREP',30.85,32.27),('EAST',37.19,38.49)],L2))
partition('L2-W-VIP-CORRIDOR',(28.29,-25.307),(28.29,-9.397),L2,21.965,ROOMS2,'L2',
          y_cuts('L2-D',-25.307,[('VIP3',-22.63,-21.46),('VIP2',-17.23,-16.05),('VIP1',-11.85,-10.64)],L2))
partition('L2-W-VIP-1-2',(28.255,-14.46),(34.27,-14.46),L2,21.965,ROOMS2,'L2')
partition('L2-W-VIP-2-3',(28.255,-19.77),(34.27,-19.77),L2,21.965,ROOMS2,'L2')
partition('L2-W-DISH-CORNER',(34.37,-7.05),(34.37,-2.94),L2,21.965,ROOMS2,'L2')

def chair(cid,x,y,z,angle,group,room,sources,level,arc=False):
    co,si=math.cos(angle),math.sin(angle)
    p=Parts()
    def t(u,v,h):
        return (x+co*u-si*v,y+si*u+co*v,z+h)
    def b(a,b,c,d,e,f):
        p.slab([t(a,c,0)[:2],t(b,c,0)[:2],t(b,d,0)[:2],t(a,d,0)[:2]],z+e,z+f)
    b(-.219,.219,-.203,.206,.423,.481)
    for a in (-.16,.16):
        p.rod(t(a,.164,0),t(a,.151,.436),.016)
        p.rod(t(a,-.174,0),t(a,-.185,.755 if arc else .81),.017)
    if arc:
        pts=[t(.171*math.cos(.05+3.04159*i/12),-.194,.713+.154*math.sin(.05+3.04159*i/12)) for i in range(13)]
        p.pipe(pts,.018)
        for u in (-.073,.073):
            p.rod(t(u,-.191,.56),t(u,-.191,.826),.012)
    else:
        b(-.203,.203,-.217,-.169,.645,.846)
    p.finish(cid,'足尺曲背椅' if arc else '足尺餐椅',group,'furniture','seat','inferred',sources,'obstacle',room,level)
    SEATS[level]+=1

def rect_table(cid,x,y,z,group,room,sources,level,wide=1.18,deep=.78):
    p=Parts()
    p.block(x-wide/2,x+wide/2,y-deep/2,y+deep/2,z+.711,z+.756)
    for i in (-1,1):
        for j in (-1,1):
            u,v=x+i*(wide*.35),y+j*(deep*.35)
            p.block(u-.023,u+.023,v-.023,v+.023,z,z+.714)
    p.finish(cid,'四人独立桌，面板、桌脚和连接条',group,'furniture','fixture','inferred',sources,'obstacle',room,level)

def round_table(cid,x,y,z,r,group,room,sources,level,seats):
    p=Parts()
    p.rod((x,y,z+.704),(x,y,z+.754),r,28)
    p.rod((x,y,z+.05),(x,y,z+.719),.10,14)
    p.rod((x,y,z+.018),(x,y,z+.055),r*.38,20)
    p.rod((x,y,z+.755),(x,y,z+.794),r*.55,22)
    p.finish(cid,'圆桌、转盘、桌脚与底盘',group,'furniture','fixture','inferred',sources,'obstacle',room,level)
    for i in range(seats):
        ang=2*math.pi*i/seats
        radius=r+.306
        chair(f'{cid}-CHAIR-{i+1:02}',x+math.cos(ang)*radius,y+math.sin(ang)*radius,z,
              ang+math.pi/2,group,room,sources,level)

for i,x in enumerate((5.15,8.21,11.29,14.49),1):
    y=-5.97
    key=f'L1-FREE-TABLE-{i:02}'
    rect_table(key,x,y,L1,ROOMS1,'L1-CUSTOMER',SOURCE_L1,'L1')
    for j,(u,v,a,arc) in enumerate([(x-.30,y-.61,0,True),(x+.30,y-.61,0,True),
                                    (x-.30,y+.61,math.pi,True),(x+.3,y+.61,math.pi,True)],1):
        chair(key+f'-SEAT-{j}',u,v,L1,a,ROOMS1,'L1-CUSTOMER',SOURCE_OLD_ROOM,'L1',arc)
for i,x in enumerate((4.74,7.36,9.96,12.57,15.3),1):
    y=-8.516
    p=Parts()
    p.block(x-.772,x+.772,-9.29,-8.842,L1,L1+.425)
    p.block(x-.772,x+.772,-9.31,-8.80,L1+.42,L1+.52)
    p.block(x-.772,x+.772,-9.323,-9.15,L1+.45,L1+1.06)
    p.finish(f'L1-BOOTH-{i}','西横条墙边座卡及厚背',ROOMS1,'furniture','seat','inferred',SOURCE_L1,
             'obstacle','L1-CUSTOMER','L1')
    SEATS['L1']+=2
    rect_table(f'L1-BOOTH-TABLE-{i}',x,y,L1,ROOMS1,'L1-CUSTOMER',SOURCE_L1,'L1',1.25,.60)
    for j,v in enumerate((x-.31,x+.31),1):
        chair(f'L1-BOOTH-{i}-CHAIR-{j}',v,y+.562,L1,math.pi,ROOMS1,'L1-CUSTOMER',SOURCE_L1,'L1')

# Front counter furniture is plausible equipment for the uses recorded in 2026.
def counter(cid,x0,x1,y0,y1,z,group,room,sources,level):
    p=Parts()
    p.block(x0+.044,x1-.035,y0+.041,y1-.044,z+.11,z+.922)
    p.block(x0,x1,y0,y1,z+.92,z+.978)
    p.block(x0+.054,x1-.053,y0+.065,y1-.061,z,z+.112)
    span=y1-y0
    for i in range(1,max(2,math.ceil(span/.59))):
        y=y0+span*i/math.ceil(span/.59)
        p.block(x0+.029,x0+.038,y-.008,y+.008,z+.115,z+.919)
    p.finish(cid,'实体柜身、台面和裙脚',group,'furniture','fixture','inferred',sources,'obstacle',room,level)

counter('L1-ORDER-COUNTER',15.72,16.59,-6.80,-3.78,L1,ROOMS1,'L1-CUSTOMER',SOURCE_L1,'L1')
counter('L1-PICKUP-COUNTER',16.13,17.35,-8.67,-7.02,L1,ROOMS1,'L1-SERVICE',SOURCE_L1,'L1')
counter('L1-PICKUP-BACK',18.57,19.26,-8.78,-6.97,L1,ROOMS1,'L1-SERVICE',SOURCE_L1,'L1')
counter('L1-RETURN-STATION',2.65,3.52,-5.54,-4.34,L1,ROOMS1,'L1-CUSTOMER',SOURCE_L1,'L1')

for i,y in enumerate((-6.22,-4.38),1):
    p=Parts()
    p.block(15.83,16.22,y-.20,y+.20,L1+.977,L1+1.013)
    p.rod((16.02,y,L1+1.012),(16.02,y,L1+1.241),.05)
    p.block(15.92,16.03,y-.224,y+.224,L1+1.183,L1+1.461)
    p.finish(f'L1-POS-{i}','推定自助点餐显示终端及台座',ROOMS1,'equipment','dark','inferred',
             SOURCE_L1,'obstacle','L1-CUSTOMER','L1')

def shelf(cid,x,y,z,dx,dy,h,group,room,sources,level,trays=False):
    p=Parts()
    for i in (0,1):
        for j in (0,1):
            u,v=x+i*dx,y+j*dy
            p.block(u-.018,u+.018,v-.018,v+.018,z+.009,z+h)
    for i in range(4):
        hz=z+.17+i*(h-.21)/4
        p.block(x-.023,x+dx+.023,y-.023,y+dy+.023,hz,hz+.035)
        if trays:
            for jj in range(3):
                u=x+dx*(.20+jj*.3)
                p.block(u-.105,u+.105,y+.075,y+dy-.09,hz+.037,hz+.073)
    p.finish(cid,'层架与逐层搁板',group,'equipment' if trays else 'furniture','kitchen','inferred',sources,'obstacle',room,level)

def prep_table(cid,x,y,z,dx,dy,group,room,sources,level):
    p=Parts()
    p.block(x,x+dx,y,y+dy,z+.843,z+.899)
    p.block(x+.05,x+dx-.05,y+.055,y+dy-.055,z+.218,z+.24)
    for i in (0,1):
        for j in (0,1):
            u,v=x+.058+i*(dx-.116),y+.054+j*(dy-.108)
            p.block(u-.022,u+.022,v-.022,v+.022,z,z+.844)
    p.finish(cid,'工作桌、支脚及下层托盘',group,'equipment','kitchen','inferred',sources,'obstacle',room,level)

def sink(cid,x,y,z,group,room,sources,level):
    p=Parts()
    p.block(x,x+1.55,y,y+.62,z+.855,z+.893)
    p.block(x+.07,x+1.47,y+.06,y+.57,z+.16,z+.209)
    for a in (x+.065,x+1.47):
        for b in (y+.064,y+.557):
            p.block(a-.021,a+.021,b-.021,b+.021,z,z+.865)
    for a in (x+.122,x+.833):
        p.block(a,a+.60,y+.098,y+.515,z+.896,z+.913)
        p.block(a,a+.6,y+.08,y+.10,z+.893,z+.995)
        p.block(a,a+.6,y+.512,y+.534,z+.893,z+.995)
        p.block(a,a+.019,y+.098,y+.515,z+.893,z+.995)
        p.block(a+.581,a+.6,y+.098,y+.515,z+.893,z+.995)
        p.pipe([(a+.3,y+.55,z+.899),(a+.3,y+.55,z+1.184),(a+.3,y+.38,z+1.184),(a+.3,y+.38,z+1.109)],.017)
    p.finish(cid,'双盆清洗台及水龙头',group,'equipment','kitchen','inferred',sources,'obstacle',room,level)

def refrigerator(cid,x,y,z,group,room,sources,level,dx=.94,dy=.72):
    p=Parts()
    p.block(x,x+dx,y,y+dy,z+.05,z+1.731)
    p.block(x+.016,x+dx-.016,y-.038,y+.003,z+.143,z+1.708)
    p.rod((x+dx-.135,y-.075,z+.84),(x+dx-.135,y-.075,z+1.20),.017)
    p.finish(cid,'柜式冷藏设备及开门执手',group,'equipment','kitchen','inferred',sources,'obstacle',room,level)

def cooker(cid,x,y,z,room):
    p=Parts()
    p.block(x,x+1.19,y,y+.78,z+.08,z+.87)
    p.block(x-.025,x+1.212,y-.022,y+.805,z+.86,z+.956)
    for u in (x+.29,x+.87):
        p.rod((u,y+.39,z+.935),(u,y+.39,z+.984),.182,12)
        p.rod((u,y+.39,z+.983),(u,y+.39,z+1.012),.111,12)
    p.finish(cid,'热区设备、边翻及烹饪盆口',ROOMS1,'equipment','kitchen','inferred',SOURCE_L1,'obstacle',room,'L1')

for i,x in enumerate((22.0,23.23,24.46),1):
    cooker(f'L1-COOK-{i}',x,-9.21,L1,'L1-HOT')
hood=Parts()
hood.extrusion([(21.88,-9.44,L1+2.03),(27.04,-9.44,L1+2.03),(27.04,-8.12,L1+2.03),(21.88,-8.12,L1+2.03)],
               [(22.08,-9.32,L1+2.51),(26.84,-9.32,L1+2.51),(26.84,-8.29,L1+2.51),(22.08,-8.29,L1+2.51)])
hood.rod((24.47,-8.69,L1+2.47),(24.47,-8.69,L1+3.54),.26,12)
hood.finish('L1-HOOD','实体板式排风罩、翻边及烟管',ROOMS1,'equipment','kitchen','inferred',SOURCE_L1,'obstacle','L1-HOT','L1')
prep_table('L1-PREP-FRONT',17.83,-8.47,L1,1.40,.64,ROOMS1,'L1-SERVICE',SOURCE_L1,'L1')
prep_table('L1-PREP-HOT',28.10,-6.88,L1,3.08,1.04,ROOMS1,'L1-HOT',SOURCE_L1,'L1')
refrigerator('L1-HOT-COOL',32.56,-8.62,L1,ROOMS1,'L1-HOT',SOURCE_L1,'L1')
sink('L1-WASH-SINK',31.93,-13.97,L1,ROOMS1,'L1-WASH',SOURCE_L1,'L1')
shelf('L1-WASH-RACK',31,-10.49,L1,2.92,.545,1.63,ROOMS1,'L1-WASH',SOURCE_L1,'L1',True)
counter('L1-WASH-CABINET',33.02,34.12,-12.7,-11.54,L1,ROOMS1,'L1-WASH',SOURCE_L1,'L1')
prep_table('L1-COLD-PREP',31.08,-17.65,L1,2.72,1.02,ROOMS1,'L1-COLD',SOURCE_L1,'L1')
refrigerator('L1-COLD-FRIDGE-1',31.96,-19.73,L1,ROOMS1,'L1-COLD',SOURCE_L1,'L1')
refrigerator('L1-COLD-FRIDGE-2',33.03,-19.73,L1,ROOMS1,'L1-COLD',SOURCE_L1,'L1')
sink('L1-SAN-BASINS',28.67,-20.85,L1,ROOMS1,'L1-SAN',SOURCE_L1,'L1')
def toilet(cid,x,y):
    p=Parts()
    p.block(x-.248,x+.248,y-.225,y+.24,L1,L1+.303)
    p.rod((x,y,L1+.282),(x,y,L1+.446),.235,16)
    p.block(x-.234,x+.234,y+.152,y+.345,L1+.31,L1+.78)
    p.finish(cid,'卫生洁具、底座和水箱',ROOMS1,'equipment','fixture',room='L1-SAN',walk='obstacle',level='L1')

toilet('L1-WC-1',32.15,-24.63)
toilet('L1-WC-2',33.45,-24.63)
block('L1-WC-PRIVACY','卫生间屏风隔断',(32.76,32.84,-25.27,-23.8,L1,17.58),ROOMS1,'wall','trim',
      walk='obstacle',level='L1')
shelf('L1-SAN-CLEAN',31.79,-20.79,L1,2.21,.56,1.68,ROOMS1,'L1-SAN',SOURCE_L1,'L1')
shelf('L1-EAST-RACK1',35.09,-6.66,L1,2.28,.64,1.82,ROOMS1,'L1-EAST',SOURCE_L1,'L1',True)
shelf('L1-EAST-RACK2',40.35,-6.66,L1,2.24,.64,1.78,ROOMS1,'L1-EAST',SOURCE_L1,'L1')
refrigerator('L1-EAST-PLANT',40.91,-4.41,L1,ROOMS1,'L1-EAST',SOURCE_L1,'L1')

for i,x in enumerate((5.15,8.56,11.95,15.37,18.72),1):
    for j,y in enumerate((-2.63,-7.16),1):
        round_table(f'L2-TABLE-{i:02}-{j}',x,y,L2,.779,ROOMS2,'L2-HALL',SOURCE_L2,'L2',6)
counter('L2-TEA-BAR',18.26,20.05,-9.05,-8.43,L2,ROOMS2,'L2-HALL',SOURCE_L2,'L2')
for i,y in enumerate((-12.45,-17.33,-22.58),1):
    room=f'L2-VIP-{i}'
    round_table(f'{room}-ROUND',31.27,y,L2,1.025,ROOMS2,room,SOURCE_L2,'L2',8)
    counter(f'{room}-SIDEBOARD',33.52,34.04,y-1.01,y+1.03,L2,ROOMS2,room,SOURCE_L2,'L2')
    p=Parts()
    mount_y=(-14.46+.152,-19.77+.152,-25.561+.246)[i-1]
    p.block(29.65,31.31,mount_y,mount_y+.034,L2+1.61,L2+2.04)
    p.finish(f'{room}-WALL-PANEL','包厢墙装框与压边',ROOMS2,'furniture','trim','inferred',SOURCE_L2,room=room,level='L2')

prep_table('L2-PLATING-TABLE',21.38,-8.72,L2,3.03,.81,ROOMS2,'L2-SERVICE',SOURCE_L2,'L2')
sink('L2-PREP-SINK',31.95,-8.86,L2,ROOMS2,'L2-SERVICE',SOURCE_L2,'L2')
shelf('L2-STORAGE-RACK',40.31,-6.57,L2,2.15,.53,1.76,ROOMS2,'L2-SERVICE',SOURCE_L2,'L2',True)
shelf('L2-CUP-RACK',35.18,-6.59,L2,2.28,.57,1.67,ROOMS2,'L2-SERVICE',SOURCE_L2,'L2')

# Flush light boxes and a suspended ceiling plane traced to the specific inside envelope.
inner_ceiling=[tuple(v) for v in inset(SHELL,.252)]
slab('L1-CEILING','首层吊顶平面及灯盘安装基面',inner_ceiling,18.945,18.983,ROOMS1,
     'ceiling','wall','inferred',SOURCE_OLD_ROOM,'','L1')
slab('L2-CEILING','二层吊顶平面',inner_ceiling,21.876,21.914,ROOMS2,
     'ceiling','wall','inferred',SOURCE_L2,'','L2')
for level,zz,ys,pts,group in [('L1',18.946,(-3.11,-7.08),(2.4,6.9,11.64,16.9,21.56,27.20,34.16),ROOMS1),
                              ('L2',21.877,(-3.25,-7.36),(2.8,6.12,10.56,14.96,18.48,23.5,30.0),ROOMS2)]:
    p=Parts()
    for x in pts:
        for y in ys:
            p.block(x-.306,x+.306,y-.22,y+.22,zz-.045,zz+.006)
            p.block(x-.274,x+.274,y-.187,y+.187,zz-.062,zz-.044)
    p.finish(f'{level}-LIGHTS','低吊灯盘和边框',group,'lighting','light','inferred',SOURCE_OLD_ROOM,level=level)

def set_path(cid,level,points,clear=.17):
    return {'id':cid,'level':level,'points':[world(p) for p in points],'clearance_m':clear}

def gp(x,y):
    return (x,y,mesh_grade(x,y))

Y_DOOR=-2.42
base_route=[gp(-9.44,Y_DOOR),gp(-6.12,Y_DOOR),gp(-5.46,Y_DOOR),
            (-5.08,Y_DOOR,APRON_LOWER_Z),(-4.69,Y_DOOR,L1)]
routes=[
    set_path('west-to-L1-hall','L1',base_route+[(-.32,Y_DOOR,L1),(.44,Y_DOOR,L1),
                                              (4.05,Y_DOOR,L1),(13.62,Y_DOOR,L1)],.22),
    set_path('west-to-L2-main','L2',base_route+[(-3.72,-4.10,L1),(-3.72,-5.61,L1),(-4.66,-5.61,L1),(-4.66,-6.675,L1)]
             +STAIR_POINTS['STAIR-01']+[(STAIR2_X,-6.675,TURN_Z),(STAIR2_X,-7.10,TURN_Z)]
             +STAIR_POINTS['STAIR-02']+[(STAIR2_X,TOP_Y-.70,L2),(3.15,TOP_Y-.70,L2),
                                       (3.15,-9.91,L2),(3.15,-9.20,L2),(3.15,-5.19,L2),
                                       (8.2,-5.19,L2)],.20)
]
def room_path(cid,level,z,*pt):
    routes.append(set_path(cid,level,[(x,y,z) for x,y in pt],.16))
room_path('L1-order-and-collection','L1',L1,(13.62,-2.42),(14.42,-3.2),(14.76,-5.13))
room_path('L1-staff-link-heat','L1',L1,(13.62,-2.42),(17.19,-1.58),(22.91,-1.58),(22.91,-4.11))
room_path('L1-staff-pickup-back','L1',L1,(17.19,-1.58),(18.82,-1.58),(18.82,-4.16))
room_path('L1-staff-wash','L1',L1,(22.91,-1.58),(26.81,-1.58),(26.81,-11.91),(29.45,-11.91))
room_path('L1-staff-cold','L1',L1,(26.81,-11.91),(26.81,-16.94),(29.19,-16.94))
room_path('L1-staff-san','L1',L1,(26.81,-16.94),(26.81,-21.72),(29.18,-21.72))
room_path('L1-staff-east','L1',L1,(26.81,-1.58),(38.82,-1.58),(38.82,-4.43))
room_path('L2-hall-crossing','L2',L2,(8.20,-5.19),(20.28,-5.19),(20.28,-1.28),(26.93,-1.28))
room_path('L2-route-vip1','L2',L2,(26.93,-1.28),(26.93,-11.25),(29.02,-11.25))
room_path('L2-route-vip2','L2',L2,(26.93,-11.25),(26.93,-16.65),(28.94,-16.65))
room_path('L2-route-vip3','L2',L2,(26.93,-16.65),(26.93,-22.03),(28.83,-22.03))
room_path('L2-route-finishing','L2',L2,(20.28,-1.28),(23.55,-1.28),(23.55,-4.43))
room_path('L2-route-east-storeroom','L2',L2,(26.93,-1.28),(37.84,-1.28),(37.84,-4.55))

SITE_CHECKS.extend([
    ('西入口校道',gp(-6.12,Y_DOOR)),
    ('西一级弧阶',(-5.09,Y_DOOR,APRON_LOWER_Z)),
    ('西门槛平台',(-.35,Y_DOOR,L1)),
    ('北墙脚',gp(13.22,.29)),
    ('南长边墙脚',gp(12.11,-9.82)),
    ('南翼墙脚',gp(30.04,-25.79)),
    ('东翼墙脚',gp(34.79,-18.42)),
    ('东端墙脚',gp(43.23,-6.36)),
    ('东后勤门外',(43.12,-2.16,L1)),
])

# The context collection is external to the linkable asset and invisible in ordinary standalone views.
for neighbor in INPUT['nearby_buildings']:
    if neighbor['part_id'][-6:] not in {'000062','000279'}:
        continue
    ring=neighbor['shape']['coordinates'][0][:-1]
    if neighbor['part_id'][-6:]=='000279':
        continue
    nb=Parts()
    shape=[local((x,y,0))[:2] for x,y in ring]
    nb.slab(shape,14.48,29.18)
    name='Diagnostic only 109 footprint'
    ob= create('REF-109',name,nb.v,nb.f,REFERENCE,'neighbor','floor','documented',
               ('FROZEN-280','MAP-SYSU-2026'))
    ob.hide_render=True
    ob.hide_set(True)

room_uses={
    'L1-CUSTOMER':'quick_service_dining','L1-SERVICE':'service_counter','L1-HOT':'kitchen',
    'L1-WASH':'dishwashing','L1-COLD':'cold_prep','L1-SAN':'washroom','L1-EAST':'utility_storage',
    'L2-HALL':'historical_dining','L2-VIP-1':'private_dining','L2-VIP-2':'private_dining',
    'L2-VIP-3':'private_dining','L2-SERVICE':'finishing_and_storage'
}
rooms=[]
for p in PLAN['room_program']:
    rid=p['id']
    rooms.append({'id':rid,'level':p['level'],'name':p['name'],'use':room_uses[rid],
                  'state':'inferred','source_ids':p['basis'],'fixture_ids':FIXTURES[rid]})
for level in ('L1','L2'):
    rooms.append({'id':level+'-CORRIDOR','level':level,'name':'后勤横廊及南翼侧廊','use':'corridor',
                  'state':'inferred','source_ids':SOURCE_PLAN,'fixture_ids':[]})
manifest={
    'part_id':PART,'entity_id':INPUT['entity_id'],'geometry_revision':INPUT['geometry_revision'],
    'scene':SCENE.name,'collection':CAMPUS.name,'design_revision':'107-R01',
    'levels':[{'id':level['id'],'floor_z_m':level['floor_z_m'],'state':'inferred',
              'source_ids':level['source']} for level in PLAN['levels']],
    'rooms':rooms,'control_points':CONTROL,'paths':routes,
    'site_contacts':[{'id':name,'xyz':world(xyz)} for name,xyz in SITE_CHECKS],
    'openings':OPENINGS,'site_grade':GROUND,'outline_check':PLAN['outline_check'],
    'model_seats':dict(SEATS),
    'modeled_epoch':'2026 restaurant operation with a historical reconstruction of the second level',
    'proven_current_operation':'南学五亲新餐厅（肯德基）',
    'historical_name':'五月餐厅',
    'uncertainties':'2026 肯德基层位和门面、二层现营业情况、完整实景后勤布局和部分屋顶标高待证。'
}
(ROOT/'model.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Keep the exact model unselected in the main Blender view and save the review setup.
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type=='VIEW_3D':
            reg=area.spaces.active.region_3d
            reg.view_location=Vector(world((20,-8,17.6)))
            reg.view_distance=53
            reg.view_rotation=(Vector(world((20,-8,17.6)))-Vector(world((-23,-38,43)))).to_track_quat('-Z','Y')
SCENE.world=bpy.data.worlds.new('107 diffuse studio')
SCENE.world.color=(.88,.89,.88)
SCENE.render.engine='BLENDER_WORKBENCH'
SCENE.display.shading.light='STUDIO'
SCENE.display.shading.studio_light='studio.sl'
SCENE.display.shading.color_type='MATERIAL'
SCENE.display.shading.show_cavity=True
SCENE.display.shading.cavity_type='BOTH'
bpy.context.preferences.filepaths.save_version=0
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'model.blend'),compress=True)
print(f'107 saved. {len(CAMPUS.all_objects)} editable components. {len(rooms)} functional and circulation rooms.')

