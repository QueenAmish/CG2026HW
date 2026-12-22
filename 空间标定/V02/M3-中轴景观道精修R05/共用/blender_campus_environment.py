"""Assemble and reopen the full campus environment using the same linked buildings."""

import argparse
from collections import Counter,defaultdict
import gzip
from hashlib import file_digest
import json
from math import cos, pi, sin
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


ROOT=Path(__file__).resolve().parent
MAP=ROOT.parent/"M3-校园地图与环境试制"
MASS=ROOT.parent/"M2-全校园体量"
R03=ROOT.parent/"M3-园东湖岸实景03"/"园东湖东岸_岸边与步道精修03.blend"
MASTER=MAP/"中山大学南校园_校园地图.blend"
BLEND="中山大学南校园_全校园环境.blend"
AUDIT="全校园环境保存版复核.json"
SURFACE="连续地表与道路水体"
PAVING="实景支持的石板与场地细部"
EAST="园东湖东岸 R03 · 精修接入"
PILOT="亲新广场与样段接续"
TREES="全校林荫空间参考"
EAST_TREES="园东湖 R03 · 林荫试配"
DOWN=Vector((0.,0.,-1.))
SITE_CAMERAS={
    "west":("园西湖 · 岸线及场地",(-564.,-428.,67.),(-491.,-362.,13.6),34.),
    "pine":("松园湖 · 岸线接合",(327.2,312.8,53.4),(274.,361.,9.8),36.),
    "square":("亲新广场 · 广场与园东路",(604.,-48.5,32.),(624.6,-10.,16.1),35.),
}


def read(path):
    opening=gzip.open if path.suffix==".gz" else open
    with opening(path,"rt",encoding="utf-8-sig") as stream:
        return json.load(stream)


def write(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,indent=2)+"\n","utf-8")


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream,"sha256").hexdigest()


def attach(parent,name):
    group=bpy.data.collections.new(name)
    parent.children.link(group)
    return group


def mat(row):
    key="全校 · "+row["name"]
    result=bpy.data.materials.get(key)
    if result is None:
        result=bpy.data.materials.new(key)
        if "rgba_linear" in row:
            result.diffuse_color=row["rgba_linear"]
        else:
            raw=[int(row["hex"][i:i+2],16)/255. for i in (1,3,5)]
            result.diffuse_color=tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in raw)+(1.,)
    return result


def compact(points,faces):
    found,indices=np.unique(faces[:,:3].ravel(),return_inverse=True)
    block=np.column_stack([indices.reshape((-1,3)),faces[:,3]])
    return points[found],block


def mesh(parent,name,points,faces,palette,smooth=False):
    old=np.asarray(faces,dtype=np.int32).reshape((-1,4))
    if not len(old):
        raise ValueError(f"空集合网格 {name}")
    poly=bpy.data.meshes.new(name)
    poly.from_pydata(points,[],old[:,:3].tolist())
    material_ids,local=np.unique(old[:,3],return_inverse=True)
    for index in material_ids:
        poly.materials.append(mat(palette[int(index)]))
    poly.polygons.foreach_set("material_index",np.ascontiguousarray(local.astype(np.int32)))
    if smooth:
        poly.polygons.foreach_set("use_smooth",np.ones(len(old),dtype=np.bool_))
    poly.update()
    if poly.validate(verbose=False):
        raise ValueError(f"网格需修复 {name}")
    result=bpy.data.objects.new(name,poly)
    parent.objects.link(result)
    return result


def bounds_from_objects(items):
    points=[item.matrix_world @ Vector(pt) for item in items if item.type=="MESH" for pt in item.bound_box]
    return [min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points)] if points else None


def tile_key(x,y):
    return f"E{x:+03d} N{y:+03d}"


def terrain_classes(palette):
    classes=[]
    for i,row in enumerate(palette):
        name=row["name"]
        if i in (3,4) or name.startswith("人工湖"):
            key=2
        elif i in (1,2) or name.startswith("文献支持"):
            key=1
        elif i==5:
            key=3
        else:
            key=0
        classes.append(key)
    return np.asarray(classes,dtype=np.int32)


def make_terrain(scene,root,info,cfg):
    with np.load(root/"全校园连续地表.npz") as cache:
        points,faces=cache["vertices"],cache["faces"]
    terrain=attach(scene.collection,SURFACE)
    centres=points[faces[:,:3],:2].mean(axis=1)
    ids=np.floor(centres/cfg["tile_size_m"]).astype(np.int32)
    classes=terrain_classes(info["surface_palette"])
    by_kind=("接地与绿地","地面道路与广场","水面参考","运动场")
    groups={}
    for x,y in map(tuple,np.unique(ids,axis=0)):
        key=tile_key(x,y)
        current=attach(terrain,key+" · 连续地表")
        choose=(ids[:,0]==x)&(ids[:,1]==y)
        group_faces=faces[choose]
        for kind in np.unique(classes[group_faces[:,3]]):
            ff=group_faces[classes[group_faces[:,3]]==kind]
            vv,ff=compact(points,ff)
            obj=mesh(current,f"{key} · {by_kind[kind]}",vv.tolist(),ff,info["surface_palette"],kind==0)
            obj["feature_id"]=f"CAMPUS/TERRAIN/{x}/{y}/{kind}"
            obj["environment_role"]="continuous_surface"
            obj["surface_kind"]=int(kind)
            obj["source_ids_json"]=json.dumps(["M3-BASE","V01-OSM","FABDEM"])
        groups[(int(x),int(y))]=current
        p=bounds_from_objects(current.objects)
        if p:
            current["bounds_xy"]=p
    return points,faces,groups


def use_environment(scene,root):
    paver=attach(scene.collection,PAVING)
    east=attach(scene.collection,EAST)
    old=attach(scene.collection,PILOT)
    contents=read(root/"全校园环境构件.json.gz")
    counts=Counter()
    for row in contents:
        role=row["role"]
        target=paver if role in {"granite_slabs","sport_line"} else old if role.startswith("legacy_pilot") else east
        obj=mesh(target,row["name"],row["vertices"],row["faces"],row["materials"],
                 role in {"local_grade","seam_terrain"})
        obj["feature_id"]=row["id"]
        obj["environment_role"]=role
        obj["source_ids_json"]=row.get("source_ids_json") or json.dumps(row["sources"],ensure_ascii=False)
        obj["display_state"]=row.get("display_state") or "site_display"
        counts[role]+=1
    for collection in (paver,east,old):
        ext=bounds_from_objects(collection.objects)
        if ext:
            collection["bounds_xy"]=ext
    return counts


def cast_array(vertices,faces):
    vv,ff=compact(vertices,faces)
    return BVHTree.FromPolygons(vv.tolist(),ff[:,:3].tolist(),all_triangles=True)


class TerrainSampler:
    def __init__(self,points,faces,cell):
        self.p,self.f,self.cell=points,faces,cell
        xy=points[faces[:,:3],:2]
        self.low,self.high=xy.min(axis=1),xy.max(axis=1)
        self.cache={}

    def tree(self,key):
        if key not in self.cache:
            x,y=np.asarray(key,dtype=float)*self.cell
            pad=5.
            ix=(self.high[:,0]>=x-pad)&(self.low[:,0]<=x+self.cell+pad)&(self.high[:,1]>=y-pad)&(self.low[:,1]<=y+self.cell+pad)
            use=self.f[ix]
            self.cache[key]=(cast_array(self.p,use),use[:,3])
        return self.cache[key]

    def sample(self,xy):
        x,y=xy
        key=int(np.floor(x/self.cell)),int(np.floor(y/self.cell))
        m,materials=self.tree(key)
        point,_,i,_=m.ray_cast(Vector((x,y,92.)),DOWN,100.)
        return (float(point.z),int(materials[i])) if point is not None else (None,None)


def soft_crown(x,y,z,height,radius,style,points,faces):
    """Small editable landscape proxy grouped by surveyed raster coverage, with irregular crown rings."""
    start=len(points)
    size_z=height*(.32+.019*(style%3))
    cz=z+height-size_z*.94
    phase=.54+style*1.16+(103*x+37*y)%3.5
    lean=.12*radius
    n=10
    for i in range(1,7):
        theta=i*pi/7.
        for j in range(n):
            angle=j*2*pi/n
            noise=1.+.10*sin(3.0*angle+phase+theta)+.09*cos(5.*angle-theta*1.4-phase)
            r=radius*sin(theta)*noise
            points.append((x+r*cos(angle)+lean*cos(phase),y+r*sin(angle)+lean*sin(phase),
                           cz+size_z*cos(theta)*(.94+.07*sin(phase+angle))))
    top=len(points); points.append((x+lean*cos(phase),y+lean*sin(phase),cz+size_z*.96))
    bottom=len(points); points.append((x,y,cz-size_z*.87))
    for i in range(5):
        a,b=start+i*n,start+(i+1)*n
        for j in range(n):
            k=(j+1)%n
            faces.extend([(a+j,b+j,b+k,style%4),(a+j,b+k,a+k,style%4)])
    for j in range(n):
        k=(j+1)%n
        faces.extend([(top,start+j,start+k,style%4),(bottom,start+5*n+k,start+5*n+j,style%4)])
    base=len(points)
    r=max(.075,radius*.069)
    for q,rr in ((z-.035,r*1.19),(cz-size_z*.42,r*.57)):
        points.extend((x+rr*cos(i*pi/3.),y+rr*sin(i*pi/3.),q) for i in range(6))
    for i in range(6):
        j=(i+1)%6
        faces.extend([(base+i,base+j,base+6+j,4),(base+i,base+6+j,base+6+i,4)])


def install_canopy(scene,cfg,info,samples):
    canopy=attach(scene.collection,TREES)
    blocks=defaultdict(lambda:([],[]))
    file=read(MASS/"植被分布与来源.json")
    x0,y0,x1,y1=cfg["eastbank_window"]
    palette=[{"name":name,"hex":color} for name,color in [
        ("背景冠层甲","#889773"),("背景冠层乙","#829273"),("背景冠层丙","#879879"),
        ("背景冠层丁","#7c8f71"),("背景树干","#8b8574")]]
    allowed={0,6}
    for i,m in enumerate(info["surface_palette"]):
        if any(v in m["name"].lower() for v in ("lawn","grass","soil","ground","绿地")):
            allowed.add(i)
    in_use=[]
    for row in file["trees"]:
        x,y,_=row["xyz"]
        if x0-3.<=x<=x1+3. and y0-3.<=y<=y1+3.:
            continue
        z,mid=samples.sample((x,y))
        if z is None or mid not in allowed:
            continue
        tx=int(np.floor(x/cfg["tile_size_m"]))
        ty=int(np.floor(y/cfg["tile_size_m"]))
        pts,faces=blocks[(tx,ty)]
        soft_crown(x,y,z,row["proxy_height_m"],row["proxy_radius_m"],row["style"],pts,faces)
        in_use.append({"id":row["id"],"xyz":[x,y,z],"status":row["source_role"]})
    for (tx,ty),(pts,faces) in blocks.items():
        group=attach(canopy,tile_key(tx,ty)+" · 林荫参考")
        name=tile_key(tx,ty)+" · 树冠范围显示"
        obj=mesh(group,name,pts,faces,palette,True)
        obj["feature_id"]=f"CAMPUS/CANOPY/{tx}/{ty}"
        obj["environment_role"]="canopy_context_inferred_points"
        obj["source_ids_json"]=json.dumps(["META-WRI","WORLDCOVER","V01-OSM"])
        group["bounds_xy"]=bounds_from_objects(group.objects)
    canopy.hide_viewport=canopy.hide_render=not cfg["canopy_reference_layer_default"]
    with bpy.data.libraries.load(str(R03),link=False) as (src,dst):
        dst.collections=["林荫范围试配 · 遥感参照"]
    sharp=dst.collections[0]
    sharp.name=EAST_TREES
    scene.collection.children.link(sharp)
    sharp.hide_viewport=sharp.hide_render=not cfg["close_eastbank_canopy_default"]
    return {"imported_context_trunks":len(in_use),"context_source_count":len(file["trees"]),
            "imported_eastbank_canopy_meshes":len(sharp.objects),"points":in_use}


def camera_group(scene,info,sample):
    group=attach(scene.collection,"全校 · 环境复核机位")
    def add(name,xyz,target=None,lens=39.,matrix=None):
        d=bpy.data.cameras.new(name)
        d.lens=lens
        d.clip_start=.075
        d.clip_end=4800.
        ob=bpy.data.objects.new(name,d)
        group.objects.link(ob)
        if matrix:
            ob.matrix_world=Matrix(matrix)
        else:
            ob.location=Vector(xyz)
            ob.rotation_euler=(Vector(target)-ob.location).to_track_quat("-Z","Y").to_euler()
        return ob

    def walker(name,here,dest,lens=32.,view_delta=1.65,target_delta=1.34):
        z,_=sample.sample(here)
        zz,_=sample.sample(dest)
        if z is None or zz is None:
            raise ValueError(f"机位落在地表之外 {name}")
        return add(name,(*here,z+view_delta),(*dest,zz+target_delta),lens)

    names={}
    for name,data in info["camera_anchors"].items():
        obj=add("全校同位 · "+name,None,lens=data["lens"],matrix=data["world"])
        obj.data.sensor_width=data["sensor_width"]
        names[name]=obj.name
    names["south"]=walker("逸仙路南段 · 8.5 m 铺装",(-52.82,-530.2),(-35.5,-454.0),29.).name
    names["north"]=walker("逸仙路北段 · 东侧景观道",(124.37,247.0),(145.12,356.4),34.).name
    for key,(name,position,target,lens) in SITE_CAMERAS.items():
        names[key]=add(name,position,target,lens).name
    prior=next((o for o in scene.objects if o.type=="CAMERA" and "全校三维" in o.name),None)
    scene.camera=prior or bpy.data.objects[names["R02 · 步道与岸弯正向"]]
    return names


def build(root):
    cfg=read(root/"环境配置.json")
    info=read(root/"全校园空间要素.json")
    if sha(MASTER)!=info["map_sha256"] or sha(R03)!=info["r03_input_sha256"]:
        raise ValueError("全校母版或 R03 来源指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(MASTER),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.name=cfg["name"]
    scene["stage"]="M3 全校园环境集成"
    scene["map_coordinate_contract"]="V01 EPSG:32649 / EGM2008 project display / 1m"
    scene["campus_environment_mode"]="project_wide_display_with_photo_guided_areas"
    scene["base_map_sha256"]=info["map_sha256"]
    scene["eastbank_r03_sha256"]=info["r03_input_sha256"]
    for key in ("连续地表 · 校道水面广场与局部接地","B3A-01 · 园东环境试制",
                "Terrain_Display","Vegetation_Procedural_Proxies"):
        col=bpy.data.collections.get(key)
        if col:
            col.hide_render=col.hide_viewport=True
    for lib in bpy.data.libraries:
        name=Path(bpy.path.abspath(lib.filepath)).name
        if not (root/"建筑库"/name).is_file():
            raise ValueError(f"分发库文件不存在 {name}")
        lib.filepath="//建筑库/"+name
    points,faces,groups=make_terrain(scene,root,info,cfg)
    counts=use_environment(scene,root)
    sampler=TerrainSampler(points,faces,cfg["tile_size_m"])
    plants=install_canopy(scene,cfg,info,sampler)
    names=camera_group(scene,info,sampler)
    write(root/"全校园机位.json",names)
    write(root/"林荫分布回读输入.json",plants)
    spatial={
        "terrain_tiles":{col.name:list(col["bounds_xy"]) for col in groups.values()},
        "canopy_tiles":{col.name:list(col["bounds_xy"]) for col in bpy.data.collections[TREES].children},
        "environment_objects":{o.name:bounds_from_objects([o])
                               for group_name in (EAST,PAVING,PILOT) for o in bpy.data.collections[group_name].objects},
    }
    write(root/"场景几何装配.json",{"role_counts":dict(counts),"ground_tiles":len(groups),
          "canvas_vertices":int(len(points)),"canvas_faces":int(len(faces)),"render_spatial_index":spatial})
    scene.render.engine="BLENDER_WORKBENCH"
    scene.display.render_aa="8"
    scene.display.shading.color_type="MATERIAL"
    scene.display.shading.studio_light="outdoor.sl"
    scene.display.shading.show_shadows=False
    scene.render.filepath="//"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=="VIEW_3D":
                view=area.spaces.active
                view.clip_start,view.clip_end=.075,3700.
                view.shading.color_type="MATERIAL"
                view.overlay.show_extras=False
                view.region_3d.view_perspective="CAMERA"
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/BLEND),compress=True,relative_remap=False)
    print("CAMPUS_BUILD",len(groups),len(faces),sum(counts.values()),plants["imported_context_trunks"],flush=True)


def object_bvh(items, bounds):
    points,faces=[],[]
    offset=0
    x0,y0,x1,y1=bounds
    for obj in sorted(items,key=lambda o:o.name):
        if obj.type!="MESH":
            continue
        model=obj.data
        vv=np.empty(len(model.vertices)*3,dtype=np.float32)
        ff=np.empty(len(model.loops),dtype=np.int32)
        model.vertices.foreach_get("co",vv)
        model.loops.foreach_get("vertex_index",ff)
        ff=ff.reshape((-1,3))
        vv=vv.reshape((-1,3))
        matrix=np.asarray(obj.matrix_world)
        vv=vv @ matrix[:3,:3].T + matrix[:3,3]
        xy=vv[ff,:2]
        low,high=xy.min(axis=1),xy.max(axis=1)
        in_range=(high[:,0]>=x0)&(low[:,0]<=x1)&(high[:,1]>=y0)&(low[:,1]<=y1)
        selected=ff[in_range]
        if not len(selected):
            continue
        ids,index=np.unique(selected.ravel(),return_inverse=True)
        points.extend(vv[ids].tolist())
        faces.extend((index.reshape((-1,3))+offset).tolist())
        offset+=len(ids)
    return BVHTree.FromPolygons(points,faces,all_triangles=True)


def verify(root):
    path=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    scene=bpy.context.scene
    manifest=read(root/"建筑装配清单.json")
    info=read(root/"全校园空间要素.json")
    cfg=read(root/"环境配置.json")
    if scene.get("eastbank_r03_sha256")!=info["r03_input_sha256"] or scene.unit_settings.scale_length!=1.:
        raise ValueError("世界坐标或园东湖输入不同")
    details={r["part_id"] for r in manifest["detailed"]}
    expected=set(manifest["massing_only_ids"])
    actual={o.get("part_id") for o in bpy.data.collections["Building_Massing"].objects}
    active=bpy.data.collections["现有白模 · 高精度外观"]
    columns={col.get("part_id"):col for col in active.children_recursive if col.get("integration_scope")=="exterior"}
    if actual!=expected or actual.intersection(details) or set(columns)!=details:
        raise ValueError("全校建筑身份缺失或重复")
    deltas=[]
    inactive_anchors=0
    for part,col in columns.items():
        asset=read(root/"装配记录"/f"{part[-6:]}.json")
        index={o.get("component_id"):o for o in col.all_objects if o.type=="MESH"}
        if len(index)!=asset["exterior_mesh_objects"]:
            raise ValueError(f"详细库构件数量不同 {part}")
        bounds=[obj.matrix_world @ Vector(corner) for obj in index.values() if not obj.get("room_id")
                for corner in obj.bound_box]
        for i in range(3):
            deltas.extend((abs(min(v[i] for v in bounds)-asset["bounds_xyz"][0][i]),
                           abs(max(v[i] for v in bounds)-asset["bounds_xyz"][1][i])))
        for p in asset["anchors"]:
            obj=index.get(p["component_id"])
            # The archived manifest also has anchors for interiors that are loaded on demand.
            if obj is None:
                inactive_anchors+=1
                continue
            actual_vertex=obj.matrix_world @ obj.data.vertices[p["vertex_index"]].co
            deltas.append((actual_vertex-Vector(p["world_xyz"])).length)
    if max(deltas)>.01:
        raise ValueError(f"建筑世界控制点变化 {max(deltas)}")
    libs=[]
    for lib in bpy.data.libraries:
        p=Path(bpy.path.abspath(lib.filepath)).resolve()
        if not p.is_relative_to(root.resolve()) or not p.is_file():
            raise ValueError(f"链接指向全校包外 {lib.filepath}")
        libs.append(p.name)
    if len(libs)!=len(details):
        raise ValueError("相对链接数量与可见白模不同")

    terrain=bpy.data.collections[SURFACE]
    r03=bpy.data.collections[EAST]
    paved=bpy.data.collections[PAVING]
    if terrain.hide_render or r03.hide_render or paved.hide_render:
        raise ValueError("默认环境图层异常")
    tiles=list(terrain.children)
    objects={o.get("feature_id"):o for o in r03.objects}
    if len(objects)!=len(r03.objects) or len(r03.objects)!=info["r03_saved_environment_objects"]:
        raise ValueError("R03 接入对象有缺失或重复")
    cache={}
    # Read control values from the actual saved scene, with the other distant tiles outside the ray tree.
    for role in ("r03_stone","water_surface","road_support","stone_surface","site_join"):
        cache[role]=[]
    r03_floor=list(r03.objects)
    paved_floor=list(paved.objects)
    obj_limits={}
    for o in [*r03_floor,*paved_floor]:
        obj_limits[o.name]=bounds_from_objects((o,))

    key_of=lambda row:(int(np.floor(row["xyz"][0]/cfg["tile_size_m"])),
                       int(np.floor(row["xyz"][1]/cfg["tile_size_m"])))
    last=None
    submillimetre_retries=0
    for record in sorted(info["controls"],key=key_of):
        key=record["kind"]
        x,y,z=record["xyz"]
        tx,ty=key_of(record)
        # Geographic tiles are only ownership buckets. Adjacent triangles at the boundary remain available.
        k=(tx,ty)
        if k!=last:
            a,b=tx*cfg["tile_size_m"],ty*cfg["tile_size_m"]
            c,d=a+cfg["tile_size_m"],b+cfg["tile_size_m"]
            outline=(a-5.,b-5.,c+5.,d+5.)
            env=[o for col in tiles if overlap(col.get("bounds_xy"),outline) for o in col.objects]
            add=r03_floor+paved_floor
            env.extend(o for o in add if overlap(obj_limits[o.name],outline))
            contact_tree=object_bvh(env,outline)
            last=k
        start=Vector((x,y,z+3.))
        hit=contact_tree.ray_cast(start,DOWN,8.)[0]
        if hit is None:
            # Quantized TIN overlaps can leave micrometre gaps at a cut-line. Keep the same Z tolerance.
            distance=.00018
            for dx,dy in ((distance,0.),(-distance,0.),(0.,distance),(0.,-distance)):
                sample=contact_tree.ray_cast(start+Vector((dx,dy,0.)),DOWN,8.)[0]
                if sample is not None:
                    hit=sample
                    submillimetre_retries+=1
                    break
        if hit is None:
            raise ValueError(f"保存版环境控制点没有可见地表 {key} {record['name']} {x:.3f},{y:.3f}")
        err=abs(hit.z-z)
        cache[key].append(err)
        if err>(.026 if key=="stone_surface" else .016):
            raise ValueError(f"保存版环境控制点偏差 {key} {record['name']} {err:.4f} m")
    result={"passed":True,"blend_sha256":sha(path),"relative_libraries":len(libs),
            "detailed_parts":len(details),"massing_only_parts":len(expected),
            "building_point_checks":len(deltas),"interior_anchors_in_on_demand_libraries":inactive_anchors,
            "max_building_xy_and_height_delta_m":max(deltas),
            "terrain_tiles":len(tiles),"terrain_faces":sum(len(o.data.polygons) for o in terrain.all_objects),
            "r03_environment_objects":len(r03.objects),"road_inventory":len(info["roads"]),
            "water_inventory":len(info["water"]),"open_area_inventory":len(info["open_spaces"]),
            "submillimetre_seam_retries":submillimetre_retries,"maximum_xy_retry_m":.00018 if submillimetre_retries else 0.,
            "checks":{kind:{"count":len(rows),"max_abs_delta_m":max(rows,default=0.)}
                      for kind,rows in cache.items()}}
    write(root/AUDIT,result)
    print(json.dumps(result,ensure_ascii=False),flush=True)


def overlap(a,b):
    return a is not None and a[2]>=b[0] and a[0]<=b[2] and a[3]>=b[1] and a[1]<=b[3]


def align_cameras(root):
    path=root/BLEND
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    mapping=read(root/"全校园机位.json")
    changed=False
    for key,(_,position,target,lens) in SITE_CAMERAS.items():
        ob=scene.objects[mapping[key]]
        pos=Vector(position)
        if (ob.location-pos).length>1e-5 or abs(ob.data.lens-lens)>1e-5:
            ob.location=pos
            ob.rotation_euler=(Vector(target)-pos).to_track_quat("-Z","Y").to_euler()
            ob.data.lens=lens
            changed=True
    if scene.display.shading.show_shadows:
        scene.display.shading.show_shadows=False
        changed=True
    if changed:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    print("REVIEW_CAMERAS",changed,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("build","verify","align-cameras"))
    parser.add_argument("--root",type=Path,default=ROOT)
    a=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    {"build":build,"verify":verify,"align-cameras":align_cameras}[a.action](a.root.resolve())
