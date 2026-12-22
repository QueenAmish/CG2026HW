"""Seat restrained, editable wet-verge growth on the planned shore shoulders."""

from math import atan2,cos,pi,sin,tau
import random

import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Point, mapping, shape
from shapely.ops import unary_union

from audit_east import WET_AUDIT
from east_common import CLIP, HERE, PLAN, R17, WATER_Z, read, write


RANGES={"SOUTH":(90.9,104.2),"NORTH":(172.9,190.1),"WEST":(244.0,260.2)}


def old_groundcover():
    root=R17/"园林"/"接地复筛"
    with np.load(root/"ground_surface_eligibility.npz") as points,np.load(root/"ground_building_eligibility.npz") as building:
        xy=points["xyz"][points["valid"]&building["valid"],:2]
    near=xy[(xy[:,0]>473.)&(xy[:,0]<594.)&(xy[:,1]>-122.)&(xy[:,1]<-57.)]
    return cKDTree(near)


def blade(points,faces,slots,p,yaw,h,len_,width,font):
    off=len(points);axis=np.array((cos(yaw),sin(yaw),0.));side=np.array((-axis[1],axis[0],0.))
    for t in (0.,.22,.49,.74,1.):
        center=p+axis*(len_*t**1.85)+np.array([0.,0.,h*(1.20*t-.20*t**3)])
        w=width*max(.04,sin(pi*(.12+.88*t)))*.5
        lateral=side*w*(.97+abs(axis[0])*.10)
        vertical=np.array([0.,0.,max(.00035,w*.063)])
        points.extend((center-lateral,center+vertical,center+lateral,center-vertical))
    faces.append((off+3,off+2,off+1,off));slots.append(2)
    for level in range(4):
        from_=off+4*level
        for a in range(4):
            b=(a+1)%4
            faces.append((from_+a,from_+b,from_+4+b,from_+4+a));slots.append(font if level>0 else 2)
    faces.append(tuple(range(off+16,off+20)));slots.append(font)


def growth(section,stations,occupied,actual_roots,water,original_r03):
    a,b=RANGES[section]
    seed={"SOUTH":1807231,"NORTH":1641235,"WEST":1722199}[section]
    rand=random.Random(seed)
    vertices=[];faces=[];slots=[];markers=[];footprints=[]
    previous=-99.
    for row in stations:
        s=row["station_m"]
        if not a<s<b or s-previous<rand.uniform(.57,1.30):
            continue
        g=np.asarray(row["top"],dtype=float)
        options=(3,4,5) if section=="SOUTH" else (4,5)
        i=rand.choice(options)
        p=g[i].copy()
        xy=Point(*p[:2])
        native=row["original_height"][i]
        if p[2]<WATER_Z+.066 or occupied.query(p[:2])[0]<.22 or original_r03.distance(xy)<.315 or water.covers(xy):
            continue
        if native is not None and p[2]<native+.001:
            continue
        if actual_roots.size and np.linalg.norm(actual_roots-p[:2],axis=1).min()<.57:
            continue
        sparse=rand.random()<.31
        leaf_count=rand.randint(4,7) if sparse else rand.randint(6,12)
        broad=rand.random()<.19
        scale=rand.uniform(.68,1.22)
        h=(.108 if broad else .165)*scale
        if section=="NORTH":
            h*=.95
        center=p.copy();center[2]-=.005
        for j in range(leaf_count):
            t=(j+rand.uniform(-.31,.34))*tau/leaf_count
            blade(vertices,faces,slots,center,t,h*rand.uniform(.62,1.20),h*rand.uniform(.26,.64),
                  scale*rand.uniform(.009,.016) if broad else scale*rand.uniform(.0032,.0081),rand.choice((0,0,1)))
        markers.append({"xy":p[:2].tolist(),"support_z_m":float(p[2]),"root_z_m":float(center[2]),"rooted_width_m":.10*scale,
                        "leaf_count":leaf_count,"evidence_state":"inferred from low same-site wet-verge habit"})
        footprints.append(xy.buffer(.12*scale))
        previous=s
    geo=unary_union(footprints)
    return {"title":f"园东湖{ {'SOUTH':'东南','NORTH':'北','WEST':'西'}[section]}岸 · 湿脚外侧的零星低植",
            "component_id":f"R17/EAST-LAKE/{section}/LOW-VERGE","type":"plant",
            "inherited_R03_intersection_m2":geo.intersection(original_r03).area,"plan":mapping(geo),"area_m2":geo.area,
            "v":[[float(c) for c in p] for p in vertices],"f":faces,"m":slots,"old":markers,"dry_anchor":[],"water_anchor":[]}


def run():
    file=CLIP.with_suffix(".json")
    records=[r for r in read(file) if r["type"]!="plant"]
    shore=read(WET_AUDIT)
    physical=shape(shore["old_R03_protected_geometry_plan"])
    lake=shape(shore["original_water_plan"])
    held=read(PLAN)
    trees=np.asarray([r["xyz"][:2] for r in held["actual_tree_root_readback"]["instance_points"]],dtype=float)
    cover=old_groundcover()
    added=[]
    for bank in records:
        if bank["type"]!="bank":
            continue
        item=growth(bank["component_id"].split("/")[-2],bank["old"],cover,trees,lake,physical)
        if item["v"]:
            added.append(item)
    write(file,records+added)
    checks={"existing_minimum_low_growth_spacing_m":.22,"low_verge_retained_old_plantings":True,
            "local_clusters":{r["component_id"]:r["old"] for r in added}}
    write(HERE/"园东湖新低植脚点.json",checks)
    held["low_verge_clusters"]={r["component_id"]:len(r["old"]) for r in added}
    held["descriptors"]=[{k:v for k,v in r.items() if k not in {"v","f","m","old","plan"}} for r in records+added]
    write(PLAN,held)
    print("Edge verge support",held["low_verge_clusters"],flush=True)


if __name__=="__main__":
    run()
