"""Swing the two actual saved door meshes, keeping each surveyed pivot fixed."""
import json,sys,math,bpy,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import audit as a
R=a.root
scene=a.data('R17原位设计.json')
A=np.array(scene['basis']);C=np.array(scene['center']);H=24.7
def local(xyz):
    xy=(xyz[:,:2]-C)@A.T
    return np.c_[xy[:,1]-1.078,12.192-xy[:,0],xyz[:,2]-H]
def tree(pts,tris):
    return BVHTree.FromPolygons(pts.tolist(),tris.tolist(),all_triangles=True)
def run():
    bpy.ops.wm.open_mainfile(filepath=str(R/'model.blend'),load_ui=False)
    bpy.context.view_layer.update()
    parts={};frame=None
    for o in bpy.data.collections['Campus_Model'].all_objects:
        k=o['component_id']
        if k not in ('east.frame','east.leaf0','east.leaf1'):continue
        pts=local(a.vertices(o));tri=np.empty((len(o.data.loop_triangles),3),dtype='i')
        o.data.loop_triangles.foreach_get('vertices',tri.ravel())
        if k=='east.frame':
            frame=tree(pts,tri)
            # Isolate both real stop strips and the horizontal head strip.
            pick=pts[tri].mean(1)
            stop=tree(pts,tri[(pick[:,1]>.974)&(pick[:,1]<1.012)&(abs(pick[:,0])<.811)&(pick[:,2]<2.106)])
            continue
        q=local(np.array([o['swivel_point_xyz']]))[0]
        parts[k]=(pts,tri,q,o['sweep_to_closed'])
    def rotated(f):
        leaves=[]
        for k in ('east.leaf0','east.leaf1'):
            pts,tri,q,ang=parts[k];theta=ang*f
            c,s=math.cos(theta),math.sin(theta)
            xyz=(pts-q)@np.array([[c,s,0],[-s,c,0],[0,0,1]])+q
            leaves.append(tree(xyz,tri))
        return leaves
    report={'model_sha256':a.digest(R/'model.blend'),'scene_sha256':a.digest(R/'scene.blend'),
        'scope':'原网格铰链轴从保存姿态至关闭同步回转，测扇扇、扇与木门挡，铰链嵌固处不列为门挡碰撞。实测闭合遮缝和开门中心走道。'}
    intersections=[]
    for f in np.linspace(0,1,135):
        t1,t2=rotated(f)
        if t1.overlap(t2) or t1.overlap(stop) or t2.overlap(stop):
            intersections.append([float(f),len(t1.overlap(t2)),len(t1.overlap(stop)),len(t2.overlap(stop))])
    report['swing_states']=135;report['leaf_leaf_or_stop_conflicts']=intersections
    def clear(trees,u,z):
        return not any(t.ray_cast((u,.54,z),(0,1,0),1.65)[0] for t in trees)
    shut=[frame,*rotated(1.)];opened=[frame,*rotated(0.)]
    loss=[];samples=0
    for u in np.r_[np.linspace(-.809,-.763,13),np.linspace(-.017,.017,13),np.linspace(.763,.809,13)]:
        for z in np.linspace(.028,2.096,73):
            samples+=1
            if clear(shut,u,z):loss.append([u,z])
    for u in np.linspace(-.805,.805,137):
        samples+=1
        if clear(shut,u,2.101):loss.append([u,2.101])
    minimum=100;heights=list(np.linspace(.027,2.066,74))+[.978,.994,1.939]
    for z in heights:
        for s in [-1,1]:
            widths=[u for u in np.arange(.25,.61,.001) if not clear(opened,u*s,z)]
            if widths:minimum=min(minimum,2*min(widths)-.002)
    report.update(closed_ray_count=samples,closed_light_leaks=len(loss),examples=loss[:8],
                  open_heights=len(heights),minimum_centered_clear_width_m=minimum)
    report['passed']=bool(not intersections and not loss and minimum>.75 and minimum<1.1)
    print(str(report)[:870])
    (R/'门挡与双扇复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert report['passed']
run()
