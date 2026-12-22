"""Construct local shore contacts against the signed banks and horizontal water surface."""

from itertools import pairwise
from math import cos,sin,tau
import random

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, box, mapping, shape

from audit_east import WET_AUDIT, Tin, outline, slice_point
from east_common import CLIP, DATA, HERE, INDEX, PLAN, WATER_Z, WORK, read, sha, write


SPECS=(
    ("south","东南旧缓岸至原R03前的接续",(86.55,104.92),(-.33,-.19,-.055,.058,.17,.32,.59,.91)),
    ("north","北岸真实岸脚与低石边的接地",(168.0,232.0),(-.18,-.065,.049,.21,.52,1.06,1.74,2.23)),
    ("west","西岸局部湿岸软肩",(237.0,264.0),(-.17,-.065,.055,.21,.49,.91,1.48,1.92)),
)


def blank():
    return {"v":[],"f":[],"m":[],"old":[],"dry_anchor":[],"water_anchor":[]}


def soften(value):
    x=float(np.clip(value,0.,1.))
    return x*x*(3.-2.*x)


def append_row(mesh,lower,upper):
    i=len(mesh["v"])
    mesh["v"].extend(lower.tolist()+upper.tolist())
    m=len(upper)
    return [list(range(i,i+m)),list(range(i+m,i+m*2))]


def close_segment(mesh,rows,widths):
    if len(rows)<2:
        return
    m=len(widths)
    for (prev,cur) in pairwise(rows):
        a,b=prev;c,d=cur
        for j in range(m-1):
            mesh["f"].append((b[j],b[j+1],d[j+1],d[j]));mesh["m"].append(0 if j<2 else 1 if j<5 else 2)
            mesh["f"].append((a[j],c[j],c[j+1],a[j+1]));mesh["m"].append(1)
        mesh["f"].extend(((a[0],b[0],d[0],c[0]),(a[-1],c[-1],d[-1],b[-1])))
        mesh["m"].extend((0,1))
    for k in (0,-1):
        a,b=rows[k]
        order=range(m-1) if k==0 else range(m-2,-1,-1)
        for j in order:
            face=(a[j],a[j+1],b[j+1],b[j])
            mesh["f"].append(face if k==0 else face[::-1]);mesh["m"].append(1)


def stations(name,where,widths,ring,wet,terrain,coast,bits):
    start,end=where
    samples=[]
    offset=np.asarray(widths)
    real_protection=bits["inherited"].buffer(.088)
    known_crest=bits["old_low_crest"]
    protected_road=bits["old_road"].buffer(.014)
    sh.prepare(real_protection)
    sh.prepare(protected_road)
    sh.prepare(wet)
    for s in np.arange(start,end+.055,.31):
        p,n=slice_point(ring,s)
        if wet.covers(Point(*(p+n*.093))):
            n=-n
        spread=offset.copy()
        if name=="south":
            spread[1:4]+=.038*sin(s*1.8)+.019*cos(s*3.9)
            spread[4:7]*=1.+.093*sin(s*.82)+.039*cos(s*2.1)
        else:
            spread[4:7]*=1.+.09*sin(s*.81)+.024*cos(s*3.7)
        section=p+spread[:,None]*n
        if sh.intersects(real_protection,LineString(section)) or sh.intersects(protected_road,LineString(section)):
            samples.append(None)
            continue
        native=coast.heights(section)
        if not np.isfinite(native[4:]).all():
            samples.append(None)
            continue
        old=terrain.heights(section)
        amplitude=soften(min(s-start,end-s)/1.8)
        rough=.010*sin(s*4.7)+.006*cos(s*8.37)
        basis=WATER_Z
        n_land=np.where(np.isfinite(native),native,basis-.023)
        q0=Point(*p)
        on_old_crest=known_crest.distance(q0)<.28
        top=n_land.copy()
        top[0]=basis-.088
        top[1]=basis-.021+rough*.24
        if name=="south":
            top[2]=(basis-.024)*(1.-amplitude)+(basis-.003+rough*.74)*amplitude
            margin=max(n_land[3]+.007,basis+.018+rough*.60)
            top[3]=(n_land[3]-.014)*(1.-amplitude)+margin*amplitude
            top[4]=n_land[4]-.014+(.025+rough*.42)*amplitude
            top[5]=n_land[5]-.016+(.009+rough*.28)*amplitude
        else:
            # Behind the original crest there is a low dry supporting shoulder; keep the existing cap above it.
            if on_old_crest:
                top[2]=min(n_land[2]-.020,basis+.096)
                top[3]=min(n_land[3]-.012,basis+.118)
            else:
                top[2]=max(n_land[2]+.002,basis+.003+rough*.36*amplitude)
                top[3]=n_land[3]+(max(basis+.055+rough*.55,n_land[3])-n_land[3])*amplitude
            top[4]=n_land[4]+(max(basis+.097+rough*.60,n_land[4])-n_land[4])*amplitude
            top[5]=n_land[5]+(max(basis+.036+rough*.40,n_land[5])-n_land[5])*amplitude
        top[-2]=n_land[-2]-.009
        top[-1]=n_land[-1]-.045
        for i in (0,1):
            top[i]=min(top[i],basis-.011)
        floor=np.minimum(top-.13,np.where(np.isfinite(old),old-.087,basis-.215))
        samples.append({"station":float(s),"origin":p,"normal":n,"section":section,"top":top,"floor":floor,
                        "offsets":spread,"original":native,"original_ground":old,"old_crest":on_old_crest,"fade":amplitude})
    return samples


def ribbons(profile,widths):
    target=blank(); rows=[]; footprints=[]
    for a in [*profile,None]:
        if a is None:
            close_segment(target,rows,widths)
            rows=[]
            continue
        xy=a["section"]
        lower=np.column_stack([xy,a["floor"]]);upper=np.column_stack([xy,a["top"]])
        start=len(target["old"])
        target["old"].append({"station_m":a["station"],"top":upper.tolist(),"original_height":[float(v) if np.isfinite(v) else None for v in a["original"]]})
        rows.append(append_row(target,lower,upper))
        if start%9==0 and a["fade"]>.30:
            target["water_anchor"].append([float(q) for q in upper[0]])
            target["dry_anchor"].append([float(q) for q in upper[4]])
    return target


def rock(mesh,center, tangent, outward, dims, bottom,top,rng,color):
    start=len(mesh["v"])
    count=rng.randint(7,11)
    angles=np.arange(count)*tau/count+rng.uniform(-.3,.3)+np.array([rng.uniform(-.11,.11) for _ in range(count)])
    jitter=np.array([rng.uniform(.70,1.23) for _ in range(count)])
    xy=center+(np.cos(angles)*dims[0]*jitter)[:,None]*tangent+(np.sin(angles)*dims[1]*jitter)[:,None]*outward
    inner=center+(xy-center)*rng.uniform(.67,.91)+tangent*rng.uniform(-.024,.027)+outward*rng.uniform(-.017,.018)
    side=center+(xy-center)*(np.array([rng.uniform(.88,1.13) for _ in range(count)]))[:,None]+outward*rng.uniform(-.022,.022)
    points=[]
    for arr,z,warp in ((xy,bottom,.008),(side,bottom+(top-bottom)*.56,.013),(inner,top,.018)):
        for x,y in arr:
            points.append((float(x),float(y),float(z+rng.uniform(-warp,warp))))
    mesh["v"].extend(points)
    mesh["f"].append(tuple(start+i for i in reversed(range(count))))
    mesh["m"].append(color)
    for tier in (0,1):
        for k in range(count):
            j=(k+1)%count
            mesh["f"].append(tuple(start+t for t in (tier*count+k,tier*count+j,(tier+1)*count+j,(tier+1)*count+k)))
            mesh["m"].append(color if rng.random()>.16 else rng.randrange(0,3))
    mesh["f"].append(tuple(start+2*count+i for i in range(count)))
    mesh["m"].append(color+1 if color<2 else color)


def grit(name,profile,bits):
    result=blank(); rng=random.Random(237770+len(name))
    last=-50
    south_clusters=(88.8,91.65,95.59,98.55,102.36)
    for p in profile:
        if p is None or p["fade"]<.28:
            continue
        s=p["station"]
        if name=="south":
            group=min(abs(s-a) for a in south_clusters)
            if group>.60 and rng.random()>.066:
                continue
            if s-last<.29:
                continue
        elif s-last<rng.uniform(.43,.98):
            continue
        if name=="west" and rng.random()<.64:
            continue
        normal=p["normal"]
        tangent=np.array((-normal[1],normal[0]))
        rugged=rng.random()<(.33 if name=="south" else .50)
        for j in range(1+rng.randrange(2)):
            q=rng.uniform(-.13,.077) if j==0 else rng.uniform(-.125,.155)
            x_nudge=rng.uniform(-.120,.080)+(0.16 if j else 0.)*rng.choice((-1,1))
            xy=p["origin"]+normal*q+tangent*x_nudge
            if bits["inherited"].distance(Point(*xy))<.27:
                continue
            major,minor=((.132,.215),(.063,.141)) if rugged and j==0 else ((.048,.107),(.035,.078))
            size=(rng.uniform(*major),rng.uniform(*minor))
            here=float(np.interp(q,p["offsets"],p["top"]))
            root_z=here-rng.uniform(.052,.075)
            exposed=rng.uniform(.057,.106) if rugged and j==0 else rng.uniform(.025,.062)
            cap=min(here+exposed,WATER_Z+(.112 if name=="south" else .141))
            if cap<=WATER_Z+.006:
                continue
            rotation=rng.uniform(-.72,.72)
            t1=tangent*cos(rotation)+normal*sin(rotation)
            n1=normal*cos(rotation)-tangent*sin(rotation)
            rock(result,xy,t1,n1,size,root_z,cap,rng,rng.choice((0,1,2)))
            result["old"].append({"xy":xy.tolist(),"subgrade_z_m":float(root_z),"head_z_m":float(cap),"local_support_z_m":float(here)})
            last=s
    return result


def payload():
    raw_index=read(INDEX)
    audited=read(WET_AUDIT)
    with np.load(DATA) as raw:
        active=raw_index["records"]
        ground=[raw[r["token"]] for r in active if r["id"].startswith("CAMPUS/TERRAIN/") and r["id"].endswith("/0")]
        edges=[raw[r["token"]] for r in active if r["id"].endswith(("SOFT-BANK","NORTH-EDGE"))]
        base=Tin(np.concatenate(ground));coast=Tin(np.concatenate(ground+edges))
    wet=shape(audited["original_water_plan"])
    bits={"inherited":shape(audited["old_R03_protected_geometry_plan"]),"old_low_crest":shape(audited["old_R17_north_crest_plan"]),
          "old_road":shape(audited["actual_public_road_plan"])}
    ring=outline(wet)
    prepared=[]
    root_points=[]
    actual=read(HERE/"园东湖树位真实点来源.json")["records"]
    with np.load(WORK/"园东湖树位真实点.npz") as saved:
        for row in actual:
            values=saved[row["token"]]
            for i,xyz in zip(saved[row["token"]+"_source_index"],values,strict=True):
                p=Point(*xyz[:2]);root_points.append({"saved_mesh":row["datablock"],"row":int(i),"xyz":xyz.tolist(),"inside_water":wet.covers(p),"distance_m":wet.boundary.distance(p)})
    for name,title,where,pitches in SPECS:
        profile=stations(name,where,pitches,ring,wet,base,coast,bits)
        raised=ribbons(profile,pitches)
        pebbles=grit(name,profile,bits)
        clName="R17/EAST-LAKE/"+name.upper()
        for title_,suffix,shape_ in [(title,"BANK",raised),(title+" · 零星旧石湿脚","STONES",pebbles)]:
            if len(shape_["v"])>0:
                projected=sh.union_all([p for p in [sh.polygons(np.asarray(shape_["v"])[np.asarray(f),:2]) for f in shape_["f"]] if p.is_valid and p.area>1.e-8],grid_size=.0001).buffer(0)
                clash=projected.intersection(bits["inherited"]).area
                if clash>.035:
                    raise ValueError(f"{clName}/{suffix} 与 R03 实物投影交叠 {clash:.4f} m²")
                prepared.append({"title":title_,"component_id":clName+"/"+suffix,"type":"bank" if suffix=="BANK" else "stone",
                                 "inherited_R03_intersection_m2":clash,"plan":mapping(projected),"area_m2":projected.area,**shape_})
    write(CLIP.with_suffix(".json"),prepared)
    root_note={"saved_checked_instances":len(root_points),"root_hits_in_water":sum(t["inside_water"] for t in root_points),
               "nearest_saved_tree_to_water_m":min([r["distance_m"] for r in root_points],default=None),"instance_points":root_points}
    summary={"signed_receiver_sha256":raw_index["source_sha256"],"water_elevation_preserved_m":WATER_Z,
             "evidence_wet_geometry":"R03 same-site image, 2024 flight, actual R17 water footprint and elevations",
             "descriptors":[{k:v for k,v in s.items() if k not in ("v","f","m","old","plan")} for s in prepared],"actual_tree_root_readback":root_note}
    write(PLAN,summary)
    print("East closed shore contacts",[(k["component_id"],len(k["f"]),round(k["area_m2"],3),round(k["inherited_R03_intersection_m2"],4)) for k in prepared],flush=True)
    print("survey actual instances",root_note["saved_checked_instances"],root_note["nearest_saved_tree_to_water_m"],root_note["root_hits_in_water"],flush=True)


if __name__=="__main__":
    payload()
