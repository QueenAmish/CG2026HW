"""Near-field leaf density and 3-D root readings of the actual native instances in the viewing pyramid."""
from pathlib import Path
import sys,bpy,numpy as np,math
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sward171 import *
import studies171 as visual
from white_views17 import cam
def slice_frame(s,key,holder):
    e=visual.available()[key];a=Vector(e["eye"]);b=Vector(e["aim"])
    c=s.camera;c.location=a;c.rotation_euler=(b-a).to_track_quat('-Z','Y').to_euler()
    c.data.lens=e["lens"]
    s.view_layers[0].update()
    t=c.matrix_world.inverted();w=18./e['lens'];h=w*.625
    end=[];proto={};n=0
    for v in bpy.context.evaluated_depsgraph_get().object_instances:
        if not v.is_instance or v.parent is None or v.parent.original!=holder:continue
        x=v.object.original
        mat=v.matrix_world
        loc=t@mat.translation
        n+=1
        if loc.z>=.0 or abs(loc.x)>-w*loc.z or abs(loc.y)>-h*loc.z:continue
        idx=proto.setdefault(x.name,(len(proto),x.data['blades'],x.data['tip_z_p50_mm']))
        end.append([*mat.translation,*mat.to_scale(),*idx,(mat.translation-a).length,loc.x/(-w*loc.z),loc.y/(-h*loc.z)])
    z=np.asarray(end)
    np.savez_compressed(PLAN/('草叶可视范围_'+key+'.npz'),data=z,eye=e['eye'])
    out=dict(instances=n,within_view=len(z),leaves=int(z[:,7].sum())if len(z)else 0,classes=proto)
    if len(z):
        for name,pick in [('bottom',z[:,-1]<-.78),('middle',(z[:,-1]>=-.78)&(z[:,-1]<-.43)),('high',z[:,-1]>=-.43)]:
            g=z[pick]
            if len(g):
                center=np.mean(g[:,:3],axis=0);area=np.ptp(g[:,0])*np.ptp(g[:,1])
                label=(g[:,8]*g[:,5])*(900*e['lens']/36000/g[:,9])
                out[name]=dict(total=len(g),leaves=int(g[:,7].sum()),heights_px=np.percentile(label,[5,50,95]),metres_from_eye=np.percentile(g[:,9],[10,50,90]),
                     spans=np.percentile(g[:,:3],[10,90],axis=0),leaf_height_50_mm=np.median(g[:,8]*g[:,5]))
    print(key,n,len(z),out["leaves"],[(a,out[a]["total"],round(float(out[a]["heights_px"][1]),1))for a in ('bottom','middle','high') if a in out],flush=True)
    return out
def main():
    bpy.ops.wm.open_mainfile(filepath=str(TEMP/'草皮地被测量.blend'),load_ui=False,use_scripts=False)
    s=bpy.context.scene;h=next(o for o in s.objects if o.get('component_id')==PREFIX+'DISPERSION')
    names=['T01','W01','W08','H12','H10','L25','C01','E07','E11']
    write(VER/'视锥内矮茬密度.json',{k:slice_frame(s,k,h)for k in names})
if __name__=='__main__':main()
