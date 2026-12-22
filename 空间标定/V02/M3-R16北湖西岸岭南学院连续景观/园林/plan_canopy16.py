"""Locate the R16 tree roots on the saved V01 support for later Blender assembly."""

from collections import Counter
import math
import random
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt
import shapely
from shapely.geometry import LineString, Point, Polygon, box, shape

from canopy16_inputs import (CLEARANCE, ENTITY, FROZEN, GRADED, GUARD, LAMPS, LAMP_RADIUS, OLD_IN_SCENE,
                             ORIGIN, PLACEMENT, PREFIX, R151, REVISION, ROOT, SUPPORT, SUPPORT_INDEX, SURVEY,
                             V02, VIEW_GUIDES, digest, read, write)

SCENE_BOUNDARY=Polygon([(-45,381),(-47,481),(60,502),(103,514),(133,501),(158,464),
                        (158,373),(145,332),(139,319.5),(88,319.5),(81,337),(33,337),(-12,354)])
HANDOFF=box(114,466,122,488)
BLUE_COVER=box(43.7,476.0,55.8,487.0)
GOALS={
    "FS-N-CANOPY":8,"FS-W-CANOPY":4,"FS-S-CANOPY":5,"FS-SW-SLOPE":8,
    "ST-W-CANOPY":5,"ST-S-CANOPY":4,"ST-E-S-CANOPY":2,"ST-E-N-CANOPY":2,
    "YARD-ISLAND":7,"JT-SW-ISLAND":3,"JT-SE-ISLAND":5,"JT-E-S-BED":1,
    "JT-E-N-BED":2,"JT-N-BELT":4,"LN-W-FRAME":5,"LN-E-BELT":4,
    "LN-NW-FRAME":3,"LN-NE-FRAME":2,"LN-S-WING-W":2,"LN-S-WING-E":3,
}
MATURE_FORKS={"T-FS-S-02","T-FS-W-01","T-ST-E-S-01","T-YARD-W-01","T-JT-SW-01","T-LN-NW-01"}
PALMS=[
    ("LN-S-PALM-W01", (110.65,351.2),13.2,3.1),
    ("LN-S-PALM-W02", (112.95,361.8),13.8,3.1),
    ("LN-S-PALM-W03", (116.10,372.7),14.35,3.05),
    ("LN-S-PALM-E01", (128.45,351.3),12.25,3.0),
    ("LN-S-PALM-E02", (129.30,361.6),14.15,3.25),
    ("LN-S-PALM-E03", (129.20,370.6),14.65,3.15),
]

sys.path.insert(0,str(V02/"M3-松园湖白模复核R11/道路"))
from audit_ground import Mesh


def frozen_buildings():
    extent=box(-62,305,181,527)
    return shapely.union_all([g for f in read(FROZEN)["mass_outlines"] if (g:=shape(f["shape"])).intersects(extent)],grid_size=.001)


def site_masks():
    fields={f["properties"]["kind"]:shape(f["geometry"]) for f in read(GUARD)["features"]}
    masses=frozen_buildings()
    lamp_keep=shapely.union_all([Point(xy).buffer(LAMP_RADIUS,quad_segs=16) for xy in LAMPS])
    root_keep=shapely.union_all([fields["vegetation_exclusion"],masses.buffer(.65),lamp_keep,BLUE_COVER,HANDOFF],grid_size=.002)
    walk=fields["active_walk_and_court"]
    return root_keep,walk,masses,lamp_keep


def save_clearance_grid():
    root,walk,masses,lamps=site_masks()
    service=next(shape(f["geometry"]) for f in read(GUARD)["features"] if f["properties"]["kind"]=="service")
    origin=np.array([-57.,307.])
    step=.20
    width,height=1140,1085
    x,y=np.meshgrid(origin[0]+step*(np.arange(width)+.5),origin[1]+step*(np.arange(height)+.5))
    data={"origin":origin,"step":np.array(step),"guard_sha":np.array(digest(GUARD))}
    for name,region in (("root",root),("walk",walk),("building",masses),("lamp",lamps),("service",service)):
        shapely.prepare(region)
        occupied=shapely.intersects_xy(region,x,y)
        # Signed planar distance measured from 20 cm cells, with half a cell removed on the outside.
        distance=np.where(occupied,-distance_transform_edt(occupied)*step,
                          distance_transform_edt(~occupied)*step-step*.5)
        data[name]=np.clip(distance,-16.,32.).astype(np.float16)
    temp=CLEARANCE.with_suffix(".tmp.npz")
    np.savez_compressed(temp,**data)
    temp.replace(CLEARANCE)


class Support:
    def __init__(self):
        self.index=read(SUPPORT_INDEX)
        surfaces=[]
        owners=[]
        self.keys=[]
        with np.load(SUPPORT) as archive:
            for source in self.index["surfaces"]:
                if source["k"] in ("R15/CONTEXT/NORTH-LAKE","R152/SHORE/CAP","R152/SHORE/MORTAR"):
                    continue
                name=source["token"]
                triangles=archive[name]
                active=(triangles[:,:,0].max(1)>-58)&(triangles[:,:,0].min(1)<171)
                active&=(triangles[:,:,1].max(1)>314)&(triangles[:,:,1].min(1)<519)
                if name+"_lower" in archive:
                    active&=archive[name+"_lower"]==0
                if active.any():
                    surfaces.append(triangles[active])
                    owners.append(np.full(np.count_nonzero(active),len(self.keys),dtype=int))
                    self.keys.append(source["k"])
        self.triangles=np.concatenate(surfaces).astype(np.float64)
        self.owners=np.concatenate(owners)
        self.mesh=Mesh(self.triangles)
        cross=np.cross(self.triangles[:,1]-self.triangles[:,0],self.triangles[:,2]-self.triangles[:,0])
        norms=np.linalg.norm(cross,axis=1)
        self.normal_z=np.divide(abs(cross[:,2]),norms,out=np.zeros_like(norms),where=norms>1.e-12)

    def sample(self,xy):
        xyz,index=self.mesh.sample(np.asarray(xy,dtype=float).reshape(-1,2))
        return xyz,index

    def feet(self,x,y,radius):
        angle=np.arange(8)*math.tau/8
        xy=np.vstack(([[x,y]],np.column_stack((x+radius*np.cos(angle),y+radius*np.sin(angle)))))
        z,index=self.sample(xy)
        if (index<0).any() or self.normal_z[index[0]]<.66 or np.ptp(z)>.88:
            return None
        return float(z[0]),self.keys[self.owners[index[0]]],float(self.normal_z[index[0]])


def prior_trees(walk,masses,floor,lamp_keep):
    archived=read(R151/"复核/R15.1装配记录.json")["landscape"]
    old_plan={r["id"]:r for r in archived["trees"]}
    grade=ROOT/"复核/接续/北湖南缘与旧裁边修复.json"
    grade_receipt=read(grade) if grade.exists() else {}
    reseats={key:current for key,_,current in grade_receipt.get("old_tree_reseats",[])}
    prior,held=[],[]
    for key,x,y,z,h,dbh in read(OLD_IN_SCENE):
        if not (SCENE_BOUNDARY.buffer(16).covers(Point(x,y)) and key.startswith(("R151/LANDSCAPE/TREE/","R10-BUFFER-","R152/SHORE/LOW-PALM/"))):
            continue
        p=Point(x,y)
        old=old_plan.get(key,{})
        floor_z,ix=floor.sample([[x,y]])
        is_low=key.startswith("R152/SHORE/LOW-PALM/")
        radii=tuple(old.get("radii_m",(1.60,1.47) if is_low else (4.2,3.65)))
        root_r=.43 if is_low else min(1.55,max(.75,max(radii)*.22))
        active_hard_distance=p.distance(walk)
        blocking=active_hard_distance<(.30 if is_low else .46) or masses.covers(p) or lamp_keep.covers(p)
        row={"id":key,"root_xyz_m":[x,y,reseats.get(key,z)],"legacy_original_root_z_m":z,
             "root_exclusion_radius_m":root_r,
             "crown_center_xy_m":[x,y],"crown_radii_m":radii,"crown_bearing_deg":float(old.get("bearing_deg",0.)),
             "height_m":float(h if h else 2.3 if is_low else 11.),"legacy":True,
             "near_hard_clearance_m":round(active_hard_distance,3)}
        if ix[0]>=0:
            row["support_difference_m"]=round(float(z-floor_z[0]),4)
        if blocking and not is_low:
            row["reason"]="原高木根位或干基脚进入现硬铺、建筑或灯柱留空。仅在 R16 装配时调整其可见性。"
            held.append(row)
        else:
            prior.append(row)
    return prior,held


def zones_and_anchors():
    areas={}
    candidates={}
    for row in read(SURVEY)["features"]:
        props=row["properties"]
        name=props["component_id"].rsplit("/",1)[1]
        if name in GOALS:
            areas[name]=(shape(row["geometry"]),props)
        if props["role"]=="tree_anchor_candidate" and props["action"]=="place_candidate" and props["relates_to"] in GOALS:
            candidates[name]=(shape(row["geometry"]),props)
    return areas,candidates


def view_corridors():
    return {k:LineString([v[0][:2],v[1][:2]]).buffer(v[2]) for k,v in VIEW_GUIDES.items() if v[2]>0.}


def biggest_tree_here(id_,props,rng,style=None):
    h0,h1=props["height_m"]
    d0,d1=props["crown_diameter_m"]
    mature=id_ in MATURE_FORKS
    habit=style or ("fig" if mature else rng.choices(["broadleaf","camphor","airy"],[.48,.30,.22])[0])
    u=(.67+.20*rng.random()) if mature else rng.betavariate(2.2,2.3)
    h=round(h0+(h1-h0)*u,2)
    major=round(.50*(d0+(d1-d0)*(.57+.26*u if mature else rng.uniform(.23,.81))),2)
    minor=round(major*rng.uniform(.73,.94),2)
    bore=round((rng.uniform(18,360) if mature else rng.uniform(0,360))%360,1)
    dbh=round(min(1.03,h*rng.uniform(.044,.063) if mature else h*rng.uniform(.035,.046)),3)
    lean=round(rng.uniform(.40,1.13) if mature else rng.uniform(.13,.70),2)
    return {"habit":habit,"height_m":h,"crown_radii_m":[major,minor],"crown_bearing_deg":bore,
            "lean_m":lean,"dbh_m":dbh,"seed":rng.randrange(2213411,59325552),"feature_tree":mature,
            "crown_base_above_root_m":round(h*(.36 if mature else .43),2)}


def offsets(maximum):
    yield (0.,0.)
    for distance in np.arange(.55,maximum+.01,.55):
        for i in range(16):
            a=math.tau*i/16+distance*.38
            yield (float(distance*math.cos(a)),float(distance*math.sin(a)))


class Planner:
    def __init__(self):
        self.floor=Support()
        self.guard,self.walk,self.masses,self.lamp_keep=site_masks()
        shapely.prepare(self.guard)
        self.prior,self.held=prior_trees(self.walk,self.masses,self.floor,self.lamp_keep)
        self.root_views=view_corridors()
        self.rows=[]
        self.zones,self.anchors=zones_and_anchors()
        self.rng=random.Random(3506540)
        self.hold_anchors=[]

    def eligible(self,x,y,d,neighbours):
        p=Point(x,y)
        distance=p.distance(self.guard)
        reach=min(2.15 if d["feature_tree"] else 1.45,max(.62,d["dbh_m"]*(2.1 if d["feature_tree"] else 1.66)))
        if distance<=max(reach+.10,.82):
            return None
        if any(g.covers(p) for g in self.root_views.values()):
            return None
        r=d["crown_radii_m"][0]
        for q in neighbours:
            qx,qy,_=q["root_xyz_m"]
            threshold=(4.10 if d["habit"]=="palm" else max(3.6,.55*(r+q["crown_radii_m"][0])))
            if q.get("legacy"):
                threshold=max(threshold,.60*(r+q["crown_radii_m"][0]))
            if math.hypot(x-qx,y-qy)<threshold:
                return None
        ground=self.floor.feet(x,y,min(reach,.68))
        if ground is None:
            return None
        z,owner,slope=ground
        rad=math.radians(d["crown_bearing_deg"])
        return {"root_xyz_m":[round(x,4),round(y,4),round(z,5)],"root_exclusion_radius_m":round(reach,3),
                "crown_center_xy_m":[round(x+.35*d["lean_m"]*math.cos(rad),3),round(y+.35*d["lean_m"]*math.sin(rad),3)],
                "root_to_keepout_distance_m":round(distance,3),"ground_component":owner,"ground_normal_z":round(slope,4)}

    def add(self,key,xy,d,zone,refs,plan_method,relative=None):
        valid=self.eligible(*xy,d,self.rows+self.prior)
        if valid is None:
            return False
        self.rows.append({"id":PREFIX+key, "zone":zone, **d, **valid,"evidence":list(refs),
                          "evidence_state":"inferred","root_placement_basis":plan_method,
                          "relative_location":relative})
        return True

    def palm_rows(self):
        for i,(key,xy,h,r) in enumerate(PALMS):
            side="W" if "PALM-W" in key else "E"
            zone="LN-S-WING-"+side
            row={"habit":"palm","height_m":h,"crown_radii_m":[r,r*.91],
                 "crown_bearing_deg":round((37.0+i*137.5078)%360,1),"lean_m":.27,"dbh_m":round(.32+i%3*.035,3),
                 "seed":4780320+i*1429,"feature_tree":False,"crown_base_above_root_m":round(.63*h,2)}
            for dx,dy in offsets(2.75):
                if self.add(key,(xy[0]+dx,xy[1]+dy),row,zone,("S-2005","S-2016","S-FOUNTAIN","CAD21","AIR-2025"),
                            "以同址历史照片确认两翼高干棕榈序列，根位沿实际硬地和两侧开口推定。",list(xy)):
                    break
            else:
                self.hold_anchors.append({"id":key,"near_xy_m":xy,"reason":"通廊、花床或现有树脚限制。"})

    def key_trees(self):
        for key,(point,props) in self.anchors.items():
            zone=props["relates_to"]
            area,_=self.zones[zone]
            survey_xy=point.coords[0]
            row=biggest_tree_here(key,props,self.rng)
            envelope=area.buffer(.7)
            for dx,dy in offsets(3.30):
                xy=(survey_xy[0]+dx,survey_xy[1]+dy)
                if envelope.covers(Point(xy)) and self.add(key,xy,row,zone,props["evidence"],
                                                            "优先同址可辨冠心，根位按可用地表微调。",list(survey_xy)):
                    break
            else:
                self.hold_anchors.append({"id":key,"near_xy_m":survey_xy,"reason":"硬地、交接保留或旧冠接边冲突。"})

    def fill(self):
        for zone,(area,props) in self.zones.items():
            occupied=sum(r["zone"]==zone and r["habit"]!="palm" for r in self.rows)
            remaining=GOALS[zone]-occupied
            if remaining<=0:
                continue
            xmin,ymin,xmax,ymax=area.bounds
            # Irregular steps and grouped offsets from the visible canopy polygons.
            points=[]
            for k in range(215+47*remaining):
                xy=self.rng.uniform(xmin,xmax),self.rng.uniform(ymin,ymax)
                if area.covers(Point(xy)) and not self.guard.covers(Point(xy)):
                    points.append(xy)
            for number in range(remaining):
                key=f"{zone}-{number+1:02d}"
                row=biggest_tree_here(key,props,self.rng)
                records=self.rows+self.prior
                centres=np.array([r["root_xyz_m"][:2] for r in records])
                if not points:
                    break
                xy=np.asarray(points)
                distances=np.linalg.norm(xy[:,None,:]-centres[None,:,:],axis=2).min(axis=1)
                # Preserve open holes at the path while avoiding a uniform grid.
                ranks=np.argsort(-(np.minimum(distances,11.)+np.array([self.rng.random() for _ in points])*2.4))
                for j in ranks[:120]:
                    if self.add(key,points[j],row,zone,props["evidence"],"在同栋航片冠群根域内，按疏密、地面和同址视线补全。"):
                        points.pop(int(j))
                        break

    def result(self):
        self.palm_rows()
        self.key_trees()
        self.fill()
        phases=Counter(r["habit"] for r in self.rows)
        totals=Counter(r["zone"] for r in self.rows)
        assert len({r["id"] for r in self.rows})==len(self.rows)
        assert not any(self.guard.covers(Point(r["root_xyz_m"][:2])) for r in self.rows)
        assert not any(Point(r["root_xyz_m"][:2]).distance(Point(xy))<LAMP_RADIUS for r in self.rows for xy in LAMPS)
        return {"geometry_revision":REVISION,"entity_id":ENTITY,"coordinate_reference":{"name":"V01 local XYZ",
                    "base_crs":"EPSG:32649","origin_E_N_m":ORIGIN,"vertical_display":"EGM2008 H0=0","unit":"m"},
                "source_support_sha256":self.floor.index["source"],"source_support_archive_sha256":digest(SUPPORT),
                "root_guard_sha256":digest(GUARD),"survey_sha256":digest(SURVEY),"counts_by_habit":dict(phases),
                "counts_by_zone":dict(totals),"trees":self.rows,"retained_trees":self.prior,
                "suppressed_legacy_trees":self.held,"unplaced_survey_anchors":self.hold_anchors,
                "lamp_root_clear_m":LAMP_RADIUS,"lamp_xy_m":LAMPS,"handoff_root_reserve_xy_m":[114,466,122,488],
                "view_guides":VIEW_GUIDES,"data_note":"树根 XY 为同址证据约束下的布置，Z 从锁定保存支承命中；冠幅为生成目标半径。"}


if __name__=="__main__":
    if read(SUPPORT_INDEX)["source"]!=digest(GRADED):
        raise RuntimeError("衔接支承必须来自同一保存地形版本。")
    planned=Planner().result()
    save_clearance_grid()
    planned["clearance_archive_sha256"]=digest(CLEARANCE)
    write(PLACEMENT,planned)
    print("R16 tree placement",len(planned["trees"]),planned["counts_by_habit"],
          "retained/suppressed",len(planned["retained_trees"]),len(planned["suppressed_legacy_trees"]),
          "unplaced",planned["unplaced_survey_anchors"],flush=True)
