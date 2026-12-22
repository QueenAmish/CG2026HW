"""Site-only, reversible 609 shore repair with a separately selected whole-lake display trial."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from dining_shore_data import ALONG, AUDIT, GROUND_ID, GROUP, LAKE, ORIGIN, PATCH_ID, PLAN, TREES, cid, read,xy


FLAG="r171_dining_609_shore_mode"
ORIGINAL="r171_dining_609_original_mesh"
WATER=PATCH_ID+"/WATER-RETURN"
RING=PATCH_ID+"/CONTINUOUS-SHOULDER"
FEET=PATCH_ID+"/ARCH-BRIDGE-FEET"


def object_table(scene):
    return {cid(o):o for o in scene.objects if o.type=="MESH"}


def group(scene):
    return next((c for c in scene.collection.children if FLAG in c),None)


def world_uv(obj):
    count=len(obj.data.vertices)
    vertices=np.empty((count,3),dtype="f4")
    obj.data.vertices.foreach_get("co",vertices.ravel())
    t=np.asarray(obj.matrix_world,dtype=float)
    w=vertices.astype(float)@t[:3,:3].T+t[:3,3]
    uv=(w[:,:2]-ORIGIN)@np.asarray((ALONG,LAKE)).T
    return vertices,np.column_stack((uv,w[:,2]))


def key(p):
    return tuple(np.round(p,6))


def restore_faces(mesh,replacement,parents):
    for a in mesh.attributes:
        if a.domain!="FACE" or a.name in {"material_index","sharp_face"}:
            continue
        if a.data_type not in {"BOOLEAN","INT","FLOAT"}:
            raise ValueError(f"未知原岸面属性 {a.name}")
        old=[v.value for v in a.data]
        b=replacement.attributes.get(a.name) or replacement.attributes.new(a.name,a.data_type,"FACE")
        b.data.foreach_set("value",[old[i] for i in parents])


def mean_normals(source,result,original_parents,changed):
    if not source.has_custom_normals:
        return
    xyz=np.empty((len(source.loops),3),dtype="f4")
    source.corner_normals.foreach_get("vector",xyz.ravel())
    outs=np.zeros((len(result.loops),3),dtype="f4")
    for newpoly,oldindex in zip(result.polygons,original_parents):
        if oldindex in changed:
            continue
        oldpoly=source.polygons[oldindex]
        outs[newpoly.loop_start:newpoly.loop_start+newpoly.loop_total]=xyz[
            oldpoly.loop_start:oldpoly.loop_start+oldpoly.loop_total]
    result.normals_split_custom_set(outs)


def prepare(obj,changes):
    source=obj.data
    local,world=world_uv(obj)
    points=local.tolist()
    faces=[tuple(p.vertices) for p in source.polygons]
    parents=list(range(len(faces)))
    vertices={key(p):i for i,p in enumerate(world)}
    inv=obj.matrix_world.inverted()
    changed={int(r["face"]):r for r in changes}
    for f,row in changed.items():
        face=faces[f]
        if len(face)!=3:
            raise ValueError(["湖脚源面已非三角",cid(obj),f])
        actual=np.asarray(sorted(world[list(face)].tolist()))
        current=np.asarray(sorted(row["original"]))
        if np.max(abs(actual-current))>.00016:
            # Shared XY vertices can have submicron ordering differences between records.
            distance=np.linalg.norm(actual[:,None,:]-current[None,:,:],axis=2)
            if np.max(distance.min(axis=1))>.00016:
                raise ValueError(["湖脚同源控制未匹配",cid(obj),f])
        old_cross=np.cross(world[face[1]]-world[face[0]],world[face[2]]-world[face[0]])
        for n,tri in enumerate(row["new"]):
            a,b,c=np.asarray(tri)
            new_cross=np.cross(b-a,c-a)
            order=tri if old_cross@new_cross>0 else tri[::-1]
            out=[]
            for point in order:
                token=key(point)
                if token not in vertices:
                    vertices[token]=len(points)
                    points.append(inv@Vector((*xy(point[0],point[1]),point[2])))
                out.append(vertices[token])
            if len(set(out))!=3:
                raise ValueError(["裁接写出重顶点",cid(obj),f])
            if n==0:
                faces[f]=tuple(out)
            else:
                faces.append(tuple(out))
                parents.append(f)
    mesh=bpy.data.meshes.new(source.name+" · 609湖脚")
    mesh.from_pydata(points,[],faces)
    mesh.update()
    for material in source.materials:
        mesh.materials.append(material)
    for p,i in zip(mesh.polygons,parents):
        old=source.polygons[i]
        p.material_index=old.material_index
        p.use_smooth=old.use_smooth
    sharp={tuple(sorted(e.vertices)) for e in source.edges if e.use_edge_sharp}
    for e in mesh.edges:
        if tuple(sorted(e.vertices)) in sharp:
            e.use_edge_sharp=True
    restore_faces(source,mesh,parents)
    mean_normals(source,mesh,parents,changed)
    for i,face in enumerate(source.polygons):
        if i not in changed and (tuple(mesh.polygons[i].vertices)!=tuple(face.vertices)
                                 or mesh.polygons[i].material_index!=face.material_index):
            raise ValueError(["局部修订以外的脸未保真",cid(obj),i])
    return mesh


def surf_material(objects,contains):
    for identity,obj in objects.items():
        if identity.startswith("CAMPUS/TERRAIN/"):
            for ml in obj.material_slots:
                if ml.material and contains in ml.material.name:
                    return ml.material
    raise ValueError(f"找不到当前湖边原材质 {contains}")


def sheet(container,name,triangles,material):
    points=[]
    faces=[]
    indices={}
    for tri in triangles:
        ids=[]
        for p in tri:
            token=key(p)
            if token not in indices:
                indices[token]=len(points)
                points.append((*xy(p[0],p[1]),p[2]))
            ids.append(indices[token])
        faces.append(ids)
    m=bpy.data.meshes.new(name)
    m.from_pydata(points,[],faces)
    m.materials.append(material)
    m.update()
    obj=bpy.data.objects.new(name,m)
    obj["component_id"]=name
    obj["evidence_level"]="inferred"
    container.objects.link(obj)
    return obj


def vertical_bodies(container,parts,material):
    points=[];faces=[]
    for body in parts:
        loop=body["outline"][:-1]
        start=len(points)
        number=len(loop)
        points.extend((*xy(u,v),z) for z in (body["bed_z"],body["height_z"]) for u,v in loop)
        faces.extend([tuple(range(start,start+number))[::-1],tuple(range(start+number,start+2*number))])
        for i in range(number):
            j=(i+1)%number
            faces.append((start+i,start+j,start+j+number,start+i+number))
    mesh=bpy.data.meshes.new(FEET)
    mesh.from_pydata(points,[],faces)
    mesh.materials.append(material)
    mesh.update()
    obj=bpy.data.objects.new(FEET,mesh)
    obj["component_id"]=FEET
    obj["evidence_level"]="inferred"
    container.objects.link(obj)
    return obj


def rollback(scene):
    group_=group(scene)
    count=0
    for obj in scene.objects:
        old=obj.get(ORIGINAL)
        if old:
            obj.data=bpy.data.meshes[old]
            del obj[ORIGINAL]
            count+=1
    if group_:
        for obj in list(group_.objects):
            group_.objects.unlink(obj)
        scene.collection.children.unlink(group_)
    return {"restored_objects":count,"detached":bool(group_)}


def apply(scene,mode="local"):
    """Apply the shore-only repair or explicitly choose the complete single-plane display trial."""
    if mode not in {"local","low"}:
        raise ValueError(f"未知的西湖显示方案 {mode}")
    current=group(scene)
    if current and current.get(FLAG)==mode:
        return {"applied":False,"mode":mode}
    if current:
        rollback(scene)
    plan=read(PLAN)
    scene.view_layers[0].update()
    objs=object_table(scene)
    prepared={identity:prepare(objs[identity],rows) for identity,rows in plan[mode].items()}
    container=bpy.data.collections.new(GROUP)
    container[FLAG]=mode
    scene.collection.children.link(container)
    if mode=="low":
        water=surf_material(objs,"园西湖")
        stone=surf_material(objs,"临水石面")
        add=plan["added_low_pieces"]
        sheet(container,PATCH_ID,add["returned_water"],water)
        sheet(container,RING,add["whole_lake_retreat"],stone)
        vertical_bodies(container,add["bridge_feet"],stone)
    for identity,new in prepared.items():
        obj=objs[identity]
        original=obj.data
        original.use_fake_user=True
        obj[ORIGINAL]=original.name
        obj.data=new
    scene.view_layers[0].update()
    return {"applied":True,"mode":mode,"mesh_objects":list(prepared),"standalone":len(container.objects)}


def bvh(obj,mask=None):
    mat=obj.matrix_world
    mesh=obj.data
    use=mask if mask is not None else range(len(mesh.polygons))
    return BVHTree.FromPolygons(
        [mat@v.co for v in mesh.vertices],[tuple(mesh.polygons[i].vertices) for i in use],epsilon=0.)


def terrain_checks(objs):
    target=objs[GROUND_ID]
    tree=bvh(target)
    samples=[]
    for column in read(AUDIT)["lake_column_and_water_cross_sections"]:
        u,v=column["column_axis_local"]
        start=Vector((*xy(u,v),14.45))
        hit,*_=tree.ray_cast(start,Vector((0,0,-1)),5.)
        samples.append({"u_v":[u,v],"footing_surface_z":round(hit.z,6) if hit else None,
                        "under_deck_clear_m":round(12.962-hit.z,6) if hit else None})
    sites=[]
    for data in read(TREES)["trees"]:
        x,y,z=data["xyz_m"]
        result,*_=tree.ray_cast(Vector((x,y,z+.32)),Vector((0,0,-1)),.80)
        error=abs(result.z-z) if result else None
        sites.append({"tree":data["id"],"root_z":z,"soil_z":float(result.z) if result else None,"gap":error})
    return samples,sites


def feet_checks(objs):
    original=objs["CAMPUS/R17/BRIDGE/WESTLAKE/BODY"]
    there=bvh(original)
    footing=bvh(objs[FEET])
    checks=[]
    for item in read(PLAN)["added_low_pieces"]["bridge_feet"]:
        outline=np.asarray(item["outline"][:-1])
        u,v=outline.mean(0)
        x,y=xy(u,v)
        underside,*_=there.ray_cast(Vector((x,y,12.0)),Vector((0,0,1)),.50)
        added_top,*_=footing.ray_cast(Vector((x,y,12.4)),Vector((0,0,-1)),.35)
        added_bed,*_=footing.ray_cast(Vector((x,y,11.4)),Vector((0,0,1)),.55)
        gap=added_top.z-underside.z if underside and added_top else None
        checks.append({"world_xy":[x,y],"original_underside_z":float(underside.z) if underside else None,
                      "new_top_z":float(added_top.z) if added_top else None,
                      "underwater_base_z":float(added_bed.z) if added_bed else None,
                      "embed_m":round(gap,6) if gap is not None else None,
                      "passed":bool(gap is not None and 0<gap<.004 and added_bed and added_bed.z<11.67)})
    return checks


def review(scene):
    operation=group(scene)
    if operation is None:
        return {"passed":False,"reason":"未附加609独立湖脚"}
    mode=operation[FLAG]
    objs=object_table(scene)
    ground,trees=terrain_checks(objs)
    passed=all(r["under_deck_clear_m"] and r["under_deck_clear_m"]>1.05 for r in ground)
    passed=passed and all(r["gap"] is not None and r["gap"]<.002 for r in trees)
    waters=[]
    for key,obj in objs.items():
        if not (key.startswith("CAMPUS/TERRAIN/") and key.endswith("/0") or key==PATCH_ID):
            continue
        mask={i for i,slot in enumerate(obj.material_slots) if slot.material and "园西湖" in slot.material.name}
        z=[(obj.matrix_world@obj.data.vertices[i].co).z for p in obj.data.polygons
           if p.material_index in mask for i in p.vertices]
        if z:
            waters.append({"object":key,"plane":[round(min(z),6),round(max(z),6)],"corner_uses":len(z)})
    check_water=read(PLAN)["statistics"]["comparison"]["low_water_z" if mode=="low" else "old_water_z"]
    passed=passed and all(abs(v-check_water)<.0003 for w in waters for v in w["plane"]) and bool(waters)
    old_rim=[]
    feet=[]
    if mode=="low":
        target=objs[GROUND_ID]
        code=target.data.attributes["source_surface_code"].data
        earthen=bvh(target,[p.index for p in target.data.polygons if code[p.index].value!=141])
        for u,v in ((2.14,19.54),(7.1,19.29),(12.08,19.03),(17.05,18.77)):
            at,*_=earthen.ray_cast(Vector((*xy(u,v),14.5)),Vector((0,0,-1)),4.8)
            old_rim.append({"u_v":[u,v],"remaining_substrate_z":round(at.z,6) if at else None})
        passed=passed and all(row["remaining_substrate_z"] is not None
                              and row["remaining_substrate_z"]<check_water-.025 for row in old_rim)
        feet=feet_checks(objs)
        passed=passed and len(feet)==2 and all(r["passed"] for r in feet)
    return {"passed":passed,"mode":mode,"five_columns_terrain":ground,"tree_roots":trees,
            "uniform_saved_water":waters,"old_rim_submerged_in_new_bay":old_rim,"bridge_feet":feet,
            "original_data_preserved":all(
                bpy.data.meshes.get(o[ORIGINAL]) is not None for o in objs.values() if ORIGINAL in o)}
