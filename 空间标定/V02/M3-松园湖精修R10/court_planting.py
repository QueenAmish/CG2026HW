"""Folded, tapered understory leaves planted only on the five archived court beds."""
import math
import random

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from scene_io import ROOT,read
from site_materials import pbr, connect, node


def leaf_material(code):
    mat,tree,shader=pbr("善思堂内院 · 阴生叶 "+code,code,.56)
    shader.inputs["Coat Weight"].default_value=.16
    leaf_back=node(tree,"ShaderNodeBsdfTranslucent","叶背漫透射",(405,-325))
    leaf_back.inputs[0].default_value=mat.diffuse_color
    blend=node(tree,"ShaderNodeMixShader","薄叶与反光",(692,60))
    blend.inputs[0].default_value=.23
    connect(tree,blend.inputs[1],shader.outputs[0])
    connect(tree,blend.inputs[2],leaf_back.outputs[0])
    out=tree.nodes.get("Material Output")
    out.location=(915,60)
    connect(tree,out.inputs["Surface"],blend.outputs[0])
    return mat


def blade(points, faces, slots, base, direction, size, width, roll, material):
    side=Vector((-direction.y,direction.x,0.))
    up=Vector((0,0,1))
    start=len(points)
    for i in range(7):
        t=i/6.
        center=base+size*(direction*(.2*t+.75*t*t)+up*(1.75*t-1.19*t*t)+side*(.16*roll*t*t))
        breadth=width*(.044+math.sin(math.pi*t)**.84)
        points.extend((center+side*breadth+up*breadth*(.12+roll*t*.55),
                       center+up*breadth*.45,
                       center-side*breadth+up*breadth*(.12-roll*t*.55),
                       center-up*.0014))
        if i:
            prior=start+(i-1)*4
            for j in range(4):
                k=(j+1)%4
                faces.append((prior+j,prior+4+j,prior+4+k,prior+k))
                slots.append(material)
    faces.extend(((start,start+1,start+2,start+3),(start+27,start+26,start+25,start+24)))
    slots.extend([material,material])


def make_underplants(parent):
    beds=read(ROOT/"乔木/court_support.json")
    swatches=[leaf_material(key) for key in ("416125","687E32","4A722F","78924A","716031")]
    rng=random.Random(37226)
    results=[]
    for n,row in enumerate(beds,1):
        points,faces,slots=[],[],[]
        xyids=[p[:2] for p in row["vertices"]]
        min_x,min_y=map(min,zip(*xyids))
        max_x,max_y=map(max,zip(*xyids))
        support=BVHTree.FromPolygons(row["vertices"],row["top_triangles"],all_triangles=True)
        centers=[]
        for _ in range(round((max_x-min_x)*(max_y-min_y)*35)):
            x=rng.uniform(min_x,max_x)
            y=rng.uniform(min_y,max_y)
            if any((x-p[0])**2+(y-p[1])**2<.135**2 for p in centers):
                continue
            hit=support.ray_cast((x,y,25),(0.,0.,-1),25)[0]
            if hit is None:
                continue
            if any(support.ray_cast((x+dx,y+dy,25),(0.,0.,-1.),25)[0] is None
                   for dx,dy in ((.105,0),(-.105,0),(0,.105),(0,-.105))):
                continue
            centers.append(list(hit))
            phi=rng.uniform(0,math.tau)
            count=rng.randint(7,12)
            size=rng.uniform(.12,.275)
            for j in range(count):
                angle=phi+j*2.39996+rng.uniform(-.43,.43)
                direction=Vector((math.cos(angle),math.sin(angle),0.))
                blade(points,faces,slots,hit-Vector((0,0,.014)),direction,
                      size*rng.uniform(.6,1.15),rng.uniform(.012,.035),rng.uniform(-.64,.64),
                      rng.choices(range(5),[4,2,5,3,1])[0])
        if not faces:
            continue
        mesh=bpy.data.meshes.new(f"内院 · 种植池 {n} 复叶")
        mesh.from_pydata(points,[],faces)
        for material in swatches:
            mesh.materials.append(material)
        mesh.polygons.foreach_set("material_index",slots)
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj["component_id"]=f"R10/GARDEN/COURT-BED/{n}"
        obj["source_component"]=row["name"]
        obj["evidence_status"]="inferred herb massing / E-COURT"
        parent.objects.link(obj)
        results.append({"id":obj["component_id"],"bed":row["name"],"rosettes":len(centers),
                        "sampled_supports":centers[::7],"blades":len(faces)//26})
    return results
