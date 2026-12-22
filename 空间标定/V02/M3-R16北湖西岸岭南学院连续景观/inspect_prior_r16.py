"""Export supporting triangles read directly from the frozen R15 blend."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import BASE,BASE_SHA,SCOPE,WORK,digest,write


PRIOR_SITE = {
    "local-frozen-land-display-contact-and-entry-transition",
    "SITE-graded-surface",
    "R15/CONTEXT/NORTH-LAKE",
}


def arrays(obj):
    data=obj.data
    xyz=np.empty(len(data.vertices)*3,np.float32)
    data.vertices.foreach_get("co",xyz)
    transform=np.asarray(obj.matrix_world)
    xyz=xyz.reshape(-1,3).astype(np.float64)@transform[:3,:3].T+transform[:3,3]
    data.calc_loop_triangles()
    index=np.empty(len(data.loop_triangles)*3,np.int32)
    data.loop_triangles.foreach_get("vertices",index)
    return xyz[index.reshape(-1,3)]


def main():
    assert digest(BASE)==BASE_SHA
    bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    xmin,ymin=np.min(SCOPE,axis=0)-7
    xmax,ymax=np.max(SCOPE,axis=0)+7
    manifest={}
    chosen={}
    for obj in scene.objects:
        if obj.type!="MESH" or obj.hide_render:
            continue
        k=obj.get("component_id","")
        if k not in PRIOR_SITE and obj.data.attributes.get("source_surface_code") is None:
            continue
        xyz=arrays(obj)
        inside=((xyz[:,:,0].min(1)<xmax)&(xyz[:,:,0].max(1)>xmin)
                &(xyz[:,:,1].min(1)<ymax)&(xyz[:,:,1].max(1)>ymin))
        area=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])[:,2]
        good=inside&((area>1.e-8) if k=="R15/CONTEXT/NORTH-LAKE" else (abs(area)>1.e-8))
        if np.any(good):
            token=f"prior_{len(chosen):03d}"
            chosen[token]=xyz[good]
            manifest[token]={"component_id":k,"name":obj.name,"number":int(good.sum())}
    assert chosen
    np.savez_compressed(WORK/"R15已保存场地三角.npz",**chosen)
    write(WORK/"R15已保存场地三角.json",{"source_sha256":BASE_SHA,"datasets":manifest})
    print("R16: previous visible grade",sum(len(x) for x in chosen.values()),flush=True)
    assert digest(BASE)==BASE_SHA


if __name__=="__main__":
    main()
