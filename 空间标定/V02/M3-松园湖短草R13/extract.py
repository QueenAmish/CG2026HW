"""Extract existing ground triangles and all real hardscape, wet and structure exclusions."""
from pathlib import Path
import sys
import bpy,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from settings import *
from site_support import is_hard,world_vertices,triangles,material_indices,component


def main():
    if digest(SOURCE)!=PIN:raise RuntimeError("R12 来源不符")
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    top=[];codes=[];hard=[];profiles=[];damp=[];roots=[];labels=[];retired=[]
    for o in sc.objects:
        if o.hide_render:continue
        cid=component(o)
        if o.type=="EMPTY" and (o.name.startswith(("R10-T-","R10-U-","R10-BUFFER","R11-PL-SA-")) or o.get("r12_feet_radius_m") is not None):
            if not any(child.type=="MESH" and not child.hide_render for child in o.children):continue
            x,y,z=o.matrix_world.translation
            height=float(o.get("height_m",8.))
            if height<2.:continue
            roots.append((x,y,float(o.get("dbh_m",.38)),height))
        if o.type!="MESH" or not len(o.data.polygons):
            if cid.startswith(("R10.COVER.","R11.PLANTS.TURF.")):retired.append(cid)
            continue
        if cid.startswith("R10.GARDEN.plants."):retired.append(cid)
        m=o.data
        if m.attributes.get("source_surface_code") is not None:
            pos=world_vertices(o)
            f=triangles(o)
            ids=material_indices(o,m.attributes["source_surface_code"].data)
            top.append(pos[f]);codes.append(ids)
            profiles.append({"id":cid,"faces":len(f),"materials":[s.name for s in o.material_slots]})
            continue
        if cid=="R10/LAKE/BED":
            damp.append(world_vertices(o)[triangles(o),:2])
            continue
        if cid.startswith("R11.SHORE.north.regraded-legacy-earth"):
            pts=world_vertices(o)[triangles(o)]
            norm=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
            usable=norm[:,2]>.000001
            top.append(pts[usable]);codes.append(np.full(usable.sum(),31))
            continue
        if cid.startswith("R11.SHORE.soft."):
            hard.append(world_vertices(o)[triangles(o),:2])
            continue
        if is_hard(o) or cid.startswith(("CAMPUS/PAVE/","R10/GARDEN/COURT-BED/", "court.planting_bed.",
                "R11/INNER386/","R10/INNER386/水洗石","R10/INNER386/踏石","site-north-plaza-bollards",
                "R11.359.arcade.pier","R10.GARDEN.songtao.","R11.359.basement.perimeter","R11.STREET.CURB")) or (
                cid in {"slab.L1.main","l1-slab","slab-L1","basement-structure"}):
            poly=world_vertices(o)[triangles(o)]
            if len(poly)==0:continue
            p=poly[:,:,:2];a=p[:,1]-p[:,0];b=p[:,2]-p[:,0]
            mask=(np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])>1.e-8)&(poly[:,:,2].min(axis=1)<18)
            if np.any(mask):
                hard.append(p[mask]);labels.append((cid,int(mask.sum())))
    # Only exclude real building interiors. Keep the 386 open court using the actual perforated slab.
    buildings=[]
    for row in load(R11.parent/"M3-核心区步行接合R09/冻结空间索引.json")["mass_outlines"]:
        if row["part_id"].endswith(("000277","000002","000274","000278")):
            buildings.append(row["shape"])
    np.savez_compressed(ROOT/"工作/短草承托.npz",ground=np.vstack(top),codes=np.concatenate(codes),
                        obstacles=np.vstack(hard),lake=np.vstack(damp),roots=np.asarray(roots))
    data={"sha256":PIN,"surfaces":profiles,"hard":labels,"buildings":buildings,"trees":len(roots),"old_grass":retired}
    save(ROOT/"复核/原承托.json",data)
    print("SURFACES",[(r['id'],r['faces'])for r in profiles],"HARD",len(labels),len(np.vstack(hard)),"TREES",len(roots),"OLD",retired)
if __name__=="__main__":main()
