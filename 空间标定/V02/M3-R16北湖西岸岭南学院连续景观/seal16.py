"""Repair the floor/heel gap and the exposed east join after checking obliques."""
from pathlib import Path
import sys, numpy as np, bpy
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
from join_r16 import white_material,projected_mesh,new_object
from capture_r16 import key,object_xyz,triangle_indices
from check_region_r16 import mesh_tree,hit,surface_key
TARGET=ROOT/"北湖西侧岭南学院_接缝复查白模R16.blend"
def fit(scene):
    import conform16
    conform16.apply(scene)
    group=bpy.data.collections.new("R16 · 岭南堂东径接头与伍沾德堂勒脚")
    scene.collection.children.link(group)
    data=np.load(REVIEW/"东支路交接面.npz")
    me=bpy.data.meshes.new("东径四方交接支承")
    uniq,f=np.unique(data["terrain"].reshape(-1,3),axis=0,return_inverse=True)
    me.from_pydata(uniq.tolist(),[],f.reshape(-1,3).tolist());me.update()
    me.materials.append(white_material("transition"))
    for i in me.polygons:i.use_smooth=True
    ob=new_object(group,"R16/JOIN/EAST-GRADE","bank",me,"R15.2 four retained TIN edges")
    for kind in ("stone","service","edge"):
        me,count,_=projected_mesh(kind,data[kind],data[kind+"_panel"],.009)
        o=new_object(group,"R16/JOIN/EAST-"+kind.upper(),kind,me,"way/300949482 way/301016490")
        o["r16_individual_units"]=count
    depth=[]
    for direction in ("east","north","west","south"):
        o=next(o for o in scene.objects if key(o)=="base-"+direction+"-bearing" and str(o.get('part_id','')).endswith('000011'))
        v=object_xyz(o);z=float(v[:,2].min())
        bottom=v[np.abs(v[:,2]-z)<.002]
        a,b=np.linalg.eigh(np.cov(bottom[:,:2].T))
        xy=bottom[:,:2]@b
        x,y=xy.min(0)-[.006,.004];X,Y=xy.max(0)+[.006,.004]
        rect=np.array([[x,y],[X,y],[X,Y],[x,Y]])@b.T
        if np.linalg.det(b)<0:rect=rect[::-1]
        vertices=[(*pt,h) for h in (4.765,z+.006) for pt in rect]
        m=bpy.data.meshes.new("同轴砖基下收 "+direction)
        m.from_pydata(vertices,[],[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)])
        m.materials.append(white_material("transition"));m.update()
        ob=new_object(group,"R16/JOIN/011-"+direction.upper(),"base_return",m,key(o))
        ob["entity_id"]=o.get("entity_id","SYSU-SC-DRAFT-BLDG-000011")
        ob["source_part_id"]=o.get("part_id","000011")
        ob["walk_role"]="display_only"
        depth.append([key(o),z,round(X-x,3),round(Y-y,3)])
    bpy.context.view_layer.update()
    print("R16 shoes",depth,flush=True)
    return depth

def review(scene):
    added=[o for o in scene.objects if key(o).startswith("R16/JOIN/")]
    assert len(added)==8
    surfaces=[o for o in scene.objects if surface_key(o) or key(o).startswith(("R16/WALK/","R16/WEST/"))]
    before=mesh_tree([o for o in surfaces if not key(o).startswith("R16/JOIN/")])
    bed=mesh_tree([o for o in added if key(o).endswith("GRADE")])
    all_walk=mesh_tree(surfaces+added,top=True)
    sections=[]
    for xy,end,span in [((156.977972,419.5034),(160.7,439.2),1.53),((157.886,424.326),(166.3,422.99),.87)]:
        p,q=map(np.array,(xy,end));d=(q-p)/np.linalg.norm(q-p)
        offsets=np.array([-d[1],d[0]])*span
        a=np.linspace(p,q,1+int(np.linalg.norm(p-q)*5))
        points=np.array([a-offsets,a,a+offsets])
        after=[[hit(all_walk,x)[0] for x in row] for row in points]
        pre=sum(hit(before,x)[0] is None for row in points for x in row)
        gap=sum(z is None for row in after for z in row)
        sections.append({"from":xy,"to":end,"samples":points.shape[1]*3,"missing_before":pre,
              "missing_now":gap,"max_step_m":float(np.nanmax(np.abs(np.diff(np.array(after,float),axis=1)))),"z":after})
    # Compare the two tile boundaries to pre-existing road support, excluding the new fill.
    edges=[];no_support=[];check_count=0
    for y in np.linspace(390.83,428.91,413):
        for x,sign in ((158,-1),(163,1)):
            a,_=hit(before,(x+sign*.002,y));b,_=hit(bed,(x-sign*.002,y))
            if a is None or b is None:no_support.append([x,y]);continue
            edges.append(abs(a-b));check_count+=1
    wall=mesh_tree([o for o in added if "011-" in key(o)])
    sight=[]
    for cy in [485,486]:
        cam=next(o for o in scene.objects if o.name.startswith("B03_") and o.type=="CAMERA")
        v=Vector(((787/824-.5)*36,(.5-cy/515)*36*515/824,-cam.data.lens))
        ray=cam.matrix_world.to_quaternion()@v.normalized()
        loc=wall[0].ray_cast(cam.location,ray,50.)[0]
        sight.append(list(loc) if loc else None)
    result={"continuity":sections,"side_pairs":check_count,"side_missing":no_support,"side_max_dz_m":max(edges),
            "rays_through_b03_now_hit":sight,"seating":{}}
    for o in added:
        if "011-" not in key(o):continue
        coords=object_xyz(o)
        pts=np.vstack([np.linspace(a,b,160) for a,b in zip(coords[:4,:2],np.roll(coords[:4,:2],1,axis=0))])
        pairs=[hit(before,p)[0] for p in pts]
        gaps=[coords[:,2].min()-z for z in pairs if z is not None]
        result["seating"][key(o)]={"samples":len(gaps),"deepest_exposed_m":max(gaps+[0.])}
    result["passed"]=all(not r["missing_now"] and r["max_step_m"]<.165 for r in sections) and not no_support and max(edges)<.031 and all(sight) and all(not r["deepest_exposed_m"] for r in result["seating"].values())
    return result
if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert read(REVIEW/"四栋片区白模预审.json")["scene_sha256"]==digest(WHITE)
    foot=fit(scene)
    scene["edition"]="R16-white-joined-02"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET),compress=True,relative_remap=False)
    write(REVIEW/"接缝修后白模.json",{"source":digest(WHITE),"sha256":digest(TARGET),"support_skirt":foot})
