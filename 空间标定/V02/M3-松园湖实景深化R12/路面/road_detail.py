"""Build the R12 closed paving, curb and drainage details on the saved road bed."""

from collections import Counter
import gzip
from hashlib import blake2s
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R11=V02/"M3-松园湖白模复核R11"
sys.path.insert(0,str(R11/"铺石"))
from paving_finish import Blocks, Support, fit, _set_uv, find_covered_grass, _remove_blades
sys.path.insert(0,str(HERE))
from survey_r12 import keys, native, visible, world


REVISION="R12-ROAD-DETAIL-02"
TONE="r12_road_block_tone"
OLD_ASPHALT="R11 · 新体育馆夹道细粒沥青"
SPEC={
    "plaza":("广场板面 · 浅灰细花岗岩",("#9C9D96","#B3B4AD","#C3C4BC"),(.62,.80),.00058,.00095),
    "south":("南弧 · 细粒火烧花岗岩",("#A5A399","#BDBAB0","#C9C5B8"),(.60,.78),.00062,.00110),
    "entry":("院前方板 · 暖灰花岗岩",("#9C978C","#B4AEA1","#C4BEB2"),(.63,.81),.00054,.00104),
    "kerb":("路缘 · 浅灰凿面石",("#9B9D94","#B6B8AF","#C7C8C0"),(.67,.83),.00062,.00103),
    "collar":("排水盖 · 灰石接边",("#85887F","#A4A39B","#B1B1AA"),(.68,.83),.00058,.00084),
    "asphalt":("沥青 · 细粒密配",("#303334","#4D5050","#696B69"),(.74,.94),.00075,.00133),
    "iron":("格栅 · 旧铸铁",("#292A2A","#414343","#575752"),(.65,.84),.00032,.00047),
    "well":("格栅下槽 · 深灰砂浆",("#2F3332","#444744","#60625B"),(.76,.94),.00045,.00075),
}


def _rgb(hex_):
    srgb=[int(hex_[i:i+2],16)/255. for i in (1,3,5)]
    return [x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in srgb]+[1.]


def _noise(tree,pos,scale,detail,location,label):
    n=tree.nodes.new("ShaderNodeTexNoise")
    n.label=label
    n.location=location
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=detail
    n.inputs["Roughness"].default_value=.62
    tree.links.new(pos,n.inputs["Vector"])
    return n.outputs["Fac"]


def _add_weight(tree,first,weight,base,location):
    n=tree.nodes.new("ShaderNodeMath")
    n.operation="MULTIPLY_ADD"
    n.location=location
    tree.links.new(first,n.inputs[0]); n.inputs[1].default_value=weight
    if isinstance(base,(float,int)):
        n.inputs[2].default_value=base
    else:
        tree.links.new(base,n.inputs[2])
    return n.outputs[0]


def material(kind):
    suffix,colors,rough,small,big=SPEC[kind]
    title="R12 · "+suffix
    old=bpy.data.materials.get(title)
    if old:
        return old
    item=bpy.data.materials.new(title)
    item.use_nodes=True
    item.diffuse_color=_rgb(colors[1])
    item.roughness=(rough[0]+rough[1])*.5
    item["surface_kind"]=kind
    item["pbr_scale_m"]=[.01053,.00323]
    item["source_status"]="documented_surface_class_and_inferred_microfinish"
    tree=item.node_tree
    shader=next(n for n in tree.nodes if n.type=="BSDF_PRINCIPLED")
    shader.location=(420,130)
    shader.inputs["Metallic"].default_value=.69 if kind=="iron" else 0.
    shader.inputs["IOR"].default_value=1.51 if kind=="iron" else 1.48
    geo=tree.nodes.new("ShaderNodeNewGeometry"); geo.location=(-1450,175); geo.label="V01 世界米制"
    pos=geo.outputs["Position"]
    wide=_noise(tree,pos,2.4,2.6,(-1220,420),"缓和的清扫与石纹色差")
    aggregate=_noise(tree,pos,95.,2.3,(-1220,100),"约 10 mm 石粒团")
    fine=_noise(tree,pos,310.,2.5,(-1220,-225),"约 3.2 mm 矿粒")
    t=.20
    if kind in {"plaza","south","entry","kerb","collar"}:
        variation=tree.nodes.new("ShaderNodeAttribute")
        variation.attribute_name=TONE
        variation.label="逐块低幅色差"
        variation.location=(-1220,735)
        t=_add_weight(tree,variation.outputs["Fac"],.42,.0,(-1000,700))
    a=_add_weight(tree,wide,.18,t,(-820,410))
    b=_add_weight(tree,aggregate,.22,a,(-640,340))
    base=_add_weight(tree,fine,.17,b,(-440,300))
    ramp=tree.nodes.new("ShaderNodeValToRGB")
    ramp.label="漫反射矿色"
    ramp.location=(-215,345)
    for p,c,slot in zip((.18,.54,.88),colors,(ramp.color_ramp.elements[0],ramp.color_ramp.elements.new(.54),ramp.color_ramp.elements[-1]),strict=True):
        slot.position=p
        slot.color=_rgb(c)
    tree.links.new(base,ramp.inputs[0]); tree.links.new(ramp.outputs["Color"],shader.inputs["Base Color"])
    micro_rough=_add_weight(tree,aggregate,rough[1]-rough[0],rough[0],(-185,54))
    tree.links.new(micro_rough,shader.inputs["Roughness"])
    last=None
    for factor,distance,loc,height,text in ((.29,big,(-610,-130),aggregate,"细击粒面"),(.26,small,(-260,-210),fine,"微孔和矿粒法线")):
        bump=tree.nodes.new("ShaderNodeBump")
        bump.label=text; bump.location=loc
        bump.inputs["Strength"].default_value=factor
        bump.inputs["Distance"].default_value=distance
        tree.links.new(height,bump.inputs["Height"])
        if last:
            tree.links.new(last,bump.inputs["Normal"])
        last=bump.outputs["Normal"]
    tree.links.new(last,shader.inputs["Normal"])
    return item


def _variation(point):
    a=np.asarray(np.round(point,3),dtype="<f4")
    value=int.from_bytes(blake2s(a.tobytes(),digest_size=4).digest(),"little")
    return .20+(value%10007)*(.60/10007.)


class SlabBatch(Blocks):
    def __init__(self):
        super().__init__()
        self.variation=[]

    def add_unit(self,fit_piece,key,edge):
        begin=len(self.faces)
        record=super().add(fit_piece,material(key).name,edge,"stone")
        self.variation.extend([_variation(record["xy_m"])]*(len(self.faces)-begin))
        return record

    def link(self,collection,area):
        name=f"R12 · {area['name']} · 独立实体板"
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.points,[],self.faces)
        mesh.update()
        if mesh.validate(verbose=False):
            raise ValueError(f"R12 路面实体拓扑不合格 {area['id']}")
        for key in self.palette:
            mesh.materials.append(bpy.data.materials[key])
        mesh.polygons.foreach_set("material_index",np.asarray(self.face_mat,dtype=np.int32))
        for name,value,kind,dtype in (("r12_road_unit",self.ids,"INT",np.int32),
                                      ("r12_road_edging",self.roles,"INT",np.int32),
                                      (TONE,self.variation,"FLOAT",np.float32)):
            attr=mesh.attributes.new(name,kind,"FACE")
            attr.data.foreach_set("value",np.asarray(value,dtype=dtype))
        _set_uv(mesh,np.asarray(self.points),0.)
        ob=bpy.data.objects.new(mesh.name,mesh)
        collection.objects.link(ob)
        ob["component_id"]="R12/ROAD/"+area["id"]
        ob["part_id"]="SYSU-SC-R12-SONGYUAN-ROAD"
        ob["geometry_revision"]=REVISION
        ob["source_status"]="photo_estimated_surface_plan_and_inferred_thickness"
        ob["units"]=self.total
        return ob


def shoe_holes(scene,support):
    completed=[]
    target="R10.GARDEN.songtao.north.drain."
    for obj in scene.objects:
        key,_,_=keys(obj)
        if not visible(obj) or not key.startswith(target):
            continue
        dark=next(i for i,slot in enumerate(obj.material_slots) if slot.material and "围框" in slot.material.name)
        metal=next(i for i,slot in enumerate(obj.material_slots) if slot.material and "铸铁" in slot.material.name)
        ground_ids={i for poly in obj.data.polygons if poly.material_index==dark for i in poly.vertices}
        iron_ids={i for poly in obj.data.polygons if poly.material_index==metal for i in poly.vertices}
        if ground_ids&iron_ids or not ground_ids or not iron_ids:
            raise ValueError(f"保存格栅的围框和通缝结构不符 {key}")
        xyz=world(obj)
        dark_array=np.array(sorted(ground_ids))
        ready=np.array(sorted(iron_ids))
        foot=xyz[dark_array,:2].mean(axis=0)
        old_top=float(xyz[ready,2].max())
        old_recess=float(xyz[dark_array,2].max())
        # Measure the saved road underneath the original rectangular aperture.
        centered=xyz[ready,:2]-foot
        _,basis=np.linalg.eigh(centered.T@centered)
        if np.linalg.det(basis)<0.:
            basis[:,1]*=-1.
        uv=centered@basis
        low,high=uv.min(axis=0),uv.max(axis=0)
        sampled=np.array([(x,y) for x in np.linspace(low[0],high[0],9) for y in np.linspace(low[1],high[1],9)])@basis.T
        reference=[support.tap(p+foot)[0] for p in sampled]
        if any(z is None for z in reference):
            raise ValueError(f"未找到检修盖全幅承托 {key}")
        matrix=np.column_stack((sampled,np.ones(len(sampled))))
        plane=np.linalg.lstsq(matrix,np.asarray(reference),rcond=None)[0]
        original_gap=old_top-np.asarray(reference)
        plane[2]+=float(np.max(reference-matrix@plane))+.0046
        reveal=matrix@plane-reference
        if float(reveal.max())>.026:
            raise ValueError(f"旧检修盖跨度不能安全跟坡贴合 {key} 最大净露 {reveal.max():.4f}")
        local=native(obj.data.vertices,"co",len(obj.data.vertices)*3,np.float32).reshape(-1,3)
        to_local_z=np.linalg.inv(np.asarray(obj.matrix_world,dtype=float)[:3,:3])[:,2]
        relative_xy=xyz[:,:2]-foot
        plane_z=relative_xy@plane[:2]+plane[2]
        local[ready]+=(plane_z[ready]-old_top)[:,None]*to_local_z
        local[dark_array]+=(plane_z[dark_array]-.017-old_recess)[:,None]*to_local_z
        if obj.data.users>1:
            obj.data=obj.data.copy()
        obj.data.vertices.foreach_set("co",local.ravel())
        obj.data.update()
        for index,kind in ((dark,"well"),(metal,"iron")):
            slot=obj.material_slots[index]
            slot.link="OBJECT"
            slot.material=material(kind)

        # Keep the four closed stone collars just outside the real iron opening.
        margin=.0055
        width=.033
        a,b=low-margin
        c,d=high+margin
        strips=[(a-width,b-width,c+width,b),(a-width,d,c+width,d+width),
                (a-width,b,a,d),(c,b,c+width,d)]
        strips=[(np.array([[a,b],[c,b],[c,d],[a,d]])@basis.T+foot) for a,b,c,d in strips]
        completed.append(({"fixture_id":key,"center_xy_m":foot.tolist(),"old_iron_top_z_m":old_top,
                           "new_iron_plane_at_center_z_m":float(plane[2]),"existing_recess_top_before_m":old_recess,
                           "lower_bed_at_center_z_m":float(plane[2]-.017),"existing_support_slope_xy":plane[:2].tolist(),
                           "old_iron_relative_to_support_m":[float(original_gap.min()),float(original_gap.max())],
                           "cover_clearance_to_paving_base_m":[float(reveal.min()),float(reveal.max())],
                           "role":"R11 iron slots and plan position retained; frame and bedding follow the saved grade"},strips))
    if len(completed)!=2:
        raise ValueError("R12 需要两处原北广场有证据检修盖。")
    return completed


def asphalt(scene):
    touched=[]
    for ob in scene.objects:
        if not visible(ob) or "source_surface_code" not in ob.data.attributes:
            continue
        stamps=[]
        for i,slot in enumerate(ob.material_slots):
            if slot.material and slot.material.name==OLD_ASPHALT:
                slot.link="OBJECT"
                slot.material=material("asphalt")
                stamps.append(i)
        if stamps:
            indexes=native(ob.data.polygons,"material_index",len(ob.data.polygons),np.int32)
            used=int(np.isin(indexes,stamps).sum())
            if used:
                touched.append({"id":keys(ob)[0],"asphalt_faces":used,"finish":material("asphalt").name})
    return touched


def clear_road_grass(scene):
    paved=[o for o in scene.objects if visible(o) and keys(o)[0].startswith("R12/ROAD/")]
    edits=[]
    if paved:
        for obj,keep,mode,row in find_covered_grass(scene,paved):
            if mode=="scatter_roots":
                if obj.data.users>1:
                    obj.data=obj.data.copy()
                obj.data.attributes["gc_keep"].data.foreach_set("value",keep)
                obj.data.update()
            else:
                _remove_blades(obj,keep)
            edits.append(row)
    return edits


def apply(scene):
    """Attach the selective R12 road detail, retaining source grades and all R11 solids."""
    if scene.get("r12_road_revision")==REVISION:
        return json.loads(scene["r12_road_receipt"])
    old_count=sum(int(o.get("units",0)) for o in scene.objects if visible(o) and keys(o)[0].startswith("R11/PAVING/"))
    if old_count!=4410:
        raise ValueError(f"R12 输入必须保有原 4410 个实体 R11 铺石，当前 {old_count}")
    with gzip.open(HERE/"分块路面落位.json.gz","rt",encoding="utf-8") as f:
        plan=json.load(f)
    support=Support(scene)
    compiled=[]
    for area in plan["areas"]:
        out=SlabBatch()
        positions=[]
        skip=Counter()
        skipped=[]
        for cell in area["cells"]:
            poly=np.asarray(cell["xy"],dtype=float)
            panes,reason=fit(poly,support,area["codes"])
            if reason:
                skip[reason]+=1
                if len(skipped)<24:
                    skipped.append({"xy_m":poly.mean(axis=0).tolist(),"reason":reason})
            for piece in panes:
                positions.append(out.add_unit(piece,cell["material"],cell["edge"]))
        if not positions or sum(skip.values())>len(area["cells"])*.06:
            raise ValueError(f"路面有过多核验不符的承托 {area['id']} {dict(skip)}")
        reps=np.linspace(0,len(positions)-1,min(64,len(positions)),dtype=int)
        report={"id":area["id"],"name":area["name"],"planned_cells":len(area["cells"]),"units":out.total,
                "edge_units":sum(x["edge"] for x in positions),"skipped":dict(skip),"skipped_examples":skipped,
                "scene_plan_area_m2":area["candidate_area_m2"],"max_initial_top_reveal_m":max(x["max_reveal_m"] for x in positions),
                "control_points":[positions[i] for i in reps]}
        compiled.append((area,out,report))

    group=bpy.data.collections.new("R12 · 现场道路与广场分块")
    scene.collection.children.link(group)
    built=[]
    for area,out,report in compiled:
        item=out.link(group,area)
        report["object"]=item.name
        report["component_id"]=item["component_id"]
        built.append(item)
    drainage=[]
    for i,(record,strips) in enumerate(shoe_holes(scene,support),1):
        out=SlabBatch()
        controls=[]
        for polygon in strips:
            center=polygon.mean(axis=0)
            _,source=support.tap(center)
            parts,reason=fit(polygon,support,(source,))
            if reason:
                raise ValueError(f"格栅座石接地不足 {record['fixture_id']} {reason}")
            for piece in parts:
                controls.append(out.add_unit(piece,"collar",True))
        item=out.link(group,{"id":f"D0{i}","name":f"北广场格栅{i}周边接石"})
        record["collar_component_id"]=item["component_id"]
        record["control_points"]=controls
        drainage.append(record)
    bpy.context.view_layer.update()
    receipt={"revision":REVISION,"input_scene_sha256":plan["input_scene_sha256"],
            "retained_existing_r11_solid_stones":old_count,"visible_support":support.carrier_ids,
            "sections":[r[2] for r in compiled],"existing_recessed_drainage":drainage,
            "grass_roots_inside_new_road_units":clear_road_grass(scene),
            "existing_asphalt_pbr":asphalt(scene),"construction_state":"existing grades, shot-referenced material types and inferred relative grain / joint dimensions"}
    scene["r12_road_revision"]=REVISION
    scene["r12_road_receipt"]=json.dumps(receipt,ensure_ascii=False,allow_nan=False,separators=(",",":"))
    return receipt
