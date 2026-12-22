"""R11 planted verge revisions. Use the latest visible site mesh after road and building passes."""

import json
import math
from collections import defaultdict
from pathlib import Path
import sys

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np


HERE=Path(__file__).resolve().parent
R11=HERE.parent
R10=R11.parent/"M3-松园湖精修R10"
R09=R11.parent/"M3-核心区步行接合R09"
REVISION="R11-PLANTS-SONGYUAN-01"
PRIMARY="R11/SITE/GROUND/359-BASEMENT-CLIP"
FALLBACK="R10/SITE/GROUND"
NORTH_SUPPORT="R11/PLAZA/R09-GYM369-NORTH-GROUND"
SOIL={0,4,5,10,13,19,31,42,46,52,71,99,120,130,142,143}

sys.path.insert(0,str(HERE))
from litter_mesh import emit_litter


NORTH_MOVES={
    "R10-T-ST-01": ((362.2,395.7),(361.2,397.2),(362.7,392.8)),
    "R10-T-ST-02": ((385.6,397.8),(383.9,396.9),(387.2,398.1)),
    "R10-T-ST-03": ((395.0,400.1),(396.25,397.6),(393.9,398.5)),
    "R10-T-ST-04": ((444.4,393.1),(447.3,395.3),(443.7,394.7)),
}
SOUTH_STEMS=[
    ((370.9,304.55),(371.8,301.2),(374.0,300.8),"R10-T-AH-03",(.79,.83,1.07),1.12),
    ((379.2,296.65),(378.2,295.05),(377.3,297.2),"R10-T-FR-12",(.73,.80,1.26),3.41),
    ((387.1,292.5),(387.3,290.85),(389.5,292.1),"R10-T-AH-03",(.70,.76,1.17),5.19),
    ((396.2,289.7),(396.6,288.55),(395.3,286.9),"R10-T-FR-12",(.75,.78,1.27),.56),
    ((405.3,288.5),(403.8,286.9),(402.65,288.6),"R10-T-AH-03",(.67,.77,1.26),3.63),
    ((414.05,287.8),(412.2,286.8),(415.7,288.4),"R10-T-EB-10",(.69,.79,1.33),4.94),
    ((422.75,288.75),(422.2,287.0),(425.7,289.3),"R10-T-AH-03",(.70,.75,1.24),.12),
    ((431.0,292.9),(430.4,291.1),(434.75,293.8),"R10-T-FR-12",(.78,.79,1.30),2.07),
]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def vertices(obj):
    raw=np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",raw)
    xf=np.asarray(obj.matrix_world)
    return raw.reshape(-1,3).astype(np.float64)@xf[:3,:3].T+xf[:3,3]


def native(obj, field, attr, dtype=np.float32):
    target=obj.data.attributes[field].data
    dims=3 if attr=="vector" else 1
    value=np.empty(len(target)*dims,dtype=dtype)
    target.foreach_get(attr,value)
    return value if dims==1 else value.reshape(-1,3)


def triangles(obj):
    obj.data.calc_loop_triangles()
    raw=np.empty(len(obj.data.loop_triangles)*3,dtype=np.int32)
    obj.data.loop_triangles.foreach_get("vertices",raw)
    return raw.reshape(-1,3)


def bvh(xyz,f):
    return BVHTree.FromPolygons(xyz.tolist(),f.tolist(),all_triangles=True)


def inside(point,poly):
    x,y=point
    included=False
    j=len(poly)-1
    for i in range(len(poly)):
        a,b=poly[i],poly[j]
        if (a[1]>y)!=(b[1]>y) and x < (b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            included=not included
        j=i
    return included


def bounds_include(box,x,y):
    return box[0]<=x<=box[2] and box[1]<=y<=box[3]


REGIONS=[(240.,294.,308.,325.),(320.,351.,359.,390.),(350.,279.,447.,333.),(359.,350.,483.,504.)]


class Terrain:
    def __init__(self, scene):
        self.sources=[]
        observed={o.get("component_id"):o for o in scene.objects if o.get("component_id") in {PRIMARY,FALLBACK,NORTH_SUPPORT}}
        ground=observed.get(PRIMARY) or observed.get(FALLBACK)
        if ground is None:
            raise ValueError("没有可以定位植物根脚的 R11 可见地表。")
        north=observed.get(NORTH_SUPPORT)
        for s in (ground,north):
            if s is None:
                continue
            coords,face=vertices(s),triangles(s)
            attr=s.data.attributes.get("source_surface_code")
            if attr is None or len(attr.data)!=len(face):
                raise ValueError(f"植物边界须使用保存的场地分类：{s.name}")
            self.sources.append((s["component_id"],bvh(coords,face),np.asarray([a.value for a in attr.data]),s))
        self.ground_id=self.sources[0][0]
        profile=read(R09/"冻结空间索引.json")
        self.buildings=[]
        for k in profile["mass_outlines"]:
            if not k["part_id"].endswith(("000274","000277","000278")):
                continue
            geo=k["shape"]
            rings=geo["coordinates"] if geo["type"]=="MultiPolygon" else [geo["coordinates"]]
            for poly in rings:
                outline=poly[0]
                x,y=np.asarray(outline).T
                self.buildings.append(((min(x),min(y),max(x),max(y)),outline))
        self.hard=self.paving_obstacles(scene)

    def paving_obstacles(self,scene):
        co,fa=[],[]
        added=0
        accepted={"west-walk","west-step-lower","west-step-upper","west-deck-boards","north-fan-steps","north-arcade-platform",
                  "south-steps","south-entrance-platform","south-porch-slab"}
        for obj in scene.objects:
            if obj.type!="MESH" or obj.hide_render:
                continue
            cid=obj.get("component_id","")
            if cid not in accepted and not cid.startswith(("R10.GARDEN.pavilion.terrace","R10.GARDEN.road.pavilion")) and not obj.name.startswith("松园路 · 石板"):
                continue
            coords=vertices(obj);i=triangles(obj)
            if len(coords) and len(i):
                co.append(coords);fa.append(i+added);added+=len(coords)
        return None if not co else bvh(np.vstack(co),np.vstack(fa))

    def building(self,x,y):
        return any(bounds_include(box,x,y) and inside((x,y),poly) for box,poly in self.buildings)

    def sample(self,x,y):
        for identity,t,code,obj in self.sources:
            p,n,i,_=t.ray_cast((x,y,62.),(0,0,-1),86.)
            if p is not None:
                c=int(code[i]);return float(p.z),tuple(n),i,c,identity
        return None

    def has_hard(self,x,y,z):
        if self.hard is None:
            return False
        sample,_,_,_=self.hard.ray_cast((x,y,40.),(0,0,-1),66.)
        return sample is not None and sample.z>=z-.025

    def soil(self,x,y, radius=0., strict_edges=True):
        base=self.sample(x,y)
        if base is None or base[3] not in SOIL or base[1][2]<.59 or self.building(x,y) or self.has_hard(x,y,base[0]):
            return None
        if base[3] in {4,142,143} and base[0]<8.666:
            return None
        if strict_edges and radius:
            for t in range(8):
                a=t*math.tau/8.
                px,py=x+radius*math.cos(a),y+radius*math.sin(a)
                side=self.sample(px,py)
                if side is None or side[3] not in SOIL or self.building(px,py) or self.has_hard(px,py,side[0]):
                    return None
        return base


def roots_in(scene):
    result={}
    for obj in scene.objects:
        if obj.type!="EMPTY" or obj.parent is not None:
            continue
        identity=obj.get("id",obj.get("entity_id",obj.get("component_id","")))
        if not str(identity).startswith(("R10-T-","R10-U-","R10-BUFFER")):
            continue
        result[identity]=obj
    return result


def children_and_anchor(obj):
    return [obj,*obj.children_recursive]


def visible(obj, flag):
    for item in children_and_anchor(obj):
        item.hide_render=not flag
        item.hide_viewport=not flag


def active_positions(roots):
    return {i:tuple(o.location) for i,o in roots.items() if not o.hide_render}


def root_radius(obj):
    return max(.20,.58*float(obj.get("dbh_m",.30))+.17)


def nearest(turf, requested, clearance, locations, minimum, search):
    for target in requested:
        points=[target]
        for r in search:
            points.extend((target[0]+r*math.cos(i*math.tau/18.),target[1]+r*math.sin(i*math.tau/18.)) for i in range(18))
        for x,y in points:
            if any(math.hypot(x-p[0],y-p[1])<minimum for p in locations.values()):
                continue
            row=turf.soil(x,y,clearance)
            if row is not None:
                return (float(x),float(y),row[0]),row
    return None,None


def tree_adjustments(scene,turf,container):
    known=roots_in(scene)
    current=active_positions(known)
    receipts=[]
    for name, preferences in NORTH_MOVES.items():
        obj=known.get(name)
        if obj is None:
            raise ValueError(f"北广场初版乔木编号缺失 {name}")
        origin=current.pop(name)
        spot, row=nearest(turf,preferences,root_radius(obj),current,3.15,(.62,1.12,1.72,2.45))
        if spot is None:
            raise ValueError(f"北广场树 {name} 的对照草床上没有合理落点。")
        obj.location=spot
        obj["root_z_display"]=spot[2]
        obj["r11_root_position_status"]="photo_estimated_within_inferred_bed_position"
        obj["r11_root_revision"]=REVISION
        current[name]=spot
        receipts.append({"id":name,"mode":"move within evidenced green border","from_xyz_m":origin,"to_xyz_m":spot,
                         "root_clearance_m":root_radius(obj),"support_code":row[3],"support_id":row[4]})

    retired=[]
    watched=[]
    for name,obj in known.items():
        if name in NORTH_MOVES or obj.hide_render or obj.get("zone") in {"PH","CT"}:
            continue
        xyz=current.get(name)
        if xyz is None or not any(bounds_include(a,*xyz[:2]) for a in REGIONS):
            continue
        base=turf.sample(*xyz[:2]);watched.append({"id":name,"xy_m":xyz[:2],"code":None if base is None else base[3]})
        valid=turf.soil(*xyz[:2],root_radius(obj))
        if valid is not None:
            if abs(xyz[2]-valid[0])>.016:
                row=(*xyz[:2],valid[0]);obj.location=row
                if "root_z_display" in obj:
                    obj["root_z_display"]=row[2]
                receipts.append({"id":name,"mode":"reseat on visible soil","from_xyz_m":xyz,"to_xyz_m":row,
                                 "root_clearance_m":root_radius(obj),"support_code":valid[3],"support_id":valid[4]})
                current[name]=row
            continue
        current.pop(name,None)
        if name.startswith("R10-BUFFER"):
            visible(obj,False)
            retired.append({"id":name,"xyz_m":xyz,"reason":"inferred context tree at building footprint, stair, or hard route edge"})
            continue
        # Do not re-place a garden tree which was explicitly supported by a flower-bed surface.
        if base is None and (obj.get("support") not in {None,"背景地表","371 ground","site"}):
            current[name]=xyz
            continue
        fix, src=nearest(turf,[xyz[:2]],root_radius(obj),current,1.91,(.38,.75,1.18,1.75,2.45,3.65))
        if fix is None:
            current[name]=xyz
            continue
        obj.location=fix
        obj["root_z_display"]=fix[2]
        obj["r11_root_revision"]=REVISION
        current[name]=fix
        receipts.append({"id":name,"mode":"local clearance from physical walking or building edge","from_xyz_m":xyz,"to_xyz_m":fix,
                         "root_clearance_m":root_radius(obj),"support_code":src[3],"support_id":src[4]})

    added=[]
    for index,(p0,p1,p2,donor,scale,turn) in enumerate(SOUTH_STEMS,1):
        source=known[donor]
        spot,sample=nearest(turf,[p0,p1,p2],max(.45,root_radius(source)),current,4.10,(.35,.68,1.08,1.52,2.05))
        if spot is None:
            continue
        key=f"R11-PL-SA-{index:02d}"
        root=bpy.data.objects.new(key,None)
        container.objects.link(root)
        root.location=spot
        root.scale=scale
        root.rotation_euler.z=turn
        root["component_id"]=key;root["id"]=key;root["entity_id"]=key
        root["part_id"]="R11-PLANTS/SOUTH-SONGTAO"
        root["evidence_state"]="inferred"
        root["template"] = donor
        root["root_z_display"]=spot[2]
        root["height_m"]=source.get("height_m",12.5)*scale[2]
        objcount=0
        for original in source.children:
            child=original.copy();child.parent=root
            child.name=f"{key} · {objcount+1:02d}"
            child["component_id"]=f"{key}.{objcount+1:02d}"
            child["entity_id"]=key;child["part_id"]="R11-PLANTS/SOUTH-SONGTAO"
            container.objects.link(child);objcount+=1
        current[key]=spot
        added.append({"id":key,"world_xyz_m":spot,"fit_clearance_m":max(.45,root_radius(source)),"template":donor,
                      "height_m":float(root["height_m"]),"support_code":sample[3],"support_id":sample[4],"vegetation_parts":objcount})
    return {"existing_tree_count":len(known),"root_move_or_reseat":receipts,"retired_inferred_context":retired,
            "southern_vertical_stems":added,"actual_checked_original_locations":watched},current


def point_z_data(mesh):
    co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get("co",co)
    return co.reshape(-1,3)


def existing_turf(scene,turf):
    notes=[]
    for obj in scene.objects:
        cid=obj.get("component_id","")
        if not isinstance(cid,str) or not cid.startswith("R10.COVER."):
            continue
        fields=cid.split(".")
        if len(fields)!=4 or fields[2] not in {"road","alumni","north","south","pavilion"} or fields[-1] in {"shore","crevice"}:
            continue
        coord=point_z_data(obj.data)
        scales=native(obj,"gc_scale","vector")
        keep=native(obj,"gc_keep","value",bool)
        embed=native(obj,"gc_root_embed_m","value")
        codes=native(obj,"gc_surface_code","value",np.int32)
        face=native(obj,"gc_saved_face","value",np.int32)
        changed=0;hidden=0;reseated=0
        for j,(x,y,z) in enumerate(coord):
            if not keep[j]:
                continue
            if fields[2]=="road":
                use=bounds_include((247.0,298.0,293.1,323.5),x,y)
                rise=.52
            elif fields[2]=="alumni":
                use=bounds_include((321.0,354.0,346.45,383.3),x,y)
                rise=.47
            elif fields[2]=="north":
                use=bounds_include((265.,362.,314.,396.),x,y)
                rise=.64
            else:
                use=False
                rise=.65
            if not use:
                continue
            original=turf.soil(x,y)
            if original is None:
                keep[j]=False;hidden+=1
                continue
            # Lateral lay changes through irregular low clonal patches. The taller seed heads stay sparse.
            wave=(.51+.49*math.sin(x*.84+y*1.2)*math.sin(y*.74-x*.29))
            reach=1.29+.43*wave
            layer_scale=rise+.28*wave
            if turf.soil(x,y,.103*reach*max(scales[j,:2])) is None:
                reach=1.01
            scales[j,:2]*=reach
            scales[j,2]*=layer_scale
            new_z=original[0]-float(embed[j])
            if abs(z-new_z)>.00005:
                coord[j,2]=new_z;reseated+=1
            codes[j]=original[3];face[j]=original[2]
            changed+=1
        if changed or hidden:
            mesh=obj.data
            mesh.vertices.foreach_set("co",coord.ravel())
            mesh.attributes["gc_scale"].data.foreach_set("vector",scales.ravel())
            mesh.attributes["gc_keep"].data.foreach_set("value",keep)
            mesh.attributes["gc_surface_code"].data.foreach_set("value",codes)
            mesh.attributes["gc_saved_face"].data.foreach_set("value",face)
            mesh.update()
            notes.append({"id":cid,"shortened_and_spread_instances":changed,"switched_off_in_hard_area":hidden,"reseated_to_visible_grade":reseated})
    return notes


def leaf_rows(turf,positions):
    rng=np.random.default_rng(3176801)
    spec={"R10-T-AH-01":(480,3.8),"R10-T-AH-02":(490,3.9),"R10-T-EB-08":(470,3.75),
          "R10-T-FR-12":(390,3.5),"R10-T-SW-07":(390,3.9)}
    rows=[]
    for name,(cap,r) in spec.items():
        if name not in positions:
            continue
        p=positions[name]
        count=0
        for j in range(cap*3):
            if count>=cap:
                break
            angle=rng.uniform(0.,math.tau)
            length=rng.uniform(.38,r)*(.6+.35*abs(math.sin(angle*2.7+p[0])))
            x,y=p[0]+math.cos(angle)*length,p[1]+math.sin(angle)*length
            support=turf.soil(x,y,.090)
            if support is None:
                continue
            _,n,*_=support
            tilt=(math.atan2(-n[1], n[2]),math.atan2(n[0],n[2]),rng.uniform(0.,math.tau))
            scale=tuple(float(v) for v in rng.uniform(.65,1.22,3))
            rows.append(((x,y,support[0]+.0023),scale,tilt,int(rng.integers(0,9))))
            count+=1
    return rows


def clonal_patches(turf,zone,bounds,limit, seed, roots):
    rng=np.random.default_rng(seed)
    xo,yo,xd,yd=bounds
    a,b=np.meshgrid(np.arange(xo+.025,xd,.062),np.arange(yo+.025,yd,.062),indexing="ij")
    cloud=np.column_stack((a.ravel(),b.ravel()))
    cloud+=rng.uniform(-.028,.028,size=cloud.shape)
    x,y=cloud.T
    if zone=="road":
        way=311.49-(x-256.29)*.167
        variance=abs(y-way)
        focus=np.exp(-((variance-2.18)/2.28)**2-((x-263.5)/16.)**2)
    else:
        shoulder=292.7+.0085*(x-405.)**2
        focus=np.exp(-((y-shoulder)/6.6)**2-((x-405.)/36.)**2)
    wave=.43+.52*np.sin(x*.64+y*.89)**2*np.sin(y*.78-x*.19)**2
    fraction=wave*focus
    keys=np.argsort(-np.log(rng.uniform(.0001,.9999,len(cloud)))/np.maximum(.0001,fraction))
    rows=[]
    nearby=[p for p in roots.values() if bounds_include((xo-2,yo-2,xd+2,yd+2),*p[:2])]
    for i in keys:
        if len(rows)>=limit:
            break
        if fraction[i]<.034:
            continue
        x,y=cloud[i]
        if any(math.hypot(x-p[0],y-p[1])<.32 for p in nearby):
            continue
        shade=float(wave[i])
        reach=(1.25+.42*shade)*rng.uniform(.80,1.14)
        height=(.34+.29*(1.-shade))*rng.uniform(.80,1.16)
        support=turf.soil(x,y,.100*reach)
        if support is None:
            continue
        azimuth=rng.uniform(0.,math.tau)
        rows.append(([x,y,support[0]-.0068],int(rng.integers(0,8)),[.21*support[1][1],-.21*support[1][0],azimuth],
                     [reach,reach*rng.uniform(.80,1.12),height],support[3],support[2]))
    return rows


def emit_turf(container, tag, rows):
    if not rows:
        return None
    seed_group=bpy.data.node_groups.get("R10 草被 · lawn")
    if seed_group is None:
        raise ValueError("找不到已交付 R10 草被的可编辑原型。")
    xyz,forms,angles,size,codes,faces=zip(*rows,strict=True)
    mesh=bpy.data.meshes.new("R11 · 伏地草毯 · "+tag)
    mesh.from_pydata(xyz,[],[]);mesh.update()
    for key,fmt,field,values in (("gc_variant","INT","value",forms),("gc_angles","FLOAT_VECTOR","vector",angles),
                                  ("gc_scale","FLOAT_VECTOR","vector",size),("gc_surface_code","INT","value",codes),
                                  ("gc_saved_face","INT","value",faces),("gc_keep","BOOLEAN","value",[True]*len(rows)),
                                  ("gc_root_embed_m","FLOAT","value",[.0068]*len(rows))):
        mesh.attributes.new(key,fmt,"POINT").data.foreach_set(field,np.ascontiguousarray(values).ravel())
    obj=bpy.data.objects.new(mesh.name,mesh);container.objects.link(obj)
    obj["component_id"]="R11.PLANTS.TURF."+tag
    obj["part_id"]="R11-SONGYUAN-PLANTING"
    obj["evidence_state"]="inferred"
    obj["tufts"]=len(rows)
    obj.modifiers.new("低伏地表草叶","NODES").node_group=seed_group
    return obj


def apply(scene):
    if scene.get("r11_plants_revision")==REVISION:
        return json.loads(scene["r11_plants_receipt"])
    turf=Terrain(scene)
    group=bpy.data.collections.new("R11 · 南弧行道树、林下与短草")
    scene.collection.children.link(group)
    trees,positions=tree_adjustments(scene,turf,group)
    retuned=existing_turf(scene,turf)
    patches=[]
    for tag,ext,quota,seed in (("songyuan-road",(247.5,300.4,284.7,319.),11700,43102),
                               ("songtao-south",(370.,285.8,444.,313.4),10800,77039)):
        points=clonal_patches(turf,"road" if tag=="songyuan-road" else "south",ext,quota,seed,positions)
        item=emit_turf(group,tag,points)
        if item is not None:
            patches.append({"component_id":item["component_id"],"instanced_short_grass_tufts":len(points),"design_bounds_xy_m":ext})
    litter=emit_litter(group,leaf_rows(turf,positions))
    bpy.context.view_layer.update()
    out={"revision":REVISION,"ground_used":turf.ground_id,"rooted_trees":trees,"retuned_existing_short_grass":retuned,
         "new_short_turf":patches,"real_rolled_leaf_litter":0 if litter is None else litter["instance_count"],
         "source_material":"South facade opening photos, aerial imagery, 371 protected building survey, R10 modeled tree and grass primitives"}
    out=json.loads(json.dumps(out,ensure_ascii=False,allow_nan=False))
    scene["r11_plants_revision"]=REVISION
    scene["r11_plants_receipt"]=json.dumps(out,ensure_ascii=False,allow_nan=False)
    return out
