"""Editable 488 student residence, before the 2026 alterations.

Run Blender in the background with --python build_dorm137.py.  The small CAD
registration and triangulated profiles are stored in layout.json.
"""
from pathlib import Path
import bisect
import json
import math
import sys
from collections import Counter

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from bathroom_fixtures import basin as build_basin, shower as build_shower, toilet as build_toilet

DESIGN = json.loads((ROOT/'layout.json').read_text(encoding='utf-8'))
INPUT = json.loads((ROOT/'campus_input.json').read_text(encoding='utf-8-sig'))
SITE = DESIGN['terrain']
PART = INPUT['part_id']
Z0 = DESIGN['first_floor_z']
HEIGHTS = [Z0+x for x in DESIGN['levels_relative']]
LEVEL_IDS = [f'L{i:02}' for i in range(1,13)]+['RF']
CAD = 'D137-CAD26'
FENCE = 'D137-FENCE26'
DRONE = 'D137-DRONE24'
PUBLIC_ROOM = 'D137-ROOM25'
FROZEN = 'D137-V01'
ALL_ROOMS = []
ALL_PATHS = []
CONTROLS = []
ACCESS_POINTS = {}
MATS = {}
GROUPS = {}
CAMPUS = None


def xyz(u, v, z):
    e = DESIGN['east']; n = DESIGN['north']; p = DESIGN['origin']
    return (p[0]+e[0]*u+n[0]*v, p[1]+e[1]*u+n[1]*v, z)


def lv_code(level):
    return level or 'SITE'


class Geo:
    """Accumulate faces of one editable architectural or furnishing component."""
    def __init__(self):
        self.verts = []
        self.faces = []
        self.smooth_faces = set()

    def append(self, vertices, faces):
        offset = len(self.verts)
        self.verts.extend(vertices)
        self.faces.extend(tuple(offset+j for j in f) for f in faces)

    def prism(self, corners, base, top):
        if top-base < 1e-5:
            return
        edges = list(corners)
        if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(edges,edges[1:]+edges[:1])) < 0:
            edges.reverse()
        size = len(edges)
        verts = [(*p,base) for p in edges]+[(*p,top) for p in edges]
        faces = [tuple(reversed(range(size))),tuple(range(size,2*size))]
        faces += [(i,(i+1)%size,(i+1)%size+size,i+size) for i in range(size)]
        self.append(verts,faces)

    def box(self,u0,v0,z0,u1,v1,z1):
        a,b = sorted((u0,u1)); c,d = sorted((v0,v1))
        if min(b-a,d-c,z1-z0) < 1e-5:
            return
        self.prism([(a,c),(b,c),(b,d),(a,d)],z0,z1)

    def strip(self,a,b,thickness,base,top,offset=0.):
        ax,ay = a; bx,by = b
        distance = math.hypot(bx-ax,by-ay)
        if distance < .0001:
            return
        vx,vy = -(by-ay)/distance,(bx-ax)/distance
        ends = (offset-thickness/2,offset+thickness/2)
        self.prism([(ax+vx*ends[0],ay+vy*ends[0]),(bx+vx*ends[0],by+vy*ends[0]),
                    (bx+vx*ends[1],by+vy*ends[1]),(ax+vx*ends[1],ay+vy*ends[1])],base,top)

    def rod(self,a,b,radius,sides=10):
        origin = Vector(a); target = Vector(b); axis = target-origin
        if axis.length < 1e-5:
            return
        direction = axis.normalized()
        tangent = Vector((0,0,1)) if abs(direction.z)<.93 else Vector((1,0,0))
        x = direction.cross(tangent).normalized()
        y = direction.cross(x).normalized()
        radial = [(x*math.cos(2*math.pi*i/sides)+y*math.sin(2*math.pi*i/sides))*radius for i in range(sides)]
        verts = [tuple(origin+v) for v in radial]+[tuple(target+v) for v in radial]
        faces = [list(reversed(range(sides))),list(range(sides,sides*2))]
        faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        self.append(verts,faces)


def materials():
    shades = {
        'stucco':(.81,.82,.82), 'structure':(.83,.85,.85), 'edge':(.68,.71,.72),
        'paving':(.64,.68,.69), 'site':(.58,.62,.61), 'tile':(.86,.86,.84),
        'frame':(.94,.94,.93),'glazing':(.48,.55,.58), 'metal':(.72,.75,.76),
        'fabric':(.89,.88,.86),'wood':(.70,.71,.68),'door':(.75,.77,.76),
        'fixture':(.92,.92,.89),'equipment':(.64,.68,.69),'sill':(.76,.78,.77),
        'parapet':(.80,.81,.80),'panel':(.54,.60,.63),'tread':(.74,.76,.76),
    }
    for key, color in shades.items():
        mat = bpy.data.materials.new(key)
        neutral = sum(color)/3.
        mat.diffuse_color = (neutral,neutral,neutral,1.)
        MATS[key] = mat


def emit(g,label,role,mat,level=None,state='documented',sources=(CAD,),walk=None,room=None,control=False):
    if not g.faces:
        raise ValueError(f'Empty component {label}')
    identifier = f'{lv_code(level)}-{label}'
    mesh = bpy.data.meshes.new(identifier)
    mesh.from_pydata([xyz(*x) for x in g.verts],[],g.faces)
    mesh.update(calc_edges=True)
    for i in g.smooth_faces:
        mesh.polygons[i].use_smooth=True
    ob = bpy.data.objects.new(identifier,mesh)
    GROUPS[lv_code(level)].objects.link(ob)
    ob.data.materials.append(MATS[mat])
    for key,val in {'part_id':PART,'component_id':identifier,'role':role,'level_id':lv_code(level),'evidence_state':state,'source_ids_json':json.dumps(sources)}.items():
        ob[key]=val
    if walk:
        ob['walk_role']=walk
    if room:
        ob['room_id']=room
    if control:
        CONTROLS.append({'component_id':identifier,'vertex_index':0,'expected_xyz':list(xyz(*g.verts[0]))})
    return identifier


def profile(key,z_bottom,z_top):
    sheet=DESIGN['slabs'][key]
    vertices=sheet['verts']
    tris=sheet['faces']
    counts=Counter(tuple(sorted((a,b))) for face in tris for a,b in zip(face,face[1:]+face[:1]))
    n=len(vertices)
    mesh=Geo()
    mesh.verts=[(*p,z_bottom) for p in vertices]+[(*p,z_top) for p in vertices]
    mesh.faces=[tuple(reversed(face)) for face in tris]+[tuple(x+n for x in face) for face in tris]
    for face in tris:
        for a,b in zip(face,face[1:]+face[:1]):
            if counts[tuple(sorted((a,b)))]==1:
                mesh.faces.append((a,b,b+n,a+n))
    return mesh


def ground_at(u,v):
    us=SITE['u']; vs=SITE['v']; h=SITE['z']
    i=max(0,min(len(us)-2,bisect.bisect_right(us,u)-1))
    j=max(0,min(len(vs)-2,bisect.bisect_right(vs,v)-1))
    x=(u-us[i])/(us[i+1]-us[i]); y=(v-vs[j])/(vs[j+1]-vs[j])
    a,b,c,d=h[j][i],h[j][i+1],h[j+1][i+1],h[j+1][i]
    if x>=y:
        return (1-x)*a+(x-y)*b+y*c
    return (1-y)*a+x*c+(y-x)*d


def axes(a,b):
    distance=math.dist(a,b)
    direction=((b[0]-a[0])/distance,(b[1]-a[1])/distance)
    n=(-direction[1],direction[0])
    def p(distance,offset=0):
        return (a[0]+direction[0]*distance+n[0]*offset, a[1]+direction[1]*distance+n[1]*offset)
    return distance,p


def opening(p,w,sill,height,kind='window'):
    return {'pos':p,'width':w,'sill':sill,'height':height,'kind':kind}


def make_wall(level,label,a,b,z,top,holes=(),thickness=.18,state='documented',sources=(CAD,),control=False):
    distance,local=axes(a,b)
    g=Geo()
    frames=Geo()
    glazing=Geo()
    leaves=Geo()
    last=0.
    for hole in sorted(holes,key=lambda h:h['pos']):
        width=hole['width']; middle=hole['pos']; lo=middle-width/2; hi=middle+width/2
        if lo<last-.001 or hi>distance+.001 or lo<0:
            raise ValueError(f'Invalid opening on {label}: {lo:.3f}–{hi:.3f} vs {last:.3f},{distance:.3f}')
        sill=z+hole['sill']; lintel=sill+hole['height']; typ=hole['kind']
        g.strip(local(last),local(lo),thickness,z,top)
        g.strip(local(lo),local(hi),thickness,z,sill)
        g.strip(local(lo),local(hi),thickness,lintel,top)
        jamb=.043 if typ=='window' else .047
        for x0,x1 in ((lo,lo+jamb),(hi-jamb,hi)):
            frames.strip(local(x0),local(x1),thickness*.81,sill,lintel,offset=.009)
        if typ=='window':
            frames.strip(local(lo+jamb),local(hi-jamb),thickness*.74,sill,sill+.051,offset=.011)
            frames.strip(local(lo+jamb),local(hi-jamb),thickness*.74,lintel-.052,lintel,offset=.011)
            frames.strip(local(middle-.018),local(middle+.018),.048,sill+.052,lintel-.053,offset=.013)
            glazing.strip(local(lo+jamb),local(hi-jamb),.021,sill+.052,lintel-.053,offset=.014)
            if width>1.25:
                quarter=sill+(lintel-sill)*.68
                frames.strip(local(lo+jamb),local(hi-jamb),.043,quarter-.017,quarter+.017,offset=.013)
        else:
            frames.strip(local(lo+jamb),local(hi-jamb),thickness*.75,lintel-.057,lintel,offset=.009)
            if typ=='vestibule-door':
                leaf_width=(width-.15)/2
                for edge,sign,angle in ((lo+.062,1,68.),(hi-.062,-1,76.)):
                    a=math.radians(angle)
                    def leaf(t,normal=0.):
                        return local(edge+sign*(math.cos(a)*t-math.sin(a)*normal),.038+math.sin(a)*t+math.cos(a)*normal)
                    low=sill+.021; high=lintel-.066
                    for a0,a1 in ((0.,.063),(leaf_width-.063,leaf_width)):
                        leaves.strip(leaf(a0),leaf(a1),.047,low,high)
                    leaves.strip(leaf(.061),leaf(leaf_width-.061),.047,low,low+.40)
                    leaves.strip(leaf(.061),leaf(leaf_width-.061),.047,high-.058,high)
                    leaves.strip(leaf(.06),leaf(leaf_width-.06),.040,low+1.028,low+1.076)
                    glazing.strip(leaf(.064),leaf(leaf_width-.064),.018,low+.404,low+1.024)
                    glazing.strip(leaf(.064),leaf(leaf_width-.064),.018,low+1.080,high-.061)
                    for normal in (-.054,.054):
                        t=leaf(leaf_width-.171,normal)
                        leaves.rod((*t,low+.861),(*t,low+1.183),.015,10)
                        for h in (low+.872,low+1.174):
                            leaves.rod((*leaf(leaf_width-.171),h),(*t,h),.013,8)
            elif typ!='passage':
                swing=-1. if typ=='door-outward' else 1.
                pivot=local(lo+.065,swing*.025); end=local(lo+.078,swing*min(.68,width*.75))
                leaves.strip(pivot,end,.032,sill+.015,lintel-.062)
                if width>=1.55:
                    leaves.strip(local(hi-.065,swing*.03),local(hi-.078,swing*min(.64,width*.44)),.032,sill+.015,lintel-.062)
        last=hi
    g.strip(local(last),local(distance),thickness,z,top)
    asset=emit(g,label,'wall','stucco',level,state,sources,'obstacle',control=control)
    if frames.faces:
        emit(frames,label+'-frames','window' if glazing.faces else 'door','frame',level,'inferred',sources,'obstacle')
    if glazing.faces:
        emit(glazing,label+'-glazing','window','glazing',level,'inferred',sources,'obstacle')
    if leaves.faces:
        emit(leaves,label+'-leaves','door','door',level,'inferred',sources,'obstacle')
    return asset


def role_for_floor(local):
    if local==0:
        return 'ground'
    if local==1:
        return 'second'
    if local==12:
        return 'roof'
    return 'bedroom'


def init_scene():
    global CAMPUS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='SYSU_SC_488_Existing'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.0
    scene['building']='南校园488栋研究生宿舍'
    scene['era']='2026 renovation pre-existing state'
    scene['reference_origin']='EPSG:32649 / V01; EGM2008 project display'
    scene['official_height_m']=36.8
    scene['local_highest_relative_m']=38.96
    CAMPUS=bpy.data.collections.new('Campus_Model')
    scene.collection.children.link(CAMPUS)
    for level in ('SITE',*LEVEL_IDS):
        group=bpy.data.collections.new(level)
        CAMPUS.children.link(group)
        GROUPS[level]=group
    materials()
    return scene


def floor_and_ground():
    terrain=Geo()
    terrain.append(SITE['verts'],SITE['faces'])
    emit(terrain,'courtyard-display-patch','site','site',None,'inferred',(FROZEN,FENCE),'support',control=True)
    plinth=profile('foundation',13.68,Z0-.195)
    emit(plinth,'stepped-foundation-support','foundation','edge',None,'inferred',(FROZEN,FENCE),'obstacle')
    for i, level in enumerate(LEVEL_IDS):
        z=HEIGHTS[i]
        thickness=.175 if level!='RF' else .215
        mesh=profile(role_for_floor(i),z-thickness,z)
        emit(mesh,'main-floor-slab','floor','structure',level,'documented',(CAD,FENCE),'support',control=i in (0,5,12))
    annex=profile('annex',HEIGHTS[1]-.18,HEIGHTS[1]+.065)
    emit(annex,'northwest-low-roof','roof','structure',None,'documented',(CAD,FENCE),'support')
    # Four outdoor treads, from preserved courtyard at +15.21m to the actual sill plane.
    u=DESIGN['entry_u']
    entry=Geo()
    for i in range(4):
        y0=-1.99+.34*i
        entry.box(u-1.75,y0,Z0-.72,u+1.75,y0+.34,Z0-.45+.15*i)
    entry.box(u-1.75,-.63,Z0-.31,u+1.75,-.36,Z0)
    emit(entry,'south-entry-outdoor-stairs','stair','tread',None,'inferred',(CAD,FROZEN),'support',control=True)
    nosing=Geo()
    for i in range(4):
        y=-1.99+.34*i
        nosing.box(u-1.76,y-.017,Z0-.465+.15*i,u+1.76,y+.026,Z0-.45+.15*i)
    emit(nosing,'entry-tread-stone-nosings','site_detail','sill',None,'inferred',(CAD,FROZEN))
    patio=Geo()
    for v0,v1 in [(-4.20,-3.66),(-3.63,-3.07),(-3.04,-2.47),(-2.44,-2.02)]:
        patio.box(u-2.11,v0,Z0-.63,u+2.11,v1,Z0-.587)
    emit(patio,'entry-granite-landing-paving','site','paving',None,'inferred',(CAD,FROZEN),'support')
    railing=Geo()
    for x in (u-1.68,u+1.68):
        for y,z in [(-2.06,Z0-.60),(-1.18,Z0-.15),(-.35,Z0)]:
            railing.rod((x,y,z),(x,y,z+.88),.026,10)
        railing.rod((x,-2.06,Z0+.28),(x,-.38,Z0+.89),.027,12)
    emit(railing,'entry-handrails','railing','metal',None,'inferred',(CAD,FROZEN),'obstacle')
    threshold=Geo()
    threshold.box(u-1.22,-.69,Z0-.045,u+1.22,-.29,Z0+.012)
    emit(threshold,'lobby-stone-sill','threshold','sill','L01','inferred',(CAD,),'support')
    entry_route=[(u,-5.4,ground_at(u,-5.4)),(u,-4.43,ground_at(u,-4.43)),
                 (u,-3.93,Z0-.587),(u,-3.30,Z0-.587),(u,-2.65,Z0-.587),
                 (u,-2.17,Z0-.587)]+[(u,-1.82+.34*i,Z0-.45+.15*i) for i in range(4)]
    entry_route += [(u,-.52,Z0+.012),(u,.10,Z0),(u,1.35,Z0),(u,2.45,Z0)]
    ACCESS_POINTS['outside_start_to_lobby']=entry_route
    return [{'id':name,'xyz':list(xyz(u,v,ground_at(u,v)))} for name,u,v in
            [('west_foot',-1.84,8.3),('east_foot',42.82,12.4),('north_foot',35.2,19.32),
             ('south_foot',10.7,-1.23),('annex_foot',2.1,15.47)]] + [
            {'id':'lobby_entry_sill','xyz':list(xyz(u,-.52,Z0+.012))}]

WEST_S=[(0.,4.2),(4.2,8.4),(8.4,12.6),(12.6,16.8),(16.8,21.),(21.,25.2)]
WEST_N=[(4.2,8.4),(8.4,12.6),(12.6,16.8),(16.8,21.)]
EAST_SPANS=[(25.90,30.10),(30.10,34.30),(34.30,38.50),(38.50,42.50)]
BAY_ROWS=[('SW',0.,-1.,[4.205,12.62,21.06]),('NW',11.5,1.,[8.43,16.84]),
          ('SE',6.60,-1.,[30.06,38.48]),('NE',18.10,1.,[30.08,38.50])]


def room_façade_openings(intervals, origin, shift=0.):
    result=[]
    for j,(start,end) in enumerate(intervals):
        center=(start+end)/2-origin
        outer=-.78 if j%2==0 else .82
        inner=.82 if j%2==0 else -.78
        result.extend([opening(center+inner+shift,.92,0.,2.10,'passage'),
                       opening(center+outer+shift,1.13,.86,1.29)])
    return result


def exterior_envelope(i):
    level=LEVEL_IDS[i]; z=HEIGHTS[i]; top=HEIGHTS[i+1]-0.10
    if i==0:
        south_w=[opening(x,2.20,.93,1.72) for x in (2.10,6.30,10.50,14.70,23.10)]
        south_w+=[opening(17.85,1.12,0.,2.25,'door')]
        north_w=[opening(x-4.20,1.72,1.05,1.25) for x in (6.25,10.55,14.70,18.95)]
        south_e=[opening(x-26.34,1.03,1.04,1.42) for x in (32.7,37.20,40.90)]
        north_e=[opening(x-21.,1.78,.96,1.54) for x in (27.85,36.25)]
        north_e+=[opening(24.59-21.,1.50,0.,2.48,'door')]
    else:
        south_w=room_façade_openings(WEST_S,0.)
        north_w=room_façade_openings(WEST_N,4.20)
        south_e=room_façade_openings(EAST_SPANS,26.34)
        north_e=room_façade_openings(EAST_SPANS,21.)
        north_e+=[opening(24.05-21.,.87,.96,1.20)]
    walls=[
        ('south-west-wing',(0.,0.),(25.20,0.),south_w),
        ('west-south-return',(0.,0.),(0.,4.89),[opening(1.82,.72,.96,1.31)] if i else ()),
        ('west-offset',(0.,4.89),(-1.62,4.89),()),
        ('west-end',(-1.62,4.89),(-1.62,12.10),[opening(4.76,2.03,.72,1.72),opening(1.35,.46,1.02,1.32)] if i else [opening(2.30,1.17,.82,1.42)]),
        ('west-north-offset',(-1.62,12.10),(4.20,12.10),[opening(3.67,.84,.91,1.34)] if i else [opening(2.84,1.02,0.,2.18,'door')]),
        ('west-north-joint',(4.20,12.1),(4.20,11.50),()),
        ('north-west-wing',(4.20,11.50),(20.68,11.50),north_w),
        ('north-step-low',(20.68,11.50),(20.68,14.84),[opening(1.84,.85,.95,1.27)]),
        ('north-step-offset',(20.68,14.84),(21.,14.84),()),
        ('north-step-high',(21.,14.84),(21.,18.10),[opening(1.72,.89,.99,1.23)]),
        ('north-east-wing',(21.,18.10),(42.50,18.10),north_e),
        ('east-end',(42.50,6.60),(42.50,18.10),[opening(5.75,.88,.91,1.58),opening(2.0,.49,1.05,1.21)] if i else [opening(5.48,1.01,.91,1.31)]),
        ('south-east-wing',(26.34,6.60),(42.50,6.60),south_e),
        ('south-east-fold',(27.48,3.40),(26.34,6.60),[opening(1.67,.82,.96,1.29)]),
        ('south-east-recess',(27.48,3.40),(31.20,3.40),[opening(1.68,1.18,.77,1.52)]),
        ('south-east-return',(31.20,-.60),(31.20,3.40),[opening(2.31,.78,.97,1.17)] if i else ()),
        ('south-entry-face',(25.20,-.60),(31.20,-.60),[opening(DESIGN['entry_u']-25.20,2.12,0.,2.45,'vestibule-door'),opening(4.63,1.13,1.10,1.22)] if not i else [opening(2.25,1.52,.93,1.38)]),
        ('south-entry-step',(25.20,0.),(25.20,-.60),()),
    ]
    for label,a,b,holes in walls:
        make_wall(level,label,a,b,z,top,holes,.19,'documented',(CAD,FENCE,DRONE),control=label=='east-end' and i==11)
    if i==0:
        annex_geometry=Geo()
        u0,v0,u1,v1=DESIGN['annex_box']
        annex_geometry.strip((u0,v1),(u1,v1),.16,z,z+3.17)
        annex_geometry.strip((u0,v0),(u0,v1),.16,z,z+3.17)
        annex_geometry.strip((u1,v0),(u1,v1),.16,z,z+3.17)
        emit(annex_geometry,'northwest-low-annex-walls','wall','stucco',level,'documented',(CAD,FENCE),'obstacle')
        south_entry_detail(z)
    slab_band=Geo()
    p=DESIGN['outer_ring']
    for a,b in zip(p,p[1:]):
        slab_band.strip(a,b,.105,z-.168,z-.065)
    emit(slab_band,'cast-floor-edge-line','slab_edge','edge',level,'photo_estimated',(DRONE,CAD,FENCE))
    if i:
        balcony_geometry(level,z)
        dev=Geo()
        for u,v,w,h in ((21.46,11.8,.31,.30),(-1.45,11.94,.31,.31),(42.31,17.75,.34,.33),(25.39,-.49,.37,.35)):
            dev.box(u-w/2,v-h/2,z,u+w/2,v+h/2,top)
        emit(dev,'corner-return-piers','wall','structure',level,'photo_estimated',(DRONE,CAD))


def south_entry_detail(z):
    u=DESIGN['entry_u']
    canopy=Geo()
    canopy.box(u-1.56,-1.72,z+2.62,u+1.55,-.55,z+2.79)
    canopy.box(u-1.59,-1.75,z+2.70,u+1.59,-1.60,z+2.79)
    for x in (u-1.12,u+1.12):
        canopy.box(x-.058,-.99,z+2.49,x+.058,-.58,z+2.62)
    emit(canopy,'pre-renovation-entry-drip-canopy','canopy','structure','L01','photo_estimated',(CAD,DRONE),'obstacle')
    columns=Geo()
    for x in (u-1.19,u+1.19):
        columns.box(x-.135,-.81,z,x+.135,-.53,z+2.64)
        columns.box(x-.18,-.85,z,x+.18,-.50,z+.21)
        columns.box(x-.16,-.82,z+2.53,x+.16,-.51,z+2.64)
    emit(columns,'lobby-entrance-pilasters','wall','stucco','L01','inferred',(CAD,DRONE),'obstacle')
    north=Geo()
    for i in range(4):
        near=18.10+.31*i
        north.box(23.83,near,Z0-.81,25.33,near+.31,Z0-.15*i)
    emit(north,'north-service-entry-treads','stair','tread','L01','inferred',(CAD,FROZEN),'support')


def balcony_geometry(level,z):
    for key,at,direction,positions in BAY_ROWS:
        parapets=Geo(); caps=Geo(); divisions=Geo(); fixtures=Geo()
        for center in positions:
            yz=at+direction*.93
            line=( (center-3.20,at+direction*.075),(center-2.60,yz),
                    (center+2.60,yz),(center+3.20,at+direction*.075))
            for a,b in zip(line,line[1:]):
                parapets.strip(a,b,.14,z+.12,z+1.01)
                caps.strip(a,b,.181,z+.995,z+1.073)
            divisions.strip((center,at+.07*direction),(center,yz-.15*direction),.093,z+.016,z+1.83)
            for x in (center-2.01,center+2.01):
                y=at+.15*direction
                fixtures.box(x-.31,y-.105,z+1.86,x+.31,y+.105,z+2.22)
                for shift in (-.20,.20):
                    fixtures.box(x+shift-.026,y-.125,z+1.78,x+shift+.026,y+.125,z+1.87)
        for g,label,role,material in ((parapets,'original-solid-balcony-fronts','railing','parapet'),(caps,'top-drip-caps','trim','sill'),(divisions,'inter-bay-dividers','wall','stucco'),(fixtures,'balcony-outdoor-ac','equipment','equipment')):
            emit(g,f'{key}-{label}',role,material,level,'photo_estimated',(CAD,DRONE), 'obstacle' if role in ('railing','wall') else None)


def stair_specs(level):
    return [
        ('east',20.73,24.42,25.55,11.57,12.26,13.58,14.24),
        ('west',-1.54,2.91,4.03,5.06,5.73,7.14,7.82),
    ]


def core_walls(i):
    level=LEVEL_IDS[i]; z=HEIGHTS[i]; top=HEIGHTS[i+1]-.095 if i<12 else z+3.63
    for tag,u0,u1,u2,y0,low,high,y1 in stair_specs(level):
        if i==12:
            top=z+(3.48 if tag=='east' else 2.57)
        forward=[opening(12.33-y0,1.16,0.,2.23,'door-outward')] if tag=='east' else [opening(5.86-y0,1.08,0.,2.21,'door-outward')]
        make_wall(level,f'{tag}-stair-east-doorwall',(u2,y0),(u2,y1),z,top,forward,.16,'documented',(CAD,))
        make_wall(level,f'{tag}-stair-west-wall',(u0,y0),(u0,y1),z,top,(),.16,'documented',(CAD,))
        south=[opening(24.96-u0,1.02,0.,2.18,'door-outward')] if tag=='east' else ([opening(3.47-u0,.92,0.,2.13,'passage')] if 1<=i<12 else [])
        make_wall(level,f'{tag}-stair-south-wall',(u0,y0),(u2,y0),z,top,south,.16,'documented',(CAD,))
        north=[opening((24.97 if tag=='east' else 3.51)-u0,.90,0.,2.12,'passage')] if 1<=i<12 else []
        make_wall(level,f'{tag}-stair-north-wall',(u0,y1),(u2,y1),z,top,north,.16,'documented',(CAD,))
    if i==12:
        top=z+2.62
    for e,(u0,y0,u1,y1) in enumerate(DESIGN['elevators'],start=1):
        core=Geo()
        core.strip((u0,y0),(u0,y1),.16,z,top)
        core.strip((u0,y0),(u1,y0),.16,z,top)
        core.strip((u0,y1),(u1,y1),.16,z,top)
        emit(core,f'lift-{e}-shaft-three-walls','wall','structure',level,'documented',(CAD,),'obstacle')
        door_side=Geo()
        center=(y0+y1)/2
        door_side.strip((u1,y0),(u1,center-.56),.17,z,top)
        door_side.strip((u1,center+.56),(u1,y1),.17,z,top)
        door_side.strip((u1,center-.56),(u1,center+.56),.17,z+2.20,top)
        emit(door_side,f'lift-{e}-portal-wall','wall','structure',level,'documented',(CAD,),'obstacle')
        doors=Geo(); doors.box(u1-.039,center-.529,z+.033,u1+.027,center-.011,z+2.17)
        doors.box(u1-.039,center+.011,z+.033,u1+.027,center+.529,z+2.17)
        doors.box(u1+.032,center+.63,z+1.05,u1+.08,center+.73,z+1.28)
        emit(doors,f'lift-{e}-paired-cabin-doors-and-call','equipment','equipment',level,'documented',(CAD,),'obstacle')
        if i==0:
            car=Geo(); car.box(u0+.13,y0+.13,z-.055,u1-.065,y1-.13,z-.008)
            car.box(u0+.13,y0+.13,z+2.19,u1-.065,y1-.13,z+2.26)
            emit(car,f'lift-{e}-cabin-floor-and-ceiling','equipment','metal',level,'inferred',(CAD,),'support')


def extrude_cast_flight(geometry,steps,lane):
    """Extrude a continuous stepped section with a sloping solid waist."""
    ordered=sorted(steps)
    outline=[point for a,b,z in ordered for point in ((a,z),(b,z))]
    # The two underside levels follow the going, with solid concrete into the risers.
    outer_a,_,first_rise=ordered[0]
    _,outer_b,last_rise=ordered[-1]
    outline += [(outer_b,last_rise-.29),(outer_a,first_rise-.29)]
    count=len(outline)
    vertices=[(u,lane-.57,z) for u,z in outline]+[(u,lane+.57,z) for u,z in outline]
    faces=[tuple(reversed(range(count))),tuple(range(count,2*count))]
    faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
    geometry.append(vertices,faces)


def build_stairs(i):
    level=LEVEL_IDS[i]; z=HEIGHTS[i]; next_z=HEIGHTS[i+1]
    for tag,west,east,eastwall,south,lane1,lane2,north in stair_specs(level):
        treads=Geo(); rails=Geo(); nosings=Geo()
        mid = z+1.90 if i==0 else (z+next_z)/2
        lower_count,upper_count=(11,9) if i==0 else (9,9)
        run_end=west+1.13
        run=east-run_end
        lower=[]; higher=[]
        lower_sections=[]; upper_sections=[]
        for j in range(lower_count):
            a=east-run*(j+1)/lower_count; b=east-run*j/lower_count
            y=z+(j+1)*(mid-z)/lower_count
            lower_sections.append((a,b,y))
            nosings.box(b-.029,lane1-.585,y-.027,b+.018,lane1+.585,y)
            lower.append(((a+b)/2,lane1,y))
        for j in range(upper_count):
            a=run_end+run*j/upper_count; b=run_end+run*(j+1)/upper_count
            y=mid+(j+1)*(next_z-mid)/upper_count
            upper_sections.append((a,b,y))
            nosings.box(a-.018,lane2-.585,y-.027,a+.029,lane2+.585,y)
            higher.append(((a+b)/2,lane2,y))
        extrude_cast_flight(treads,lower_sections,lane1)
        extrude_cast_flight(treads,upper_sections,lane2)
        treads.box(run_end-.068,lane1-.56,mid-.277,run_end+.068,lane1+.56,mid-.017)
        treads.box(run_end-.066,lane2-.56,mid-.219,run_end+.066,lane2+.56,mid-.019)
        treads.box(east-.047,lane1-.56,z-.148,east+.067,lane1+.56,z-.009)
        treads.box(east-.051,lane2-.56,next_z-.267,east+.063,lane2+.56,next_z-.012)
        treads.box(west+.07,south+.045,mid-.18,run_end,north-.045,mid)
        treads.box(east-.015,south+.045,z-.18,eastwall-.015,north-.045,z)
        for coords,side in ((lower,lane1+.526),(higher,lane2-.526)):
            for uj,vj,zj in coords[::2]:
                rails.rod((uj,side,zj-.016),(uj,side,zj+.90),.023,10)
                rails.rod((uj,side,zj-.010),(uj,side,zj+.026),.038,18)
            a=coords[0]; b=coords[-1]
            rails.rod((a[0],side,a[2]+.9),(b[0],side,b[2]+.9),.025,12)
        emit(treads,f'{tag}-stair-flight-to-{LEVEL_IDS[i+1]}','stair','tread',level,'documented',(CAD,),'support',control=i==3 and tag=='east')
        emit(rails,f'{tag}-handrail-to-{LEVEL_IDS[i+1]}','railing','metal',level,'photo_estimated',(CAD,DRONE),'obstacle')
        emit(nosings,f'{tag}-stone-nosings-to-{LEVEL_IDS[i+1]}','trim','edge',level,'documented',(CAD,))
        route=[(east+.43,lane1,z),*lower, (west+.59,lane1,mid),(west+.59,lane2,mid),
               *higher,(east+.43,lane2,next_z),(east+.43,lane1,next_z)]
        ACCESS_POINTS[(tag,level)]=route

def path_record(identifier,level,points,clr=.16):
    ALL_PATHS.append({'id':identifier,'level':level,'points':[list(xyz(*point)) for point in points],'clearance_m':clr})


def register_room(level,identifier,name,use,state,items,source=(CAD,)):
    ALL_ROOMS.append({'id':identifier,'level':level,'name':name,'use':use,'state':state,
                      'fixture_ids':items,'source_ids':list(source)})


def cell_style(geo,xy,s0,d0,z0,s1,d1,z1):
    p=xy(s0,d0); q=xy(s1,d1)
    geo.box(p[0],p[1],z0,q[0],q[1],z1)


def bed_furniture(geo,linens,xy,x,d,z):
    cell_style(geo,xy,x-.46,d-.96,z+.19,x+.46,d+.96,z+.34)
    for a in (x-.39,x+.39):
        for b in (d-.86,d+.86):
            cell_style(geo,xy,a-.031,b-.032,z,a+.031,b+.032,z+.22)
    cell_style(geo,xy,x-.47,d+.91,z+.22,x+.47,d+.98,z+.74)
    cell_style(geo,xy,x-.47,d-.97,z+.16,x+.47,d-.90,z+.49)
    cell_style(linens,xy,x-.424,d-.89,z+.34,x+.424,d+.89,z+.50)
    cell_style(linens,xy,x-.32,d+.41,z+.502,x+.32,d+.76,z+.586)


def desk_set(geo,xy,side,d,z,sign):
    cell_style(geo,xy,side-.32,d-.45,z+.707,side+.32,d+.45,z+.758)
    for a in (side-.27,side+.27):
        for b in (d-.365,d+.365):
            cell_style(geo,xy,a-.023,b-.024,z,a+.023,b+.024,z+.706)
    cell_style(geo,xy,side-.29,d+.20,z+.59,side+.29,d+.41,z+.706)
    chair=side+.46*sign
    cell_style(geo,xy,chair-.19,d-.185,z+.440,chair+.19,d+.187,z+.481)
    cell_style(geo,xy,chair-.17,d+.168,z+.480,chair+.17,d+.209,z+.81)
    for a in (chair-.152,chair+.152):
        for b in (d-.151,d+.151):
            cell_style(geo,xy,a-.021,b-.022,z,a+.021,b+.022,z+.440)
    # Small raised shelving rail physically supported by the desk.
    cell_style(geo,xy,side-.305,d-.425,z+.76,side-.261,d+.425,z+1.14)
    cell_style(geo,xy,side-.306,d-.425,z+1.09,side-.02,d+.425,z+1.136)


def dwell_group(level,z,top,key,intervals,v0,wall,unit_name):
    direction=1 if wall>v0 else -1
    span=abs(wall-v0)
    for j,(u0,u1) in enumerate(intervals):
        w=u1-u0
        if w<3.55:
            raise ValueError('Room narrowed below a viable double study room')
        room=f'{level}-{key}-{j+1:02d}'
        def xy(s,d):
            return (u0+s,v0+direction*d)
        def wall_at(code,a,b,opening_list=()):
            return make_wall(level,f'{key}-{j+1:02d}-{code}',xy(*a),xy(*b),z,top,opening_list,.142,'inferred',(CAD,PUBLIC_ROOM))
        if j==0:
            wall_at('first-side-wall',(0,0),(0,span))
        wall_at('partition-eastern-edge',(w,0),(w,span))
        west_first=key=='WS' and j==0
        entry_s=3.47 if west_first else (.97 if j%2==0 else w-.97)
        if direction>0:
            wall_at('corridor-door-wall',(0,0),(w,0),[opening(entry_s,.92,0.,2.09,'door')])
        else:
            wall_at('corridor-door-wall',(w,0),(0,0),[opening(w-entry_s,.92,0.,2.09,'door')])
        bath_left=west_first or j%2==1
        bath_a=.08 if bath_left else w-1.75
        bath_b=1.75 if bath_left else w-.08
        bath_door=bath_a+.55 if not bath_left else bath_b-.55
        divider=bath_b if bath_left else bath_a
        wall_at('bath-side-wall',(divider,.07),(divider,1.74))
        if direction>0:
            wall_at('bath-door-wall',(bath_b,1.74),(bath_a,1.74),[opening(bath_b-bath_door,.70,0.,2.02,'door')])
        else:
            wall_at('bath-door-wall',(bath_a,1.74),(bath_b,1.74),[opening(bath_door-bath_a,.70,0.,2.02,'door')])
        style=f'{key}-{j+1:02}'
        beds=Geo(); linens=Geo(); desks=Geo(); cabinet=Geo(); env=Geo()
        for x in (.69,w-.69):
            bed_furniture(beds,linens,xy,x,span-1.29,z)
        desk_set(desks,xy,.375,2.12,z,1)
        desk_set(desks,xy,w-.375,2.12,z,-1)
        closet_s=2.37 if west_first else (.42 if not bath_left else w-.42)
        cell_style(cabinet,xy,closet_s-.28,.35,z,closet_s+.28,1.11,z+1.87)
        for k in (.42,.83):
            cell_style(cabinet,xy,closet_s-.297,k,z+1.11,closet_s+.298,k+.027,z+1.41)
        mx,my=xy(w-1.03,span-.11)
        env.box(mx-.37,my-.115,z+2.26,mx+.37,my+.115,z+2.50)
        center=xy(w*.5,2.81)
        env.rod((*center,z+2.43),(*center,z+2.67),.073,12)
        for angle in (0.,2.094,4.188):
            blade=Geo()
            a=Vector(center); b=a+Vector((math.cos(angle),math.sin(angle)))*.43
            blade.strip(tuple(a),tuple(b),.096,z+2.46,z+2.489)
            env.append(blade.verts,blade.faces)
        things=[emit(beds,f'{style}-timber-bed-frames','furniture','wood',level,'documented',(CAD,PUBLIC_ROOM),'obstacle',room),
                emit(linens,f'{style}-mattresses-and-pillows','furniture','fabric',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',room),
                emit(desks,f'{style}-study-desks-and-chairs','furniture','wood',level,'documented',(CAD,PUBLIC_ROOM),'obstacle',room),
                emit(cabinet,f'{style}-wardrobe-and-handles','furniture','wood',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',room),
                emit(env,f'{style}-air-conditioner-and-fan','equipment','equipment',level,'documented',(CAD,PUBLIC_ROOM),None,room)]
        register_room(level,room,f'{unit_name}{j+1:02} 双人寝室','dormitory','documented',things,(CAD,PUBLIC_ROOM))
        toilet=Geo(); basin=Geo(); trim=Geo(); shower=Geo(); wet=Geo()
        toilet_center=(bath_b-.34) if not bath_left else (bath_a+.34)
        build_toilet(toilet,trim,xy,toilet_center,.52,z)
        basin_center=(bath_a+.31) if not bath_left else (bath_b-.31)
        build_basin(basin,trim,xy,basin_center,.44,z)
        cell_style(trim,xy,basin_center-.20,.153,z+.99,basin_center+.20,.181,z+1.59)
        shower_center=(bath_b-.17) if not bath_left else (bath_a+.17)
        build_shower(shower,xy,shower_center,1.06,z,1 if bath_left else -1)
        cell_style(wet,xy,bath_a+.074,.078,z-.009,bath_b-.075,1.67,z+.007)
        bath_id=room+'-BATH'
        emit(wet,f'{style}-bath-tile-finish','floor','tile',level,'inferred',(CAD,PUBLIC_ROOM),'support',bath_id)
        bath_items=[emit(toilet,f'{style}-toilet-bowl-seat-and-cistern','equipment','fixture',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',bath_id),
                    emit(basin,f'{style}-curved-basin-and-pedestal','equipment','fixture',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',bath_id),
                    emit(trim,f'{style}-basin-faucet-and-waste','equipment','metal',level,'inferred',(CAD,PUBLIC_ROOM),None,bath_id),
                    emit(shower,f'{style}-shower-head-hose-and-grate','equipment','metal',level,'inferred',(CAD,PUBLIC_ROOM),None,bath_id)]
        register_room(level,bath_id,f'{unit_name}{j+1:02} 独立卫生间','bathroom','documented',bath_items,(CAD,PUBLIC_ROOM))
        balcony=Geo(); px=(w-.88); dx=span+.53 if not key=='NW' else span+.52
        x,y=xy(px,dx)
        balcony.rod((x-.31,y,z+2.18),(x+.31,y,z+2.18),.018,10)
        balcony.rod((x-.31,y,z+2.18),(x-.31,y,z+2.64),.013,8)
        balcony.rod((x+.31,y,z+2.18),(x+.31,y,z+2.64),.013,8)
        balcony_id=room+'-BAL'
        bal_items=[emit(balcony,f'{style}-balcony-drying-rail','equipment','metal',level,'inferred',(CAD,PUBLIC_ROOM),None,balcony_id)]
        register_room(level,balcony_id,f'{unit_name}{j+1:02} 阳台','balcony','documented',bal_items,(CAD,PUBLIC_ROOM))
        local=[(entry_s,-.69),(entry_s,-.17),(entry_s,.26),(entry_s,1.49),(w*.5,1.59),(w*.5,2.57)]
        path_record(room+'-door-from-corridor',level,[(*xy(a,b),z) for a,b in local],.12)
        bpath=[(w*.50,2.57),(w*.50,2.26),(bath_door,2.03),(bath_door,1.80),(bath_door,1.30)]
        path_record(bath_id+'-door-from-dorm',level,[(*xy(a,b),z if b>=1.74 else z+.007) for a,b in bpath],.09)
        bal_door=w*.5+(.82 if j%2==0 else -.78)
        bp=[(w*.5,2.57),(w*.5,span-.26),(bal_door,span-.24),(bal_door,span+.61)]
        path_record(balcony_id+'-through-balcony-opening',level,[(*xy(a,b),z) for a,b in bp],.085)


def dwell_floor(i):
    level=LEVEL_IDS[i]; z=HEIGHTS[i]; top=HEIGHTS[i+1]-.106
    dwell_group(level,z,top,'WS',WEST_S,4.90,0.,'西翼南')
    dwell_group(level,z,top,'WN',WEST_N,6.60,11.50,'西翼北')
    dwell_group(level,z,top,'ES',EAST_SPANS,11.50,6.60,'东翼南')
    dwell_group(level,z,top,'EN',EAST_SPANS,13.20,18.10,'东翼北')
    register_room(level,f'{level}-HALL-W','西段走廊','corridor','documented',[])
    register_room(level,f'{level}-HALL-E','东段走廊','corridor','documented',[])
    register_room(level,f'{level}-STAIR-W','西梯间','stairwell','documented',[])
    register_room(level,f'{level}-STAIR-E','中梯间','stairwell','documented',[])
    upper_service_rooms(level,z,top)
    if i==1:
        roof=Geo();roof.strip((-1.70,15.23),(4.44,15.23),.15,z+.051,z+1.03)
        roof.strip((-1.70,11.90),(-1.70,15.23),.15,z+.051,z+1.03)
        roof.strip((4.44,12.86),(4.44,15.23),.15,z+.051,z+1.03)
        emit(roof,'annex-flat-roof-guard-edge','railing','parapet',level,'documented',(CAD,DRONE),'obstacle')


def upper_service_rooms(level,z,top):
    # The original stair and external bay plans constrain these enclosed pockets.
    # The exact contemporary functions and internal furniture are model selections.
    shells=[
        ('NORTHWEST-SERVICE','西梯旁洗涤及清洁间','laundry',(-1.43,7.90,4.09,11.92),'wash',
         [((4.10,11.98),(4.10,11.45),())],[(3.51,7.40),(3.51,8.16),(3.03,9.05),(2.70,9.80)]),
        ('EAST-CORE-SERVICE','中梯旁公共设备间','equipment',(21.18,14.42,25.74,17.96),'electrical',
         [((25.67,14.23),(25.67,17.99),()),((21.09,14.23),(21.09,14.88),())],
         [(24.97,13.64),(24.97,14.67),(24.73,15.46),(24.52,16.09)]),
        ('RECESS-SERVICE','南凹部公共储物用房','storage',(25.32,-.44,31.08,3.27),'store',
         [((25.27,3.32),(27.53,3.32),(opening(.98,.92,0.,2.14,'door-outward'),))],
         [(26.25,4.38),(26.25,3.61),(26.25,3.05),(27.00,2.48)]),
    ]
    for tag,label,use,box,kind,segments,route in shells:
        for i,(a,b,holes) in enumerate(segments):
            make_wall(level,f'{tag}-return-{i+1}',a,b,z,top,holes,.141,'inferred',(CAD,))
        furniture=Geo(); common_fittings(furniture,box,z,kind)
        r=f'{level}-{tag}'
        f=emit(furniture,f'{tag}-usable-fixtures','equipment','equipment',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',r)
        register_room(level,r,label,use,'inferred',[f],(CAD,PUBLIC_ROOM))
        path_record(r+'-door-from-circulation',level,[(u,v,z) for u,v in route],.105)


def rectangular_room(level,tag,rect,door_edge,door_center,room_name,use,furnisher):
    z=Z0; top=HEIGHTS[1]-.115
    x0,y0,x1,y1=rect
    sides={'west':((x0,y1),(x0,y0)), 'east':((x1,y0),(x1,y1)),
           'south':((x0,y0),(x1,y0)), 'north':((x1,y1),(x0,y1))}
    for side,(a,b) in sides.items():
        exterior = (side=='south' and y0 in (.16,6.72)) or (side=='north' and y1 in (11.33,17.94)) or (side=='east' and x1>42.25) or (side=='west' and x0 < -1.4)
        if exterior or (tag=='FIRE' and side in ('south','north','east')):
            continue
        if side==door_edge:
            p=door_center-x0 if side=='south' else x1-door_center if side=='north' else (door_center-y0 if side=='east' else y1-door_center)
            make_wall(level,f'{tag}-{side}-with-door',a,b,z,top,[opening(p,1.02,0.,2.16,'door')],.126,'inferred',(CAD,))
        else:
            make_wall(level,f'{tag}-{side}',a,b,z,top,(),.126,'inferred',(CAD,))
    geom=Geo()
    furnisher(geom,rect,z)
    r=f'{level}-{tag}'
    fixt=emit(geom,f'{tag}-working-fixtures','equipment','wood',level,'inferred',(CAD,PUBLIC_ROOM),'obstacle',r)
    register_room(level,r,room_name,use,'documented' if tag in ('DUTY','ELEC','FIRE','WC') else 'inferred',[fixt],(CAD,PUBLIC_ROOM))


def common_fittings(g,box,z,kind):
    x0,y0,x1,y1=box
    xm=(x0+x1)/2; ym=(y0+y1)/2
    if kind in ('duty','public'):
        for d in (-.82,.78) if x1-x0>4.3 and kind=='public' else (0.,):
            x=xm+d
            g.box(x-.48,y0+.30,z+.70,x+.48,y0+.89,z+.76)
            for a in (x-.39,x+.39):
                g.box(a-.032,y0+.34,z,a+.032,y0+.84,z+.70)
            g.box(x-.18,y0+1.03,z+.41,x+.18,y0+1.42,z+.467)
            g.box(x-.18,y0+1.36,z+.467,x+.18,y0+1.421,z+.814)
        g.box(x0+.13,ym-.47,z,x0+.57,ym+.47,z+1.64)
    elif kind=='wash':
        for a in (x0+.44,x0+1.12):
            g.box(a-.28,y0+.16,z,a+.28,y0+.66,z+.87)
            g.rod((a,y0+.66,z+.55),(a,y0+.68,z+.55),.147,14)
        g.box(x1-.56,y1-.65,z+.72,x1-.15,y1-.16,z+.84)
        g.rod((x1-.33,y1-.48,z+.07),(x1-.33,y1-.48,z+.72),.063,10)
    elif kind=='sanitary':
        def axes_ground(x,y):
            return (x,y)
        build_toilet(g,g,axes_ground,x0+.38,y0+.51,z)
        build_basin(g,g,axes_ground,x1-.35,y1-.49,z)
    else:
        quantity=3 if kind in ('fire','electrical') else 2
        for i in range(quantity):
            x=x0+.4+i*.57
            h=1.51 if kind in ('fire','electrical') else 1.85
            g.box(x-.23,y0+.13,z,x+.23,y0+.56,z+h)
            g.box(x-.184,y0+.563,z+.19,x+.184,y0+.58,z+h-.10)


def ground_floor_rooms():
    L='L01'
    rows=[
        ('DUTY',(20.39,.16,24.85,4.80),'north',23.05,'值班室','reception','duty'),
        ('LOUNGE-W',(4.31,.16,10.28,4.80),'north',6.11,'首层西侧公共休息房','lounge','public'),
        ('LOUNGE-S',(10.54,.16,16.66,4.80),'north',14.19,'首层南侧公共休息房','lounge','public'),
        ('STORE-S',(17.10,.16,20.24,4.80),'north',18.66,'公共备品室','storage','store'),
        ('WASH-W',(4.35,6.77,8.20,11.33),'south',6.01,'洗衣及清洁间','laundry','wash'),
        ('PUBLIC-W',(8.57,6.77,14.26,11.33),'south',11.44,'住区服务室','lounge','public'),
        ('STUDY-W',(14.53,6.77,20.48,11.33),'south',17.86,'小型共用学习空间','study','public'),
        ('WC',(-1.44,8.03,1.23,11.38),'east',9.55,'首层西侧卫生间','bathroom','sanitary'),
        ('FIRE',(-1.43,12.13,4.21,15.03),'south',1.22,'消防设备房','equipment','fire'),
        ('ELEC',(21.19,14.41,24.60,17.91),'east',15.72,'配电房','equipment','electrical'),
        ('PUBLIC-EN',(26.55,13.31,33.19,17.94),'south',30.09,'东翼共用活动室','lounge','public'),
        ('PUBLIC-EE',(33.48,13.31,42.30,17.94),'south',37.65,'东翼共享阅览室','study','public'),
        ('EQUIPMENT-ES',(28.22,6.72,34.58,11.37),'north',31.25,'东翼设施用房','equipment','electrical'),
        ('WASH-ES',(34.86,6.72,42.30,11.37),'north',37.42,'公共给水与洗衣用房','laundry','wash'),
    ]
    for tag,box,edge,at,name,use,typ in rows:
        def fittings(g,rect,z): common_fittings(g,rect,z,typ)
        rectangular_room(L,tag,box,edge,at,name,use,fittings)
        x0,y0,x1,y1=box
        routes={
            'north':[(at,y1+.35),(at,y1-.19),(at,y1-.64)],
            'south':[(at,y0-.35),(at,y0+.19),(at,y0+.64)],
            'east':[(x1+.35,at),(x1-.19,at),(x1-.64,at)],
            'west':[(x0-.35,at),(x0+.19,at),(x0+.64,at)],
        }
        path_record(f'{L}-{tag}-door-from-circulation',L,[(x,y,Z0) for x,y in routes[edge]],.12)
    lobby_id='L01-LOBBY'
    lobby=Geo(); x=DESIGN['entry_u']
    lobby.box(x+1.36,1.6,Z0,x+2.63,2.27,Z0+.90)
    lobby.box(x+1.27,1.52,Z0+.89,x+2.67,2.30,Z0+.959)
    for a in (x+2.05,x+2.93):
        lobby.box(a-.33,.17,Z0+.13,a+.33,.71,Z0+.49)
        lobby.box(a-.33,.15,Z0+.48,a+.33,.30,Z0+.81)
    fixt=emit(lobby,'entry-lobby-desk-and-benches','furniture','wood',L,'inferred',(CAD,PUBLIC_ROOM),'obstacle',lobby_id)
    register_room(L,lobby_id,'南侧首层大堂','lobby','documented',[fixt])
    for id,label,role in [('HALL-W','西段公共交通','corridor'),('HALL-E','东段公共交通','corridor'),('STAIR-W','西梯间','stairwell'),('STAIR-E','中梯间','stairwell')]:
        register_room(L,f'{L}-{id}',label,role,'documented',[])


def tank(g,u,v,z,height=1.36,r=.66):
    g.rod((u,v,z+.19),(u,v,z+height-.13),r,24)
    g.rod((u,v,z+height-.14),(u,v,z+height),r*.72,24)
    for dx in (-.42,.42):
        g.box(u+dx-.13,v-.30,z,u+dx+.13,v+.30,z+.21)
    for top in (.34,.94):
        g.rod((u,v,z+top),(u,v,z+top+.042),r+.024,24)


def solar_bank(level,z,tag,rows):
    panels=Geo(); structure=Geo(); piping=Geo()
    for v,coords in rows:
        for x in coords:
            y0=v-.85; y1=v+.85; h0=z+.43; h1=z+1.17
            corners=((x-.485,y0,h0),(x+.485,y0,h0),(x+.485,y1,h1),(x-.485,y1,h1))
            panels.append(list(corners)+[(u,y,h+.065) for u,y,h in corners],
                          [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            for x1 in (x-.355,x+.355):
                structure.box(x1-.080,y0-.1,z,x1+.080,y1+.1,z+.105)
                for y,h in ((y0+.18,h0+.09),(y1-.20,h1-.06)):
                    structure.rod((x1,y,z+.105),(x1,y,h),.022,9)
                structure.rod((x1,y0+.18,z+.11),(x1,y1-.19,h1-.06),.023,9)
            for j in range(1,5):
                u=x-.484+j*.1939
                piping.rod((u,y0,h0+.061),(u,y1,h1+.063),.008,7)
    room=f'{level}-SOLAR-{tag}'
    items=[emit(panels,f'solar-{tag}-collector-backs','equipment','panel',level,'documented',(CAD,DRONE),None,room),
           emit(structure,f'solar-{tag}-supports','equipment','metal',level,'photo_estimated',(CAD,DRONE),'obstacle',room),
           emit(piping,f'solar-{tag}-panel-ribs','equipment','equipment',level,'inferred',(CAD,DRONE),None,room)]
    register_room(level,room,'屋面热水设备区 '+tag,'equipment','documented',items,(CAD,DRONE))


def build_roof_enclosure(tag,box,entry,top,water):
    level='RF'; z=HEIGHTS[-1]; x0,y0,x1,y1=box
    make_wall(level,f'{tag}-mech-south',(x0,y0),(x1,y0),z,top-.155,
              [opening(entry-x0,1.03,0.,2.07,'door-outward')],.16,'inferred',(CAD,DRONE))
    make_wall(level,f'{tag}-mech-north',(x0,y1),(x1,y1),z,top-.155,
              [opening((x1-x0)*.56,.62,1.53,.52)],.16,'inferred',(CAD,DRONE))
    make_wall(level,f'{tag}-mech-west',(x0,y0),(x0,y1),z,top-.155,(),.16,'documented',(CAD,DRONE))
    make_wall(level,f'{tag}-mech-east',(x1,y0),(x1,y1),z,top-.155,(),.16,'documented',(CAD,DRONE))
    cap=Geo();cap.box(x0-.13,y0-.13,top-.18,x1+.13,y1+.13,top)
    if water:
        cap.box(x0+1.26,y0+.75,top,x0+2.44,y0+1.93,top+.31)
    emit(cap,f'{tag}-raised-roof-cap','roof','structure',level,'documented',(CAD,DRONE),'support')
    machinery=Geo()
    if water:
        tank(machinery,x1-.71,y1-.78,z,1.65,.48)
        tank(machinery,x0+.65,y1-.75,z,1.44,.43)
        machinery.rod((x0+.60,y1-.40,z+.37),(x1-.67,y1-.40,z+.37),.048,10)
    else:
        for x in (x0+.49,x0+1.17,x0+1.81):
            machinery.box(x-.22,y1-.60,z,x+.22,y1-.12,z+1.45)
            machinery.box(x-.16,y1-.61,z+.44,x+.16,y1-.585,z+.86)
        machinery.rod((x0+.21,y1-.46,z+1.49),(x1-.44,y1-.46,z+1.49),.042,10)
    r=f'{level}-{tag}-MECHANICAL'
    f=emit(machinery,f'{tag}-service-room-mechanical-fixtures','equipment','equipment',level,'inferred',
           (CAD,DRONE),'obstacle',r)
    register_room(level,r,'东侧屋面水设备间' if water else '西侧屋面检修间','equipment','inferred',[f],(CAD,DRONE))
    path_record(r+'-door-from-roof',level,[(entry,y0-.53,z),(entry,y0+.18,z),(entry,y0+.70,z)],.14)


def roof_form():
    L='RF'; z=HEIGHTS[-1]
    wall=Geo(); coping=Geo(); perimeter=DESIGN['outer_ring']
    for a,b in zip(perimeter,perimeter[1:]):
        wall.strip(a,b,.153,z-.011,z+.824)
        coping.strip(a,b,.215,z+.815,z+.900)
    emit(wall,'continuous-pre-existing-parapet','wall','parapet',L,'documented',(CAD,FENCE,DRONE),'obstacle',control=True)
    emit(coping,'parapet-drip-cap-and-roof-edge','trim','sill',L,'photo_estimated',(CAD,DRONE))
    for tag,west,east,eastwall,south,lane1,lane2,north in stair_specs(L):
        high=z+(3.66 if tag=='east' else 2.75)
        cap=Geo(); cap.box(west-.14,south-.15,high-.18,eastwall+.13,north+.15,high)
        emit(cap,f'{tag}-stair-headhouse-roof','roof','structure',L,'documented',(CAD,DRONE),'support',control=tag=='east')
    cap=Geo()
    cap.box(21.69,6.60,z+2.60,24.24,11.52,z+2.80)
    emit(cap,'double-lift-headhouse-roof','roof','structure',L,'documented',(CAD,DRONE),'support')
    build_roof_enclosure('EAST-WATER',(34.98,13.78,38.95,17.64),36.84,z+2.61,True)
    build_roof_enclosure('WEST-SERVICE',(5.47,6.98,9.38,11.22),7.41,z+2.53,False)
    tanks=Geo()
    for u,v in ((10.38,5.38),(12.02,5.40),(13.70,5.41)):
        tank(tanks,u,v,z,1.43,.62)
    tanks.rod((9.89,4.81,z+.18),(14.22,4.81,z+.18),.055,12)
    tanks_id='RF-TANKS'
    item=emit(tanks,'three-hot-water-tanks-and-feed-pipe','equipment','equipment',L,'photo_estimated',(CAD,DRONE),'obstacle',tanks_id)
    register_room(L,tanks_id,'屋面储水与管线设备区','equipment','documented',[item],(CAD,DRONE))
    solar_bank(L,z,'WEST',[(8.08,[-.65,.45,1.55,2.65]),(10.51,[-.65,.45,1.55,2.65])])
    solar_bank(L,z,'MID',[(8.03,[10.68,11.86,13.04,14.22,15.40,16.58,17.76,18.94]),
                         (10.51,[10.68,11.86,13.04,14.22,15.40,16.58,17.76,18.94])])
    roof_drain=Geo(); drains=[(2.18,.18),(12.92,.19),(28.18,7.13),(39.42,7.05),(39.11,17.68),(14.13,11.16)]
    for u,v in drains:
        roof_drain.rod((u,v,z+.004),(u,v,z+.026),.102,14)
        for k in (-.058,0.,.058):
            roof_drain.box(u-.071,v+k-.009,z+.026,u+.071,v+k+.009,z+.048)
    emit(roof_drain,'roof-drain-grates','equipment','equipment',L,'inferred',(CAD,DRONE))
    for id,label in [('STAIR-W','屋面西楼梯间'),('STAIR-E','屋面中楼梯间'),('ROUTE','屋面检修通道')]:
        register_room(L,f'{L}-{id}',label,'stairwell' if id!='ROUTE' else 'circulation','documented',[])


def primary_paths():
    u=DESIGN['entry_u']
    lobby_to_core=[(u,2.45,Z0),(u,3.19,Z0),(26.68,4.39,Z0),(24.93,5.73,Z0),
                   (24.93,7.25,Z0),(24.93,11.31,Z0),(24.93,12.26,Z0),(24.85,12.26,Z0)]
    path_record('campus-lane-to-lobby','L01',ACCESS_POINTS['outside_start_to_lobby'],.18)
    path_record('lobby-to-central-stair','L01',lobby_to_core,.18)
    for i,level in enumerate(LEVEL_IDS[:-1]):
        next_id=LEVEL_IDS[i+1]; next_z=HEIGHTS[i+1]
        route=ACCESS_POINTS[('east',level)]
        if next_id=='RF':
            route += [(25.14,12.27,next_z),(26.11,12.27,next_z),(29.66,12.27,next_z)]
        else:
            route += [(25.14,12.25,next_z),(26.08,12.29,next_z),(32.10,12.33,next_z),(40.71,12.33,next_z)]
        path_record('east-stair-to-'+next_id,next_id,route,.16)
    for i,level in enumerate(LEVEL_IDS[1:-1],start=1):
        z=HEIGHTS[i]
        path_record(f'{level}-west-and-east-corridors',level,
                    [(6.2,5.72,z),(20.2,5.74,z),(24.94,5.74,z),(24.94,10.98,z),
                     (24.94,12.23,z),(26.04,12.25,z),(40.72,12.31,z)],.17)


def main():
    scene=init_scene()
    contacts=floor_and_ground()
    for i in range(len(HEIGHTS)):
        if i<12:
            exterior_envelope(i)
            build_stairs(i)
        core_walls(i)
        if i==0:
            ground_floor_rooms()
        elif i<12:
            dwell_floor(i)
        else:
            roof_form()
    primary_paths()
    identity={name:INPUT[name] for name in ('part_id','entity_id','geometry_revision')}
    level_rows=[{'id':name,'floor_z_m':height,'relative_floor_height_m':relative,'state':'documented',
                 'relative_state':'documented','absolute_world_z_state':'inferred','source_ids':[CAD,FROZEN]}
                for name,height,relative in zip(LEVEL_IDS,HEIGHTS,DESIGN['levels_relative'])]
    meta={**identity,'scene':scene.name,'collection':CAMPUS.name,'display_geometry_revision':'488-R001-refined-CAD-pre-renovation',
          'building_reference':{'name':'南校园488栋研究生宿舍','status':'documented','height_documented_m':36.80,
                                'roof_finish_relative_m':35.30,'highest_mesh_design_relative_m':38.96,
                                'pre_renovation_scope':'2024 directional photography and 2026 tender existing-state sheets'},
          'levels':level_rows,'rooms':ALL_ROOMS,'control_points':CONTROLS,'paths':ALL_PATHS,'site_contacts':contacts,
          'neighbour_context_ids':['SYSU-SC-DRAFT-PART-000106','SYSU-SC-DRAFT-PART-000135','SYSU-SC-DRAFT-PART-000296'],
          'site_metrics':DESIGN['site_metrics'],'source_file':'layout.json'}
    (ROOT/'model.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.resolution_x=1250; scene.render.resolution_y=900; scene.render.resolution_percentage=100
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                viewport=area.spaces.active.region_3d
                viewport.view_location=Vector(xyz(20.5,8.0,Z0+18.0))
                viewport.view_distance=91.0
                viewport.view_rotation=Vector((-1.0,-1.25,.60)).to_track_quat('Z','Y')
    bpy.context.preferences.filepaths.save_version=0
    if hasattr(bpy.context.preferences.filepaths,'save_preview_images'):
        bpy.context.preferences.filepaths.save_preview_images=False
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'model.blend'),compress=True)
    print(f'{len(CAMPUS.all_objects)} components, {len(ALL_ROOMS)} rooms, {len(ALL_PATHS)} paths, {len(CONTROLS)} control vertices')


if __name__=='__main__':
    main()
