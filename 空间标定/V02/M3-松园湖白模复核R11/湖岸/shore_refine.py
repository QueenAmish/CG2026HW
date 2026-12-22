"""Solid display repairs for the fixed Songyuan Lake shore."""

from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from math import ceil, cos, sin
from pathlib import Path
from random import Random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
REFERENCE = json.loads((HERE / "岸线坐标.json").read_text(encoding="utf-8"))
REVISION = "SYSU-SC-R11-SONGYUAN-SHORE-D01"
WATER = "R10/LAKE/VOLUME"
BED = "R10/LAKE/BED"
LEGACY = "site.lakeshore_transition"
SITE_REPAIR = "R11.SHORE.north.regraded-legacy-earth"
NORTH_CLIFF = np.asarray((
    (244.42,385.08),(246.70,387.26),(249.40,389.63),(252.47,392.27),
    (255.97,395.36),(257.55,396.02),(263.00,395.36),
    (268.50,394.69),(273.88,394.09),(275.08,393.61),
))
SOFT_SPANS = (
    ("annex-north",37.95,70.98),
    ("east-grass",150.34,167.20),
    ("pavilion-west",200.80,208.53),
    ("south-west",229.82,237.22),
)


def smoothstep(p):
    p = min(1,max(0,p))
    return p*p*(3-2*p)


def identify(obj):
    return obj.get("component_id",obj.name)


def z_at(tree,point):
    result = tree.ray_cast((*point,30),(0,0,-1),40)[0]
    return float(result.z) if result is not None else None


def tree(objects):
    vertices,faces = [],[]
    for obj in objects:
        obj.data.calc_loop_triangles()
        offset = len(vertices)
        matrix = obj.matrix_world
        vertices.extend(tuple(matrix@point.co) for point in obj.data.vertices)
        faces.extend(tuple(offset+i for i in p.vertices) for p in obj.data.loop_triangles)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=True)


def water_state(water):
    mesh = water.data
    top_count = len(mesh.vertices)//2
    incidences = Counter()
    for face in mesh.polygons:
        points = tuple(face.vertices)
        if max(points)<top_count:
            incidences.update(tuple(sorted(e)) for e in pairwise((*points,points[0])))
    rim = sorted({i for pair,count in incidences.items() if count==1 for i in pair})
    digest = sha256()
    rim0 = None
    max_position = 0.0
    for key in water.data.shape_keys.key_blocks:
        field = np.empty((len(mesh.vertices),3),np.float32)
        key.data.foreach_get("co",field.ravel())
        digest.update(key.name.encode("utf-8"))
        digest.update(field.tobytes())
        p = field[rim]
        if rim0 is None:
            rim0 = p.copy()
        max_position = max(max_position,float(np.max(np.abs(p-rim0))))
    return {"shape_hash":digest.hexdigest(),"moving_shape_keys":len(water.data.shape_keys.key_blocks)-1,
            "fixed_rim_points":len(rim),"max_rim_motion_m":max_position}


class Shore:
    def __init__(self):
        self.nodes = np.asarray(REFERENCE["outline_xy"],dtype=np.float64)
        self.lens = np.r_[0,np.linalg.norm(np.diff(self.nodes,axis=0),axis=1).cumsum()]
        self.length = self.lens[-1]

    def raw(self,s):
        s %= self.length
        i = max(0,min(len(self.nodes)-2,bisect_right(self.lens,s)-1))
        a,b = self.nodes[i:i+2]
        return a+(b-a)*((s-self.lens[i])/(self.lens[i+1]-self.lens[i]))

    def smooth(self,s):
        p = self.raw(s)
        avg = .155*self.raw(s-1.12)+.69*p+.155*self.raw(s+1.12)
        delta = avg-p
        distance = np.linalg.norm(delta)
        return p+delta*min(1,.17/max(.000001,distance))

    def axes(self,s,rounded=True):
        method = self.smooth if rounded else self.raw
        d = method(s+.26)-method(s-.26)
        d /= np.linalg.norm(d)
        return d,np.array((-d[1],d[0]))

    def offset(self,s,d,rounded=True):
        return (self.smooth(s) if rounded else self.raw(s))+self.axes(s,rounded)[1]*d

    def stations(self,start,end,step):
        return np.linspace(start,end,max(1,ceil((end-start)/step))+1)


class Solid:
    def __init__(self,materials):
        self.materials=materials
        self.xyz=[]
        self.faces=[]
        self.slots=[]

    def put(self,points,faces,slots):
        offset=len(self.xyz)
        self.xyz.extend(points)
        self.faces.extend(tuple(offset+i for i in face) for face in faces)
        self.slots.extend([slots]*len(faces) if isinstance(slots,int) else slots)

    def ring_loft(self,profiles,side_slots):
        size=len(profiles[0])
        faces=[tuple(reversed(range(size)))]
        slots=[0]
        for i in range(len(profiles)-1):
            offset=i*size
            for j in range(size):
                k=(j+1)%size
                faces.append((offset+j,offset+k,offset+k+size,offset+j+size))
                slots.append(side_slots[j])
        faces.append(tuple((len(profiles)-1)*size+i for i in range(size)))
        slots.append(0)
        self.put([point for row in profiles for point in row],faces,slots)

    def quad_prism(self,outline,low,high,slot=0):
        # Small ashlar pieces have their own solid and recessed joints.
        self.ring_loft([
            [(*outline[0],low[0]),(*outline[1],low[1]),(*outline[1],high[1]),(*outline[0],high[0])],
            [(*outline[3],low[3]),(*outline[2],low[2]),(*outline[2],high[2]),(*outline[3],high[3])],
        ],[slot]*4)
        self.slots[-6]=slot
        self.slots[-1]=slot


def material(name):
    return bpy.data.materials[name]


def _archive(source,after):
    source["r11_shore_hidden_before"]=bool(source.hide_render)
    source["r11_shore_layer_hidden_before"]=bool(source.hide_get())
    source["r11_shore_successor"]=identify(after)
    source.hide_render=True
    source.hide_set(True)


def collection(scene):
    group=bpy.data.collections.new("R11 · 松园湖实体岸线")
    group["geometry_revision"]=REVISION
    scene.collection.children.link(group)
    return group


def emit(group,code,geom,role,refs,state,source=None):
    mesh=bpy.data.meshes.new(code)
    mesh.from_pydata(geom.xyz,[],geom.faces)
    for m in geom.materials:
        mesh.materials.append(m)
    mesh.update()
    mesh.polygons.foreach_set("material_index",np.asarray(geom.slots,np.int32))
    surface=bmesh.new()
    surface.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(surface,faces=list(surface.faces))
    if any(not e.is_manifold for e in surface.edges):
        surface.free()
        raise RuntimeError(f"{code} is not a closed solid")
    surface.to_mesh(mesh)
    surface.free()
    mesh.update()
    for layer_name in ("R10 场地米制","R10 Surface Metres"):
        uv=mesh.uv_layers.new(name=layer_name,do_init=False)
        uv.uv.foreach_set("vector",np.asarray(
            [tuple(mesh.vertices[loop.vertex_index].co.xy) for loop in mesh.loops],dtype=np.float32
        ).ravel())
    obj=bpy.data.objects.new(code,mesh)
    group.objects.link(obj)
    obj["component_id"]=code
    obj["geometry_revision"]=REVISION
    obj["display_option"]=REVISION
    obj["role"]=role
    obj["source_ids_json"]=json.dumps(refs,ensure_ascii=False)
    obj["evidence_state"]=state
    if source:
        obj["reference_component"]=identify(source)
        _archive(source,obj)
    return obj


def active_ground(by):
    for key in ("R11/SITE/GROUND/359-BASEMENT-CLIP","R10/SITE/GROUND"):
        if key in by and not by[key].hide_render:
            return by[key]
    raise RuntimeError("This refinement needs the active saved display terrain")


def cliff_delta(points):
    distance=np.full(len(points),np.inf)
    for a,b in pairwise(NORTH_CLIFF):
        segment=b-a
        at=np.clip((points-a)@segment/(segment@segment),0,1)
        delta=points-(a+at[:,None]*segment)
        distance=np.minimum(distance,np.linalg.norm(delta,axis=1))
    return distance


def earth_transition(group,source,ground,bed):
    """Remesh the old earthwork and grade its eroded northern outer face."""
    source.data.calc_loop_triangles()
    vertices=[np.array(tuple(source.matrix_world@q.co)) for q in source.data.vertices]
    source_tri=[tuple(face.vertices) for face in source.data.loop_triangles]
    palette=[material("松园 · 润湿石土"),material("松园 · 湖畔草坡")]
    geom=Solid(palette)
    scaled,nodes,remap=[],[],{}
    count=11

    def vertex(point):
        stamp=tuple(round(x,8) for x in point)
        if stamp not in remap:
            remap[stamp]=len(nodes)
            nodes.append(tuple(point))
        return remap[stamp]

    for a,b,c in source_tri:
        p,q,r=vertices[a],vertices[b],vertices[c]
        grid={}
        for i in range(count+1):
            for j in range(count+1-i):
                grid[i,j]=vertex(p+(q-p)*(i/count)+(r-p)*(j/count))
        faces=[]
        for i in range(count):
            for j in range(count-i):
                faces.append((grid[i,j],grid[i+1,j],grid[i,j+1]))
                if i+j<count-1:
                    faces.append((grid[i+1,j],grid[i+1,j+1],grid[i,j+1]))
        scaled.append(faces)
    numbers=np.asarray(nodes)
    original=numbers.copy()
    measured=cliff_delta(numbers[:,:2])
    base=[]
    inspected=[]
    for i,(x,y,z) in enumerate(original):
        support=z_at(ground,(x,y))
        if support is None:
            support=z_at(bed,(x,y))
        d=float(measured[i])
        if d<3.65 and support is not None and z>support-.014:
            fraction=smoothstep((d-.22)/3.43)
            rows=(support-.013)+fraction*(z-support+.013)
            numbers[i,2]=rows
            inspected.append((x,y,z,rows))
        base.append((x,y,min(numbers[i,2]-.145,support-.032) if support is not None else numbers[i,2]-.35))
    # The old diagnostic patch contains a few non-manifold welded corners.
    # Carry each old TIN leaf down to the receiving surface as a closed earth
    # volume. Identical shared top positions preserve its contact with the next leaf.
    for faces in scaled:
        uses=Counter()
        used=sorted({i for f in faces for i in f})
        remap={i:j for j,i in enumerate(used)}
        tops,slots=[],[]
        for f in faces:
            points=numbers[list(f)]
            local=tuple(remap[i] for i in f)
            if np.cross(points[1]-points[0],points[2]-points[0])[2]<0:
                local=tuple(reversed(local))
            tops.append(local)
            uses.update(tuple(sorted(e)) for e in pairwise((*local,local[0])))
            slots.append(1 if sum(measured[i] for i in f)/3<3.38 else 0)
        n=len(used)
        bottom=[tuple(i+n for i in reversed(f)) for f in tops]
        shell=[(a,b,b+n,a+n) for (a,b),count in uses.items() if count==1]
        geom.put([*[tuple(numbers[i]) for i in used],*[base[i] for i in used]],
                 [*tops,*bottom,*shell],[*slots,*([0]*(len(bottom)+len(shell)))])
    obj=emit(group,SITE_REPAIR,geom,"terrain",("G-R04","G-SAVED-16-RAYS","G-DRONE-2024"),"inferred",source)
    return obj,{"adjusted_vertices":len(inspected),"original_face_count":len(source.data.polygons),
                "largest_softened_vertical_m":max((z-w for _,_,z,w in inspected),default=0.0),
                "band_width_m":3.65,"old_visible_earthwork":identify(source)}


def stone_strip(group,shore,by,ground,lakebed,water_z,label,start,end):
    newbase=Solid([material("R10 园林 · 灰泥缝"),material("R10 园林 · 含湿苔痕石脚")])
    capmat=material("R10 园林 · 浅灰细凿栏顶石")
    wet=material("R10 园林 · 含湿苔痕石脚")
    variants=[material(n) for n in ("R10 园林 · 暖灰花岗岩","R10 园林 · 浅赭砌石",
                                    "R10 园林 · 岚灰花岗岩","R10 园林 · 荫灰花岗岩")]
    stones=Solid([wet,*variants])
    caps=Solid([capmat,*variants])
    rails=Solid([capmat,variants[2]])
    cap_z=water_z+.310
    profiles=[]
    for m in shore.stations(start,end,.17):
        front=shore.offset(m,-.175)
        shoulder=shore.offset(m,.44,rounded=False)
        toe=z_at(lakebed,front)
        soil=z_at(ground,shoulder)
        profiles.append([(*front,cap_z-.035),(*shoulder,cap_z-.048),
                         (*shoulder,min(water_z-.13,(soil if soil is not None else water_z-.18)-.025)),
                         (*front,min(water_z-.14,(toe if toe is not None else water_z-.2)-.022))])
    newbase.ring_loft(profiles,[0,0,1,1])
    base=emit(group,f"R11.SHORE.{label}.retaining-body",newbase,"foundation",
              ("G-LAKE-FRONT","G-DRONE-2024","G-R09"),"photo_estimated",by[f"R10.GARDEN.shore.{label}.foundation"])

    rng=Random(481+int(start))
    for row in range(4):
        station=start-.19*(row%2)
        while station<end-.09:
            length=rng.uniform(.42,.73)
            a,b=max(start+.008,station+.006),min(end-.004,station+length-.006)
            station+=length
            if b-a<.075:
                continue
            depth=-.191+rng.uniform(-.018,.011)
            points=[shore.offset(a,depth-.039),shore.offset(b,depth-.039),
                    shore.offset(b,depth+.067),shore.offset(a,depth+.067)]
            bottom=water_z-.168+row*.109+rng.uniform(-.004,.004)
            top=bottom+.099
            stones.quad_prism(points,[bottom]*4,[top]*4,0 if row<2 else rng.choice((1,1,2,3,4)))
    ashlar=emit(group,f"R11.SHORE.{label}.wet-ashlar",stones,"revetment",
                ("G-LAKE-FRONT","G-DRONE-2024"),"photo_estimated",by[f"R10.GARDEN.shore.{label}.ashlar"])
    for a,b in pairwise(shore.stations(start,end,.88)):
        lines=[]
        for m in shore.stations(a+.004,b-.004,.17):
            front=shore.offset(m,-.258)
            back=shore.offset(m,.455,rounded=False)
            inset=shore.offset(m,-.222)
            lines.append([(*front,cap_z-.061),(*front,cap_z-.025),(*inset,cap_z),
                          (*back,cap_z),(*back,cap_z-.061)])
        caps.ring_loft(lines,[0,0,0,0,0])
    cap=emit(group,f"R11.SHORE.{label}.stone-coping",caps,"coping",
             ("G-LAKE-FRONT","G-DRONE-2024"),"photo_estimated",by[f"R10.GARDEN.shore.{label}.caps"])

    height=.77 if label=="north" else .64
    spacing=2.10 if label=="north" else 1.85
    for a,b in pairwise(shore.stations(start+.17,end-.17,spacing)):
        def anchor(m,d=0):
            u=(m-a)/(b-a)
            mix=sin(max(0,min(1,u))*np.pi)
            return (1-mix)*shore.offset(m,.169+d,False)+mix*shore.offset(m,.169+d)
        for z,thick,w,slot in ((.128,.119,.165,1),(height-.135,.115,.191,0)):
            rows=[]
            for m in shore.stations(a+.074,b-.074,.15):
                p,q=anchor(m,-w*.5),anchor(m,w*.5)
                low=cap_z+z-thick*.5
                high=cap_z+z+thick*.5
                rows.append([(*p,low),(*q,low),(*q,high),(*p,high)])
            rails.ring_loft(rows,[slot]*4)
        for k in (1,2,3):
            m=a+(b-a)*k/4
            p=anchor(m)
            u,v=shore.axes(m)
            verts=[p+u*x+v*y for x,y in ((-.043,-.055),(.043,-.055),(.043,.055),(-.043,.055))]
            rails.quad_prism(verts,[cap_z+.163]*4,[cap_z+height-.162]*4,1)
    fence=emit(group,f"R11.SHORE.{label}.curved-stone-rails",rails,"guardrail",
               ("G-LAKE-FRONT","G-DRONE-2024"),"photo_estimated",by[f"R10.GARDEN.shore.{label}.rails"])
    return [base,ashlar,cap,fence]


def soft_model(group,shore,ground,bed,water_z,excluded):
    geom=Solid([material("松园 · 润湿石土"),material("松园 · 岸边水洗石"),material("松园 · 湖畔草坡")])
    clump_candidates=[]
    safe_breaks=[]
    for label,a,b in SOFT_SPANS:
        groups=[]
        run=[]
        for m in shore.stations(a,b,.18):
            p=shore.offset(m,-.21)
            dry=shore.offset(m,.97)
            middle=shore.offset(m,.40)
            if any(z_at(excluded,point) is not None for point in (p,middle,dry)):
                if len(run)>1:
                    groups.append(run)
                run=[]
                continue
            run.append(float(m))
        if len(run)>1:
            groups.append(run)
        for segment in groups:
            rows=[]
            for m in segment:
                strength=smoothstep(min(m-segment[0],segment[-1]-m)/1.62)
                sway=strength*(.047*sin(m*1.49)+.041*sin(m*.67))
                toe=shore.offset(m,-.075-.225*strength+sway)
                water=shore.offset(m,-.022-.093*strength+sway*.45)
                moist=shore.offset(m,.057+.113*strength+sway)
                green=shore.offset(m,.188+.362*strength+sway*1.7)
                dry=shore.offset(m,.342+.718*strength+sway*2.13,rounded=False)
                bed0=z_at(bed,toe)
                g0=z_at(ground,dry)
                if bed0 is None or g0 is None:
                    raise RuntimeError(f"Missing saved bank support in {label} at {m}")
                bank0=z_at(ground,moist) or water_z+.013
                bank1=z_at(ground,green) or water_z+.030
                z_w=water_z-.027+.036*strength
                z_m=max(bank0-.009,water_z+.012+(.037+.008*sin(m*1.8))*strength)
                z_g=max(bank1+.012*strength,water_z+.023)
                if strength>.73 and int(m*9)%17==0:
                    clump_candidates.append((green,z_g,m))
                rows.append([(*toe,bed0-.022),(*toe,bed0+.016),
                             (*water,z_w),(*moist,z_m),(*green,z_g),
                             (*dry,g0-.006),(*dry,min(g0-.150,water_z-.182))])
            geom.ring_loft(rows,[1,1,0,2,2,2,0])
            safe_breaks.append([label,segment[0],segment[-1]])
    obj=emit(group,"R11.SHORE.soft.closed-banks",geom,"shore_slope",
             ("G-LAKE-ORTHO","G-DRONE-2024","G-SAVED-LAKE-RIM"),"inferred")
    return obj,clump_candidates,safe_breaks


def shore_plants(group,candidates,bank):
    mats=[material(name) for name in ("R10 园林 · 岸草 · 湿阴叶片","R10 园林 · 岸草 · 旧叶稍黄",
                                     "R10 园林 · 岸草 · 有光叶片")]
    mesh=Solid(mats)
    rng=Random(359287)
    planted=0
    for point,_,station in candidates:
        for _ in range(rng.randint(6,11)):
            x,y=point+(rng.uniform(-.062,.062),rng.uniform(-.065,.065))
            z=z_at(bank,(x,y))
            if z is None or z<8.660:
                continue
            az=rng.uniform(0,6.28318)
            u=np.array((cos(az),sin(az)))
            v=np.array((-sin(az),cos(az)))
            w=rng.uniform(.0038,.0090)
            h=rng.uniform(.083,.202)
            base=np.array((x,y))
            bend=base+u*h*.49
            tip=base+u*h*.89
            profiles=[
                [(*(base-v*w*.28),z-.012),(*(base+v*w*.28),z-.012),(*base,z-.003)],
                [(*(bend-v*w),z+h*.68),(*(bend+v*w),z+h*.68),(*bend,z+h*.72)],
                [(*(tip-v*w*.09),z+h*.94),(*(tip+v*w*.09),z+h*.94),(*tip,z+h)],
            ]
            mesh.ring_loft(profiles,[2,0,rng.choice((0,0,1,2))])
            planted+=1
    obj=emit(group,"R11.SHORE.soft.rooted-edge-forbs",mesh,"vegetation",
             ("G-LAKE-WORKS","G-LAKE-FRONT"),"inferred")
    return obj,planted


def apply(scene):
    """Refine the shore after ground, paths and their detail pieces are assembled."""
    by={identify(o):o for o in scene.objects if o.type=="MESH"}
    if SITE_REPAIR in by:
        return {"already_applied":True,"geometry_revision":REVISION}
    bpy.context.view_layer.update()
    water=by[WATER]
    before=water_state(water)
    if (before["moving_shape_keys"],before["fixed_rim_points"],before["max_rim_motion_m"])!=(16,1168,0.0):
        raise RuntimeError(f"The fixed lake baseline has changed: {before}")
    water_z=float(water["water_display_z_m"])
    ground=tree([active_ground(by)])
    bed=tree([by[BED]])
    protected_names=[key for key in by if key.startswith((
        "R10.GARDEN.pavilion.","R10.GARDEN.shore.north.retaining_tread",
        "R10.GARDEN.shore.north.west_access_treads","lake.arc.apron_",
        "lake.arc.round_landing","R11.ROAD","R10.GARDEN.road.pavilion."
    ))]
    protected=tree([by[key] for key in protected_names])
    group=collection(scene)
    shore=Shore()
    earth,profiles=earth_transition(group,by[LEGACY],ground,bed)
    stone=[]
    for label,a,b in (("north",71.10,150.40),("south",208.42,229.90)):
        stone.extend(stone_strip(group,shore,by,ground,bed,water_z,label,a,b))
    soft,candidates,sectors=soft_model(group,shore,ground,bed,water_z,protected)
    bpy.context.view_layer.update()
    forage,blades=shore_plants(group,candidates,tree([soft]))
    after=water_state(water)
    if before!=after:
        raise RuntimeError("The shore revision changed the original water shape data")
    return {"geometry_revision":REVISION,"water_verify":after,"water_display_z_m":water_z,
            "context_ground":identify(active_ground(by)),"north_earthwork":profiles,
            "soft_bank_station_spans_m":sectors,"vegetation_blades":blades,
            "new_components":[identify(o) for o in [earth,*stone,soft,forage]],
            "preserved_components":protected_names}
