"""Apply the external grade to the original mesh owners, and carry each stone fragment on its support."""
from project_r16 import *
from check_region_r16 import key,mesh_tree,object_xyz,hit
import numpy as np
import bpy

OWNERS={r["token"]:r["k"] for r in read(WORK/"衔接支承索引.json")["surfaces"]}

def replace_z(o,dz):
    inv=np.asarray(o.matrix_world.inverted().to_3x3())[:,2]
    p=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get("co",p)
    local=p.reshape(-1,3)+dz[:,None]*inv
    o.data.vertices.foreach_set("co",np.ascontiguousarray(local,np.float32).ravel())
    o.data.update()
    o["r16_adjustment"]="R16 outer grade 03, z only, same XY and ownership"

def apply(scene):
    report={}
    targets=np.load(REVIEW/"外缘调坡节点.npz")
    by={key(o):o for o in scene.objects if o.type=="MESH" and key(o)}
    meshes=[by[OWNERS[k]] for k in targets.files]
    for k in targets.files:
        o=by[OWNERS[k]];p=object_xyz(o)
        data=targets[k]
        if k=="a12":
            from road_r16 import attr_array,int_attr
            with np.load(WORK/"整坡支承.npz") as d:
                tri=d[k];parents=d[k+"_face"]
            me=o.data
            pts,ids=np.unique(tri.reshape(-1,3).astype(np.float32),axis=0,return_inverse=True)
            assert np.allclose(o.matrix_world,np.eye(4))
            clipped=bpy.data.meshes.new("R16 · 室内板下与墙外分面")
            clipped.from_pydata(pts.tolist(),[],ids.reshape(-1,3).tolist())
            for mat in me.materials:clipped.materials.append(mat)
            for attr in me.attributes:
                if attr.domain=="FACE" and attr.data_type=="INT" and not attr.name.startswith(".") and attr.name!="material_index":
                    int_attr(clipped,attr.name,attr_array(me,attr.name)[parents])
            slots=np.empty(len(me.polygons),'i')
            me.polygons.foreach_get("material_index",slots)
            clipped.polygons.foreach_set("material_index",slots[parents])
            clipped.update()
            o.data=clipped
            report[k]={"name":key(o),"before_nodes":len(p),"after_nodes":len(pts),"face_count":len(tri)}
            continue
        table={tuple(a):z-w for a,(x,y,w,z) in zip(np.round(data[:,:3]*1e5).astype('i'),data)}
        moved=np.array([table.get(tuple(pt),0.) for pt in np.round(p*1e5).astype("i")])
        replace_z(o,moved)
        report[k]={"name":key(o),"changed_nodes":int((np.abs(moved)>.00001).sum()),"max_change_m":float(abs(moved).max())}
    bpy.context.view_layer.update()
    changes=np.load(REVIEW/"西缘修订网格.npz")
    from join_r16 import projected_mesh
    for k in ("a10","a12"):
        o=by[OWNERS[k]];p=object_xyz(o)
        data=changes[k]
        table={tuple(p):v for p,v in zip(np.round(data[:,:3]*1e4).astype('i'),data[:,3])}
        delta=np.array([table.get(tuple(a),0.) for a in np.round(p*1e4).astype('i')])
        replace_z(o,delta)
        report[k]["west_revision_vertices"]=int(np.sum(abs(delta)>.00001))
    for o in [o for o in scene.objects if key(o).startswith("R16/WALK/")]:
        k=o["role"]
        m,count,n=projected_mesh(k,changes[k],changes[k+"_ids"],.009 if k=="edge" else .0075)
        o.data=m
        o["r16_individual_units"]=count
        report[key(o)]={"panels":count,"upper_triangles":n}
    write(REVIEW/"同坡道路与场地修订.json",report)
    scene["r16_ground_revision"]="R16-SEAM-03"
    print("Graded",report,flush=True)

def verify(scene):
    archive=np.load(REVIEW/"外缘两侧与远端原始断面.npz")
    by={key(o):o for o in scene.objects if o.type=="MESH" and key(o)}
    meshes={k:mesh_tree([by[OWNERS[k]]]) for k in ("a08","a09","a10","a11","a12","a13","a14")}
    results={}
    for k in ("a08","a09","a10","a11","a13","a14"):
        z1=[];z2=[];xy=[];pre=[];miss=[]
        g=meshes[k];other=meshes["a12"]
        for x,y,dx,dy,dl,own,neighbour,*_ in archive[k]:
            # At 586 exclude the inward-facing edge of its 30 cm band, hidden within the brick envelope.
            if k=="a09":
                u,v=(np.array([x,y])-[96.12,465.22])@np.array([[.97558,.21966],[-.21966,.97558]])
                if dx*(x-84.17)+dy*(y-467.48)<0.:continue
            a,_=hit(g,(x-dx*.016,y-dy*.016));b,_=hit(other,(x+dx*.016,y+dy*.016))
            if a is None or b is None:miss.append((x,y));continue
            z1.append(a);z2.append(b);xy.append([x,y]);pre.append(abs(own-neighbour))
        dif=abs(np.array(z1)-np.array(z2))
        a=int(np.argmax(dif))
        results[k]={"name":OWNERS[k],"count":len(xy),"misses":miss,
                    "prior_max_m":max(pre),"now_max_m":float(dif[a]),"now_p95_m":float(np.percentile(dif,95)),
                    "at_xy":xy[a],"over_03":int(sum(dif>.03))}
    print("Band residuals",[(k,v["count"],v["now_max_m"],len(v["misses"])) for k,v in results.items()],flush=True)
    return {"passed":all(q["over_03"]==0 and not q["misses"] for q in results.values()),"pairs":results}
