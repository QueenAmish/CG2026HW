"""Assemble the connected white-model stage from the four accepted halls and R09 terrain."""

from collections import Counter
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import BASE,BASE_SHA,REVIEW,WHITE,digest,read,write


def triangulated(name,xyz):
    v=np.asarray(xyz,dtype=np.float64).copy()
    area=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2]
    v[area<0]=v[area<0][:,[0,2,1]]
    clean=abs(area)>1.e-8
    candidates=np.round(v[clean],6)
    pts,index=np.unique(candidates.reshape(-1,3),axis=0,return_inverse=True)
    faces=index.reshape(-1,3)
    use=(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,0]!=faces[:,2])
    selected=np.flatnonzero(clean)[use]
    model=bpy.data.meshes.new(name)
    model.from_pydata(pts.tolist(),[],faces[use].tolist())
    model.update()
    return model,selected,pts


def int_attribute(mesh,name,values):
    slot=mesh.attributes.new(name,"INT","FACE")
    slot.data.foreach_set("value",np.ascontiguousarray(values,dtype=np.int32))


def apply_site(scene):
    display=read(REVIEW/"R16场地装配记录.json")
    with np.load(REVIEW/"R16原TIN场地计划.npz") as source:
        mesh,keep,_=triangulated("R16 · 场地承托主网",source["triangles"])
        int_attribute(mesh,"source_surface_code",source["source_surface_code"][keep])
        int_attribute(mesh,"r16_r09_source_face",source["original_face"][keep])
    group=bpy.data.collections.new("R16 · 原坐标场地和四栋接地")
    scene.collection.children.link(group)
    new=bpy.data.objects.new("R16 北湖西侧场地",mesh)
    group.objects.link(new)
    new["component_id"]="R16/SITE/NATIVE"
    new["geometry_revision"]="R16 original TIN and in-room subgrade clearing"
    new["source_record_id"]=display["source_tin_sha256"]
    new["source_note"]="V01 east, north, EGM2008 display"
    updated={}
    for spec in display["assembled_building_sites"]:
        part,key=spec["part_id"],spec["component_id"]
        finds=[o for o in scene.objects if o.type=="MESH" and o.get("part_id")==part and o.get("component_id")==key]
        assert len(finds)==1,(part,key,len(finds))
        obj=finds[0]
        old=obj.data
        with np.load(REVIEW/spec["file"]) as plan:
            inverse=np.asarray(obj.matrix_world.inverted())
            world=plan["triangles"].astype(np.float64)
            local=world@inverse[:3,:3].T+inverse[:3,3]
            clipped,keep,_=triangulated(old.name+" · R16 显示裁片",local)
            owners=plan["parent_face"][keep]
            under=plan["below_room"][keep]
        for m in old.materials:
            clipped.materials.append(m)
        indexes=np.empty(len(old.polygons),np.int32)
        old.polygons.foreach_get("material_index",indexes)
        assert np.max(owners)<len(indexes),(part,max(owners),len(indexes))
        clipped.polygons.foreach_set("material_index",np.asarray(indexes[owners],dtype=np.int32))
        int_attribute(clipped,"r16_original_polygon",owners)
        int_attribute(clipped,"r16_room_subgrade",under.astype(np.int32))
        obj.data=clipped
        obj["r16_site_plan"]=spec["file"]
        updated[part]={"site_component":key,"faces":len(clipped.polygons),
                       "evidence":spec["source_triangles"],"matched_R09_display":spec["uses_archived_display_revision"]}
    return {"native_surface_triangles":len(mesh.polygons),"building_site_display_parts":updated}


def cameras(scene):
    group=bpy.data.collections.new("R16 · 近景、接续与校园全貌机位")
    scene.collection.children.link(group)
    poses=[
        ("A01_北湖西侧与岭南学院总览",(231,278,258),(61,426,11),34.,251.),
        ("A02_R15北湖西线接入口",(121.67,492.6,7.82),(109.8,445.1,9.53),33.,0.),
        ("A03_伍舜德图书馆东阶",(110.9,369.6,13.24),(81.3,369.0,13.89),31.,0.),
        ("A04_伍沾德堂东门",(108.3,461.1,9.56),(95.6,464.9,11.16),32.,0.),
        ("A05_丰盛堂东侧庭院",(61.8,432.7,10.80),(15.1,427.2,11.83),31.,0.),
        ("A06_岭南堂校道接点",(102.6,387.9,13.16),(130.2,398.1,15.37),32.,0.),
        ("A07_岭南学院正射看路线",(57,425,305),(57,425,0),33.,226.),
        ("A08_伍沾德堂到北湖林荫",(116.4,467.8,9.77),(121.37,493.4,7.64),35.,0.),
        ("A09_从中轴望丰盛堂和伍沾德堂",(107.6,422,13.0),(54.5,449.4,10.6),28.,0.),
    ]
    for label,pos,target,lens,ortho in poses:
        data=bpy.data.cameras.new(label)
        data.lens=lens
        data.clip_start=.035
        data.clip_end=1450.
        if ortho:
            data.type="ORTHO"
            data.ortho_scale=ortho
        camera=bpy.data.objects.new(label,data)
        group.objects.link(camera)
        camera.location=pos
        camera.rotation_euler=(Vector(target)-camera.location).to_track_quat("-Z","Y").to_euler()
    scene.camera=scene.objects[poses[0][0]]
    return poses


def main():
    import building_r16
    import road_r16
    import entry_038, roof_576, canopy_586, fountain_16
    from project_r16 import WORK
    before="--baseline" in sys.argv
    assert digest(BASE)==BASE_SHA
    source=BASE if before else WORK/"白模修前.blend"
    if not before:
        assert digest(source)==read(REVIEW/"修前白模装配记录.json")["sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1)
    if before:
        stages={}
        for name,callback in (("approved_building_models",building_r16.apply),("native_and_owned_site",apply_site),
                              ("former_entrance_supports",building_r16.apply_entry_support),
                              ("road_and_paving",road_r16.apply)):
            print("R16 white assembly",name,flush=True)
            stages[name]=callback(scene)
            bpy.context.view_layer.update()
        poses=cameras(scene)
    else:
        original=read(REVIEW/"修前白模装配记录.json")
        stages=original["stages"]
        poses=original["cameras"]
    if not before:
        for key,module in (("library_glazing",roof_576),("portico",canopy_586),("low_stair",entry_038),("fountain",fountain_16)):
            print("R16 detail",key,flush=True)
            stages[key]=module.apply(scene)
            bpy.context.view_layer.update()
    scene["edition"]="R16-white"
    scene["R16_scope"]="北湖西侧与岭南学院四栋"
    scene.render.resolution_x=1280
    scene.render.resolution_y=800
    scene.unit_settings.scale_length=1.
    bpy.context.preferences.filepaths.save_version=0
    bpy.data.orphans_purge(do_recursive=True)
    if bpy.data.libraries:
        external=[v.name for v in bpy.data.user_map() if v.library is not None]
        if external:
            raise RuntimeError(("External data blocks",external[:15]))
        # Blender keeps empty append-source records until its next file reopen.
        for library in list(bpy.data.libraries):
            bpy.data.libraries.remove(library)
    bpy.ops.file.pack_all()
    assert not bpy.data.libraries
    file=WORK/"白模修前.blend" if before else WHITE
    bpy.ops.wm.save_as_mainfile(filepath=str(file),compress=True,relative_remap=False)
    note={"r15_retained_source":BASE_SHA,"sha256":digest(file),"stages":stages,
          "objects":dict(Counter(o.type for o in scene.objects)),"cameras":poses}
    write(REVIEW/("修前白模装配记录.json" if before else "白模装配记录.json"),note)
    print("R16 WHITE SAVED",note["sha256"],flush=True)


if __name__=="__main__":
    main()
