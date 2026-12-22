"""Seat the affected L1 courtyard slab edge on the saved R10 site surface."""

import json
from math import ceil, radians

import bpy
from mathutils import Matrix, Vector


PART = "SYSU-SC-DRAFT-PART-000287"
COMPONENT = "R10.386.detail.court.L1.recess_plinth"
REVISION = "SYSU-SC-R10-386-COURT-PLINTH-D01"
WORLD = Matrix.Translation((198.889020, 360.545985, 0)) @ Matrix.Rotation(radians(-9.82671), 4, "Z")
LOCAL = WORLD.inverted()
SEED = Vector((24.5, 32.09))
FRONT = .026
BACK = .213
GROUND_BITE = .013
SLAB_BITE = .008
PLINTH_THRESHOLD = .029


def _mesh_lookup(scene, component):
    return next(obj for obj in scene.objects if obj.type == "MESH" and obj.get("component_id") == component)


def _hit(obj, world_to_item, uv, start, direction):
    origin = world_to_item @ (WORLD @ Vector((uv.x, uv.y, start)))
    sign = (world_to_item.to_3x3() @ Vector((0, 0, direction))).normalized()
    result = obj.ray_cast(origin, sign, distance=4)
    return (obj.matrix_world @ result[1]).z if result[0] else None


def _court_edge(slab):
    transform = LOCAL @ slab.matrix_world
    values = [transform @ v.co for v in slab.data.vertices]
    base_z = min(v.z for v in values)
    top_z = max(v.z for v in values)
    sides = {}
    connected = {}
    for face in slab.data.polygons:
        corners = [values[i] for i in face.vertices]
        upper = [point.xy for point in corners if abs(point.z-top_z) < .001]
        if len(upper) != 2 or not all(4.5 < p.x < 30.2 and 14.2 < p.y < 32.3 for p in upper):
            continue
        if not any(abs(point.z-base_z) < .001 for point in corners):
            continue
        start, end = [tuple(round(v, 4) for v in point) for point in upper]
        outside = (transform.to_3x3() @ face.normal).xy.normalized()
        sides[frozenset((start, end))] = -outside
        connected.setdefault(start, []).append(end)
        connected.setdefault(end, []).append(start)
    first = min(connected, key=lambda uv: (Vector(uv)-SEED).length_squared)
    ring = [first]
    previous, current = None, first
    while True:
        if len(connected[current]) != 2:
            raise RuntimeError("The saved courtyard rim does not form an unbroken inner ring")
        following = next(point for point in connected[current] if point != previous)
        if following == first:
            break
        if following in ring:
            raise RuntimeError("The saved rim revisits an earlier station")
        ring.append(following)
        previous, current = current, following
    inward = [sides[frozenset((a,b))] for a,b in zip(ring, ring[1:]+ring[:1])]
    return [Vector(uv) for uv in ring], inward, base_z, top_z


def _stations(points, inward):
    corners = []
    for i, direction in enumerate(inward):
        bisector = (inward[i-1]+direction).normalized()
        corners.append(bisector / bisector.dot(direction))
    result = []
    for i, start in enumerate(points):
        j = (i+1) % len(points)
        end = points[j]
        count = max(1, ceil((end-start).length/.095))
        for k in range(count):
            blend = k/count
            xy = start.lerp(end, blend)
            offset = corners[i] if k == 0 else inward[i]
            result.append((xy, xy+offset*FRONT, xy+offset*BACK))
    return result


def _connected_gap(stations, bottom, ground):
    inv = ground.matrix_world.inverted()
    surveyed = []
    for p, front, back in stations:
        levels = tuple(_hit(ground, inv, uv, bottom+.95, -1) for uv in (front, back))
        if None in levels:
            raise RuntimeError(f"R10 ground support missing beneath slab station {tuple(p)}")
        surveyed.append((p, front, back, *levels))
    needs = [bottom-min(row[3:]) > PLINTH_THRESHOLD for row in surveyed]
    origin = min((index for index, yes in enumerate(needs) if yes),
                 key=lambda index: (surveyed[index][0]-SEED).length_squared)
    left = right = origin
    n = len(surveyed)
    while needs[(left-1)%n] and right-left+1 < n:
        left -= 1
    while needs[(right+1)%n] and right-left+1 < n:
        right += 1
    if right-left+1 == n:
        raise RuntimeError("This correction expects a connected gap with terrain contact at its two ends")
    return [surveyed[index%n] for index in range(left-1, right+2)]


def _body(stations, bottom):
    top = bottom+SLAB_BITE
    vertices = []
    for _, front, back, zf, zb in stations:
        vertices.extend(((front.x,front.y,min(zf-GROUND_BITE,top-.012)),
                         (back.x,back.y,min(zb-GROUND_BITE,top-.012)),
                         (back.x,back.y,top),
                         (front.x,front.y,top)))
    faces = [(3,2,1,0)]
    for i in range(len(stations)-1):
        n = i*4
        for j in range(4):
            k = (j+1)%4
            faces.append((n+j,n+k,n+k+4,n+j+4))
    n = (len(stations)-1)*4
    faces.append(tuple(n+i for i in range(4)))
    return vertices, faces


def apply(scene):
    """Add a closed inset stone strip along the contiguous measured gap."""
    existing = next((obj for obj in scene.objects if obj.get("component_id") == COMPONENT), None)
    if existing:
        return {"component_id": COMPONENT, "already_applied": True,
                "contacts": json.loads(existing["support_reference_json"])}
    slab = _mesh_lookup(scene, "slab.L1.main")
    ground = _mesh_lookup(scene, "R10/SITE/GROUND")
    if slab.get("part_id") != PART:
        raise RuntimeError("The L1 slab has an unexpected source part")
    bpy.context.view_layer.update()
    court, inward, underside, walked = _court_edge(slab)
    span = _connected_gap(_stations(court, inward), underside, ground)
    vertices, faces = _body(span, underside)
    mesh = bpy.data.meshes.new(COMPONENT)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    import bmesh
    body = bmesh.new()
    body.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(body, faces=list(body.faces))
    body.to_mesh(mesh)
    body.free()
    mesh.update()
    stone = next(mat for mat in bpy.data.materials if mat.get("r10_finish_part") == "000287"
                 and mat.get("r10_finish_key") == "steps")
    mesh.materials.append(stone)
    item = bpy.data.objects.new("386 善思堂 · 内院廊脚石勒脚", mesh)
    collection = bpy.data.collections.new("386 · R10 内院廊脚补接")
    slab.users_collection[0].children.link(collection)
    collection.objects.link(item)
    item.matrix_world = WORLD
    item["part_id"] = slab["part_id"]
    item["entity_id"] = slab["entity_id"]
    item["source_geometry_revision"] = slab["geometry_revision"]
    item["geometry_revision"] = REVISION
    item["display_option"] = REVISION
    item["component_id"] = COMPONENT
    item["role"] = "foundation"
    item["level_id"] = "L1"
    item["walk_role"] = "obstacle"
    item["reference_component"] = slab["component_id"]
    item["evidence_state"] = "inferred"
    item["source_ids_json"] = '["R10-CANDIDATE-SAVED-SLAB-RAYS","R10-CANDIDATE-SAVED-GROUND-RAYS","E-COURT"]'
    contacts = [{
        "world_xy": list((WORLD @ Vector((uv.x,uv.y,0))).xy),
        "expected_ground_z": level, "plinth_foot_z": vertices[i*4+j][2], "slab_underside_z": underside
    } for i,(_,front,back,zf,zb) in enumerate(span)
        for j,(uv,level) in enumerate(((front,zf),(back,zb)))]
    item["support_reference_json"] = json.dumps(contacts)
    bpy.context.view_layer.update()
    return {
        "component_id": COMPONENT,
        "mesh_vertices": len(mesh.vertices),
        "contacts": contacts,
        "slab_surface_z_m": walked,
        "slab_underside_z_m": underside,
        "length_m": sum((b[0]-a[0]).length for a,b in zip(span,span[1:])),
        "preexisting_max_gap_m": max(underside-min(row[3:]) for row in span),
        "first_station_world": list(WORLD @ Vector((*span[0][0], underside))),
        "last_station_world": list(WORLD @ Vector((*span[-1][0], underside))),
    }
