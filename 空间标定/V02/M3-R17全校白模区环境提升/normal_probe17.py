from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ground17 import *
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
o=terrain(bpy.context.scene)['CAMPUS/TERRAIN/0/1/1'];orig=o.data
print('mesh',len(orig.vertices))
for spin in [1,2,3,4,5,6]:
    m=orig.copy()
    o.data=m
    face=m.polygons[16036]
    # Cyclic only; preserve face index and orientation
    if spin<=2:
        a=pull(m.loops,'vertex_index','i')
        b=pull(m.loops,'edge_index','i')
        ids=list(face.loop_indices)
        a[ids]=np.roll(a[ids],spin)
        b[ids]=np.roll(b[ids],spin)
        m.loops.foreach_set('vertex_index',a);m.loops.foreach_set('edge_index',b)
    else:
        off=np.array([[0.,128.,0.],[0.,224.,0.],[128.,253.5,16.],[127.5,253.5,17.]][spin-3])
        x=pull(m.vertices,'co','f',3)
        x=x.astype(float);v=np.array(x-off,'f')
        print('pos diff',spin,abs(v.astype(float)+off-x).max())
        m.vertices.foreach_set('co',v.ravel())
    m.update()
    slopes(o,True);r=slopes(o,False)
    print('residual',spin,r['irregular_smoothing'],r['neighbour_area_m2'],list(m.corner_normals[face.loop_start].vector),r['flat_flips'])
    o.data=orig
    bpy.data.meshes.remove(m)
