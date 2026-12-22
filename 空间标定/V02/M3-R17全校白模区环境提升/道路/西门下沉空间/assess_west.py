"""Identify the saved floor, cover and portal geometry before deciding where to edit terrain."""

import numpy as np
import shapely as sh
from shapely.strtree import STRtree

from west_common import HERE, INDEX, NPZ, TARGET, archive, read, write


class Tin:
    def __init__(self,facets):
        data=np.asarray(facets,dtype=float).reshape(-1,3,3)
        u=data[:,1]-data[:,0]
        v=data[:,2]-data[:,0]
        area=u[:,0]*v[:,1]-u[:,1]*v[:,0]
        use=area>1.e-8
        self.xyz=data[use]
        self.u=u[use]
        self.v=v[use]
        self.area=area[use]
        self.it=STRtree(sh.polygons(self.xyz[:,:,:2]))

    def elevations(self,points):
        p=np.asarray(points,dtype=float).reshape(-1,2)
        a,b=self.it.query(sh.points(p),predicate="intersects")
        vec=p[a]-self.xyz[b,0,:2]
        uz=(vec[:,0]*self.v[b,1]-vec[:,1]*self.v[b,0])/self.area[b]
        vz=(self.u[b,0]*vec[:,1]-self.u[b,1]*vec[:,0])/self.area[b]
        computed=self.xyz[b,0,2]+uz*self.u[b,2]+vz*self.v[b,2]
        z=np.full(len(p),-np.inf)
        np.maximum.at(z,a,computed)
        z[~np.isfinite(z)]=np.nan
        return z


def frame_a():
    trans=read(archive("000102")/"预审骨架.json")["transform"]
    return np.array(trans["v01_origin_of_local_grid"]),np.array([trans["east_along_long_axis"],trans["north_inward_axis"]])


def frame_b():
    source=read(archive("000113")/"骨架尺度与坐标.json")
    return source


def make_tin(records,arrays,lookup):
    rows=[arrays[r["token"]] for r in records if lookup(r)]
    return Tin(np.concatenate(rows)) if rows else None


def dump_number(value):
    return float(value) if np.isfinite(value) else None


def cast_grid(row,columns,origin,frame,active,building,archived,protected):
    local=np.array([(i,j) for i in row for j in columns])
    world=local@frame+origin
    tv=active.elevations(world)
    hw=building.elevations(world)
    prior=archived.elevations(world)
    extra=protected.elevations(world)
    return [{"uv":[u,v],"xyz":[x,y,dump_number(z)],"road_z_m":dump_number(alt),"floor_z_m":dump_number(ground),
             "old_separate_site_z_m":dump_number(backup),"interposing_ground_m":dump_number(z-ground)}
            for (u,v),(x,y),z,alt,ground,backup in zip(local,world,tv,extra,hw,prior,strict=True)]


def measures(rows):
    cover=[r["interposing_ground_m"] for r in rows if r["interposing_ground_m"] is not None]
    return {"controls":len(rows),"ground_and_part_pairs":len(cover),"interposers_over_2cm":sum(k>.02 for k in cover),
            "visible_opening_maximum_overlap_m":max(cover,default=None),"samples":rows}


def run():
    report=read(INDEX)
    records=report["records"]
    a,basis=frame_a()
    with np.load(NPZ) as arrays:
        target=make_tin(records,arrays,lambda r:r["id"]==TARGET)
        original=make_tin(records,arrays,lambda r:r["part"]=="000102_archived_support")
        motor=make_tin(records,arrays,lambda r:r["part"]=="environment" and r["id"].endswith("/1"))
        steps=make_tin(records,arrays,lambda r:r["id"] in {"L1-metro-independent-down-flight","site-metro-external-risers"})
        east=make_tin(records,arrays,lambda r:r["id"]=="site-east-entry-steps-and-landing")
        history=make_tin(records,arrays,lambda r:r["id"]=="SITE-INFERRED-GARAGE-RAMPS")
        near_portal=measures(cast_grid((11.24,13.82,16.34),np.arange(-3.22,5.42,.18),a,basis,target,steps,original,motor))
        east_trace=measures(cast_grid(np.arange(65.60,70.18,.12),(10.83,12.98,15.25),a,basis,target,east,original,motor))
        bdoc=frame_b()
        delta=[]
        for x in np.arange(-742.22,-730.14,.42):
            for y in np.arange(-451.53,-436.7,.42):
                delta.append((x,y))
        xy=np.asarray(delta)
        prior=history.elevations(xy)
        active=target.elevations(xy)
        both=np.isfinite(prior)&np.isfinite(active)
        garage={"controls":len(prior),"compared":int(both.sum()),"max_delta_m":float(np.max(active[both]-prior[both])) if both.any() else None,
                "construction_scope":bdoc.get("site_status","showcase-only inferred ramp at unknown real opening")}
    selected=[r for r in records if r["id"] in ("L1-metro-independent-down-flight","site-metro-external-risers","site-east-entry-steps-and-landing","SITE-INFERRED-GARAGE-RAMPS")]
    answer={"r17_input_sha256":report["source_public_sha256"],"surveyed_project_grid":{"origin":a.tolist(),"axes":basis.tolist()},
            "selected_saved_components":selected,"portal_profile":near_portal,"east_threshold_profile":east_trace,"inferred_b_ramp":garage}
    write(HERE/"西门入口实网格三向剖核.json",answer)
    print({k:{t:v for t,v in a.items() if t!="samples"} for k,a in answer.items() if k.endswith("profile")},flush=True)
    print("inferred garage",garage,flush=True)


if __name__=="__main__":
    run()
