"""Compare the western bank grades in the rejected draft and the saved neutral candidate."""
from pathlib import Path
import argparse
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from terrain152 import point_array, face_array
from site152 import CHECK, CTX, OUT, WORK, digest, write


def slopes(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    ground=next(o for o in bpy.context.scene.objects if o.get("component_id")==CTX and not o.hide_render)
    faces=point_array(ground)[face_array(ground)]
    x,y=faces.mean(axis=1)[:,:2].T
    surface=np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0])
    bank_x=127.112+.1857*(y-490.682)
    in_band=(x>bank_x-7)&(x<bank_x+.1)&(y>508)&(y<610)&(np.abs(surface[:,2])>.025)
    grad=np.linalg.norm(surface[in_band,:2],axis=1)/np.abs(surface[in_band,2])
    return {"scene_sha256":digest(path),"triangles":len(grad),"median_slope":float(np.median(grad)),
            "p95_slope":float(np.percentile(grad,95)),"max_slope":float(grad.max()),
            "p95_deg":float(np.rad2deg(np.arctan(np.percentile(grad,95))))}


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--first-pass",type=Path,help="Optional archived pre-grading draft for repeating the historic comparison")
    args=ap.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if args.first_pass:
        assert digest(args.first_pass)=="ce6e9529d0b7e1dc99742f5a5d9e9bf000bfce357de4f2cef5b9bc06aac2557f"
        draft=slopes(args.first_pass)
        candidate=slopes(WORK/"北湖岸线白模预审候选.blend")
        write(CHECK/"学人馆侧西岸坡度复查.json",{"draft":draft,"neutral_candidate":candidate,
              "sampling":"saved actual context triangles with centroid inside western seven-metre bank at Y508..610; area >0.0125 m2"})
    else:
        write(CHECK/"成品西岸坡度独立读数.json",slopes(OUT))
