"""Cross sections and exact interpolation on the R17.1 receiving meshes."""

from collections import Counter
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, shape
from shapely.strtree import STRtree
from road_detail_data import FROZEN, R17, SCOUT, SIGNATURE, TERRAIN, WORK, read, write


SURVEY=WORK/"四路原面横断实测.json"
HARD={"asphalt","concrete","plate","hard","edge","drain"}
ROADS={"asphalt","concrete","plate","hard"}


def classify(row,slot):
    m=row["materials"][int(slot)]
    mode=m["category"]
    identity,name=row["id"],m["name"]
    if "排水" in identity or "drain" in (identity+mode).lower():
        return "drain"
    if mode in {"granite_edge","landing_edge"}:
        return "edge"
    if mode in {"granite","stone_joint","math_walk"}:
        return "plate"
    if mode in {"vehicle","vehicle_partition","asphalt"}:
        return "asphalt"
    if mode=="concrete":
        return "concrete"
    if mode in {"walkway","brick","granite_slab"}:
        return "hard"
    if "水" in name and "土草" not in name:
        return "water"
    if identity.startswith("CAMPUS/TERRAIN/"):
        return "hard" if identity.endswith("/1") else "soft"
    return "protected"


def use(row):
    identity=row["id"]
    text=(identity+" "+row["name"]).lower()
    if any(t in text for t in ("leaf","canopy-trial","树冠","伏根","根颈","grass","植被代理")):
        return False
    if identity.startswith("CAMPUS/TERRAIN"):
        return identity.endswith(("/0","/1","/2"))
    return identity!="SYSU-SC/DISPLAY_TERRAIN" and any(
        a in text for a in ("pav","drain","edge","curb","road","铺","路","井","槽","墙","台阶","门","platform","岸","step"))


class Ground:
    def __init__(self,study,records,archive):
        shape_=shape(study["control"]).buffer(8,cap_style="flat")
        a,b,c,d=shape_.bounds
        rows=[];parts=[];labels=[];refs=[]
        for r in records:
            if not use(r):
                continue
            n=r["key"]+"_"
            xyz=archive[n+"xyz"]
            low,high=xyz.min(1),xyz.max(1)
            valid=(low[:,0]<c)&(high[:,0]>a)&(low[:,1]<d)&(high[:,1]>b)
            if not valid.any():
                continue
            idx=np.flatnonzero(valid)
            cut=xyz[idx]
            normal=np.cross(cut[:,1]-cut[:,0],cut[:,2]-cut[:,0])
            gradient=np.abs(normal[:,2])>1e-8
            shape2=sh.polygons(cut[gradient,:,:2])
            ids=idx[gradient][sh.intersects(shape2,shape_)]
            if not len(ids):
                continue
            rows.append(r)
            parts.append(xyz[ids])
            mat=archive[n+"slots"][ids]
            labels.extend(classify(r,m) for m in mat)
            refs.extend((r["id"],int(face),r["materials"][m]["name"]) for face,m in zip(archive[n+"faces"][ids],mat))
        self.xyz=np.concatenate(parts)
        normal=np.cross(self.xyz[:,1]-self.xyz[:,0],self.xyz[:,2]-self.xyz[:,0])
        self.slope=normal[:,:2]/normal[:,2,None]
        self.normz=np.abs(normal[:,2]/np.linalg.norm(normal,axis=1))
        self.g=sh.polygons(self.xyz[:,:,:2])
        self.index=STRtree(self.g)
        self.label=labels
        self.ref=refs
        self.rows=rows

    def heights(self,xy,ids):
        vertex=self.xyz[ids,0]
        return vertex[:,2]-np.einsum("ij,ij->i",np.asarray(xy)-vertex[:,:2],self.slope[ids])

    def top(self,xy,max_z=80.):
        point=Point(xy)
        found=self.index.query(point,predicate="intersects")
        if not len(found):
            return None
        values=self.heights(xy,found)
        i=int(np.argmax(np.where(values<max_z,values,-1e7)))
        return (float(values[i]),int(found[i])) if values[i]<max_z else None

    def source(self,i):
        return self.ref[i][0]

    def public(self,i):
        return self.source(i).startswith("CAMPUS/TERRAIN/") and self.label[i] in HARD

    def cross(self,center,normal,width):
        offsets=np.arange(-width,width+.04,.10)
        hits=[self.top(center+normal*t) for t in offsets]
        classes=[self.label[v[1]] if v else "missing" for v in hits]
        middle=len(offsets)//2
        if classes[middle] not in ROADS:
            return offsets,hits,None
        lo=hi=middle
        while lo>0 and classes[lo-1] in HARD:
            lo-=1
        while hi+1<len(offsets) and classes[hi+1] in HARD:
            hi+=1
        return offsets,hits,(lo,hi)


def frame(route,station):
    p=np.asarray(route.interpolate(station).coords[0])
    a=np.asarray(route.interpolate(max(0,station-.30)).coords[0])
    b=np.asarray(route.interpolate(min(route.length,station+.30)).coords[0])
    track=(b-a)/np.linalg.norm(b-a)
    return p,track,np.array([-track[1],track[0]])


def site_tree_masks(study):
    folder=R17/"园林/接地复筛"
    rows=read(folder/"tree_candidates.json")["proposed"]
    expected=read(folder/"保存环境试算.json")["points"]
    controls={r["id"]:r for r in expected}
    near=shape(study["control"]).buffer(9)
    masks=[]
    data=[]
    for r in rows:
        checked=controls.get(r["id"])
        xy=(checked or {}).get("resolved_xyz_m") or r.get("xy_z_m")
        if not xy or not near.covers(Point(xy[:2])):
            continue
        width=max(.31,min(r.get("diameter_m",.21)*1.45,1.25))
        masks.append(Point(xy[:2]).buffer(width))
        data.append({"id":r["id"],"xy":xy[:2],"keepout_m":round(width,3)})
    return sh.union_all(masks),data


def blockers(study,scout):
    route=shape(study["control"])
    discarded=[]
    for old in scout["other_roads"]:
        if old["osm_id"]==study["road"]:
            continue
        axis=shape(old["geometry_local"])
        width=2.15 if old["name"] else 1.40
        if axis.distance(route)<5.5:
            discarded.append(axis.buffer(width,cap_style="round"))
    bounds=route.buffer(9.)
    for r in read(FROZEN)["mass_outlines"]:
        g=shape(r["shape"])
        if g.intersects(bounds):
            discarded.append(g.buffer(.57))
    trees,receipts=site_tree_masks(study)
    discarded.append(trees)
    return sh.union_all(discarded),receipts


def sections():
    guide=read(SCOUT)
    records=read(SIGNATURE)["objects"]
    entries=[]
    with np.load(TERRAIN) as archive:
        for case in guide["studies"]:
            if case["id"]=="YX-D":
                continue
            ground=Ground(case,records,archive)
            route=shape(case["control"])
            limit=max(5.2,case["display_width"]*.5+1.4)
            obs=[];widths=[];materials=Counter()
            for station in np.arange(0,route.length+.02,1.0):
                p,_,n=frame(route,station)
                offsets,hits,band=ground.cross(p,n,limit)
                middle=len(offsets)//2
                head=hits[middle]
                if head:
                    material=ground.label[head[1]]
                    materials[material]+=1
                if band is None:
                    obs.append({"s":station,"center":p.tolist(),"found":ground.label[head[1]] if head else None})
                    continue
                lo,hi=band
                widths.append(float(offsets[hi]-offsets[lo]))
                ranks=list(range(max(lo-1,0),min(hi+2,len(hits))))
                cross=[(round(offsets[i],2),round(hits[i][0],5),ground.label[hits[i][1]],
                        ground.ref[hits[i][1]][0],ground.ref[hits[i][1]][2]) for i in ranks if hits[i]]
                obs.append({"s":station,"center":p.tolist(),"bounds":[float(offsets[lo]),float(offsets[hi])],
                            "profile":cross})
            _,trees=blockers(case,guide)
            main={"case":case["id"],"n":len(obs),"surfaces":dict(materials),"tree_guards":trees,
                  "width_m":np.percentile(widths,[5,50,95]).round(3).tolist() if widths else [],
                  "profiles":obs}
            entries.append(main)
            print(case["id"], len(ground.xyz),main["width_m"],dict(materials),"tree guards",len(trees),flush=True)
    write(SURVEY,{"source":read(SIGNATURE)["source_sha"],"by_road":entries})


if __name__=="__main__":
    sections()
