"""Export planar survey triangles and append only the named white geometry donors."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from song_common import (BOUNDS, CATALOGUE, PARTS, R09_BASE, R11_SCENE, R12_SCENE, R162_ADD, R17, R2_BASE, WHITE_BASE,
                         WORK, read, sha, write)


BASE_ARRAYS=WORK/"R17松园湖接合三角.npz"
BASE_NOTE=WORK/"R17松园湖接合三角.json"
RAW_DONOR=WORK/"R11R12可编辑原件.blend"
DONOR_ARRAYS=WORK/"旧版松园湖保存三角.npz"
DONOR_NOTE=WORK/"旧版松园湖原件.json"
BUILDINGS=WORK/"R17四栋邻接白模试景.blend"


def id_of(obj):
    return obj.get("component_id") or obj.get("feature_id") or obj.get("stable_id") or obj.name


def array(seq,property,shape,kind):
    output=np.empty(shape,kind)
    seq.foreach_get(property,output.ravel())
    return output


def scene_input(scene,file,names=None,token=None,predicate=None):
    with bpy.data.libraries.load(str(file),link=False) as (catalogue,target):
        resident=set(catalogue.objects)
        if names is not None:
            absent=sorted(set(names)-resident)
            chosen=[n for n in names if n in resident]
        else:
            absent=[]
            chosen=[n for n in catalogue.objects if predicate is None or predicate(n)]
        target.objects=chosen
    holder=bpy.data.collections.new(token or file.stem)
    scene.collection.children.link(holder)
    for obj in target.objects:
        if obj is None:
            continue
        chain=[obj]
        while chain[-1].parent is not None:
            chain.append(chain[-1].parent)
        for link in reversed(chain):
            if link.name not in holder.objects:
                holder.objects.link(link)
    scene.view_layers[0].update()
    if len(bpy.data.scenes)!=1:
        raise RuntimeError(f"选择追加拉入额外场景依赖：{file.name}，停止")
    return holder,[o for o in target.objects if o and o.type=="MESH"],absent


def clear(group):
    for obj in list(group.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(group)
    bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=True,do_recursive=True)


def geometry(obj):
    m=obj.data
    m.calc_loop_triangles()
    c=array(m.vertices,"co",(len(m.vertices),3),"f4")
    world=np.asarray(obj.matrix_world,dtype=float)
    vertices=c.astype(float)@world[:3,:3].T+world[:3,3]
    face=array(m.loop_triangles,"vertices",(len(m.loop_triangles),3),"i4")
    parent=array(m.loop_triangles,"polygon_index",len(face),"i4")
    index=array(m.polygons,"material_index",len(m.polygons),"i4")[parent]
    source=m.attributes.get("source_surface_code")
    codes=array(source.data,"value",len(m.polygons),"i4")[parent] if source and source.domain=="FACE" and source.data_type=="INT" else np.full(len(face),-1,"i4")
    return vertices,face,parent,index,codes


def points_hash(data):
    return sha256(np.ascontiguousarray(data).tobytes()).hexdigest()


def raw_meta(obj,data):
    return {"name":obj.name,"id":id_of(obj),"part_id":obj.get("part_id"),"geo_revision":obj.get("geometry_revision"),
            "hidden":bool(obj.hide_render or obj.hide_viewport),"face_count":len(obj.data.polygons),
            "world_bounds":[data.min(axis=0).tolist(),data.max(axis=0).tolist()],
            "materials":[s.material.name if s.material else "" for s in obj.material_slots],
            "uv":[layer.name for layer in obj.data.uv_layers],"matrix":np.asarray(obj.matrix_world).tolist()}


def area_window(tris):
    x,y,u,v=BOUNDS
    lo=tris[:,:,:2].min(axis=1);hi=tris[:,:,:2].max(axis=1)
    return (lo[:,0]<u)&(hi[:,0]>x)&(lo[:,1]<v)&(hi[:,1]>y)


def base(scene):
    catalogue=read(CATALOGUE)
    keys=[r["name"] for r in catalogue["r17_environment"] if r["id"].startswith(("CAMPUS/TERRAIN/","CAMPUS/PAVE/"))]
    notes=[]; arrays={}
    for stage,file in (("white",WHITE_BASE),("r2",R2_BASE),("r09",R09_BASE)):
        group,items,absent=scene_input(scene,file,keys,token="现场地表"+stage)
        records=[]
        for obj in items:
            world,faces,parent,materials,source=geometry(obj)
            data=world[faces]
            use=area_window(data)
            key=f"{stage}_{len(records):03d}"
            records.append(raw_meta(obj,world)|{"token":key,"world_sha256":points_hash(world),"selected":int(use.sum()),
                        "triangle_sha256_region":points_hash(data[use]),"selected_surface_codes":dict(Counter(source[use].tolist()))})
            arrays[key]=data[use]
            arrays[key+"_material"]=materials[use]
            arrays[key+"_source"]=source[use]
            arrays[key+"_parent"]=parent[use]
        notes.append({"stage":stage,"path":str(file.relative_to(R17)),"sha256":sha(file),"records":records,"absent":absent})
        print(stage,len(records),[(r["id"],r["selected"]) for r in records],"absent",absent,flush=True)
        clear(group)
    np.savez_compressed(BASE_ARRAYS,**arrays)
    write(BASE_NOTE,notes)


def source_rows(stage):
    old=read(CATALOGUE)["legacy_civic_and_lake"]
    keep=lambda row: row["id"].startswith(("R10.GARDEN.pavilion.","R10.GARDEN.shore.","R10.GARDEN.alumni.west.flush.",
                                          "R10.GARDEN.songtao.north.drain.","R10.GARDEN.road.pavilion.return.","R11.SHORE.",
                                          "R10/LAKE/BED","R11/PAVING/P"))
    if stage=="r11":
        return [row for row in old if keep(row) and "rooted-edge-forbs" not in row["id"]]
    selected={"rear-open-piers-and-brick-crossbeam","stair-return-white-plate.1","apron-front-ivory-guard",
              "circular-landing-finished-front","east-low-return-at-existing-water-foot","dry-neck-wet-stone-transition"}
    return [row for row in old if row["id"].startswith("R12/ROAD/N01") or row["id"].startswith("R12/ROAD/D0") or
            row["id"].removeprefix("R12.386.lake.") in selected]


def donors(scene):
    note=[];data={}
    for stage,file in (("r11",R11_SCENE),("r12",R12_SCENE)):
        rows=source_rows(stage)
        holder,objects,absent=scene_input(scene,file,[row["name"] for row in rows],token=stage)
        expected={r["name"]:r["id"] for r in rows}
        for obj in objects:
            oid=expected[obj.name]
            if id_of(obj)!=oid:
                raise ValueError(f"旧件稳定身份变化：{obj.name} / {oid} / {id_of(obj)}")
            world,tri,parents,materials,source=geometry(obj)
            key=f"s{len(note):03d}"
            obj["r17_song_source"]=stage
            obj["r17_song_donor_token"]=key
            note.append(raw_meta(obj,world)|{"token":key,"legacy_source":stage,"triangles":len(tri)})
            data[key+"_world"]=world
            data[key+"_tri"]=tri
            data[key+"_parent"]=parents
            data[key+"_material"]=materials
            data[key+"_source"]=source
        print("donor",stage,len(objects),"missing",absent,flush=True)
        if absent:
            raise ValueError(f"需和归档重对旧件命名：{absent}")
    group,objects,absent=scene_input(scene,R162_ADD,token="R16.2小补件",predicate=lambda n:"松园" in n or "SONGYUAN" in n)
    for obj in objects:
        world,tri,parents,materials,source=geometry(obj)
        key=f"s{len(note):03d}"
        obj["r17_song_source"]="r162_subset"
        obj["r17_song_donor_token"]=key
        note.append(raw_meta(obj,world)|{"token":key,"legacy_source":"r162_subset","triangles":len(tri)})
        data[key+"_world"]=world;data[key+"_tri"]=tri;data[key+"_parent"]=parents
        data[key+"_material"]=materials;data[key+"_source"]=source
    scene.view_layers[0].update()
    np.savez_compressed(DONOR_ARRAYS,**data)
    write(DONOR_NOTE,note)
    save(RAW_DONOR)


def buildings(scene):
    report=[]
    def useful(name):
        return not any(t in name.lower() for t in ("diag", "reference", "camera", "reference_", "human eye", "ground_trace"))
    for part,label in PARTS.items():
        file=R17/"预审白模库"/(part+".blend")
        collection,objects,_=scene_input(scene,file,token=label,predicate=useful)
        for obj in objects:
            obj["r17_song_adjoining_building"]=part
        report.append({"part":part,"filesize":file.stat().st_size,"sha256":sha(file),"meshes":len(objects)})
        print(label,len(objects),flush=True)
    save(BUILDINGS)
    write(WORK/"R17邻栋只读提取.json",report)


def save(target):
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)


if __name__=="__main__":
    WORK.mkdir(exist_ok=True)
    action=sys.argv[sys.argv.index("--")+1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    {"base":base,"donors":donors,"buildings":buildings}[action](bpy.context.scene)
