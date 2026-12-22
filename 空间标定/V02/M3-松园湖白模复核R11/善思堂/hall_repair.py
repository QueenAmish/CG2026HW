"""Evidence-led R11 display corrections to the original Shansi Hall exterior."""

import json
from math import radians

import bpy
from mathutils import Matrix, Vector
import numpy as np


WORLD = Matrix.Translation((198.889020,360.545985,0)) @ Matrix.Rotation(radians(-9.82671),4,"Z")
LOCAL = WORLD.inverted()
PART = "SYSU-SC-DRAFT-PART-000287"
REVISION = "SYSU-SC-R11-386-EXTERIOR-D01"
PREFIX = "R11.386."
LEVELS = (("L1",10.30),("L2",13.98),("L3",17.94),("L4",21.70),("L5",25.30),("L6",28.90))
UV_LAYER = "R10 Surface Metres"
BOX = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


class MeshParts:
    def __init__(self,materials):
        self.materials = materials
        self.vertices = []
        self.faces = []
        self.slots = []

    def add(self,vertices,faces,slot=0):
        delta = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(i+delta for i in face) for face in faces)
        self.slots.extend([slot]*len(faces))

    def box(self,a,b,slot=0):
        x,y,z = a
        u,v,w = b
        self.add([(x,y,z),(u,y,z),(u,v,z),(x,v,z),(x,y,w),(u,y,w),(u,v,w),(x,v,w)],BOX,slot)

    def xprism(self, edge_x, far_x, yz, slot=0):
        n = len(yz)
        vertices = [(x,y,z) for x in (edge_x,far_x) for y,z in yz]
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        for i in range(n):
            j = (i+1)%n
            faces.append((i,j,n+j,n+i))
        self.add(vertices,faces,slot)

    def beam(self,a,b,width,depth,slot=0):
        a,b = Vector(a),Vector(b)
        direction = (b-a).normalized()
        clear = Vector((1,0,0))
        transverse = (clear-direction*clear.dot(direction)).normalized()
        up = direction.cross(transverse)
        verts = [p+transverse*(width*.5*du)+up*(depth*.5*dv)
                 for p in (a,b) for du,dv in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.add(verts,BOX,slot)

    def data(self,name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices,[],self.faces)
        for mat in self.materials:
            mesh.materials.append(mat)
        mesh.update()
        mesh.polygons.foreach_set("material_index",np.asarray(self.slots,dtype=np.int32))
        return mesh


def key(obj):
    return str(obj.get("component_id",obj.name)).rsplit(":",1)[-1]


def materia(name):
    return next(m for m in bpy.data.materials if m.get("r10_finish_part")=="000287"
                and m.get("r10_finish_key")==name)


def _srgb(hex_value):
    a = (int(hex_value[i:i+2],16)/255 for i in (0,2,4))
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in a)+(1,)


def finish(name, color, roughness, metal=0):
    label = "R11 386 · "+name
    found = bpy.data.materials.get(label)
    if found:
        return found
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = _srgb(color)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    material.diffuse_color = _srgb(color)
    return material


def roof_finish():
    label = "R11 386 · 北台阶绿面"
    found = bpy.data.materials.get(label)
    if found:
        return found
    result = materia("roof").copy()
    result.name = label
    if "r10_finish_key" in result:
        del result["r10_finish_key"]
    result.diffuse_color = _srgb("576B51")
    for node in result.node_tree.nodes:
        if node.label=="Surface reflectance":
            node.inputs[1].default_value = _srgb("3A5140")
            node.inputs[2].default_value = _srgb("658060")
    return result


def local_vertices(obj):
    transform = LOCAL @ obj.matrix_world
    return [transform @ xyz.co for xyz in obj.data.vertices]


def local_bounds(obj):
    pts = local_vertices(obj)
    return [tuple(f(v[k] for v in pts) for k in range(3)) for f in (min,max)]


def _collection(source, title):
    owner = source.users_collection[0]
    previous = next((child for child in owner.children if child.name==title), None)
    if previous:
        return previous
    result = bpy.data.collections.new(title)
    result["display_option"] = REVISION
    owner.children.link(result)
    return result


def _metadata(obj, source, short, role, identifiers, evidence, level):
    obj["component_id"] = PREFIX+short
    obj["part_id"] = source["part_id"]
    obj["entity_id"] = source["entity_id"]
    obj["geometry_revision"] = REVISION
    obj["source_geometry_revision"] = source.get("geometry_revision","")
    obj["display_option"] = REVISION
    obj["reference_component"] = key(source)
    obj["source_ids_json"] = json.dumps(identifiers,ensure_ascii=False)
    obj["evidence_state"] = evidence
    obj["role"] = role
    obj["level_id"] = level


def _uv(obj):
    mesh = obj.data
    layer = mesh.uv_layers.new(name=UV_LAYER,do_init=False)
    values = []
    for face in mesh.polygons:
        normal = face.normal
        vertical = abs(normal.z)<.7
        for j in face.loop_indices:
            p = mesh.vertices[mesh.loops[j].vertex_index].co
            values.append((p.y if vertical and abs(normal.x)>abs(normal.y) else p.x,p.z if vertical else p.y))
    layer.uv.foreach_set("vector",np.asarray(values,dtype=np.float32).ravel())


def new(collection,short,mesh,source,role,refs,evidence="photo_estimated",level=""):
    label = PREFIX+short
    obj = bpy.data.objects.new(label,mesh.data(label))
    collection.objects.link(obj)
    obj.matrix_world = WORLD
    _metadata(obj,source,short,role,refs,evidence,level)
    if any(mat.get("r10_finish_key") in {"terracotta","terracotta_dark","door_wood","steel","bronze"} for mat in mesh.materials):
        _uv(obj)
    if role in {"guardrail","door","wall"}:
        obj["walk_role"]="obstacle"
    return obj


def archive(source, candidate):
    source["r11_original_render_hidden"] = bool(source.hide_render)
    source["r11_original_layer_hidden"] = bool(source.hide_get())
    source["r11_display_successor"] = candidate["component_id"]
    source.hide_render = True
    source.hide_set(True)


def entry(by, collection):
    portal = by["entry.brick_portal"]
    wood = finish("南门暖深色框","66392C",.44,.06)
    ivory = materia("painted_trim")
    aluminium = materia("window_frame")
    glass = materia("curtainwall_glass")
    stone = materia("sills")
    old_brick = materia("terracotta")
    curtain = MeshParts([aluminium,glass,ivory])
    left,right = 13.54,25.32
    y0,y1 = -2.205,-2.064
    z0,z1 = 16.81,18.15
    cuts = np.linspace(left,right,8)
    rows = (z0,17.40,z1)
    for row in rows:
        curtain.box((left-.018,y0,row-.044),(right+.018,y1,row+.044),2)
    for cut in cuts:
        curtain.box((cut-.038,y0,z0),(cut+.038,y1,z1),0)
    for a,b in zip(cuts,cuts[1:]):
        for c,d in zip(rows,rows[1:]):
            curtain.box((a+.035,-2.146,c+.039),(b-.035,-2.120,d-.039),1)
    # Fixed sidelights stop well outside the walking lanes between the saved leaves.
    for a,b in ((13.54,16.77),(22.23,25.32)):
        bays = np.linspace(a,b,3)
        for x in bays:
            curtain.box((x-.043,y0,14.04),(x+.043,y1,z0),0)
        for z in (14.10,15.50,16.79):
            curtain.box((a,y0,z-.041),(b,y1,z+.041),0)
        for u,v in zip(bays,bays[1:]):
            for low,high in ((14.10,15.50),(15.50,16.79)):
                curtain.box((u+.038,-2.141,low+.038),(v-.038,-2.114,high-.038),1)
    overlays = [new(collection,"entry.outer-transom",curtain,portal,"window",("E-GAL-S","E-GAL-SW"),level="L2")]
    frame = MeshParts([wood,old_brick,stone])
    for x0,x1 in ((16.762,16.876),(22.142,22.263)):
        frame.box((x0,-.355,13.984),(x1,-.221,16.849))
    frame.box((16.762,-.363,16.724),(22.263,-.202,16.865))
    for a,b in ((13.59,15.03),(23.79,25.25)):
        frame.box((a,-2.279,13.98),(b,-1.986,14.489),1)
        frame.box((a-.015,-2.298,14.488),(b+.015,-1.956,14.560),2)
    overlays.append(new(collection,"entry.recessed-inner-frame",frame,by["entry.bottom_track"],"detail",
                        ("E-GAL-S","E-OPENING-2002"),level="L2"))
    brackets = MeshParts([ivory])
    for x in (13.72,16.60,22.16,25.15):
        brackets.xprism(x-.118,x+.118,((-2.44,18.098),(-.43,18.098),(-.43,17.64),(-1.43,17.65),(-2.44,17.905)))
    overlays.append(new(collection,"entry.hood-corbel-returns",brackets,by["entry.glass_hood.beam"],"beam",
                        ("E-GAL-S","E-GAL-SW"),"inferred","L2"))
    original_crest = by.get("R10.386.detail.lake.emblem.cast")
    if original_crest:
        trim = MeshParts([finish("南门校徽深银","2F625C",.53,.22)])
        crest_parts = [(11+(.395*(v.y-1.60)),-3.185-.45*(v.x-60.186),20.29+.395*(v.z-18.22))
                       for v in local_vertices(original_crest)]
        trim.add(crest_parts,[tuple(p.vertices) for p in original_crest.data.polygons])
        overlays.append(new(collection,"entry.stamped-emblem",trim,by["entry.ring.relief"],"sign",
                            ("E-GAL-S","SYSU-EMBLEM"),level="portal"))
    return overlays


def east_window_bands(by, collection):
    ivory = materia("painted_trim")
    stone = materia("sills")
    bright = MeshParts([ivory,stone])
    for _,z in LEVELS[2:]:
        bright.box((39.76,9.13,z+.36),(40.265,33.44,z+.572),1)
        bright.box((39.79,9.11,z+2.605),(40.11,33.44,z+2.765))
    for y in (9.25,13.55,17.90,22.62,27.12,31.67,33.28):
        bright.box((39.78,y-.085,18.278),(40.262,y+.085,32.95))
    bright.box((39.532,9.07,32.946),(40.39,33.50,33.123))
    wings = [new(collection,"east.continuous-window-ledges",bright,by["E.L4.lake_bays"],"detail",
                 ("E-LAKE","E-DRONE"),level="L3–L6")]
    mounts = MeshParts([stone,materia("steel")])
    for level,z in LEVELS[2:]:
        for index in range(3):
            low, high = local_bounds(by[f"E.{level}.ac.{index:02}"])
            y = (low[1]+high[1])*.5
            mounts.box((39.84,y-.42,z+.23),(40.468,y+.41,z+.312))
            for t in (y-.31,y+.31):
                mounts.box((39.86,t-.033,z+.089),(40.372,t+.034,z+.235),1)
    wings.append(new(collection,"east.condenser-supporting-bands",mounts,by["E.L4.ac.00"],"equipment",
                     ("E-LAKE","E-GAL-S"),"inferred","L3–L6"))
    screen = MeshParts([materia("terracotta"),ivory])
    screen.box((39.44,.13,32.242),(39.91,8.24,34.391))
    screen.box((38.67,.12,32.242),(39.45,.53,34.391))
    screen.box((38.67,7.85,32.242),(39.45,8.25,34.391))
    screen.box((39.396,.083,34.391),(39.96,8.291,34.463),1)
    for z in (32.52,32.94,33.35,33.78):
        screen.box((39.892,.73,z),(40.118,7.65,z+.102),1)
    wings.append(new(collection,"east.southern-roof-screen",screen,by["E.L6.head_above_annex"],"wall",
                     ("E-LAKE","E-DRONE"),"photo_estimated","roof"))
    return wings


def east_stairs(by, collection):
    ivory,stone = materia("painted_trim"),materia("sills")
    result = []
    for index,((low,z),(high,top)) in enumerate(zip(LEVELS,LEVELS[1:])):
        step_prefix = f"stairs.east.{low}.run1.step"
        checked = sorted((obj for name,obj in by.items() if name.startswith(step_prefix)),key=key)
        lo,hi = local_bounds(checked[-1])
        mid = hi[2]
        y0 = local_bounds(checked[0])[0][1]
        platform = by[f"stairs.east.{low}.mid_platform"]
        _,pmax = local_bounds(platform)
        facade = MeshParts([ivory,stone])
        facade.xprism(41.609,41.823,((35.05,z-.21),(y0,z-.21),(hi[1],mid-.234),
                                    (pmax[1]-.019,mid-.234),(pmax[1]-.019,mid+1.055),
                                    (hi[1],mid+1.055),(y0,z+1.055),(35.05,z+1.055)))
        facade.xprism(41.586,41.845,((35.05,z+1.038),(y0,z+1.038),(hi[1],mid+1.038),
                                    (pmax[1]-.015,mid+1.038),(pmax[1]-.015,mid+1.086),
                                    (hi[1],mid+1.086),(y0,z+1.086),(35.05,z+1.086)),1)
        display = new(collection,f"east.folded-stair-opaque-fascia.{index+1}",facade,
                      by[f"stairs.east.saw_fascia.{index}.0"],"guardrail",("E-LAKE","E-DRONE"),
                      "photo_estimated",f"{low}–{high}")
        display["railing_clear_inside_local_x"]=41.586
        for index2 in (0,1):
            archive(by[f"stairs.east.saw_fascia.{index}.{index2}"],display)
        result.append(display)
    return result


def lake_brace(by, collection):
    stone,ivory = materia("sills"),materia("painted_trim")
    result = []
    for i in (1,2):
        src = by[f"lake.arc.diagonal_brace.{i}"]
        pts = np.asarray([list(v) for v in local_vertices(src)])
        origin = pts.mean(axis=0)
        _,_,axes = np.linalg.svd(pts-origin,full_matrices=False)
        along = (pts-origin)@axes[0]
        a,b = sorted((Vector(pts[along<0].mean(axis=0)),Vector(pts[along>=0].mean(axis=0))),key=lambda p:p.z)
        beam = MeshParts([ivory,stone])
        beam.beam(a,b,.51,.385)
        beam.box((b.x-.285,b.y-.275,13.458),(b.x+.285,b.y+.275,13.596),1)
        disp = new(collection,f"lake.brace.plate-{i}",beam,src,"column",("E-LAKE",),level="L1")
        disp["lower_anchor_local"] = list(a)
        disp["upper_anchor_local"] = list(b)
        archive(src,disp)
        result.append(disp)
    guard = by.get("R10.386.detail.lake.lower.circular_guard")
    if guard:
        slot = guard.material_slots[0]
        slot.link = "OBJECT"
        slot.material = finish("临湖圆护墙本色浅灰石","E3E0D3",.69)
    return result


def north_roof(by):
    obj = by["roof.north_step.slab"]
    obj.data = obj.data.copy()
    obj.data.materials.append(roof_finish())
    i = len(obj.data.materials)-1
    faces = 0
    rotation = (LOCAL@obj.matrix_world).to_3x3()
    for p in obj.data.polygons:
        if (rotation @ p.normal).z > .91:
            p.material_index = i
            faces += 1
    obj["r11_roof_finish_evidence"] = "E-DRONE · 02:08–02:12"
    return faces


def apply(scene):
    """Join the R11 Shansi exterior display pieces without remodelling the original."""
    by = {key(obj):obj for obj in scene.objects if obj.type=="MESH" and obj.get("part_id")==PART}
    done = [obj["component_id"] for obj in by.values() if obj.get("display_option")==REVISION]
    if done:
        return {"already_applied":True,"new_components":done}
    bpy.context.view_layer.update()
    collection = _collection(by["entry.brick_portal"],"386 · R11 外壳独立修正")
    objects = entry(by,collection)+east_window_bands(by,collection)+east_stairs(by,collection)+lake_brace(by,collection)
    roof_faces = north_roof(by)
    bpy.context.view_layer.update()
    appeared = {obj["component_id"] for obj in objects}
    return {
        "part_id":PART,"revision":REVISION,"new_components":[obj["component_id"] for obj in objects],
        "north_roof_upper_finish_faces":roof_faces,
        "hidden_originals":{name:obj["r11_display_successor"] for name,obj in by.items()
                            if obj.get("r11_display_successor") in appeared},
    }
