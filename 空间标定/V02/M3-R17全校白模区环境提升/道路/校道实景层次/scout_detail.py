"""Survey windows cut from the frozen whole-campus circulation graph."""

import shapely as sh
from shapely.geometry import box,mapping,shape
from shapely.ops import substring

from road_detail_data import EINDEX,FROZEN,FOOTING,HERE,SCOUT,read,write


STUDIES=[
    {"id":"YX-S","road":"way/539998327","from_m":168,"to_m":252,"display_width":8.5,
     "place":"逸仙路南段内侧，怀士堂以南","treatment":"large_granite","source":"YIXIAN-2022"},
    {"id":"YX-E","road":"way/300949482","from_m":1018,"to_m":1092,"display_width":4.,
     "place":"逸仙路东线，图书馆至数学楼","treatment":"pedestrian_granite","source":"YIXIAN-2022"},
    {"id":"YX-D","road":"way/539998327","from_m":24,"to_m":96,"display_width":8.5,
     "place":"逸仙路南段已有嵌入式排水口","treatment":"existing_drains","source":"YIXIAN-2022"},
    {"id":"YD-L","road":"way/301016542","from_m":118,"to_m":198,"display_width":5.,
     "place":"园东路，湖东与亲新广场南转口","treatment":"asphalt","source":"YUANDONG-2024"},
    {"id":"LN-E","road":"way/301016481","from_m":483,"to_m":580,"display_width":5.,
     "place":"岭南路东段，马丁堂东侧向园东路延伸","treatment":"mixed_granite","source":"LINGNAN-2019"},
    {"id":"KL-H","road":"way/301016547","from_m":46,"to_m":145,"display_width":5.,
     "place":"康乐路东段，工会至校医院一带","treatment":"concrete","source":"KANGLE-2020"},
]


def overlaps(roi,record):
    l,h=record["bounds"]
    if l[0]==h[0] or l[1]==h[1]:
        return roi.distance(box(l[0],l[1],h[0]+.001,h[1]+.001))<.15
    return roi.intersects(box(l[0],l[1],h[0],h[1]))


def scout():
    frozen=read(FROZEN)
    roads={r["osm_id"]:r for r in frozen["roads"]}
    index=read(EINDEX)
    rois=[]
    pack=[]
    for study in STUDIES:
        route=shape(roads[study["road"]]["geometry_local"])
        edge=substring(route,study["from_m"],study["to_m"])
        roi=edge.buffer(17.,cap_style="flat")
        rois.append(roi)
        pack.append(dict(study,control=mapping(edge),roi=mapping(roi),
                         bounds=list(roi.bounds),full_road_length_m=round(route.length,3)))
    union=sh.union_all(rois)
    index=[r for r in index if r["kind"]=="MESH" and overlaps(union,r) and r["visible"]]
    selected=[]
    for row in index:
        obj,role=row["id"],row["properties"].get("environment_role")
        hints=("terrain","road","路缘","铺面","道口","桥","岸","场地","drain","granite","stripe","curb")
        if obj.startswith(("CAMPUS/TERRAIN","CAMPUS/OPEN","R17/","SYSU-SC/")) or role or any(
            label in (row["name"]+" "+obj).lower() for label in hints
        ):
            if role!="canopy_context_inferred_points" and "/CANOPY/" not in obj:
                selected.append(row)
    near_roads=[r for r in roads.values() if shape(r["geometry_local"]).intersects(union)]
    read_points=read(FOOTING)
    feature_ref=[]
    for r in read_points.get("objects",[]):
        if not isinstance(r,dict):continue
        data=json_road_feature(r,union)
        if data:feature_ref.append(data)
    write(SCOUT,{"studies":pack,"candidate_names":selected,"other_roads":near_roads,
                 "site_objects":feature_ref})
    print("R17.1 ROAD WINDOWS",[(r["id"],[round(x,1) for x in r["bounds"]]) for r in pack],
          "markers",len(selected),"crossroads",len(near_roads),flush=True)


def json_road_feature(r,union):
    v=r.get("point") or r.get("anchor") or r.get("xyz") or r.get("center")
    if not isinstance(v,(list,tuple)) or len(v)<2:return None
    if union.intersects(sh.Point(v[:2])):
        return {k:r[k] for k in ("id","component_id","name","kind","point","anchor","xyz","center") if k in r}
    return None


if __name__=="__main__":
    scout()
