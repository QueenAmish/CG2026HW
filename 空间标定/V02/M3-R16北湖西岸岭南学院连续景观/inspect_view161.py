"""Project the supplied B12 photograph locations back to individual full scene surfaces."""
import bpy,sys,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
from check_region_r16 import key,hit,mesh_tree,object_xyz,triangle_indices,surface_key
T=ROOT/"北湖西侧岭南学院_接缝复查白模R16.blend"
F=ROOT/"北湖西侧岭南学院_西廊近景R16.1.blend"
W=ROOT/"北湖西侧岭南学院_西廊白模R16.1.blend"
def main():
    target=F if "--new" in sys.argv else FINAL
    bpy.ops.wm.open_mainfile(filepath=str(target),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    cam=next(c for c in scene.objects if c.type=="CAMERA" and c.name.startswith("B12_"))
    scene.camera=cam
    bpy.context.view_layer.update()
    sky=cam.matrix_world.to_quaternion()
    def ray(x,y):
        v=Vector(((x-.5*1264)*36/1264,(.5*790-y)*36/1264,-cam.data.lens))
        return sky@v.normalized()
    groups={"surface":[],"building":[],"trees":[]}
    save={}
    markers=[]
    for o in scene.objects:
        if o.type!="MESH" or not len(o.data.polygons) or o.hide_render:continue
        k=key(o)
        if surface_key(o) or k.startswith(("R16/WALK/","R16/JOIN/","R161/CONTEXT","R161/WING")):
            groups["surface"].append(o)
        elif k.startswith("R16/TREES/") and k.endswith("WOOD"):groups["trees"].append(o)
        elif o.get("part_id","").endswith(("000037","000011","000049")) or k.startswith("R161/RETURN/"):
            if o.get("role") in ("furniture","equipment","sculpture","ceiling","interior"):continue
            groups["building"].append(o)
            if o.get("part_id","").endswith("000037") and k in ("site-C-Round","east-grand-stairs","east-landing-understructure","plinth-C","C-round-walls","C-round-floor","site-B-Round","east-stair-risers"):
                tri=object_xyz(o)[triangle_indices(o)[0]]
                save[k]=tri
                markers.append([k,tri.min((0,1)),tri.max((0,1)),len(tri)])
    print("Objects",[(k,len(t)) for k,t in groups.items()],flush=True)
    meshes={k:mesh_tree(v) for k,v in groups.items()}
    check=[]
    for x,y in [(397,499),(400,503),(375,504),(387,504),(396,504),(408,504),(433,502),(453,499),(469,503),(376,506),(435,509),(471,511),(500,515),(412,411),(509,413),(590,420),(626,426),(632,432),(558,513),(1130,650),(948,510),(835,558)]:
        row=[]
        for k,(tree,ids) in meshes.items():
            p,_,index,d=tree.ray_cast(cam.matrix_world.translation,ray(x,y),450.)
            if p is not None:row.append([d,ids[index],list(p)])
        row.sort(key=lambda v:v[0]);check.append([x,y,row])
        print(x,y,[(q[1],np.round(q[2],2)) for q in row[:2]],flush=True)
    source="终版" if target==F else "原版"
    if target==FINAL:np.savez_compressed(WORK/"外梯与台基回读.npz",**save)
    write(REVIEW/(source+"B12视线.json"),{"image_dimensions":[1264,790],"model_sha":digest(target),"points":check,"geometry":markers})
if __name__=="__main__":main()
