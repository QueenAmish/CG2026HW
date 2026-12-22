"""Build only the eastern 408-1 volume from its screened plans and photos.

Run with Blender in background: blender -b -t 4 -P build_408.py
"""
from collections import defaultdict
from dataclasses import dataclass
import gzip
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

HERE = Path(__file__).resolve().parent
CAMPUS = json.loads((HERE / "campus_input.json").read_text(encoding="utf-8"))
PLAN = json.loads((HERE / "开工图坐标.json").read_text(encoding="utf-8"))
PART = CAMPUS["part_id"]
ORIGIN = np.asarray(PLAN["origin_xy_m"])
BASIS = np.column_stack((PLAN["u_axis"], PLAN["v_axis"]))
POLYGONS = PLAN["polygons_local_uv_m"]
OUTER = POLYGONS["outer_wall"]
COURT = POLYGONS["depressed_center"]
LOW_NORTH = POLYGONS["inside_low_north"]
LOW_SOUTH = POLYGONS["inside_low_south"]
Z = PLAN["candidate_floor_z_m"]
LEVELS = {int(level): value for level, value in PLAN["levels_from_L1"].items()}
CROWN = PLAN["planned_4f_relative_m"]
LOW2 = PLAN["planned_center_2f_relative_m"]
LOW1 = PLAN["inferred_center_1f_relative_m"]
STAIR_WELLS = {
    "N": (47.15, 76.55, 52.85, 83.35),
    "SW": (5.60, 15.55, 11.30, 22.35),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Campus_EGM2008_408_1"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene["vertical_datum"] = CAMPUS["coordinates"]["vertical_datum"]
scene["crs"] = CAMPUS["coordinates"]["crs"]
scene["display_candidate"] = PLAN["display_candidate"]

def collection(name, parent):
    value = bpy.data.collections.new(name)
    parent.children.link(value)
    return value

root = collection("Campus_Model", scene.collection)
groups = {
    "site": collection("Site and foundation", root),
    "shell": collection("Outer walls and openings", root),
    "roof": collection("Roof and light court", root),
    "joints": collection("408-1 interface details", root),
    "L1": collection("L1 public halls", root),
    "L2": collection("L2 discussion and teaching", root),
    "L3": collection("L3 discussion and studios", root),
    "L4": collection("L4 teaching and meetings", root),
}
diagnostics = collection("Cameras and diagnostics", scene.collection)

tone_values = {
    "brick": (.70, .70, .68), "stone": (.91, .91, .88), "trim": (.83, .83, .81),
    "glass": (.29, .34, .36), "metal": (.50, .51, .51), "roof": (.59, .61, .59),
    "plaster": (.84, .84, .81), "floor": (.79, .78, .75), "dark": (.39, .40, .40),
    "furn": (.73, .71, .67), "soft": (.62, .62, .61), "grass": (.67, .69, .65),
    "path": (.76, .75, .72), "soil": (.67, .66, .64), "white": (.94, .94, .91),
    "rail_glass": (.57, .61, .63), "arch_joint": (.59, .59, .58),
}
MATERIALS = {}
for material, rgb in tone_values.items():
    value = bpy.data.materials.new(material)
    value.diffuse_color = (*rgb, 1.)
    MATERIALS[material] = value
rooms = []
paths = []
controls = []
contacts = []
features = {}
used = set()

def world(point):
    p = ORIGIN + BASIS @ np.asarray(point[:2], dtype=float)
    return (float(p[0]), float(p[1]), float(point[2])+Z)

def rect(x1, y1, x2, y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]

def inside(poly, x, y):
    result = False
    a = poly[-1]
    for b in poly:
        if (a[1] > y) != (b[1] > y):
            crossing = (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]
            if x < crossing:
                result = not result
        a = b
    return result

class Assembly:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.face_materials = []

    def add(self, vertices, faces, material):
        start = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(start+i for i in face) for face in faces)
        self.face_materials.extend([material]*len(faces))
        return start

    def box(self, a, b, material, transform=None):
        lo = [min(k,m) for k,m in zip(a,b)]
        hi = [max(k,m) for k,m in zip(a,b)]
        if min(hi[i]-lo[i] for i in range(3)) < 1.e-6:
            return
        vertices = [tuple(hi[k] if index & (1<<k) else lo[k] for k in range(3)) for index in range(8)]
        if transform:
            vertices = [transform(*p) for p in vertices]
        return self.add(vertices,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],material)

    def solid(self, area, low, high, material, holes=(), transform=None):
        rings = [list(area), *map(list,holes)]
        points, edges = [], []
        for ring in rings:
            start = len(points)
            points.extend(ring)
            edges.extend((start+i, start+(i+1)%len(ring)) for i in range(len(ring)))
        coords, _, faces, _, _, _ = delaunay_2d_cdt(
            [Vector(point) for point in points], edges, [], 0, 1.e-5, False
        )
        selected = []
        for face in faces:
            x = sum(coords[i].x for i in face)/len(face)
            y = sum(coords[i].y for i in face)/len(face)
            if inside(area,x,y) and not any(inside(hole,x,y) for hole in holes):
                f = tuple(face)
                a,b,c = (coords[i] for i in f)
                if (b-a).cross(c-a) < 0:
                    f = f[::-1]
                selected.append(f)
        count = len(coords)
        vertices = [(p.x,p.y,z) for z in (low,high) for p in coords]
        if transform:
            vertices = [transform(*p) for p in vertices]
        boundary = defaultdict(int)
        for face in selected:
            for i,j in zip(face,face[1:]+face[:1]):
                boundary[(i,j)] += 1
        result = [tuple(reversed(face)) for face in selected]
        result.extend(tuple(i+count for i in face) for face in selected)
        result.extend((i,j,j+count,i+count) for i,j in boundary if (j,i) not in boundary)
        if not result:
            raise ValueError(f"Triangulation produced no faces: {area}")
        return self.add(vertices,result,material)

    def beam(self, a, b, w, d, material):
        a = Vector(a)
        b = Vector(b)
        h = b-a
        q = h.to_track_quat("Z","Y")
        self.box((-w/2,-d/2,0),(w/2,d/2,h.length),material,
                 lambda x,y,z: tuple(a+q@Vector((x,y,z))))

    def cylinder(self,x,y,z,r,h,material,sides=16):
        profile = [(x+r*math.cos(2*math.pi*i/sides),y+r*math.sin(2*math.pi*i/sides)) for i in range(sides)]
        self.solid(profile,z,z+h,material)

def produce(id, g, role, group, records, state="inferred", walk=None, level=None, room=None, **properties):
    if id in used or not g.faces:
        raise ValueError(f"Duplicate or empty component: {id}")
    used.add(id)
    mesh = bpy.data.meshes.new(id)
    mesh.from_pydata([world(v) for v in g.vertices],[],g.faces)
    slots = list(dict.fromkeys(g.face_materials))
    for slot in slots:
        mesh.materials.append(MATERIALS[slot])
    for poly, mat in zip(mesh.polygons, g.face_materials, strict=True):
        poly.material_index = slots.index(mat)
    mesh.update()
    obj = bpy.data.objects.new(id,mesh)
    groups[group].objects.link(obj)
    obj["part_id"] = PART
    obj["component_id"] = id
    obj["role"] = role
    obj["source_ids_json"] = json.dumps(records)
    obj["evidence_state"] = state
    if walk:
        obj["walk_role"] = walk
    if level:
        obj["level_id"] = f"L{level}"
    if room:
        obj["room_id"] = room
    for key,value in properties.items():
        obj[key] = value
    return obj

def sample(id, obj, index, local_point):
    controls.append({"component_id":id,"vertex_index":index,"expected_xyz":list(world(local_point))})

def offset_ring(poly, offset):
    p = np.asarray(poly,dtype=float)
    centers = []
    for k, pt in enumerate(p):
        a = pt-p[k-1]
        b = p[(k+1)%len(p)]-pt
        a = np.asarray((-a[1],a[0]))/np.linalg.norm(a)
        b = np.asarray((-b[1],b[0]))/np.linalg.norm(b)
        centers.append(tuple(pt+(a+b)*offset/(1.+a@b)))
    return centers

# The Commons frames resolve the entire east edge, the north run, and both
# returns of the east face. The far south and west keep their screened profile.
PHOTO_EAVE_EDGES = frozenset(range(6))
PERIMETER = np.asarray(OUTER,dtype=float)
EDGE_DIRS = np.roll(PERIMETER,-1,axis=0)-PERIMETER
EDGE_LENGTHS = np.linalg.norm(EDGE_DIRS,axis=1)
EDGE_DIRS /= EDGE_LENGTHS[:,None]
NORMALS = np.column_stack((-EDGE_DIRS[:,1],EDGE_DIRS[:,0]))
UPPER_SETBACKS = (-.84,-.80,-.84,-.80,-.80,-.80,0.,0.,0.,0.)

def offset_corners(begin, end):
    """Intersect the adjacent edge lines at each true plan corner."""
    return [
        tuple(vertex+np.linalg.solve([NORMALS[i-1],NORMALS[i]],[end[i-1],begin[i]]))
        for i,vertex in enumerate(PERIMETER)
    ]

def ledge_end_offsets(base, deep):
    """Continue the observed profile around the corner into the adjacent face."""
    count=len(PERIMETER)
    starts=[]
    ends=[]
    for i in range(count):
        starts.append(deep if i in PHOTO_EAVE_EDGES or (i-1)%count in PHOTO_EAVE_EDGES else base)
        ends.append(deep if i in PHOTO_EAVE_EDGES or (i+1)%count in PHOTO_EAVE_EDGES else base)
    return starts,ends

def ledge_perimeter(base, deep):
    starts,ends=ledge_end_offsets(base,deep)
    corners=offset_corners(starts,ends)
    positions=[]
    for i,p in enumerate(PERIMETER):
        positions.append(corners[i])
        breaks = ((2.60,base),) if i==6 else ((EDGE_LENGTHS[i]-2.60,base),) if i==9 else ()
        positions.extend(tuple(p+EDGE_DIRS[i]*dist+NORMALS[i]*off) for dist,off in breaks)
    return positions

UPPER_CORNERS = offset_corners(UPPER_SETBACKS,UPPER_SETBACKS)
TOP_GALLERIES = []

def ring_surface(g, rings, zs, material, closed=True):
    vertices = [(float(x),float(y),float(zs[j] if np.isscalar(zs[j]) else zs[j][i]))
                for j,ring in enumerate(rings) for i,(x,y) in enumerate(ring)]
    count = len(rings[0])
    legs = len(rings) if closed else len(rings)-1
    faces = []
    for k in range(legs):
        a=k*count
        b=((k+1)%len(rings))*count
        faces.extend((a+i,a+(i+1)%count,b+(i+1)%count,b+i) for i in range(count))
    g.add(vertices, faces, material)

def source_refs(key):
    return [f"S_408_{n}" for n in key.split()]

def add_route(id, level, points, clearance=.20):
    paths.append({"id":id,"level":f"L{level}","points":[list(world(p)) for p in points],"clearance_m":clearance})

raw_terrain = json.loads(gzip.decompress((HERE / CAMPUS["context_terrain"]).read_bytes()))
terrain_tree = BVHTree.FromPolygons(raw_terrain["vertices"],raw_terrain["faces"],all_triangles=True)

def original_ground(u,v):
    x,y,_ = world((u,v,0))
    hit = terrain_tree.ray_cast((x,y,60),(0,0,-1),75)[0]
    if hit is None:
        return None
    return hit.z-Z

# Site geometry follows the preserved terrain. Restoration of paving and retaining
# works is restricted to the access platforms and a few narrow foundation strips.
def samples_on_axis(a,b,pins,interval=2.0):
    return sorted(set([a,b,*pins,*np.arange(a,b,interval).tolist()]))

us = samples_on_axis(-5,86,[70.9,74.85,75.15,77.48,78,79.5,81.5,82,84])
vs = samples_on_axis(-12,101,[0,8.1,23.5,29.5,41,43.7,51,68,80.3,88.2,92.7,95.72,96,98.5])
site_vertices, surface_values = [], {}
for j,v in enumerate(vs):
    for i,u in enumerate(us):
        value = original_ground(u,v)
        if value is not None:
            surface_values[(i,j)] = value
        site_vertices.append((u,v,value if value is not None else -3.0))
site_faces = []
for j in range(len(vs)-1):
    for i in range(len(us)-1):
        if all((a,b) in surface_values for a,b in [(i,j),(i+1,j),(i,j+1),(i+1,j+1)]):
            k = j*len(us)+i
            site_faces.extend([(k,k+1,k+len(us)+1),(k,k+len(us)+1,k+len(us))])
site = Assembly()
site.add(site_vertices,site_faces,"grass")
produce("SITE.TERRAIN",site,"site","site",source_refs("V01"),"documented","support")
site_tree = BVHTree.FromPolygons(site_vertices,site_faces,all_triangles=True)

def ground(u,v):
    hit = site_tree.ray_cast((u,v,50),(0,0,-1),70)[0]
    if hit is None:
        value = original_ground(u,v)
        if value is None:
            raise ValueError(f"Outside prepared terrain: {u}, {v}")
        return value
    return hit.z

def ground_path(u0,v0,u1,v1,step=.65):
    n=max(1,math.ceil(math.hypot(u1-u0,v1-v0)/step))
    pairs=[(u0+(u1-u0)*j/n,v0+(v1-v0)*j/n) for j in range(n+1)]
    return [(u,v,ground(u,v)) for u,v in pairs]

def paved_strip(id, axis, width, materials="path"):
    g = Assembly()
    points=[]
    for i, (u,v) in enumerate(axis):
        a=np.asarray(axis[max(0,i-1)])
        b=np.asarray(axis[min(len(axis)-1,i+1)])
        d=b-a
        side = np.asarray((-d[1],d[0]))*.5*width/np.linalg.norm(d)
        for sign in (-1,1):
            ux,vy=np.asarray((u,v))+sign*side
            points.append((ux,vy,ground(ux,vy)+.022))
    bottom=[(u,v,z-.065) for u,v,z in points]
    faces=[]
    m=len(points)
    for k in range(0,m-2,2):
        faces.extend([(k,k+2,k+3,k+1), (k+m,k+1+m,k+3+m,k+2+m),
                      (k,k+m,k+2+m,k+2),(k+1,k+3,k+3+m,k+1+m)])
    faces.extend([(0,1,1+m,m),(m-2,2*m-2,2*m-1,m-1)])
    g.add([*points,*bottom],faces,materials)
    produce(id,g,"site","site",source_refs("V01 AIR24 VERIFY23"),"photo_estimated","support")

paved_strip("SITE.EAST_APPROACH",[(82,-5),(82,4),(82,18),(82,31),(82,43.7),(82,58),(81,72),(80,79),(77,85),(70,90.4)],2.55)
paved_strip("SITE.NORTH_APPROACH",[(10,96.0),(22,96.0),(32,96.0),(37.2,96.0),(51,96.0),(63,95.0),(70,92.0)],2.45)
paved_strip("SITE.SOUTH_WALK",[(3,-8),(13,-8),(28,-8),(44,-8),(57,-8),(66,-8),(75,-8),(82,-5)],1.60)
paved_strip("SITE.EAST_FRONT_CROSS",[(78.05,43.7),(79,43.7),(80.45,43.7),(82.8,43.7)],2.75)
paved_strip("SITE.NORTH_FRONT_CROSS",[(37.2,95.9),(37.2,96.5),(37.2,97.6),(37.2,99.6)],2.45)

foundation = Assembly()
outer_toe = offset_ring(OUTER,.40)
inner_toe = offset_ring(OUTER,-.49)
runs = [[],[]]
for k in range(len(OUTER)):
    for coll, poly in zip(runs,[outer_toe,inner_toe]):
        a=poly[k]
        b=poly[(k+1)%len(poly)]
        reference=math.dist(OUTER[k],OUTER[(k+1)%len(OUTER)])
        sub=max(1,math.ceil(reference/1.9))
        coll.extend(tuple(a[i]+(b[i]-a[i])*j/sub for i in (0,1)) for j in range(sub))
low_levels = [[min(-.35,ground(*pt)-.15) for pt in ring] for ring in runs]
ring_surface(foundation,[runs[0],runs[0],runs[1],runs[1]], [low_levels[0],.18,.18,low_levels[1]], "stone")
for key in ("south","west"):
    if key=="south":
        corners=[(2.62,-.44),(69.,-.44)]
    else:
        corners=[(-.44,8.35),(-.44,88.10)]
    count=math.ceil(math.dist(*corners)/1.65)
    for i in range(count):
        a=tuple(corners[0][j]+(corners[1][j]-corners[0][j])*i/count for j in (0,1))
        b=tuple(corners[0][j]+(corners[1][j]-corners[0][j])*(i+1)/count for j in (0,1))
        z_base=(ground(*a)+ground(*b))/2
        foundation.beam((a[0],a[1],z_base+.33),(b[0],b[1],z_base+.33),.09,.12,"trim")
produce("SITE.PLINTH",foundation,"foundation","site",source_refs("V01 ESE23 ENE23 VERIFY23"),"photo_estimated","obstacle")

def portal_access(which):
    g = Assembly()
    if which=="E":
        outer, toe, center, width, n = 75.15,77.95,43.7,9.8,6
        back=70.45
        transform=lambda travel,side,z:(travel,side,z)
        segment=ground_path(82,center,toe+.20,center)
        end=(70.1,center,0)
    else:
        outer,toe,center,width,n=92.75,95.97,37.2,9.0,8
        back=87.85
        transform=lambda travel,side,z:(side,travel,z)
        segment=ground_path(center,98.5,center,toe+.17)
        end=(center,87.6,0)
    minz=ground(*transform(toe,center,0)[:2])
    g.box((back,center-width/2,-.22),(outer,center+width/2,0),"stone",transform)
    tread = (toe-outer)/n
    for j in range(n):
        a = toe-tread*(j+1)
        b = toe-tread*j
        upper=minz + (j+1)*(-minz)/n
        g.box((a,center-width/2,minz-.11),(b,center+width/2,upper-.035),"stone",transform)
        g.box((a-.008,center-width/2-.035,upper-.035),(b+.028,center+width/2+.035,upper),"trim",transform)
        segment.append(transform((a+b)*.5,center,upper))
    segment.extend([transform(outer-.18,center,0),transform((outer+back)*.5,center,0),end])
    produce(f"SITE.{which}_ENTRY_TREADS",g,"stair","site",source_refs("PLAN22 ENE23 AIR24 V01"),"photo_estimated","support")
    stair_railing = Assembly()
    for side in (center-width/2-.04,center+width/2+.04):
        for travel,z_side in [(toe-.20,minz),((toe+outer)/2,minz*.5),(outer+.06,0),(back+.30,0)]:
            stair_railing.beam(transform(travel,side,z_side),transform(travel,side,z_side+.94),.055,.055,"metal")
        stair_railing.beam(transform(toe-.20,side,minz+.95),transform(outer+.03,side,.96),.066,.064,"metal")
        stair_railing.beam(transform(outer+.03,side,.96),transform(back+.3,side,.96),.066,.064,"metal")
    produce(f"SITE.{which}_ENTRY_RAIL",stair_railing,"railing","site",source_refs("ENE23 AIR24 VERIFY23"),"inferred","obstacle")
    return segment

east_entry = portal_access("E")
north_entry = portal_access("N")

south_stairs=Assembly()
s_toe=(15.8,-6.8)
s_low=ground(*s_toe)
for j in range(23):
    a=-6.8+.29*j
    top=s_low+(j+1)*(-s_low)/23
    south_stairs.box((14.44,a,s_low-.05),(17.16,a+.292,top),"stone")
south_stairs.box((14.15,-.13,-.36),(17.45,.54,0),"stone")
south_retaining=Assembly()
for x in (14.16,17.44):
    south_retaining.solid([(-6.8,s_low),(-.04,0),(-.04,.49),(-6.8,s_low+.43)],
                         -.12,.12,"trim", transform=lambda y,z,o,x=x:(x+o,y,z))
produce("SITE.S_SERVICE_STAIR",south_stairs,"stair","site",source_refs("V01 VERIFY23 AIR24"),"inferred","support")
produce("SITE.S_SERVICE_STAIR_RETURN",south_retaining,"foundation","site",source_refs("V01 VERIFY23 AIR24"),"inferred","obstacle")
for name, u,v in [("south",23.5,-.71),("east",72.4,17),("north",63,89.25),("west",-1.08,68),
                  ("southwest",1.8,-.92),("southeast",68.5,-.74),("northeast",69.8,90),("west-interface",-1.9,41)]:
    contacts.append({"id":name,"xyz":list(world((u,v,ground(u,v))))})
for name, local in [("east-threshold",(74.80,43.7,0)),("north-threshold",(37.2,92.40,0))]:
    contacts.append({"id":name,"xyz":list(world(local))})
features["site_design"]={"frozen_surface_max_resample_at_registered_contacts_m":max(
    abs(ground(u,v)-original_ground(u,v)) for u,v in [(23.5,-.71),(72.4,17),(63,89.25),(-1.08,68)]),
    "coverage_approach":"resample frozen display terrain with no overall site raising",
    "south_service_access":"narrow stepped connector and local retaining flanks",
    "east_riser_m":abs(ground(77.95,43.7))/6,"north_riser_m":abs(ground(37.2,95.97))/8}


@dataclass
class Opening:
    center: float
    width: float
    sill: float
    spring: float
    rise: float = 0.
    use: str = "window"

    def profile(self, growth=0.):
        t=self.center
        r=self.width/2+growth
        q=self.sill-growth
        if not self.rise:
            return rect(t-r,q,t+r,self.spring+growth)
        curve=[(t+r*math.cos(math.pi*k/18),
                self.spring+(self.rise+growth)*math.sin(math.pi*k/18)) for k in range(19)]
        return [(t-r,q),(t+r,q),*curve]

class Face:
    def __init__(self,id,direction,fixed,start,end,keys,group="shell",base=.045,top=17.52):
        self.id=id
        self.direction=direction
        self.fixed=fixed
        self.start=start
        self.end=end
        self.records=source_refs(keys)
        self.group=group
        self.base=base
        self.top=top

    def pos(self,t,d,z):
        k=self.fixed
        if self.direction=="E":
            return (k+d,t,z)
        if self.direction=="W":
            return (k-d,t,z)
        if self.direction=="N":
            return (t,k+d,z)
        return (t,k-d,z)

    def face_space(self,t,z,d):
        return self.pos(t,d,z)

    def box(self,g,t0,t1,d0,d1,z0,z1,mat):
        g.box((t0,d0,z0),(t1,d1,z1),mat,self.pos)

    def draw(self, openings, piers=(), arches=True, vents=(), deep_arches=False):
        outer = rect(self.start,self.base,self.end,self.top)
        holes = [o.profile() for o in openings] + list(vents)
        wall = Assembly()
        band = 13.02
        if self.base < band < self.top and all(not (o.sill<band<o.spring+o.rise) for o in openings):
            low_holes = [o.profile() for o in openings if o.sill<band] + list(vents)
            high_holes = [o.profile() for o in openings if o.sill>band]
            wall.solid(rect(self.start,self.base,self.end,band),-.43,0,"brick",low_holes,self.face_space)
            wall.solid(rect(self.start,band,self.end,self.top),-.43,0,"stone",high_holes,self.face_space)
        else:
            wall.solid(outer,-.43,0,"stone" if self.base>=13.02 else "brick",holes,self.face_space)
        produce(f"WALL.{self.id}",wall,"wall",self.group,self.records,"photo_estimated" if self.id[0]!="W" else "inferred","obstacle")
        trim = Assembly()
        glass = Assembly()
        frames = Assembly()
        voussoirs = Assembly()
        for opening in openings:
            t,r=opening.center, opening.width/2
            top=opening.spring+opening.rise
            if opening.rise and arches:
                if deep_arches and opening.use=="arch":
                    widths=[(.103,.095,"arch_joint"),(.232,.148,"brick"),(.384,.202,"brick")]
                    self.arch_veneers(voussoirs,opening)
                elif opening.use=="public":
                    widths=[(.12,.064,"brick"),(.23,.125,"trim")]
                else:
                    widths=[(.075,.063,"brick"),(.16,.101,"brick")]
                inner=0.001
                for outer_growth, depth, mat in widths:
                    arc=[]
                    for a,b in [(inner,1),(outer_growth,-1)]:
                        stations=range(19) if b==1 else range(18,-1,-1)
                        arc.extend([(t+(r+a)*math.cos(math.pi*k/18),
                                     opening.spring+(opening.rise+a)*math.sin(math.pi*k/18)) for k in stations])
                    trim.solid(arc,-.008,depth,mat,transform=self.face_space)
                    inner=outer_growth+.002
                for t1 in (t-r,t+r):
                    if deep_arches and opening.use=="arch":
                        # The inner reveal remains visible behind the brick courses.
                        side = -1 if t1<t else 1
                        self.box(trim,t1,t1+.095*side,-.35,.06,opening.sill,opening.spring,"arch_joint")
                        self.box(trim,t1+.096*side,t1+.222*side,-.05,.128,opening.sill,opening.spring,"brick")
                        self.box(trim,t1+.222*side,t1+.365*side,-.04,.174,opening.sill,opening.spring,"brick")
                    else:
                        self.box(trim,t1-.10,t1+.10,-.055,.115,opening.sill,opening.spring,"brick")
                        self.box(trim,t1-.13,t1+.13,-.041,.155,opening.spring-.12,opening.spring+.07,"trim")
            if opening.use in {"public","exit"}:
                half_clear=1.31 if opening.use=="public" else .93
                jamb= min(half_clear, r-.11)
                self.box(frames,t-r,t-r+.08,-.22,-.115,opening.sill,opening.spring,"dark")
                self.box(frames,t+r-.08,t+r,-.22,-.115,opening.sill,opening.spring,"dark")
                self.box(frames,t-jamb-.05,t-jamb+.04,-.30,-.16,opening.sill,2.42,"dark")
                self.box(frames,t+jamb-.04,t+jamb+.05,-.30,-.16,opening.sill,2.42,"dark")
                for sign in (-1,1):
                    a=t+sign*jamb
                    b=t+sign*(r-.043)
                    if abs(b-a)>.08:
                        self.box(glass,a,b,-.25,-.221,opening.sill+.08,2.46,"glass")
                    door_t=t+sign*(jamb+.025)
                    self.box(frames,door_t-.035,door_t+.035,-1.44,-.246,opening.sill+.065,2.38,"metal")
                    self.box(glass,door_t-.017,door_t+.017,-1.37,-.282,opening.sill+.18,2.27,"glass")
                profile=opening.profile()
                if opening.rise:
                    beam_poly=[(t-r,2.40),(t+r,2.40),*profile[2:]]
                else:
                    beam_poly=rect(t-r,2.4,t+r,opening.spring)
                glass.solid(beam_poly,-.248,-.22,"glass",transform=self.face_space)
                self.box(frames,t-r,t+r,-.25,-.11,2.39,2.48,"dark")
                self.box(frames,t-r,t+r,-.31,.06,opening.sill-.04,opening.sill+.02,"trim")
            else:
                pane = opening.profile(-.057)
                glass.solid(pane,-.277,-.249,"glass",transform=self.face_space)
                for side in (-1,1):
                    station=t+side*(r-.046)
                    self.box(frames,station-.052,station+.052,-.34,-.195,opening.sill,opening.spring,"metal")
                self.box(frames,t-r,t+r,-.30,-.175,opening.sill-.015,opening.sill+.064,"metal")
                if opening.use=="loggia":
                    split=opening.spring-.78
                    self.box(frames,t-r,t+r,-.29,-.152,split-.052,split+.033,"dark")
                    for i in range(1,4):
                        member=t-r+opening.width*i/4
                        self.box(frames,member-.027,member+.027,-.296,-.173,opening.sill+.039,split-.028,"metal")
                    self.box(frames,t-r,t+r,-.26,-.157,opening.sill+.71,opening.sill+.768,"metal")
                    for z in np.arange(split+.08,top-.07,.12):
                        self.box(frames,t-r+.052,t+r-.052,-.221,-.076,z,z+.038,"dark")
                    self.box(frames,t-r,t+r,-.280,-.149,top-.078,top,"metal")
                elif opening.use=="louver":
                    n=max(3,round((opening.spring-opening.sill)/.123))
                    for k in range(n):
                        z=opening.sill+(k+.5)*(opening.spring-opening.sill)/n
                        self.box(frames,t-r+.1,t+r-.1,-.23,-.05,z,z+.043,"dark")
                else:
                    n = 2 if opening.width < 2.65 else 3
                    for k in range(1,n):
                        station=t-r+opening.width*k/n
                        high=(opening.spring+opening.rise*math.sqrt(max(0,1-((station-t)/r)**2))) if opening.rise else opening.spring
                        self.box(frames,station-.032,station+.032,-.275,-.154,opening.sill+.055,high-.036,"dark")
                    for z in np.arange(opening.sill+.77,top-.28,.86 if opening.width>2.5 else .91):
                        if z > opening.spring and opening.rise:
                            span=r*math.sqrt(max(0,1-((z-opening.spring)/opening.rise)**2))
                        else:
                            span=r
                        self.box(frames,t-span+.065,t+span-.065,-.28,-.17,z-.023,z+.025,"dark")
                    if opening.rise:
                        band=opening.profile(.008)[2:]+opening.profile(-.058)[2:][::-1]
                        frames.solid(band,-.268,-.176,"dark",transform=self.face_space)
                    else:
                        self.box(frames,t-r,t+r,-.28,-.15,top-.078,top,"metal")
                self.box(trim,t-r-.11,t+r+.11,-.028,.12,opening.sill-.08,opening.sill-.015,"stone")
        for t in piers:
            siding = [loop for loop in vents if all(t-.34 < u < t+.34 for u,_ in loop)]
            if siding:
                trim.solid(rect(t-.34,.23,t+.34,8.33),-.019,.171,"brick",siding,self.face_space)
            else:
                self.box(trim,t-.34,t+.34,-.019,.171,.23,8.33,"brick")
            self.box(trim,t-.43,t+.43,-.016,.26,.18,.34,"stone")
            self.box(trim,t-.43,t+.43,-.013,.25,8.16,8.29,"trim")
            self.box(trim,t-.30,t+.30,-.01,.13,8.58,12.73,"brick")
        if voussoirs.faces:
            produce(f"DETAIL.{self.id}.BRICK_ARCH_VOUSSOIRS",voussoirs,"trim",self.group,self.records,"photo_estimated")
        if trim.faces:
            produce(f"DETAIL.{self.id}",trim,"trim",self.group,self.records,"photo_estimated")
        if frames.faces:
            produce(f"FRAME.{self.id}",frames,"window",self.group,self.records,"photo_estimated","obstacle")
            produce(f"GLASS.{self.id}",glass,"window",self.group,self.records,"photo_estimated","obstacle")

    def arch_veneers(self, g, opening):
        t,r,base=opening.center,opening.width/2,opening.spring
        for inner,outer,face_depth,divisions in [
            (.017,.102,.111,21),(.113,.230,.166,23),(.241,.381,.221,25)
        ]:
            for i in range(divisions):
                a=(i+.038)*math.pi/divisions
                b=(i+.962)*math.pi/divisions
                angles=np.linspace(a,b,4)
                def vertex(radius,angle):
                    return (t+(r+radius)*math.cos(angle),base+(opening.rise+radius)*math.sin(angle))
                ring=[vertex(inner,x) for x in angles]
                ring.extend(vertex(outer,x) for x in angles[::-1])
                g.solid(ring,face_depth-.021,face_depth,"brick",transform=self.face_space)

def low_bay(t, style, measured_arch=False):
    if style=="arch":
        return [Opening(t,3.22,.36,5.83,1.73)] if measured_arch else [Opening(t,3.22,.36,5.65,1.61)]
    if style=="narrow":
        return [Opening(t,1.35,.62,7.91)]
    if style=="deep":
        return [Opening(t,1.82,.83,7.79),Opening(t+1.35,.62,1.54,7.37,use="louver")]
    if style=="exit":
        return [Opening(t,2.50,.065,3.25,use="exit"),Opening(t,2.15,4.8,7.56)]
    if style=="public":
        return [Opening(t,5.32,.062,4.26,2.45,use="public")]
    raise ValueError(style)

def ledges():
    profiles = [
        [(.065,.01),(.24,.065),(.365,.15),(.365,.28),(.34,.35),(.046,.39)],
        [(-.10,8.20),(.20,8.24),(.29,8.30),(.33,8.37),(.34,8.47),(.34,8.51),(.26,8.55),(-.10,8.61)],
        [(-.20,12.62),(.13,12.66),(.22,12.71),(.32,12.77),(.345,12.86),(.345,12.91),(.29,12.95),(-.20,12.98)],
        [(-.13,16.83),(.14,16.86),(.24,16.94),(.33,17.03),(.39,17.10),(.39,17.18),(.32,17.21),(-.13,17.29)],
    ]
    visible = {
        2:[(-.20,8.17),(.29,8.21),(.46,8.27),(.67,8.33),(.82,8.41),(.82,8.61),(.71,8.70),(-.20,8.76)],
        3:[(-1.08,12.54),(.26,12.61),(.42,12.72),(.61,12.81),(.80,12.91),(.80,13.18),(.69,13.28),(-1.08,13.32)],
        4:[(-1.09,16.95),(.52,16.99),(.70,17.06),(.93,17.13),(1.16,17.20),(1.16,17.41),(1.08,17.48),(-1.09,17.51)],
    }
    for i, profile in enumerate(profiles,1):
        g=Assembly()
        if i not in visible:
            rings=[offset_ring(OUTER,d) for d,z in profile]
            zs=[z for d,z in profile]
        else:
            rings=[ledge_perimeter(d,deep) for (d,z),(deep,h) in zip(profile,visible[i],strict=True)]
            # Transition the full section, including its height, on the south/west returns.
            zs=[]
            for (_,base),(_,deep) in zip(profile,visible[i],strict=True):
                heights=[]
                for k in range(len(OUTER)):
                    at_deep=k in PHOTO_EAVE_EDGES or (k-1)%len(OUTER) in PHOTO_EAVE_EDGES
                    heights.append(deep if at_deep else base)
                    if k in (6,9):
                        heights.append(base)
                zs.append(heights)
        ring_surface(g,rings,zs,"stone")
        obj=produce(f"SHELL.COURSE.{i}",g,"trim","shell",source_refs("ESE23 ENE23 AIR24"),"photo_estimated")
        if i==2:
            sample(obj["component_id"],obj,0,g.vertices[0])

def circle_uv(u,z,radius,resolution=32):
    return [(u+radius*math.cos(2*math.pi*i/resolution),z+radius*math.sin(2*math.pi*i/resolution))
            for i in range(resolution)]

# Visible small recesses are set by position relative to the two confirmed arch pairs.
EAST_ROUNDS = [(16.45,6.49),(22.10,6.48),(28.45,6.43),(34.35,6.39),(39.86,6.36),
               (47.35,6.44),(53.30,6.42),(58.95,6.43),(64.85,6.48),(71.00,6.52)]
NORTH_ROUNDS = [(53.3,6.47),(47.,6.42),(41.10,6.42),(29.3,6.40),(23.9,6.39)]
EAST_VERTICALS = [(16.45,1.31,4.29),(28.45,1.31,4.29)]
VENT_R = .257

def facade_vents(rounds,longs):
    return [circle_uv(u,z,VENT_R) for u,z in rounds]+[rect(t-.195,lo,t+.195,hi) for t,lo,hi in longs]

def build_upper(face,segment,window_stations,old_piers=()):
    a,b = np.asarray(UPPER_CORNERS[segment]),np.asarray(UPPER_CORNERS[(segment+1)%len(OUTER)])
    along,normal = (1,0) if face.direction in ("E","W") else (0,1)
    endpoints = sorted((a[along],b[along]))
    high = Face(f"{face.id}.L4",face.direction,float(a[normal]),*endpoints,
                "ESE23 ENE23 AIR24 VERIFY23" if segment in PHOTO_EAVE_EDGES else "AIR24 VERIFY23 ESRI",
                base=13.02,top=17.62)
    windows=[]
    for t,width in window_stations:
        lo=max(t-width/2,high.start+.26)
        end=min(t+width/2,high.end-.26)
        if end-lo<.63:
            continue
        if segment in PHOTO_EAVE_EDGES:
            windows.append(Opening((lo+end)/2,end-lo,13.50,16.75,use="loggia"))
        else:
            windows.append(Opening((lo+end)/2,end-lo,13.40,16.64))
    high.draw(windows)
    if segment in PHOTO_EAVE_EDGES:
        TOP_GALLERIES.append((face,segment,windows))
    elif old_piers:
        piers=Assembly()
        for t in old_piers:
            if high.start+.31<t<high.end-.31:
                high.box(piers,t-.19,t+.19,-.02,.08,13.12,17.01,"stone")
                high.box(piers,t-.25,t+.25,-.01,.146,16.94,17.15,"stone")
        if piers.faces:
            produce(f"DETAIL.{face.id}.L4_RETURN_PIERS",piers,"trim","shell",high.records,"inferred")
    return windows

def build_facade(face, lower, upper3, upper4, piers, segment, vents=()):
    measured_arch=face.id in {"E.MAIN","N.MAIN"}
    elevations=[opening for t,style in lower for opening in low_bay(t,style,measured_arch)]
    elevations += [Opening(t,w,9.18,12.20,use="louver" if k=="louver" else "window") for t,w,k in upper3]
    face.top=13.02
    face.draw(elevations,piers,vents=vents,deep_arches=measured_arch)
    return elevations+build_upper(face,segment,upper4,piers)

east_face=Face("E.MAIN","E",70.9,8.10,80.3,"ESE23 ENE23 AIR24 VERIFY23")
east_lower=[(10.6,"narrow"),(13.8,"narrow"),(19.0,"arch"),(25.2,"arch"),(31.7,"deep"),(37.0,"arch"),
            (43.7,"public"),(50.5,"arch"),(55.8,"deep"),(61.8,"arch"),(68.0,"arch"),(74.0,"narrow"),(77.1,"narrow")]
east_u3=[(t,w,k) for t,w,k in [
    (10.6,1.35,"win"),(13.8,1.30,"win"),(19.1,2.7,"win"),(25.2,2.7,"win"),(31.3,1.83,"win"),
    (36.3,2.53,"win"),(39.7,.89,"louver"),(43.7,2.9,"win"),(48.5,1.88,"win"),(51.1,2.6,"win"),
    (55.5,1.55,"win"),(61.6,2.48,"win"),(64.4,1.04,"louver"),(68.2,2.57,"win"),
    (73.4,1.6,"win"),(76.7,1.8,"win"),]]
east_top=[(t,w) for t,w in [(10.6,3.2),(14.5,3.14),(18.4,3.24),(22.2,3.13),(26.2,3.30),(30.2,3.16),
                             (34.0,3.10),(37.7,3.12),(41.6,3.21),(45.5,3.3),(49.4,3.14),(53.5,3.24),
                             (57.5,3.14),(61.5,3.28),(65.4,3.10),(69.25,3.20),(73.0,3.17),(77.1,3.23)]]
east_piers = [16.45,22.1,28.45,34.35,39.85,47.35,53.3,58.95,64.85,71.0,75.55]
east_windows=build_facade(east_face,east_lower,east_u3,east_top,east_piers,3,facade_vents(EAST_ROUNDS,EAST_VERTICALS))

south_face=Face("S.MAIN","S",0.,2.6,68.2,"AIR24 ESE23 VERIFY23")
south_lower=[(5.6,"narrow"),(9.9,"deep"),(15.8,"exit"),(21.3,"arch"),(27.1,"arch"),(32.8,"arch"),
             (38.5,"arch"),(44.3,"arch"),(50.1,"arch"),(55.9,"deep"),(62.4,"narrow"),(65.7,"narrow")]
south_u3=[(x,2.15,"win") for x in [5.7,9.8,15.8,21.35,27.1,32.8,38.5,44.3,50.1,55.9,61.1,65.7]]
south_top=[(4.64+3.65*i,2.96) for i in range(18)]
south_windows=build_facade(south_face,south_lower,south_u3,south_top,[12.5,18.5,24.2,30.02,35.7,41.4,47.2,53.,59.6],6)

north_face=Face("N.MAIN","N",88.2,0,68.2,"ENE23 AIR24 VERIFY23 PLAN22")
north_lower=[(3.25,"narrow"),(8.15,"deep"),(14.4,"narrow"),(20.8,"arch"),(27.0,"arch"),(32.1,"deep"),(37.2,"public"),
             (43.6,"arch"),(49.6,"deep"),(55.9,"arch"),(61.4,"narrow"),(64.8,"narrow")]
north_u3=[(2.9,1.5,"win"),(8.1,2.15,"win"),(14.3,2.3,"win"),(20.8,2.25,"win"),(26.8,2.4,"win"),(32.7,1.85,"win"),
          (37.2,2.65,"win"),(43.8,2.48,"win"),(49.8,2.48,"win"),(55.8,2.65,"win"),(61.2,1.35,"win"),(65.1,1.40,"win")]
north_top=[(2.4+i*3.74,3.02) for i in range(18)]
north_windows=build_facade(north_face,north_lower,north_u3,north_top,[5.4,11.7,17.4,23.9,29.3,35.1,41.1,47.,53.3,58.9,63.3],0,facade_vents(NORTH_ROUNDS,()))

west_face=Face("W.MAIN","W",0,8.3,88.2,"VERIFY23 AIR24 ESRI")
west_lower=[(12.2,"exit"),(17.9,"deep"),(24.7,"narrow"),(29.5,"narrow"),(35.2,"deep"),(41.0,"exit"),
            (49.1,"deep"),(57.3,"narrow"),(65.0,"deep"),(71.8,"narrow"),(76.5,"narrow"),(82.3,"deep")]
west_u3=[(t,1.80,"win") for t in [12.3,17.0,24.7,29.5,33.5,37.7,46.4,51.8,57.3,63.,69.4,74.4,79.4,84.5]]
west_top=[(10.4+i*4.00,2.96) for i in range(20)]
west_windows=build_facade(west_face,west_lower,west_u3,west_top,[15,21.7,27,32.3,38.35,44.5,54.3,60,67.4,73.6,80.0],9)

for direction,fixed,start,end,kind,segment in [
    ("E",68.2,0,8.1,"SE",5),("S",8.1,68.2,70.9,"ESE",4),
    ("E",68.2,80.3,88.2,"NE",1),("N",80.3,68.2,70.9,"ENE",2),
    ("W",2.6,0,8.3,"SW",7),("S",8.3,0,2.6,"WSW",8),
]:
    profile=Face(f"{direction}.{kind}",direction,fixed,start,end,"ESE23 ENE23 VERIFY23 AIR24")
    if end-start>5:
        center=(start+end)/2
        openings=[*low_bay(center-1.25,"narrow"),*low_bay(center+1.25,"narrow"),Opening(center,2.0,9.18,12.18)]
        stations=[(center-1.70,2.55),(center+1.70,2.55)]
    else:
        openings=[Opening((start+end)/2,1.15,9.18,12.0)]
        stations=[((start+end)/2,1.75)]
    profile.top=13.02
    profile.draw(openings)
    build_upper(profile,segment,stations)
ledges()

def gallery_post(g,face,t, width):
    face.box(g,t-width*.59,t+width*.59,.098,.79,13.263,13.46,"stone")
    face.box(g,t-width*.5,t+width*.5,.128,.711,13.46,16.89,"stone")
    face.box(g,t-width*.56,t+width*.56,.092,.786,16.89,17.032,"stone")
    face.box(g,t-width*.67,t+width*.67,.04,.858,17.032,17.16,"trim")
    face.box(g,t-.107,t+.107,.74,1.155,17.087,17.24,"stone")

gallery_sections={}
for face,segment,windows in TOP_GALLERIES:
    if not windows:
        continue
    grid=[face.start, *[(a.center+a.width*.50+b.center-b.width*.50)/2
                       for a,b in zip(windows,windows[1:])], face.end]
    g=Assembly()
    rail=Assembly()
    for t in grid[1:-1]:
        gallery_post(g,face,t,.51 if face.id=="E.MAIN" else .55)
    if segment in (0,5):
        station=face.start+.30
        gallery_post(g,face,station,.59)
    for a,b in zip(grid,grid[1:]):
        lo,hi=a+.31,b-.31
        if hi-lo<.22:
            continue
        face.box(rail,lo,hi,.561,.624,13.345,13.42,"metal")
        face.box(rail,lo,hi,.574,.597,13.42,14.17,"rail_glass")
        face.box(rail,lo-.023,hi+.023,.545,.642,14.167,14.232,"metal")
        for t in np.linspace(lo,hi,4 if hi-lo>2.9 else 3):
            face.box(rail,t-.023,t+.023,.542,.625,13.265,14.206,"metal")
    if g.faces:
        produce(f"L4.LOGGIA.{face.id}.PIERS",g,"column","shell",face.records,"photo_estimated","obstacle")
    if rail.faces:
        produce(f"L4.LOGGIA.{face.id}.RAILING",rail,"railing","shell",face.records,"photo_estimated","obstacle")
    gallery_sections[face.id]={"post_stations_m":[round(u,3) for u in grid[1:-1]],
                                "window_recess_from_main_wall_m":abs(UPPER_SETBACKS[segment]),
                                "front_glass_guard_d":.58}

corner_posts=Assembly()
for i in range(1,6):
    point=PERIMETER[i]+(NORMALS[i-1]+NORMALS[i])*.423
    u,v=point
    for width,a,z in [(.69,13.28,13.45),(.567,13.45,16.88),(.655,16.88,17.026),(.745,17.026,17.19)]:
        corner_posts.box((u-width*.5,v-width*.5,a),(u+width*.5,v+width*.5,z),"stone")
    for normal in [NORMALS[i-1],NORMALS[i]]:
        a=Vector((*point,17.15))
        b=a+Vector((*normal,0))*.735
        corner_posts.beam(a,b,.178,.19,"stone")
produce("L4.LOGGIA.MITERED_CORNER_PIERS",corner_posts,"column","shell",
        source_refs("ESE23 ENE23"),"photo_estimated","obstacle")
features["photo_facade_details"]={"version":"R002","gallery":gallery_sections,
    "east_north_band_max_projection_m":[.82,.80,1.16],"roof_eave_projection_m":1.31,
    "east_round_grilles":len(EAST_ROUNDS),"north_round_grilles":len(NORTH_ROUNDS),
    "west_and_south_band_transitions_m":2.60}

return_corners = Assembly()
inner_wall_line = offset_ring(OUTER, -.43)
for i,(u,v) in enumerate(OUTER):
    prev=np.asarray(OUTER[i-1],dtype=float)
    following=np.asarray(OUTER[(i+1)%len(OUTER)],dtype=float)
    vertex=np.asarray((u,v))
    incoming=(vertex-prev)/np.linalg.norm(vertex-prev)
    outgoing=(following-vertex)/np.linalg.norm(following-vertex)
    if incoming[0]*outgoing[1]-incoming[1]*outgoing[0] > 0.:
        a=vertex+np.asarray((incoming[1],-incoming[0]))*.432
        b=vertex+np.asarray((outgoing[1],-outgoing[0]))*.432
        ring=[(u,v),tuple(a),inner_wall_line[i],tuple(b)]
        return_corners.solid(ring,.045,13.02,"brick")
        high=np.asarray(UPPER_CORNERS[i])
        high_ring=[tuple(high),tuple(high-NORMALS[i-1]*.432),
                   tuple(high-(NORMALS[i-1]+NORMALS[i])*.43),tuple(high-NORMALS[i]*.432)]
        return_corners.solid(high_ring,13.02,17.62,"stone")
produce("WALL.MITERED_RETURNS",return_corners,"wall","shell",source_refs("ENE23 ESE23 VERIFY23"),"photo_estimated","obstacle")

# The close-view piers have shallow inset mortar reveals and a physical splayed plinth.
masonry=Assembly()
for face, stations in [
    (east_face,[16.45,22.1,28.45,34.35,39.85,47.35,53.3,58.95,64.85,71.0,75.55]),
    (north_face,[5.4,11.7,17.4,23.9,29.3,35.1,41.1,47.,53.3,58.9,63.3]),
]:
    for t in stations:
        for lo,hi in [(0.43,8.10),(8.78,12.53)]:
            for j,z in enumerate(np.arange(lo,hi,.215)):
                rounds=EAST_ROUNDS if face.direction=="E" else NORTH_ROUNDS
                if any(abs(t-u)<.34 and abs(z+.10-h)<.44 for u,h in rounds):
                    continue
                if face.direction=="E" and any(abs(t-u)<.34 and zl-.11<z<zh+.11 for u,zl,zh in EAST_VERTICALS):
                    continue
                offset = .017 if j%2 else -.013
                depth = .166 if z<8.3 else .126
                width=.251 if z>8.3 else .288
                face.box(masonry,t-width+offset,t+width+offset,depth,depth+.019,z,z+.182,"brick")
produce("DETAIL.E_N_MASONRY_COURSES",masonry,"trim","shell",source_refs("ESE23 ENE23"),"photo_estimated")

# Distinct loggias: the east hall porch has deeper stand-alone stone arches,
# the north porch connects straight into the north foyer and a narrower landing.
def porch(face, t, depth, width, pier, spring, rise, eaves, name):
    g=Assembly()
    pts=[(t-width/2+ pier/2, .19),(t+width/2-pier/2,.19),
         (t-width/2+pier/2,depth-pier/2),(t+width/2-pier/2,depth-pier/2)]
    for p,d in pts:
        for inset,z0,z1,stone in [(.18,.02,.28,"stone"),(.11,.28,.47,"trim"),(0,.47,spring-.13,"stone"),
                                 (.12,spring-.13,spring+.07,"stone"),(.22,spring+.07,spring+.24,"trim")]:
            size=pier/2+inset
            face.box(g,p-size,p+size,d-size,d+size,z0,z1,stone)
        for z in np.arange(.65,spring-.14,.45):
            face.box(g,p-pier/2-.008,p+pier/2+.008,d-pier/2-.009,d+pier/2+.009,z-.012,z,"trim")
    def arch_wall(u_mid,u_start,u_end,d0,d1,span,transform,peak):
        area=rect(u_start,spring-.20,u_end,eaves-.19)
        clear=Opening(u_mid,span,spring-.16,spring+.13,peak).profile()
        g.solid(area,d0,d1,"stone",[clear],transform)
        sleeve=Opening(u_mid,span,spring,spring+.13,peak)
        for r0,r1,tex,kick in [(0.005,.14,"trim",.06),(.142,.30,"stone",.095),(.302,.39,"trim",.072)]:
            band=sleeve.profile(r0)[2:]+sleeve.profile(r1)[2:][::-1]
            g.solid(band,d1-.015,d1+kick,tex,transform=transform)
    arch_wall(t,t-width/2,t+width/2,depth-pier,depth,width-2*pier-.22,face.face_space,rise)
    for side in (-1,1):
        trim_t=t+side*(width/2-pier)
        side_center=depth*.52
        def side_transform(d,z,q,side=side,trim_t=trim_t):
            return face.pos(trim_t+side*q,d,z)
        arch_wall(side_center,0,depth,0,pier,depth-2*pier*.65,side_transform,rise*.72)
    face.box(g,t-width/2-.23,t+width/2+.23,-.075,depth+.23,eaves-.19,eaves+.03,"trim")
    for q in np.arange(t-width/2+.30,t+width/2-.15,.65):
        face.box(g,q-.075,q+.075,depth-.18,depth+.23,eaves-.38,eaves-.18,"trim")
    def roof_pos(tt,dd):
        u,v,_=face.pos(tt,dd,0)
        return u,v
    p=[roof_pos(tt,dd) for tt,dd in rect(t-width/2-.38,-.15,t+width/2+.38,depth+.38)]
    ridge_shape=[roof_pos(tt,dd) for tt,dd in rect(t-width/2+.55,.34,t+width/2-.55,depth*.48)]
    ring_surface(g,[p,ridge_shape,ridge_shape,p],[eaves+.02,eaves+1.14,eaves+1.00,eaves-.10],"roof")
    g.solid(ridge_shape,eaves+.98,eaves+1.14,"roof")
    obj=produce(f"ENTRY.{name}_STONE_PORCH",g,"column","shell",face.records,"photo_estimated","obstacle")
    sample(obj["component_id"],obj,0,g.vertices[0])

porch(east_face,43.7,4.42,9.55,.96,3.67,2.25,7.08,"E")
porch(north_face,37.2,4.49,8.70,1.02,3.42,1.93,6.75,"N")

def paired_arch_canopy(id, lo, hi, depth, level, keys):
    canopy=Assembly()
    east_face.box(canopy,lo,hi,-.046,depth,level,level+.143,"metal")
    east_face.box(canopy,lo-.033,hi+.039,depth-.146,depth+.037,level-.077,level+.214,"dark")
    east_face.box(canopy,lo-.023,hi+.021,depth-.202,depth+.022,level+.218,level+.281,"trim")
    for t in np.linspace(lo+.34,hi-.34,5):
        east_face.box(canopy,t-.067,t+.067,-.072,.145,level-.36,level-.189,"metal")
        canopy.beam(east_face.pos(t,.075,level-.275),east_face.pos(t,depth-.31,level+.008),.091,.113,"metal")
    produce(id,canopy,"canopy","shell",source_refs(keys),"photo_estimated","obstacle")

paired_arch_canopy("ENTRY.E_DOUBLE_ARCH_CANOPY",59.25,70.16,1.64,4.52,"ENE23")
paired_arch_canopy("ENTRY.E_SOUTHEAST_PAIRED_CANOPY",16.68,28.02,1.25,4.47,"ESE23")

def grille_lattice(g,fa,t,z,r,depth):
    for j,theta in enumerate((math.pi*.25,math.pi*.75)):
        tangent=np.array([math.cos(theta),math.sin(theta)])
        normal=np.array([-tangent[1],tangent[0]])
        for off in np.arange(-.20,.21,.092):
            if abs(off)>=r:
                continue
            half=math.sqrt(r*r-off*off)
            a=np.array([t,z])+off*normal-half*tangent
            b=np.array([t,z])+off*normal+half*tangent
            g.beam(fa.pos(a[0],depth+j*.016,a[1]),fa.pos(b[0],depth+j*.016,b[1]),.036,.027,"metal")

for face,stations,keys in [(east_face,EAST_ROUNDS,"ESE23 ENE23 ARCH"),(north_face,NORTH_ROUNDS,"ENE23")]:
    rosettes=Assembly()
    for t,z in stations:
        # First sleeve returns through the wall; the outward dark rim is a separate mesh ring.
        rosettes.solid(circle_uv(t,z,.281),-.37,.191,"arch_joint",
                       [circle_uv(t,z,.215)],transform=face.face_space)
        rosettes.solid(circle_uv(t,z,.328),.180,.232,"brick",
                       [circle_uv(t,z,.223)],transform=face.face_space)
        grille_lattice(rosettes,face,t,z,.223,.195)
    produce(f"DETAIL.{face.direction}_RECESSED_ROUND_GRILLES",rosettes,"trim","shell",source_refs(keys),"photo_estimated")

paired_vents=Assembly()
for t,z0,z1 in EAST_VERTICALS:
    east_face.box(paired_vents,t-.205,t-.168,-.35,.20,z0,z1,"arch_joint")
    east_face.box(paired_vents,t+.168,t+.205,-.35,.20,z0,z1,"arch_joint")
    for height in (z0,z1-.041):
        east_face.box(paired_vents,t-.192,t+.192,-.31,.204,height,height+.043,"brick")
    for z in np.arange(z0+.065,z1-.052,.089):
        east_face.box(paired_vents,t-.172,t+.172,.108,.16,z,z+.039,"metal")
    for side in (-1,1):
        edge=t+side*.067
        east_face.box(paired_vents,edge-.012,edge+.012,.16,.185,z0+.043,z1-.04,"metal")
    for a,b,z,stop in [
        (t-.49,t+.49,4.37,.29),
        (t-.54,t+.54,4.43,.39),
        (t-.57,t+.57,4.49,.44),
        (t-.53,t+.53,4.56,.38),
    ]:
        east_face.box(paired_vents,a,b,.037,stop,z,z+.063,"trim")
produce("DETAIL.E_PAIRED_ARCH_PIER_VENTS",paired_vents,"trim","shell",source_refs("ESE23"),"photo_estimated")

wide_grilles=Assembly()
for face,t,depth in [(east_face,43.7,.06),(north_face,37.2,.05)]:
    for side in (-1,1):
        station=t+side*3.28
        face.box(wide_grilles,station-.22,station+.22,-.015,.046,1.40,4.86,"trim")
        face.box(wide_grilles,station-.153,station+.153,.048,.065,1.55,4.71,"dark")
        for top in np.arange(1.60,4.7,.088):
            face.box(wide_grilles,station-.149,station+.149,.067,.078,top,top+.037,"stone")
produce("DETAIL.ENTRY_FLANK_GRILLES",wide_grilles,"trim","shell",source_refs("ARCH ESE23 ENE23"),"photo_estimated")

west_joint=Assembly()
for label, interval, z in [("south",(9.4,16.9),LEVELS[2]),("north",(35.0,47.3),LEVELS[3])]:
    v0,v1=interval
    west_joint.box((-.74,v0,z-.21),(.10,v1,z-.046),"stone")
    west_joint.box((-.42,v0,z-.33),(-.06,v0+.33,z-.20),"trim")
    west_joint.box((-.42,v1-.33,z-.33),(-.06,v1,z-.20),"trim")
produce("WEST.408_RECEIVING_JOINTS",west_joint,"connection","joints",source_refs("VERIFY23 PLAN22 YARD"),"inferred",
        interface_scope="408-1 wall finish and short receiving edges")
features["west_interface"]={"scope":"independent visible receiving edge; sister building geometry omitted",
                             "candidate_u_min":-.74,"source_north_3f_court_south_2f":True}

# The building-specific low centre is open to the roof, with two lower
# caps shown separately on the verified plan and the 8.90 m band intact.
roof=Assembly()
roof.solid(OUTER,17.99,18.23,"roof",[COURT])
produce("ROOF.MAIN_DECK",roof,"roof","roof",source_refs("PLAN22 VERIFY23 AIR24 ESRI"),"documented","obstacle")
roof=Assembly()
edge_inner=offset_ring(OUTER,-3.13)
edge_back=offset_ring(OUTER,-3.52)
eave_starts,eave_ends=ledge_end_offsets(.67,1.31)
eave_corners=offset_corners(eave_starts,eave_ends)
roof_rings = [[], [], []]
edge_top, eave_high, eave_low = [], [], []
for i,point in enumerate(PERIMETER):
    j=(i+1)%len(OUTER)
    long_span=EDGE_LENGTHS[i] > 30.
    stations=[(0.,CROWN-.37),(.16,CROWN-.26),(.22,CROWN-.57),(.29,CROWN),
              (.70,CROWN),(.77,CROWN-.61),(.83,CROWN-.25)] if long_span else [(0.,CROWN-.43)]
    if i in (6,9):
        transition=2.60/EDGE_LENGTHS[i]
        ratio=transition if i==6 else 1-transition
        apices, heights=zip(*stations,strict=True)
        stations.append((ratio,np.interp(ratio,[*apices,1.0],[*heights,CROWN-.37])))
        stations.sort()
    for ratio,altitude in stations:
        if ratio==0.:
            outer=eave_corners[i]
            distance=eave_starts[i]
        else:
            if i==6:
                gain=max(0.,1-ratio/transition)
            elif i==9:
                gain=max(0.,1-(1-ratio)/transition)
            else:
                gain=1. if i in PHOTO_EAVE_EDGES else 0.
            distance=.67+.64*gain
            outer=tuple(point+EDGE_DIRS[i]*EDGE_LENGTHS[i]*ratio+NORMALS[i]*distance)
        eave_shift=.25*((distance-.67)/.64)
        roof_rings[0].append(outer)
        edge_top.append(altitude)
        eave_high.append(17.37+eave_shift)
        eave_low.append(17.21+eave_shift)
        for dense,line in zip(roof_rings[1:],[edge_inner,edge_back]):
            a,b=line[i],line[j]
            dense.append(tuple((1-ratio)*a[q]+ratio*b[q] for q in (0,1)))
edge_outer,edge_inner,edge_back=roof_rings
ring_surface(roof,[edge_outer,edge_inner,edge_back,edge_back,edge_inner,edge_outer],
             [eave_high,edge_top,18.32,18.13,[x-.15 for x in edge_top],eave_low],"roof")
produce("ROOF.OUTER_SHALLOW_SLOPES",roof,"roof","roof",source_refs("PLAN22 AIR24 ESE23 ENE23"),"photo_estimated")
brackets=Assembly()
for i,(a,b) in enumerate(zip(OUTER,OUTER[1:]+OUTER[:1])):
    if i in PHOTO_EAVE_EDGES or math.dist(a,b)<3.5:
        continue
    d=(np.asarray(b)-np.asarray(a))/math.dist(a,b)
    perp=np.asarray((-d[1],d[0]))
    for t in np.arange(1.,math.dist(a,b)-.8,3.16):
        point=np.asarray(a)+t*d
        edge=point+perp*.59
        brackets.beam((*point,17.09),(*edge,17.09),.21,.31,"stone")
        brackets.beam((*point,17.32),(*edge,17.33),.18,.27,"trim")
        p0=point+perp*.03
        brackets.beam((*p0,16.93),(*p0,17.16),.204,.20,"stone")
produce("ROOF.VISIBLE_SHORT_BRACKETS",brackets,"trim","roof",source_refs("ESE23 ENE23 AIR24"),"photo_estimated")
roof_houses=Assembly()
for a,b,h in [((6,64),(11.2,70),1.17),((11,16),(21,21.8),.83),((57,8.5),(64,16.1),1.11),
             ((54,65.8),(60.8,73.9),1.25),((48,48),(51.7,59.8),.93),((17.6,68.1),(25.2,72.8),.86),
             ((29,77),(37,82),.77),((29,7.2),(38,11),.91)]:
    roof_houses.box((*a,18.23),(*b,18.23+h),"trim")
    roof_houses.box((a[0]-.16,a[1]-.16,18.23+h),(b[0]+.16,b[1]+.16,18.38+h),"stone")
produce("ROOF.SERVICE_ENCLOSURES",roof_houses,"roof","roof",source_refs("AIR24 ESRI GOOGLE"),"photo_estimated")

low=Assembly()
low.solid(COURT,LOW2-.28,LOW2,"roof",[LOW_NORTH,LOW_SOUTH])
low.solid(LOW_NORTH,LOW1-.26,LOW1-.05,"trim")
low.solid(LOW_SOUTH,LOW1-.20,LOW1,"trim")
produce("COURT.TWO_LOW_CAPS_AND_2F_RING",low,"roof","roof",source_refs("PLAN22 VERIFY23 AIR24"),"documented")
court_edge=Assembly()
simple_court=rect(23.76,27.86,47.12,60.26)[::-1]
r0=offset_ring(simple_court,.68)
r1=offset_ring(simple_court,2.43)
r2=offset_ring(simple_court,3.55)
ring_surface(court_edge,[r0,r1,r2,r2,r1,r0],[17.76,19.20,18.25,18.10,19.07,17.62],"roof")
produce("COURT.INNER_SLOPE_BAND",court_edge,"roof","roof",source_refs("AIR24 ESRI GOOGLE VERIFY23"),"photo_estimated")

for k,(direction,fixed,a,b) in enumerate([("E",23.85,28.02,60.4),("W",47.2,28.02,60.38),
                                             ("S",60.38,23.86,47.22),("N",28.02,23.86,47.22)]):
    ff=Face(f"COURT.{k}",direction,fixed,a,b,"VERIFY23 AIR24 ESRI",group="roof",base=LOW2+.01,top=18.18)
    openings=[]
    for t in list(np.arange(a+2.1,b-1.3,3.9)):
        openings.extend([Opening(t,2.55,9.44,12.2),Opening(t,2.62,13.76,16.76)])
    ff.draw(openings)


# Floor solids carry the same cuts as the stair and the lowered central space.
for level,z in LEVELS.items():
    g=Assembly()
    holes=[rect(*s) for s in STAIR_WELLS.values()] if level>1 else []
    if level==2:
        holes.extend([LOW_SOUTH,LOW_NORTH])
    if level>2:
        holes.append(COURT)
    g.solid(OUTER,z-.285,z,"floor",holes)
    obj=produce(f"FLOOR.L{level}",g,"floor",f"L{level}",source_refs("VERIFY23 PLAN22"),"inferred","support",level)
    if level in (1,4):
        sample(obj["component_id"],obj,0,g.vertices[0])

@dataclass
class Room:
    id: str
    label: str
    level: int
    use: str
    bounds: tuple
    door: str
    state: str = "inferred"
    door_center: float | None = None
    door_width: float = 1.23

    def record(self, fixtures):
        rooms.append({"id":self.id,"level":f"L{self.level}","name":self.label,
                      "state":self.state,"use":self.use,"fixture_ids":list(fixtures),
                      "display_bounds_uv":list(self.bounds)})

def interior_face(side, a,b, fixed,z0,z1,g,door=None):
    def transform(t,o,z):
        if side in ("E","W"):
            return (fixed+o,t,z)
        return (t,fixed+o,z)
    thick=.095
    if door is None:
        g.box((a,-thick,z0),(b,thick,z1),"plaster",transform)
        return
    center,width = door
    t0=center-width/2
    t1=center+width/2
    g.box((a,-thick,z0),(t0,thick,z1),"plaster",transform)
    g.box((t1,-thick,z0),(b,thick,z1),"plaster",transform)
    g.box((t0,-thick,z0+2.38),(t1,thick,z1),"plaster",transform)
    for tail in (t0,t1):
        g.box((tail-.055,-.126,z0+.003),(tail+.055,.126,z0+2.40),"trim",transform)
    g.box((t0-.058,-.127,z0+2.325),(t1+.058,.127,z0+2.418),"trim",transform)
    open_sign = -1 if side in ("E","N") else 1
    g.box((t0+.026,.10*open_sign,z0+.042),(t0+.075,.99*open_sign,z0+2.27),"furn",transform)
    g.box((t0+.022,.87*open_sign,z0+.97),(t0+.12,.94*open_sign,z0+1.04),"metal",transform)

def hall_back_wall(g, x0, x1, v, z, top):
    def pos(u,h,d):
        return (u,v+d,h)
    door_stations=[31.65,40.62]
    openings=[rect(u-.89,z+.022,u+.89,z+2.39) for u in door_stations]
    openings.extend([rect(34.02,z+2.73,35.98,z+4.04),rect(36.16,z+2.73,38.20,z+4.04)])
    g.solid(rect(x0,z,x1,top),-.103,.103,"plaster",openings,pos)
    g.box((28.0,v+.110,z+4.50),(44.1,v+.18,z+5.02),"trim")
    for u in door_stations:
        for a in (u-.89,u+.89):
            g.box((a-.061,v-.15,z+.005),(a+.061,v+.156,z+2.40),"stone")
        g.box((u-.95,v-.15,z+2.335),(u+.95,v+.156,z+2.42),"stone")
        for side in (-1,1):
            a=u+side*.82
            g.box((a-.042,v-.84,z+.05),(a+.042,v+.025,z+2.29),"furn")
            g.box((a-.045,v-.74,z+1.08),(a+.052,v-.66,z+1.135),"metal")
    for a,b in [(34.02,35.98),(36.16,38.20)]:
        g.box((a+.02,v+.02,z+2.75),(b-.02,v+.105,z+4.02),"glass")
        for t in (a,(a+b)/2,b):
            g.box((t-.031,v-.044,z+2.72),(t+.031,v+.155,z+4.055),"metal")
        for h in (z+2.735,z+4.032):
            g.box((a-.02,v-.044,h-.042),(b+.02,v+.158,h+.042),"metal")

def room_shell(room, zheight=3.4, use_hall_back_wall=False):
    x0,y0,x1,y1=room.bounds
    z=LEVELS[room.level]
    g=Assembly()
    stations = {
        "N":(x0,x1,y1), "S":(x0,x1,y0),
        "E":(y0,y1,x1), "W":(y0,y1,x0),
    }
    for d,(a,b,fixed) in stations.items():
        center=room.door_center if room.door_center is not None else (a+b)/2
        if d=="S" and use_hall_back_wall:
            hall_back_wall(g,a,b,fixed,z,z+zheight)
        else:
            interior_face(d,a,b,fixed,z,z+zheight,g,(center,room.door_width) if d==room.door else None)
    group=room.door
    if group in ("N","S"):
        da,db,y=stations[group]
        t=room.door_center if room.door_center is not None else (da+db)/2
        local=[(t,y+.63,z),(t,y,z),(t,y-.52,z)]
    else:
        da,db,x=stations[group]
        t=room.door_center if room.door_center is not None else (da+db)/2
        local=[(x+.58,t,z),(x,t,z),(x-.58,t,z)]
    produce(f"PART.{room.id}",g,"wall",f"L{room.level}",source_refs("FOYER CAPACITY VERIFY23"),"inferred","obstacle",room.level)
    add_route(f"door_{room.id}",room.level,local,.17)

def chair(g,u,v,z,angle=0.,fixed=False):
    cs=math.cos(angle)
    sn=math.sin(angle)
    def pos(x,y,h):
        return (u+cs*x-sn*y,v+sn*x+cs*y,z+h)
    g.box((-.219,-.202,.426),(.219,.218,.493),"soft",pos)
    g.box((-.224,-.241,.50),(.224,-.169,.91),"furn",pos)
    g.box((-.195,-.253,.537),(.195,-.222,.864),"soft",pos)
    if fixed:
        for x in (-.213,.213):
            g.box((x-.017,-.14,0),(x+.017,.151,.441),"metal",pos)
            g.box((x-.023,-.145,.596),(x+.025,.146,.65),"metal",pos)
    else:
        for x in (-.158,.158):
            for y in (-.147,.154):
                g.box((x-.019,y-.019,.0),(x+.019,y+.019,.43),"metal",pos)

def stool(g,u,v,z):
    g.cylinder(u,v,z+.48,.18,.07,"soft",12)
    g.cylinder(u,v,z+.09,.044,.39,"metal",8)
    g.beam((u-.21,v,z+.035),(u+.21,v,z+.035),.042,.044,"metal")
    g.beam((u,v-.21,z+.035),(u,v+.21,z+.035),.039,.044,"metal")

def table(g,u,v,z,w,d,h=.75):
    g.box((u-w/2,v-d/2,z+h-.052),(u+w/2,v+d/2,z+h),"furn")
    for x in (u-w*.5+.09,u+w*.5-.09):
        for y in (v-d*.5+.085,v+d*.5-.085):
            g.box((x-.035,y-.035,z),(x+.035,y+.035,z+h-.052),"metal")

def casework(g,u,v,z,w,d,h=1.10,display=False):
    g.box((u-w/2,v-d/2,z+.03),(u+w/2,v+d/2,z+h),"furn")
    g.box((u-w/2+.05,v-d/2+.04,z),(u+w/2-.05,v+d/2-.04,z+.032),"trim")
    g.box((u-w/2-.015,v-d/2-.02,z+h),(u+w/2+.015,v+d/2+.02,z+h+.039),"stone")
    for x in np.arange(u-w/2+.24,u+w/2-.13,.53):
        g.box((x-.067,v-d/2-.022,z+h-.18),(x+.067,v-d/2-.001,z+h-.144),"metal")
    if display:
        for x in (u-w/2+.012,u+w/2-.012):
            g.box((x-.013,v-d/2,z+h+.041),(x+.013,v+d/2,z+h+.55),"glass")
        for y in (v-d/2,v+d/2):
            g.box((u-w/2+.025,y-.01,z+h+.041),(u+w/2-.025,y+.01,z+h+.55),"glass")
        g.box((u-w/2,v-d/2,z+h+.55),(u+w/2,v+d/2,z+h+.569),"metal")
        for k in (-1,0,1):
            g.box((u+k*w/3-.12,v-.11,z+h+.045),(u+k*w/3+.12,v+.10,z+h+.11),"metal")
            g.cylinder(u+k*w/3,v,z+h+.11,.062+.013*k,.13+.06*(k+1),"white",10)

def wash(g,u,v,z):
    g.box((u-.36,v-.28,z+.72),(u+.36,v+.28,z+.81),"stone")
    g.box((u-.27,v-.212,z+.805),(u+.27,v+.211,z+.84),"metal")
    g.box((u-.20,v-.16,z+.835),(u+.20,v+.16,z+.858),"glass")
    g.cylinder(u,v+.20,z+.81,.035,.22,"metal",8)
    g.beam((u,v+.20,z+1.02),(u,v+.04,z+1.02),.043,.043,"metal")
    g.box((u-.25,v-.22,z+.03),(u+.25,v+.21,z+.72),"furn")

def wall_board(g,u,v,z,w,h=.87):
    g.box((u-w/2,v-.048,z),(u+w/2,v+.041,z+h),"metal")
    g.box((u-w/2+.065,v-.066,z+.054),(u+w/2-.065,v-.050,z+h-.054),"white")

def ceiling_lights(g,x0,y0,x1,y1,z):
    for x in np.linspace(x0+.75,x1-.75,max(2,round((x1-x0)/3.0))):
        g.box((x-.065,y0+.7,z),(x+.065,y1-.7,z+.045),"white")

def furnishing(room):
    x0,y0,x1,y1=room.bounds
    w=x1-x0
    d=y1-y0
    u=(x0+x1)/2
    v=(y0+y1)/2
    z=LEVELS[room.level]
    geom=Assembly()
    hardware=Assembly()
    count=None
    board_y=y0+.144 if room.door=="N" else y1-.144
    if room.use=="meeting":
        table(geom,u,v,z,min(1.28,w*.3),min(4.76,d*.60))
        for y in np.linspace(v-1.99,v+1.99,8):
            chair(geom,u-.98,y,z,-math.pi/2)
            chair(geom,u+.98,y,z,math.pi/2)
        for x in (u-.32,u+.32):
            chair(geom,x,v-2.73,z)
            chair(geom,x,v+2.73,z,math.pi)
        casework(geom,x0+.77,y1-.65,z,1.0,.43)
        wall_board(hardware,u,board_y,z+1.19,min(2.62,w-.8),1.13)
        count=20
    elif room.use in {"teaching","seminar","office"}:
        rows= min(4,max(2,int(d/2.1)))
        columns=min(4,max(2,int(w/2.55)))
        for xc in np.linspace(x0+1.23,x1-1.23,columns):
            for yc in np.linspace(y0+1.57,y1-2.5,rows):
                table(geom,xc,yc,z,1.32,.72,.83 if room.use=="teaching" else .75)
                if room.use=="teaching":
                    for dx in (-.31,.31):
                        stool(geom,xc+dx,yc-.55,z)
                else:
                    chair(geom,xc,yc-.63,z)
        table(geom,u,y1-.62,z,1.24,.51,.79)
        casework(geom,x0+.85,y1-.58,z,1.15,.47)
        wall_board(hardware,u,board_y,z+1.18,min(2.50,w-.70))
        if room.use=="teaching":
            wash(hardware,x1-.61,y1-.66,z)
    elif room.use=="gallery":
        casework(geom,u-1.32,v-1.08,z,1.85,.58,display=True)
        casework(geom,u+1.49,v-1.08,z,1.50,.59,display=True)
        casework(geom,u,v+2.23,z,2.68,.56,display=True)
        wall_board(hardware,u,y1-.13,z+1.10,min(3.23,w-.80),1.45)
        for xx in (u-2.12,u-.72,u+.68,u+2.08):
            hardware.box((xx-.59,y1-.30,z),(xx+.59,y1-.265,z+2.70),"trim")
    elif room.use=="restroom":
        for k in range(3):
            cx=x0+.75+k*min(1.10,(w-1.0)/3)
            v_b=y1-.64
            geom.box((cx-.34,v_b-.17,z),(cx+.34,v_b+.47,z+.91),"trim")
            geom.cylinder(cx,v_b-.34,z+.16,.26,.27,"stone",12)
            hardware.box((cx-.41,v_b-.72,z),(cx-.37,v_b+.49,z+1.93),"trim")
        for k in range(2):
            wash(hardware,x1-.58,y0+1.20+k*.84,z)
    elif room.use=="storage":
        for cy in np.linspace(y0+1.2,y1-1.15,min(5,max(2,round(d/1.8)))):
            casework(geom,x0+.69 if room.door=="E" else x1-.67,cy,z,.64,1.04,1.62)
        table(geom,x0+1.10,y1-.82,z,1.05,.57)
        geom.box((x0+.4,y0+.55,z),(x0+.76,y0+.94,z+.69),"trim")
    else:
        for x in np.linspace(x0+1.27,x1-1.27,max(2,min(4,int(w/2.2)))):
            chair(geom,x,y1-1.02,z,math.pi)
        table(geom,u,v+.35,z,min(1.8,w*.46),.72)
        casework(geom,x0+.72,y0+.66,z,.83,.52)
        wall_board(hardware,u,board_y,z+1.25,min(2.12,w*.64))
    ceiling_lights(hardware,x0,y0,x1,y1,z+3.09)
    fixtures=[]
    for suffix,fixture,role in [("FURN",geom,"furniture"),("EQUIP",hardware,"equipment")]:
        fid=f"{room.id}.{suffix}"
        extras={"seat_count":count} if suffix=="FURN" and count else {}
        produce(fid,fixture,role,f"L{room.level}",source_refs("CAPACITY INTERIOR23 CULTURE"),"inferred","obstacle",room.level,room.id,**extras)
        fixtures.append(fid)
    room.record(fixtures)

room_list=[
    Room("L1.GALLERY","院史与文化展示",1,"gallery",(53,51.8,67.4,64.1),"W","documented"),
    Room("L1.E_TUTOR","首层教学接待",1,"seminar",(47.7,8.4,64.8,23.3),"N"),
    Room("L1.E_WAIT","报告厅南侧等候室",1,"waiting",(54.2,26.2,65.8,33.1),"N"),
    Room("L1.W_TEAM","公共讨论室",1,"seminar",(3.3,29.2,19.2,43.1),"E"),
    Room("L1.W_WAIT","校内接待等候室",1,"waiting",(4.3,45.2,18.6,59.5),"E"),
    Room("L1.STORAGE","首层储藏",1,"storage",(14.1,10.6,23.8,19.1),"E"),
    Room("L1.WC","首层卫生间",1,"restroom",(15.8,20.0,23.8,26.1),"E"),
    Room("L1.N_PREP","北侧教学支持",1,"office",(5.3,67.2,24.5,84.2),"E"),
    Room("L1.NE_MEET","北厅接待室",1,"waiting",(56.8,74.5,64.4,85.5),"W"),
    Room("L2.203","203 小会议室（20席）",2,"meeting",(56.2,73.1,65.5,84.4),"S","documented"),
    Room("L2.N_SEM","北翼教学讨论",2,"seminar",(16.3,70.0,39.8,84.9),"S"),
    Room("L2.NW_OFF","西北工作室",2,"office",(4.3,65.5,14.2,84.7),"E"),
    Room("L2.E_PRACTICE","东翼观察教学",2,"teaching",(51.9,38.1,66.3,63.7),"W"),
    Room("L2.ES_DISCUSSION","东南课程讨论",2,"seminar",(51.7,27.8,65.2,36.5),"W"),
    Room("L2.S_CLASS","南翼研讨空间",2,"seminar",(27.5,5.4,63.9,23.5),"N"),
    Room("L2.W_PREP","西翼资料准备",2,"storage",(4.4,31.9,18.8,47.1),"E"),
    Room("L2.W_OFF","西翼教学办公",2,"office",(5.2,49.2,19.4,62.0),"E"),
    Room("L2.WC","南翼卫生间",2,"restroom",(15.1,10.0,24.8,22.2),"E"),
    Room("L3.301","301 小会议室（20席）",3,"meeting",(29.8,72.2,44.3,84.6),"S","documented"),
    Room("L3.N_CLASS","北向开放讨论教室",3,"seminar",(4.5,69.1,24.7,84.5),"S"),
    Room("L3.NE_WORK","东北教学工作室",3,"office",(56.4,71.2,65.2,83.9),"S"),
    Room("L3.E_HANDS","东向教学实习室",3,"teaching",(52.2,39.7,65.1,62.7),"W"),
    Room("L3.ES_PREP","东南教学准备",3,"storage",(52.5,28.3,65.2,37.8),"W"),
    Room("L3.S_STUDIO","南向教学工作室",3,"teaching",(24.3,6.5,46.8,22.7),"N"),
    Room("L3.SE_SEM","东南公共研讨室",3,"seminar",(49.5,7.8,64.3,22.7),"N"),
    Room("L3.W_STORE","西向教学整理",3,"storage",(4.3,29.5,19.2,42.4),"E"),
    Room("L3.W_OTHER","西向教学备课",3,"office",(4.4,44.7,19.2,60.4),"E"),
    Room("L3.WC","西南卫生间",3,"restroom",(14,12.0,22.2,22.0),"N"),
]
for id,label,bounds,door in [
    ("A","本科教学室 A",(4.4,72,12.5,85.3),"S"),("B","本科教学室 B",(13.3,72.7,21.9,85.3),"S"),
    ("C","本科教学室 C",(22.8,72.7,31.1,85.3),"S"),("D","本科教学室 D",(32.0,72.7,42.6,85.3),"S"),
    ("E","本科教学室 E",(55.6,72.2,65.3,85.3),"S"),("F","本科教学室 F",(52.1,49.7,65.1,63.6),"W"),
    ("G","本科教学室 G",(52.6,30.5,65.4,46.0),"W"),("H","本科教学室 H",(4.4,39,18.6,58.0),"E"),
    ("I","本科教学室 I",(14.0,6.3,26.8,23.1),"N"),("J","本科教学室 J",(28.1,6.3,40.5,23.1),"N"),
]:
    room_list.append(Room(f"L4.LAB_{id}",label,4,"teaching",bounds,door,"documented"))
for i,(x0,x1) in zip(("425","427","429"),[(42.0,48.5),(49.2,56.15),(56.9,65.3)],strict=True):
    room_list.append(Room(f"L4.{i}",f"{i} 小会议室（20席）",4,"meeting",(x0,9.1,x1,21.5),"N","documented"))
room_list.extend([
    Room("L4.W_PREP","四层教学准备与储藏",4,"storage",(3.6,26.3,18.5,36.4),"E"),
    Room("L4.WC","四层西北卫生间",4,"restroom",(4.5,61.5,14.3,68.4),"E"),
])
for room in room_list:
    room_shell(room)
    furnishing(room)

for side,id,rectset in [("E","L1.E_LOBBY",(56.0,35.1,64.0,38.9)),("N","L1.N_LOBBY",(30.5,72.5,45.3,85.7))]:
    lo,bo,hi,to=rectset
    lobby=Room(id,"东侧报告厅门厅" if side=="E" else "北侧主厅",1,"lobby",rectset,"N","documented")
    g=Assembly()
    ex=Assembly()
    if side=="E":
        casework(g,61.0,36.2,0,3.4,.74)
        for y in (36.5,52.0):
            for x in (64.8,67.35):
                chair(g,x,y,0,math.pi/2)
        for y in (35.5,50.9):
            ex.box((62.,y-.34,0),(63.1,y+.34,.073),"metal")
            ex.box((62.49,y-.039,.04),(62.61,y+.038,1.86),"trim")
            ex.box((62.,y-.034,.78),(63.1,y+.035,1.89),"white")
        # Elevator landing and the entrance axis remain visually open.
        ex.box((47.55,35.78,0),(50.86,38.45,3.0),"trim")
        ex.box((47.63,38.465,0),(50.77,38.52,2.36),"metal")
        ex.box((49.12,38.522,.10),(49.18,38.55,2.27),"dark")
    else:
        casework(g,42.48,81.42,0,2.53,.68,.67)
        for x in (31.4,33.0,40.6,42.08):
            chair(g,x,84.72,0,math.pi)
        wall_board(ex,41.75,85.5,1.27,2.16,1.07)
        for x in (29.55,44.8):
            ex.box((x-.18,78.75,0),(x+.18,79.11,3.21),"stone")
    ceiling_lights(ex,lo,bo,hi,to,3.19)
    fid = f"{id}.FURN"
    eid = f"{id}.EQUIP"
    produce(fid,g,"furniture","L1",source_refs("FOYER RECEPTION"),"inferred","obstacle",1,id)
    produce(eid,ex,"equipment","L1",source_refs("FOYER INTERIOR23"),"inferred","obstacle",1,id)
    lobby.record([fid,eid])

hall=Room("L1.124","124 国际会议厅（298席）",1,"assembly",(27.3,28.65,44.85,51.21),"E","documented",43.7,1.88)
room_shell(hall,6.34,use_hall_back_wall=True)
# Acoustic faces are segmented and spaced around exits and the stage.
stage=Assembly()
stage.box((29.31,45.9,0),(42.76,50.49,.63),"furn")
stage.box((29.19,45.78,.56),(42.89,46.11,.66),"trim")
for i in range(4):
    stage.box((42.90,45.90-.285*(4-i),0),(43.96,45.90-.285*(3-i),.165*(i+1)),"furn")
    stage.box((28.08,45.90-.285*(4-i),0),(29.22,45.90-.285*(3-i),.165*(i+1)),"furn")
produce("L1.124.STAGE",stage,"stage","L1",source_refs("HALL23 HALL26 CAPACITY"),"photo_estimated","support",1,hall.id)
rig=Assembly()
rig.box((30.88,50.48,2.11),(41.12,50.58,5.03),"dark")
rig.box((31.05,50.39,2.29),(40.94,50.49,4.83),"white")
for x in (29.71,42.55):
    for y in (35.,39.5,44.31):
        rig.box((x-.16,y-.24,3.89),(x+.16,y+.24,4.47),"dark")
for y in (33.1,36.05,39.,41.96,44.97):
    rig.box((28.02,y-.055,5.77),(44.1,y+.055,5.83),"white")
    rig.box((28.34,y-.083,5.82),(43.92,y+.093,6.08),"trim")
for x in np.linspace(29.3,42.67,12):
    rig.beam((x,44.35,5.54),(x,44.35,5.91),.034,.039,"metal")
    rig.box((x-.135,44.18,5.35),(x+.135,44.51,5.56),"dark")
for x in (27.45,44.70):
    for y0,y1 in [(29.07,32.85),(33.03,37.60),(37.73,41.70),(45.01,47.70),(47.86,50.90)]:
        rig.box((x-.042,y0,.80),(x+.042,y1,5.18),"furn")
        for y in np.arange(y0+.15,y1-.13,.21):
            rig.box((x-.048,y-.02,3.22),(x+.048,y+.019,3.28),"dark")
rig.box((29.89,48.26,.639),(30.45,48.71,1.58),"trim")
for x in (31,33,36,39,41):
    rig.box((x-.23,46.05,.64),(x+.23,46.35,.99),"dark")
for x in (30.8,35.2,39.6,42.0):
    table(rig,x,44.36,0,2.0,.48,.72)
produce("L1.124.AV_AND_ACOUSTICS",rig,"equipment","L1",source_refs("HALL23 HALL26 CAPACITY"),"photo_estimated","obstacle",1,hall.id)
hall_fixtures=["L1.124.STAGE","L1.124.AV_AND_ACOUSTICS"]
tier=Assembly()
seat_count=0
for k in range(13):
    y=31.32+.918*k
    step=(12-k)*.055
    if step > 0:
        tier.box((27.53,y-.455,0),(44.50,y+.463,step),"floor")
    chairs=Assembly()
    for start,count in [(29.27,7),(34.18,9),(40.10,6 if k==0 else 7)]:
        for q in range(count):
            chair(chairs,start+.515*q,y,step,0.,fixed=True)
        seat_count+=count
    fid=f"L1.124.SEATS_{k+1:02d}"
    produce(fid,chairs,"furniture","L1",source_refs("CAPACITY HALL23 HALL26"),"inferred","obstacle",1,hall.id,seat_count=22 if k==0 else 23)
    hall_fixtures.append(fid)
assert seat_count==298
produce("L1.124.SEATING_TIERS",tier,"floor","L1",source_refs("HALL23 HALL26"),"inferred","support",1)
hall.record(hall_fixtures)
features["hall_124"]={"documented_seats":298,"editable_seats":seat_count,"banks_per_row":3,
                      "seating_rows":13,"modeled_position_state":"inferred"}

def stair_tower(id, key, a):
    x0,y0,x1,y1=a
    xleft=x0+1.18
    xright=x1-1.18
    step_run=.313
    middley=y0+14*step_run
    target_y=y0-.46
    floor_plans={}
    count=14
    for level in (1,2,3,4):
        shaft=Room(f"L{level}.{id}",f"{id} 楼梯间",level,"stairwell",(x0-.45,y0-2.,x1+.45,y1+.36),"S",
                   door_center=(x0+x1)/2,door_width=1.67)
        room_shell(shaft)
        shaft.record([])
    for level in (1,2,3):
        a_z,b_z=LEVELS[level],LEVELS[level+1]
        half=(b_z-a_z)*.5
        rise=half/count
        g=Assembly()
        g.box((x0-.06,middley-.005,a_z+half-.21),(x1+.06,y1+.028,a_z+half),"floor")
        flight=[]
        for j in range(count):
            low=y0+j*step_run
            high=y0+(j+1)*step_run
            z1=a_z+(j+1)*rise
            z2=a_z+half+(j+1)*rise
            g.box((xleft-.90,low,z1-.22),(xleft+.90,high+.002,z1),"stone")
            g.box((xright-.90,middley-(j+1)*step_run,z2-.22),(xright+.90,middley-j*step_run+.002,z2),"stone")
            flight.append((xleft,(low+high)/2,z1))
        flight.extend([(xleft,middley+.64,a_z+half),(xright,middley+.64,a_z+half)])
        flight.extend((xright,middley-(j+.5)*step_run,a_z+half+(j+1)*rise) for j in range(count))
        flight.extend([(xright,target_y,b_z),((xleft+xright)/2,target_y,b_z)])
        rails=Assembly()
        for x,delta in [(xleft-.91,1),(xleft+.91,1),(xright-.91,-1),(xright+.91,-1)]:
            afirst,bend=(a_z,a_z+half) if delta>0 else (b_z,a_z+half)
            for j in [1,5,9,13]:
                z_at=afirst+(bend-afirst)*j/count
                y_at=y0+j*step_run
                rails.beam((x,y_at,z_at+.01),(x,y_at,z_at+.93),.052,.052,"metal")
            rails.beam((x,y0,afirst+.94),(x,middley+.14,bend+.94),.065,.067,"metal")
        rails.beam((xleft-.92,middley+.12,a_z+half+.94),(xleft-.92,y1,a_z+half+.94),.065,.065,"metal")
        rails.beam((xright+.92,middley+.12,a_z+half+.94),(xright+.92,y1,a_z+half+.94),.065,.065,"metal")
        rails.beam((xleft-.92,y1,a_z+half+.94),(xright+.92,y1,a_z+half+.94),.065,.065,"metal")
        for x in (xleft-.92,xright+.92):
            rails.beam((x,y1-.04,a_z+half),(x,y1-.04,a_z+half+.92),.054,.054,"metal")
        underside=Assembly()
        for x,z0,z1 in [(xleft,a_z,a_z+half),(xright,b_z,a_z+half)]:
            underside.solid([(y0,z0-.275),(middley,z1-.275),(middley,z1-.19),(y0,z0-.19)],
                            x-.86,x+.86,"trim",transform=lambda y,z,u:(u,y,z))
        group=f"L{level+1}"
        data = source_refs("PLAN22 VERIFY23")
        produce(f"STAIR.{key}.L{level}_L{level+1}.TREADS",g,"stair",group,data,"inferred","support",level+1)
        produce(f"STAIR.{key}.L{level}_L{level+1}.RAILS",rails,"railing",group,data,"inferred","obstacle",level+1)
        produce(f"STAIR.{key}.L{level}_L{level+1}.SUPPORT",underside,"stair",group,data,"inferred",None,level+1)
        floor_plans[level+1]=[(xleft,target_y,a_z),*flight]
    return floor_plans

north_stair=stair_tower("北","N",STAIR_WELLS["N"])
sw_stair=stair_tower("西南","SW",STAIR_WELLS["SW"])

# The two approaches meet in the ground-floor corridor before the north stair.
east_hall = [*east_entry, (66,43.7,0),(56,43.7,0),(47.3,43.7,0),(45.1,43.7,0),(43.98,43.7,0),(43.98,44.15,0)]
add_route("outdoor_east_to_124_public_hall",1,east_hall,.22)
for label, u in [("west",31.65),("east",40.62)]:
    add_route(f"east_lobby_to_124_rear_{label}",1,
              [*east_entry,(53.0,43.7,0),(51.35,43.7,0),(51.35,27.4,0),
               (u,27.4,0),(u,28.68,0),(u,29.57,0)],.20)
entry_to_stair=[*north_entry,(37.2,83,0),(37.2,73.3,0),(37.2,69.25,0),(50.0,69.25,0),
                (50.0,73.2,0),(50.0,75.56,0),(50.0,76.09,0)]
add_route("outdoor_north_to_ground_stair",1,entry_to_stair,.22)
east_to_stair=[*east_entry,(65.0,43.7,0),(57.0,43.7,0),(48.65,43.7,0),(48.65,62.8,0),
               (48.65,69.25,0),(50.0,69.25,0),(50.0,73.48,0),(50.0,76.09,0)]
add_route("outdoor_east_to_ground_stair",1,east_to_stair,.22)
for level in (2,3,4):
    combined=list(entry_to_stair)
    for next_level in range(2,level+1):
        combined.extend(north_stair[next_level])
    z=LEVELS[level]
    combined.extend([(50.,73.20,z),(50.,69.25,z),(48.90,67.75,z),(32.,67.75,z),
                     (22.15,67.75,z),(22.15,52.,z),(22.15,34.0,z),(22.15,26.6,z),
                     (37.70,26.6,z),(48.7,26.6,z),(48.7,42.7,z),(48.7,59.0,z)])
    add_route(f"outdoor_north_to_L{level}_loop",level,combined,.20)
for level,jump in sw_stair.items():
    add_route(f"west_secondary_stair_to_L{level}",level,jump,.19)


def camera(name, pos, target, scale=None, lens=29, top_align=False):
    data=bpy.data.cameras.new(name)
    obj=bpy.data.objects.new(name,data)
    diagnostics.objects.link(obj)
    obj.location=world(pos)
    obj.rotation_euler=(Vector(world(target))-obj.location).to_track_quat("-Z","Y").to_euler()
    if top_align:
        obj.rotation_euler=(0,0,math.atan2(BASIS[1,0],BASIS[0,0]))
    if scale:
        data.type="ORTHO"
        data.ortho_scale=scale
    data.lens=lens
    data.clip_end=480
    data.clip_start=.06
    return obj

external_cameras=[
    ("south",(36,-110,12.4),(36,42,10.5),105),
    ("east",(181,44,12.6),(36,44,10.4),116),
    ("north",(36,201,13.5),(36,44,9.7),107),
    ("west",(-106,44,12.1),(36,44,9.8),114),
    ("exterior",(136,-107,90),(35,45,7.5),143),
    ("wall_site",(104,6,19),(69,21,1.0),55),
    ("section",(55,-115,39),(35,55,7.9),111),
    ("interior",(110,-43,112),(36,43,4.2),123),
    ("roof",(35.0,44,131),(35,44,0),146),
    ("near_NE",(90.0,104.2,2.45),(59.2,72.8,9.1),None),
    ("near_SE",(94,-6.0,2.40),(61.5,25.0,9.2),None),
    ("near_NE_eave",(86.0,96.7,13.1),(67.8,80.4,15.48),None),
    ("near_E_paired_arches",(86.9,13.5,4.76),(70.75,22.55,5.42),None),
    ("site_south",(51,-30,7.8),(32,1.5,0.25),77),
    ("site_west",(-27,33,11.0),(0,42,.5),101),
    ("site_north",(37,111,8.0),(37,87,1.1),39),
    ("site_east",(90,46,7.2),(74.5,45.0,.9),34),
    ("east_entry",(91,45,5.15),(73,43.7,4.72),25),
    ("north_entry",(41,111,3.81),(37.3,89.8,4.23),24),
    ("west_joint",(-25,43,14),(1,34,5.7),25),
    ("hall_124",(38.45,29.64,2.33),(35.7,47.4,2.81),None),
    ("hall_stage",(37.5,49.31,2.03),(35.24,37.7,1.11),None),
    ("teaching_L4",(56.15,52.5,14.82),(60.3,61.75,14.48),None),
]
for key,pos,target,scale in external_cameras:
    camera(key,pos,target,scale,24 if key.startswith(("hall","teaching","near")) else 29,
           top_align=key=="roof")
for level,z in LEVELS.items():
    camera(f"floor_L{level}",(35.0,44.3,118),(35,44.3,0),139,top_align=True)
scene.camera=bpy.data.objects["exterior"]
scene.render.engine="BLENDER_WORKBENCH"
scene.render.resolution_x=1370
scene.render.resolution_y=990
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGB"
scene.render.image_settings.color_depth="8"
scene.world=bpy.data.worlds.new("White model backdrop")
scene.world.color=(.86,.86,.86)
shade=scene.display.shading
shade.light="STUDIO"
shade.studio_light="studio.sl"
shade.color_type="MATERIAL"
shade.show_shadows=True
shade.show_cavity=True
shade.cavity_type="BOTH"
shade.curvature_ridge_factor=1.20
shade.curvature_valley_factor=1.20
shade.cavity_ridge_factor=1.10
shade.cavity_valley_factor=1.35
shade.show_specular_highlight=True
shade.background_type="WORLD"
shade.show_object_outline=False
scene.display.render_aa="16"
scene.view_settings.view_transform="Standard"
scene.view_settings.exposure=.24

scene["model_notes"]="408-1 with revised east and north lower bands, eaves, window reveal and brick arches"
scene["detail_revision"]="R002"
scene["freeze_inputs_project_display"]=json.dumps(PLAN["frozen_sha256"],ensure_ascii=False)
evidence_file=HERE/"evidence.json"
evidence=json.loads(evidence_file.read_text(encoding="utf-8-sig"))
evidence["stage"]="saved_preview_for_independent_review"
evidence_file.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

model={
    **{k:CAMPUS[k] for k in ("part_id","entity_id","geometry_revision")},
    "scene":scene.name,"collection":root.name,
    "coordinates":CAMPUS["coordinates"],"display_geometry":PLAN["display_candidate"],"display_detail_revision":"R002",
    "levels":[{"id":f"L{k}","floor_z_m":Z+z,"state":"inferred","source_ids":source_refs("PLAN22 VERIFY23 CAPACITY")} for k,z in LEVELS.items()],
    "rooms":rooms,"control_points":controls,"paths":paths,"site_contacts":contacts,
    "facts_and_checks":features,
}
(HERE/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"model.blend"),compress=True)
print(json.dumps({"components":len(used),"rooms":len(rooms),"route_count":len(paths),"controls":len(controls)},ensure_ascii=False))

