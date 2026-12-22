"""All new paving top triangle centroids, read from the sealed final mesh itself."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from project_r16 import *
from check_region_r16 import surface_key,key,object_xyz,mesh_tree,hit
def run(reopened=None,verification_folder=REVIEW):
    if reopened is None:
        record=read(REVIEW/"成品综合验收.json")
        assert record["scene_sha256"]==digest(FINAL)
        bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    else:
        record={"scene_sha256":reopened}
    scene=bpy.context.scene
    bpy.context.view_layer.update()
    ground=mesh_tree([o for o in scene.objects if (surface_key(o) and not key(o).startswith("R16/ROAD/PAVING/"))
                 or key(o) in ("R16/WEST/SHOULDER","R16/JOIN/EAST-GRADE")],True)
    details={}
    for o in scene.objects:
        k=key(o)
        if not k.startswith(("R16/WALK/","R16/JOIN/EAST-")) or k.endswith("GRADE"):continue
        p=object_xyz(o)
        n=len(p)//2
        top=p[:n].reshape(-1,3,3)
        centroids=top.mean(1)
        thick=p[:n,2]-p[n:,2]
        slopes=np.cross(top[:,1]-top[:,0],top[:,2]-top[:,0])
        area=abs(slopes[:,2])*.5
        rise=np.linalg.norm(slopes[:,:2],axis=1)/np.maximum(1e-10,area*2)
        offsets=[];bad=[]
        for i,(x,y,z) in enumerate(centroids):
            value,owner=hit(ground,(x,y))
            if value is not None:offsets.append(z-value)
            if value is None or abs(z-value)>.022 or value<z-.054 or value>z+.007:
                bad.append({"at":[x,y,z],"base":value,"id":i,"m2":area[i],"owner":owner})
        details[k]={"count":len(area),"support_outliers":len(bad),"outlier_m2":sum(t["m2"] for t in bad),
           "outlier_examples":sorted(bad,key=lambda t:-t["m2"])[:20],"total_m2":area.sum(),
           "thickness_min_m":thick.min(),"height_p05_p50_p95_mm":np.percentile(offsets,[5,50,95])*1000,
           "slope_35pct_m2":area[rise>.35].sum(),"slope_60pct_m2":area[rise>.60].sum()}
        print(k,len(area),len(bad),sum(t["m2"] for t in bad),area[rise>.60].sum(),flush=True)
    write(verification_folder/"铺装顶面逐三角复查.json",{"sha256":record["scene_sha256"],"surfaces":details,
        "centroids":sum(v["count"] for v in details.values()),
        "exceptions":sum(v["support_outliers"] for v in details.values()),
        "exception_m2":sum(v["outlier_m2"] for v in details.values())})
if __name__=="__main__":run()
