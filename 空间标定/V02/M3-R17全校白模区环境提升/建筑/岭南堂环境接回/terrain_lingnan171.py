"""World-coordinate edits restricted to the north stair toe and octagonal basin."""

import bpy
import numpy as np


ORIGIN = np.array((129.58828666326875, 399.92722986371024))
AXES = np.array(((.9833415862119027, .18176722704123321),
                 (-.18176722704123321, .9833415862119027)))
BOX_N = (-7.24, 17.55, 7.24, 23.42)
CENTER = np.array((113.63319500670822, 334.66372566198703))
OCTAGON = np.array(((122.89460053,336.47318162),(118.87511799,342.47024035),
                    (111.75089282,343.86502201),(105.74716910,339.82653203),
                    (104.39285886,332.74790408),(108.48336387,326.79627417),
                    (115.52458310,325.46665985),(121.47812473,329.43789045)))
OUTER = 1. + 3.40 / 9.4
INNER = .996
PLATFORM = 10.641
TOE = PLATFORM - 4 * .079
GROUND = "CAMPUS/TERRAIN/0/1/0"
ROAD = "CAMPUS/TERRAIN/0/1/1"
WATER = "CAMPUS/TERRAIN/0/1/2"

DELTA = np.roll(OCTAGON, -1, axis=0) - OCTAGON
NORMALS = np.column_stack((DELTA[:, 1], -DELTA[:, 0]))
NORMALS /= np.linalg.norm(NORMALS, axis=1)[:, None]
LIMITS = np.sum(NORMALS * (OCTAGON - CENTER), axis=1)


def cid(o):
    return str(o.get("component_id") or o.get("feature_id") or "")


def linear(item, key, columns=1, dtype=np.float32):
    a = np.empty(len(item) * columns, dtype)
    item.foreach_get(key, a)
    return a.reshape(-1, columns) if columns > 1 else a


def world_verts(o):
    m = np.asarray(o.matrix_world, dtype=float)
    return linear(o.data.vertices, "co", 3) @ m[:3, :3].T + m[:3, 3]


def world_uv(u, v):
    return ORIGIN + AXES @ (u, v)


def basin_ratio(p):
    return float(np.max(NORMALS @ (np.asarray(p[:2]) - CENTER) / LIMITS))


def mouth(u, step=3):
    # This is the geometry of the approved R16 curved entry, in the same drawn axes.
    half = 5.23 + step * .235
    return 20.81 + step * .250 - 1.18 * min(1., abs(u) / half) ** 2


def ease(t):
    t = max(0., min(1., t))
    a = .13
    if t < a:
        return t*t/(2*a*(1-a))
    if t > 1-a:
        return 1-(1-t)**2/(2*a*(1-a))
    return (t-.5*a)/(1-a)


def north_z(p):
    u, v = (np.asarray(p[:2]) - ORIGIN) @ AXES
    outer = mouth(u)
    n = ease((23.42-v) / (23.42-outer))
    side = ease((7.24-abs(u)) / (7.24-(5.23+3*.235)))
    rear = ease((v-17.55) / (18.04-17.55))
    cheek = ease((abs(u)-3.09)/.44)
    inner = ease((v-(18.04-.035))/.22)
    fact = n*side*rear*(cheek+(1-cheek)*inner)
    return p[2] + fact*(TOE-p[2])


def basin_z(p):
    r = basin_ratio(p)
    if r >= OUTER:
        return float(p[2])
    t = min(1.,max(0.,(r-INNER)/(OUTER-INNER)))
    delta = (np.asarray(p[:2]) - CENTER) / 9.4
    seat = 14.09 - .100*delta[1] - .025*delta[0]
    return float(seat + (p[2]-seat)*t*t*(3-2*t))


def boxes(tri, lo, hi):
    small, large = tri.min(axis=1), tri.max(axis=1)
    return ((small[:, 0] <= hi[0]) & (small[:, 1] <= hi[1]) &
            (large[:, 0] >= lo[0]) & (large[:, 1] >= lo[1]))


def planes(kind):
    if kind == "north":
        for i, limits in enumerate(((-7.24, 7.24), (17.55, 23.42))):
            extra = ([-5.96, -3.52, -3.09, 0., 3.09, 3.52, 5.96] if i == 0
                     else [18.04, 20.0, 20.81, 21.31, 21.56, 22.20, 22.78])
            for edge in sorted(set([*limits, *extra])):
                uv = [0.,0.]
                uv[i] = edge
                yield world_uv(*uv), AXES[:,i]
    else:
        radii = (1.004,) if kind == "water" else (INNER, 1.10, 1.23, OUTER)
        for r in radii:
            for i in range(8):
                yield CENTER + (OCTAGON[i]-CENTER)*r, NORMALS[i]


def capture(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    corners = linear(mesh.loop_triangles, "vertices", 3, np.int32)
    loops = linear(mesh.loop_triangles, "loops", 3, np.int32)
    owners = linear(mesh.loop_triangles, "polygon_index", dtype=np.int32)
    local = linear(mesh.vertices, "co", 3)
    slots = linear(mesh.polygons, "material_index", dtype=np.int32)
    smooth = linear(mesh.polygons, "use_smooth", dtype=np.bool_)
    xyz = world_verts(obj)
    return mesh, xyz, local, corners, loops, owners, slots, smooth


def split_ring(poly, axis, offset):
    values = poly[:,:2] @ axis - offset
    eps = 1.e-8
    if values.min() >= -eps or values.max() <= eps:
        return [poly]
    left, right = [], []
    a, da = poly[-1], values[-1]
    for b, db in zip(poly,values,strict=True):
        if (da < -eps and db > eps) or (da > eps and db < -eps):
            at = a+(b-a)*(da/(da-db))
            left.append(at)
            right.append(at)
        if db >= -eps:
            left.append(b)
        if db <= eps:
            right.append(b)
        a,da = b,db
    return [np.asarray(p) for p in (left,right) if len(p) >= 3]


def split_local(triangles, face_ids, kind):
    divisions = [(n,float(n@a)) for a,n in planes(kind)]
    radius = INNER if kind=="fountain" else 1.004
    outputs, source = [], []
    for tri, parent in zip(triangles,face_ids,strict=True):
        pieces = [tri]
        for axis,offset in divisions:
            pieces = [q for poly in pieces for q in split_ring(poly,axis,offset)]
        for poly in pieces:
            if kind != "north" and basin_ratio(poly.mean(axis=0)) < radius-.000001:
                continue
            knots = poly.copy()
            if kind != "water":
                estimate = north_z if kind == "north" else basin_z
                knots[:,2] = [estimate(p) for p in knots]
            parts = np.stack((np.repeat(knots[:1],len(knots)-2,axis=0),knots[1:-1],knots[2:]),axis=1)
            outputs.extend(parts)
            source.extend([parent]*len(parts))
    triangle = np.asarray(outputs,dtype=float).reshape(-1,3,3)
    cross = np.cross(triangle[:,1]-triangle[:,0],triangle[:,2]-triangle[:,0])
    good = np.linalg.norm(cross,axis=1)>1.e-9
    return triangle[good], np.asarray(source,np.int32)[good]


def selected_triangles(tri, mode):
    if mode == "north":
        uv = (tri[:,:,:2]-ORIGIN)@AXES
        return boxes(uv, BOX_N[:2], BOX_N[2:])
    r = 1.008 if mode == "water" else OUTER
    a = CENTER + (OCTAGON-CENTER)*r
    return boxes(tri,a.min(axis=0),a.max(axis=0))


def local_appearance(m):
    source = m.copy()
    source.name = "R17.1 岭南堂 · 北门室外砖石"
    nt = source.node_tree
    uv = next(n for n in nt.nodes if n.type == "UVMAP")
    p = nt.nodes.new("ShaderNodeNewGeometry")
    translate = nt.nodes.new("ShaderNodeVectorMath")
    translate.operation = "SUBTRACT"
    translate.inputs[1].default_value = (129.588,399.927,0.)
    nt.links.new(p.outputs["Position"],translate.inputs[0])
    for link in list(uv.outputs[0].links):
        target = link.to_socket
        nt.links.remove(link)
        nt.links.new(translate.outputs[0],target)
    return source


def rewrite(obj, operations, paving):
    if obj.library or obj.data.library:
        raise ValueError(f"{cid(obj)} 需是本地场地网格")
    original, xyz, old_vertices, faces, loops, owners, slots, smooth = capture(obj)
    all_tri = xyz[faces]
    touched = np.zeros(len(faces), bool)
    additions, ancestry, new_slots = [], [], []
    for kind in operations:
        selection = selected_triangles(all_tri, kind)
        selected = np.flatnonzero(selection)
        if np.any(selection & touched):
            raise ValueError("岭南堂北阶与超泉的局部编辑域相交")
        if not len(selected):
            continue
        print("lingnan local input", cid(obj),kind,len(selected),flush=True)
        touched |= selection
        patch, source = split_local(all_tri[selected],selected,kind)
        print("lingnan local output", cid(obj),kind,len(patch),flush=True)
        patch_slots = slots[owners[source]].copy()
        if kind == "north" and cid(obj) == GROUND:
            u,v = ((patch.mean(1)[:,:2]-ORIGIN)@AXES).T
            floor = (np.abs(u)<5.96)&(v>=18.04)&(v<=23.42)
            patch_slots[floor] = len(original.materials)
        additions.append(patch)
        ancestry.append(source)
        new_slots.append(patch_slots)
    if not any(touched):
        return {"mesh": cid(obj), "outside_faces": len(faces), "replaced": 0}
    kept = ~touched
    after_world = np.concatenate(additions) if additions else np.empty((0,3,3))
    source_tri = np.concatenate(ancestry) if ancestry else np.empty(0,np.int32)
    m = np.asarray(obj.matrix_world.inverted())
    local = (after_world.reshape(-1,3)@m[:3,:3].T+m[:3,3]).astype(np.float32)
    appended, idx = np.unique(local,axis=0,return_inverse=True)
    triangles_at_float = appended[idx.reshape(-1,3)].astype(np.float64)
    flat, shifted = triangles_at_float[:,1]-triangles_at_float[:,0], triangles_at_float[:,2]-triangles_at_float[:,0]
    valid = np.linalg.norm(np.cross(flat,shifted),axis=1) > 1.e-9
    new_faces = idx.reshape(-1,3)[valid]+len(old_vertices)
    source_tri = source_tri[valid]
    after_world = after_world[valid]
    triangle_index = np.vstack((faces[kept],new_faces))
    vertex_data = np.vstack((old_vertices,appended))
    material_data = np.r_[slots[owners[kept]],np.concatenate(new_slots)[valid]].astype(np.int32)
    source_face = owners[np.r_[np.flatnonzero(kept),source_tri]]
    new = bpy.data.meshes.new(original.name + " · 岭南堂局部")
    new.vertices.add(len(vertex_data))
    new.vertices.foreach_set("co",vertex_data.ravel())
    new.loops.add(triangle_index.size)
    new.loops.foreach_set("vertex_index",triangle_index.ravel())
    new.polygons.add(len(triangle_index))
    new.polygons.foreach_set("loop_start",np.arange(len(triangle_index),dtype=np.int32)*3)
    for material in original.materials:
        new.materials.append(material)
    if len(material_data) and material_data.max() >= len(new.materials):
        new.materials.append(paving)
    new.polygons.foreach_set("material_index",material_data)
    new.polygons.foreach_set("use_smooth",smooth[source_face])
    print("lingnan native attributes",len(triangle_index),int((~valid).sum()),flush=True)
    for a in original.attributes:
        if a.domain == "FACE" and a.data_type in {"INT","FLOAT"} and not a.is_internal and a.name != "material_index":
            data = new.attributes.new(a.name,a.data_type,"FACE")
            values = linear(a.data,"value",dtype=np.int32 if a.data_type=="INT" else np.float32)
            data.data.foreach_set("value",values[source_face])
    new.update(calc_edges=True)
    if new.validate(verbose=False, clean_customdata=False):
        raise ValueError(f"{cid(obj)} 集成网格含非法构面")
    copied = int(kept.sum())
    if original.has_custom_normals:
        fine = linear(original.corner_normals,"vector",3)[loops[kept]].reshape(-1,3)
        patch_normals = linear(new.corner_normals,"vector",3)[copied*3:]
        new.normals_split_custom_set(np.vstack((fine,patch_normals)).tolist())
    print("lingnan native normals retained", original.has_custom_normals, flush=True)
    if original.uv_layers:
        for uv in original.uv_layers:
            new_layer = new.uv_layers.new(name=uv.name)
            old_uv = linear(uv.data,"uv",2)[loops]
            previous = old_uv[kept].reshape(-1,2)
            tpl = all_tri[source_tri,:,:2]
            w = after_world[:,:,:2]
            a,b,c = tpl[:,0],tpl[:,1],tpl[:,2]
            vs, ws = b-a,c-a
            det = vs[:,0]*ws[:,1]-vs[:,1]*ws[:,0]
            d = w-a[:,None]
            x = np.divide(d[:,:,0]*ws[:,1,None]-d[:,:,1]*ws[:,0,None],det[:,None],
                          out=np.zeros(d.shape[:2]),where=abs(det[:,None])>1.e-9)
            y = np.divide(vs[:,0,None]*d[:,:,1]-vs[:,1,None]*d[:,:,0],det[:,None],
                          out=np.zeros(d.shape[:2]),where=abs(det[:,None])>1.e-9)
            a,b,c = old_uv[source_tri,0],old_uv[source_tri,1],old_uv[source_tri,2]
            uv_patch = (a[:,None]+x[:,:,None]*(b-a)[:,None]+y[:,:,None]*(c-a)[:,None]).reshape(-1,2)
            new_layer.data.foreach_set("uv",np.vstack((previous,uv_patch)).astype(np.float32).ravel())
    assert np.array_equal(vertex_data[triangle_index[:copied]],old_vertices[faces[kept]])
    effective = [(m.link,m.material) for m in obj.material_slots]
    obj.data = new
    for slot,(kind,material) in zip(obj.material_slots,effective):
        slot.link,slot.material = kind,material
    return {"mesh": cid(obj), "outside_faces": copied, "replaced": int(touched.sum()),
            "produced": len(new_faces), "unchanged_outside_vertices": True}
