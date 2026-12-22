"""Clear only the six measured inner lift cavities in the already merged public carrier."""

from collections import defaultdict
import json
import sys

sys.dont_write_bytecode=True
from audit113 import CODE,HERE,SPACE,Coordinates,Surface,coords,polygons,read,sha
from compile113 import plane,level_at
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,mapping

ACTIVE=SPACE/"合并后回读"
SCENE="216fc46985abd9df67610d972bf0582e9b3191a76bd317d99af87100ffe0e218"
TILE=ACTIVE/"场地005.npz"
OUT=HERE/"000113-六井裁接216fc469.npz"
DETAIL=HERE/"六井世界限界与清查.json"


def zones(frame,source):
    result=[]
    for row in source["shafts"]:
        sign=row["direction_sign"]
        door_faces=[p[0] for level in row["doorplanes_and_wall_probes"] for p in level["door_leaf_inner_samples"]]
        inside_door=min(door_faces) if sign==1 else max(door_faces)
        back_faces=[p["back_wall_inner"][0] for p in row["doorplanes_and_wall_probes"]]
        inside_back=max(back_faces) if sign==1 else min(back_faces)
        # Laps 3 mm into the door leaf and 6 mm into concrete. There are no vertical public-soil return faces.
        clip_door=inside_door+sign*.003
        clip_back=inside_back-sign*.006
        lower=max(probe["lower_side_inner"][1] for probe in row["doorplanes_and_wall_probes"])-.006
        upper=min(probe["upper_side_inner"][1] for probe in row["doorplanes_and_wall_probes"])+.006
        left,right=sorted((clip_back,clip_door))
        ring=frame.xy(((left,lower),(right,lower),(right,upper),(left,upper)))
        well=Polygon(ring)
        z=row["B2_floor_z"]-.061
        if not row["B2_bottom_z"]+.05<z<row["B2_floor_z"]-.03:
            raise ValueError(f"No actual B2 floor thickness for the shaft target: {row['shaft']}")
        result.append({"name":f"LIFT-{row['shaft']:02d}","which":row["shaft"],"polygon":well,"stop_z":z,
                       "local_bounds_uv":[left,lower,right,upper],"door_leaf_inner_x":inside_door,"door_cut_x":clip_door,
                       "back_wall_inner_x":inside_back,"outward_sign":sign,
                       "outside_door_probe_x":inside_door+sign*.105,"support":row})
    return result


def triangles_of(part):
    if len(part.exterior.coords)==4 and not part.interiors:
        return [part]
    return list(sh.constrained_delaunay_triangles(part).geoms)


def replacement(tris,face_ids,slots,models):
    active=sh.union_all([m["polygon"] for m in models])
    x0,y0,x1,y1=active.bounds
    lo,hi=tris.min(1),tris.max(1)
    n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])[:,2]
    choose=np.flatnonzero((lo[:,0]<=x1)&(hi[:,0]>=x0)&(lo[:,1]<=y1)&(hi[:,1]>=y0)&(n>2e-8))
    old=[]; ids=[]; new=[]; parents=[]; owners=[]; materials=[]
    peak=0.
    for i in choose:
        p=Polygon(tris[i,:,:2])
        if not p.is_valid or p.area<=1e-9:
            continue
        affected=[m for m in models if p.intersects(m["polygon"]) and p.intersection(m["polygon"]).area>1e-9]
        if not affected:
            continue
        pieces=[(g,None) for g in polygons(p.difference(sh.union_all([m["polygon"] for m in affected])))]
        pieces.extend((g,m) for m in affected for g in polygons(p.intersection(m["polygon"])))
        original_plane=plane(tris[i])
        areas=0.
        raw_index=len(old)
        for shape_row,well in pieces:
            for face in triangles_of(shape_row):
                if face.area<=1e-9:
                    continue
                xy=np.asarray(face.exterior.coords[:3],dtype=float)
                z=level_at(xy,original_plane)
                if well:
                    z=np.minimum(z,well["stop_z"])
                result=np.c_[xy,z]
                if np.cross(result[1]-result[0],result[2]-result[0])[2]<0.:
                    result=result[::-1]
                areas+=face.area
                new.append(result);parents.append(raw_index);owners.append(113 if well else 0);materials.append(slots[i])
        diff=abs(areas-p.area)
        if diff>.000004:
            raise ValueError(f"Plan area of original merged terrain face {face_ids[i]} changed by {diff:g} m²")
        peak=max(peak,diff)
        old.append(tris[i]);ids.append(int(face_ids[i]))
    ids=np.asarray(ids,dtype=np.int32);ref=np.asarray(parents,dtype=np.int32)
    if len(set(map(int,ids)))!=len(ids):
        raise ValueError("The current active carrier contains a non-triangular mother polygon in the six-well region")
    return {"raw":np.asarray(old,dtype=float),"ids":ids,"new":np.asarray(new,dtype=float),"indices":ids[ref],
            "owners":np.asarray(owners,dtype=np.int32),"source_triangle":ref,"mat_slots":np.asarray(materials,dtype=np.int32)},peak


def compare(tris,face_ids,patch,models,frame):
    keep=~np.isin(face_ids,patch["ids"])
    names=[KEY for _ in tris]
    original=Surface(tris,names)
    repaired_triangles=np.concatenate((tris[keep],patch["new"]))
    repaired=Surface(repaired_triangles,[KEY]*len(repaired_triangles))
    checks=[]
    for model in models:
        a,c,b,d=model["local_bounds_uv"]
        p=np.asarray([(u,v) for u in np.linspace(a+.016,b-.016,21) for v in np.linspace(c+.016,d-.016,17)])
        points=frame.xy(p)
        now=repaired.read(points)
        if any(not t or t[0][0]>model["stop_z"]+.004 for t in now):
            raise ValueError(f"Terrain remains above the bottom of {model['name']}")
        outside=np.asarray([(model["outside_door_probe_x"],v) for v in np.linspace((c+d)/2.-.48,(c+d)/2.+.48,15)])
        tracks=frame.xy(outside)
        before,after=original.read(tracks),repaired.read(tracks)
        changes=[abs(a[0][0]-b[0][0]) for a,b in zip(before,after,strict=True) if a and b]
        if len(changes)!=len(tracks) or max(changes)>.0002:
            raise ValueError(f"Outside of the actual door changed for {model['name']}")
        checks.append({"scope":model["name"],"no_public_surface_above_B2_floor":len(now),
                       "public_terrain_beyond_actual_door_untouched":len(tracks),"max_passage_terrain_change_m":round(max(changes),7),
                       "world_door_check_xy":coords(tracks),"max_new_terrain_z_m":round(max(t[0][0] for t in now),6)})
    return checks,repaired


KEY="CAMPUS/TERRAIN/-3/-2/0"


def main():
    meta=read(ACTIVE/"场地索引.json")
    if meta["parent"]!=SCENE:
        raise ValueError("The active tile does not belong to the authorized 216fc469 assembly")
    control=read(HERE/"六个原电梯井与门内边.json")
    frame=Coordinates()
    models=zones(frame,control)
    with np.load(TILE) as data:
        tris=data["tri"].astype(float); ids=data["face"]; slots=data["mat"]
    packet,area_error=replacement(tris,ids,slots,models)
    accepted,repaired=compare(tris,ids,packet,models,frame)
    n=np.cross(packet["new"][:,1]-packet["new"][:,0],packet["new"][:,2]-packet["new"][:,0])[:,2]
    assert np.all(n>0.)
    q=np.load(ACTIVE/(CODE+"原穿入筛点.npz"))["samples"]
    selected=sh.covers(sh.union_all([m["polygon"] for m in models]),sh.points(q[:,:2]))
    confirmed=repaired.read(q[selected,:2])
    assert all(t and t[0][0]<7.27 for t in confirmed)
    np.savez_compressed(OUT,**packet)
    report={"code":CODE,"passed":True,"active_input_scene_sha256":SCENE,"active_tile_sha256":sha(TILE),
            "signed_shaft_mesh_sha256":control["source_sha256"],"patch_sha256":sha(OUT),"tile_key":KEY,
            "incoming_faces":len(packet["ids"]),"outgoing_faces":len(packet["new"]),"max_xy_area_error_m2":area_error,
            "excavated_3d_walls_created":0,"classified_screen_points_in_world_limits_cleared":int(selected.sum()),
            "scopes":[{k:(mapping(w) if k=="polygon" else w) for k,w in m.items()} for m in models],
            "saved_world_coordinate_verification":accepted}
    DETAIL.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("lift morph",len(packet["ids"]),len(packet["new"]),"active SHA",report["active_tile_sha256"],"output",report["patch_sha256"],flush=True)
    print("screen points cleared",int(selected.sum()),"door samples",[p["public_terrain_beyond_actual_door_untouched"] for p in accepted],flush=True)


if __name__=="__main__":
    main()
