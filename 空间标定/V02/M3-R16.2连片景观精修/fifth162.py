import sys,bpy,math,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import checkpoint,reload,execute
import commons162,motion162
from mathutils import Vector
from site_support import world_vertices,triangles
P5=WORK/"样板五修.blend"
def testdata(s):
    by={key(o):o for o in s.objects}
    booth=by['L4-western-booths']
    m=booth.data;m.calc_loop_triangles()
    np.savez_compressed(WORK/'餐厅盆栽.npz',tri=world_vertices(booth)[triangles(booth)],slots=np.array([f.material_index for f in m.loop_triangles]))
    for k in ('L1/structural_slab/white','east-lingnan-emblem','east-strips-and-sills','east-central-arch','L4-western-booths'):
        print(k,[sl.material.name for sl in by[k].material_slots],flush=True)
    # Inferred additional examination angles. Existing cameras stay fixed.
    for name,eye,target,lens in [
      ("J12_东岸树穴植被接缝",(315.65,356.473,9.652),(314.826,356.623,9.171),48.),
      ("J13_图书馆推荐书架",(67.68,376.177,13.56),(64.32,378.51,12.91),50.),
      ("J14_校道近地草根",(55.92,430.835,8.995),(56.459,430.66,8.448),44.),
      ("J15_伍沾德堂访客视角",(88.418,462.012,10.188),(86.718,463.214,9.366),38.),
      ("J16_牌坊反向沿校道",(187.6,657.,5.31),(155.4,543.,7.02),35.)]:
        camera=bpy.data.cameras.new(name);camera.clip_start=.023;camera.clip_end=2850.;camera.lens=lens
        o=bpy.data.objects.new(name,camera);o.location=eye;o.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
        o['component_id']='R162/CAMERA/'+name.split('_')[0];o["evidence_state"]="inferred"
        s.collection.objects.link(o)
def run():
    s=reload(WORK/'林下细叶.blend','林下细叶')
    metrics={}
    testdata(s)
    execute('commons',metrics,lambda:commons162.detail(s))
    execute('stage',metrics,lambda:commons162.fill(s))
    execute('motion',metrics,lambda:motion162.apply(s))
    checkpoint(s,P5,metrics,"样板五修")
if __name__=='__main__':run()
