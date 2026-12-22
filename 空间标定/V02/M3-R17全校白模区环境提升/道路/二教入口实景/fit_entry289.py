"""Read the true west entry section and fit its small structural and masonry additions."""

import numpy as np
import shapely as sh
from shapely.geometry import Point,Polygon,box
from shapely.strtree import STRtree
from entry289_data import HERE,INDEX,PLAN,TRI,read,write,xy


OPENING=(14.36,32.272,16.23,33.376)
RAMP_CHECK_V=31.5557
STAIR_CHECK_V=34.11


def load_components():
    index=read(INDEX)
    selected={}
    with np.load(TRI) as data:
        for r in index["records"]:
            token=r["token"];faces=data[token+"_face"]
            parts=data[token+"_part"];t=data[token]
            for i,key in enumerate(r["parts"]):
                include=key.startswith(("SITE-west-","F-plinth","L1-slab","CAMPUS/TERRAIN/"))
                if not include or not (which:=parts==i).any():
                    continue
                if key in selected:
                    raise ValueError(f"接边组件重复 {key}")
                selected[key]={"triangle":t[which],"face":faces[which],"object":r["name"]}
    return selected


class Surface:
    def __init__(self,selected,keys):
        self.keys=[]
        batches=[]
        for key in keys:
            triangles=selected[key]["triangle"]
            normal=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
            mask=np.abs(normal[:,2])>1e-8
            batches.append(triangles[mask])
            self.keys.extend([key]*int(mask.sum()))
        self.tri=np.concatenate(batches)
        normals=np.cross(self.tri[:,1]-self.tri[:,0],self.tri[:,2]-self.tri[:,0])
        self.grad=normals[:,:2]/normals[:,2,None]
        self.spatial=STRtree(sh.polygons(self.tri[:,:,:2]))

    def all(self,u,v):
        ids=self.spatial.query(Point(u,v),predicate="intersects")
        heights=self.tri[ids,0,2]-np.einsum("ij,ij->i",np.array([u,v])-self.tri[ids,0,:2],self.grad[ids])
        result={(round(float(z),6),self.keys[i]) for z,i in zip(heights,ids)}
        return sorted(({"z":z,"id":key} for z,key in result),key=lambda r:-r["z"])

    def level(self,u,v,keys=None):
        rows=self.all(u,v)
        allowed=[r for r in rows if keys is None or r["id"] in keys]
        return allowed[0]["z"] if allowed else None


def source_sizes(selected):
    mesh=selected["SITE-west-approach-decks"]["triangle"]
    # The opening endpoints are the neighboring ramp and stair sides in their signed mesh.
    v=(mesh[:,:,1].round(5))
    levels=sorted(set(mesh[:,:,2].round(4).ravel()))
    near=np.unique(mesh[:,:,0].round(5))
    u_head=min(x for x in near if 16.1<x<16.24)
    u_base=min(x for x in near if 14.35<x<14.47)
    north=min(x for x in np.unique(v) if 33.2<x<33.48)
    south=max(x for x in np.unique(v) if 32.24<x<32.40)
    return float(u_base),float(u_head),float(south),float(north),levels


def geo_row(surface,station,v):
    return {"u":round(station,5),"v":round(v,5),"actual_hits":surface.all(station,v)}


def staircase_profile(surface,sizes):
    begin,head,south,north,_=sizes
    # The adjacent visible risers give the upper profile. The insert stays just below their arris.
    curves=[]
    for i in range(6):
        x0=begin+(head-begin)*i/6
        x1=begin+(head-begin)*(i+1)/6
        z=surface.level((x0+x1)/2,STAIR_CHECK_V,{"SITE-west-approach-decks"})
        if z is None:
            raise ValueError("缺少原台阶的承托踏面")
        curves.extend(((x0,z-.005),(x1,z-.005)))
    slab_bottom=next(r["z"] for r in surface.all(head+.32,(south+north)/2)
                     if r["id"]=="SITE-west-approach-decks" and 7.8<r["z"]<8.06)
    curves.extend(((head+.014,curves[-1][1]),(head+.014,slab_bottom+.001),(head+.47,slab_bottom+.001)))
    midpoint=(south+north)/2
    bed=surface.level(head-.55,midpoint,{"CAMPUS/TERRAIN/0/1/0"})
    if bed is None or not 7.30<bed<7.51:
        raise ValueError("平台下方没有命中签名支承地表")
    lower=bed-.031
    section=curves+[(head+.47,lower),(begin,lower)]
    detail={
        "id":"R171/000289/N14/LANDING-SUPPORT","role":"plate_bearing",
        "evidence":"inferred","u_min":begin,"u_head":head,"width_m":round(north-south,5),
        "cross":section,"v0":south+.0008,"v1":north-.0008,
        "ground_under_center_m":bed,"upper_slab_underside_m":slab_bottom,
        "support_scope":"只延续楼梯与坡道间跨缝实体承托，保留全部既有路线、原扶手与门厅。"
    }
    return detail


def facade(selected):
    row=selected["SITE-west-planters"]
    ids=row["face"]
    xyz=row["triangle"]
    out=[]
    start=int(ids.min())
    for i in (0,1,2,3,5,6,7,8):
        block=xyz[(ids>=start+i*6)&(ids<start+(i+1)*6)].reshape(-1,3)
        lo,hi=block.min(0),block.max(0)
        x0,y0,z0=lo
        x1,y1,z1=hi
        if x1-x0<.30 and y1-y0>.5:
            out.append({"set":i//5,"u0":float(x0),"u1":float(x1),"v0":float(y0),"v1":float(y1),
                        "z0":float(z0),"z1":float(z1),"face":"west" if i in (2,7) else "east"})
        elif y1-y0<.30 and x1-x0>.5:
            out.append({"set":i//5,"u0":float(x0),"u1":float(x1),"v0":float(y0),"v1":float(y1),
                        "z0":float(z0),"z1":float(z1),"face":"south" if i in (0,5) else "north"})
    return [r for r in out if (r["face"]=="west" or r["set"]==0 and r["face"]=="south"
                              or r["set"]==1 and r["face"]=="north")]


def main():
    selected=load_components()
    surface=Surface(selected,[k for k in selected if k in (
        "SITE-west-approach-decks","CAMPUS/TERRAIN/0/1/0","F-plinth","SITE-west-planters")])
    sizes=source_sizes(selected)
    start,head,south,north,_=sizes
    strip=staircase_profile(surface,sizes)
    scans={}
    for name,v in (("stairs",STAIR_CHECK_V),("gap",(south+north)/2),("ramp",RAMP_CHECK_V)):
        scans[name]=[geo_row(surface,t,v) for t in np.linspace(start-.20,head+.72,90)]
    work={
        "signed":{key:read(INDEX)[key] for key in ("site","building")},
        "stair_ramp_gap":{"u":(start,head),"v":(south,north),"width_m":north-south,
                          "world_front":list(xy(head,(south+north)/2))},
        "vertical_sections":scans,
        "addition":strip,
        "brick_walls":facade(selected)
    }
    write(PLAN,work)
    print("N14_SECTION",work["stair_ramp_gap"],
          "support z",strip["ground_under_center_m"],strip["upper_slab_underside_m"],
          "brick walls",work["brick_walls"],flush=True)


if __name__=="__main__":
    main()
