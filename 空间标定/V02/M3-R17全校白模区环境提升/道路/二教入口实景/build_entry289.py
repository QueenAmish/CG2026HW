"""Generate the N14 entry repair and verify the independent appending route."""

import json
from pathlib import Path
from random import Random
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

sys.path.insert(0,str(Path(__file__).resolve().parent))
from entry289_data import ASSET, FILE, FINAL, GROUP, HERE, PLAN, RECEIPT, WHITE, read, sha, write, xy
import entry289 as entry


PREFIX="R17.1 二教西口 · "


def solid_extrusion(outline,lower,upper,axis):
    face=[Vector((a,b,0)) for a,b in outline]
    indexed={tuple(p):i for i,p in enumerate(face)}
    cap=[tuple(v if isinstance(v,int) else indexed[tuple(v)] for v in triangle)
         for triangle in tessellate_polygon([face])]
    n=len(outline)
    if axis=="v":
        coords=[(a,cut,b) for cut in (lower,upper) for a,b in outline]
    else:
        coords=[(cut,a,b) for cut in (lower,upper) for a,b in outline]
    rings=cap+[tuple(i+n for i in reversed(f)) for f in cap]
    rings.extend([(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    return coords,rings


def fitted_object(scene,group,identity,points,faces,styles):
    center=Vector((*xy(16.,33.),7.5))
    loc=[Vector((*xy(a,b),z))-center for a,b,z in points]
    mesh=bpy.data.meshes.new(identity)
    mesh.from_pydata(loc,[],faces)
    mesh.update()
    if len(mesh.polygons)!=len(styles):
        raise ValueError("入口补件面槽长度不一致")
    for p,s in zip(mesh.polygons,styles,strict=True):
        p.material_index=s
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    volume=bm.calc_volume(signed=True)
    holes=sum(not edge.is_manifold for edge in bm.edges)
    if holes or volume<.00001:
        raise ValueError([identity,"入口补件截面未形成闭合实体",holes,volume])
    bm.to_mesh(mesh)
    bm.free()
    obj=bpy.data.objects.new(identity,mesh)
    obj.location=center
    obj["component_id"]=identity
    obj["r171_n14_entry_patch"]=1
    obj["source_part"]="SYSU-SC-DRAFT-PART-000289"
    obj["volume_m3"]=volume
    group.objects.link(obj)
    return obj


def stone_piece(scene,group,part):
    points,faces=solid_extrusion(part["cross"],part["v0"],part["v1"],"v")
    obj=fitted_object(scene,group,part["id"],points,faces,[0]*len(faces))
    obj["evidence_level"]="inferred"
    obj["source_component"]="SITE-west-approach-decks"
    obj.data.materials.append(make_white("承托"))
    return obj


def brick_piece(scene,group,walls,index):
    points=[];faces=[];materials=[]
    rng=Random(389*100+index)
    for wall in walls:
        horizontal=(wall["v0"]+.014,wall["v1"]-.014) if wall["face"]=="west" else (wall["u0"]+.015,wall["u1"]-.027)
        bottom,upper=wall["z0"]+.024,wall["z1"]-.015
        pitch=.064
        if wall["face"]=="west":
            axis="u";plane=wall["u0"];direction=-1
        else:
            axis="v"
            plane,direction=(wall["v0"],-1) if wall["face"]=="south" else (wall["v1"],1)
        for row in range(15):
            low=bottom+row*pitch
            high=min(low+pitch-.008,upper)
            if high-low<.034:
                break
            along=horizontal[0]-(.118 if row%2 else 0)
            frame_width=.236
            for col in range(36):
                a=max(along+frame_width*col+.003,horizontal[0])
                b=min(along+frame_width*(col+1)-.006,horizontal[1])
                if a>horizontal[1]:
                    break
                if b-a<.045:
                    continue
                clip=rng.uniform(.0017,.0036)
                shell=[(a+clip,low),(b-clip,low),(b,low+clip),(b,high-clip),
                       (b-clip,high),(a+clip,high),(a,high-clip),(a,low+clip)]
                inner=plane-direction*.006
                outer=plane+direction*rng.uniform(.007,.013)
                volume,polys=solid_extrusion(shell,min(inner,outer),max(inner,outer),axis)
                start=len(points)
                points.extend(volume)
                faces.extend(tuple(v+start for v in polygon) for polygon in polys)
                pigment=rng.choice((0,0,1,2,2,3))
                materials.extend([pigment]*len(polys))
    identity=f"R171/000289/N14/PLANTER-BRICK-{index+1:02d}"
    obj=fitted_object(scene,group,identity,points,faces,materials)
    obj["evidence_level"]="photo_estimated"
    obj["source_component"]="SITE-west-planters"
    for i in range(4):
        obj.data.materials.append(make_white("花池砖",i))
    # Appending Blender slots to an empty mesh may clamp earlier per-face material indices.
    obj.data.polygons.foreach_set("material_index",materials)
    return obj


def make_white(name,i=0):
    label=f"N14 白模 · {name} {i+1}"
    m=bpy.data.materials.get(label)
    if m:
        return m
    m=bpy.data.materials.new(label)
    grey=.58+.025*i
    m.diffuse_color=(grey,grey,grey,1)
    m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=m.diffuse_color
    return m


def node(tree,kind,label,x,y):
    n=tree.nodes.new(kind)
    n.label=label
    n.location=(x,y)
    return n


def make_finish(brick,idx=0):
    title=("花池旧红砖 "+str(idx+1)) if brick else "支承面及踏步接槎"
    m=bpy.data.materials.new(PREFIX+title)
    m.use_nodes=True
    base=(.267,.117,.076) if brick else (.434,.410,.372)
    factor=(.87,.96,1.02,1.13)[idx] if brick else 1.
    base=tuple(x*factor for x in base)
    m.diffuse_color=(*base,1.)
    t=m.node_tree
    b=t.nodes.get("Principled BSDF")
    b.location=(560,100)
    t.nodes.get("Material Output").location=(870,100)
    b.inputs["Roughness"].default_value=.80 if brick else .70
    n=node(t,"ShaderNodeNewGeometry","米制砖石与接地",-820,220)
    noise=node(t,"ShaderNodeTexNoise","小颗粒和较旧表面",-550,-70)
    noise.inputs["Scale"].default_value=245 if brick else 344
    noise.inputs["Detail"].default_value=2.9
    t.links.new(n.outputs["Position"],noise.inputs["Vector"])
    bump=node(t,"ShaderNodeBump","浅蚀微面",300,-120)
    bump.inputs["Strength"].default_value=.26 if brick else .18
    bump.inputs["Distance"].default_value=.0039 if brick else .0018
    t.links.new(noise.outputs["Fac"],bump.inputs["Height"])
    t.links.new(bump.outputs["Normal"],b.inputs["Normal"])
    broad=node(t,"ShaderNodeTexNoise","潮印与局部褪色",-550,260)
    broad.inputs["Scale"].default_value=5.1 if brick else 13.2
    broad.inputs["Detail"].default_value=2.4
    t.links.new(n.outputs["Position"],broad.inputs["Vector"])
    pigment=node(t,"ShaderNodeValToRGB","老砖与石面色差",30,230)
    ramp=pigment.color_ramp
    ramp.elements[0].position=.21
    ramp.elements[1].position=.83
    ramp.elements[0].color=(*(c*(.78 if brick else .89) for c in base),1.)
    ramp.elements[1].color=(*(c*1.07 for c in base),1.)
    t.links.new(broad.outputs["Fac"],pigment.inputs["Fac"])
    t.links.new(pigment.outputs["Color"],b.inputs["Base Color"])
    return m


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    return bpy.context.scene


def save(path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)


def white():
    scene=open_scene(FILE)
    scene.view_layers[0].update()
    original=entry.source_digest(entry.target(scene))
    old=entry.camera_hits(scene)
    plan=read(PLAN)
    group=bpy.data.collections.new(GROUP)
    group[entry.FLAG]=1
    scene.collection.children.link(group)
    stone_piece(scene,group,plan["addition"])
    for i in range(2):
        brick_piece(scene,group,[x for x in plan["brick_walls"] if x["set"]==i],i)
    scene.view_layers[0].update()
    receipt={"original_fingerprints":original,"added_fingerprints":{entry.cid(o):entry.digest(o) for o in group.objects},
             "n14_before":old,"volumes_m3":{entry.cid(o):o["volume_m3"] for o in group.objects}}
    write(RECEIPT,receipt)
    save(WHITE)
    white_review()


def white_review():
    report=entry.review_geometry(open_scene(WHITE))
    report["sha256"]=sha(WHITE)
    write(HERE/"二教白模独立复验.json",report)
    print("N14_WHITE",report["passed"],report["front_support_screen_hits"],report["route_errors"][:4],flush=True)
    if not report["passed"]:
        raise ValueError("原位白模的支承或净空复验失败")


def pbr():
    scene=open_scene(WHITE)
    if not entry.review_geometry(scene)["passed"]:
        raise ValueError("白模复验尚未通过")
    group=entry.group(scene)
    variants=[make_finish(True,i) for i in range(4)]
    ground=make_finish(False)
    for obj in group.objects:
        new=[ground] if entry.cid(obj)==entry.SUPPORT else variants
        for slot,m in zip(obj.material_slots,new,strict=True):
            slot.material=m
    bpy.data.libraries.write(str(ASSET),{group},fake_user=True,compress=True)
    scene=open_scene(FILE)
    first=entry.apply(scene)
    repeat=entry.apply(scene)
    undo=entry.rollback(scene)
    again=entry.apply(scene)
    if not first["applied"] or repeat["applied"] or not undo["unlinked"] or first!=again:
        raise ValueError("N14 追加、重入或撤回不一致")
    save(FINAL)
    scene=open_scene(FINAL)
    report=entry.review(scene)
    interior=scene.collection.children.get("R17_In_000289")
    if interior is None:
        raise ValueError("N14 仅外观回读需要对应的原内景集合以复现切换")
    scene.collection.children.unlink(interior)
    entry.rollback(scene)
    outside_applied=entry.apply(scene)
    outside=entry.review(scene)
    if not outside_applied["applied"] or not outside["passed"]:
        raise ValueError("N14 仅外观追加与回读失败")
    report["exterior_only"]={"passed":outside["passed"],"routes":outside["route_stations"],
                             "front_support_hits":outside["front_support_screen_hits"]}
    report.update({"sha256":sha(FINAL),"asset_sha256":sha(ASSET),
                   "append":first,"repeat":repeat,"rollback":undo,"reappend":again})
    write(HERE/"二教装配独立复验.json",report)
    print("N14_PBR",report["passed"],report["asset_sha256"],flush=True)
    if not report["passed"]:
        raise ValueError("N14 材质接合重开未通过")


if __name__=="__main__":
    {"white":white,"white-review":white_review,"pbr":pbr}[sys.argv[sys.argv.index("--")+1]]()
