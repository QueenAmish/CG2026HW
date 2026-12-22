"""Select the accepted outside geometry by stable ID and surveyed extent."""

from collections import Counter
import math

from north_common import (ARCH, CITY, DECK, NATIVE, PAVING, APPROACH, HERE, R15, R09, R17, R162,
                          SELECTION, TAG, WORK, local_relative, fingerprint, put, read)


SITE_ID = "R15/NORTH/SOUTH-R07-PLANTING-EDGES"
GEOMETRY_RECORD = R162 / "工作" / "全景索引.json"
TREE_RECORD = R162 / "工作" / "乔木索引.json"
MAP = R09 / "冻结空间索引.json"
PROTECT_LINKS = {CITY+"GROUND/link_292244584", CITY+"GROUND/link_292244585", CITY+"GROUND/link_292244586"}
GROUND = {CITY+"GROUND/city_ground", CITY+"GROUND/CAMPUS-WEST-COLLAR", NATIVE}
STONES = {PAVING, APPROACH, SITE_ID}
TREE_TARGETS = [(80,712),(99,700),(112,728),(137,725),(150,704),(170,725),
                (210,725),(227,700),(247,737),(280,726),(297,744),(314,751)]


def build():
    WORK.mkdir(exist_ok=True)
    records=read(GEOMETRY_RECORD)
    by_id={r["id"]:r for r in records if r.get("active") and r.get("min")}
    approved=[]
    for key,row in by_id.items():
        if key.startswith(ARCH):
            role="gate"
        elif key in STONES or key==DECK:
            role="forecourt"
        elif key.startswith(CITY):
            role="waterfront" if row["collection"].startswith("R15 · 滨江上盖") else "street"
        elif key==NATIVE:
            role="forecourt"
        else:
            continue
        cut="deck" if key==DECK else "units" if key in STONES else "ground" if key in GROUND else "road_solid" if key in PROTECT_LINKS else None
        if key==CITY+"GROUND/pearl_water":
            role="waterfront"
        approved.append({"id":key,"name":row["name"],"group":role,"cut":cut,
                         "source_faces":row["faces"],"bounds":[row["min"],row["max"]]})
    assert len([r for r in approved if r["group"]=="gate"])==71
    assert len([r for r in approved if r["id"].endswith("/inscription")])==2
    available=by_id
    tree_candidates=[r for r in read(TREE_RECORD) if r.get("id","").startswith("R151")
                     and 660<=r["root"][1]<=771 and 50<=r["root"][0]<=340]
    roots=[]
    for x,y in TREE_TARGETS[:9]:
        found=[r for r in tree_candidates if r["id"] not in roots and
               math.dist((x,y),r["root"][:2])<24 and
               all(math.dist(r["root"][:2],v["root"][:2])>5 for v in tree_candidates if v["id"] in roots)]
        if not found:
            continue
        tree=min(found,key=lambda row:math.dist((x,y),row["root"][:2]))
        roots.append(tree["id"])
        for name in tree["children"]:
            row=available.get(name)
            if row is None:
                continue
            root,kind=name.rsplit("/",1)
            suffix={"WOOD":"枝干","FRONDS":"羽状叶","LEAVES":"实体阔叶枝","EVERGREEN-CROWN":"常绿树冠实体末枝"}.get(kind)
            archived_name=root+" "+suffix if suffix else row["name"]
            approved.append({"id":row["id"],"name":archived_name,"group":"planting","cut":None,
                             "source_faces":row["faces"],"bounds":[row["min"],row["max"]],"root":tree["root"]})
    gate=read(R15/"北门"/"广场四周接口.json")
    p=read(MAP)
    way=next(r for r in p["roads"] if r["osm_id"]=="way/999069195")
    inventories=read(R17/"工作"/"环境构件索引.json.gz")
    targets=[]
    for row in inventories:
        bounds=row.get("bounds")
        key=row.get("id","")
        if not (row.get("kind")=="MESH" and bounds and key.startswith("CAMPUS/TERRAIN/")):
            continue
        if bounds[1][1]<625. or bounds[0][0]>=335. or bounds[1][0]<=63.:
            continue
        targets.append({"id":key,"name":row["name"],"bounds":bounds})
    assert targets
    result={"north_gate_xy_m":[187.9,714.65],"campus_gate_world_xyz_m":gate["road_interface_xyz_m"][1],
            "boundary_nominal":p["terrain_clip_local_xy"],"transition_way":way["geometry_local"],
            "outside_retained_y_extent_m":[616.,851.],"preserve_interior_lake_boundary_below_y_m":630.,
            "matching_target_names":targets,"objects":approved,"selected_tree_sources":roots,
            "source_fingerprints":[{"path":local_relative(i),"sha256":fingerprint(i)} for i in (GEOMETRY_RECORD,TREE_RECORD,MAP)],
            "faces_before_cropping":sum(q["source_faces"] for q in approved)}
    put(SELECTION,result)
    print("North Gate capture",len(approved),result["faces_before_cropping"],dict(Counter(r["group"] for r in approved)),len(targets),flush=True)


if __name__=="__main__":
    build()
