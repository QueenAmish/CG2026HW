"""Verify the reopened turf and meadow node graph against the physically visible R12 terrain."""
import bpy,numpy as np
from pathlib import Path
import sys
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *
from colour import TITLE,TINT,AGING,LIGHT,LIVE,DEFAULT
from site_support import Surface, component


def read_attribute(mesh,name,channel,n,kind):
    array=np.empty(len(mesh.vertices)*n,kind)
    mesh.attributes[name].data.foreach_get(channel,array)
    return array.reshape(-1,n) if n!=1 else array


def main():
    info=load(ROOT/"复核/装配记录.json")
    sha=digest(FINAL)
    assert digest(SOURCE)==info["baseline"]==PIN and sha==info["scene"]
    bpy.ops.wm.open_mainfile(filepath=str(FINAL),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    assert s.unit_settings.scale_length==1 and not bpy.data.libraries
    assert not any(i.type=="IMAGE" and i.source=="FILE" and not i.packed_file for i in bpy.data.images)
    tree=bpy.data.node_groups[TITLE]
    assert len(tree.animation_data.drivers)==5
    assert all(d.driver.is_valid and d.driver.is_simple_expression for d in tree.animation_data.drivers)
    palette=[]
    for item in bpy.data.materials:
        if item.get("r13_palette")==TITLE:
            assert item.node_tree.nodes["R13_SHARED_SWATCH"].node_tree==tree
            palette.append(item.name)
    assert len(palette)==5
    assert max(abs(np.array(s[TINT])-LIVE))<1.e-6 and abs(s[AGING]-DEFAULT)<1.e-6
    assert abs(s[LIGHT]-1.)<1.e-6
    proof={"scene":sha,"previous":PIN,"current_palette":palette,"lib_count":len(bpy.data.libraries),
           "images":sum(bool(i.packed_file)for i in bpy.data.images),"layers":[]}
    layout=np.load(ROOT/"复核/短草布局.npz")
    ground=[Surface(o,True) for o in s.objects if not o.hide_render and o.type=='MESH'
                 and o.data.attributes.get("source_surface_code") is not None]
    north=next(o for o in s.objects if component(o)=="R11.SHORE.north.regraded-legacy-earth")
    ground.append(Surface(north,False,31))
    rng=np.random.default_rng(40567)
    for row in info['turf']['swards']:
        key=row['id'].split('/')[-1]
        object_=next(o for o in s.objects if component(o)==row["id"])
        assert not object_.hide_render
        mesh=object_.data
        pts=np.empty(len(mesh.vertices)*3,np.float32)
        mesh.vertices.foreach_get("co",pts);pts=pts.reshape(-1,3)
        indices=read_attribute(mesh,"patch_index","value",1,np.int32)
        scales=read_attribute(mesh,"patch_scale","vector",3,np.float32)
        rpy=read_attribute(mesh,"patch_rpy","vector",3,np.float32)
        for a,n in ((pts,'xyz'),(indices,'index'),(scales,'scale'),(rpy,'rotation')):
            assert np.array_equal(a,layout[key+"_"+n]),(key,n)
        group=object_.modifiers[0].node_group
        inst=next(n for n in group.nodes if n.type=="INSTANCE_ON_POINTS")
        assert inst.inputs['Selection'].is_linked and inst.inputs['Instance Index'].is_linked
        lib=next(n for n in group.nodes if n.type=="COLLECTION_INFO").inputs['Collection'].default_value
        blades=[];width=[];height=[]
        for num,proto in enumerate(lib.objects):
            assert proto['variant_number']==num
            data=proto.data
            count=int(data['blades'])
            assert len(data.vertices)==count*12 and len(data.polygons)==count*11
            edges=np.empty(len(data.loops),np.int32)
            data.loops.foreach_get("edge_index",edges)
            assert np.all(np.bincount(edges,minlength=len(data.edges))==2)
            xyz=np.empty(len(data.vertices)*3,np.float32)
            data.vertices.foreach_get("co",xyz)
            xyz=xyz.reshape(-1,4,3,3)
            width.extend((np.linalg.norm(xyz[:,1,1,:2]-xyz[:,1,0,:2],axis=1)*1000.).tolist())
            height.extend((xyz[:,3,:,2].mean(axis=1)*1000.).tolist())
            blades.append(count)
        total=int(np.array(blades)[indices].sum())
        assert total==row['blades']
        # Probe actual leaf bases, including the asymmetric edge patches.
        from mathutils import Euler
        missed=[];wrong=[];gaps=[];heights=[]
        for i in rng.choice(len(pts),min(len(pts),3500),replace=False):
            item=lib.objects[int(indices[i])]
            j=int(rng.integers(item.data['blades']))*12
            co=(item.data.vertices[j].co+item.data.vertices[j+1].co)/2.
            tip=(item.data.vertices[j+9].co+item.data.vertices[j+10].co)/2.
            mat=Euler(rpy[i].tolist()).to_matrix()
            foot=Vector(pts[i])+mat@(co*Vector(scales[i]))
            top=Vector(pts[i])+mat@(tip*Vector(scales[i]))
            hits=[r for g in ground if (r:=g.below(foot.x,foot.y)) is not None]
            if not hits:
                missed.append(int(i));continue
            h,n,code,which=max(hits,key=lambda row:row[0])
            if code not in SOIL:wrong.append((int(i),int(code)))
            gaps.append(foot.z-h);heights.append(top.z-h)
        gross=[x for x in gaps if x>.006 or x<-.033]
        rec={"layer":key,"prototypes":len(blades),"patches":len(pts),"blades":total,
             "leaf_width_p05_50_95_mm":np.percentile(width,[5,50,95]).tolist(),
             "sampled_roots":len(gaps)+len(missed),"missed":missed,"non_soil":wrong,
             "root_gap_outside_threshold":len(gross),"root_dz_range_m":[float(min(gaps)),float(max(gaps))],
             "actual_tip_height_p05_50_95_mm":np.percentile(np.array(heights)*1000,[5,50,95]).tolist()}
        proof["layers"].append(rec)
        print("READ",key,total,len(missed),len(wrong),len(gross),rec["root_dz_range_m"],flush=True)
    proof["total_blades"]=sum(q["blades"]for q in proof["layers"])
    proof["sample_count"]=sum(q["sampled_roots"] for q in proof["layers"])
    proof["irregular"]=sum(len(q["missed"])+len(q["non_soil"])+q["root_gap_outside_threshold"] for q in proof["layers"])
    proof["same_layout"]=True
    proof["unchanged_source"]=digest(SOURCE)==PIN
    assert proof["total_blades"]==load(ROOT/"复核/覆盖统计.json")["total_blades"]
    assert digest(FINAL)==sha
    save(ROOT/"复核/草层实际回读.json",proof)
    print("TURF REOPENED",proof["total_blades"],proof["sample_count"],proof["irregular"],flush=True)
    if proof["irregular"]:raise ValueError("边缘根脚需复查")

if __name__=="__main__":main()
