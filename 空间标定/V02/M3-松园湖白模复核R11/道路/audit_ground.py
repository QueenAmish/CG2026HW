"""Trace every clipped road and authored footpath against the locked R10 surface."""

import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, mapping, shape


HERE=Path(__file__).resolve().parent
WORK=HERE/"取证暂存"
V02=HERE.parents[1]
R09=V02/"M3-核心区步行接合R09"
R10=V02/"M3-松园湖精修R10"
INDEX=R09/"冻结空间索引.json"
PLAN=V02/"M3-全校园环境集成/全校园空间要素.json"
HARD={1,2,7,8,9,14,15,47,72,100,119,123,201,202,203,204,211,212,213,214}
GARDEN_EXTRAS={
    "亭台引道东接段": ([(307.55,323.82),(310.30,324.70),(314.30,325.15)],1.90),
    "湖东北林径": ([(297.49,370.21),(302.3,368.5),(309.2,366.3),(316.,366.55),(324.95,366.66)],1.64),
    "沿湖东侧小径": ([(309.2,366.3),(312.5,359.3),(316.,350.2),(318.6,342.7),(320.3,334.8),(322.1,329.4)],1.66),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lineparts(g):
    if g.geom_type=="LineString" and not g.is_empty:
        yield g
    else:
        for part in getattr(g,"geoms",()):
            yield from lineparts(part)


class Mesh:
    def __init__(self,tri):
        offsets=tri[:,1:]-tri[:,:1]
        det=offsets[:,0,0]*offsets[:,1,1]-offsets[:,0,1]*offsets[:,1,0]
        valid=abs(det)>1.e-10
        self.indices=np.flatnonzero(valid)
        self.anchor=tri[valid,0]
        self.off=offsets[valid]
        self.det=det[valid]
        self.polygons=sh.polygons(tri[valid,:,:2])
        self.tree=sh.STRtree(self.polygons)

    def matches(self,xy):
        p,f=self.tree.query(sh.points(xy),predicate="intersects")
        d=xy[p]-self.anchor[f,:2]
        r,t=self.off[f,0],self.off[f,1]
        u=(d[:,0]*t[:,1]-d[:,1]*t[:,0])/self.det[f]
        v=(r[:,0]*d[:,1]-r[:,1]*d[:,0])/self.det[f]
        return p,self.indices[f],self.anchor[f,2]+u*r[:,2]+v*t[:,2]

    def sample(self,xy):
        z=np.full(len(xy),-np.inf)
        index=np.full(len(xy),-1,dtype=int)
        p,f,h=self.matches(xy)
        np.maximum.at(z,p,h)
        highest=h>=z[p]-1.e-7
        index[p[highest]]=f[highest]
        return z,index


def paths(clip):
    tags={r["osm_id"]:r for r in load(PLAN)["roads"]}
    rows=[]
    frozen=load(INDEX)
    for road in frozen["roads"]:
        line=shape(road["geometry_local"])
        rows.extend(dict(id=road["osm_id"],name=road["name"],source="frozen_osm",geometry=l,whole=line,
                         tags=tags[road["osm_id"]]["source_tags"],
                         width=3.50 if road["osm_id"]=="way/301016548" else 4.25 if road["osm_id"]=="way/301016530" else
                         3.5 if tags[road["osm_id"]]["source_tags"].get("highway")=="service" else 1.8)
                    for l in lineparts(line.intersection(clip)))

    garden=load(R10/"园林/构件与坐标.json")
    for row in garden["footpaths"]:
        line=LineString(row["centerline_xy_m"])
        rows.append(dict(id=row["id"],name=None,source="R10_garden",geometry=line,whole=line,
                         tags={},width=row["clear_width_m"]))
    for name,(points,width) in GARDEN_EXTRAS.items():
        line=LineString(points)
        rows.append(dict(id=name,name=name,source="R10_terrain_path",geometry=line,whole=line,tags={},width=width))
    return rows,frozen


def station_grid(line,width):
    s=np.linspace(0,line.length,1+max(1,int(np.ceil(line.length/.64))))
    ctr=sh.get_coordinates(sh.line_interpolate_point(line,s))
    vec=sh.get_coordinates(sh.line_interpolate_point(line,np.minimum(s+.26,line.length)))-sh.get_coordinates(
                        sh.line_interpolate_point(line,np.maximum(s-.26,0.)))
    normal=vec[:,::-1]*[-1.,1.]/np.linalg.norm(vec,axis=1)[:,None]
    xy=ctr[:,None]+normal[:,None]*width*np.array([0.,-.38,.38])[None,:,None]
    return s,xy


def cover_probe(hard, owners, xy,z):
    p,f,h=hard.matches(xy)
    valid=(h>=z[p]-.022)&(h<=z[p]+.58)
    p,f,h=p[valid],f[valid],h[valid]
    values=np.full(len(xy),-np.inf)
    idx=np.full(len(xy),-1,dtype=int)
    np.maximum.at(values,p,h)
    high=h>=values[p]-1.e-7
    idx[p[high]]=owners[f[high]]
    return idx


def ranges(mask,s,xy,codes):
    mark=np.r_[False,mask,False].astype(int)
    starts,ends=np.flatnonzero(np.diff(mark)>0),np.flatnonzero(np.diff(mark)<0)
    return [{"start_m":float(s[a]),"end_m":float(s[b-1]),"length_m":float(s[b-1]-s[a]),
             "at_start_xy_m":xy[a].tolist(),"at_end_xy_m":xy[b-1].tolist(),
             "codes":dict(Counter(str(k) for k in codes[a:b]))} for a,b in zip(starts,ends,strict=True)
             if s[b-1]-s[a]>=.8]


def search_end(row, node, clip, other, body):
    point=Point(node)
    if clip.boundary.distance(point)<.005:
        return "样板截边", []
    linked=[p["id"] for p in other if p is not row and p["geometry"].distance(point)<.055]
    if linked:
        return "路网接点",linked
    if body.distance(point)<2.0:
        return "建筑或设施接点",[]
    return "端点待实景或原场地识别",[]


def report(surface):
    source=load(WORK/"R10地面与构件索引.json")
    with np.load(surface) as expected:
        xyz,f,codes=expected["vertices"],expected["faces"],expected["codes"]
    ground=Mesh(xyz[f])
    clip=box(*load(R10/"场地配置.json")["terrain_context_bounds"])
    inv,frozen=paths(clip)
    foundation=sh.union_all([shape(x["shape"]) for x in frozen["mass_outlines"] if shape(x["shape"]).intersects(clip)])
    water=sh.union_all([shape(x["geometry_local"]) for x in frozen["water"] if shape(x["geometry_local"]).intersects(clip)])
    with np.load(WORK/"R10可见铺面与草脚.npz") as archived:
        features=source["hard_objects"]
        faces=[archived[row["key"]] for row in features]
        owners=np.repeat(np.arange(len(faces)),[len(x) for x in faces])
        hard=Mesh(np.concatenate(faces))

    a,b,c,d=clip.buffer(8.).bounds
    with np.load(R09/"精修后连续地表.npz") as r09:
        v,ff=r09["vertices"],r09["faces"]
    rr=v[ff[:,:3]]
    center=rr[:,:,:2].mean(axis=1)
    selected=(center[:,0]>=a)&(center[:,0]<=c)&(center[:,1]>=b)&(center[:,1]<=d)
    old=Mesh(rr[selected])
    previous=ff[selected,3]

    rows=[]
    for r in inv:
        line=r["geometry"]
        s,xy=station_grid(line,r["width"])
        base=xy.reshape((-1,2))
        zl,j=ground.sample(base)
        take=j<0
        if take.any():
            median=np.asarray(clip.centroid.coords[0])
            inward=median-base[take]
            inward=inward/np.linalg.norm(inward,axis=1)[:,None]
            zl[take],j[take]=ground.sample(base[take]+inward*.00024)
        _,prev=old.sample(base)
        override=cover_probe(hard,owners,base,zl).reshape(-1,3)
        code=np.where(j>=0,codes[j],-1).reshape(-1,3)
        previous_code=np.where(prev>=0,previous[prev],-1).reshape(-1,3)
        visible=np.isin(code,list(HARD))|(override>=0)
        ctr=xy[:,0]
        covered=sh.contains_xy(foundation,ctr[:,0],ctr[:,1])
        waters=sh.contains_xy(water,ctr[:,0],ctr[:,1])
        guess=~(visible[:,0]|covered|waters)
        endpoints=[]
        for j in (0,len(s)-1):
            verdict,connected=search_end(r,ctr[j],clip,inv,foundation)
            endpoints.append({"s_m":float(s[j]),"xy_m":ctr[j].tolist(),"mode":verdict,
                              "connected":connected,"r10_code":int(code[j,0]),"r09_code":int(previous_code[j,0]),
                              "visible_hard":bool(visible[j,0])})
        out={k:v for k,v in r.items() if k not in {"geometry","whole"}}
        rows.append(out|{"geometry":mapping(line),"length_m":line.length,"station_count":len(s),
                    "endpoints":endpoints,"center_hard_count":int(visible[:,0].sum()),
                    "center_in_buildings":int(covered.sum()),"center_in_frozen_water":int(waters.sum()),
                    "possible_missing_hard_intervals":ranges(guess,s,ctr,code[:,0]),
                    "station_fields":["s_m","x_m","y_m","z_m","r10_center_code","r10_right_code","r10_left_code",
                                      "r09_center_code","r10_cover_index","visible_hard","in_footprint","in_frozen_water"],
                    "stations":[[float(s[i]),*ctr[i].tolist(),float(zl.reshape(-1,3)[i,0]) if np.isfinite(zl.reshape(-1,3)[i,0]) else None,
                                 *code[i].tolist(),int(previous_code[i,0]),int(override[i,0]),bool(visible[i,0]),bool(covered[i]),bool(waters[i])]
                                for i in range(len(s))]})
    return {"baseline_scene_sha256":source["sha256"],"terrain_extract":surface.name,
            "display_reference":"V01 / EPSG:32649 / EGM2008",
            "model_clip_bounds_m":clip.bounds,"probes":sum(r["station_count"]*3 for r in rows),
            "surface_hard_codes":sorted(HARD),"hard_component_index":features,"inventory":rows}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--surface",type=Path,default=WORK/"R10保存地表.npz")
    parser.add_argument("--output",type=Path,default=HERE/"道路端点量测.json")
    opts=parser.parse_args()
    a=report(opts.surface)
    opts.output.write_text(json.dumps(a,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    for r in a["inventory"]:
        points=[(k["mode"],np.round(k["xy_m"],2).tolist(),k["r10_code"]) for k in r["endpoints"]]
        gaps=[(round(s["length_m"],2),np.round(s["at_start_xy_m"],2).tolist(),np.round(s["at_end_xy_m"],2).tolist(),s["codes"])
              for s in r["possible_missing_hard_intervals"]]
        print(r["id"],round(r["length_m"],2),r["center_hard_count"],r["station_count"],points,gaps)
    print("R11 ROAD TRACE",len(a["inventory"]),a["probes"],flush=True)


if __name__=="__main__":
    main()
