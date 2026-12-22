"""Fit a short carriageway crossfall while keeping the original longitudinal axis."""

import gzip
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, box, mapping, shape

from plan_r15 import HERE, R09, WORK, PLAN, Mesh, read, triangulate, where, as_poly


ARCHIVE=WORK/"东线调横坡原件.npz"
OUTPUT=HERE/"逸仙路东线局部横坡.json.gz"
REVISION="R15-YIXIAN-LOCAL-CROSSFALL-01"
STATIONS_Y=(548.25,554.50,565.50,571.65)
WEST=-5.20
EAST=6.05
EDGE=1.90
FALL=.023


def smooth(x):
    t=np.minimum(1.,np.maximum(0.,x))
    return t*t*t*(10.+t*(-15.+6.*t))


class Grade:
    def __init__(self,source,frame):
        self.source=source
        coords=np.asarray(frame["route_profiles"][1]["center"]["coordinates"])
        self.origin=coords[0]
        self.u=coords[1]-coords[0]
        self.u/=np.linalg.norm(self.u)
        self.e=np.array([self.u[1],-self.u[0]])
        self.axes=np.column_stack((self.u,self.e))
        self.w=np.asarray([(y-self.origin[1])/self.u[1] for y in STATIONS_Y])
        self.shoulder_balance=0.

    def xy(self,local):
        return local@self.axes.T+self.origin

    def sv(self,world):
        return (world-self.origin)@self.axes

    def baseline(self,s,n):
        xy=self.xy(np.column_stack((s,n)))
        z,i=self.source.sample(xy)
        for p in np.flatnonzero(i<0):
            # Native TIN clipping has several micrometric perimeter edges.
            q=xy[p]+self.e*.000035
            v,j=self.source.sample(q[None,:])
            if j[0]<0:
                q=xy[p]-self.e*.000035
                v,j=self.source.sample(q[None,:])
            if j[0]<0:
                raise ValueError(f"原校道控制行断面缺支承 {xy[p].tolist()}")
            z[p]=v[0]
        return z

    def along(self,s):
        low,full_0,full_1,high=self.w
        return smooth((s-low)/(full_0-low))*smooth((high-s)/(high-full_1))

    def east_shoulder_shape(self,world):
        s,n=self.sv(world).T
        q=np.clip((n-EDGE)/(EAST-EDGE),0.,1.)
        return self.along(s)*16.*q*q*(1.-q)*(1.-q)

    def delta(self,world,source_z):
        s,n=self.sv(world).T
        along=self.along(s)
        result=np.zeros(len(s))
        need=(along>1.e-10)&(n>WEST+1.e-8)&(n<EAST-1.e-8)
        if not need.any():
            return result
        sn=s[need]
        nv=n[need]
        center=self.baseline(sn,np.zeros(len(sn)))
        base=source_z[need]
        current=np.zeros(len(sn))
        road=np.abs(nv)<=EDGE
        current[road]=center[road]+FALL*nv[road]-base[road]
        for side,lim in ((-1.,abs(WEST)),(1.,EAST)):
            on=nv*side>EDGE
            if not on.any():
                continue
            q=sn[on]
            end=np.full(len(q),side*EDGE)
            near=np.full(len(q),side*(EDGE-.15))
            edge_d=center[on]+FALL*end-self.baseline(q,end)
            inner_d=center[on]+FALL*near-self.baseline(q,near)
            radius=lim-EDGE
            t=(abs(nv[on])-EDGE)/radius
            sign=np.sign(edge_d)
            toward_zero=np.clip((edge_d-inner_d)/.15*sign,-3.*abs(edge_d)/radius,0.)
            edge_derivative=toward_zero*sign
            current[on]=edge_d*(2.*t**3-3.*t**2+1.)+radius*edge_derivative*(t**3-2.*t**2+t)
        result[need]=current*along[need]
        return result-self.shoulder_balance*self.east_shoulder_shape(world)


def grid(a,b,step,knots):
    n=int(np.ceil((b-a)/step))
    base=[x for x in np.linspace(a,b,n+1) if min(abs(x-k) for k in knots)>.035]
    return sorted(set([a,b,*base,*knots]))


def magnitude(tri,sign):
    ordered=[]
    for i,p in enumerate(tri):
        q=tri[(i+1)%len(tri)]
        a,b=sign*p[2],sign*q[2]
        if a>=0.:
            ordered.append(p)
        if (a<0.<b) or (b<0.<a):
            ordered.append(p+(q-p)*(a/(a-b)))
    if len(ordered)<3:
        return 0.
    total=0.
    p=ordered[0]
    for a,b in zip(ordered[1:-1],ordered[2:],strict=True):
        det=np.linalg.det(np.array([a[:2]-p[:2],b[:2]-p[:2]]))
        total+=abs(det)*.5*(p[2]+a[2]+b[2])*sign/3.
    return total


def sew(original,grade,mask_l):
    center=np.asarray(grade.w)
    xs=grid(center[0],center[-1],.42,[center[1],center[2]])
    ys=grid(WEST,EAST,.34,[-EDGE,0,EDGE])
    rectangles=np.asarray([box(x,y,u,v) for x,u in zip(xs[:-1],xs[1:],strict=True)
                           for y,v in zip(ys[:-1],ys[1:],strict=True)],dtype=object)
    tree=sh.STRtree(rectangles)
    old=np.asarray([grade.sv(tri[:,:2]) for tri in original])
    near=where(np.dstack([old,original[:,:,2]]),mask_l)
    jobs={}
    fill=cut=cut_depth=fill_depth=area=balance_per_m=0.
    for i in np.flatnonzero(near):
        before=original[i]
        polygon=Polygon(old[i])
        region=polygon.intersection(mask_l)
        if region.area<1.e-7:
            continue
        baseline=(before[1:,:2]-before[:1,:2]).T
        if abs(np.linalg.det(baseline))<1.e-9:
            continue
        entries=[]
        for j in tree.query(region,predicate="intersects"):
            for t in triangulate(region.intersection(rectangles[j])):
                p=grade.xy(t)
                local=np.linalg.solve(baseline,(p-before[0,:2]).T).T
                old_z=before[0,2]+local@(before[1:,2]-before[0,2])
                dz=grade.delta(p,old_z)
                with_alt=np.column_stack((p,old_z+dz))
                d=np.column_stack((p,dz))
                fill+=magnitude(d,1.)
                cut+=magnitude(d,-1.)
                projected_area=Polygon(p).area
                area+=projected_area
                balance_per_m+=projected_area*float(grade.east_shoulder_shape(p).mean())
                fill_depth=max(fill_depth,float(dz.max()))
                cut_depth=max(cut_depth,float(-dz.min()))
                entries.append([1,with_alt.round(9).tolist()])
        for t in triangulate(polygon.difference(mask_l)):
            p=grade.xy(t)
            local=np.linalg.solve(baseline,(p-before[0,:2]).T).T
            old_z=before[0,2]+local@(before[1:,2]-before[0,2])
            entries.append([0,np.column_stack((p,old_z)).round(9).tolist()])
        if entries:
            jobs[str(int(i))]=entries
    volumes={"affected_display_area_m2":area,"cut_m3":cut,"fill_m3":fill,"net_fill_m3":fill-cut,
             "maximum_cut_m":cut_depth,"maximum_fill_m":fill_depth,"east_shoulder_balance_per_meter_m3":balance_per_m}
    return jobs,volumes


def main():
    r=read(HERE/"道路白模保存复验.json")
    frame=json.loads(gzip.decompress(PLAN.read_bytes()))
    with np.load(ARCHIVE) as a:
        original=a["triangle"]
    grade=Grade(Mesh(original),frame)
    mask=box(grade.w[0],WEST,grade.w[-1],EAST)
    world=Polygon(grade.xy(np.asarray(mask.exterior.coords)))
    frozen=read(R09/"冻结空间索引.json")
    lake=shape(next(a["geometry_local"] for a in frozen["water"] if a["osm_id"]=="way/291549766"))
    distance_buildings=min(shape(a["shape"]).distance(world) for a in frozen["mass_outlines"])
    if world.distance(lake)<1.6 or distance_buildings<1.6:
        raise ValueError("R15 局部横坡保守调坡域距离湖岸或建筑过小。")
    _,unbalanced=sew(original,grade,mask)
    grade.shoulder_balance=float(np.clip(unbalanced["net_fill_m3"]/unbalanced["east_shoulder_balance_per_meter_m3"],0.,.105))
    jobs,volumes=sew(original,grade,mask)
    probe_y=(551.,554.,555.8437731908891,558.8,562.,564.5732571218388,567.,570.)
    transects=[]
    for y in probe_y:
        s=float((y-grade.origin[1])/grade.u[1])
        n=np.linspace(-1.8,1.8,19)
        p=grade.xy(np.column_stack([np.full(len(n),s),n]))
        base=grade.baseline(np.full(len(n),s),n)
        predicted=base+grade.delta(p,base)
        transects.append({"station_y_on_center_m":y,"distance_m":n.tolist(),"baseline_xyz_m":np.column_stack((p,base)).tolist(),
                           "designed_xyz_m":np.column_stack((p,predicted)).tolist()})
    center_s=np.linspace(grade.w[0]-.75,grade.w[-1]+.75,1+int(np.ceil((grade.w[-1]-grade.w[0]+1.5)/.18)))
    p0=grade.xy(np.column_stack([center_s,center_s*0.]))
    v0=grade.baseline(center_s,center_s*0.)
    info={"revision":REVISION,"baker_scene_sha256":r["saved_road_white_model_sha256"],
          "before_terrain_triangles_sha256":sha256(original.astype("<f4").tobytes()).hexdigest(),
          "target_display_crossfall_pct":100*FALL,"street_core_half_width_m":EDGE,"side_feathers_m":[abs(WEST)-EDGE,EAST-EDGE],
          "closest_frozen_lake_m":world.distance(lake),"closest_frozen_building_m":distance_buildings,
          "origin_xy_m":grade.origin.tolist(),"tangent_xy":grade.u.tolist(),"east_normal_xy":grade.e.tolist(),
          "station_limits":grade.w.tolist(),"lateral_limits_m":[WEST,EAST],"adjusted_domain":mapping(world),
          "volumes":volumes,"locally_balanced_east_soil_maximum_additional_cut_m":grade.shoulder_balance,
          "before_balance_volumes":unbalanced,"prepared_old_face_replacement":jobs,"before_after_sections":transects,
          "locked_longitudinal_center_xyz_m":np.column_stack([p0,v0]).tolist()}
    OUTPUT.write_bytes(gzip.compress(json.dumps(info,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),
                                    mtime=0,compresslevel=6))
    print("R15 LOCAL X-FALL PLAN",len(jobs),sum(len(t) for t in jobs.values()),volumes,info["closest_frozen_lake_m"],info["closest_frozen_building_m"],flush=True)


if __name__=="__main__":
    main()
