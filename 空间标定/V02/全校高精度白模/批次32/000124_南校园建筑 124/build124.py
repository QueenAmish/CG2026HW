"""Build the editable 277 outpatient clinic from the V01 local-metre datum."""

import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
CAMPUS = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
PART = CAMPUS["part_id"]
ENTITY = CAMPUS["entity_id"]
REVISION = CAMPUS["geometry_revision"]

OX, OY = CAMPUS["frozen_plan"]["coordinates"][0][-2]
EAST_CORNER = CAMPUS["frozen_plan"]["coordinates"][0][-3]
SPAN = math.hypot(EAST_CORNER[0] - OX, EAST_CORNER[1] - OY)
UX, UY = ((EAST_CORNER[0]-OX)/SPAN, (EAST_CORNER[1]-OY)/SPAN)
W, D, R, N = SPAN, 10.141, 48.768, 27.376
PX0, PX1, PYN, ENTRY_X = 17.25, 26.40, 11.41, 21.82
Z = (19.84, 23.04, 26.20)
TOP = 28.92
THICK = .345
DESIGN = "R19.4-277-01"
ENTRY_E_Y = 17.40
FOOTPRINT = [(0, 0), (W, 0), (W, N), (R, N), (R, D), (0, D)]
PROJECTING = [(0, 0), (W, 0), (W, N), (R, N), (R, D), (PX1, D),
              (PX1, PYN), (PX0, PYN), (PX0, D), (0, D)]
CORES = {"west": (1.65, 7.72), "east": (39.08, 45.15)}
YS, YN = 4.02, 6.26
ROUTE_Y = 5.13
XW, XE = 52.12, 54.56

SCENE = None
MODEL = None
GROUPS = {}
MATERIALS = {}
OBJECTS = {}
ROOMS = []
ROOM_ACCESS = []
PATHS = []
CONTACTS = []
PORTALS = []
CONTROL = []
SURFACE = None

MAT_VALUES = {
    "brick": (.60, .59, .565), "brick_detail": (.53, .52, .495),
    "roof_glaze": (.405, .408, .39), "roof_clay": (.50, .49, .46),
    "roof_membrane": (.43, .425, .415), "wood": (.44, .43, .405),
    "glass": (.355, .37, .375), "render": (.76, .75, .716),
    "stone": (.53, .52, .492), "metal": (.45, .45, .427),
    "paving": (.59, .579, .549), "foundation": (.52, .508, .48),
    "interior_plaster": (.78, .77, .73), "interior_floor": (.69, .678, .639),
    "interior_trim": (.54, .527, .492), "equipment": (.73, .722, .697),
    "equipment_dark": (.35, .352, .34), "fabric": (.575, .56, .52),
    "sign": (.82, .806, .765), "sign_ink": (.33, .326, .302),
}


def world(pt):
    x, y, z = pt
    return (OX + UX*x - UY*y, OY + UY*x + UX*y, z)


def local(pt):
    x, y, z = pt
    return ((x-OX)*UX + (y-OY)*UY, -(x-OX)*UY + (y-OY)*UX, z)


def level_group(level):
    return "L" + str(level + 1)


def ground_z(x, y):
    hit = SURFACE.ray_cast(Vector(world((x, y, 37.))), Vector((0, 0, -1)), 40)[0]
    if hit is None:
        raise ValueError(f"outside site context at local {x:.4f}, {y:.4f}")
    return float(hit.z)


def init():
    global SCENE, MODEL, SURFACE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SCENE = bpy.context.scene
    SCENE.name = "277 南校园门诊部白模"
    SCENE.unit_settings.system = "METRIC"
    SCENE.unit_settings.scale_length = 1
    SCENE["coordinate_reference"] = "V01 / EPSG:32649 / EGM2008 display height / metre"
    SCENE["design_revision"] = DESIGN
    SCENE.world = bpy.data.worlds.new("277 Neutral")
    SCENE.world.color = (.31, .31, .31)
    MODEL = bpy.data.collections.new("Campus_Model")
    SCENE.collection.children.link(MODEL)
    MODEL["part_id"] = PART
    MODEL["entity_id"] = ENTITY
    MODEL["geometry_revision"] = REVISION
    MODEL["display_revision"] = DESIGN
    for key, name in [
        ("L1", "L1 首层门诊"), ("L2", "L2 专科与辅助检查"),
        ("L3", "L3 门诊支持"), ("Roof", "分段屋盖及檐口"),
        ("Site", "台阶基础与衔接"), ("Diagnostics", "相机与诊断"),
    ]:
        col = bpy.data.collections.new(name)
        (SCENE.collection if key == "Diagnostics" else MODEL).children.link(col)
        GROUPS[key] = col

    for key, values in MAT_VALUES.items():
        material = bpy.data.materials.new("124 " + key)
        material.diffuse_color = (*values, 1.)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*values, 1.)
        shader.inputs["Roughness"].default_value = .23 if key in {"glass", "roof_glaze"} else .72
        if key == "glass":
            shader.inputs["Transmission Weight"].default_value = .88
            shader.inputs["IOR"].default_value = 1.45
        MATERIALS[key] = material

    with np.load(ROOT / "site_context.npz") as src:
        triangles = src["tri"]
    vertices = triangles.reshape((-1, 3)).tolist()
    SURFACE = BVHTree.FromPolygons(vertices, [tuple(range(i, i+3)) for i in range(0, len(vertices), 3)],
                                   all_triangles=True)


def mesh(cid, verts, faces, mat, role, group, *, walk=None, room=None,
         sources=("P277-FIT",), status="inferred", control=None):
    if cid in OBJECTS:
        raise ValueError(f"duplicate component_id {cid}")
    data = bpy.data.meshes.new(cid)
    data.from_pydata([world(v) for v in verts], [], faces)
    data.update()
    ob = bpy.data.objects.new(cid, data)
    GROUPS[group].objects.link(ob)
    data.materials.append(MATERIALS[mat])
    ob["part_id"] = PART
    ob["entity_id"] = ENTITY
    ob["geometry_revision"] = REVISION
    ob["component_id"] = cid
    ob["role"] = role
    ob["evidence_state"] = status
    ob["source_ids_json"] = json.dumps(sources, ensure_ascii=False)
    ob["building_level"] = group
    if walk:
        ob["walk_role"] = walk
    if room:
        ob["room_id"] = room
    OBJECTS[cid] = ob
    if control is not None:
        CONTROL.append({"component_id": cid, "vertex_index": control,
                        "expected_xyz": list(world(verts[control]))})
    return ob


def block_data(bounds):
    x0, x1, y0, y1, z0, z1 = bounds
    verts = [(x0,y0,z0), (x1,y0,z0), (x1,y1,z0), (x0,y1,z0),
             (x0,y0,z1), (x1,y0,z1), (x1,y1,z1), (x0,y1,z1)]
    return verts, [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]


def combine(parts):
    verts, faces = [], []
    for v, f in parts:
        offset = len(verts)
        verts.extend(v)
        faces.extend(tuple(j + offset for j in face) for face in f)
    return verts, faces


def blocks(cid, bounds, mat, role, group, *, transform=None, **opts):
    verts, faces = combine(block_data(row) for row in bounds)
    if transform:
        verts = [transform(v) for v in verts]
    return mesh(cid, verts, faces, mat, role, group, **opts)


def box(cid, bounds, mat, role, group, **opts):
    return blocks(cid, [bounds], mat, role, group, **opts)


def profile_grid(xs, ys, z0, z1, occupied):
    verts, faces, index = [], [], {}

    def corner(i,j,k):
        p = (i,j,k)
        if p not in index:
            index[p] = len(verts)
            verts.append((xs[i], ys[j], z1 if k else z0))
        return index[p]

    for i,j in sorted(occupied):
        a, b, c, d = (corner(i,j,0), corner(i+1,j,0), corner(i+1,j+1,0), corner(i,j+1,0))
        e, f, g, h = (corner(i,j,1), corner(i+1,j,1), corner(i+1,j+1,1), corner(i,j+1,1))
        faces.extend(((d,c,b,a), (e,f,g,h)))
        for n, face in [((i,j-1),(a,b,f,e)), ((i+1,j),(b,c,g,f)),
                        ((i,j+1),(c,d,h,g)), ((i-1,j),(d,a,e,h))]:
            if n not in occupied:
                faces.append(face)
    return verts, faces


def in_rect(x,y,rect):
    a,b,c,d = rect
    return a < x < b and c < y < d


def slab(cid, rects, holes, z, mat, group, role="floor", **opts):
    xs = sorted({c for t in rects + holes for c in t[:2]})
    ys = sorted({c for t in rects + holes for c in t[2:]})
    occupied = set()
    for i,(x0,x1) in enumerate(zip(xs,xs[1:])):
        for j,(y0,y1) in enumerate(zip(ys,ys[1:])):
            x,y = (x0+x1)/2, (y0+y1)/2
            if any(in_rect(x,y,r) for r in rects) and not any(in_rect(x,y,r) for r in holes):
                occupied.add((i,j))
    return mesh(cid, *profile_grid(xs, ys, *z, occupied), mat, role, group, **opts)


def edge_basis(a, b):
    dx,dy = b[0]-a[0],b[1]-a[1]
    length = math.hypot(dx,dy)
    tx,ty = dx/length,dy/length
    def transform(p):
        along, depth, z = p
        return (a[0]+along*tx-depth*ty, a[1]+along*ty+depth*tx, z)
    return length, transform


def aperture(u, width, z, height, mode="window"):
    return (u-width/2,u+width/2,z,z+height,mode)


def panel(cid, a, b, z0, z1, thickness, holes, group, *, mat="brick",
          corner=(0,0), sources=("P277-FIT",), state="inferred", control=None, role="wall"):
    length, frame = edge_basis(a,b)
    if any(u0 < .015 or u1 > length-.015 or h0 < z0-.0001 or h1 > z1+.0001
           for u0,u1,h0,h1,_ in holes):
        raise ValueError(f"opening exceeds panel {cid} {length:.4f} {holes}")
    us = sorted(set([0.,length] + [u for cut in holes for u in cut[:2]]))
    zs = sorted(set([z0,z1] + [z for cut in holes for z in cut[2:4]]))
    occupied = set()
    for i,(u0,u1) in enumerate(zip(us,us[1:])):
        for j,(h0,h1) in enumerate(zip(zs,zs[1:])):
            au,h = (u0+u1)/2, (h0+h1)/2
            if not any(in_rect(au,h,p[:4]) for p in holes):
                occupied.add((i,j))
    vp, fp = profile_grid(us, zs, 0, thickness, occupied)
    verts = []
    for along,z,depth in vp:
        if along == 0:
            along += corner[0] * depth
        elif along == length:
            along -= corner[1] * depth
        verts.append(frame((along,depth,z)))
    mesh(cid, verts, [tuple(reversed(p)) for p in fp], mat, role, group,
         walk="obstacle" if role == "wall" else None, sources=sources, status=state, control=control)
    return frame


def masonry_window(cid, frame, cut, group, *, special=False, sources=("HZ69","P277-FIT")):
    u0,u1,z0,z1,_ = cut
    width = u1-u0
    b = .069 if special else .055
    div = 3 if width > 2.02 else 2
    clear_u0, clear_u1 = u0+b,u1-b
    clear_z0, clear_z1 = z0+b,z1-b
    rail_z = z0 + (z1-z0) * (.37 if special else .69)
    rails = [(u0,u0+b,.102,.204,z0,z1), (u1-b,u1,.102,.204,z0,z1),
             (clear_u0,clear_u1,.102,.204,z0,clear_z0),
             (clear_u0,clear_u1,.102,.204,clear_z1,z1),
             (clear_u0,clear_u1,.107,.200,rail_z-.027,rail_z+.027)]
    divisions = [clear_u0 + i*(clear_u1-clear_u0)/div for i in range(div+1)]
    for u in divisions[1:-1]:
        rails.append((u-.030,u+.030,.107,.200,clear_z0,clear_z1))
    options = {"transform":frame,"sources":sources,"status":"photo_estimated" if special else "inferred"}
    blocks(cid+"-sash",rails,"wood","window",group,**options)
    panes = []
    for i,(a,bx) in enumerate(zip(divisions,divisions[1:])):
        low = a+(.029 if i else 0)
        high = bx-(.029 if i+1 < div else 0)
        panes.extend([(low,high,.158,.171,clear_z0,rail_z-.026),
                      (low,high,.158,.171,rail_z+.026,clear_z1)])
    blocks(cid+"-panes", panes, "glass","window",group,**options)
    blocks(cid+"-sill",[(u0-.06,u1+.06,-.104,.102,z0-.052,z0+.011)],
           "stone","trim",group,**options)
    count = max(8, round(width/.092))
    pitch = width/count
    headers = [(u0+j*pitch+.002,u0+(j+1)*pitch-.002,-.052,.008,z1,z1+.112)
               for j in range(count)]
    blocks(cid+"-soldier-course",headers,"brick_detail","trim",group,**options)


def door(cid, frame, cut, group, room=None, *, public=False, hinge_in=1, thickness=THICK):
    u0,u1,z0,z1,mode = cut
    w = u1-u0
    b = .052 if public else .045
    style = "metal" if public else "wood"
    depth = thickness*.54
    top = min(z1,z0+2.47) if public else z1
    jamb = [(u0,u0+b,depth-.042,depth+.042,z0,z1),
            (u1-b,u1,depth-.042,depth+.042,z0,z1),
            (u0+b,u1-b,depth-.042,depth+.042,top-b,top)]
    if top < z1-.04:
        jamb += [(u0+b,u1-b,depth-.042,depth+.042,z1-b,z1)]
        blocks(cid+"-transom", [(u0+b,u1-b,depth-.012,depth+.014,top,z1-b)],
               "glass","window",group,transform=frame)
    blocks(cid+"-frame",jamb,style,"door",group,transform=frame,walk="obstacle",room=room)
    for j in range(2 if public and w >= 1.5 else 1):
        hinge = u0+b if j == 0 else u1-b
        leaf_width = (w-2*b)/(2 if public and w >= 1.5 else 1)-.025
        drift = 1 if j == 0 else -1
        def swing(v):
            x,d,z=v
            return frame((hinge + drift*(d + x*.044), depth + hinge_in*x, z))
        body = [(0,leaf_width,-.021,.022,z0+.012,z0+.27),
                (0,leaf_width,-.021,.022,top-b-.13,top-b),
                (0,.068,-.021,.022,z0+.27,top-b-.13),
                (leaf_width-.09,leaf_width,-.021,.022,z0+.27,top-b-.13)]
        if not public:
            body = [(0,leaf_width,-.024,.024,z0+.012,top-b)]
        blocks(cid+f"-leaf{j+1}",body,style,"door",group,transform=swing,walk="obstacle",room=room)
        if public:
            blocks(cid+f"-lite{j+1}",[(.068,leaf_width-.09,-.010,.010,z0+.27,top-b-.13)],
                   "glass","door",group,transform=swing,walk="obstacle",room=room)
        blocks(cid+f"-pull{j+1}",[(leaf_width-.15,leaf_width-.095,-.053,.053,z0+.91,z0+.955)],
               "metal","door",group,transform=swing,room=room)
    PORTALS.append({"id":cid,"level":group,"room_id":room,"width_m":round(w-2*b,3),
                    "threshold_xyz":list(world(frame(((u0+u1)/2,thickness*.5,z0)))),
                    "sides_xyz":[list(world(frame(((u0+u1)/2,d,z0)))) for d in (-.55,thickness+.55)]})


def turn(a,b,c):
    return 1 if (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]) > 0 else -1


def facade_specs(level):
    top3 = level == 2
    outline = FOOTPRINT if top3 else PROJECTING
    names = ["south-long","east","north-return","court-return"]
    names += ["north-run","west"] if top3 else ["north-east","porch-east","porch","porch-west","north-west","west"]
    specs = []
    for i,name in enumerate(names):
        a,b = outline[i],outline[(i+1)%len(outline)]
        specs.append((name,a,b,(turn(outline[i-1],a,b),turn(a,b,outline[(i+2)%len(outline)]))))
    return specs


def facade_holes(name, a, b, level):
    z = Z[level]
    sill = z + [.84,.78,.72][level]
    height = [1.48,1.66,1.50][level]
    cuts = []
    if name == "south-long":
        centers = [2.08,4.66,8.38,10.99,14.72,18.9,21.08,24.93,28.30,31.83,35.80,37.82,42.03,46.19,50.51,55.92]
        for i,u in enumerate(centers):
            cuts.append(aperture(u,1.52 if i in (0,1,7,11,13) else 1.76,sill,height))
    elif name == "east":
        for i,y in enumerate([2.35,5.30,8.52,13.32,ENTRY_E_Y,22.30,25.12]):
            if level == 0 and y == ENTRY_E_Y:
                cuts.append(aperture(y,1.86,z,2.81,"door"))
            else:
                cuts.append(aperture(y,1.54 if i in (1,4,6) else 1.69,sill,height))
    elif name == "north-return":
        cuts = [aperture(W-x,w,sill,h) for x,w,h in
                [(50.62,1.55,height),(53.43,1.68,height),(56.41,1.91,height)]]
    elif name == "court-return":
        cuts = [aperture(N-y,1.46 if i == 1 else 1.70,sill,height)
                for i,y in enumerate([12.30,16.32,19.20,23.90])]
    elif name in {"north-west","north-east","north-run"}:
        west = [2.01,4.88,8.95,11.38,14.66]
        east = [28.65,31.75,35.50,38.10,41.70,44.00,47.21]
        mid = [19.16,21.85,24.56]
        centers = west if name == "north-west" else east if name == "north-east" else west + mid + east
        for i,x in enumerate(centers):
            if level == 1 and (abs(x-14.66)<.01 or abs(x-28.65)<.01):
                cuts.append(aperture(a[0]-x,1.13,z,2.23,"door"))
            else:
                cuts.append(aperture(a[0]-x,1.50 if i%3==0 else 1.64,sill,height))
    elif name == "porch":
        for x,w in [(18.82,1.70),(ENTRY_X,2.50),(24.90,1.80)]:
            if x == ENTRY_X and level == 0:
                cuts.append(aperture(a[0]-x,2.30,z,2.995,"door"))
            else:
                s = z + (.46 if level == 0 else .40)
                cuts.append(aperture(a[0]-x,w,s,2.07 if level == 0 else 2.18))
    elif name in {"porch-west","porch-east"}:
        cuts.append(aperture((PYN-D)*.49,.59,sill+.1,1.22))
    elif name == "west":
        cuts = [aperture(D-y,w,sill,height) for y,w in [(2.79,1.72),(7.50,1.46)]]
    return sorted(cuts)


def exterior_shell():
    for level, z in enumerate(Z):
        group = level_group(level)
        z1 = Z[level+1] if level < 2 else TOP
        for name,a,b,corners in facade_specs(level):
            key = f"{group}-wall-{name}"
            details = facade_holes(name,a,b,level)
            sources = ("HZ69","CLINIC-N24","P277-FIT") if "porch" in name else ("HZ69","P277-FIT")
            frame = panel(key, a,b,z,z1,THICK,details,group,corner=corners,
                          sources=sources,state="photo_estimated" if "porch" in name else "inferred",
                          control=0 if (level,name) in {(0,"south-long"),(1,"porch"),(2,"east")} else None)
            for i,cut in enumerate(details,1):
                cid = f"{group}-{name}-{i:02d}"
                if cut[-1]=="door":
                    public = name in {"porch","east"}
                    door(cid, frame, cut, group, public=public, hinge_in=1 if public else -1)
                else:
                    masonry_window(cid,frame,cut,group,special="porch" in name,sources=sources)

    for name,a,b,corners in facade_specs(0):
        panel("plinth-"+name,a,b,18.32,Z[0],THICK,[],"Site",corner=corners,
              mat="stone",sources=("HZ69","R193-GROUND","P277-FIT"),role="foundation")


def floors():
    base = [(0,W,0,D),(R,W,D,N)]
    for j,z in enumerate(Z):
        group = level_group(j)
        rects = base + ([(PX0,PX1,D,PYN)] if j < 2 else [])
        if j == 1:
            rects += [(4.9,PX0,D,11.14),(PX1,43.35,D,11.14)]
        if j == 2:
            rects += [(11.98,PX0,D,10.82),(PX1,31.74,D,10.82)]
        holes = [] if j == 0 else [(x0+1.30,x0+5.58,6.42,9.68) for x0,_ in CORES.values()]
        slab(f"{group}-slab",rects,holes,(z-.245,z),"interior_floor",group,walk="support",
             control=0 if j == 2 else None)


def extrude_outline(vertices, faces, lower, upper):
    n = len(vertices)
    points = [(x,y,lower) for x,y in vertices]+[(x,y,upper) for x,y in vertices]
    sides = [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    return points, [tuple(reversed(f)) for f in faces]+[tuple(j+n for j in f) for f in faces]+sides


def tube_data(path, radius, sides=12):
    """Sweep a closed round section with mitered section planes along the polyline."""
    points = [Vector(v) for v in path]
    direction = [(b-a).normalized() for a,b in zip(points,points[1:])]
    axis = [direction[0]]
    axis.extend((a+b).normalized() for a,b in zip(direction,direction[1:]))
    axis.append(direction[-1])
    seed = Vector((0,1,0))
    if abs(seed.dot(axis[0]))>.93:
        seed = Vector((1,0,0))
    ring = (seed-seed.dot(axis[0])*axis[0]).normalized()
    verts = []
    for i,(p,n) in enumerate(zip(points,axis)):
        ring = (ring-ring.dot(n)*n).normalized()
        other = n.cross(ring)
        if i not in (0,len(points)-1):
            cross = direction[i-1].cross(direction[i])
            k = cross.normalized().cross(n) if cross.length_squared > 1e-10 else ring
            stretch = 1.0 / max(.4,n.dot(direction[i]))
        else:
            k,stretch = ring,1.0
        for j in range(sides):
            angle = 2*math.pi*j/sides
            r = radius*(math.cos(angle)*ring+math.sin(angle)*other)
            verts.append(tuple(p+r+(stretch-1.)*r.dot(k)*k))
    faces = [tuple(reversed(range(sides)))]
    for i in range(len(points)-1):
        a,b = i*sides,(i+1)*sides
        faces.extend((a+j,a+(j+1)%sides,b+(j+1)%sides,b+j) for j in range(sides))
    faces.append(tuple(range(len(verts)-sides,len(verts))))
    return verts,faces


def tube(cid, path, radius, mat, role, group, **opts):
    return mesh(cid,*tube_data(path,radius),mat,role,group,**opts)


def hipped_panel(cid, corners, count, mat):
    a,b,c,d = [Vector(v) for v in corners]
    verts = []
    span = count*6
    steps = 12
    for j in range(steps+1):
        v = j/steps
        for i in range(span+1):
            s = i/span
            p = a.lerp(b,s).lerp(d.lerp(c,s),v)
            p.z += .036 * max(0,math.cos(2*math.pi*s*count))**1.3
            p.z += .012 * abs(math.sin(j*math.pi*.5)) * math.sin(math.pi*s)
            verts.append(tuple(p))
    top_count = len(verts)
    verts += [(x,y,z-.15) for x,y,z in verts]
    faces = []
    stride = span+1
    for j in range(steps):
        for i in range(span):
            k = j*stride+i
            f = (k,k+1,k+1+stride,k+stride)
            faces.extend((f,tuple(top_count+n for n in reversed(f))))
    border = list(range(stride))
    border += [j*stride+span for j in range(1,steps+1)]
    border += [steps*stride+i for i in range(span-1,-1,-1)]
    border += [j*stride for j in range(steps-1,0,-1)]
    faces += [(n,n+top_count,m+top_count,m) for n,m in zip(border,border[1:]+border[:1])]
    if (b-a).cross(d-a).z < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return mesh(cid,verts,faces,mat,"roof","Roof",sources=("ORTHO-277","HZ69","P277-FIT"),
                status="photo_estimated")


def roof_build():
    # Closed ceiling deck receives both hipped sections and the wrapped roof parapets.
    slab("roof-bearing-deck",[(0,W,0,D),(R,W,D,N)],[],(TOP-.118,TOP+.055),
         "roof_membrane","Roof",role="roof",sources=("ORTHO-277","P277-FIT"))
    for label,x0,x1,peak in [("west",-.335,17.13,30.22),("east",32.42,48.79,30.12)]:
        ys,yn = -.32,D+.37
        yy = (ys+yn)*.5
        bottom = TOP+.11
        s0,s1 = (x0,ys,bottom),(x1,ys,bottom)
        n0,n1 = (x0,yn,bottom),(x1,yn,bottom)
        q0,q1 = (x0+1.88,yy,peak),(x1-1.88,yy,peak)
        # The end planes taper to 0.15 m under the ridge cap.
        hipped_panel("roof-"+label+"-south",[s0,s1,q1,q0],round((x1-x0)/.28),"roof_clay")
        hipped_panel("roof-"+label+"-north",[n1,n0,q0,q1],round((x1-x0)/.28),"roof_clay")
        for end,edge,apex in [("west",(n0,s0),q0),("east",(s1,n1),q1)]:
            ap = Vector(apex)
            sign = 1 if end == "east" else -1
            vtip = Vector((0,.075*sign,0))
            hipped_panel("roof-"+label+"-"+end,[*edge,tuple(ap+vtip),tuple(ap-vtip)],30,"roof_clay")
        tube("roof-"+label+"-ridge",[q0,q1],.092,"roof_clay","roof","Roof",sources=("ORTHO-277","P277-FIT"))
        for tag,p,q in [("sw",s0,q0),("nw",n0,q0),("se",s1,q1),("ne",n1,q1)]:
            tube(f"roof-{label}-hip-{tag}",[p,q],.057,"roof_clay","roof","Roof",sources=("ORTHO-277","P277-FIT"))

    box("roof-central-terrace",(17.12,32.45,0,D,TOP+.052,TOP+.125),"roof_membrane","roof","Roof")
    blocks("roof-central-coping",[(17.06,32.44,-.044,.19,TOP+.120,TOP+.45),
                                 (17.06,32.44,D-.16,D+.047,TOP+.120,TOP+.45)],
           "stone","roof","Roof",sources=("ORTHO-277","P277-FIT"))
    box("roof-east-terrace",(R+.010,W,0,N,TOP+.053,TOP+.176),"roof_membrane","roof","Roof",
        sources=("ORTHO-277","P277-FIT"))
    blocks("roof-east-coping",[(R+.02,W+.031,-.045,.19,TOP+.16,TOP+.52),
                               (R-.049,W+.042,N-.21,N+.045,TOP+.16,TOP+.52),
                               (W-.166,W+.049,.19,N-.21,TOP+.16,TOP+.52),
                               (R-.04,R+.16,D+.02,N-.21,TOP+.16,TOP+.52)],
           "stone","roof","Roof",sources=("ORTHO-277","P277-FIT"))
    box("roof-east-joint",(R+.16,W-.167,15.27,15.43,TOP+.169,TOP+.265),
        "render","roof","Roof",sources=("ORTHO-277","P277-FIT"))

    def eave(key,x0,x1,y0,y1,low,high):
        s0,s1=(x0,y1,low),(x1,y1,low)
        b0,b1=(x0,y0,high),(x1,y0,high)
        hipped_panel(key+"-cover",[s1,s0,b0,b1],round((x1-x0)/.226),"roof_glaze")
        box(key+"-soffit",(x0,x1,y1-.56,y1-.018,low-.145,low-.043),"render","soffit","Roof",
            sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
        box(key+"-fascia",(x0,x1,y1-.081,y1-.009,low-.145,low+.007),"wood","trim","Roof",
            sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
        count = round((x1-x0)/.226)
        pitch = (x1-x0)/count
        drips = []
        for i in range(count):
            x = x0+(i+.50)*pitch
            drips.append(tube_data([(x,y1-.016,low+.022),(x,y1+.035,low-.011)],.052,sides=10))
        mesh(key+"-drip-ends",*combine(drips),"roof_glaze","trim","Roof",
             sources=("HZ69","CLINIC-N24","P277-FIT"),status="photo_estimated")

    eave("porch-north-eave",PX0-.54,PX1+.47,D-.046,PYN+.67,26.14,26.60)
    eave("west-balcony-eave",4.7,PX0-.18,10.62,11.44,22.76,23.04)
    eave("east-balcony-eave",PX1+.15,43.57,10.62,11.44,22.76,23.04)
    eave("upper-entry-eave",16.91,26.90,D-.19,D+.31,28.88,29.08)
    # This smaller sidelight eave drains back into the eastern wall rainwater run.
    a,b,c,d = [(W-.01,ENTRY_E_Y-1.50,22.96),(W+.64,ENTRY_E_Y-1.49,22.68),
               (W+.64,ENTRY_E_Y+1.52,22.68),(W-.01,ENTRY_E_Y+1.52,22.96)]
    hipped_panel("east-entry-tiled-eave",[b,c,d,a],13,"roof_glaze")
    box("east-entry-eave-soffit",(W+.018,W+.63,ENTRY_E_Y-1.50,ENTRY_E_Y+1.52,22.52,22.64),
        "render","soffit","Roof",sources=("HZ69","P277-FIT"))


def ring_plate_data(cx,cy,bottom,top,radial,sector=12):
    verts = []
    for h,r in radial:
        z = bottom + (top-bottom)*h
        verts.extend((cx+r*math.cos(2*math.pi*i/sector),cy+r*math.sin(2*math.pi*i/sector),z)
                     for i in range(sector))
    faces = [tuple(reversed(range(sector)))]
    for k in range(len(radial)-1):
        a,b = k*sector,(k+1)*sector
        faces += [(a+j,a+(j+1)%sector,b+(j+1)%sector,b+j) for j in range(sector)]
    faces.append(tuple(range(len(verts)-sector,len(verts))))
    return verts,faces


def balcony_features():
    z = Z[1]
    for label,x0,x1 in [("west",4.92,PX0-.04),("east",PX1+.04,43.31)]:
        y0,y1 = 10.99,11.14
        posts = [x0+i*(x1-x0)/math.ceil((x1-x0)/2.2) for i in range(math.ceil((x1-x0)/2.2)+1)]
        stone = []
        for a,b in zip(posts,posts[1:]):
            for k in range(1,6):
                x = a+(b-a)*k/6
                stone.append(ring_plate_data(x,(y0+y1)/2,z+.102,z+.803,
                    [(0,.084),(.13,.081),(.25,.048),(.45,.071),(.55,.069),(.83,.043),(1,.062)]))
        mesh(f"L2-{label}-balcony-balusters",*combine(stone),"stone","railing","L2",
             walk="obstacle",sources=("CLINIC-N24","HZ69","P277-FIT"),status="photo_estimated")
        blocks(f"L2-{label}-balcony-caps",
               [(x0-.06,x1+.06,y0-.049,y1+.052,z+.803,z+.913),
                (x0-.06,x1+.06,y0-.058,y1+.059,z,z+.106)],
               "stone","railing","L2",walk="obstacle",sources=("CLINIC-N24","HZ69","P277-FIT"))
        blocks(f"L2-{label}-balcony-piers",
               [(x-.109,x+.11,y0-.031,y1+.029,z+.104,z+.804) for x in posts],
               "brick","railing","L2",walk="obstacle",sources=("CLINIC-N24","P277-FIT"))
        for x in (x0,x1):
            box(f"L2-{label}-rail-return-{x:.2f}",(x-.064,x+.064,D,11.013,z+.79,z+.902),
                "stone","railing","L2",walk="obstacle")
        # Fill each return so the side terminates against the wall as a real panel.
        for x in (x0,x1):
            box(f"L2-{label}-end-panel-{x:.2f}",(x-.052,x+.052,D,11.015,z,z+.79),
                "brick","railing","L2",walk="obstacle")

    z = Z[2]
    for label,x0,x1 in [("west",12.01,PX0-.04),("east",PX1+.04,31.70)]:
        # Outer and inner outlines form a connected rectangular panel with an open diamond.
        ornaments = []
        courses = 8
        pitch = (x1-x0)/courses
        for j in range(courses):
            a,b = x0+j*pitch,x0+(j+1)*pitch
            cx,cz = (a+b)/2,z+.49
            outer = [(cx,z+.17),(b,z+.17),(b,cz),(b,z+.81),
                     (cx,z+.81),(a,z+.81),(a,cz),(a,z+.17)]
            q = min(.205,pitch*.34)
            inner = [(cx,cz-q),(cx+q*.5,cz-q*.5),(cx+q,cz),(cx+q*.5,cz+q*.5),
                     (cx,cz+q),(cx-q*.5,cz+q*.5),(cx-q,cz),(cx-q*.5,cz-q*.5)]
            pts = outer+inner
            v = [(x,y,h) for y in (10.63,10.79) for x,h in pts]
            f = []
            for i in range(8):
                k=(i+1)%8
                f += [(i,k,k+8,i+8),(i+16,i+24,k+24,k+16),(i,i+16,k+16,k),(i+8,k+8,k+24,i+24)]
            ornaments.append((v,f))
        mesh(f"L3-{label}-diamond-balcony",*combine(ornaments),"brick","railing","L3",walk="obstacle",
             sources=("HZ69","CLINIC-N24","P277-FIT"),status="photo_estimated")
        blocks(f"L3-{label}-diamond-caps",[(x0-.018,x1+.035,10.61,10.83,z,z+.17),
                (x0-.03,x1+.028,10.61,10.84,z+.81,z+.91)],"stone","railing","L3",walk="obstacle")
        for x in (x0,x1):
            box(f"L3-{label}-diamond-end-{x:.2f}",(x-.055,x+.055,D,10.63,z,z+.91),
                "brick","railing","L3",walk="obstacle")


def text_mesh(cid, body, font, size, transform, group):
    data = bpy.data.curves.new(cid,"FONT")
    data.body, data.size, data.extrude = body,size,.003
    data.align_x = "CENTER"
    if font:
        data.font = font
    ob = bpy.data.objects.new(cid,data)
    GROUPS["Diagnostics"].objects.link(ob)
    bpy.context.view_layer.update()
    geo = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    verts = [transform(tuple(v.co)) for v in geo.vertices]
    faces = [tuple(p.vertices) for p in geo.polygons]
    ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(data)
    return mesh(cid,verts,faces,"sign_ink","sign",group,sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")


def entry_details():
    group = "L1"
    z = Z[0]
    for x,w in [(17.39,.36),(20.15,.38),(23.54,.40),(26.23,.34)]:
        blocks(f"entry-brick-pier-{x:.2f}",[(x-w*.5,x+w*.5,PYN-.020,PYN+.205,z,26.14)],
               "brick","pilaster",group,sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
        blocks(f"entry-pier-shoe-{x:.2f}",[(x-w*.51,x+w*.51,PYN-.024,PYN+.218,z-.185,z+.028)],
               "stone","trim",group,sources=("HZ69","CLINIC-N24","P277-FIT"))
        pier_foot=min(ground_z(u,y) for u in (x-w*.54,x+w*.54) for y in (PYN,PYN+.221))-.074
        box(f"entry-pier-foot-{x:.2f}",(x-w*.54,x+w*.54,PYN-.075,PYN+.222,pier_foot,z-.165),
            "stone","foundation","Site",sources=("HZ69","R193-GROUND","CLINIC-N24","P277-FIT"))
        blocks(f"entry-pier-head-{x:.2f}",[(x-w*.54,x+w*.54,PYN-.044,PYN+.226,26.01,26.14)],
               "brick_detail","trim","L2",sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
        # These short staggered courses give the documented pier return a measurable joint.
        masonry=[]
        count=math.floor((26.10-z)/.071)
        for j in range(count):
            low=z+.014+j*.071
            bounds=[x-w/2,x-w*.19 if j%2 else x+w*.12,x+w/2]
            for left,right in zip(bounds,bounds[1:]):
                masonry.append((left+.0032,right-.0032,PYN+.202,PYN+.216,low,low+.064))
            for edge,sign in [(x-w/2,-1),(x+w/2,1)]:
                ends=sorted((edge-sign*.011,edge+sign*.008))
                masonry.append((*ends,PYN+.011,PYN+.201,low,low+.064))
        blocks(f"entry-pier-masonry-{x:.2f}",masonry,"brick_detail","pilaster",group,
               sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")

    x = ENTRY_X
    box("entry-sign-bracket",(x-1.23,x+1.23,PYN+.004,PYN+.052,22.857,23.414),
        "metal","sign","L1",sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
    box("entry-sign-panel",(x-1.205,x+1.205,PYN+.053,PYN+.089,22.881,23.393),
        "sign","sign","L1",sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
    font = None
    for candidate in (Path("C:/Windows/Fonts/msyh.ttc"),Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")):
        if candidate.is_file():
            font = bpy.data.fonts.load(str(candidate))
            break
    if font:
        text_mesh("entry-name-cn","南校区门诊部",font,.245,
                  lambda p:(x-p[0],PYN+.095+p[2],23.117+p[1]),"L1")
        bpy.data.fonts.remove(font)
    text_mesh("entry-name-en","South Campus Outpatient Clinic",None,.103 if font else .135,
              lambda p:(x-p[0],PYN+.095+p[2],22.974+p[1]),"L1")
    plaque_x=23.55
    box("entry-address-plate",(plaque_x-.129,plaque_x+.129,PYN+.202,PYN+.234,21.35,21.53),
        "sign","sign","L1",sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
    text_mesh("entry-address-277","277",None,.136,
              lambda p:(plaque_x-p[0],PYN+.240+p[2],21.393+p[1]),"L1")

    # Folding grille has a glazed header with a visible scissor lattice.
    grille=[]
    top,bottom=22.792,22.335
    depth=PYN+.011
    span=2.18
    pitch=span/12
    for i in range(12):
        u=ENTRY_X-span/2+i*pitch
        grille.append(tube_data([(u,depth,bottom),(u+pitch,depth,top)],.0105,8))
        grille.append(tube_data([(u,depth-.018,top),(u+pitch,depth-.018,bottom)],.0105,8))
    mesh("entry-folding-grille-transom",*combine(grille),"metal","door","L1",
         sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")
    blocks("entry-folding-grille-guides",
           [(ENTRY_X-span/2,ENTRY_X+span/2,depth-.03,depth+.028,h-.015,h+.014)
            for h in (top,bottom)],"metal","door","L1",
           sources=("CLINIC-N24","P277-FIT"),status="photo_estimated")

    for x in [20.25,23.48]:
        box(f"entry-lantern-back-{x:.2f}",(x-.077,x+.077,PYN+.063,PYN+.218,21.66,22.02),
            "metal","equipment","L1",sources=("CLINIC-N24","P277-FIT"))
        mesh(f"entry-lantern-glass-{x:.2f}",
             *ring_plate_data(x,PYN+.27,21.70,22.009,[(0,.035),(.08,.081),(.78,.069),(1,.026)]),
             "glass","equipment","L1",sources=("CLINIC-N24","P277-FIT"))


def services():
    # Condenser feet sit on steel brackets. Pipes have continuous sections and clip back to brick.
    for face,a,b,positions in [
        ("south",(0,0),(W,0),[(5.9,1),(12.25,2),(22.75,1),(33.15,1),(41.1,2),(52.05,1)]),
        ("east",(W,0),(W,N),[(7.05,1),(10.1,2),(23.6,1)]),
        ("court",(R,N),(R,D),[(7.0,1),(13.75,2)]),
    ]:
        _,frame = edge_basis(a,b)
        for i,(u,lev) in enumerate(positions,1):
            z = Z[lev]+.37
            group = level_group(lev)
            cid=f"{face}-condenser-{i}"
            blocks(cid,[(u-.45,u+.45,-.433,-.111,z,z+.58)],"equipment","equipment",group,
                   transform=frame,sources=("HZ69","P277-FIT"))
            vents = [(u-.36,u+.36,-.456,-.431,z+.072+j*.053,z+.082+j*.053) for j in range(9)]
            blocks(cid+"-grille",vents,"metal","equipment",group,transform=frame)
            brackets = [(p-.035,p+.035,-.48,-.006,z-.065,z+.018) for p in (u-.32,u+.32)]
            brackets += [(p-.042,p+.042,-.098,.014,z-.30,z+.08) for p in (u-.32,u+.32)]
            blocks(cid+"-brackets",brackets,"metal","equipment",group,transform=frame)

    for label,x,y,offset in [("s19",17.20,-.108,-1),("s34",32.45,-.108,-1),
                              ("s49",48.27,-.108,-1),("north05",4.55,D+.105,1),
                              ("north44",44.7,D+.111,1)]:
        z=ground_z(x,y)
        lead = -1. if y<0 else 1.
        path = [(x,y+.23*lead,TOP+.025),(x,y+.145*lead,TOP-.12),(x,y,TOP-.28),
                (x,y,z+.48),(x,y+.07*lead,z+.32),(x,y+.21*lead,z+.21)]
        tube("rainwater-"+label,path,.044,"metal","drain","Roof",sources=("HZ69","P277-FIT"))
        clips = [(x-.064,x+.064,min(y,y-.12*lead),max(y,y-.12*lead),h-.028,h+.028)
                 for h in [20.54,22.95,25.53,27.89]]
        blocks("rainwater-"+label+"-clips",clips,"metal","drain","Roof",sources=("HZ69","P277-FIT"))


def route(cid, level, points, clearance=.22):
    PATHS.append({"id":cid,"level":level,"clearance_m":clearance,
                  "points":[[round(v,6) for v in world(p)] for p in points]})


def trace_core(core, j):
    x,_ = CORES[core]
    xa,xb = x+1.30,x+4.12
    xlanding = xb+.72
    yl,yh = 7.20,8.88
    a,b = Z[j:j+2]
    run,step = (xb-xa)/10,(b-a)/20
    mid = (a+b)/2
    points = [(x+.70,yl,a)]
    points += [(xa+(i+.5)*run,yl,a+(i+1)*step) for i in range(10)]
    points += [(xlanding,yl,mid),(xlanding,yh,mid)]
    points += [(xb-(i+.5)*run,yh,mid+(i+1)*step) for i in range(10)]
    points += [(x+.70,yh,b)]
    return points


def flight_data(x0,x1,y0,y1,base,end):
    run,rise = (x1-x0)/10,(end-base)/10
    outline = [(x0,base-.27)]
    for i in range(10):
        outline.extend(((x0+i*run,base+(i+1)*rise),(x0+(i+1)*run,base+(i+1)*rise)))
    outline.append((x1,end-.27))
    n = len(outline)
    verts = [(x,y,z) for y in (y0,y1) for x,z in outline]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    if run<0:
        faces=[tuple(reversed(f)) for f in faces]
    return verts,faces


def stairs():
    for core,(x,_) in CORES.items():
        xa,xb = x+1.30,x+4.12
        for j in range(2):
            group, upper = level_group(j),level_group(j+1)
            a,b = Z[j:j+2]
            mid = (a+b)/2
            label=f"{group}-{upper}-{core}"
            mesh(label+"-lower",*flight_data(xa,xb,6.43,7.98,a,mid),"stone","stair",group,walk="support")
            mesh(label+"-upper",*flight_data(xb,xa,8.16,9.67,mid,b),"stone","stair",group,walk="support")
            box(label+"-landing",(xb,x+5.58,6.425,9.68,mid-.225,mid),
                "stone","stair",group,walk="support")
            # Guard rail lies along the well. The swept post sockets enter the tread surfaces.
            incline = [((xa+.12,8.015,a+(mid-a)/10),(xb-.1,8.015,mid)),
                       ((xb-.12,8.10,mid+(b-mid)/10),(xa+.10,8.10,b))]
            for k,(start,end) in enumerate(incline,1):
                sx,y,sz=start
                ex,_,ez=end
                steps = []
                for i in (0,3,6,9):
                    t=i/9.
                    px = sx+(ex-sx)*t
                    travelled = px-xa if k == 1 else xb-px
                    tread = 1 + min(9,max(0,int(travelled/((xb-xa)/10))))
                    bottom,top = (a,mid) if k == 1 else (mid,b)
                    h=bottom+tread*(top-bottom)/10
                    post_y=7.945 if k==1 else 8.215
                    top=sz+(ez-sz)*t+.91
                    steps.append(tube_data([(px,post_y,h-.031),(px,post_y,top-.11),(px,y,top)],.023))
                mesh(label+f"-posts-{k}",*combine(steps),"metal","railing",group,walk="obstacle")
                runout = math.copysign(.055,ex-sx)
                tube(label+f"-rail-{k}",[(sx-runout,y,sz+.91),(sx,y,sz+.91),(ex,y,ez+.91),(ex+runout,y,ez+.91)],
                     .031,"metal","railing",group,walk="obstacle")
            # Closed upper guard runs along the corridor-side edge of each open shaft.
            for y in (6.39,9.72):
                side = f"{label}-edge-{y:.2f}"
                blocks(side+"-posts",[(u-.024,u+.024,y-.024,y+.024,b,b+.91)
                                      for u in [xa+.02,xa+1.04,xa+2.04,xa+3.05,xa+4.22]],
                       "metal","railing",upper,walk="obstacle")
                box(side+"-rail",(xa-.03,x+5.58,y-.023,y+.023,b+.88,b+.933),
                    "metal","railing",upper,walk="obstacle")
            box(label+"-far-guard",(x+5.58,x+5.63,6.39,9.72,b+.84,b+.91),
                "metal","railing",upper,walk="obstacle")
            blocks(label+"-far-guard-posts",[(x+5.60,x+5.65,y-.024,y+.024,b,b+.872) for y in [6.4,7.28,8.33,9.71]],
                   "metal","railing",upper,walk="obstacle")


def site_strip():
    verts, faces = [], []
    poly = PROJECTING
    contacts = {0: [(6., "south-west"),(44.0,"south-east")],
                1: [(8.2,"east-side")],2: [(5.9,"north-wing")],
                3: [(6.7,"inner-east-wing")],4: [(10.8,"north-east-main")],
                8: [(7.1,"north-west-main")],9: [(5.8,"west-side")]}
    for i,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1])):
        length, frame = edge_basis(a,b)
        start = turn(poly[i-1],a,b)
        end = turn(a,b,poly[(i+2)%len(poly)])
        samples = sorted({*(length*j/math.ceil(length/.82) for j in range(math.ceil(length/.82)+1)),
                          *(u for u,_ in contacts.get(i,[]))})
        base = len(verts)
        if i == 6:
            # The north door has its own approach. Split the drainage band at the door and treads.
            gap_lo, gap_hi = PX1-ENTRY_X-1.64,PX1-ENTRY_X+1.64
            samples = sorted(set(samples+[gap_lo,gap_hi]))
        elif i == 1:
            gap_lo,gap_hi = ENTRY_E_Y-1.32,ENTRY_E_Y+1.32
            samples = sorted(set(samples+[gap_lo,gap_hi]))
        else:
            gap_lo=gap_hi=-1.
        for j,u in enumerate(samples):
            for d in (-.015,-.61):
                adjusted=u+start*d if j==0 else u-end*d if j+1==len(samples) else u
                x,y,_=frame((adjusted,d,0.))
                displacement=.011 if d==-.015 else .003
                verts.append((x,y,ground_z(x,y)+displacement))
        for j,(u0,u1) in enumerate(zip(samples,samples[1:])):
            if gap_lo < (u0+u1)/2 < gap_hi:
                continue
            k=base+2*j
            faces.extend(((k,k+1,k+3),(k,k+3,k+2)))
        for u,key in contacts.get(i,[]):
            j=samples.index(u)
            inside,outside=(Vector(p) for p in verts[base+2*j:base+2*j+2])
            xyz=inside.lerp(outside,.79)
            CONTACTS.append({"id":key,"xyz":list(world(xyz))})
    result=mesh("wall-foot-sampled-drainage-strip",verts,faces,"paving","site","Site",walk="support",
        sources=("R193-GROUND","P277-FIT"),status="photo_estimated")
    result["integration_hint"]="Optional narrow drainage strip sampled at R19.3 exterior ground. Retain steps and apron at doors."


def exterior_steps():
    site_strip()
    # Width tapers to the campus walk at its last 0.6 m.
    x=ENTRY_X
    apron_stations=[(14.96,1.00),(14.66,1.11),(14.18,1.41),(13.56,1.62)]
    va=[]
    for y,w in apron_stations:
        for dx in (-w,0,w):
            z=ground_z(x+dx,y)+.012
            va.append((x+dx,y,z))
    fa=[]
    for i in range(len(apron_stations)-1):
        for j in range(2):
            k=i*3+j
            fa.extend(((k,k+3,k+4),(k,k+4,k+1)))
    mesh("north-entry-approach",va,fa,"paving","site","Site",walk="support",
         sources=("R193-GROUND","P277-FIT"),status="photo_estimated")
    steps=[(13.22,13.56,19.55),(12.88,13.22,19.695),(PYN,12.88,Z[0])]
    for i,(y0,y1,top) in enumerate(steps,1):
        bottom=min(ground_z(x+dx,y) for dx in (-1.62,0.,1.62) for y in (y0,y1))-.092
        box(f"north-entry-step-{i}",(x-1.62,x+1.62,y0,y1,bottom,top),"stone","stair","Site",
            walk="support",sources=("R193-GROUND","CLINIC-N24","P277-FIT"),control=4 if i==3 else None)
    path=[va[1],va[4],va[7],va[10]]
    path += [(x,(a+b)/2,z) for a,b,z in steps]
    path += [(x,PYN-.54,Z[0]),(x,ROUTE_Y,Z[0])]
    CONTACTS.append({"id":"main-entry","xyz":list(world(path[4]))})
    CONTACTS.append({"id":"north-approach-road-joint","xyz":list(world(path[0]))})
    for key,adj in [("left",-1.55),("right",1.55)]:
        pts=[(x+adj,13.47,20.45),(x+adj,12.64,20.74),(x+adj,11.51,20.74)]
        tube("north-entry-handrail-"+key,pts,.026,"metal","railing","Site",walk="obstacle")
        posts=[tube_data([(x+adj,y,ground-.034),(x+adj,y,z)],.022) for (_,y,z),ground in zip(pts,[19.55,Z[0],Z[0]])]
        mesh("north-entry-handrail-posts-"+key,*combine(posts),"metal","railing","Site",walk="obstacle")

    y=ENTRY_E_Y
    outer=W+3.04
    start=ground_z(outer,y)
    count=math.ceil((Z[0]-start)/.165)
    landing=1.27
    pitch=(outer-W-landing)/(count-1)
    east_path=[]
    rise=(Z[0]-start)/count
    for i in range(count):
        x1=outer-i*pitch
        x0=x1-pitch if i < count-1 else W
        bottom=min(ground_z(x,y+dy) for x in (x0,x1) for dy in (-1.31,0.,1.31))-.10
        top=start+(i+1)*rise
        box(f"east-entry-step-{i+1}",(x0,x1,y-1.32,y+1.32,bottom,top),"stone","stair","Site",
            walk="support",sources=("R193-GROUND","HZ69","P277-FIT"))
        east_path.append(((x0+x1)/2,y,top))
    ea=[]
    for x in (outer,outer+.58,outer+1.14):
        ea.extend((x,y+dy,ground_z(x,y+dy)+.012) for dy in (-1.32,0,1.32))
    faces=[]
    for i in range(2):
        for j in range(2):
            k=i*3+j
            faces.extend(((k,k+3,k+4),(k,k+4,k+1)))
    mesh("east-entry-approach",ea,faces,"paving","site","Site",walk="support",
         sources=("R193-GROUND","P277-FIT"),status="photo_estimated")

    CONTACTS.append({"id":"east-entry","xyz":list(world(east_path[-1]))})
    first=Vector(ea[7]).lerp(Vector(ea[4]),.045)
    route("east-door-approach","L1",[first,ea[4],ea[1]]+east_path+[(W-.51,y,Z[0]),((XW+XE)/2,y,Z[0])])
    return path


def circulation(entry_path):
    route("campus-north-entry-L1","L1",entry_path)
    for core,(x,_) in CORES.items():
        for level in (1,2):
            points=entry_path+[(x+.70,ROUTE_Y,Z[0])]
            for j in range(level):
                points += trace_core(core,j)
            points += [(x+.70,ROUTE_Y,Z[level]),(x-1.24 if core=="east" else x+8.2,ROUTE_Y,Z[level])]
            route(f"campus-north-{core}-stair-L{level+1}",level_group(level),points)


def manifest():
    notes = {
        "part_id":PART,"entity_id":ENTITY,"geometry_revision":REVISION,
        "display_revision":DESIGN,"scene":SCENE.name,"collection":"Campus_Model",
        "name":"南校园校医院（277 号）","status":"submitted_white_model",
        "coordinate_reference":CAMPUS["coordinates"],
        "local_transform":{"origin_xy_m":[OX,OY],"local_east_xy":[UX,UY],"local_north_xy":[-UY,UX]},
        "frozen_plan_xy":CAMPUS["frozen_plan"]["coordinates"][0],
        "display_footprint_xy":[list(world((x,y,0.))[:2]) for x,y in PROJECTING+[PROJECTING[0]]],
        "levels":[{"id":level_group(i),"floor_z_m":z,"state":"inferred",
                   "source_ids":["CLINIC-N24","HZ69","R193-GROUND","P277-FIT"]} for i,z in enumerate(Z)],
        "rooms":ROOMS,"room_access":ROOM_ACCESS,"paths":PATHS,"site_contacts":CONTACTS,
        "control_points":CONTROL,"doors":PORTALS,
        "entries":{
            "north":{"xyz":list(world((ENTRY_X,PYN,Z[0]))),"axis_xy":[-UY,UX],"role":"main",
                     "road_connection_xyz":PATHS[1]["points"][0],"state":"photo_estimated"},
            "east":{"xyz":list(world((W,ENTRY_E_Y,Z[0]))),"axis_xy":[UX,UY],"role":"secondary","state":"inferred"}},
        "materials":{k:m.name for k,m in MATERIALS.items()},
        "roof":{"terrace_top_m":TOP+.176,"east_and_west_ridge_z_m":[30.12,30.22],"state":"photo_estimated"},
        "source_input_sha256":{"site_context.npz":hashlib.sha256((ROOT/"site_context.npz").read_bytes()).hexdigest()},
    }
    (ROOT/"model.json").write_text(json.dumps(notes,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def choose_camera():
    data = bpy.data.cameras.new("初始北向白模")
    ob = bpy.data.objects.new(data.name,data)
    GROUPS["Diagnostics"].objects.link(ob)
    ob.location = world((23.,84.,50.))
    target = Vector(world((29.,8.,24.)))
    ob.rotation_euler = (target-ob.location).to_track_quat("-Z","Y").to_euler()
    data.type, data.ortho_scale = "ORTHO",69
    SCENE.camera = ob
    SCENE.render.engine = "BLENDER_WORKBENCH"
    shading = SCENE.display.shading
    shading.light = "STUDIO"
    shading.background_type = "WORLD"
    shading.color_type = "MATERIAL"
    shading.show_shadows = True
    shading.show_cavity = True
    shading.cavity_type = "BOTH"
    shading.show_specular_highlight = True
    shading.show_object_outline = False
    SCENE.render.resolution_x,SCENE.render.resolution_y = 1400,900
    SCENE.render.image_settings.file_format = "PNG"


def main():
    init()
    floors()
    exterior_shell()
    roof_build()
    balcony_features()
    entry_details()
    services()
    stairs()
    entry_path=exterior_steps()
    circulation(entry_path)
    from clinical124 import fitout
    fitout()
    choose_camera()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
    manifest()
    print(f"{len(OBJECTS)} objects, {len(ROOMS)} rooms, {len(PATHS)} routes",flush=True)


if __name__ == "__main__":
    sys.modules["build124"] = sys.modules[__name__]
    main()
