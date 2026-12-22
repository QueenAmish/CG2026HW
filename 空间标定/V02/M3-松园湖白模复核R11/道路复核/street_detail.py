"""Attach V01 photo-estimated road details to the final visible R11 support surfaces."""

import json
import math
from hashlib import file_digest
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from trim_surface import restore as finish_grass_contacts

REVISION="R11-STREET-DETAIL-01"
PRIMARY="R11/SITE/GROUND/359-BASEMENT-CLIP"
FALLBACK="R10/SITE/GROUND"
NORTH="R11/PLAZA/R09-GYM369-NORTH-GROUND"
FRINGE="R11/STREET/AUTHENTIC-R09-"
WHITE="R11 · 场地划线旧白漆"
STONE="R11 · 南弧浅灰花岗岩缘石"
ASPHALT="R11 · 新体育馆夹道细粒沥青"
ROAD_CODES={1,2,7,8,9,14,15,47,72,100,119,123,201,202,203,204,211,212,213,214,215,216}
SOFT_CODES={0,5,10,13,19,31,42,46,52,71,99,120,130,142}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def xyz(obj):
    data=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",data)
    transform=np.asarray(obj.matrix_world)
    return data.reshape(-1,3).astype(np.float64)@transform[:3,:3].T+transform[:3,3]


def triangles(obj):
    obj.data.calc_loop_triangles()
    data=np.empty(3*len(obj.data.loop_triangles),dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices",data)
    return data.reshape(-1,3)


def tree(v,f):
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


class Supports:
    def __init__(self,scene):
        self.layers=[]
        lookup={o.get("component_id"):o for o in scene.objects if o.type=="MESH"}
        self.main=lookup.get(PRIMARY) or lookup.get(FALLBACK)
        if self.main is None:
            raise ValueError("缺最终可见场地网格。")
        for o in (self.main,lookup.get(NORTH),lookup.get(FRINGE+"WEST"),lookup.get(FRINGE+"EAST")):
            if o is not None:
                self.add(o)

    def add(self,o):
        p,f=xyz(o),triangles(o)
        attr=o.data.attributes.get("source_surface_code")
        if attr is None or len(attr.data)!=len(f):
            raise ValueError("道路面须保留连续三角面编码。")
        code=np.asarray([z.value for z in attr.data],dtype=np.int32)
        self.layers.append((o["component_id"],tree(p,f),code))

    def at(self,x,y,prefer=None):
        for identity,t,c in self.layers:
            if prefer is not None and identity!=prefer:
                continue
            p,n,i,_=t.ray_cast((x,y,67.),(0.,0.,-1.),100.)
            if p is not None:
                return float(p.z),int(c[i]),identity
        return None


def project(mesh,world):
    turn=math.radians(-9.82671);c,s=math.cos(turn),math.sin(turn)
    uv=(world[:,:2]-[258.,347.])@np.asarray([[c,-s],[s,c]])
    indices=np.empty(len(mesh.loops),dtype=np.int32)
    mesh.loops.foreach_get("vertex_index",indices)
    layers=mesh.uv_layers.new(name="R10 场地米制",do_init=False)
    layers.uv.foreach_set("vector",np.ascontiguousarray(uv[indices].ravel(),dtype=np.float32))


def append_fringe(scene,parent,surface,table):
    data=table["retained_context"]
    source=HERE/data["file"]
    if digest(source)!=data["sha256"]:
        raise ValueError("R09 两夹道承托指纹不符。")
    materials=list(surface.main.data.materials)
    mat={a.name:i for i,a in enumerate(materials)}
    p=mat["松园 · 松涛园广场大板"];w=mat["松园 · 园路小料石"]; r=mat["松园 · 回转道灰石"];s=mat["松园 · 湖畔草坡"]
    palette={1:w,2:r,7:p,8:p,9:r,14:p,15:p}
    report=[]
    with np.load(source) as doc:
        for side in ("west","east"):
            code=FRINGE+side.upper()
            if any(o.get("component_id")==code for o in scene.objects):
                continue
            v,f=doc[side+"_vertices"],doc[side+"_faces"]
            filters=np.ones(len(f),dtype=bool)
            # Older local staging poses omit this narrow road strip; a future host extension may already cover part of it.
            centers=v[f[:,:3],:2].mean(1)
            for i,(x,y) in enumerate(centers):
                if surface.at(x,y) is not None:
                    filters[i]=False
            f=f[filters]
            if not len(f):
                continue
            mesh=bpy.data.meshes.new("夹道接回 R09 · "+side)
            mesh.from_pydata(v.tolist(),[],f[:,:3].tolist());mesh.update()
            for m in materials:
                mesh.materials.append(m)
            mesh.polygons.foreach_set("material_index",[palette.get(k,s) for k in f[:,3]])
            mesh.polygons.foreach_set("use_smooth",np.ones(len(f),dtype=bool))
            mesh.attributes.new("source_surface_code","INT","FACE").data.foreach_set("value",np.ascontiguousarray(f[:,3]))
            project(mesh,v);mesh.update()
            obj=bpy.data.objects.new(mesh.name,mesh);parent.objects.link(obj)
            obj["component_id"]=code;obj["part_id"]="R11-STREET-DETAIL/369"
            obj["source_r09_sha256"]=data["r09_source_sha256"]
            obj["geometry_revision"]=REVISION
            surface.add(obj)
            report.append({"id":code,"faces":len(f),"remaining_where_existing_surface":int(np.count_nonzero(~filters)),
                           "footprint_bounds_m":data["context_patches"][side]["bounds_xy_m"]})
    return report


def finish(name,low,high,roughness):
    saved=bpy.data.materials.get(name)
    if saved is not None:
        return saved
    m=bpy.data.materials.new(name);m.diffuse_color=(*high,1.);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n.get("Principled BSDF")
    p.inputs["Roughness"].default_value=roughness
    noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=165.0
    coordinate=n.new("ShaderNodeTexCoord")
    l.new(coordinate.outputs["Object"],noise.inputs["Vector"])
    tone=n.new("ShaderNodeValToRGB");tone.color_ramp.elements[0].color=(*low,1.);tone.color_ramp.elements[1].color=(*high,1.)
    l.new(noise.outputs["Fac"],tone.inputs["Fac"]);l.new(tone.outputs["Color"],p.inputs["Base Color"])
    detail=n.new("ShaderNodeBump");detail.inputs["Strength"].default_value=.22;detail.inputs["Distance"].default_value=.0012
    l.new(noise.outputs["Fac"],detail.inputs["Height"]);l.new(detail.outputs[0],p.inputs["Normal"])
    return m


def shell(co,faces,loops,material,parent,key,title,source,status):
    mesh=bpy.data.meshes.new(title);mesh.from_pydata(co,[],faces);mesh.update()
    if mesh.validate(verbose=False):
        raise ValueError(f"道路细节的闭合几何需复验 {title}")
    mesh.materials.append(material)
    refs=np.empty(len(mesh.loops),dtype=np.int32);mesh.loops.foreach_get("edge_index",refs)
    if not np.all(np.bincount(refs,minlength=len(mesh.edges))==2):
        raise ValueError(f"道路细节未闭合 {title}")
    obj=bpy.data.objects.new(title,mesh);parent.objects.link(obj)
    obj["component_id"]=key;obj["part_id"]="R11-STREET-DETAIL/369-359";obj["entity_id"]=key
    obj["geometry_revision"]=REVISION;obj["source_ids"]=" ".join(source);obj["evidence_state"]=status
    obj["street_detail_samples"]=len(loops)
    return obj


def horizontal_piece(surf,a,b,width,code,raise_m=.0040):
    a,b=np.asarray(a),np.asarray(b)
    direction=b-a
    length=np.linalg.norm(direction)
    if length<.095:
        return None
    turn=np.array([-direction[1],direction[0]])/length
    n=max(2,int(math.ceil(length/.185))+1)
    station=n-1
    roof=[]; bottom=[]; fits=[]
    for k,u in enumerate(np.linspace(0.,1.,n)):
        p=a+direction*u
        for q in (p-turn*width/2.,p+turn*width/2.):
            found=surf.at(*q)
            if found is None or found[1] not in code:
                return None
            z=found[0]
            roof.append((*q,z+raise_m));bottom.append((*q,z-.0060))
            fits.append((q.tolist(),z,found[1],found[2]))
    count=len(roof)
    face=[(2*j,2*j+2,2*j+3,2*j+1) for j in range(station)]
    foot=[tuple(v+count for v in reversed(a)) for a in face]
    rim=[(2*j+2,2*j,2*j+count,2*j+2+count) for j in range(station)]
    rim+=[(2*j+1,2*j+3,2*j+3+count,2*j+1+count) for j in range(station)]
    rim.extend([(0,1,1+count,count),(count-1,count-2,2*count-2,2*count-1)])
    return [*roof,*bottom],[*face,*foot,*rim],fits


def mark_group(parent,surf,group,paint):
    out=[];faces=[];fits=[];stripes=[]
    for n,record in enumerate(group["stripes"],1):
        a,b=record["endpoints_xy_m"]
        stage=horizontal_piece(surf,a,b,record["width_m"],ROAD_CODES)
        fit_status="as_digitized"
        if stage is None:
            # Read only the longest independently supported central part; unclear ends do not get extended into the lawn.
            a,b=np.asarray(a),np.asarray(b)
            tests=np.linspace(0,1,41)
            ok=[]
            w=record["width_m"]
            axis=b-a
            nrm=np.array([-axis[1],axis[0]])/np.linalg.norm(axis)
            for t in tests:
                p=a+t*axis
                sides=[surf.at(*(p+s*nrm*w*.51)) for s in (-1,0,1)]
                ok.append(all(d is not None and d[1] in ROAD_CODES for d in sides))
            sets=[np.flatnonzero(ok)]
            candidates=np.split(sets[0],np.flatnonzero(np.diff(sets[0])!=1)+1)
            chosen=max(candidates,key=len,default=[])
            if len(chosen)>=31:
                first,last=tests[chosen[0]]+.008,tests[chosen[-1]]-.008
                stage=horizontal_piece(surf,a+first*axis,a+last*axis,w,ROAD_CODES)
                fit_status="clipped_to_observed_current_carriageway"
        if stage is None:
            stripes.append({**record,"strip":n,"fit_status":"unplaced_due_to_surface"})
            continue
        v,f,probes=stage
        prefix=len(out);out.extend(v);faces.extend(tuple(prefix+i for i in row) for row in f)
        fits.extend(probes)
        stripes.append({**record,"strip":n,"fit_status":fit_status,"fit_bounds_m":np.round([np.min(v,axis=0),np.max(v,axis=0)],5).tolist()})
    if out:
        shell(out,faces,fits,paint,parent,"R11.STREET.MARKS."+group["id"],group["title"],group["evidence"],group["state"])
    return {"id":group["id"],"type":group["type"],"title":group["title"],"stripes":stripes,"saved_support":fits,
            "live_stripes":sum(p["fit_status"]!="unplaced_due_to_surface" for p in stripes),"observed_input_stripes":len(stripes)}


def local_edge(support,x,y):
    found=[]
    for yy in np.linspace(y-.95,y+1.10,51):
        on=support.at(x,yy+.030);off=support.at(x,yy-.030)
        if on and off and on[1] in {14,214} and off[1] in SOFT_CODES:
            lo,hi=yy-.030,yy+.030
            for _ in range(13):
                mid=(lo+hi)/2.
                hit=support.at(x,mid)
                if hit and hit[1] in {14,214}:
                    hi=mid
                else:
                    lo=mid
            found.append((abs(y-hi),hi))
    return min(found)[1] if found else None


def curb_piece(surf,a,b,depth=.165,acceptable=None):
    axis=b-a;length=np.linalg.norm(axis)
    if length<.10:
        return None
    if acceptable is None:
        acceptable=ROAD_CODES
    normal=np.array([-axis[1],axis[0]])/length
    stations=[];support=[]
    bevel=.010
    # Put nearly all of the narrow stone section within the existing paving side of the junction.
    for h,(end_push,inset,raise_m) in enumerate(((.0,0.,-.049),(.0,0.,.042),(.008,bevel,.053))):
        start=a+axis*end_push/length;end=b-axis*end_push/length
        c=(start+normal*(.009+inset),end+normal*(.009+inset),end+normal*(depth-inset),start+normal*(depth-inset))
        profile=[]
        for d in c:
            ground=surf.at(*d)
            if ground is None or ground[1] not in acceptable:
                return None
            x,y=d;z=ground[0]
            profile.append((x,y,z+raise_m));support.append(([x,y],z,ground[1],ground[2]))
        stations.extend(profile)
    face=[(3,2,1,0)]
    for j in (0,1):
        for k in range(4):
            a0,b0=4*j+k,4*j+(k+1)%4
            face.append((a0,b0,b0+4,a0+4))
    face.append((8,9,10,11))
    return stations,face,support


def curb_runs(parent,surf,document,stone):
    positions=[];faces=[];check=[];where=[]
    guide=np.asarray(document["terrace_outer_guesses"])
    for n,(start,end) in enumerate(document["runs_m"],1):
        fitted=[]
        for x in np.linspace(start,end,int(math.ceil((end-start)/.275))+1):
            y=local_edge(surf,x,float(np.interp(x,guide[:,0],guide[:,1])))
            fitted.append(None if y is None else np.asarray((x,y)))
        count=0;length=0.
        for a,b in zip(fitted,fitted[1:]):
            if a is None or b is None or abs(a[1]-b[1])>.44:
                continue
            d=b-a
            value=curb_piece(surf,a+d*.014,b-d*.014)
            if value is None:
                continue
            v,f,refs=value
            offset=len(positions);positions.extend(v);faces.extend(tuple(i+offset for i in face) for face in f)
            check.extend(refs);count+=1;length+=float(np.linalg.norm(d))
        where.append({"sector":n,"searched_x_m":[start,end],"stone_segments":count,"actual_length_m":length})
    if positions:
        shell(positions,faces,check,stone,parent,"R11.STREET.CURB."+document["id"],"松涛园南侧浅石路缘",document["source"],document["state"])
    return {"sectors":where,"recorded_ground_bedding":check}


def west_turns(parent,surf,document,stone):
    co,faces,probes,info=[],[],[],[]
    for named in document["arcs"]:
        arc=np.asarray(named["edge_curve_xy_m"])
        pieces=0; total=0.
        for a,b in zip(arc,arc[1:]):
            tangent=b-a
            v=curb_piece(surf,a+.004*tangent,b-.004*tangent,depth=.174,acceptable=ROAD_CODES|SOFT_CODES)
            if v is None:
                continue
            coords,quads,bedding=v
            k=len(co);co.extend(coords);faces.extend(tuple(k+i for i in face) for face in quads);probes.extend(bedding)
            pieces+=1;total+=float(np.linalg.norm(tangent))
        info.append({"side":named["id"],"built_pieces":pieces,"actual_length_m":total,"source_curve_plan_m":named["edge_curve_xy_m"]})
    if co:
        shell(co,faces,probes,stone,parent,"R11.STREET.CURB.369-west-T","369 西 T 口两个实景圆弧缘石",document["source"],document["state"])
    return {"round_turns":info,"validated_ground_input":probes}


def casing_extent(surf, x, lo, hi):
    found=[]
    for y in np.linspace(lo,hi,221):
        s=surf.at(x,y)
        if s and s[1] in {7,8,14,15,201,214}:
            found.append(float(y))
    return None if not found else [min(found),max(found),max(found)-min(found)]


def apply(scene):
    if scene.get("r11_street_detail_revision")==REVISION:
        return json.loads(scene["r11_street_detail_receipt"])
    plan=read(HERE/"道路细部证据与落位.json")
    surf=Supports(scene)
    parent=bpy.data.collections.new("R11 · 369 交通标线和松涛园南弧缘石")
    scene.collection.children.link(parent)
    modeled=bpy.data.collections.new("R11 · 可定向的照片估计路面细部")
    parent.children.link(modeled)
    raw=bpy.data.collections.new("R11 · 夹道真实 R09 近区承托")
    parent.children.link(raw)
    modified=append_fringe(scene,raw,surf,plan)
    asphalt=finish(ASPHALT,(.045,.045,.044),(.135,.136,.127),.86)
    pavement=[]
    for o in scene.objects:
        key=o.get("component_id")
        if o.type!="MESH" or key not in {surf.main["component_id"],NORTH,FRINGE+"WEST",FRINGE+"EAST"}:
            continue
        v,f=xyz(o),triangles(o)
        original=np.asarray([r.value for r in o.data.attributes["source_surface_code"].data])
        shade=finish_grass_contacts(o,v,f,original,plan["corner_paving_evidence"],SOFT_CODES,ROAD_CODES,asphalt)
        for item in shade:
            item["support_component_id"]=key
            pavement.append(item)
    bpy.context.view_layer.update()
    surf=Supports(scene)
    paint=finish(WHITE,(.46,.455,.432),(.75,.74,.698),.72)
    granite=finish(STONE,(.185,.196,.194),(.43,.445,.423),.76)
    marks=[mark_group(modeled,surf,g,paint) for g in plan["clear_line_groups"]]
    curb=curb_runs(modeled,surf,plan["curb"],granite)
    west_curves=west_turns(modeled,surf,plan["west_curved_curb"],granite)
    unknown=bpy.data.collections.new("R11 · 待现场确认的提示")
    unknown.hide_render=True;unknown.hide_viewport=True
    parent.children.link(unknown)
    for witness in plan["low_confidence_no_geometry"]:
        label=witness["id"]
        x,y=witness["xy_m"];landing=surf.at(x,y)
        node=bpy.data.objects.new(label,None);node.location=(x,y,landing[0]+.04 if landing else 8.5)
        node["evidence_state"]=witness["state"];node["basis"]=witness["basis"]
        unknown.objects.link(node)
    rows={"north_forecourt":[{"x_m":x,"limits_and_extent_m":casing_extent(surf,x,374.7,392.15)} for x in (386.0,402.0,418.0,441.0)],
          "south_paving":[{"x_m":x,"limits_and_extent_m":casing_extent(surf,x,289.3,308.)} for x in (380.0,388.0,401.0,412.0)]}
    result={"revision":REVISION,"visible_support":surf.main["component_id"],"real_R09_fringe":modified,
           "corrected_corner_paving":pavement,
           "mark_groups":marks,"curb":curb,"west_T_curve":west_curves,"uncertain_display_is_hidden":True,"unmodeled_data":plan["low_confidence_no_geometry"],
           "imagery_widths_estimated":plan["width_checks"],"visible_terrain_width_samples":rows}
    scene["r11_street_detail_revision"]=REVISION
    result=json.loads(json.dumps(result,ensure_ascii=False,allow_nan=False))
    scene["r11_street_detail_receipt"]=json.dumps(result,ensure_ascii=False,allow_nan=False)
    bpy.context.view_layer.update()
    return result
