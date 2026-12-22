"""Small folded leaf solids for the shaded lawn beneath existing tree crowns."""

from math import cos, pi, sin
from random import Random

import bpy
import numpy as np


def material(name, color):
    m=bpy.data.materials.new("R11 枯叶 · "+name)
    m.diffuse_color=(*color,1.)
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(*color,1.)
    shader.inputs["Roughness"].default_value=.86
    shader.inputs["Specular IOR Level"].default_value=.16
    return m


def prototype(i,mats):
    rng=Random(3136+i*1901)
    length=rng.uniform(.078,.169)
    width=rng.uniform(.044,.064)
    curl=rng.uniform(.008,.024)
    twist=rng.uniform(-.016,.016)
    rows=7
    shape=[]
    for j in range(rows):
        u=j/(rows-1)
        peak=max(.025, sin(pi*u)**.88)
        s=(u-.5)*length
        for side in (-1,0,1):
            bend=side*peak*width/2.
            z=.002+curl*(u**3 + .25*(1-u)**2) + (0.004*peak if side==0 else .002*side*peak)
            z+=twist*side*peak*(u-.37)
            shape.append((s,bend,z))
    faces=[]
    for j in range(rows-1):
        for k in (0,1):
            a=j*3+k
            faces.append((a,a+3,a+4,a+1))
    sides={}
    for face in faces:
        for a,b in zip(face,(*face[1:],face[0]),strict=True):
            if (b,a) in sides:
                del sides[(b,a)]
            else:
                sides[a,b]=True
    n=len(shape)
    bottom=[(x,y,z-.0018) for x,y,z in shape]
    base=[tuple(j+n for j in reversed(face)) for face in faces]
    band=[(b,a,a+n,b+n) for a,b in sides]
    mesh=bpy.data.meshes.new(f"R11 腐叶原型 {i:02d}")
    mesh.from_pydata([*shape,*bottom],[],[*faces,*base,*band]);mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError("枯叶网格未闭合。")
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index",[i%len(mats)]*len(mesh.polygons))
    obj=bpy.data.objects.new(mesh.name,mesh)
    obj["component_id"]=f"R11.LITTER.FORM.{i:02d}"
    return obj


def litter_nodes():
    mats=[material(label,rgb) for label,rgb in (
        ("湿阴褐",(.141,.088,.040)),("旧叶脉黄棕",(.224,.144,.059)),("灰褐卷叶",(.164,.132,.069)),
        ("深赭叶",(.096,.062,.034)),("少量浅赭",(.262,.193,.097)))]
    source=bpy.data.collections.new("R11 · 闭合枯叶原型")
    for i in range(9):
        source.objects.link(prototype(i,mats))
    group=bpy.data.node_groups.new("R11 · 树下地被枯叶","GeometryNodeTree")
    for io in ("INPUT","OUTPUT"):
        group.interface.new_socket(name="Geometry",in_out=io,socket_type="NodeSocketGeometry")
    n,l=group.nodes,group.links
    begin=n.new("NodeGroupInput");begin.location=(-600,210)
    end=n.new("NodeGroupOutput");end.location=(350,200)
    bank=n.new("GeometryNodeCollectionInfo");bank.location=(-600,0)
    bank.inputs["Collection"].default_value=source
    bank.inputs["Separate Children"].default_value=True
    bank.inputs["Reset Children"].default_value=True
    grow=n.new("GeometryNodeInstanceOnPoints");grow.location=(101,170)
    grow.inputs["Pick Instance"].default_value=True
    l.new(bank.outputs["Instances"],grow.inputs["Instance"])
    l.new(begin.outputs[0],grow.inputs["Points"])
    for key,kind,target,vertical in (("shape","INT","Instance Index",-166),("spin","FLOAT_VECTOR","Rotation",-318),
                                      ("size","FLOAT_VECTOR","Scale",-468)):
        attribute=n.new("GeometryNodeInputNamedAttribute");attribute.data_type=kind;attribute.location=(-600,vertical)
        attribute.inputs["Name"].default_value=key
        value=attribute.outputs["Attribute"]
        if target=="Rotation":
            angle=n.new("FunctionNodeEulerToRotation");angle.location=(-335,vertical);l.new(value,angle.inputs[0]);value=angle.outputs[0]
        l.new(value,grow.inputs[target])
    l.new(grow.outputs[0],end.inputs[0])
    return group


def emit_litter(parent, rows):
    if not rows:
        return None
    xyz,sizes,rots,forms=zip(*rows,strict=True)
    mesh=bpy.data.meshes.new("R11 · 枯叶落点")
    mesh.from_pydata(xyz,[],[]);mesh.update()
    for key,kind,slot,value in (("shape","INT","value",forms),("spin","FLOAT_VECTOR","vector",rots),
                                 ("size","FLOAT_VECTOR","vector",sizes)):
        mesh.attributes.new(key,kind,"POINT").data.foreach_set(slot,np.ascontiguousarray(value).ravel())
    obj=bpy.data.objects.new(mesh.name,mesh);parent.objects.link(obj)
    obj["component_id"]="R11.PLANTS.WOODLAND-LITTER"
    obj["evidence_state"]="inferred"
    obj["instance_count"]=len(rows)
    obj.modifiers.new("闭合卷叶实例","NODES").node_group=litter_nodes()
    return obj
