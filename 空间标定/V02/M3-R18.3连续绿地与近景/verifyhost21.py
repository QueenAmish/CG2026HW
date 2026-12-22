import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from herb21 import *
import grass21 as base
from cams21 import CAMS
def check(scene,take):
 d=np.load(WORK21/'field.npz')
 for k in ['zone','aux']:
    im=next(i for i in bpy.data.images if i.name=='R183 '+k)
    ar=np.empty(len(im.pixels),'f');im.pixels.foreach_get(ar)
    diff=abs(np.rint(ar*255)-d[k].ravel())
    print(k,np.max(diff),np.mean(diff),flush=True)
    assert np.max(diff)<=1.
 from mathutils import Vector
 cam=bpy.data.objects.new('样本相机',bpy.data.cameras.new('样本相机'));scene.collection.objects.link(cam);scene.camera=cam
 a={}
 for k in take:
    cam.location=CAMS[k][0]if isinstance(k,str) else k
    scene.view_layers[0].update()
    dg=bpy.context.evaluated_depsgraph_get()
    points=[]
    for inst in dg.object_instances:
        if not inst.is_instance:continue
        q=inst.object
        if 'r183_bank' in q.data:points.append([*inst.matrix_world.translation,q.data['r183_bank'],inst.matrix_world.to_scale()[2]])
    if points:
        arr=np.array(points);print(k,len(points),np.bincount(arr[:,3].astype(int),minlength=7),np.round(np.quantile(arr[:,4],[.2,.8]),3),flush=True)
        a[str(k)]=arr
    else:print(k,'none',flush=True)
 np.savez_compressed(WORK21/'probes.npz',**a)
if __name__=='__main__':check(base.op(BUNDLE),['J04','北草坪近草','岭南路草缘','园东路树脚','J14','图书馆林下','南区路肩','45','马岗院落',(194.,672.,10.),(100.,250.,102.)])
