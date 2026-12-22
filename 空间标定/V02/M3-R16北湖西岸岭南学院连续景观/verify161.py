"""Re-open the new asset without trusting its in-memory trees. Recast the approved site and new planting."""
from pathlib import Path
import sys,bpy,numpy as np,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base161 import *
from finish_r16 import PARTS
import low_garden16 as low
import paving_check16

def prove():
    stamp=digest(F)
    batch=read(OUT/"林缘装配.json")
    assert stamp==batch["scene_sha256"] and digest(W)==batch["white"]
    assert digest(FINAL)==read(REVIEW/"成品综合验收.json")["scene_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(F),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    assert scene["r161_site_revision"]=="R161-FS-C-WEST" and scene.camera.name==B12
    assert len(scene.objects)==batch["object_count"]
    r=audit(scene)
    r["master_sha256"]=stamp
    r["white_sha256"]=digest(W)
    r["retained_r16_sha256"]=digest(FINAL)
    for module in [*PARTS,low]:
        result=module.review(scene)
        print(module.__name__,result["passed"],flush=True)
        if not result["passed"]:r["faults"].append(module.__name__)
        r[module.__name__]=result
    floor=low.Floor(scene)
    extra={}
    for o in scene.objects:
        if o.get("role")!="low_layer_supplement":continue
        failures=0;worst=0.;n=0
        for x,y,z in object_xyz(o):
            base=floor.sample(x,y);n+=1
            if not base or floor.blocked(x,y):failures+=1
            else:worst=max(worst,abs(z-base[0]))
        extra[key(o)]={"count":n,"failure":failures,"max_dz":worst}
        if failures or worst>.018:r["faults"].append(key(o))
    r["extra"]=extra
    old=read(REVIEW/"成品综合验收.json")["finish"]["canopy16"]["trees"]
    plan=read(ROOT/"园林/乔木根位与冠幅R16.json")["trees"]
    oldpos={t["id"]:t["root_xyz_m"] for t in old}
    by={key(o):o for o in scene.objects}
    texture={}
    for t in read(ROOT/"材质/树皮纹理与许可.json"):
        for asset in t["files"]:
            im=bpy.data.images[asset["local"]]
            texture[im.name]=hashlib.sha256(im.packed_file.data).hexdigest()
            if texture[im.name]!=asset["sha256"]:r["faults"].append(im.name)
    r["bark_sources"]=texture;stands=[]
    for t in plan:
        root=by[t["id"]]
        delta=max(abs(np.array(root.matrix_world.translation)-oldpos[t["id"]]))
        part=by[t["id"]+"/WOOD"]
        if t["habit"]!="palm":
            uv=part.data.uv_layers.get("肌理沿干轴")
            if uv is None or not part.data.materials[0].get("source") or delta>.001:r["faults"].append(key(part))
            indices=np.empty(len(part.data.loops),dtype="i");part.data.loops.foreach_get("edge_index",indices)
            opens=int((np.bincount(indices,minlength=len(part.data.edges))!=2).sum())
            if opens:r["faults"].append(key(part)+" open sides")
            stands.append({"id":t["id"],"station_delta_m":float(delta),"growth_model":t["habit"],
                           "forks":root["r161_forks"],"branch_level_m":root["r161_split_height_m"],
                           "spurs":root["r161_root_spurs"],"uv_loops":len(uv.data),"open_edges":opens,
                           "grown_caliper_m":root["r161_display_diameter_m"],"solid_woody_faces":len(part.data.polygons)})
    r["actual_stems"]=stands
    assert not bpy.data.libraries
    assert not any(i.source=="FILE" and i.type=="IMAGE" and not i.packed_file for i in bpy.data.images)
    strip=by["R161/RETURN/SIDE-FACING"]
    sites=[o for o in scene.objects if surface_key(o) or key(o).startswith("R16/WALK/")]
    merged=mesh_tree([*sites,strip]);seams=mesh_tree([strip])
    rays=0;blocked=0;missing=0
    matrix=scene.objects[B12].matrix_world
    for x in np.arange(1036.,1076.,.5):
        for y in np.arange(616.,630.,.25):
            v=matrix.to_quaternion()@Vector(((x-632)*36/1264,(395-y)*36/1264,-33.)).normalized()
            point,_,i,d=merged[0].ray_cast(matrix.translation,v,34.)
            rays+=1
            if point is None:missing+=1
            elif merged[1][i]=="R161/RETURN/SIDE-FACING":blocked+=1
    q=object_xyz(strip).reshape(-1,4,3)
    r["edge_projection"]={"rays":rays,"missing_near":missing,"on_return":blocked,"vertical_quads":len(q),
            "horizontal_shift_m":float(abs(q[:,0,:2]-q[:,1,:2]).max())}
    if missing or r["edge_projection"]["horizontal_shift_m"]>.000001:r["faults"].append("T-joins")
    print("Pavers",r["edge_projection"],flush=True)
    paving_check16.run(stamp,OUT)
    paving=read(OUT/"铺装顶面逐三角复查.json")
    r["paving_samples"]=paving["centroids"];r["paving_outliers"]=paving["exceptions"]
    if paving["exceptions"]:r["faults"].append("pavers")
    r["passed"]=not r["faults"]
    write(OUT/"整区成品重开.json",r)
    print("finished",r["passed"],r["faults"][:6],len(stands),extra,flush=True)
    assert r["passed"]
if __name__=="__main__":prove()
