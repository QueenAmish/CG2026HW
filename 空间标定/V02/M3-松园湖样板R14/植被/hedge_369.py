"""Build the photographed trimmed shrubs in the two existing 369 stair beds."""

from math import cos, sin, tau, radians, hypot
from pathlib import Path
import random
import sys

import bpy
from mathutils import Vector
import numpy as np

HERE = Path(__file__).resolve().parent
V02 = HERE.parents[1]
sys.path[:0] = [str(V02 / "M3-松园湖精修R10" / "乔木"), str(V02/"M3-松园湖实景深化R12"/"植被")]
from tree_geometry import Geometry, GOLDEN, horizontal, leaf_material, shoots_on_points, wood_path, point_on
from site_support import bvh, triangles, world_vertices

PREFIX = "R14/VEGETATION/369/SOUTH-HEDGE/"
SOURCE = "R14-PH-369-20260510"
PART = "SYSU-SC-DRAFT-PART-000277"
GYM_CENTER = (422.068590,450.736351)
A = radians(-4.13717)
C, S = cos(A), sin(A)
UP = Vector((0,0,1))
PALE = (.150,.260,.040)
MID = (.078,.184,.028)
WINE = (.131,.041,.054)
FORMS = {
    "green": ("阶旁绿叶低篱",MID),
    "lit": ("短端亮黄绿低篱",PALE),
    "wine": ("东侧低端棕红低篱",WINE),
}


def xy(u,v):
    return GYM_CENTER[0]+u*C-v*S, GYM_CENTER[1]+u*S+v*C


def closed_plant(rng,variant):
    mesh = Geometry()
    phase = rng.uniform(0,tau)
    upright = (.36,.43,.46,.40,.49,.42)[variant]
    span = (.225,.238,.211,.231,.233,.248)[variant]
    for side in range(15+variant%2):
        d = horizontal(phase + side*GOLDEN+rng.uniform(-.18,.18))
        other = UP.cross(d)
        rim = span*rng.uniform(.66,1.09)
        center = d*rng.uniform(.012,.074)-UP*.025
        tip = d*rim + UP*(upright*rng.uniform(.72,1.01))
        branch = wood_path(center,tip,span*rng.uniform(-.19,.19),.024,other,4)
        mesh.tube(branch,[.0093,.0066,.005,.0029,.001],6,rng,ridges=.13)
        for j in range(8):
            p = point_on(branch,.24+.73*j/8.)
            pointing = (d*.53 + other*(-1)**j*rng.uniform(.49,.85) + UP*rng.uniform(-.15,.28)).normalized()
            end = p+pointing*rng.uniform(.035,.069)
            mesh.tube([p,end],[.0021,.00077],4,rng,ridges=.01)
            for k in range(6):
                base = p.lerp(end,.13+k*.167)
                blade = (pointing*rng.uniform(.32,.67)+UP.cross(pointing)*(-1)**k
                         *rng.uniform(.54,.95)+UP*rng.uniform(-.29,.37)).normalized()
                length = rng.uniform(.029,.050)
                mesh.blade(base,blade,length,length*rng.uniform(.42,.58),rng,
                           rng.betavariate(2.0,2.4),roll=.56)
    return mesh


def material_wood():
    label = "R14 · 369 南阶低篱木枝"
    found = bpy.data.materials.get(label)
    if found is not None:
        return found
    found = bpy.data.materials.new(label)
    found.diffuse_color=(.102,.071,.041,1)
    found.use_nodes=True
    ns=found.node_tree.nodes
    principled=ns.get("Principled BSDF")
    principled.inputs["Base Color"].default_value=found.diffuse_color
    principled.inputs["Roughness"].default_value=.76
    return found


def mulch_surface(obj):
    name = "GYM369_soil · R14 篱下熟土"
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.diffuse_color = (.092,.071,.039,1)
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links.new
        shader = nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value=.91
        coords=nodes.new("ShaderNodeTexCoord")
        noise=nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=31
        noise.inputs["Detail"].default_value=3.7
        links(coords.outputs["Object"],noise.inputs["Vector"])
        shade=nodes.new("ShaderNodeValToRGB")
        shade.color_ramp.elements[0].position=.19
        shade.color_ramp.elements[0].color=(.045,.032,.016,1)
        shade.color_ramp.elements[1].position=.85
        shade.color_ramp.elements[1].color=(.136,.101,.052,1)
        links(noise.outputs["Fac"],shade.inputs[0])
        links(shade.outputs["Color"],shader.inputs["Base Color"])
        bump=nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value=.018
        bump.inputs["Strength"].default_value=.29
        links(noise.outputs["Fac"],bump.inputs["Height"])
        links(bump.outputs["Normal"],shader.inputs["Normal"])
    old = [i for i,m in enumerate(obj.data.materials) if m and "soil" in m.name.lower()]
    if len(old)!=1:
        raise ValueError("现有南阶种植土面槽位有变化。")
    if obj.data.users>1:
        obj.data=obj.data.copy()
    obj.data.materials[old[0]]=mat


def group_tree(key,plants):
    g = bpy.data.node_groups.new(f"R14 · 369 南阶低篱 · {key}","GeometryNodeTree")
    g.interface.new_socket(name="Geometry",in_out="INPUT",socket_type="NodeSocketGeometry")
    g.interface.new_socket(name="Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    n,l=g.nodes,g.links.new
    start,end,inst=n.new("NodeGroupInput"),n.new("NodeGroupOutput"),n.new("GeometryNodeInstanceOnPoints")
    coll=n.new("GeometryNodeCollectionInfo")
    coll.inputs["Collection"].default_value=plants
    coll.inputs["Separate Children"].default_value=True
    coll.inputs["Reset Children"].default_value=True
    inst.inputs["Pick Instance"].default_value=True
    start.location=(-580,260);end.location=(210,260)
    coll.location=(-580,65);inst.location=(-30,260)
    l(start.outputs["Geometry"],inst.inputs["Points"])
    l(coll.outputs["Instances"],inst.inputs["Instance"])
    for i,(name,data_type,port) in enumerate((
            ("shoot_variant","INT","Instance Index"),
            ("shoot_scale","FLOAT_VECTOR","Scale"),
            ("shoot_angles","FLOAT_VECTOR","Rotation"))):
        field=n.new("GeometryNodeInputNamedAttribute")
        field.data_type=data_type
        field.inputs["Name"].default_value=name
        field.location=(-580,-140-i*145)
        result=field.outputs["Attribute"]
        if port=="Rotation":
            rotation=n.new("FunctionNodeEulerToRotation")
            rotation.location=(-310,-430)
            l(result,rotation.inputs[0])
            result=rotation.outputs[0]
        l(result,inst.inputs[port])
    l(inst.outputs["Instances"],end.inputs["Geometry"])
    return g


def plant_asset(key):
    label,color=FORMS[key]
    coll = bpy.data.collections.new("R14 · 369 南阶 · "+label+"原型")
    wood = material_wood()
    low = leaf_material("R14 369 "+label,color,underside=True)
    high = leaf_material("R14 369 "+label,color)
    shapes=[]
    for n in range(6):
        variant=closed_plant(random.Random(70154+n*3211),n)
        name=f"R14 · 369 {label} · {n:02d}"
        mesh=variant.mesh(name,[wood,high,low],with_tone=True)
        obj=bpy.data.objects.new(name,mesh)
        obj["r14_hedge_variant"]=n
        coll.objects.link(obj)
        shapes.append((max(hypot(x,y) for x,y,z in variant.verts),
                       max(z for x,y,z in variant.verts),len(variant.faces)))
    return group_tree(key,coll),shapes


def accepted_soil(obj):
    p=world_vertices(obj)
    f=triangles(obj)
    soil = [i for i,m in enumerate(obj.data.materials) if m and "soil" in m.name.lower()]
    if not soil:
        raise ValueError("369 保存种植槽找不到土面材质。")
    triangle_owners=np.empty(len(obj.data.loop_triangles),dtype=np.int32)
    obj.data.loop_triangles.foreach_get("polygon_index",triangle_owners)
    materials=np.empty(len(obj.data.polygons),dtype=np.int32)
    obj.data.polygons.foreach_get("material_index",materials)
    return bvh(p,f[np.isin(materials[triangle_owners],soil)])


def depth(surface,x,y):
    point,normal,_,_=surface.ray_cast((x,y,24.),(0,0,-1),30.)
    return None if point is None or normal.z<.55 else float(point.z)


def check_radius(surface,x,y,radius):
    return all(depth(surface,x+radius*cos(k*tau/12),y+radius*sin(k*tau/12)) is not None
               for k in range(12))


def color_for(side,u,v):
    if side=="E" and v < -56.92 + .21*sin(u*2.3):
        return "wine"
    if side=="E" and v > -55.55 - .16*cos(u*2):
        return "lit"
    return "green"


def apply_hedges(scene,group):
    by = {o.get("component_id"):o for o in scene.objects}
    bed=by["369-S-planting-beds"]
    old=by["369-S-flower-bed-low-planting"]
    support=accepted_soil(bed)
    mulch_surface(bed)
    variants={}
    settings = {"W":(-13.60,-12.18), "E":(12.18,13.60)}
    record = []
    for side,(a,b) in settings.items():
        rng=random.Random(46259 if side=="W" else 58767)
        points={}
        for li,v0 in enumerate(np.arange(-58.08,-47.96,.307)):
            for j,u0 in enumerate(np.linspace(a,b,6)):
                u = float(u0+rng.uniform(-.065,.065)+.035*sin(li*2.1))
                v = float(v0+rng.uniform(-.055,.055))
                kind=color_for(side,u,v)
                if kind not in variants:
                    variants[kind]=plant_asset(kind)
                _, shapes=variants[kind]
                variant=rng.randrange(6)
                footprint,h,_=shapes[variant]
                radial=rng.uniform(.92,1.12)
                tall=.393 + .064*sin(.94*(v+57.5))+.043*(j%3) + rng.uniform(-.013,.023)
                if kind=="wine":
                    tall-=.053
                x,y=xy(u,v)
                z=depth(support,x,y)
                guard=footprint*radial+.019
                if z is None or not check_radius(support,x,y,guard):
                    continue
                transform=(radial,radial,tall/h)
                points.setdefault(kind,[]).append(((x,y,z-.0014),variant,transform,
                                                  (0.,0.,rng.uniform(-tau,tau)),guard,z,tall))
        total=sum(len(d) for d in points.values())
        if total<165:
            raise ValueError(f"369 实种床有效根位过少 {side}: {total}")
        for kind,coords in points.items():
            identity=PREFIX+side+"/"+kind.upper()
            obj=shoots_on_points(identity,[p[:4] for p in coords],variants[kind][0])
            group.objects.link(obj)
            obj["component_id"]=identity
            obj["entity_id"]="SYSU-SC-DRAFT-BLDG-000277"
            obj["part_id"]=PART
            obj["geometry_revision"]="R14-VEGETATION-01"
            obj["role"]="clipped_shrub"
            obj["source_ids"]=SOURCE
            obj["evidence_state"]="photo_estimated"
            obj["individual_taxon_state"]="unidentified"
            for key, idx in (("r14_contact_radius",4),("r14_ground_z",5),("r14_crown_z_extent_m",6)):
                obj.data.attributes.new(key,"FLOAT","POINT").data.foreach_set("value",[p[idx] for p in coords])
            location=np.asarray([p[0] for p in coords])
            record.append({"id":identity,"side":side,"form":kind,"instances":len(coords),
                           "relative_leaf_end_span_m":[min(q[6] for q in coords),max(q[6] for q in coords)],
                           "bedding_component":bed["component_id"],
                           "root_bounds_world":[location.min(0).tolist(),location.max(0).tolist()]})
    old.hide_render=True
    old.hide_viewport=True
    return record,old["component_id"]
