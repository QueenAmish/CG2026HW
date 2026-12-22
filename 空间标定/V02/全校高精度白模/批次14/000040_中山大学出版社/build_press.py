"""Build SYSU south-campus building 343 from the frozen local input.

Blender -b -t 6 -P build_press.py
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parent
INPUT = json.loads((ROOT / "campus_input.json").read_text(encoding="utf-8"))
with gzip.open(ROOT / "terrain_input.json.gz", "rt", encoding="utf-8") as stream:
    TERRAIN = json.load(stream)

ORIGIN, EAST_CORNER, _, NORTH_CORNER = map(Vector, INPUT["frozen_plan"]["coordinates"][0][:4])
U = (EAST_CORNER - ORIGIN).normalized()
V = Vector((-U.y, U.x))
L = (EAST_CORNER - ORIGIN).length
W = (NORTH_CORNER - ORIGIN).dot(V)
MID = L / 2
PART = INPUT["part_id"]
FROZEN = INPUT["frozen_source_ids"][2]
SITE = INPUT["frozen_source_ids"][3]
FLOORS = {"B1": 15.93, "L1": 18.82, "L2": 22.08}
EAVE = 24.99
RIDGE = 26.86
T = .34
C_SE = (L, 0, FLOORS["L1"])
C_NW = (0, W, FLOORS["L1"])
C_NE = (L, W, FLOORS["L2"])
SCENE_NAME = "SYSU 343 | University Press"
SITE_EXTENT = (-10.8, L + 3.85, -7.6, W + 4.25)


def world(point):
    x, y, z = point
    v = ORIGIN + x * U + y * V
    return (v.x, v.y, z)


def local(point):
    x, y, z = point
    p = Vector((x, y)) - ORIGIN
    return (p.dot(U), p.dot(V), z)


NATIVE = [tuple(local(TERRAIN["vertices"][i]) for i in face) for face in TERRAIN["faces"]]


def ground(x, y):
    for a, b, c in NATIVE:
        ux, uy = b[0]-a[0], b[1]-a[1]
        vx, vy = c[0]-a[0], c[1]-a[1]
        det = ux*vy - uy*vx
        if abs(det) < 1e-9:
            continue
        s = ((x-a[0])*vy-(y-a[1])*vx)/det
        t = (ux*(y-a[1])-uy*(x-a[0]))/det
        if s >= -1e-8 and t >= -1e-8 and s+t <= 1+1e-8:
            return a[2] + s*(b[2]-a[2]) + t*(c[2]-a[2])
    raise ValueError(f"Point {(x, y)} is outside frozen terrain")


def clip(poly, axis, bound, sign):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ap = sign * (a[axis] - bound)
        bp = sign * (b[axis] - bound)
        if ap >= -1e-9:
            result.append(a)
        if (ap > 1e-9 and bp < -1e-9) or (ap < -1e-9 and bp > 1e-9):
            f = ap / (ap - bp)
            result.append(tuple(v + f*(w-v) for v, w in zip(a, b)))
    return result


def clipped_faces(bounds):
    x0, x1, y0, y1 = bounds
    for face in NATIVE:
        poly = list(face)
        for axis, bound, sign in ((0,x0,1), (0,x1,-1), (1,y0,1), (1,y1,-1)):
            poly = clip(poly, axis, bound, sign)
            if not poly:
                break
        if len(poly) > 2:
            area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
            if abs(area) > 1e-8:
                yield poly if area > 0 else poly[::-1]


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = SCENE_NAME
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"
scene.unit_settings.scale_length = 1
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.world = bpy.data.worlds.new("Campus display")
scene.world.color = (.8, .8, .8)
scene["part_id"] = PART
scene["world_origin_json"] = json.dumps(INPUT["coordinates"], ensure_ascii=False)


def collection(name, parent):
    group = bpy.data.collections.new(name)
    parent.children.link(group)
    return group


campus = collection("Campus_Model", scene.collection)
shell = collection("343 | historic envelope", campus)
roofs = collection("343 | roof and rainwater", campus)
site_group = collection("343 | display ground and footway", campus)
entry_group = collection("343 | south entrance", campus)
stairs = collection("343 | stair and landings", campus)
interiors = {k: collection(f"343 | {k} — publishing rooms", campus) for k in FLOORS}
diagnostics = collection("Review | frozen surroundings and comparisons", scene.collection)

MATERIALS = {}
MAT_RGB = {
    "wall": (.76,.75,.72), "brick": (.82,.81,.78), "joint": (.70,.69,.66),
    "trim": (.91,.90,.87), "base": (.65,.65,.62), "roof": (.58,.59,.59),
    "tile": (.67,.67,.66), "ridge": (.80,.79,.76), "wood": (.58,.57,.54),
    "glass": (.36,.39,.40), "metal": (.43,.44,.42), "floor": (.78,.77,.73),
    "paper": (.91,.90,.87), "paper2": (.75,.74,.69), "black": (.31,.32,.32),
    "outdoor": (.67,.68,.64), "path": (.79,.80,.77), "plant": (.63,.65,.61),
    "origin": (.34,.42,.47), "display": (.86,.85,.82),
}
for label, rgb in MAT_RGB.items():
    mat = bpy.data.materials.new(label)
    mat.diffuse_color = (*rgb, 1)
    MATERIALS[label] = mat


COMPONENTS = {}
ROOM_FIXTURES = {}


class Shape:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def surface(self, points, material):
        start = len(self.vertices)
        self.vertices.extend(points)
        self.faces.append(tuple(range(start, len(self.vertices))))
        self.materials.append(material)

    def solid(self, a, b, material):
        start = len(self.vertices)
        self.vertices.extend(a+b)
        n = len(a)
        self.faces.append(tuple(start+i for i in reversed(range(n))))
        self.faces.append(tuple(start+n+i for i in range(n)))
        self.materials.extend((material, material))
        for i in range(n):
            j=(i+1)%n
            self.faces.append((start+i,start+j,start+n+j,start+n+i))
            self.materials.append(material)

    def box(self, x0, x1, y0, y1, z0, z1, material):
        if x1-x0 < 1e-6 or y1-y0 < 1e-6 or z1-z0 < 1e-6:
            return
        self.solid([(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0)],
                   [(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], material)

    def pipe(self, start, end, radius, material, sides=10, end_radius=None):
        a, b = Vector(start), Vector(end)
        d = (b-a).normalized()
        if not d.length:
            return
        u = d.cross(Vector((0,0,1)))
        if u.length < .01:
            u = d.cross(Vector((0,1,0)))
        u.normalize()
        v = d.cross(u)
        points = [u*math.cos(2*math.pi*i/sides)+v*math.sin(2*math.pi*i/sides) for i in range(sides)]
        self.solid([tuple(a+w*radius) for w in points],
                   [tuple(b+w*(end_radius if end_radius is not None else radius)) for w in points],material)

    def emit(self, ident, label, group, role=None, walk=None, room=None, level=None, state="inferred",
             sources=("PRESS-DESIGN",), weld=False):
        assert self.faces, ident
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata([world(point) for point in self.vertices],[],self.faces)
        mats = dict.fromkeys(self.materials)
        for material in mats:
            mats[material] = len(mesh.materials)
            mesh.materials.append(MATERIALS[material])
        for poly, material in zip(mesh.polygons, self.materials):
            poly.material_index = mats[material]
        mesh.update()
        if weld:
            import bmesh
            bm=bmesh.new()
            bm.from_mesh(mesh)
            bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=.00004)
            bm.to_mesh(mesh)
            bm.free()
            mesh.update()
        obj = bpy.data.objects.new(label, mesh)
        group.objects.link(obj)
        if role:
            assert ident not in COMPONENTS, ident
            COMPONENTS[ident] = (obj, self.vertices)
            obj["part_id"] = PART
            obj["entity_id"] = INPUT["entity_id"]
            obj["geometry_revision"] = INPUT["geometry_revision"]
            obj["component_id"] = ident
            obj["role"] = role
            obj["evidence_state"] = state
            obj["source_ids_json"] = json.dumps(sources, ensure_ascii=False)
            if walk:
                obj["walk_role"] = walk
            if room:
                obj["room_id"] = room
                ROOM_FIXTURES.setdefault(room, []).append(ident)
        if level:
            obj["level_id"] = level
        return obj


def block(ident, label, bounds, material, group, **tags):
    shape = Shape()
    shape.box(*bounds, material)
    return shape.emit(ident, label, group, **tags)


# Wall profiles use a tangent coordinate s and inward normal n.
def direction(side, s, n, z):
    if side == "S":
        return (s,n,z)
    if side == "N":
        return (L-s,W-n,z)
    if side == "E":
        return (L-n,s,z)
    return (n,W-s,z)


def wall_band(shape, side, s0, s1, n0, n1, z0, z1, material, upper0=None, upper1=None):
    if s1-s0 < 1e-7 or z1-z0 < 1e-7:
        return
    high0 = z1 if upper0 is None else upper0
    high1 = z1 if upper1 is None else upper1
    corners=((s0,z0),(s1,z0),(s1,high1),(s0,high0))
    shape.solid([direction(side,s,n1,z) for s,z in corners],
                [direction(side,s,n0,z) for s,z in corners],material)


def from_bottom(shape, side, s0, s1, n0, n1, a, b, top, material):
    corners=((s0,a),(s1,b),(s1,top),(s0,top))
    shape.solid([direction(side,s,n1,z) for s,z in corners],
                [direction(side,s,n0,z) for s,z in corners],material)


def opening(center, width, bottom, top, kind="window", curve=0):
    return (center-width/2,center+width/2,bottom,top,kind,curve)


OPENINGS = {}
z = FLOORS["L1"]
OPENINGS["L1","S"] = [opening(x,1.24,z+.86,z+2.42,curve=.13) for x in (1.36,3.38,5.40,11.86,13.88,15.9)]
OPENINGS["L1","S"].append(opening(MID,1.65,z,z+2.49,"entry",.08))
z = FLOORS["L2"]
OPENINGS["L2","S"] = [opening(x,1.23 if abs(x-MID)>2 else 1.45,z+.79,z+2.40)
                       for x in (1.36,3.38,5.40,MID,11.86,13.88,15.90)]
for lev in ("L1","L2"):
    z=FLOORS[lev]
    OPENINGS[lev,"N"] = [opening(L-x,.94 if 3.2<x<8.75 else 1.06,z+.98,z+2.40)
                         for x in (1.35,2.61,4.52,6.41,9.96,12.05,14.07,16.0)]
    OPENINGS[lev,"E"] = [opening(y,1.08,z+.98,z+2.42) for y in (1.72,5.81)]
    OPENINGS[lev,"W"] = [opening(W-1.58,1.12,z+.87,z+2.43),
                         opening(W-6.07,.79,z+1.34 if lev=="L1" else z+1.04,z+2.44)]
OPENINGS["B1","N"] = [opening(L-x,.78,17.53,18.06,"louver") for x in (1.29,9.97,13.18)]
OPENINGS["B1","W"] = [opening(W-6.15,.72,17.56,18.09,"louver")]


def arch_line(a,b,top,rise):
    count = 10 if rise else 1
    return [(a+(b-a)*i/count,top-rise*((2*i/count-1)**2)) for i in range(count+1)]


def build_wall(lev, side, bottom, top):
    high = lev != "B1"
    openings = sorted(OPENINGS.get((lev,side),[]))
    a,b = (0,L) if side in ("S","N") else (T,W-T)
    wall=Shape()
    cursor=a
    for lo,hi,sill,head,kind,rise in openings:
        wall_band(wall,side,cursor,lo,0,T,bottom,top,"wall" if high else "base")
        wall_band(wall,side,lo,hi,0,T,bottom,sill,"wall" if high else "base")
        contour=arch_line(lo,hi,head,rise)
        for (x0,z0),(x1,z1) in zip(contour,contour[1:]):
            from_bottom(wall,side,x0,x1,0,T,z0,z1,top,"wall" if high else "base")
        cursor=hi
    wall_band(wall,side,cursor,b,0,T,bottom,top,"wall" if high else "base")
    wall.emit(f"envelope-{lev}-{side}",f"{lev} {side} | masonry wall with through-openings",shell,
              role="wall",walk="obstacle",level=lev,sources=(FROZEN,"PRESS-DESIGN"))

    if high:
        bricks=Shape()
        # Historical masonry is represented by shallow real joints in the editable veneer.
        for row in range(math.floor((top-bottom)/.090)):
            z0=bottom+.012+.090*row
            z1=min(top-.008,z0+.077)
            step=.289
            for j in range(math.ceil((b-a)/step)+1):
                lo=max(a+.008,a+j*step-(.5*step if row%2 else 0)+.006)
                hi=min(b-.008,a+(j+1)*step-(.5*step if row%2 else 0)-.006)
                spans=[(lo,hi)]
                for d,e,low,cap,kind,rise in openings:
                    if z1 <= low or z0 >= cap:
                        continue
                    next_spans=[]
                    for s,t in spans:
                        if t <= d or s >= e:
                            next_spans.append((s,t))
                        else:
                            next_spans.extend([(s,min(t,d)),(max(s,e),t)])
                    spans=next_spans
                for s,t in spans:
                    wall_band(bricks,side,s,t,-.014,.007,z0,z1,"brick")
        bricks.emit(f"brickwork-{lev}-{side}",f"{lev} {side} | exposed brickwork joints",shell,
                    role="wall_detail",level=lev,sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))

    for index, spec in enumerate(openings,1):
        lo,hi,sill,head,kind,rise=spec
        make_opening(f"{lev}-{side}-{index:02}", lev, side, lo,hi,sill,head,kind,rise)


def make_opening(tag, lev, side, lo, hi, sill, head, kind, rise):
    if kind == "entry":
        south_door(tag, lo, hi, sill, head, rise)
        return
    window=Shape()
    width=hi-lo
    center=(lo+hi)/2
    if kind == "louver":
        for u in (lo,hi-.052):
            wall_band(window,side,u,u+.052,.06,.20,sill,head,"trim")
        for z in (sill,head-.065):
            wall_band(window,side,lo,hi,.06,.20,z,z+.065,"trim")
        for j in range(5):
            z=sill+.082+j*(head-sill-.148)/5
            corners=((z-.014,.091),(z+.030,.091),(z+.080,.175),(z+.031,.175))
            window.solid([direction(side,lo+.045,n,h) for h,n in corners],
                         [direction(side,hi-.045,n,h) for h,n in corners],"metal")
        window.emit(f"louver-{tag}",f"{tag} | ventilated plinth opening",shell,role="window",level=lev,
                    sources=("PRESS-ORAL","PRESS-DESIGN"))
        return
    wall_band(window,side,lo-.095,hi+.095,-.122,.244,sill-.076,sill,"trim")
    wall_band(window,side,lo-.062,hi+.062,-.088,.19,sill-.111,sill-.076,"base")
    for u in (lo,hi-.069):
        wall_band(window,side,u,u+.069,.102,.179,sill,head-rise,"wood")
    for z in (sill+.02, sill+(head-sill)*.62):
        wall_band(window,side,lo,hi,.105,.176,z,z+.064,"wood")
    wall_band(window,side,center-.029,center+.029,.102,.177,sill,head-.028,"wood")
    for u in (lo+width*.25,lo+width*.75):
        wall_band(window,side,u-.014,u+.014,.106,.175,sill+.05,sill+(head-sill)*.62,"wood")
    outline=arch_line(lo,hi,head,rise)
    for (a,z0),(b,z1) in zip(outline,outline[1:]):
        corners=((a,z0-.067),(b,z1-.067),(b,z1),(a,z0))
        window.solid([direction(side,s,.185,z) for s,z in corners],
                     [direction(side,s,.103,z) for s,z in corners],"wood")
        corners=((a,z0),(b,z1),(b,z1+.132),(a,z0+.132))
        window.solid([direction(side,s,.016,z) for s,z in corners],
                     [direction(side,s,-.052,z) for s,z in corners],"trim" if rise else "brick")
        wall_band(window,side,a,b,.145,.159,sill+.079,min(z0,z1)-.034,"glass")
    window.emit(f"window-{tag}",f"{tag} | stone sill, jamb, casement and fanlight",shell,
                role="window",level=lev,sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))


def south_door(tag, lo, hi, sill, head, rise):
    door=Shape()
    for u in (lo-.085,hi):
        wall_band(door,"S",u,u+.085,-.057,.222,sill,head-rise,"trim")
    for u in (lo,hi-.057):
        wall_band(door,"S",u,u+.057,.10,.252,sill,head-rise,"wood")
    curve=arch_line(lo,hi,head,rise)
    for (a,z0),(b,z1) in zip(curve,curve[1:]):
        roof_profile=((a,z0),(b,z1),(b,z1+.163),(a,z0+.163))
        door.solid([direction("S",s,.058,z) for s,z in roof_profile],
                   [direction("S",s,-.079,z) for s,z in roof_profile],"trim")
        glass_profile=((a,head-.319),(b,head-.319),(b,z1-.027),(a,z0-.027))
        door.solid([direction("S",s,.174,z) for s,z in glass_profile],
                   [direction("S",s,.150,z) for s,z in glass_profile],"glass")
        curved_frame=((a,z0-.061),(b,z1-.061),(b,z1),(a,z0))
        door.solid([direction("S",s,.207,z) for s,z in curved_frame],
                   [direction("S",s,.104,z) for s,z in curved_frame],"wood")
    wall_band(door,"S",lo,hi,.101,.206,head-.387,head-.318,"wood")
    door.emit(f"door-frame-{tag}","South entrance | masonry reveal and glazed transom",entry_group,
              role="door_frame",walk="obstacle",level="L1",sources=("PRESS-HISTORY","PRESS-DESIGN"))
    leaf_width=(hi-lo)/2-.070
    for sign,hinge,letter in ((1,lo+.065,"west"),(-1,hi-.065,"east")):
        leaf=Shape()
        hinge_y=.215
        angle=math.radians(92)
        def position(s,n,z):
            return (hinge+sign*s*math.cos(angle)-n*math.sin(angle),
                    hinge_y+s*math.sin(angle)+sign*n*math.cos(angle),z)
        def part(a,b,c,d,material,thick=.024):
            outline=((a,c),(b,c),(b,d),(a,d))
            leaf.solid([position(s,-thick,z) for s,z in outline],
                       [position(s,thick,z) for s,z in outline],material)
        for a in (0,leaf_width-.079):
            part(a,a+.079,sill+.015,head-.397,"wood")
        for a,b in ((sill+.018,sill+.133),(sill+.94,sill+1.05),(head-.507,head-.397)):
            part(0,leaf_width,a,b,"wood")
        part(.060,leaf_width-.055,sill+.108,sill+.963,"wall",.018)
        part(.065,leaf_width-.062,sill+1.025,head-.469,"glass",.010)
        part(leaf_width*.49,leaf_width*.53,sill+1.01,head-.461,"wood")
        a=position(leaf_width-.14,-.065,sill+1.065)
        b=position(leaf_width-.14,-.065,sill+1.165)
        leaf.pipe(a,b,.019,"metal")
        leaf.emit(f"entry-leaf-{letter}",f"South entrance | {letter} open leaf",entry_group,role="door",
                  walk="obstacle",level="L1",sources=("PRESS-HISTORY","PRESS-DESIGN"))


for level, bottom, top in (("B1",FLOORS["B1"]-.29,FLOORS["L1"]),
                           ("L1",FLOORS["L1"],FLOORS["L2"]),
                           ("L2",FLOORS["L2"],EAVE+.213)):
    for side in ("S","E","N","W"):
        build_wall(level,side,bottom,top)

# Wall-head and plinth junctions, eaves cornice, brick pilasters, roof fall pipes.
BASE = FLOORS["L1"]
for side in ("S","N","E","W"):
    length=L if side in ("S","N") else W
    stone=Shape()
    cuts=[(0,length)]
    if side=="S":
        cuts=[(0,MID-.83),(MID+.83,length)]
    for a,b in cuts:
        a=max(a,.045)
        b=min(b,length-.045)
        wall_band(stone,side,a,b,-.047,.037,BASE-.283,BASE-.082,"base")
        wall_band(stone,side,a,b,-.075,.037,BASE-.119,BASE-.067,"trim")
    wall_band(stone,side,.045,length-.045,-.082,.057,22.045,22.155,"trim")
    wall_band(stone,side,.03,length-.03,-.139,.068,EAVE-.14,EAVE+.012,"trim")
    stone.emit(f"strata-{side}",f"{side} | plinth, sill course and eaves moulding",shell,role="wall_detail",
               sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))
    piers=Shape()
    axes=(.24,2.36,4.39,6.42,10.87,12.9,14.94,L-.24) if side=="S" else (
          (.23,2.25,6.03,9.88,13.55,L-.24) if side=="N" else (.24,3.83,W-.25))
    for axis in axes:
        wall_band(piers,side,axis-.088,axis+.088,-.064,.015,BASE-.068,22.046,"brick")
        wall_band(piers,side,axis-.088,axis+.088,-.064,.015,22.157,EAVE-.138,"brick")
    piers.emit(f"pilasters-{side}",f"{side} | raised masonry strips",shell,role="wall_detail",
               sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))

TILE_OUT=.55
roof_lo=-TILE_OUT
roof_hi=L+TILE_OUT
roof_s=-TILE_OUT
roof_n=W+TILE_OUT
LIP_Z=EAVE+.126


def ring(t):
    lo=roof_lo+(2.48+TILE_OUT)*t
    hi=roof_hi-(2.48+TILE_OUT)*t
    s=roof_s+(W/2+TILE_OUT-.012)*t
    n=roof_n-(W/2+TILE_OUT-.012)*t
    z=LIP_Z+(RIDGE-LIP_Z)*(.67*t+.33*t*t)
    return [(lo,s,z),(hi,s,z),(hi,n,z),(lo,n,z)]


def roof_point(side, t, ratio):
    rr=ring(t)
    p=Vector(rr[side]).lerp(Vector(rr[(side+1)%4]),ratio)
    end=abs(2*ratio-1)
    p.z+=.11 * end**7 * (1-t)**2
    return tuple(p)


def roof_height(x,y):
    x_run=2.48+TILE_OUT
    y_run=W/2+TILE_OUT-.012
    values=((y-roof_s)/y_run,(roof_hi-x)/x_run,(roof_n-y)/y_run,(x-roof_lo)/x_run)
    side=min(range(4),key=values.__getitem__)
    t=values[side]
    a,b=ring(t)[side],ring(t)[(side+1)%4]
    axis=0 if side in (0,2) else 1
    across=x if axis==0 else y
    return roof_point(side,t,(across-a[axis])/(b[axis]-a[axis]))[2]


for side in ("S","N","E","W"):
    a,b=(0,L) if side in ("S","N") else (T,W-T)
    wedge=Shape()
    segments=math.ceil((b-a)/.17)
    for j in range(segments):
        lo=a+(b-a)*j/segments
        hi=a+(b-a)*(j+1)/segments
        corners=[direction(side,s,n,EAVE+.186) for s,n in ((lo,0),(hi,0),(hi,T),(lo,T))]
        upper=[(x,y,roof_height(x,y)-.104) for x,y,h in corners]
        wedge.solid(corners,upper,"wood")
    wedge.emit(f"roof-wall-seat-{side}",f"{side} | fitted bearing under the solid eaves",roofs,
               role="roof_detail",sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))


for side in range(4):
    panel=Shape()
    for i in range(22):
        a,b=i/22,(i+1)/22
        for j in range(32):
            s,t=j/32,(j+1)/32
            coords=[roof_point(side,a,s),roof_point(side,a,t),
                    roof_point(side,b,t),roof_point(side,b,s)]
            if i==0:
                panel.surface([coords[0],coords[1],(coords[1][0],coords[1][1],coords[1][2]-.136),
                               (coords[0][0],coords[0][1],coords[0][2]-.136)],"roof")
            panel.surface(coords,"roof")
            panel.surface([(x,y,z-.136) for x,y,z in coords[::-1]],"wood")
    panel.emit(f"roof-skin-{side}",f"Roof | slope {side+1} and soffit skin",roofs,role="roof",state="photo_estimated",
               sources=("PRESS-IMAGERY","PRESS-HIST-IMAGE","PRESS-DESIGN"),weld=True)
    tiles=Shape()
    axis=0 if side in (0,2) else 1
    start,end=(roof_lo,roof_hi) if axis==0 else (roof_s,roof_n)
    taper=(2.48+TILE_OUT) if axis==0 else (W/2+TILE_OUT-.012)
    slot_count=round((end-start)/.276)
    for j in range(slot_count):
        across=start+(j+.5)*(end-start)/slot_count
        # Runs keep their full eave spacing. Shorten the courses against the hip roll.
        end_t=min(1,(across-start-.029)/taper,(end-across-.029)/taper)
        count=math.ceil(22*end_t)
        positions=[]
        for i in range(count+1):
            t=min(end_t,i/22)
            rr=ring(t)
            a=rr[side][axis]
            b=rr[(side+1)%4][axis]
            positions.append(roof_point(side,t,(across-a)/(b-a)))
        for i,(a,b) in enumerate(zip(positions,positions[1:])):
            u=Vector(a).lerp(Vector(b),.019 if i==0 else -.023)
            v=Vector(a).lerp(Vector(b),1 if i==count-1 else 1.015)
            u.z+=.020
            v.z+=.030
            detail="tile" if (j+2*i)%7 else "ridge"
            tiles.pipe(tuple(u),tuple(v),.046,detail,sides=8,end_radius=.046)
    tiles.emit(f"roof-tiles-{side}",f"Roof | overlapping raised tile rolls {side+1}",roofs,role="roof_detail",
               sources=("PRESS-IMAGERY","PRESS-HIST-IMAGE","PRESS-DESIGN"))
    fascia=Shape()
    for k in range(18):
        a,b=roof_point(side,0,k/18),roof_point(side,0,(k+1)/18)
        start=(a[0],a[1],a[2]-.133)
        end=(b[0],b[1],b[2]-.133)
        fascia.pipe(start,end,.063,"wood",sides=8)
    fascia.emit(f"eave-{side}",f"Roof | timber outer edge and eaves fitting {side+1}",roofs,
                role="roof_detail",sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))

hip_caps=Shape()
for c in range(4):
    points=[roof_point(c,j/22,0) for j in range(23)]
    for a,b in zip(points,points[1:]):
        hip_caps.pipe((a[0],a[1],a[2]+.043),(b[0],b[1],b[2]+.043),.081,"ridge")
hip_caps.pipe((2.42,W/2,RIDGE+.068),(L-2.42,W/2,RIDGE+.068),.096,"ridge",sides=14)
for transform in (lambda x:x, lambda x:L-x):
    section=[(transform(x),h) for x,h in ((2.23,RIDGE-.168),(2.53,RIDGE-.038),
                                        (2.53,RIDGE+.120),(2.23,RIDGE+.148))]
    if section[0][0]>section[1][0]:
        section.reverse()
    hip_caps.solid([(x,W/2+.071,h) for x,h in section],
                   [(x,W/2-.071,h) for x,h in section],"ridge")
hip_caps.emit("roof-hips-ridge","Roof | hip rolls, long ridge and return endcaps",roofs,role="roof_detail",
              sources=("PRESS-IMAGERY","PRESS-HIST-IMAGE","PRESS-DESIGN"))

for i, (x,y,foot_y) in enumerate(((.25,-.11,-.30),(L-.31,W+.11,W+.41)),1):
    pipe=Shape()
    toe=ground(x,foot_y)+.15
    pts=[(x,y-.33 if y<0 else y+.33,EAVE-.02),(x,y,EAVE-.36),
         (x,y,toe+.24),(x,foot_y,toe)]
    for a,b in zip(pts,pts[1:]):
        pipe.pipe(a,b,.044,"metal")
    for h in (BASE+.20,BASE+1.76,BASE+3.4,BASE+5.1):
        pipe.pipe((x,y,h),(x,0 if y<0 else W,h),.023,"trim")
    pipe.emit(f"drainpipe-{i}",f"Roof drainage | bend, shoe and clips {i}",roofs,role="rainwater",
              sources=("PRESS-HIST-IMAGE","PRESS-DESIGN"))

ceil=Shape()
ceil.box(T,L-T,T,W-T,EAVE-.067,EAVE+.106,"trim")
ceil.emit("attic-ceiling","L2 | ceiling and attic closure",roofs,role="ceiling",walk="obstacle",level="L2")


# Reconstruct the original frozen TIN outside the basement footprint.
# The site object is the replacement top surface. Its outside seam lies on that TIN.
bx0,bx1,by0,by1=SITE_EXTENT
terrain=Shape()
boxes=[(bx0,0,by0,by1),(L,bx1,by0,by1),(0,L,by0,0),(0,L,W,by1)]
for bounds in boxes:
    for poly in clipped_faces(bounds):
        terrain.surface(poly,"outdoor")
terrain.emit("site-native-cut","Site | original display grades, clipped at the building foundation",site_group,
             role="site",walk="support",state="documented",sources=(SITE,),weld=True)

# One L-shaped path projected onto the original triangles, with a very thin finish.
PATH_Y=-4.40
PATH_X=-16.94+(PATH_Y+29.94)*(5.38+16.94)/(27.14+29.94)
PATH_HALF=.80
ENTRY_TOE=-2.08
walk=Shape()
for b in ((PATH_X-.85,MID+PATH_HALF,PATH_Y-PATH_HALF,PATH_Y+PATH_HALF),
          (MID-PATH_HALF,MID+PATH_HALF,PATH_Y+PATH_HALF,ENTRY_TOE+.035)):
    for poly in clipped_faces(b):
        walk.solid([(x,y,z-.012) for x,y,z in poly],[(x,y,z+.017) for x,y,z in poly],"path")
walk.emit("entry-footway","South approach | stone-paved footway on frozen grade",site_group,role="site",walk="support",
          sources=("PRESS-MAP",SITE,"PRESS-DESIGN"))

STEP_RUN=.290
STEP_COUNT=4
toe_z=ground(MID,ENTRY_TOE)+.017
STEP_RISE=(BASE-toe_z)/STEP_COUNT
step_treads=Shape()
step_profile=[(ENTRY_TOE,toe_z-.31)]
for i in range(STEP_COUNT):
    ya=ENTRY_TOE+STEP_RUN*i
    yb=ya+STEP_RUN if i<STEP_COUNT-1 else -.104
    h=toe_z+(i+1)*STEP_RISE
    step_profile.extend([(ya,h),(yb,h)])
step_profile.append((-.104,toe_z-.31))
step_treads.solid([(MID-1.12,y,z) for y,z in step_profile[::-1]],[(MID+1.12,y,z) for y,z in step_profile[::-1]],"trim")
step_treads.emit("site-front-stair","South entrance | four stone risers and common landing",entry_group,
                 role="stair",walk="support",sources=("PRESS-HISTORY",SITE,"PRESS-DESIGN"))
cap=Shape()
cap.box(MID-1.11,MID+1.11,-.104,T,BASE-.063,BASE,"trim")
cap.emit("entry-threshold","South entrance | continuous stone threshold",entry_group,role="threshold",walk="support",
         sources=("PRESS-HISTORY","PRESS-DESIGN"))
sides=Shape()
for x0 in (MID-1.23,MID+1.12):
    for i in range(STEP_COUNT):
        ya=ENTRY_TOE+STEP_RUN*i
        yb=ya+STEP_RUN if i<STEP_COUNT-1 else -.008
        h=toe_z+(i+1)*STEP_RISE
        sides.box(x0,x0+.11,ya,yb,toe_z-.32,h+.055,"base")
sides.emit("entry-step-cheeks","South entrance | stone cheeks extend into grade",entry_group,role="stair_detail",
           sources=(SITE,"PRESS-DESIGN"))
rail=Shape()
for x in (MID-1.07,MID+1.07):
    ya=ENTRY_TOE+.055
    yb=ENTRY_TOE+STEP_RUN*(STEP_COUNT-1)+.01
    rail.pipe((x,ya,toe_z+STEP_RISE+.87),(x,yb,BASE+.87),.029,"metal")
    rail.pipe((x,yb,BASE+.87),(x,-.12,BASE+.87),.029,"metal")
    for i in range(STEP_COUNT):
        y=ENTRY_TOE+STEP_RUN*i+.062
        h=toe_z+(i+1)*STEP_RISE
        rail.pipe((x,y,h),(x,y,h+.869),.024,"metal")
        rail.box(x-.054,x+.054,y-.047,y+.047,h,h+.012,"metal")
rail.emit("entry-stair-handrail","South entrance | pair of handrails and anchors",entry_group,
          role="railing",walk="obstacle",sources=("PRESS-DESIGN",))

# Basement/lightwell grade contacts appear below indoor level without an exterior down cut.
# Interior cutouts and stairs are continuous actual solids.
SX=3.28
S_END=7.35
S_ROOM=8.76
SY=4.64
YLOW=5.34
YHIGH=6.67
SMIN=4.35
L1_HOLE=(SX,S_END,SY,W-T)
EAST_LANDING=(S_END+S_ROOM)/2
CORRIDOR_Y=3.75
FRONT_W=6.62
FRONT_E=10.62
DOOR_LOW=3.05
DOOR_HIGH=4.48
BACK_W=3.10
FRONT_DOOR_W=4.63
FRONT_DOOR_E=12.02
BACK_DOOR_W=1.72
BACK_DOOR_E=10.38

for lev,z in FLOORS.items():
    floor=Shape()
    if lev=="B1":
        floor.box(T,L-T,T,W-T,z-.285,z,"floor")
    else:
        floor.box(T,L-T,T,SY,z-.23,z,"floor")
        floor.box(T,SX,SY,W-T,z-.23,z,"floor")
        floor.box(S_END,L-T,SY,W-T,z-.23,z,"floor")
    floor.emit(f"slab-{lev}",f"{lev} | walkable slab and stair opening",interiors[lev],
               role="floor",walk="both",level=lev)

    def partition(ident, axis, fixed, a, b, door=None, width=.96, door_h=2.095, thick=.151):
        shape=Shape()
        h=(FLOORS.get({"B1":"L1","L1":"L2","L2":"L2"}[lev],z)-.23) if lev!="L2" else EAVE-.069
        def add(x0,x1,z0,z1,mat):
            if axis=="x":
                shape.box(x0,x1,fixed-thick/2,fixed+thick/2,z0,z1,mat)
            else:
                shape.box(fixed-thick/2,fixed+thick/2,x0,x1,z0,z1,mat)
        if door is not None:
            lo,hi=door-width/2,door+width/2
            add(a,lo,z,h,"wall")
            add(hi,b,z,h,"wall")
            add(lo,hi,z+door_h,h,"wall")
            shape.emit(f"{lev}-wall-{ident}",f"{lev} | {ident} plaster partition",interiors[lev],
                       role="wall",walk="obstacle",level=lev)
            shape=Shape()
            add(lo,lo+.035,z,z+door_h,"trim")
            add(hi-.035,hi,z,z+door_h,"trim")
            add(lo,hi,z+door_h-.046,z+door_h,"trim")
            shape.emit(f"{lev}-frame-{ident}",f"{lev} | {ident} hardwood doorway",interiors[lev],
                       role="door_frame",walk="obstacle",level=lev)
            if ident!="stair-lobby":
                leaf=Shape()
                north=ident.startswith("back")
                y0=fixed+(.036 if north else -.036)
                y1=y0+(.81 if north else -.81)
                hinge=lo+.064
                leaf.box(hinge-.022,hinge+.022,min(y0,y1),max(y0,y1),z+.018,z+door_h-.063,"wood")
                leaf.box(hinge-.028,hinge+.028,min(y0,y1)+.094,max(y0,y1)-.088,z+.188,z+.936,"wall")
                leaf.box(hinge-.028,hinge+.028,min(y0,y1)+.094,max(y0,y1)-.088,z+1.18,z+door_h-.180,"wall")
                leaf.pipe((hinge-.068,y1+(-.12 if north else .12),z+1.01),
                          (hinge+.077,y1+(-.12 if north else .12),z+1.01),.024,"metal")
                leaf.emit(f"{lev}-door-{ident}",f"{lev} | {ident} open access leaf",interiors[lev],
                          role="door",walk="obstacle",level=lev)
        else:
            add(a,b,z,h,"wall")
            shape.emit(f"{lev}-wall-{ident}",f"{lev} | {ident} plaster partition",interiors[lev],
                       role="wall",walk="obstacle",level=lev)

    partition("front-west","x",DOOR_LOW,T,FRONT_W,FRONT_DOOR_W)
    partition("front-east","x",DOOR_LOW,FRONT_E,L-T,FRONT_DOOR_E)
    partition("vestibule-west","y",FRONT_W,T,DOOR_LOW-.076)
    partition("vestibule-east","y",FRONT_E,T,DOOR_LOW-.076)
    partition("back-west","x",DOOR_HIGH,T,BACK_W,BACK_DOOR_W)
    partition("back-east","x",DOOR_HIGH,S_ROOM,L-T,BACK_DOOR_E)
    partition("stair-lobby","x",DOOR_HIGH,BACK_W,S_ROOM,EAST_LANDING,width=1.11)
    partition("stair-west","y",BACK_W,DOOR_HIGH+.075,W-T)
    partition("stair-east","y",S_ROOM,DOOR_HIGH+.075,W-T)


def straight_run(ident,x0,x1,y,ow,z0,z1):
    count=10
    rise=(z1-z0)/count
    going=(x1-x0)/count
    # The exact treads are used again by the station generator below.
    profile=[(x0,z0-.135)]
    for i in range(count):
        xa=x0+i*going
        xb=x0+(i+1)*going
        h=z0+(i+1)*rise
        profile.extend([(xa,h),(xb,h)])
    profile.append((x1,z1-.230))
    shape=Shape()
    profile=profile if going>0 else profile[::-1]
    shape.solid([(x,y+ow/2,z) for x,z in profile],[(x,y-ow/2,z) for x,z in profile],"trim")
    shape.emit(f"flight-{ident}",f"Stair | {ident} ten solid treads",stairs, role="stair",walk="support")
    rail=Shape()
    rail_y=y+ow/2-.065 if y<6 else y-ow/2+.065
    rail.pipe((x0,rail_y,z0+rise+.9),(x1,rail_y,z1+.9),.035,"metal")
    for i in range(10):
        x=x0+(i+.35)*going
        z=z0+(i+1)*rise
        rail.pipe((x,rail_y,z),(x,rail_y,z+.885),.018,"metal")
    rail.emit(f"rail-{ident}",f"Stair | {ident} continuous handrail",stairs,role="railing",walk="obstacle")


for lower,upper in (("B1","L1"),("L1","L2")):
    low,high=FLOORS[lower],FLOORS[upper]
    mid=(low+high)/2
    straight_run(f"{lower}-{upper}-lower",S_END,SMIN,YLOW,1.12,low,mid)
    straight_run(f"{lower}-{upper}-upper",SMIN,S_END,YHIGH,1.12,mid,high)
    block(f"stair-platform-{lower}-{upper}",f"Stair | {lower}–{upper} west half landing",
          (SX,SMIN,4.78,7.30,mid-.214,mid),"trim",stairs,role="stair",walk="support")
    block(f"stair-bearing-{lower}-{upper}",f"Stair | {lower}–{upper} landing bearing against west wall",
          (BACK_W+.075,SX,4.79,7.30,mid-.208,mid),"base",stairs,role="stair_detail")
    guard=Shape()
    for x in (SX+.052,SX+.51,SMIN-.04):
        guard.pipe((x,4.81,mid),(x,4.81,mid+.91),.024,"metal")
    guard.pipe((SX+.046,4.81,mid+.91),(SMIN,4.81,mid+.91),.038,"metal")
    guard.emit(f"stair-west-guard-{lower}-{upper}",f"Stair | {lower}–{upper} landing guard",stairs,role="railing",
               walk="obstacle")
top_guard=Shape()
top=FLOORS["L2"]
for x,y in ((S_END+.05,4.71),(S_END+.05,5.10),(S_END+.05,5.50),(S_END+.05,5.95),(S_END+.05,6.04)):
    top_guard.pipe((x,y,top),(x,y,top+.91),.021,"metal")
top_guard.pipe((S_END+.05,4.71,top+.91),(S_END+.05,6.04,top+.91),.030,"metal")
top_guard.emit("top-landing-guard","L2 | upper landing guard to open stairwell",stairs,role="railing",walk="obstacle")


def table(shape,x,y,z,width,depth,height=.754,mat="wood"):
    top=z+height
    for a in (x-width/2+.05,x+width/2-.10):
        for b in (y-depth/2+.055,y+depth/2-.103):
            shape.box(a,a+.052,b,b+.052,z,top-.045,"metal")
    shape.box(x-width/2,x+width/2,y-depth/2,y+depth/2,top-.052,top,mat)


def seat(shape,x,y,z,face=1):
    seat_w=.46
    for a in (x-.208,x+.165):
        for b in (y-.204,y+.158):
            shape.box(a,a+.036,b,b+.036,z,z+.435,"metal")
    shape.box(x-seat_w/2,x+seat_w/2,y-.215,y+.216,z+.418,z+.478,"wood")
    rear=y-.194*face
    for a in (-.155,.135):
        shape.box(x+a,x+a+.032,rear-.025,rear+.027,z+.47,z+.854,"metal")
    shape.box(x-.218,x+.218,rear-.036,rear+.042,z+.648,z+.851,"wood")


def opening_shelf(shape,x,y,z,width,depth,height,rows=4,pack="book",backside=True,face=-1):
    def box(x0,x1,y0,y1,z0,z1,material):
        a,b=sorted((y-face*(y0-y),y-face*(y1-y)))
        shape.box(x0,x1,a,b,z0,z1,material)
    for a in (x-width/2,x+width/2-.037):
        box(a,a+.036,y-depth/2,y+depth/2,z+.035,z+height,"wood")
    if backside:
        box(x-width/2+.036,x+width/2-.037,y+depth/2-.019,y+depth/2,z+.054,z+height-.012,"paper2")
    for row in range(rows+1):
        h=z+.057+row*(height-.084)/rows
        box(x-width/2+.032,x+width/2-.034,y-depth/2,y+depth/2,h,h+.038,"wood")
        if row == rows:
            continue
        cursor=x-width/2+.075
        end=x+width/2-.060
        j=0
        while cursor+.05 < end:
            if pack=="box":
                size=.298+(j%3)*.026
                if cursor+size > end:
                    break
                box(cursor,cursor+size,y-depth*.35,y+depth*.32,h+.038,h+.245,"paper2")
                box(cursor-.010,cursor+size+.010,y-depth*.37,y+depth*.34,h+.225,h+.259,"paper")
                box(cursor+.047,cursor+.147,y-depth*.38,y-depth*.35,h+.112,h+.153,"trim")
            else:
                size=.035+.030*((row*2+j)%5)/4
                if cursor+size > end:
                    break
                hbook=min((height-.084)/rows-.074,.18+.085*((row+j*3)%11)/10)
                box(cursor,cursor+size,y-depth*.34,y+depth*.25,h+.038,h+.038+hbook,
                          ("paper","paper2","wood")[(j+2*row)%3])
                if j%3 == 0:
                    box(cursor+.004,cursor+size-.003,y-depth*.37,y-depth*.34,
                              h+.105,h+.121,"trim")
            cursor+=size+(.032 if pack=="box" else (.008 if j%7 else .041))
            j+=1


def stack(shape,x,y,z,number=4,mat="paper"):
    for i in range(number):
        delta=(i%3-1)*.011
        shape.box(x-.158+delta,x+.158+delta,y-.115,y+.115,z+.022*i,z+.017+.022*i,mat)
        shape.box(x-.16+delta,x-.153+delta,y-.118,y+.118,z+.022*i,z+.019+.022*i,"wood")


def display_table(shape,x,y,z,w,d):
    table(shape,x,y,z,w,d,height=.862)
    for a in (x-w/2+.10,x+w/2-.10):
        for b in (y-d/2+.09,y+d/2-.09):
            shape.box(a-.014,a+.014,b-.014,b+.014,z+.863,z+1.101,"metal")
    shape.box(x-w/2+.075,x+w/2-.075,y-d/2+.06,y+d/2-.06,z+1.075,z+1.092,"glass")
    for a in (x-w*.25,x,x+w*.25):
        stack(shape,a,y,z+.863,3,"paper")


def screen(shape,x,y,z,face=-1):
    def piece(x0,x1,y0,y1,z0,z1,material):
        a,b=sorted((y-face*y0,y-face*y1))
        shape.box(x+x0,x+x1,a,b,z+z0,z+z1,material)
    piece(-.112,.112,-.100,.126,0,.029,"metal")
    piece(-.029,.029,.035,.078,.020,.255,"metal")
    piece(-.252,.252,.046,.088,.206,.514,"black")
    piece(-.237,.237,.041,.047,.228,.488,"glass")
    piece(-.221,.208,-.185,-.064,0,.024,"metal")
    piece(.228,.291,-.115,-.030,0,.025,"metal")


def floor_case(shape,x,y,z,width,depth,height):
    for a in (x-width/2+.066,x+width/2-.094):
        for b in (y-depth/2+.047,y+depth/2-.075):
            shape.box(a,a+.043,b,b+.043,z,z+.072,"metal")
    shape.box(x-width/2,x+width/2,y-depth/2,y+depth/2,z+.072,z+height,"wood")
    pairs=2 if width>1.05 else 1
    for k in range(pairs):
        a=x-width/2+width*k/pairs+.029
        b=x-width/2+width*(k+1)/pairs-.029
        shape.box(a,b,y-depth/2-.025,y-depth/2+.01,z+.111,z+height-.065,"wall")
        shape.pipe((b-.14,y-depth/2-.057,z+height-.177),(b-.066,y-depth/2-.057,z+height-.177),.012,"metal")


def copier(shape,x,y,z,wide=True):
    width=.70 if wide else .55
    floor_case(shape,x,y,z,width,.68,.55)
    shape.box(x-width/2-.012,x+width/2+.012,y-.35,y+.35,z+.55,z+.835,"paper2")
    shape.box(x-width/2-.035,x+width/2+.035,y-.35,y+.35,z+.836,z+.925,"trim")
    shape.box(x-width/2-.023,x+width/2+.023,y-.297,y+.227,z+.929,z+1.011,"wall")
    shape.box(x-.194,x+.320,y-.341,y-.248,z+.702,z+.801,"black")
    shape.box(x-.155,x+.283,y-.469,y-.291,z+.699,z+.722,"metal")
    shape.box(x-.275,x-.065,y-.367,y-.253,z+.925,z+.953,"glass")
    for i in range(3):
        h=z+.234+.137*i
        shape.box(x-width/2+.015,x+width/2-.015,y-.363,y-.338,h,h+.083,"base")
        shape.box(x-.069,x+.069,y-.373,y-.351,h+.044,h+.058,"metal")


def toilet(shape,x,y,z):
    shape.box(x-.125,x+.125,y-.165,y+.19,z,z+.285,"trim")
    def oval(rx,ry,height,reverse=False):
        pts=[(x+rx*math.cos(k*math.pi/8),y+ry*math.sin(k*math.pi/8),height) for k in range(16)]
        return pts[::-1] if reverse else pts
    outer=oval(.202,.267,z+.411)
    inner=oval(.108,.168,z+.401)
    base=oval(.138,.177,z+.253)
    for i in range(16):
        j=(i+1)%16
        shape.surface([base[i],base[j],outer[j],outer[i]],"trim")
        shape.surface([outer[i],outer[j],inner[j],inner[i]],"trim")
    shape.surface(oval(.108,.168,z+.370),"black")
    shape.box(x-.206,x+.206,y+.155,y+.332,z+.292,z+.697,"trim")
    shape.box(x-.219,x+.219,y+.153,y+.34,z+.697,z+.731,"trim")


def sink(shape,x,y,z,w=.57):
    shape.box(x-w/2,x+w/2,y-.24,y+.21,z+.76,z+.835,"trim")
    shape.box(x-w*.335,x+w*.335,y-.171,y+.105,z+.822,z+.836,"glass")
    shape.pipe((x,y+.16,z+.806),(x,y+.16,z+.998),.016,"metal")
    shape.pipe((x,y+.16,z+.993),(x,y-.012,z+.993),.016,"metal")
    shape.pipe((x,y,z+.72),(x,y,z+.52),.037,"metal")
    shape.pipe((x,y,z+.52),(x,y+.225,z+.52),.032,"metal")


ROOM_DATA = {
    "B1": {
        "front-west":("样书档案库","archive","核稿后的样书留存"),
        "front-east":("包装材料与小件整理","packing","短期整理样书包装"),
        "back-west":("设备与维护储间","maintenance","机电维护设施和备件"),
        "back-east":("书样与旧校样存档","archive","分格存放书样和纸面校样"),
    },
    "L1": {
        "front-west":("收件接洽与样书陈列","reception","校方招聘记录一楼可递交材料，具体房间位置推定"),
        "front-east":("样书阅览与发放","sample_reading","内部阅样、样书点交"),
        "back-west":("卫生间","washroom","日常办公给排水设备"),
        "back-east":("样张打样与校读","proof_production","办公尺度样张输出及校样处理"),
    },
    "L2": {
        "front-west":("编辑办公室","editorial","当期资料、书稿往来与编辑工作位"),
        "front-east":("出版协调会议室","meeting","校方2013招标确认343栋有会议室，层位及家具推定"),
        "back-west":("茶水与耗材间","pantry","小型洗手、饮水和耗材"),
        "back-east":("校对与质检工作间","proofreading","对页校核、归档及版本比对"),
    },
}
ROOM_BOUNDS = {
    "front-west": (T,FRONT_W,T,DOOR_LOW),
    "front-east": (FRONT_E,L-T,T,DOOR_LOW),
    "back-west": (T,BACK_W,DOOR_HIGH,W-T),
    "back-east": (S_ROOM,L-T,DOOR_HIGH,W-T),
}
ROOM_TAGS = {"front-west":"SW","front-east":"SE","back-west":"NW","back-east":"NE"}
ROOMS=[]

for lev,z in FLOORS.items():
    group=interiors[lev]
    for key,(label,use,basis) in ROOM_DATA[lev].items():
        room=f"{lev}-{ROOM_TAGS[key]}"
        x0,x1,y0,y1=ROOM_BOUNDS[key]
        fixture=Shape()
        if use=="archive":
            for x in ((1.20,3.15,5.20) if key=="front-west" else (10.18,12.13,14.20,16.05)):
                shelf_y=y0+.46 if key=="front-west" else y1-.35
                opening_shelf(fixture,x,shelf_y,z,1.57,.38,1.90,pack="box",face=1 if key=="front-west" else -1)
            table_x,table_y=(1.27,y1-.66) if key=="front-west" else (13.72,y0+.55)
            table(fixture,table_x,table_y,z,1.24,.58)
            stack(fixture,table_x,table_y,z+.754)
        elif use=="packing":
            table(fixture,14.10,.93,z,2.04,.69,height=.91)
            for i in range(3):
                x=13.45+i*.59
                fixture.box(x-.145,x+.145,.81,1.06,z+.91,z+1.117,"paper2")
                fixture.box(x-.151,x+.152,.805,1.065,z+1.101,z+1.123,"paper")
            opening_shelf(fixture,15.78,2.64,z,1.54,.39,1.82,pack="box")
            floor_case(fixture,16.53,1.20,z,.60,.43,.91)
        elif use=="maintenance":
            floor_case(fixture,.87,6.86,z,.87,.53,1.48)
            wall_x=x1-.15
            for y in (6.37,6.65,6.96):
                fixture.pipe((wall_x,y,z+.04),(wall_x,y,z+2.34),.035,"metal")
                fixture.pipe((wall_x,y,z+.81),(wall_x-.35,y,z+.81),.025,"metal")
            fixture.box(x1-.51,x1-.19,5.35,5.73,z+.97,z+1.34,"base")
        elif use=="reception":
            table(fixture,2.26,1.41,z,1.75,.65,height=.89,mat="trim")
            fixture.box(1.42,3.10,1.61,1.66,z+.05,z+.885,"wood")
            screen(fixture,2.05,1.47,z+.89)
            seat(fixture,2.20,.84,z)
            display_table(fixture,1.72,2.39,z,1.37,.58)
            opening_shelf(fixture,4.90,.67,z,2.15,.35,1.81,face=1)
        elif use=="sample_reading":
            table(fixture,14.46,1.79,z,1.53,.80)
            stack(fixture,14.62,1.73,z+.754,5)
            for y,face in ((1.10,1),(2.48,-1)):
                seat(fixture,14.46,y,z,face)
            opening_shelf(fixture,15.57,.64,z,2.10,.37,1.86,face=1)
            floor_case(fixture,16.27,2.56,z,.96,.46,.86)
        elif use=="washroom":
            toilet(fixture,2.31,6.75,z)
            sink(fixture,.78,6.79,z)
            fixture.box(.55,.98,7.132,7.17,z+1.24,z+1.88,"glass")
            fixture.box(1.27,1.34,6.33,7.18,z+.09,z+1.98,"wall")
            fixture.box(.63,.98,6.96,7.13,z+1.08,z+1.12,"trim")
        elif use=="proof_production":
            copier(fixture,13.58,6.71,z)
            copier(fixture,14.67,6.68,z,wide=False)
            table(fixture,15.79,5.17,z,1.62,.67,height=.89)
            stack(fixture,15.67,5.06,z+.89,6)
            opening_shelf(fixture,10.86,6.85,z,1.63,.37,1.79)
        elif use=="editorial":
            for x in (1.33,3.23,5.13):
                table(fixture,x,1.32,z,1.47,.70)
                seat(fixture,x,2.03,z,face=-1)
                screen(fixture,x-.18,1.34,z+.754,face=1)
                stack(fixture,x+.44,1.27,z+.754,3)
            opening_shelf(fixture,1.29,2.69,z,1.57,.37,1.76)
        elif use=="meeting":
            table(fixture,14.09,1.65,z,2.57,.81)
            for x in (13.26,14.09,14.92):
                for y,face in ((.88,1),(2.43,-1)):
                    seat(fixture,x,y,z,face)
                stack(fixture,x,1.59,z+.754,2)
            floor_case(fixture,16.34,1.09,z,.96,.40,.84)
            wall_x=L-T
            axle_x=wall_x-.118
            axle_z=z+2.572
            for y in (.756,2.48):
                fixture.box(wall_x-.026,wall_x+.020,y-.047,y+.047,axle_z-.087,axle_z+.083,"metal")
                fixture.box(axle_x-.016,wall_x-.017,y-.043,y+.043,axle_z-.051,axle_z+.047,"metal")
                fixture.pipe((axle_x,y,axle_z-.075),(axle_x,y,axle_z+.066),.035,"metal")
            fixture.pipe((axle_x,.740,axle_z),(axle_x,2.50,axle_z),.051,"metal",sides=16)
            fixture.box(axle_x-.045,axle_x-.040,.831,2.408,z+1.08,axle_z+.010,"trim")
            fixture.pipe((axle_x-.042,.817,z+1.079),(axle_x-.042,2.422,z+1.079),.017,"metal")
        elif use=="pantry":
            floor_case(fixture,2.19,6.83,z,1.34,.58,.871)
            sink(fixture,2.40,6.81,z+.07)
            fixture.box(.53,.91,6.81,7.14,z,z+.833,"trim")
            fixture.pipe((.72,6.97,z+.81),(.72,6.97,z+1.219),.127,"glass",sides=14)
            fixture.box(.65,.79,6.766,6.823,z+.54,z+.60,"metal")
        elif use=="proofreading":
            for x in (12.82,14.60):
                table(fixture,x,6.38,z,1.47,.70)
                seat(fixture,x,5.67,z)
                screen(fixture,x+.20,6.31,z+.754)
                stack(fixture,x-.41,6.30,z+.754,5)
                fixture.pipe((x-.55,6.62,z+.755),(x-.55,6.62,z+1.127),.016,"metal")
                fixture.pipe((x-.55,6.62,z+1.12),(x-.29,6.55,z+1.176),.019,"metal")
                fixture.pipe((x-.29,6.55,z+1.179),(x-.29,6.55,z+1.114),.078,"trim",end_radius=.10)
            opening_shelf(fixture,10.10,6.86,z,1.48,.41,1.79,pack="box")
            floor_case(fixture,16.15,5.19,z,1.05,.51,.83)
        fixture.emit(f"{room}-furnishings",f"{room} | {label}",group,role="equipment" if use in
                     ("proof_production","maintenance","washroom","pantry") else "furniture",
                     walk="obstacle",room=room,level=lev)
        light=Shape()
        cx=(x0+x1)/2
        cy=(y0+y1)/2
        cap={"B1":FLOORS["L1"]-.23,"L1":FLOORS["L2"]-.23,"L2":EAVE-.067}[lev]
        for x in ((cx-.27*(x1-x0),cx+.27*(x1-x0)) if (x1-x0)>5 else (cx,)):
            light.box(x-.45,x+.45,cy-.085,cy+.085,cap-.074,cap,"trim")
        light.emit(f"{room}-light",f"{room} | enclosed linear ceiling light",group,role="equipment",
                   room=room,level=lev)
        ROOMS.append({"id":room,"level":lev,"name":label,"use":use,"state":"inferred",
                      "basis":basis,"fixture_ids":ROOM_FIXTURES[room],
                      "bounds_local_m":[x0,x1,y0,y1]})
    ROOMS.append({"id":f"{lev}-CIRC","level":lev,"name":"门厅、内廊和楼梯","use":"circulation",
                  "state":"inferred","fixture_ids":[]})


# Frozen comparison, outside the linkable collection.
reference=Shape()
top=INPUT["display_roof_z_m"]
original_roof=[(0,0,top),(L,0,top),(L,W,top),(0,W,top)]
for i in range(4):
    a,b=original_roof[i],original_roof[(i+1)%4]
    reference.pipe(a,b,.038,"origin",sides=8)
    reference.pipe((a[0],a[1],ground(a[0],a[1])),a,.038,"origin",sides=8)
reference_obj=reference.emit(None,"R001 | frozen wall footprint and flat reference cap",diagnostics)
reference_obj["review_only"]="frozen_outline"
reference_obj.hide_render=True

patch_frame=Shape()
for a,b in zip([(bx0,by0),(bx1,by0),(bx1,by1),(bx0,by1)],
               [(bx1,by0),(bx1,by1),(bx0,by1),(bx0,by0)]):
    n=math.ceil(math.dist(a,b)/.45)
    for i in range(n):
        t0,t1=i/n,(i+1)/n
        p=[(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])) for t in (t0,t1)]
        pts=[(x,y,ground(x,y)+.037) for x,y in p]
        patch_frame.pipe(*pts,.021,"origin",sides=7)
patch_frame_obj=patch_frame.emit(None,"R001 | display terrain patch outside seam",diagnostics)
patch_frame_obj["review_only"]="site_seam"
patch_frame_obj.hide_render=True

context=Shape()
for bounds in ((-99,bx0,-99,99),(bx1,99,-99,99),(bx0,bx1,-99,by0),(bx0,bx1,by1,99)):
    for points in clipped_faces(bounds):
        context.surface(list(points),"outdoor")
ctx=context.emit(None,"R001 | frozen terrain continuations outside replacement",diagnostics,weld=True)
ctx["review_only"]="context"
ctx.hide_render=True
ctx.hide_set(True)

# Actual support stations include each tread, all rooms and both inter-floor trips.
def z_path(x,y):
    return ground(x,y)+.017


first_leg=[(PATH_X+(MID-PATH_X)*i/20,PATH_Y,z_path(PATH_X+(MID-PATH_X)*i/20,PATH_Y)) for i in range(21)]
entry_route=first_leg+[(MID,PATH_Y+(ENTRY_TOE-PATH_Y)*i/8,z_path(MID,PATH_Y+(ENTRY_TOE-PATH_Y)*i/8))
                       for i in range(1,8)]
entry_route.extend((MID,ENTRY_TOE+STEP_RUN*(i+.5),toe_z+(i+1)*STEP_RISE) for i in range(STEP_COUNT))
entry_route.extend([(MID,-.44,BASE),(MID,.09,BASE),(MID,1.32,BASE),(MID,CORRIDOR_Y,BASE)])


def flight_stations(x0,x1,y,z0,z1):
    count=10
    return [(x0+(x1-x0)*(i+.5)/count,y,z0+(z1-z0)*(i+1)/count) for i in range(count)]


def stair_between(low,high):
    half=(low+high)/2
    turn=(SX+SMIN)/2
    return ([(EAST_LANDING,CORRIDOR_Y,low),(EAST_LANDING,YLOW,low)]
            + flight_stations(S_END,SMIN,YLOW,low,half)
            + [(turn,YLOW,half),(turn,YHIGH,half)]
            + flight_stations(SMIN,S_END,YHIGH,half,high)
            + [(EAST_LANDING,YHIGH,high),(EAST_LANDING,CORRIDOR_Y,high)])


# Return to the middle of the circulation spine on every floor.
PATHS=[]
def path(ident,level,points,margin=.21):
    PATHS.append({"id":ident,"level":level,"points":[world(p) for p in points],"clearance_m":margin})


path("campus_road_to_L1","L1",entry_route)
path("campus_road_to_L2","L2",entry_route+stair_between(BASE,FLOORS["L2"]))
path("campus_road_to_B1","B1",entry_route+stair_between(FLOORS["B1"],BASE)[::-1])
room_entries = {
    "front-west":(FRONT_DOOR_W,2.25), "front-east":(FRONT_DOOR_E,2.24),
    "back-west":(BACK_DOOR_W,5.43), "back-east":(BACK_DOOR_E,5.35),
}
for lev,z in FLOORS.items():
    hall_x=MID if lev=="L1" else EAST_LANDING
    for name,(x,y) in room_entries.items():
        path(f"enter-{lev}-{ROOM_TAGS[name]}",lev,[(hall_x,CORRIDOR_Y,z),(x,CORRIDOR_Y,z),(x,y,z)],.18)


def ring_vertices(rect):
    a,b,c,d=rect
    return [world(p) for p in ((a,c,0),(b,c,0),(b,d,0),(a,d,0),(a,c,0))]


def ground_contact(ident, x, y):
    return {"id":ident,"xyz":world((x,y,ground(x,y)))}


def control(ident, p, index=None):
    _,points=COMPONENTS[ident]
    if index is None:
        index=min(range(len(points)),key=lambda i:math.dist(points[i],p))
    return {"component_id":ident,"vertex_index":index,"expected_xyz":world(points[index])}


site_contacts=[ground_contact("southwest-foot",.18,-.12),
               ground_contact("south-east-foot",L-.20,-.12),
               ground_contact("northwest-foot",-.12,W-.18),
               ground_contact("north-centre-foot",MID,W+.12),
               ground_contact("northeast-foot",L+.12,W-.18),
               ground_contact("west-road-connection",PATH_X-.88,PATH_Y),
               ground_contact("east-plot-foot",L+.12,W*.46)]
site_contacts.extend({"id":ident,"xyz":world(point)} for ident,point in
                     (("south-approach-paving",(MID,PATH_Y+.55,z_path(MID,PATH_Y+.55))),("entrance-landing",(MID,-.46,BASE)),
                      ("doorsill",(MID,.13,BASE))))
frozen_wall=[world((0,0,0)), world((L,0,0)), world((L,W,0)), world((0,W,0)), world((0,0,0))]
roof_outline=[world(p) for p in ring(0)+ring(0)[:1]]

model={
    "part_id":PART,
    "entity_id":INPUT["entity_id"],
    "geometry_revision":INPUT["geometry_revision"],
    "display_revision":"R001-343-PRESS-WHITE-R01",
    "name":"中山大学广州校区南校园343栋（中山大学出版社）",
    "campus_building_number":"343",
    "historic_name":"岭南大学附属小学小学校舍第四栋（原46号）",
    "scene":SCENE_NAME,
    "collection":"Campus_Model",
    "coordinates":INPUT["coordinates"],
    "levels":[{"id":k,"floor_z_m":v,"state":"inferred",
               "existence_state":"documented","existence_source_ids":["PRESS-MAP","PRESS-ORAL"]} for k,v in FLOORS.items()],
    "rooms":ROOMS,
    "paths":PATHS,
    "site_contacts":site_contacts,
    "control_points":[control("envelope-L1-S",(0,0,BASE)),
                      control("envelope-L1-S",C_SE),
                      control("envelope-L1-N",C_NW),
                      control("envelope-L2-N",C_NE),
                      control("slab-B1",(T,T,FLOORS["B1"]))],
    "frame":{
        "origin_xy_m":list(ORIGIN),"x_axis":list(U),"y_axis":list(V),
        "plan_length_m":L,"plan_depth_m":W,"cardinal_orientation":"local S normal is about 8.66° west of world south",
    },
    "wall_and_roof":{
        "wall_reference_xy":[p[:2] for p in frozen_wall],
        "reference_area_m2":INPUT["frozen_plan_area_m2"],
        "eaves_outer_xyz":roof_outline,"eave_skin_nominal_z_m":LIP_Z,
        "ridge_skin_z_m":RIDGE,"highest_mesh_z_m":max(p[2] for p in COMPONENTS["roof-hips-ridge"][1]),
        "frozen_flat_roof_z_m":INPUT["display_roof_z_m"],
        "state":"inferred",
        "source_ids":[FROZEN,"PRESS-IMAGERY","PRESS-HIST-IMAGE","PRESS-DESIGN"],
    },
    "site_model":{
        "replaces_frozen_surface_inside_xy":[p[:2] for p in ring_vertices(SITE_EXTENT)],
        "building_footprint_removed_from_site_terrain_xy":[p[:2] for p in frozen_wall],
        "seam_design":"outer seam reproduces original frozen terrain in the original triangles",
        "earthwork_state":"inferred",
        "external_tin_grade_delta_m":0,
        "site_paving_above_tin_m":.017,
        "entry_riser_m":STEP_RISE,
        "entry_tread_m":STEP_RUN,
        "entry_riser_count":STEP_COUNT,
        "entrance_direction":"south",
        "basement_strategy":"inferred construction footprint under building, no external lower carriageway or site grade cut",
        "basement_floor_z_m":FLOORS["B1"],
        "nearby_building_ids":[x["part_id"] for x in INPUT["nearby_buildings"]],
        "road_source_id":INPUT["nearby_roads"][0]["osm_id"],
    },
    "review_views":{
        "all_rendered_from":"model.blend",
        "contact_views":["wall_site","entry_south","site_section","corner_northeast","corner_southeast"],
        "room_views":["interior","room_meeting","room_proof","room_archive"],
        "comparison":"frozen_comparison",
    },
}
(ROOT/"model.json").write_text(json.dumps(model,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

display=scene.display.shading
display.light="STUDIO"
display.studio_light="basic.sl"
display.color_type="MATERIAL"
display.show_shadows=True
display.show_cavity=True
display.cavity_type="BOTH"
display.cavity_ridge_factor=1.05
display.cavity_valley_factor=1.03
display.curvature_ridge_factor=.95
display.curvature_valley_factor=.95
display.show_specular_highlight=True
display.background_type="WORLD"
scene.display.render_aa="16"
scene.world.color=(.825,.825,.825)

cam_data=bpy.data.cameras.new("Press review camera")
cam=bpy.data.objects.new("Press review camera",cam_data)
diagnostics.objects.link(cam)
cam.location=world((L*1.57,-21.0,31.6))
cam.rotation_euler=(Vector(world((MID,W*.48,21.7)))-cam.location).to_track_quat("-Z","Y").to_euler()
cam_data.type="ORTHO"
cam_data.ortho_scale=31.4
cam_data.lens=45
cam_data.clip_end=1000
scene.camera=cam
scene.render.resolution_x=1400
scene.render.resolution_y=980
scene.render.resolution_percentage=100
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=="VIEW_3D":
        space=area.spaces.active
        space.shading.type="SOLID"
        space.shading.color_type="MATERIAL"
        space.region_3d.view_distance=30
        space.region_3d.view_location=Vector(world((MID,W*.40,21)))
        space.region_3d.view_rotation=cam.rotation_euler.to_quaternion()
        space.clip_end=1000

bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"model.blend"),compress=True)
print(f"Built {len(COMPONENTS)} editable components, {len(ROOM_FIXTURES)} furnished rooms, {len(PATHS)} routes.")


