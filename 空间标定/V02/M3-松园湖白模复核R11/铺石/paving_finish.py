"""Seat individually closed paving modules on the current R11 visible support."""

from collections import Counter
import gzip
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inspect_paving import OLD, ground_parts, native, triangles, visible, xyz


REVISION="R11-PAVING-FINISH-01"
REVEAL=.0048
BEVEL=.0028


class Support:
    def __init__(self,scene):
        p,f,code,self.carrier_ids=[],[],[],[]
        for obj in ground_parts(scene):
            pos=xyz(obj)
            tris,parents,_=triangles(obj)
            f.extend((tris+len(p)).tolist())
            p.extend(pos.tolist())
            codes=native(obj.data.attributes["source_surface_code"].data,"value",len(obj.data.polygons),np.int32)
            code.extend(codes[parents].tolist())
            self.carrier_ids.append(obj.get("component_id",obj.name))
        if not p:
            raise ValueError("缺少当前 R11 可见道路承托地表。")
        self.mesh=BVHTree.FromPolygons(p,f,all_triangles=True)
        self.code=code
        self.cache={}

    def tap(self,p,center=None):
        key=tuple(np.round(p,6))
        out=self.cache.get(key)
        if out is not None:
            return out
        delta=np.zeros(2)
        if center is not None:
            dist=center-p
            delta=dist/max(1.e-5,np.linalg.norm(dist))*.00022
        for xy in (p,p+delta,p+[.00019,0.],p-[.00019,0.],p+[0.,.00019],p-[0.,.00019]):
            hit,_,index,_=self.mesh.ray_cast((float(xy[0]),float(xy[1]),68.),(0.,0.,-1.),90.)
            if hit is not None:
                out=float(hit.z),self.code[index]
                self.cache[key]=out
                return out
        return None,-1


def area(p):
    next=np.roll(p,-1,axis=0)
    return float(.5*np.sum(p[:,0]*next[:,1]-p[:,1]*next[:,0]))


def halfspace(poly,normal,offset):
    output=[]
    distance=poly@normal-offset
    for i,j in zip(range(len(poly)),np.roll(np.arange(len(poly)),-1),strict=True):
        a,b=distance[i],distance[j]
        if a>=0.:
            output.append(poly[i])
        if a*b<0.:
            output.append(poly[i]+(poly[j]-poly[i])*a/(a-b))
    return np.asarray(output,dtype=float)


def subdivide(poly):
    # Split along the longest course when a block straddles a strong saved grade break.
    d=poly[:,None]-poly[None,:]
    i,j=np.unravel_index(np.argmax(np.sum(d*d,axis=-1)),d.shape[:2])
    axis=d[i,j]/np.linalg.norm(d[i,j])
    split=float(np.mean(poly@axis))
    return (halfspace(poly,axis,split+.0018),halfspace(poly,-axis,-split+.0018))


def lengths(poly):
    return np.linalg.norm(poly-np.roll(poly,1,axis=0),axis=1)


def fit(poly,support,codes,depth=0):
    if len(poly)<3 or area(poly)<.003:
        return [],"too_small"
    pts=poly[np.r_[True,lengths(poly)[1:]>.0010]]
    if len(pts)<3 or area(pts)<.003:
        return [],"too_small"
    center=pts.mean(axis=0)
    z_center,code=support.tap(center)
    if z_center is None or code not in codes:
        return [],"unexpected_support"
    mid=.5*(pts+np.roll(pts,-1,axis=0))
    internal=.57*pts+.43*center
    xy=np.vstack([pts,mid,internal,center])
    measured=[support.tap(p,center)[0] for p in xy]
    if any(v is None for v in measured):
        return [],"missing_support"
    z=np.asarray(measured)
    matrix=np.column_stack([xy-center,np.ones(len(xy))])
    coeff=np.linalg.lstsq(matrix,z,rcond=None)[0]
    residual=z-matrix@coeff
    breadth=float(np.ptp(residual))
    if breadth>.009 and (depth<2 or breadth>.019 and depth<4):
        children=[]
        for fragment in subdivide(pts):
            new,_=fit(fragment,support,codes,depth+1)
            children.extend(new)
        if children and sum(area(p[0]) for p in children)>area(pts)*.80:
            return children,None
    if breadth>.019:
        return [],"rough_local_join"
    # Top relief clears every sampled support point; the solid below enters the old bedding.
    coeff[2]+=float(max(residual))+REVEAL
    witness=np.vstack([xy[:len(pts)],xy[-1:]])
    expected=(witness-center)@coeff[:2]+coeff[2]
    reading=z[np.r_[np.arange(len(pts)),len(z)-1]]
    return [(pts,center,coeff,float(breadth+REVEAL),np.column_stack([witness,expected,reading]))],None


class Blocks:
    def __init__(self):
        self.points=[]
        self.faces=[]
        self.ids=[]
        self.face_mat=[]
        self.roles=[]
        self.palette={}
        self.total=0

    def add(self,fit_data,material,kerb,style):
        polygon,origin,slope,variation,witness=fit_data
        local=polygon-origin
        radius=max(.021,float(np.min(np.linalg.norm(local,axis=1))))
        frac=min(.11,BEVEL/radius)
        d=.081 if kerb else .086 if style=="concrete" else .061
        layers=((1.-frac,0.),(1.-frac*.28,-.0011),(1.,-.0028),(1.,-d))
        n=len(polygon)
        count=len(self.points)
        for factor,z_offset in layers:
            xy=local*factor
            heights=xy@slope[:2]+slope[2]+z_offset
            self.points.extend(np.column_stack([xy+origin,heights]).tolist())
        loops=[list(range(count,count+n)),list(reversed(range(count+3*n,count+4*n)))]
        for row in range(len(layers)-1):
            b=count+n*row
            for i,j in zip(range(n),np.roll(np.arange(n),-1),strict=True):
                loops.append([b+i,b+n+i,b+n+j,b+j])
        self.total+=1
        self.faces.extend(loops)
        self.face_mat.extend([self.palette.setdefault(material,len(self.palette))]*len(loops))
        self.ids.extend([self.total]*len(loops))
        self.roles.extend([int(kerb)]*len(loops))
        probe=np.array([*origin,slope[2]])
        return {"unit":self.total,"edge":kerb,"thickness_m":d,"xy_m":origin.tolist(),"xyz_surface_m":probe.tolist(),
                "original_ground_z_m":float(witness[-1,3]),"max_reveal_m":variation,"test_points":len(witness)}

    def mesh(self,container,row):
        name=f"R11 · {row['name']} · 实体铺装"
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError(f"实体铺石封边验证失败 {name}")
        for material in self.palette:
            mesh.materials.append(bpy.data.materials[material])
        mesh.polygons.foreach_set("material_index",np.asarray(self.face_mat,dtype=np.int32))
        unit=mesh.attributes.new("r11_stone_unit","INT","FACE")
        unit.data.foreach_set("value",np.asarray(self.ids,dtype=np.int32))
        edge=mesh.attributes.new("r11_flush_edging","INT","FACE")
        edge.data.foreach_set("value",np.asarray(self.roles,dtype=np.int32))
        _set_uv(mesh,np.asarray(self.points),-9.1 if row["style"]=="granite" else 0.)
        item=bpy.data.objects.new(name,mesh)
        container.objects.link(item)
        item["component_id"]="R11/PAVING/"+row["id"]
        item["part_id"]="SYSU-SC-R11-SONGYUAN-SITE"
        item["geometry_revision"]=REVISION
        item["source_status"]="documented_material_and_inferred_unit_construction"
        item["units"]=self.total
        return item


def _set_uv(mesh,vertices,degrees):
    phi=math.radians(degrees)
    c,s=math.cos(phi),math.sin(phi)
    uv=(vertices[:,:2]-[258.,347.])@np.array([[c,-s],[s,c]])
    vertex=native(mesh.loops,"vertex_index",len(mesh.loops),np.int32)
    layer=mesh.uv_layers.new(name="R10 场地米制",do_init=False)
    layer.uv.foreach_set("vector",np.ascontiguousarray(uv[vertex].ravel(),dtype=np.float32))


def tile_tree(objects):
    points,faces=[],[]
    for obj in objects:
        stored=xyz(obj)
        f,_,_=triangles(obj)
        faces.extend((f+len(points)).tolist())
        points.extend(stored.tolist())
    xy=np.asarray(points)[:,:2]
    return BVHTree.FromPolygons(points,faces,all_triangles=True),xy.min(axis=0),xy.max(axis=0)


def _remove_blades(obj, keep):
    import bmesh

    data=obj.data
    old=native(data.vertices,"co",len(data.vertices)*3,np.float32).reshape(-1,3)
    candidate=data.copy()
    bm=bmesh.new()
    bm.from_mesh(data)
    bm.verts.ensure_lookup_table()
    remove=[bm.verts[int(i)] for i in np.flatnonzero(~np.repeat(keep,20))]
    bmesh.ops.delete(bm,geom=remove,context="VERTS")
    bm.verts.sort(key=lambda p:p.index)
    bm.to_mesh(candidate)
    bm.free()
    retained=native(candidate.vertices,"co",len(candidate.vertices)*3,np.float32).reshape(-1,3)
    if not np.array_equal(retained,old[np.repeat(keep,20)]):
        raise ValueError(f"清理路面草叶时改变了外侧原植被 {obj.name}")
    obj.data=candidate
    candidate.update()


def find_covered_grass(scene, pavers):
    tree,lo,hi=tile_tree(pavers)
    found=[]
    for obj in scene.objects:
        key=obj.get("component_id","")
        if not visible(obj) or not key.startswith(("R10.COVER.","R10.GARDEN.plants.","R11/TURF/")):
            continue
        coords=xyz(obj)
        if "gc_keep" in obj.data.attributes:
            roots=coords[:,:2]
            top_z=np.full(len(coords),np.inf)
            keep=native(obj.data.attributes["gc_keep"].data,"value",len(coords),bool)
            mode="scatter_roots"
        elif key.startswith("R10.GARDEN.plants.") and len(coords)%20==0:
            blades=coords.reshape(-1,20,3)
            roots=blades[:,1,:2]
            top_z=blades[:,:,2].max(axis=1)
            keep=np.full(len(blades),True,dtype=bool)
            mode="whole_legacy_blades"
        else:
            continue
        near=np.flatnonzero(keep&np.all((roots>=lo)&(roots<=hi),axis=1))
        hidden=[]
        for i in near:
            x,y=roots[i]
            hit,_,_,_=tree.ray_cast((float(x),float(y),65.),(0.,0.,-1.),80.)
            if hit is not None and top_z[i]>hit.z+.001:
                keep[i]=False
                hidden.append(int(i))
        if hidden:
            found.append((obj,keep,mode,{"id":key,"mode":mode,"removed_count":len(hidden),
                                         "witness_xy_m":roots[hidden[:12]].tolist()}))
    return found


def apply(scene):
    """Create surface and edge blocks on the live R11 support; return a JSON-safe receipt."""
    if scene.get("r11_paving_revision")==REVISION:
        return json.loads(scene["r11_paving_receipt"])
    if "r11_road_receipt" not in scene:
        raise ValueError("先装配 R11 道路、广场与场地后才能铺石。")
    preserved={o.get("feature_id","") for o in scene.objects if o.type=="MESH" and not o.hide_render}
    if not OLD.issubset(preserved):
        raise ValueError("已验收松园路旧石板 002–004 缺失。")
    with gzip.open(HERE/"铺排几何.json.gz","rt",encoding="utf-8") as handle:
        plan=json.load(handle)
    support=Support(scene)
    prepared=[]
    for row in plan["areas"]:
        out=Blocks()
        witness=[]
        skipped=Counter()
        skipped_xy=[]
        for cell in row["cells"]:
            poly=np.asarray(cell["xy"],dtype=float)
            used,reason=fit(poly,support,row["support_codes"])
            if reason:
                skipped[reason]+=1
                if len(skipped_xy)<35:
                    skipped_xy.append({"reason":reason,"xy_m":poly.mean(axis=0).tolist()})
                continue
            for batch in used:
                witness.append(out.add(batch,cell["material"],cell["edge"],row["style"]))
        minimum=max(3,min(10,len(row["cells"])//2))
        if out.total<minimum or sum(skipped.values())>max(12,.07*len(row["cells"])):
            raise ValueError(f"铺石缺少可靠承托 {row['id']} {len(row['cells'])} {dict(skipped)}")
        sample_indices=np.linspace(0,len(witness)-1,min(36,len(witness)),dtype=int)
        report={"id":row["id"],"name":row["name"],"source_width_display_m":row["width_m"],
                "planned_cells":len(row["cells"]),"closed_units":out.total,"new_vertices":len(out.points),
                "flush_edge_units":sum(p["edge"] for p in witness),"skipped":dict(skipped),"skipped_examples":skipped_xy,
                "max_top_reveal_m":max(p["max_reveal_m"] for p in witness),
                "support_probes":sum(r["test_points"] for r in witness),
                "source_domain_area_m2":row["support_domain_area_m2"],
                "control_points":[witness[i] for i in sample_indices]}
        prepared.append((row,out,report))

    collection=bpy.data.collections.new("R11 · 松园路与湖东实体铺石")
    scene.collection.children.link(collection)
    pavers=[]
    for row,out,report in prepared:
        item=out.mesh(collection,row)
        pavers.append(item)
        report["object"]=item.name
        report["component_id"]=item["component_id"]
    edge_vegetation=find_covered_grass(scene,pavers)
    for obj,keep,mode,_ in edge_vegetation:
        if mode=="whole_legacy_blades":
            _remove_blades(obj,keep)
        else:
            obj.data.attributes["gc_keep"].data.foreach_set("value",keep)
            obj.data.update()
    bpy.context.view_layer.update()
    receipt={"revision":REVISION,"level_reference":"V01 world / EPSG:32649 / EGM2008 display",
             "ground_source_ids":support.carrier_ids,"original_paving_preserved":sorted(OLD),
             "source_plan_baseline":plan["baseline_scene_sha256"],"sections":[a[2] for a in prepared],
             "existing_stagger_calibration":plan["existing_stagger_calibration"],"ground_rebuilt":False,
             "grass_piercing_paver_surfaces":[r[-1] for r in edge_vegetation]}
    scene["r11_paving_revision"]=REVISION
    scene["r11_paving_receipt"]=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return receipt
