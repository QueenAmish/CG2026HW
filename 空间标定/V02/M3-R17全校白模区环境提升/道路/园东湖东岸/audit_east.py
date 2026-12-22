"""Map actual wet edges, terrain heights and R17 planting records in the E07 reach."""

from collections import Counter

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, mapping
from shapely.strtree import STRtree

from east_common import DATA, HERE, INDEX, R17, WATER_Z, read, write


WET_AUDIT=HERE/"园东湖岸线地表与根脚预审.json"


def union(triangles,precision=.0001):
    z=sh.polygons(triangles[:,:,:2])
    return sh.union_all(z[sh.area(z)>1.e-8],grid_size=precision).buffer(0)


class Tin:
    def __init__(self,triangles):
        a=triangles[:,1]-triangles[:,0]
        b=triangles[:,2]-triangles[:,0]
        area=a[:,0]*b[:,1]-a[:,1]*b[:,0]
        selected=area>1.e-8
        self.tri=triangles[selected]
        self.a=a[selected];self.b=b[selected];self.d=area[selected]
        self.index=STRtree(sh.polygons(self.tri[:,:,:2]))

    def heights(self,xy):
        xy=np.asarray(xy,dtype=float).reshape(-1,2)
        i,j=self.index.query(sh.points(xy),predicate="intersects")
        a,b,d=self.a[j],self.b[j],self.d[j]
        rel=xy[i]-self.tri[j,0,:2]
        u=(rel[:,0]*b[:,1]-rel[:,1]*b[:,0])/d
        v=(a[:,0]*rel[:,1]-a[:,1]*rel[:,0])/d
        z=self.tri[j,0,2]+u*a[:,2]+v*b[:,2]
        values=np.full(len(xy),-np.inf)
        np.maximum.at(values,i,z)
        values[~np.isfinite(values)]=np.nan
        return values


def model_resources(raw,index):
    data=index["records"]
    waters=[]; fields=[]; banks=[]; inherited=[]; stone=[]; roads=[]
    for record in data:
        cid=record["id"];key=record["token"]
        z=raw[key]
        if ("B3A-01" in cid and (cid.endswith("/water") or "retained-surface-3" in cid)) or cid in {"CAMPUS/TERRAIN/2/-1/2","CAMPUS/TERRAIN/1/-1/2"}:
            waters.append(z[np.all(abs(z[:,:,2]-WATER_Z)<.001,axis=1)])
        elif cid.startswith("CAMPUS/TERRAIN/") and cid.endswith("/0"):
            fields.append(z)
        elif cid.endswith("SOFT-BANK"):
            banks.append(z)
        elif cid.endswith("NORTH-EDGE"):
            stone.append(z)
        elif ("B3A-01" in cid or cid.startswith("R03-CAMPUS/")):
            inherited.append(z)
        elif cid.startswith("CAMPUS/TERRAIN/") and cid.endswith("/1"):
            roads.append(z)
    wet=sh.orient_polygons(union(np.concatenate(waters)))
    land=np.concatenate(fields)
    protected=union(np.concatenate(inherited))
    bits={"water_meshes":np.concatenate(waters),"all_native_land":land,"inherited":protected,
          "old_bank":union(np.concatenate(banks)),"old_low_crest":union(np.concatenate(stone)),"old_road":union(np.concatenate(roads))}
    return wet,Tin(land),Tin(np.concatenate([land,*banks,*stone])),bits


def outline(wet):
    if wet.geom_type!="Polygon":
        wet=max(sh.get_parts(wet),key=lambda q:q.area)
    return LineString(wet.exterior.coords)


def slice_point(line,value):
    p=np.asarray(line.interpolate(value).coords[0])
    a=np.asarray(line.interpolate(value-.21).coords[0]);b=np.asarray(line.interpolate(value+.21).coords[0]);vector=b-a
    n=np.asarray([vector[1],-vector[0]])/np.linalg.norm(vector)
    return p,n


def roots(wet,ground):
    f=R17/"园林"/"接地复筛"
    all=read(f/"保存环境试算.json")["points"]
    estimates=read(f/"tree_candidates.json")["proposed"]
    stored={r["id"]:r for r in estimates}
    band=wet.buffer(3.)
    matches=[]
    for row in all:
        p=row.get("resolved_xyz_m") or row.get("xyz_m")
        if p is None or not band.covers(Point(*p[:2])):
            continue
        ref=stored.get(row["id"],{})
        d=wet.boundary.distance(Point(*p[:2]))
        matches.append({"id":row["id"],"park_phase":row["state"],"xyz":p,"in_water_plan":wet.covers(Point(*p[:2])),
                        "distance_to_water_plan_m":d,"source_tree_id":ref.get("source_tree_id"),
                        "standing_below_water_display":p[2]<WATER_Z+.005})
    old=[r for r in matches if r["in_water_plan"] and r["standing_below_water_display"] and r["park_phase"]=="soil_candidate"]
    return {"reviewed_nearby_root_records":matches,"wet_plan_and_below_level":old,
            "coordinated_note":"read actual visible instanced sites before moving any root"}


def main():
    idx=read(INDEX)
    with np.load(DATA) as raw:
        wet,ground,coast,bits=model_resources(raw,idx)
        ring=outline(wet)
        observations=[]
        offsets=(-.60,-.18,.035,.21,.61,1.13,2.18)
        for s in np.arange(.57,ring.length-.39,.62):
            p,n=slice_point(ring,s)
            if wet.covers(Point(*(p+n*.10))):
                n=-n
            probes=p+np.asarray(offsets)[:,None]*n
            z=ground.heights(probes);b=coast.heights(probes)
            observations.append({"s_m":float(s),"xy":p.tolist(),"outward":n.tolist(),
                                 "z_native":[float(x) if np.isfinite(x) else None for x in z],
                                 "z_including_existing_R17_bank":[float(x) if np.isfinite(x) else None for x in b],
                                 "old_r03_m":bits["inherited"].distance(Point(*p)),"old_R17_soft_m":bits["old_bank"].distance(Point(*p)),
                                 "old_north_crest_m":bits["old_low_crest"].distance(Point(*p))})
    veget=roots(wet,ground)
    report={"water_display_elevation_m":WATER_Z,"original_water_plan_area_m2":wet.area,"original_water_plan":mapping(wet),
            "old_R03_protected_geometry_plan":mapping(bits["inherited"]),"old_R17_soft_plan":mapping(bits["old_bank"]),
            "old_R17_north_crest_plan":mapping(bits["old_low_crest"]),"actual_public_road_plan":mapping(bits["old_road"]),
            "outward_offsets_m":offsets,"samples":observations,"existing_roots":veget}
    write(WET_AUDIT,report)
    print("water boundary",wet.area,wet.bounds,len(observations),"root proposals",len(veget["reviewed_nearby_root_records"]),
          "eligible below wet level",[(r['id'],r['xyz']) for r in veget["wet_plan_and_below_level"]],flush=True)


if __name__=="__main__":
    main()
