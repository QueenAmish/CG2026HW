"""Independent travel / contacts / asset audit, evaluated from a newly opened master."""
import sys,math,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
from compose162 import reload
import cinema162,held162,commons162,duff162,junction162
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from site_support import world_vertices,triangles
from collections import Counter

def curves(obj):
    ad=obj.animation_data
    items=[(bag.slot_handle,c.data_path,c.array_index,len(c.keyframe_points)) for l in ad.action.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]
    print("Animation slot",obj.name,ad.action_slot_handle,items,flush=True)
    return [f for l in ad.action.layers for strip in l.strips for b in strip.channelbags if b.slot_handle==ad.action_slot_handle for f in b.fcurves]
def pose(s):
    path=np.array(read(cinema162.TRACK)["points"])
    n=len(path)
    cam=s.camera
    assert key(cam)=="R162/SHOT/TRACK01"
    readings=np.zeros((n,7));active=[]
    for obj in (cam,cam.data):
        for c in curves(obj):
            idx={"location":0,"rotation_euler":3,"lens":6}[c.data_path]+c.array_index
            assert len(c.keyframe_points)==n and idx not in active
            readings[:,idx]=np.fromiter([c.evaluate(i) for i in range(1,n+1)],'f')
            active.append(idx)
    assert len(active)==7
    err=np.max(np.abs(readings[:,:3]-path[:,:3]))
    yaw=np.max(abs(-np.degrees(readings[:,5])-path[:,3]))
    pitch=np.max(abs(np.degrees(readings[:,3])-90.-path[:,4]))
    lens=np.max(abs(readings[:,6]-path[:,5]))
    assert err<.000070 and yaw<.001 and pitch<.001 and lens<.001
    indices=[1,24,132,164,247,415,586,733,961,1162,1301,1443,1488]
    actual=[]
    for i in indices:
        s.frame_set(i);s.view_layers[0].update()
        pt=s.camera.matrix_world.translation
        assert (pt-Vector(path[i-1,:3])).length<.0001 and abs(s.camera.data.lens-path[i-1,5])<.001
        actual.append([i,list(pt),s.camera.data.lens])
    s.frame_set(1);s.view_layers[0].update()
    return readings[:,:3],dict(keys=n,scene_range=[s.frame_start,s.frame_end],maximum_coordinate_error=err,
       max_angle_error_deg=max(yaw,pitch),max_lens_mm=lens,controls=actual,fps=s.render.fps,
       endpoint_average_m=float(np.linalg.norm(readings[0,:3]-readings[-1,:3])),blind_commit=held162.commit())
def sweep(s,points):
    # Direct vertical and lateral clearance checks in the full scene, including the furnishings,
    # branches, live posts and other new meshes. Transparent surfaces receive the identical test.
    top=points.max(0)+[1.,1.,.61];bot=points.min(0)-[1.,1.,2.3];banks=[];names=[]
    for ob in s.objects:
        if ob.type!='MESH' or not ob.data.polygons or ob.hide_render:continue
        box=np.array([ob.matrix_world@Vector(x) for x in ob.bound_box])
        if np.any(box.min(0)>top) or np.any(box.max(0)<bot):continue
        p=world_vertices(ob);idx=triangles(ob)
        if len(idx)==0:continue
        tr=p[idx];keep=np.all(tr.min(1)<top,axis=1)&np.all(tr.max(1)>bot,axis=1)
        if not keep.any():continue
        banks.append(tr[keep]);names.append(key(ob))
    offsets=np.cumsum([len(q) for q in banks]);data=np.concatenate(banks)
    bvh=BVHTree.FromPolygons(data.reshape(-1,3).tolist(),np.arange(data.size//3).reshape(-1,3).tolist(),all_triangles=True)
    def obj(j):return names[np.searchsorted(offsets,j,side='right')]
    surfaces=Counter();other=[];clear=[];xsect=[]
    for i,p in enumerate(points):
        for dz in (0.,.09,-.22,-.50,-.77,-1.08):
            eye=p+[0.,0.,dz]
            q,no,j,d=bvh.find_nearest(eye,.52)
            if q is not None:
                clear.append((d,i+1,dz,obj(j)))
                if d<(.116 if dz<=-1 else .198):other.append([i+1,dz,d,obj(j)])
        if i+1<len(points):
            v=points[i+1]-p
            q,no,j,d=bvh.ray_cast(p,v,float(np.linalg.norm(v)))
            if q is not None:xsect.append((i+1,obj(j)))
        q,no,j,d=bvh.ray_cast(p,(0,0,-1),2.)
        if q is None or d<1.16:other.append([i+1,"support",d,obj(j) if j is not None else "gap"])
        else:surfaces[obj(j)]+=1
    print("clearance",len(other),other[:4],len(xsect),sorted(clear)[:1],flush=True)
    return dict(triangles=len(data),objects=len(banks),samples=len(points),cameras_crossing=xsect,obstructions=other,
      min_distances=sorted(clear)[:4],ground_contacts=surfaces,scope="All active native mesh triangles. Dynamic leaf instances are inspected in rendered images.")
def wiring(s):
    broken=[]
    for o in list(s.objects)+list(bpy.data.lights)+list(bpy.data.node_groups)+[s,s.world.node_tree]+[m.node_tree for m in bpy.data.materials if m.use_nodes]:
        action=getattr(o,'animation_data',None)
        if not action:continue
        for d in action.drivers:
            if not d.is_valid or not d.driver.is_valid:broken.append([o.name,d.data_path,d.driver.expression])
    return broken
def new_mesh(s):
    by={key(o):o for o in s.objects if o.type=='MESH'}
    trees={}
    def mesh(k):
        if k not in trees:
            o=by[k];trees[k]=BVHTree.FromPolygons(world_vertices(o).tolist(),triangles(o).tolist(),all_triangles=True)
        return trees[k]
    bearing=[]
    for k,(p,owner) in read(CHECK/"样板四修.json")['entrance'].items():
        o=by['R162/ARRIVAL/586/'+k]
        v=world_vertices(o);near=v[v[:,2]<v[:,2].min()+.00022];gaps=[]
        for r in near:
            a=mesh(owner).ray_cast((r[0],r[1],r[2]+.034),(0.,0.,-1.),.069)[0];assert a
            gaps.append(float(r[2]-a.z))
        bearing.append([k,len(near),min(gaps),max(gaps)])
    assert max(max(abs(z[2]),abs(z[3])) for z in bearing)<.003
    subs=read(CHECK/"完整母版.json")["rooms"]["planters"]["base_points"]
    dist=[mesh('L4-western-booths').find_nearest(p)[3] for p in subs]
    assert len(subs)==210 and max(dist)<.001
    floor,hard=duff162.grounds(s);seed=[]
    for k in ('R162/MICRO/ROOT-HUMUS','R162/MICRO/BIOTA','R162/SOIL/0','R162/SOIL/1','R162/SOIL/2','R162/SOIL/3'):
        p=world_vertices(by[k]);clearances=[];roads=[];misses=0
        for x,y,z in p:
            v=duff162.sample(floor,x,y)
            if v is None:misses+=1;continue
            clearances.append(z-v[0])
            h=duff162.sample(hard,x,y)
            if h and abs(z-h[0])<.05:roads.append((x,y,z))
        seed.append(dict(id=k,count=len(p),range=[min(clearances),max(clearances)],missed=misses,over_paving=len(roads)))
    print("seed",seed,flush=True)
    return dict(receiving_objects=bearing,planter_error_m=max(dist),planter_centres=len(subs),near_roots=seed)
def main():
    s=reload(OUT,"完整母版");rec=dict(sha=digest(OUT))
    X,rec["motion"]=pose(s)
    rec["swept"]=sweep(s,X);rec["tree_pit"]=junction162.review(s)
    import songyuan162
    rec["road_repairs"]=songyuan162.release(s)
    rec["library"]=commons162.review(s)
    rec["new_geometry"]=new_mesh(s)
    rec["invalid_drivers"]=wiring(s)
    rec["passed"]=not (rec["swept"]['obstructions'] or rec["swept"]['cameras_crossing'] or rec["invalid_drivers"]) and all(
        not v['over_paving'] and not v['missed'] and max(map(abs,v['range']))<=.007 for v in rec["new_geometry"]["near_roots"])
    write(CHECK/'路线与细件.json',rec);print("route QA",rec["passed"],rec["invalid_drivers"][:4])
    assert rec["passed"]
if __name__=="__main__":main()
