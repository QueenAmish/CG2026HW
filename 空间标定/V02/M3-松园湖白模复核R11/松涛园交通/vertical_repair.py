"""R11 display corrections to Songtao Garden vertical circulation."""

from collections import Counter, defaultdict
from itertools import pairwise
import json
from math import ceil

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
import numpy as np


PART = "SYSU-SC-DRAFT-PART-000278"
REVISION = "SYSU-SC-R11-359-CIRCULATION-D01"
GUARD = "R11.359.atrium-guard-L2.release-mouth"
GROUND = "R11/SITE/GROUND/359-BASEMENT-CLIP"
RETAINING = "R11.359.basement.perimeter-retaining-liner"
RAIL_END_X = 387.91


def lookup(scene, component):
    return next(obj for obj in scene.objects
                if obj.type == "MESH" and obj.get("component_id") == component)


def archive(source, replacement):
    if "r11_circulation_successor" not in source:
        source["r11_original_render_hidden"] = bool(source.hide_render)
        source["r11_original_layer_hidden"] = bool(source.hide_get())
        source["r11_original_viewport_hidden"] = bool(source.hide_viewport)
    source["r11_circulation_successor"] = replacement["component_id"]
    source.hide_render = True
    source.hide_set(True)


def evidence_tag(obj, source, code, role, evidence):
    obj["component_id"] = code
    obj["source_geometry_revision"] = source.get("geometry_revision","")
    obj["geometry_revision"] = REVISION
    obj["display_option"] = REVISION
    obj["reference_component"] = source["component_id"]
    obj["role"] = role
    obj["source_ids_json"] = json.dumps(evidence, ensure_ascii=False)
    obj["evidence_state"] = "inferred"
    for key in ("part_id","entity_id","level_id","room_id","walk_role"):
        if key in source:
            obj[key] = source[key]


def display_mesh(source, component, label, vertices, faces, slots, smooth=None):
    mesh = bpy.data.meshes.new(component)
    mesh.from_pydata(vertices, [], faces)
    for slot in source.material_slots:
        mesh.materials.append(slot.material)
    mesh.update()
    for i, polygon in enumerate(mesh.polygons):
        polygon.material_index = slots[i]
        if smooth is not None:
            polygon.use_smooth = smooth[i]
    obj = bpy.data.objects.new(label,mesh)
    collection = bpy.data.collections.new(label)
    source.users_collection[0].children.link(collection)
    collection.objects.link(obj)
    return obj


def _islands(mesh):
    neighbors = defaultdict(list)
    for edge in mesh.edges:
        a,b = edge.vertices
        neighbors[a].append(b)
        neighbors[b].append(a)
    owner = {}
    for index in range(len(mesh.vertices)):
        if index in owner:
            continue
        visit = [index]
        owner[index] = index
        while visit:
            next_vertex = visit.pop()
            for neighbor in neighbors[next_vertex]:
                if neighbor not in owner:
                    owner[neighbor] = index
                    visit.append(neighbor)
    result = defaultdict(list)
    for face in mesh.polygons:
        result[owner[face.vertices[0]]].append(face)
    return result.values()


def _release_piece(points, faces):
    """Recognize the two loose components of the measured diagonal rail spur."""
    indices = {i for face in faces for i in face.vertices}
    lo = [min(points[i][j] for i in indices) for j in range(3)]
    hi = [max(points[i][j] for i in indices) for j in range(3)]
    return (386.95 < lo[0] < 387.01 and 389.17 < hi[0] < 389.24
            and 336.60 < lo[1] < 336.71 and 337.64 < hi[1] < 337.74
            and 17.69 < lo[2] < 18.65 and 18.54 < hi[2] < 18.73
            and len(faces) in {6,11})


def _clip_spur(points, faces):
    mesh = bmesh.new()
    indices = sorted({i for face in faces for i in face.vertices})
    idx = {i:mesh.verts.new(points[i]) for i in indices}
    material = faces[0].material_index
    for p in faces:
        face = mesh.faces.new([idx[i] for i in p.vertices])
        face.material_index = p.material_index
        face.smooth = p.use_smooth
    cut = bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts,*mesh.edges,*mesh.faces], dist=.000001,
                                plane_co=(RAIL_END_X,0,0), plane_no=(1,0,0),
                                clear_outer=True)
    rim = [edge for edge in cut["geom_cut"] if isinstance(edge,bmesh.types.BMEdge) and edge.is_boundary]
    caps = bmesh.ops.holes_fill(mesh,edges=rim)["faces"]
    for face in caps:
        face.material_index = material
    bmesh.ops.recalc_face_normals(mesh,faces=list(mesh.faces))
    if len(caps) != 1 or not all(edge.is_manifold for edge in mesh.edges):
        mesh.free()
        raise RuntimeError("The cut landing guard must close with one end cap")
    mesh.verts.index_update()
    vertices = [tuple(v.co) for v in mesh.verts]
    polygons = [([v.index for v in p.verts],p.material_index,p.smooth) for p in mesh.faces]
    mesh.free()
    return vertices, polygons


def release_landing(scene):
    prior = next((o for o in scene.objects if o.get("component_id") == GUARD), None)
    if prior:
        return {"component_id":GUARD,"already_applied":True}
    source = lookup(scene,"atrium-guard-L2")
    if source.get("part_id") != PART:
        raise RuntimeError("The saved L2 guard has a different part identity")
    saved = [source.matrix_world @ v.co for v in source.data.vertices]
    plan = []
    for group in _islands(source.data):
        if _release_piece(saved,group):
            plan.append(group)
    if {len(group) for group in plan} != {6,11} or len(plan) != 2:
        raise RuntimeError("Expected one glass panel and one tube across the L1–L2 west lane")
    removed = {face.index for group in plan for face in group}
    remaining = [face for face in source.data.polygons if face.index not in removed]
    used = sorted({i for face in remaining for i in face.vertices})
    remap = {index:i for i,index in enumerate(used)}
    vertices = [tuple(saved[i]) for i in used]
    polygons = [([remap[i] for i in face.vertices],face.material_index,face.use_smooth) for face in remaining]
    for group in plan:
        points, faces = _clip_spur(saved,group)
        offset = len(vertices)
        vertices.extend(points)
        polygons.extend(([offset+i for i in face],slot,smooth) for face,slot,smooth in faces)
    fixed = display_mesh(source,GUARD,"359 · 扶梯二层西道释放口",vertices,
                         [face for face,_,_ in polygons],[slot for _,slot,_ in polygons],
                         [value for _,_,value in polygons])
    for old_layer in source.data.uv_layers:
        authored = [tuple(old_layer.uv[i].vector) for face in remaining for i in face.loop_indices]
        for face,_,_ in polygons[len(remaining):]:
            authored.extend((vertices[i][0],vertices[i][2]) for i in face)
        layer = fixed.data.uv_layers.new(name=old_layer.name,do_init=False)
        layer.uv.foreach_set("vector",np.asarray(authored,dtype=np.float32).ravel())
    evidence_tag(fixed,source,GUARD,"guardrail",["R10-L2-SAVED-TRAVERSE","SONGTAO-2020-ESCALATOR"])
    fixed["display_replacement_for"] = source["component_id"]
    archive(source,fixed)
    return {
        "component_id":GUARD,"replaces":source["component_id"],
        "shortened_closed_guard_parts":2,"rail_stop_east_x_m":RAIL_END_X,
        "other_original_faces":len(remaining),
    }


def _area(loop):
    return sum(a.x*b.y-a.y*b.x for a,b in zip(loop,loop[1:]+loop[:1]))*.5


def _walls_outline(walls):
    points = [walls.matrix_world @ v.co for v in walls.data.vertices]
    top = max(v.z for v in points)
    incidence = Counter()
    for face in walls.data.polygons:
        if all(abs(points[i].z-top)<.002 for i in face.vertices):
            loop = [tuple(round(c,5) for c in points[i].xy) for i in face.vertices]
            incidence.update(tuple(sorted((a,b))) for a,b in zip(loop,loop[1:]+loop[:1]))
    edges = defaultdict(list)
    for (a,b),count in incidence.items():
        if count == 1:
            edges[a].append(b)
            edges[b].append(a)
    if not edges or any(len(link)!=2 for link in edges.values()):
        raise RuntimeError("Saved basement walls do not give closed plan boundaries")
    remaining, loops = set(edges), []
    while remaining:
        first = min(remaining)
        run = [first]
        remaining.discard(first)
        while True:
            options = [point for point in edges[run[-1]] if point in remaining]
            if not options:
                if first not in edges[run[-1]]:
                    raise RuntimeError("Incomplete closed wall ring")
                break
            run.append(min(options))
            remaining.remove(run[-1])
        loops.append([Vector(point) for point in run])
    usable = sorted((ring for ring in loops if abs(_area(ring))>1000),key=lambda ring:abs(_area(ring)))
    if len(usable)!=2:
        raise RuntimeError("Expected the inner and outer basement walls of the saved building")
    ring = usable[0]
    return ring if _area(ring)>0 else list(reversed(ring))


def _offset(loop, offset):
    directions = []
    for p,q in zip(loop,loop[1:]+loop[:1]):
        dx,dy = (q-p).normalized()
        directions.append(Vector((dy,-dx)))
    points = []
    for i,p in enumerate(loop):
        bisector = (directions[i]+directions[i-1]).normalized()
        points.append(p+bisector*offset/max(.51,bisector.dot(directions[i])))
    return points


def _inside(p, polygon):
    x,y = p
    crossed = False
    for a,b in polygon:
        if (a.y>y)!=(b.y>y) and x<(b.x-a.x)*(y-a.y)/(b.y-a.y)+a.x:
            crossed = not crossed
    return crossed


def _cross(a,b):
    return a.x*b.y-a.y*b.x


def _subsegment(a,b, triangle):
    """Return the portion of an outline edge inside one CCW TIN triangle."""
    lower,upper = 0.0,1.0
    delta = b-a
    for p,q in zip(triangle,triangle[1:]+triangle[:1]):
        edge = q-p
        origin = _cross(edge,a-p)
        slope = _cross(edge,delta)
        if abs(slope)<1e-10:
            if origin<-.0000001:
                return None
            continue
        limit = -origin/slope
        if slope>0:
            lower = max(lower,limit)
        else:
            upper = min(upper,limit)
        if lower>=upper-1e-7:
            return None
    return a+lower*delta,a+upper*delta


def _box(coords):
    return min(v.x for v in coords), min(v.y for v in coords), max(v.x for v in coords), max(v.y for v in coords)


def _touch(a,b):
    return a[0]<=b[2] and a[2]>=b[0] and a[1]<=b[3] and a[3]>=b[1]


def _weights(p, triangle):
    a,b,c = triangle
    total = _cross(b-a,c-a)
    w2 = _cross(b-a,p-a)/total
    w1 = _cross(p-a,c-a)/total
    return 1-w1-w2,w1,w2


def _terrain_cut(source, outline):
    # Only crossing triangles get retriangulated. Their XY, Z, UV and face
    # attributes come from the original TIN triangle throughout.
    original = [source.matrix_world @ vertex.co for vertex in source.data.vertices]
    relative_faces = source.data.polygons
    polygon = list(zip(outline,outline[1:]+outline[:1]))
    boundary_boxes = [(a,b,_box((a,b))) for a,b in polygon]
    footprint = _box(outline)
    signatures = {tuple(round(value,5) for value in v):i for i,v in enumerate(original)}
    vertices = [tuple(v) for v in original]
    faces,slots,smoothing,face_codes = [],[],[],[]
    uv_layers = {
        layer.name: np.empty((len(source.data.loops),2),dtype=np.float32)
        for layer in source.data.uv_layers
    }
    for layer in source.data.uv_layers:
        layer.uv.foreach_get("vector",uv_layers[layer.name].ravel())
    out_uv = {name:[] for name in uv_layers}
    source_codes = source.data.attributes["source_surface_code"]
    dropped = split = unchanged = 0

    def use_face(ids,poly,loops):
        faces.append(tuple(ids))
        slots.append(poly.material_index)
        smoothing.append(poly.use_smooth)
        face_codes.append(source_codes.data[poly.index].value)
        for name,uvs in loops.items():
            out_uv[name].extend(uvs)

    for poly in relative_faces:
        ids = list(poly.vertices)
        vertices3 = [original[i] for i in ids]
        xy = [v.xy for v in vertices3]
        uv = {name:layer[list(poly.loop_indices)] for name,layer in uv_layers.items()}
        bbox = _box(xy)
        if not _touch(bbox,footprint):
            use_face(ids,poly,uv)
            unchanged += 1
            continue
        if len(ids)!=3:
            raise RuntimeError("A display terrain face inside the clip area is non-triangular")
        ccw = _area(xy)>0
        triangle = xy if ccw else list(reversed(xy))
        segments = [seg for p,q,bounds in boundary_boxes if _touch(bbox,bounds)
                    if (seg:=_subsegment(p,q,triangle)) is not None]
        if not segments:
            if _inside(sum(xy,Vector((0,0)))/3,polygon):
                dropped += 1
            else:
                use_face(ids,poly,uv)
                unchanged += 1
            continue
        split += 1
        cut_xy = list(xy)
        index = {tuple(round(v,6) for v in p):i for i,p in enumerate(cut_xy)}
        edges = [(0,1),(1,2),(2,0)]
        for segment in segments:
            ends = []
            for point in segment:
                signature = tuple(round(v,6) for v in point)
                if signature not in index:
                    index[signature] = len(cut_xy)
                    cut_xy.append(point)
                ends.append(index[signature])
            if ends[0]!=ends[1]:
                edges.append(tuple(ends))
        new_points,_,children,*_ = delaunay_2d_cdt(cut_xy,edges,[],0,.000002)
        for child in children:
            points = [new_points[i] for i in child]
            if len(points)!=3 or abs(_area(points))<3e-8:
                continue
            center = sum(points,Vector((0,0)))/3
            if _inside(center,polygon):
                continue
            if (_area(points)>0)!=ccw:
                points.reverse()
            blend = [_weights(point,xy) for point in points]
            face = []
            for point,weights in zip(points,blend):
                position = (point.x,point.y,sum(w*v.z for w,v in zip(weights,vertices3)))
                signature = tuple(round(value,5) for value in position)
                if signature not in signatures:
                    signatures[signature] = len(vertices)
                    vertices.append(position)
                face.append(signatures[signature])
            if len(set(face))==3:
                use_face(face,poly,{name:np.asarray(blend)@values for name,values in uv.items()})
    used = sorted({index for face in faces for index in face})
    remap = {old:new for new,old in enumerate(used)}
    candidate = display_mesh(source,GROUND,"R11 · 松涛园地表切边", [vertices[i] for i in used],
                             [tuple(remap[i] for i in f) for f in faces],slots,smoothing)
    target_codes = candidate.data.attributes.new("source_surface_code","INT","FACE")
    target_codes.data.foreach_set("value",np.asarray(face_codes,dtype=np.int32))
    for name,values in out_uv.items():
        target = candidate.data.uv_layers.new(name=name,do_init=False)
        target.uv.foreach_set("vector",np.asarray(values,dtype=np.float32).ravel())
    evidence_tag(candidate,source,GROUND,"terrain",["R10-SITE-GROUND","R10-B1-WALL-INNER-BOUNDARY"])
    candidate["display_replacement_for"] = source["component_id"]
    return candidate,{"source_faces":len(relative_faces),"unchanged_outside_faces":unchanged,
                      "fully_removed_faces":dropped,"boundary_retriangulated_faces":split,
                      "active_candidate_faces":len(faces)}


def _retaining(walls, ground, inner, outer):
    mesh_verts = [tuple(ground.matrix_world @ v.co) for v in ground.data.vertices]
    mesh_faces = [tuple(p.vertices) for p in ground.data.polygons]
    surface = BVHTree.FromPolygons(mesh_verts,mesh_faces)
    halo = []
    for i,a in enumerate(inner):
        j = (i+1)%len(inner)
        count = max(1,ceil((inner[j]-a).length/.24))
        for step in range(count):
            alpha = step/count
            halo.append((a.lerp(inner[j],alpha),outer[i].lerp(outer[j],alpha)))
    vertices = []
    tops = []
    for a,b in halo:
        heights = []
        for p in (a,b):
            loc,_,_,_ = surface.ray_cast((p.x,p.y,19),(0,0,-1),15)
            if loc is None:
                raise RuntimeError("No underlying display terrain for a basement perimeter point")
            heights.append(max(9.057,min(13.436,loc.z+.018)))
        tops.extend(heights)
        za,zb = heights
        vertices.extend(((a.x,a.y,9.036),(b.x,b.y,9.036),(b.x,b.y,zb),(a.x,a.y,za)))
    faces = []
    for i in range(len(halo)):
        start = i*4
        next_station = ((i+1)%len(halo))*4
        for j in range(4):
            k = (j+1)%4
            faces.append((start+j,start+k,next_station+k,next_station+j))
    obj = display_mesh(walls,RETAINING,"359 · 地下一层挡土衬墙",vertices,faces,[0]*len(faces))
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if not all(edge.is_manifold for edge in bm.edges):
        bm.free()
        raise RuntimeError("The basement retaining liner must be a closed solid")
    bm.to_mesh(obj.data)
    bm.free()
    evidence_tag(obj,walls,RETAINING,"foundation",["R10-B1-WALL-INNER-BOUNDARY","R10-SITE-GROUND"])
    obj["level_id"] = "B1"
    return obj,{"station_count":len(halo),"bottom_z_m":9.036,
                "min_max_top_z_m":[min(tops),max(tops)]}


def open_basement(scene):
    if any(obj.get("component_id")==GROUND for obj in scene.objects):
        return {"ground_component_id":GROUND,"retaining_component_id":RETAINING,"already_applied":True}
    source = lookup(scene,"R10/SITE/GROUND")
    walls = lookup(scene,"basement-structure")
    if walls.get("part_id") != PART:
        raise RuntimeError("The saved basement wall has the wrong part identity")
    wall_internal = _walls_outline(walls)
    mask = _offset(wall_internal,.067)
    lip = _offset(wall_internal,.172)
    candidate,cut = _terrain_cut(source,mask)
    liner,retaining = _retaining(walls,source,mask,lip)
    archive(source,candidate)
    return {"ground_component_id":GROUND,"retaining_component_id":RETAINING,
            "existing_inside_wall_area_m2":abs(_area(wall_internal)),
            "cut_area_m2":abs(_area(mask)),
            "outline_world_xy":[[round(p.x,5),round(p.y,5)] for p in mask],
            "terrain_faces":cut,"retaining_liner":retaining}


def apply(scene):
    """Apply the saved-geometry repairs after the R11 site assembly is complete."""
    bpy.context.view_layer.update()
    landing = release_landing(scene)
    basement = open_basement(scene)
    bpy.context.view_layer.update()
    return {"landing_guard":landing,"basement":basement}
