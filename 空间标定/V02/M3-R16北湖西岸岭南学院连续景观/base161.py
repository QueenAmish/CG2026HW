"""Keep R16 source assets intact. White pass and derivative share one metrical support."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import *
from check_region_r16 import architecture,road_readback,sector_seam,surface_key,mesh_tree,hit,object_xyz,triangle_indices,key
from conform16 import replace_z,verify as perimeter
from seal16 import TARGET
import seal16
D=ROOT/"西廊近景R16.1";OUT=D/"复核";S=D/"参数";VIS=D/"预览"
W=ROOT/"北湖西侧岭南学院_西廊白模R16.1.blend"
F=ROOT/"北湖西侧岭南学院_西廊近景R16.1.blend"
B12="B12_丰盛堂至伍沾德堂西廊"
def save(scene,path):
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()
    assert not bpy.data.libraries
    assert not any(i.source=="FILE" and i.type=="IMAGE" and not i.packed_file for i in bpy.data.images)
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    return digest(path)
def xyz(obj):
    return object_xyz(obj)[triangle_indices(obj)[0]]
def step_frame(scene):
    stair=next(o for o in scene.objects if key(o)=="site-C-Round")
    p=object_xyz(stair)
    lo=p[:,2].min()
    q=p[abs(p[:,2]-lo)<.001,:2]
    vec=np.array([.997882,.06505]);vec=vec/np.linalg.norm(vec)
    axes=np.stack((vec,[-vec[1],vec[0]]),axis=1)
    st=q@axes
    return st.min(0),st.max(0),axes,lo
def stitch(scene,coloured=False):
    sidewalk=next(o for o in scene.objects if key(o)=="R16/WALK/STONE")
    p=object_xyz(sidewalk);n=len(p)//2;dz=np.zeros(n)
    for sample in read(OUT/"收边前两处石面量读.json")["records"]:
        i=sample["id"]*3
        center=p[i:i+3].mean(0)
        assert np.linalg.norm(center-np.asarray(sample["at"]))<.0001
        # Shift the solid, including its underside, not the original ground triangle.
        dz[i:i+3]=sample["base"]+.0075-center[2]
    replace_z(sidewalk,np.r_[dz,dz])
    sidewalk["r161_edge_pieces_reseated"]=2
    q=np.load(S/"内接边细缝.npz")["quad"]
    mesh=bpy.data.meshes.new("相邻显示面 · 不等边竖向收口")
    mesh.from_pydata(q.reshape(-1,3).tolist(),[],np.arange(4*len(q)).reshape(-1,4).tolist())
    mesh.update()
    if coloured:
        sys.path.insert(0,str(R152))
        from materials152 import detail_stone
        mat=detail_stone("微接面腐土",(.038,.042,.014),(.092,.079,.036),True)
    else:
        mat=bpy.data.materials.new("R16.1 · 地表接边");mat.diffuse_color=(.5,.49,.46,1.)
    mesh.materials.append(mat)
    o=bpy.data.objects.new("内接边 · 限双侧已有承托",mesh)
    collection=next(c for c in scene.collection.children if c.name.startswith("R16.1 · 丰盛堂外梯"))
    collection.objects.link(o)
    o["component_id"]="R161/RETURN/SIDE-FACING"
    o["entity_id"]="R16-LINGNAN-STREETS";o["role"]="vertical_display_return"
    o["geometry_revision"]="R161-EDGE-02";o["evidence_state"]="inferred"
    o["source_record_id"]="R16.1 registered ground open edge pairs"
    o["horizontal_fill_m2"]=0.;o["upper_surface_changed"]=False
    return len(q)
def footing(scene,coll):
    # The original stair has a flat underside at 6.390 m. Return a closed plinth to the soil.
    a,b,Q,base=step_frame(scene)
    vertices=[];faces=[];corners=np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])
    for dil,z in ((-.018,5.875),(-.018,base-.058),(-.003,base-.035),(-.003,base+.013)):
        xy=((a+b)/2+corners*((b-a)/2+dil))@Q.T
        vertices.extend([(*p,float(z)) for p in xy])
    for j in range(3):
        first=j*4
        for i in range(4):
            ix=first+i;iy=first+(i+1)%4
            faces.append([ix,iy,iy+4,ix+4])
    faces.extend([[3,2,1,0],[12,13,14,15]])
    mesh=bpy.data.meshes.new("丰盛堂圆厅外梯 · 内收阴脚、基身和承压唇")
    mesh.from_pydata(vertices,[],faces);mesh.update()
    m=bpy.data.materials.new("R16.1 · 侧阶石作")
    m.diffuse_color=(.455,.461,.452,1.);mesh.materials.append(m)
    ob=bpy.data.objects.new("圆厅外梯 · 连续收脚",mesh);coll.objects.link(ob)
    ob["component_id"]="R161/RETURN/FS-C";ob["entity_id"]="SYSU-SC-DRAFT-BLDG-000037"
    ob["source_part_id"]="SYSU-SC-DRAFT-PART-000037";ob["source_record_id"]="site-C-Round underside + west actual grade"
    ob["evidence_state"]="inferred";ob["geometry_revision"]="R16.1-FS-C-CONTACT"
    ob["role"]="nonstructural_display_return"
    return {"footprint":vertices[:4],"base":base,"top":vertices[-1][2]}
def cameras(scene,coll):
    for name,p,q,l in (
         ("C01_近树和分干",(54.8,425.5,10.73),(59.6,430.7,12.26),27),
         ("C02_草根与板根",(56.63,428.81,9.37),(58.96,429.39,9.19),35),
         ("C03_圆厅台阶贴地",(55.83,457.68,6.94),(51.88,462.78,6.78),42),
         ("C04_林荫路向南",(61.07,466.67,7.84),(56.34,436.1,9.21),32),
         ("C05_广阶向林荫",(43.25,433.52,10.47),(61.42,436.74,10.92),35),
         ("C06_近树的树冠",(54.25,429.33,10.33),(59.,431.07,16.8),26),
         ("C07_从西廊走向北端",(62.24,473.09,7.96),(65.63,494.19,7.92),38),
         ("C08_双灯与树林",(54.32,434.66,9.58),(65.21,443.89,11.25),28)):
        data=bpy.data.cameras.new(name);obj=bpy.data.objects.new(name,data);coll.objects.link(obj)
        data.clip_start=.043;data.clip_end=810;data.lens=l
        obj.location=p;obj.rotation_euler=(Vector(q)-Vector(p)).to_track_quat("-Z","Y").to_euler()
        obj["component_id"]="R161/VIEWS/"+name.split("_")[0];obj["source_record_id"]="R16.1 review camera"
def apply(scene):
    delta=np.load(S/"东廊地表与各板顶高差.npz");log={}
    for obj in scene.objects:
        cid=key(obj)
        if obj.type!="MESH" or obj.hide_render:continue
        if cid in ("site-locally-graded","R16/SITE/NATIVE"):
            p=object_xyz(obj)
            from grade_field161 import profile
            dz=profile(p)-p[:,2]
        elif cid.startswith("R16/WALK/"):
            offset=delta[obj["role"]].ravel();dz=np.r_[offset,offset]
            assert len(dz)==len(obj.data.vertices)
        else:continue
        if abs(dz).max()<.00001:continue
        replace_z(obj,dz)
        log[cid]={"moved":int((abs(dz)>.00001).sum()),"max":abs(dz).max()}
    coll=bpy.data.collections.new("R16.1 · 丰盛堂外梯与观察机位")
    scene.collection.children.link(coll)
    log["stair"]=footing(scene,coll)
    log["seam_faces"]=stitch(scene)
    cameras(scene,coll)
    scene["r161_site_revision"]="R161-FS-C-WEST"
    scene.camera=scene.objects[B12];scene.frame_set(1);bpy.context.view_layer.update()
    return log
def verify(scene):
    # Independently ray-cast the step's underside, the coping and the field around it.
    ground=mesh_tree([o for o in scene.objects if surface_key(o) or key(o).startswith("R16/WALK/")],True)
    plinth=mesh_tree([next(o for o in scene.objects if key(o)=="R161/RETURN/FS-C")])
    a,b,Q,h=step_frame(scene)
    gaps=[];bury=[];contacts=[]
    for x in np.linspace(a[0]+.026,b[0]-.026,42):
        for y in np.linspace(a[1]+.026,b[1]-.026,23):
            xy=np.array([x,y])@Q.T
            z,_=hit(ground,xy)
            head,_=hit(plinth,xy)
            p,_,_,_=plinth[0].ray_cast((*xy,2.),(0.,0.,1.),9.)
            assert p and z and head,(xy,p,z,head)
            gaps.append(h-z);bury.append(z-p.z);contacts.append(head-h)
    mat=scene.objects[B12].matrix_world
    probes=[]
    for x,y in [(387,504),(396,504),(395,505),(380,505)]:
        direction=mat.to_quaternion()@Vector(((x-632.)*36/1264,(395.-y)*36/1264,-33.)).normalized()
        p=plinth[0].ray_cast(mat.translation,direction,100.)[0]
        probes.append([x,y,list(p) if p else None])
    return {"grid":len(gaps),"lowest_stair_underside":h,"original_bottom_above_adjusted_ground_m":[min(gaps),max(gaps)],
            "bottom_below_ground_min":min(bury),"lip_contact_min":min(contacts),"original_frame_hits":probes,
            "passed":bool(min(contacts)>=0 and min(bury)>=0 and all(q[2] for q in probes[:2]))}
def audit(scene):
    data={"buildings":architecture(scene),"joint":sector_seam(scene),"surfaces":road_readback(scene),"pairs":perimeter(scene),
          "east":seal16.review(scene),"toe":verify(scene)}
    bad=[]
    for ident,r in data["buildings"]["summary"].items():
        if any(r[k] for k in ("unresolved_supports","contacts_without_support","interior_intersections","route_collisions","missing_fixtures")) or r["control_delta_m"]>.01:bad.append([ident,r])
    for ident,r in data["buildings"]["independent_modules"].items():
        if not r["passed"]:bad.append(ident)
    for k in ("east","pairs","toe"):
        if not data[k]["passed"]:bad.append(k)
    if data["joint"]["miss_or_difference"]:bad.append("north")
    for r in data["surfaces"]["routes"]:
        if r["support_failures"] or r["max_segment_delta_m"]>.186:bad.append(r["name"])
    for k,r in data["surfaces"]["new_stone"].items():
        if r["nonmanifold_edges"] or r["support_exceptions"]:bad.append([k,len(r["support_exceptions"])])
    data["faults"]=bad;data["passed"]=not bad
    return data
if __name__=="__main__":
    if "--read" in sys.argv:
        bpy.ops.wm.open_mainfile(filepath=str(W),load_ui=False,use_scripts=False)
        r=audit(bpy.context.scene);r["sha256"]=digest(W)
        write(OUT/"白模接地重开.json",r)
        print("R161 white",r["faults"],r["toe"],flush=True)
        assert r["passed"]
    else:
        assert digest(TARGET)==read(REVIEW/"接缝复查白模预审.json")["scene_sha256"]
        bpy.ops.wm.open_mainfile(filepath=str(TARGET),load_ui=False,use_scripts=False)
        s=bpy.context.scene;report=apply(s);s["edition"]="R16.1-WHITE"
        report["sha256"]=save(s,W);write(OUT/"白模装配.json",report)
