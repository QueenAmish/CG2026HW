"""Build supported footways, flush edging and entrance aprons on the independently read white model."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import WORK, ROADS, WHITE, ROOT, REVIEW, read, write, digest
from road_r16 import key, mesh_digest, RECEIPT, attr_array, object_xyz, triangle_indices, int_attr
from grade_r16 import GRADED, WESTAXIS
from extract_r16 import read_surfaces


def white_material(kind):
    m=bpy.data.materials.new("R16 地表白模 · "+kind)
    tone={"brick":.51,"edge":.68,"stone":.62,"granite":.67,"service":.32,"transition":.43}[kind]
    m.diffuse_color=(tone,tone,tone*.98,1.)
    return m


def projected_mesh(k,tri,unit,relief):
    # A separate closed prism per TIN fragment keeps its footprint and its plane.
    # Adjacent fragments share the same unit key so the material crosses triangulation edges.
    data=np.asarray(tri,dtype=np.float32)
    valid=np.abs(np.cross(data[:,1]-data[:,0],data[:,2]-data[:,0])[:,2])>2.e-8
    top=data[valid].copy()
    n=len(top); ids=unit[valid]
    top[:,:,2]+=relief
    bottom=top.copy();bottom[:,:,2]-=.054
    verts=np.vstack((top.reshape(-1,3),bottom.reshape(-1,3)))
    face=np.arange(n*3,dtype=np.int32).reshape(-1,3)
    base=face[:,::-1]+n*3
    sides=np.stack((face,np.roll(face,-1,axis=1),np.roll(face,-1,axis=1)+n*3,face+n*3),axis=-1)
    # Each side is wound outwards from the top loop.
    sides=sides[:,:,::-1].reshape(-1,4)
    flat=np.r_[face.ravel(),base.ravel(),sides.ravel()].astype(np.int32)
    begin=np.r_[np.arange(0,6*n,3),6*n+np.arange(0,12*n,4)].astype(np.int32)
    mesh=bpy.data.meshes.new("R16 独立铺装 "+k)
    mesh.vertices.add(len(verts));mesh.vertices.foreach_set("co",np.ascontiguousarray(verts,dtype=np.float32).ravel())
    mesh.loops.add(len(flat));mesh.loops.foreach_set("vertex_index",flat)
    mesh.polygons.add(len(begin));mesh.polygons.foreach_set("loop_start",begin)
    mesh.materials.append(white_material(k))
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set("use_smooth",np.zeros(len(mesh.polygons),dtype=bool))
    int_attr(mesh,"r16_panel",np.r_[ids,ids,np.repeat(ids,3)])
    int_attr(mesh,"r16_top",np.r_[np.ones(n),np.zeros(n*4)])
    return mesh,len(np.unique(ids)),n


def retain_west(scene):
    obj=next(o for o in scene.objects if key(o)==WESTAXIS)
    m=obj.data
    v=object_xyz(obj)
    face,owner=triangle_indices(obj)
    ids=attr_array(m,"r16_paving_unit")[owner]
    role=attr_array(m,"r16_paving_role")[owner]
    # Every changed northern stone is now carried by a newly fitted continuous surface.
    drop=np.unique(ids[v[face][:,:,1].max(axis=1)>=453.])
    valid=~np.isin(ids,drop)
    used,idx=np.unique(face[valid].ravel(),return_inverse=True)
    m2=bpy.data.meshes.new("R16 · 原西中轴南段齐平石")
    m2.from_pydata(v[used].tolist(),[],idx.reshape(-1,3).tolist())
    for mat in m.materials:m2.materials.append(mat)
    m2.polygons.foreach_set("material_index",role[valid].astype(np.int32))
    m2.update()
    int_attr(m2,"r16_paving_unit",ids[valid])
    int_attr(m2,"r16_paving_role",role[valid])
    obj.data=m2
    obj["r16_displaced_paver_count"]=len(drop)
    receipt=json.loads(scene[RECEIPT])
    for item in receipt["objects"]:
        if item["key"]==WESTAXIS:
            item["world_sha256"]=mesh_digest(obj)
            item["triangles"]=len(m2.polygons)
            item["vertices"]=len(m2.vertices)
    receipt["closed_units"]-=len(drop)
    scene[RECEIPT]=json.dumps(receipt,ensure_ascii=False)
    return {"replaced":len(drop),"retained":len(np.unique(ids[valid])),"removed_unit_numbers":drop.tolist()}


def new_object(c,name,role,body,source):
    o=bpy.data.objects.new(name,body)
    c.objects.link(o)
    o["component_id"]=name
    o["entity_id"]="R16-LINGNAN-STREETS"
    o["geometry_revision"]="R16-SITE-2026-12-12-03"
    o["source_record_id"]=source
    o["role"]=role
    o["evidence_state"]="inferred"
    o["walk_role"]="support"
    return o


def cameras(scene):
    group=bpy.data.collections.new("R16 · 两馆、庭前与超泉观察")
    scene.collection.children.link(group)
    poses=[
        ("B01_北湖西岸走向学院",(123.72,500.15,6.33),(114.1,450.7,10.14),34.,0.),
        ("B02_伍舜德馆东立面",(106.0,365.8,13.95),(72.2,371.5,16.9),26.,0.),
        ("B03_伍沾德堂东立面",(119.2,459.66,10.0),(87.6,466.4,14.62),27.,0.),
        ("B04_岭南堂双狮弧阶",(137.59,441.60,12.2),(129.6,399.95,16.52),36.,0.),
        ("B05_超泉望岭南堂",(110.46,317.53,15.95),(124.,387.,19.7),33.,0.),
        ("B06_院间东西横径",(97.0,417.0,11.25),(49.0,427.13,11.43),35.,0.),
        ("B07_丰盛堂东广场",(62.2,425.1,11.2),(31.,430.,13.92),24.,0.),
        ("B08_看双翼与采光顶",(122.,296.,114.),(61.,421.,15.),36.,0.),
        ("B09_从北湖至超泉",(365.,239.,331.),(108.,489.,16.),36.,493.),
        ("B10_丰盛堂南圆厅台阶",(42.3,391.61,10.56),(35.55,393.16,9.8),34.,0.),
        ("B11_石岸与花坛",(126.9,343.7,15.86),(112.86,333.81,14.4),30.,0.),
        ("B12_丰盛堂至伍沾德堂西廊",(50.8,418.22,12.32),(60.77,464.,10.21),33.,0.),
        ("B13_中轴西路近景",(104.35,398.23,11.22),(105.20,404.20,10.38),38.,0.),
        ("B14_楼群北向轴测",(267.,243.,245.),(54.,419.,11.),36.,304.),
        ("B15_片区正射",(55.,417.,340.),(55.,417.,0.),33.,344.),
        ("B16_伍舜德馆天窗接头",(93.,384.,39.),(68.,373.,27.15),51.,0.),
        ("B17_岭南堂南前庭",(120.3,355.4,14.2),(129.5,399.,15.4),26.,0.),
        ("B18_远望五跨与学院",(330.,185.,530.),(173.,533.,5.),33.,849.)]
    for name,p,target,lens,ortho in poses:
        c=bpy.data.cameras.new(name);c.lens=lens;c.sensor_width=36.;c.clip_end=1600.;c.clip_start=.09
        if ortho:c.type="ORTHO";c.ortho_scale=ortho
        o=bpy.data.objects.new(name,c);group.objects.link(o);o.location=p
        o.rotation_euler=(Vector(target)-Vector(p)).to_track_quat("-Z","Y").to_euler()
    return [v[0] for v in poses]


def main():
    note=read(REVIEW/"补充通廊与广场.json")
    assert note["inputs"]==digest(GRADED)
    archive=ROADS/"完整场地与通廊.npz"
    assert digest(archive)==note["surface_archive_sha"]
    bpy.ops.wm.open_mainfile(filepath=str(GRADED),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    log={"source":note["inputs"],"superseded":retain_west(scene),"pavement":{}}
    group=bpy.data.collections.new("R16 · 庭前砖石、林径与车行支路")
    scene.collection.children.link(group)
    with np.load(archive) as data:
        from compose_white_r16 import triangulated
        edge,_,_=triangulated("丰盛堂最西侧裁边承托",data["west_fill"])
        edge.materials.append(white_material("transition"))
        new_object(group,"R16/WEST/SHOULDER","ground",edge,"R16 saved terrain edge and way/301016508")
        for row in note["design"]:
            k=row["kind"]
            body,count,n=projected_mesh(k,data[k+"_xyz"],data[k+"_ids"],.0075 if k!="edge" else .009)
            o=new_object(group,"R16/WALK/"+k.upper(),k,body,"R15.2 + R09 saved grade; OSM and registered aerial")
            o["r16_individual_units"]=count
            log["pavement"][k]={"modules":count,"upper_fragments":n}
            print("surface",k,count,n,flush=True)
    log["views"]=cameras(scene)
    scene.camera=scene.objects["B14_楼群北向轴测"]
    scene["edition"]="R16-white-joined"
    scene.frame_set(1);bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(WHITE),compress=True,relative_remap=False)
    log["sha256"]=digest(WHITE)
    write(REVIEW/"连路白模装配.json",log)
    print("joined white saved",log["sha256"],flush=True)


if __name__=="__main__":main()
