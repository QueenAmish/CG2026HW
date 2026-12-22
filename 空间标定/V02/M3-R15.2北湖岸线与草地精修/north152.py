"""Position the foreground garden entrance and canopy groups visible below the high arch."""
import math
import numpy as np
import bpy

from site152 import DATA, read
from terrain152 import collection, make_mesh, stamp


def silhouette(col,floor,by):
    plan=read(DATA/"北端近景判读.json")
    ref={o.get("component_id"):o for o in by.values() if o.type=="EMPTY"}
    edits=[]
    for item in plan["crown_edits"]:
        root=ref[item["id"]]
        hit=floor.sample(*item["xy"])
        if hit is None: raise ValueError(item["id"])
        root.location=(*item["xy"],hit[0])
        root.scale=(item["scale_xy"],item["scale_xy"],item["scale_z"])
        root["display_height_m"]=item["height"]
        root["target_crown_radii_m"]=item["radii_m"]
        root["r152_basis"]="height and width estimated from paired view of near garden and stone arch"
        edits.append({"id":item["id"],"xyz":list(root.location),"height_m":item["height"]})
    family=("R151/LANDSCAPE/TREE/035","R151/LANDSCAPE/TREE/137","R151/LANDSCAPE/TREE/140")
    for i,item in enumerate(plan["low_canopy"]):
        template=ref[family[i%len(family)]]
        h=floor.sample(*item["xy"])
        r=bpy.data.objects.new(item["id"],None);col.objects.link(r)
        stamp(r,item["id"])
        r.empty_display_size=.18
        r.location=(*item["xy"],h[0])
        r["display_height_m"]=item["height"]
        r["target_crown_radii_m"]=[item["radius"],item["radius"]*.94]
        h0=template["display_height_m"]/template.scale.z
        r0=max(template["target_crown_radii_m"])/template.scale.x
        r.rotation_euler.z=(i+1)*1.17
        for src in template.children:
            dup=src.copy()
            dup.name=item["id"]+" "+src.get("component_id","").split("/")[-1]
            col.objects.link(dup)
            dup.parent=r
            dup.location=(0,0,0)
            dup.scale=(item["radius"]/r0,item["radius"]*.94/r0,item["height"]/h0)
            stamp(dup,item["id"]+"/"+src["component_id"].split("/")[-1])
        edits.append({"id":item["id"],"xyz":list(r.location),"height_m":item["height"]})
    return edits


def piers(col,floor,rock):
    plan=read(DATA/"北端近景判读.json")
    ex=np.array([.9808,-.1952]);ex/=np.linalg.norm(ex)
    ey=np.array([-ex[1],ex[0]])
    result=[]
    def make_ring(xy,z,rx,ry,chamfer):
        return [(*list(xy+ex*a+ey*b),z) for a,b in [
            (-rx+chamfer,-ry),(rx-chamfer,-ry),(rx,-ry+chamfer),(rx,ry-chamfer),
            (rx-chamfer,ry),(-rx+chamfer,ry),(-rx,ry-chamfer),(-rx,-ry+chamfer)]]
    def pier_piece(key,xy,sequence):
        verts=[];faces=[];mats=[]
        for z,rx,ry,bevel,mat in sequence:
            verts.extend(make_ring(xy,z,rx,ry,bevel))
        faces.append(tuple(range(8))[::-1]);mats.append(sequence[0][-1])
        for j in range(len(sequence)-1):
            for i in range(8):
                a=i+8*j;b=(i+1)%8+8*j
                faces.append((a,b,b+8,a+8));mats.append(sequence[j][-1])
        start=(len(sequence)-1)*8
        faces.append(tuple(range(start,start+8)));mats.append(sequence[-1][-1])
        o=bpy.data.objects.new(key,make_mesh(key,verts,faces,rock,mats));col.objects.link(o);stamp(o,key)
        o["source_record_id"]="SYSU north-facing photograph and FERM Kaifeng photograph; OSM entrance node/9223895764"
        return o
    for i,item in enumerate(plan["piers"],1):
        xy=np.array(item["xy"])
        base=floor.sample(*xy)
        if base is None: raise ValueError(item)
        z=base[0];top=item["visible_cap_z_m"]
        stations=[(z-.07,.72,.64,.055,1),(z+.15,.72,.64,.055,2),(z+.22,.65,.59,.05,1),
                  (z+.34,.64,.59,.05,0),(z+.39,.54,.50,.032,0),
                  (top-.53,.54,.50,.032,0),(top-.48,.59,.54,.038,1),
                  (top-.36,.60,.55,.04,2),(top-.32,.65,.59,.044,1),
                  (top-.23,.68,.62,.045,2),(top-.18,.76,.68,.06,2),
                  (top-.12,.77,.69,.06,2),(top,.66,.60,.05,2)]
        key=f"R152/NORTH/FOREGROUND-PIER/{i:02}"
        pier_piece(key,xy,stations)
        result.append({"id":key,"xyz":[*item["xy"],z],"top":top})
    # The hotel photo also shows a low stone plinth and open metalwork beyond the outside posts.
    # Both photographed central gaps stay available for pedestrians.
    for j,(end,side) in enumerate(((result[0],-1),(result[-1],1)),1):
        a=np.asarray(end["xyz"][:2]);b=a+ex*side*5.35
        p=(a+b)*.5
        za=floor.sample(*a)[0];zb=floor.sample(*b)[0]
        z=min(za,zb)
        pier_piece(f"R152/NORTH/OUTER-SCREEN/{j}/BASE",p,[(z-.06,2.68,.25,.052,1),(z+.37,2.68,.25,.052,1),
                                         (z+.42,2.72,.29,.056,2),(z+.48,2.70,.27,.03,2)])
        for t in np.arange(.52,5.18,.22):
            xy=a+ex*side*t
            pier_piece(f"R152/NORTH/OUTER-SCREEN/{j}/BAR-{round(t*100):03}",xy,[(z+.46,.021,.029,.006,3),(z+2.02,.021,.029,.006,3)])
        for k,h in enumerate((.64,1.84,2.02)):
            pier_piece(f"R152/NORTH/OUTER-SCREEN/{j}/RAIL-{k}",p,[(z+h,2.64,.030,.006,3),(z+h+.05,2.64,.030,.006,3)])
    return result


def apply(scene,floor,by,pier_mats):
    col=collection(scene,"R15.2 · 北湖远端花园与石柱")
    return {"canopy":silhouette(col,floor,by),"garden_piers":piers(col,floor,pier_mats)}
