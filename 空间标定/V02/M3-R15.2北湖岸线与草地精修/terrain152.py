"""Install the display shoreline and provide exact saved-triangle support for planting."""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from site152 import CHECK, CTX, DATA, DISPLAY_Z, HALL, LAKE, R151, ROAD, SOURCE, WORK, read

RIM_OLD="R151/LANDSCAPE/SHORE/STONE-EDGE"


def collection(scene,name):
    c=bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


def stamp(o,ident,source=SOURCE):
    o["component_id"]=ident
    o["geometry_revision"]="R15.2-display"
    o["source_record_id"]=source
    o["evidence_state"]="photo_estimated" if "SHORE" in ident else "inferred"


def make_mesh(name,verts,faces,materials,slots=None):
    m=bpy.data.meshes.new(name)
    m.from_pydata(verts.tolist() if isinstance(verts,np.ndarray) else verts,[],faces.tolist() if isinstance(faces,np.ndarray) else faces)
    for mat in materials:
        m.materials.append(mat)
    if slots is not None:
        m.polygons.foreach_set("material_index",np.ascontiguousarray(slots,dtype=np.int32))
    m.update()
    return m


def add_obj(col,identifier,label,verts,faces,materials,slots=None):
    obj=bpy.data.objects.new(label,make_mesh(label,verts,faces,materials,slots))
    col.objects.link(obj)
    stamp(obj,identifier)
    return obj


def replace_terrain(obj,token,base,plan):
    old=obj.data
    source=plan[token+"_source"]
    slots=[q.material for q in obj.material_slots]
    new=make_mesh(old.name+" · 北湖修订",plan[token+"_v"],plan[token+"_f"],slots,base[token+"_mat"][source])
    tri=plan[token+"_v"][plan[token+"_f"]]
    prior=base[token+"_v"][base[token+"_f"][source]]
    plane=np.cross(prior[:,1]-prior[:,0],prior[:,2]-prior[:,0])
    stable=np.abs(plane[:,2])>1.e-10
    denom=np.where(stable,plane[:,2],1.)
    old_z=prior[:,:1,2]-np.sum((tri[:,:,:2]-prior[:,:1,:2])*plane[:,None,:2],axis=2)/denom[:,None]
    edited=stable&(np.max(np.abs(tri[:,:,2]-old_z),axis=1)>.0003)
    for name,values in (("r152_source_triangle",source),("r152_shore_grade_adjusted",edited)):
        extra=new.attributes.new(name,"INT","FACE")
        extra.data.foreach_set("value",values.astype(np.int32))
    gentle=(base[token+"_mat"][source]==(7 if token=="road" else 1)) if token!="hall" else edited
    new.polygons.foreach_set("use_smooth",gentle.astype(bool))
    for attr in old.attributes:
        if attr.domain!="FACE" or attr.name.startswith(".") or attr.name in ("sharp_face","material_index"):
            continue
        key=token+"_"+attr.name
        if key in base:
            layer=new.attributes.new(attr.name,attr.data_type,"FACE")
            dtype=np.float32 if attr.data_type=="FLOAT" else np.int32
            layer.data.foreach_set("value",base[key][source].astype(dtype))
    new["r152_source_mesh"]=old.name
    new["r152_south_display_grading"]="shore apron adjusted in existing ground materials"
    obj.data=new
    obj["r152_source"]=SOURCE
    return len(new.polygons)


def point_array(o):
    v=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get("co",v)
    m=np.asarray(o.matrix_world)
    return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]


def face_array(o):
    o.data.calc_loop_triangles()
    faces=np.empty(3*len(o.data.loop_triangles),np.int32)
    o.data.loop_triangles.foreach_get("vertices",faces)
    return faces.reshape(-1,3)


class SiteSurface:
    def __init__(self,scene):
        lookup=read(R151/"工作/R15真实表面索引.json")["surfaces"].values()
        ground=[]
        labels=[]
        for item in lookup:
            if item["level"] not in (0,None) or item["id"]==LAKE:
                continue
            o=scene.objects[item["name"]]
            xyz=point_array(o)[face_array(o)]
            normal=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
            mask=(np.abs(normal[:,2])>1.e-8 if item["id"] in (CTX,HALL) else normal[:,2]>1.e-8)
            ground.append(xyz[mask])
            labels.extend([item["id"]]*int(mask.sum()))
        self.owners=labels
        q=np.vstack(ground)
        self.bvh=BVHTree.FromPolygons(q.reshape(-1,3).tolist(),np.arange(len(q)*3).reshape(-1,3).tolist(),all_triangles=True)
        self.cache={}
        self.rim=read(DATA/"北湖岸线版本.geojson")["features"][3]["geometry"]["coordinates"][0]

    def sample(self,x,y):
        p,n,i,_=self.bvh.ray_cast((float(x),float(y),50.),(0,0,-1),85.)
        if p is None:
            return None
        return float(p.z),n if n.z>=0 else -n,self.owners[i]


def shoreline(scene,by,plan,water_mat,bed_mat,stone_mats):
    center=plan["rim_center"]
    directions=plan["rim_normal"]
    n=len(center)
    inner=center-.195*directions
    z=DISPLAY_Z
    boundary=[(*p,z) for p in inner]
    # The liquid is closed to give absorption a finite optical path. The depth is inferred.
    bottom=z-1.42
    vertices=boundary+[(*p,bottom) for p in inner]
    water=bpy.data.meshes.new("北湖完整水体 · 岸线控制")
    faces=[tuple(range(n)),tuple(range(n,2*n))[::-1]]
    for i in range(n):
        j=(i+1)%n
        faces.append((j,i,n+i,n+j))
    water.from_pydata(vertices,[],faces)
    water.materials.append(water_mat)
    water.update()
    o=by[LAKE]
    o.data=water
    o.material_slots[0].link="OBJECT"
    o.material_slots[0].material=water_mat
    o["source_geometry_revision"]="way/291549766 + registered long-bank alignment"
    o["r152_water_level_status"]="unmeasured_display"
    o["r152_optical_depth_m"]=1.42
    col=collection(scene,"R15.2 · 北湖驳岸与池底")
    bed=add_obj(col,"R152/LAKE/OPTICAL-BED","北湖 · 水体光学底层",[(*p,bottom-.018) for p in center],
                [tuple(range(n))],[bed_mat])
    bed["status"]="inferred optical backing"
    # Concealed continuous mortar body plus dimensioned separate cap blocks.
    verts=[]
    faces=[]
    slots=[]
    profile=[(-.185,z-.48),(-.185,z+.159),(-.211,z+.178),(-.184,z+.223),(.315,z+.223),(.315,z-.48)]
    for point,norm in zip(center,directions):
        verts.extend([(*list(point+u*norm),h) for u,h in profile])
    k=len(profile)
    for i in range(n):
        j=(i+1)%n
        for a in range(k):
            b=(a+1)%k
            faces.append((i*k+a,i*k+b,j*k+b,j*k+a))
            slots.append(0 if a<3 else 1)
    bank=add_obj(col,"R152/SHORE/MORTAR","北湖 · 滨水石基与湿线",verts,faces,stone_mats[:2],slots)
    verts=[]; faces=[]; slots=[]
    cross=[(-.213,z+.166),(-.218,z+.244),(-.197,z+.280),
           (.270,z+.280),(.312,z+.242),(.312,z+.209)]
    k=len(cross)
    for i in range(n):
        j=(i+1)%n
        # Offset the ends along the tangent to make a sub-centimetre joint.
        start=len(verts)
        t=.003/max(.12,np.linalg.norm(center[j]-center[i]))
        for fraction in (t,1.-t):
            p=center[i]*(1.-fraction)+fraction*center[j]
            norm=directions[i]*(1.-fraction)+fraction*directions[j]
            verts.extend([(*list(p+u*norm),h) for u,h in cross])
        for a in range(k):
            b=(a+1)%k
            faces.append((start+a,start+b,start+k+b,start+k+a));slots.append((i*17+i//5)%len(stone_mats))
        faces.extend([tuple(start+t for t in range(k))[::-1],tuple(start+k+t for t in range(k))])
        slots.extend([1,1])
    coping=add_obj(col,"R152/SHORE/CAP","北湖 · 分块压顶与细石缝",verts,faces,stone_mats,slots)
    coping["block_count"]=n
    old=by[RIM_OLD]
    old.hide_viewport=True
    old.hide_render=True
    return {"water_component_id":LAKE,"stations":n,"stone_faces":len(coping.data.polygons)+len(bank.data.polygons)}
