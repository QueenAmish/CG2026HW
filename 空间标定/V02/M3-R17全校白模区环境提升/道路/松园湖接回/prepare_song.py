"""Read existing object indexes without opening either full Blender scene."""

from collections import Counter
import re

from song_common import (BOUNDS, CATALOGUE, LAKE, PARTS, PLAZA, R162, R17, R2_BASE, WHITE_BASE, read, sha, write)


GARDEN=re.compile(r"R10.GARDEN|R11.*(?:SHORE|PLAZA|ROAD|PAVING)|R12.386.lake|R12.*(?:ROAD|PLAZA|SHORE)|R14.*(?:ROAD|PLAZA|SHORE)|"
                  r"R162/.*(?:SONG|SHORE|STAIR|STEP)|R16.2.*(?:SONG|SHORE|STAIR|STEP)|湖岸|湖亭|水景|松园湖|踏步|松涛园路|松涛园北广场",re.I)


def hit(row,rect=BOUNDS):
    from song_common import overlaps
    return "min" in row and "max" in row and overlaps(row["min"],row["max"],rect)


def pick():
    old=read(R162/"工作"/"全景索引.json")
    older_sites=read(R162/"工作"/"地表索引.json")
    current=read(R17/"工作"/"环境构件索引.json.gz")
    surfaces=[]
    for obj in current:
        if obj["kind"]!="MESH" or not overlaps_record(obj):
            continue
        surfaces.append({k:obj[k] for k in ("id","name","visible","group","bounds","vertices","faces","attributes","materials")})
    old_site=[]; old_buildings=[]; old_plants=[]
    for obj in old:
        if not obj["active"] or not hit(obj) or not obj.get("faces"):
            continue
        tag=" / ".join(str(obj.get(k,"")) for k in ("id","name","collection","role"))
        if GARDEN.search(tag):
            old_site.append(obj)
        elif (part:=obj.get("part")) and str(part).rsplit("-",1)[-1] in PARTS:
            if obj["min"][2]<13 and re.search("porch|stair|base|脚|基|墙脚|台阶|steps|plaza|court|landing|threshold",tag,re.I):
                old_buildings.append(obj)
        if re.search(r"(?:tree|grass|canopy|turf|foliage|树根|草毡)",tag,re.I) and (hit(obj,LAKE) or hit(obj,PLAZA)):
            old_plants.append(obj)
    plan={"discovery_rectangle":BOUNDS,"inspection_lake":LAKE,"inspection_plaza":PLAZA,
          "references":[{"path":str(q.relative_to(R17)),"size":q.stat().st_size,"sha256":sha(q)} for q in (WHITE_BASE,R2_BASE)],
          "r17_environment":surfaces,"legacy_civic_and_lake":old_site,"legacy_support_candidates":old_buildings,
          "legacy_plant_objects":old_plants,"legacy_surface_sources":older_sites}
    write(CATALOGUE,plan)
    print("R17 environments",len(surfaces),"old civic",len(old_site),"old thresholds",len(old_buildings),"old vegetation",len(old_plants))
    print("Legacy object collections",Counter(row["collection"] for row in old_site).most_common(30))


def overlaps_record(obj):
    from song_common import overlaps
    return overlaps(obj["bounds"][0],obj["bounds"][1])


if __name__=="__main__":
    pick()
