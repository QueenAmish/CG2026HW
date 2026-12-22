"""Resolve the confirmed stair-to-plaza breaks in the signed R13 specimen."""

import json
from itertools import pairwise
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np


HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
sys.path.append(str(V02 / "M3-松园湖白模复核R11" / "道路复核"))
from gym_edges import xy as gym_xy
from street_detail import Supports


PREFIX = "R14/APPROACH/"
REVISION = "SYSU-SC-R14-SOUTH-369-NORTH-359-TOE"
GYM_STAIR = "369-S-public-stair"
SONGTAO_STAIR = "north-fan-steps"
GYM_PLANTER = "369-S-planting-beds"
GYM_START_V = -58.82
GYM_FIRST_TREAD_Z = 9.514375
GYM_RISE = .164375
GYM_GOING = .28
SONGTAO_FIRST_TREAD_Z = 11.875
SONGTAO_Z_AT_SEAM = 11.699


def indexed_meshes(scene):
    return {o.get("component_id", o.name): o for o in scene.objects if o.type == "MESH"}


def surface(objects):
    vertices, faces = [], []
    for obj in objects:
        index = len(vertices)
        m = obj.data
        m.calc_loop_triangles()
        vertices.extend(tuple(obj.matrix_world @ p.co) for p in m.vertices)
        faces.extend(tuple(index + i for i in f.vertices) for f in m.loop_triangles)
    return BVHTree.FromPolygons(vertices, faces, all_triangles=True)


def ray_height(tree, x, y, start=22, sign=-1, distance=22):
    hit = tree.ray_cast((x, y, start), (0, 0, sign), distance)[0]
    return hit.z if hit is not None else None


def low_edge(geometry, choose_max, coordinate_system=None):
    pts = [geometry.matrix_world @ v.co for v in geometry.data.vertices]
    low_z = min(p.z for p in pts)
    segments = []
    for edge in geometry.data.edges:
        a, b = (pts[i] for i in edge.vertices)
        if abs(a.z - low_z) > .0006 or abs(b.z - low_z) > .0006:
            continue
        if coordinate_system:
            a, b = coordinate_system(a.x, a.y), coordinate_system(b.x, b.y)
        if abs(a[0]-b[0]) > .0001:
            segments.append((a[:2], b[:2]))

    def edge_at(x):
        values = [a[1] + (b[1]-a[1])*(x-a[0])/(b[0]-a[0]) for a,b in segments
                  if min(a[0],b[0]) <= x <= max(a[0],b[0])]
        return (max if choose_max else min)(values) if values else None

    return edge_at


class Ground:
    def __init__(self, scene, by):
        self.earth = Supports(scene)
        tiled = [o for k,o in by.items() if k.startswith("R12/ROAD/N01") and not o.hide_render]
        self.paving = surface(tiled)
        self.paving_material = next((s.material for o in tiled for s in o.material_slots
                                     if s.material and s.material.get("surface_kind")=="plaza"),None)

    def geology(self, x, y):
        hit = self.earth.at(x,y)
        if hit is None:
            raise RuntimeError(f"No old plaza surface at ({x:.3f}, {y:.3f})")
        return hit[0]

    def walk(self, x, y):
        z = self.geology(x,y)
        tile = ray_height(self.paving,x,y)
        return z if tile is None else max(z,tile)


def solid(group, label, sections, reference, sources, top_material=None):
    edges = len(sections[0])
    origin = Vector(sections[0][0])
    row = [Vector(p)-origin for p in sections[0]]
    edge_normal = sum((a.cross(b) for a,b in pairwise((*row,row[0]))),Vector((0,0,0)))
    if edge_normal.dot(Vector(sections[1][0])-origin)<0:
        sections = [list(reversed(segment)) for segment in sections]
    polygons = [tuple(reversed(range(edges)))]
    for i in range(len(sections)-1):
        start = i * edges
        for j in range(edges):
            adjacent = (j+1)%edges
            polygons.append((start+j,start+adjacent,start+adjacent+edges,start+j+edges))
    polygons.append(tuple(range((len(sections)-1)*edges,len(sections)*edges)))
    cid = PREFIX + label
    mesh = bpy.data.meshes.new(cid)
    mesh.from_pydata([p for section in sections for p in section], [], polygons)
    mesh.update()
    source_slot = reference.material_slots[0]
    mesh.materials.append(source_slot.material)
    if top_material:
        mesh.materials.append(top_material)
        tone = mesh.attributes.new("r12_road_block_tone","FLOAT","FACE")
        tone.data.foreach_set("value",np.full(len(mesh.polygons),.48,dtype=np.float32))
        for fp in mesh.polygons:
            if fp.normal.z>.57:
                fp.material_index=1
    uv = mesh.uv_layers.new(name="Stone surface in metres",do_init=False)
    coords = []
    for fp in mesh.polygons:
        for loop in fp.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            coords.append((p.x, p.y if abs(fp.normal.z)>.58 else p.z))
    uv.uv.foreach_set("vector",np.asarray(coords,dtype=np.float32).ravel())
    obj = bpy.data.objects.new(cid,mesh)
    group.objects.link(obj)
    obj["component_id"] = cid
    obj["part_id"] = reference["part_id"]
    obj["entity_id"] = reference["entity_id"]
    obj["geometry_revision"] = REVISION
    obj["source_geometry_revision"] = reference["geometry_revision"]
    obj["reference_component"] = reference["component_id"]
    obj["source_ids_json"] = json.dumps(sources)
    obj["evidence_state"] = "inferred"
    obj["role"] = "stair"
    obj["walk_role"] = "support"
    return obj


def gym_treads(group, reference, ground):
    result = []
    for label,a,b in (("WEST",-17.342,-14.238),("CENTER",-11.542,11.542),("EAST",14.238,17.342)):
        xvals = np.linspace(a,b,max(9,int((b-a)/.18)+1))
        terrain_at = lambda u,v: ground.walk(*gym_xy(float(u),float(v)))
        for count in range(1,6):
            outer = GYM_START_V-count*GYM_GOING
            low_z = GYM_FIRST_TREAD_Z-count*GYM_RISE
            rise = max(low_z-terrain_at(u,outer-.057) for u in xvals)
            if rise<.185:
                break
        else:
            raise RuntimeError(f"369 {label} cannot be seated within the 1.40 m apron")
        top=[]
        bottom_stations=[]
        for i in range(count,0,-1):
            front = GYM_START_V-i*GYM_GOING
            rear = GYM_START_V-(i-1)*GYM_GOING if i>1 else GYM_START_V+.022
            z = GYM_FIRST_TREAD_Z-i*GYM_RISE
            top.extend(((front,z),(rear,z)))
            bottom_stations.append((front,z))
        bottom_stations.append(top[-1])
        sections=[]
        for u in xvals:
            bottom = [(v,min(z-.056, ground.geology(*gym_xy(u,v))-.049)) for v,z in bottom_stations]
            sections.append([(*gym_xy(u,v),z) for v,z in (*bottom,*reversed(top))])
        obj = solid(group,"369-S-"+label,sections,reference,["GYM369-SOUTH","R13-PLAZA-STAIR-RAYS"])
        result.append({"component_id":obj["component_id"],"flight":label,"added_treads":count,"span_u_m":[a,b],
                       "new_front_v_m":outer,"old_front_v_m":GYM_START_V,"course_rise_m":GYM_RISE,
                       "new_going_m":GYM_GOING,"predicted_outer_rise_m":rise})
    return result


def gym_planter_feet(group,reference,ground):
    old=surface([reference])
    front,back=-58.827,-47.308
    result=[]
    for label,a,b in (("WEST",-14.221,-11.559),("EAST",11.559,14.221)):
        sections=[]
        for u in np.linspace(a,b,16):
            cap=[]
            foot=[]
            for v in np.linspace(front,back,72):
                x,y=gym_xy(u,v)
                under=ray_height(old,*gym_xy(u,max(v,-58.810)),7.,1,11.)
                if under is None:
                    raise RuntimeError("The preserved diagonal planter has no lower face")
                top=under+.028
                cap.append((x,y,top))
                foot.append((x,y,min(top-.066,ground.geology(x,y)-.046)))
            sections.append([*cap,*reversed(foot)])
        obj=solid(group,"369-PLANTER-"+label,sections,reference,["GYM369-SOUTH","R13-PLANTER-UNDERSIDE"])
        obj["role"]="foundation"
        result.append({"component_id":obj["component_id"],"side":label,"native_u_m":[a,b],
                       "native_v_m":[front,back],"cap_inside_preserved_planter_m":.028})
    return result


def ease(t):
    v=max(0.,min(1.,t))
    return v*v*(3.-2.*v)


def songtao_returns(group, reference, ground):
    edge = low_edge(reference,True)
    output=[]
    # The ten existing treads remain. Only the two high approaches at the fan ends receive a seat.
    for label,(a,b),toe in (("WEST",(382.78,385.14),1.16),("EAST",(419.82,421.22),1.12)):
        rows=[]
        for x in np.linspace(a,b,int((b-a)/.073)+2):
            rim = edge(x)
            old = ground.walk(x,rim+.055)
            taper = ease((b-x)/.46) if label=="WEST" else ease((x-a)/.39)
            raised_edge = .016
            raise_z = max(0., SONGTAO_Z_AT_SEAM-old-raised_edge)*taper
            ys = np.linspace(rim-.023,rim+toe,17)
            tops = [(x,y,ground.walk(x,y)+raise_z*ease((rim+toe-y)/toe)+raised_edge) for y in ys]
            bottom = [(x,y,min(z-.038,ground.geology(x,y)-.037)) for x,y,z in tops]
            rows.append([*tops,*reversed(bottom)])
        obj = solid(group,"359-N-"+label,rows,reference,["SONGTAO-NORTH-2020","R13-PLAZA-STAIR-RAYS"],
                    ground.paving_material)
        obj["role"] = "threshold"
        output.append({"component_id":obj["component_id"],"end":label,"x_interval_m":[a,b],
                       "maximum_extension_y_m":toe,"tread_z_m":SONGTAO_FIRST_TREAD_Z,
                       "approach_target_z_m":SONGTAO_Z_AT_SEAM})
    return output


def apply(scene):
    """Add reversible stone approach joints. Return the native world-space receipt."""
    by = indexed_meshes(scene)
    existing = [k for k in by if k.startswith(PREFIX)]
    if existing:
        return {"already_applied": True, "revision": REVISION, "components": existing}
    bpy.context.view_layer.update()
    ground = Ground(scene,by)
    group = bpy.data.collections.new("R14 · 两馆石阶脚")
    scene.collection.children.link(group)
    try:
        receipts={"revision":REVISION,"evidence_state":"inferred","gym":gym_treads(group,by[GYM_STAIR],ground),
                  "gym_planter_feet":gym_planter_feet(group,by[GYM_PLANTER],ground),
                  "songtao":songtao_returns(group,by[SONGTAO_STAIR],ground),"base_terrain_geometry_touched":False}
    except (RuntimeError,ValueError,KeyError):
        for obj in tuple(group.objects):
            data=obj.data
            bpy.data.objects.remove(obj,do_unlink=True)
            bpy.data.meshes.remove(data)
        bpy.data.collections.remove(group)
        raise
    bpy.context.view_layer.update()
    return receipts
