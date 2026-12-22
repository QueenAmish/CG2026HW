"""Reclassify the few photographed road corners within the existing surface plane."""

import math

import bpy
import numpy as np


TOL=1.e-8


def cross(a,b):
    return a[0]*b[1]-a[1]*b[0]


def area(p):
    if len(p)<3:
        return 0.
    local=[a[:2]-p[0][:2] for a in p]
    return abs(sum(cross(a,b) for a,b in zip(local,[*local[1:],local[0]],strict=True)))/2.


def clean(poly):
    arr=[]
    for q in poly:
        if not arr or np.linalg.norm(q[:2]-arr[-1][:2])>TOL:
            arr.append(q)
    if len(arr)>1 and np.linalg.norm(arr[0][:2]-arr[-1][:2])<=TOL:
        arr.pop()
    return arr if area(arr)>1.e-7 else []


def halfplane(poly,a,b):
    edge=b-a
    protected=[];exterior=[]
    signed=[cross(edge,q[:2]-a) for q in poly]
    for j,q in enumerate(poly):
        n=(j+1)%len(poly);r=poly[n];d,e=signed[j],signed[n]
        if d>=-TOL:
            protected.append(q)
        if d<=TOL:
            exterior.append(q)
        if (d>TOL and e<-TOL) or (e>TOL and d<-TOL):
            m=q+(r-q)*d/(d-e)
            protected.append(m);exterior.append(m)
    return clean(protected),clean(exterior)


def partition(poly,cell):
    core=poly
    remain=[]
    for a,b in zip(cell,np.roll(cell,-1,axis=0),strict=True):
        if not core:
            break
        core,outer=halfplane(core,a,b)
        if outer:
            remain.append(outer)
    return core,remain


def restore(obj,xyz,faces,code,plan,soil,road,asphalt):
    mesh=obj.data
    if len(mesh.polygons)!=len(faces):
        raise ValueError("局部路面复核需要三角面支承。")
    mats=list(mesh.materials)
    if asphalt not in mats:
        mats.append(asphalt)
    paved=next(i for i,m in enumerate(mats) if m.name=="松园 · 松涛园广场大板")
    asphalts=mats.index(asphalt)
    source_mats=np.empty(len(faces),dtype=np.int32);mesh.polygons.foreach_get("material_index",source_mats)
    smoothing=np.empty(len(faces),dtype=bool);mesh.polygons.foreach_get("use_smooth",smoothing)
    code1=code.tolist();code2=[];slots1=source_mats.tolist();slots2=[];record1=faces.tolist();record2=[]
    refs1=list(range(len(faces)));refs2=[]
    original=xyz.tolist();lookup={tuple(np.asarray(p,dtype=np.float32)):i for i,p in enumerate(xyz)}
    point_sets=xyz[faces];high=point_sets[:,:,:2].max(axis=1);low=point_sets[:,:,:2].min(axis=1)
    prepared=[]
    affected=np.zeros(len(faces),dtype=bool)
    for row in plan:
        asphalt_mask=row["style"]=="asphalt"
        category=2 if asphalt_mask else 14
        replaced=asphalts if asphalt_mask else paved
        eligible=soil|road if asphalt_mask else soil
        cells=np.asarray(row["mask_triangles"])
        bounds=np.asarray([cells.reshape(-1,2).min(0),cells.reshape(-1,2).max(0)])
        valid=np.all((low<=bounds[1]+TOL)&(high>=bounds[0]-TOL),axis=1)&np.isin(code,list(eligible))
        stats={"polygon_id":row["id"],"restored_paved_projected_area_m2":0.,
               "existing_hard_area_refinished_m2":0.,"source_faces_examined_and_split":0}
        prepared.append((valid,cells,category,replaced,stats))
        affected|=valid

    for fi in np.flatnonzero(affected):
        unassigned=[list(point_sets[fi])]
        recorded=[]
        altered=False
        for valid,cells,category,replaced,stats in prepared:
            if not valid[fi] or not unassigned:
                continue
            candidates=unassigned
            routed=[]
            for cell in cells:
                remain=[]
                for p in candidates:
                    core,outer=partition(p,cell)
                    if core:
                        routed.append(core);remain.extend(outer)
                    else:
                        remain.append(p)
                candidates=remain
            measured=sum(map(area,routed))
            if measured<.0002:
                continue
            corrected=code[fi] in soil
            key="restored_paved_projected_area_m2" if corrected else "existing_hard_area_refinished_m2"
            stats[key]+=measured
            stats["source_faces_examined_and_split"]+=1
            for p in routed:
                recorded.append((p,category if corrected else code[fi],replaced))
            unassigned=candidates
            altered=True
        if not altered:
            continue
        recorded.extend((p,code[fi],source_mats[fi]) for p in unassigned)
        stage=[];unique=set()
        for poly,c,m in recorded:
            vertices=[]
            for p in poly:
                key=tuple(np.asarray(p,dtype=np.float32))
                if key not in lookup:
                    lookup[key]=len(original);original.append(list(key))
                vertices.append(lookup[key])
            for n in range(1,len(vertices)-1):
                subset=(vertices[0],vertices[n],vertices[n+1])
                identity=tuple(sorted(subset))
                shaped=[np.asarray(original[j]) for j in subset]
                if len(set(subset))==3 and identity not in unique and area(shaped)>1.e-7:
                    unique.add(identity);stage.append((subset,int(c),int(m)))
        if not stage:
            raise ValueError("局部道路裁分没有有效子面。")
        record1[fi],code1[fi],slots1[fi]=stage[0]
        for tri,c,m in stage[1:]:
            record2.append(tri);code2.append(c);slots2.append(m);refs2.append(fi)
    marks=[stats for _,_,_,_,stats in prepared if stats["source_faces_examined_and_split"]]
    if not marks:
        return []
    fresh=bpy.data.meshes.new(mesh.name+" · 同高接点")
    fresh.from_pydata(original,[],[*record1,*record2]);fresh.update()
    if fresh.validate(verbose=False):
        raise ValueError("局部铺装接点三角面异常。")
    for m in mats:
        fresh.materials.append(m)
    parent=np.asarray([*refs1,*refs2],dtype=np.int32)
    fresh.polygons.foreach_set("material_index",np.asarray([*slots1,*slots2],dtype=np.int32))
    fresh.polygons.foreach_set("use_smooth",np.ascontiguousarray(smoothing[parent]))
    for legacy in mesh.attributes:
        if legacy.domain!="FACE" or legacy.name in {"source_surface_code","material_index","sharp_face"} or legacy.name.startswith("."):
            continue
        datatype={"INT":np.int32,"BOOLEAN":bool,"FLOAT":np.float32}.get(legacy.data_type)
        if datatype is None:
            continue
        data=np.empty(len(faces),dtype=datatype);legacy.data.foreach_get("value",data)
        fresh.attributes.new(legacy.name,legacy.data_type,"FACE").data.foreach_set("value",np.ascontiguousarray(data[parent]))
    fresh.attributes.new("source_surface_code","INT","FACE").data.foreach_set("value",np.asarray([*code1,*code2],dtype=np.int32))
    theta=math.radians(-9.82671);c,s=math.cos(theta),math.sin(theta)
    uv=(np.asarray(original)[:,:2]-[258.,347.])@np.asarray(((c,-s),(s,c)))
    loops=np.empty(len(fresh.loops),dtype=np.int32);fresh.loops.foreach_get("vertex_index",loops)
    fresh.uv_layers.new(name="R10 场地米制",do_init=False).uv.foreach_set("vector",np.ascontiguousarray(uv[loops].ravel(),dtype=np.float32))
    fresh.update();obj.data=fresh
    return marks
