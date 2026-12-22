"""Compare signed R17 world meshes with the existing Songyuan shore and plaza."""

from collections import Counter

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Polygon, shape
from shapely.strtree import STRtree

from song_common import CATALOGUE, HERE, LAKE, PLAZA, R11, R162, WATER_Z, WORK, read, write


SURVEY=HERE/"松园湖原版与接合预审.json"


class Tin:
    def __init__(self,triangles,labels=None):
        projected=triangles[:,:,:2]
        du=projected[:,1]-projected[:,0]
        dv=projected[:,2]-projected[:,0]
        area=du[:,0]*dv[:,1]-du[:,1]*dv[:,0]
        keep=area>1.e-8
        self.tri=triangles[keep]
        self.labels=np.asarray(labels)[keep] if labels is not None else np.zeros(len(self.tri),dtype=int)
        self.area=area[keep]
        self.du=du[keep]
        self.dv=dv[keep]
        self.polys=sh.polygons(projected[keep])
        self.tree=STRtree(self.polys)

    def at(self,points,ceiling=None):
        xy=np.asarray(points,dtype=float).reshape(-1,2)
        a,b=self.tree.query(sh.points(xy),predicate="intersects")
        if not len(a):
            return np.full(len(xy),np.nan),np.full(len(xy),-1,dtype=int)
        tri,du,dv=self.tri[b],self.du[b],self.dv[b]
        v=xy[a]-tri[:,0,:2]
        u=(v[:,0]*dv[:,1]-v[:,1]*dv[:,0])/self.area[b]
        w=(du[:,0]*v[:,1]-du[:,1]*v[:,0])/self.area[b]
        height=tri[:,0,2]+u*(tri[:,1,2]-tri[:,0,2])+w*(tri[:,2,2]-tri[:,0,2])
        if ceiling is not None:
            valid=height<np.broadcast_to(ceiling,len(xy))[a]
            a,b,height=a[valid],b[valid],height[valid]
        z=np.full(len(xy),-np.inf)
        np.maximum.at(z,a,height)
        labels=np.full(len(xy),-1,dtype=int)
        highest=height==z[a]
        labels[a[highest]]=self.labels[b[highest]]
        z[~np.isfinite(z)]=np.nan
        return z,labels


def local_boundary():
    data=read(R11/"湖岸"/"岸线坐标.json")
    outline=sh.make_valid(Polygon(data["outline_xy"]))
    if outline.geom_type!="Polygon":
        outline=max(sh.get_parts(outline),key=lambda p:p.area)
    mask=outline.simplify(.008,preserve_topology=True)
    return sh.orient_polygons(mask),data


def summaries(samples):
    val=np.asarray(samples,dtype=float)
    yes=val[np.isfinite(val)]
    return {"count":len(val),"miss":len(val)-len(yes),"min_m":float(yes.min()) if len(yes) else None,
            "p10_m":float(np.quantile(yes,.1)) if len(yes) else None,"median_m":float(np.median(yes)) if len(yes) else None,
            "p90_m":float(np.quantile(yes,.9)) if len(yes) else None,"max_m":float(yes.max()) if len(yes) else None}


def grid(rect,pitch):
    x,y,u,v=rect
    a,b=np.meshgrid(np.arange(x,u,pitch),np.arange(y,v,pitch),indexing="xy")
    return np.column_stack([a.ravel(),b.ravel()])


def base_tin(note,archive,stage,road=False):
    row=next(item for item in note if item["stage"]==stage)
    all_tri=[]; codes=[]; table={}
    for r in row["records"]:
        if not r["id"].startswith("CAMPUS/TERRAIN/") or r["hidden"] or r["id"].endswith("/2"):
            continue
        if road and not r["id"].endswith("/1"):
            continue
        data=archive[r["token"]]
        src=archive[r["token"]+"_material"]
        all_tri.append(data)
        table.update({len(table)+i:[r["id"],name] for i,name in enumerate(r["materials"])})
        first=len(table)-len(r["materials"])
        codes.extend(first+src)
    return Tin(np.concatenate(all_tri),codes),table


def ref_polygons():
    old=read(R11/"北广场"/"广场边线.json")
    hard=shape(old["hard_shape"])
    green=[]
    for entry in old["grass_shapes"]:
        if "type" in entry:
            green.append(shape(entry))
        elif "geometry" in entry:
            green.append(shape(entry["geometry"]))
        else:
            green.append(Polygon(entry["xy"]))
    return hard,sh.union_all(green)


def cut_controls(boundary,pitch,count=9):
    ring=LineString(boundary.exterior.coords)
    at=np.arange(.41,ring.length,pitch)
    offsets=np.linspace(-1.8,2.2,count)
    xy=[]
    for s in at:
        here=np.asarray(ring.interpolate(s).coords[0]);tail=np.asarray(ring.interpolate(s-.20).coords[0]);
        head=np.asarray(ring.interpolate(s+.20).coords[0]);vect=head-tail
        normal=np.asarray([vect[1],-vect[0]])/np.linalg.norm(vect)
        xy.append(here+offsets[:,None]*normal)
    return at,offsets,np.stack(xy)


def audit():
    catalogue=read(CATALOGUE)
    refs=read(WORK/"R17松园湖接合三角.json")
    with np.load(WORK/"R17松园湖接合三角.npz") as base, np.load(R162/"工作"/"场地.npz") as old:
        r2,codes=base_tin(refs,base,"r2")
        old_site=Tin(np.concatenate([old[key] for key in ("m000","m002","m014","m016") if key in old]))
        identical={}
        version=[{rec["id"]:rec for rec in s["records"]} for s in refs]
        for oid in version[0]:
            rows=[s[oid] for s in version]
            identical[oid]={"white_r2_identical_region":rows[0]["triangle_sha256_region"]==rows[1]["triangle_sha256_region"],
                            "white_r09_identical_region":rows[0]["triangle_sha256_region"]==rows[2]["triangle_sha256_region"],
                            "face_counts":[r["selected"] for r in rows],"active_r2":not rows[1]["hidden"]}
        boundary,datum=local_boundary()
        at,offsets,pts=cut_controls(boundary,1.15)
        shore_new,label=r2.at(pts)
        shore_old,_=old_site.at(pts)
        shore_new=shore_new.reshape(pts.shape[:2]);shore_old=shore_old.reshape(pts.shape[:2])
        lake_grid=grid(LAKE,.75)
        core=lake_grid[sh.contains_xy(boundary.buffer(-.28),*lake_grid.T)]
        lake_floor,tops=r2.at(core)
        north,hole=ref_polygons()
        park=grid(PLAZA,.60)
        out=park[sh.contains_xy(north,*park.T)]
        r2_park,palette=r2.at(out)
        old_park,_=old_site.at(out)
        points=np.array([[417.792,391.611],[402.,374.3],[383.62,379.16],[431.18,376.67],[296.913,369.711],
                         [298.067,370.713],[291.44,339.46],[260.55,369.1],[326.24,368.33]])
        h_current,_=r2.at(points);h_archive,_=old_site.at(points)
        result={"baselines":identical,"archived_lake_footprint_area_m2":boundary.area,"r17_wet_area_visible_height_m":summaries(lake_floor),
                "r17_wet_area_material_hits":{str(codes[k]):v for k,v in Counter(tops.tolist()).items() if k in codes},
                "water_surface_da_m":WATER_Z,"shore_delta_r2_minus_r16_at_offsets_m":[{
                    "offset_m":float(offset),"r2_minus_legacy":summaries(shore_new[:,i]-shore_old[:,i]),
                    "r2_relative_to_legacy_water":summaries(shore_new[:,i]-WATER_Z)} for i,offset in enumerate(offsets)],
                "north_plaza_footprint_area_m2":north.area,"north_plaza_grass_beds_area_m2":hole.area,
                "north_plaza_R2_minus_R16_m":summaries(r2_park-old_park),
                "north_plaza_R2_material_hits":{str(codes[k]):v for k,v in Counter(palette.tolist()).items() if k in codes},
                "controls":[{"xy":xy.tolist(),"r2":float(a) if np.isfinite(a) else None,"old":float(b) if np.isfinite(b) else None} for xy,a,b in zip(points,h_current,h_archive,strict=True)]}
    write(SURVEY,result)
    for name,item in result.items():
        if name not in {"shore_delta_r2_minus_r16_at_offsets_m","baselines"}:
            print(name,item)


if __name__=="__main__":
    audit()
