"""Reconcile the image annotations with the existing upper surfaces in V01 metres."""
from collections import Counter
import math

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree
import shapely
from shapely.geometry import Point, Polygon, mapping, shape
from shapely.ops import unary_union

from project_r151 import ART, BASE_SHA, CHECK, EXTENT, HALL, LAKE, ORIGIN, PLAZA, R09, R15, WORK, digest, read, write
from survey_plan_r151 import AERIAL, ANCHORS, PALM_PHOTO, crown_groups, hard_layout, planting_layout


# Semantic rules depend on the winning upper triangle and its original material slot.
HARD, SOFT, HALL_SITE, DECK, CITY, WATER, NO_REPAINT = range(1,8)
GROUND = {"R15/CONTEXT/GROUND", "R15/ROAD/NATIVE-GROUND"}
DECK_SURFACES = {PLAZA, "R15/NORTH/R07-PAVING-UNITS"}
DECK_EDGES = "R15/NORTH/SOUTH-R07-PLANTING-EDGES"
CITY_SURFACES = {"R15/CITY/GROUND/city_ground","R15/CITY/GROUND/registered_context",
                 "R15/CITY/GROUND/withheld_planting","R15/CITY/GROUND/edge_paving"}
MASKS = {"turf":1,"understory_soil":2,"light_granite":3,"fine_aggregate":4}
ZONES = ["北湖","园北路与逸仙路","北门广场","滨江"]
SEED = 151254
STEP = .25
X0,Y0,X1,Y1 = EXTENT


def features(rows):
    return {"type":"FeatureCollection",
            "crs":{"type":"name","properties":{"name":"EPSG:32649 V01 local metres"}},
            "origin_easting_northing_m":ORIGIN, "features":rows}


def feature(geom,**properties):
    return {"type":"Feature","properties":properties,"geometry":mapping(geom)}


def floor_semantic(record, slots):
    key=record["id"]
    if key==LAKE or record["role"]=="river":
        return np.full(len(slots),WATER,np.uint8)
    if key==HALL:
        return np.full(len(slots),HALL_SITE,np.uint8)
    if key in DECK_SURFACES:
        return np.full(len(slots),DECK,np.uint8)
    if key in GROUND or key=="SITE-graded-surface":
        names=[m["name"] if m else "" for m in record["materials"]]
        primaries=[i for i,n in enumerate(names) if "湖畔草坡" in n or n=="ground.001"]
        return np.where(np.isin(slots,primaries),SOFT,HARD).astype(np.uint8)
    if key in CITY_SURFACES:
        code=SOFT if key.endswith(("withheld_planting","registered_context")) else CITY
        return np.full(len(slots),code,np.uint8)
    # R15 road surfaces and R14 boundaries, including the stone around the railings.
    code=NO_REPAINT if key==DECK_EDGES or not key.startswith("R15/") else HARD
    return np.full(len(slots),code,np.uint8)


def upper_raster(surfaces, mesh):
    cols,rows=round((X1-X0)/STEP),round((Y1-Y0)/STEP)
    xx=X0+(np.arange(cols)+.5)*STEP
    yy=Y1-(np.arange(rows)+.5)*STEP
    h=np.full((rows,cols),-np.inf,np.float32)
    owner=np.full(h.shape,-1,np.int16)
    support=np.zeros(h.shape,np.uint8)
    for idx,(k,s) in enumerate(surfaces.items()):
        if s["level"] not in (None,0):
            continue
        geometry=mesh[k]
        usable=floor_semantic(s,mesh[k+"_material"])
        low=geometry.min(axis=1)
        high=geometry.max(axis=1)
        xlo=np.clip(np.floor((low[:,0]-X0)/STEP).astype(int),0,cols)
        xhi=np.clip(np.ceil((high[:,0]-X0)/STEP).astype(int),0,cols)
        ylo=np.clip(np.floor((Y1-high[:,1])/STEP).astype(int),0,rows)
        yhi=np.clip(np.ceil((Y1-low[:,1])/STEP).astype(int),0,rows)
        for a,l,r,t,b,code in zip(geometry,xlo,xhi,ylo,yhi,usable):
            if l>=r or t>=b:
                continue
            x,y=xx[None,l:r],yy[t:b,None]
            x_,y_,z_=a[0]
            u,v=a[1]-a[0],a[2]-a[0]
            area=u[0]*v[1]-u[1]*v[0]
            if abs(area)<1.e-9:
                continue
            w1=((x-x_)*v[1]-(y-y_)*v[0])/area
            w2=((y-y_)*u[0]-(x-x_)*u[1])/area
            inside=(w1>=-1.e-6)&(w2>=-1.e-6)&((w1+w2)<=1.+1.e-6)
            z=z_+w1*u[2]+w2*v[2]
            current=h[t:b,l:r]
            choose=inside&(z+1.e-5>=current)
            current[choose]=z[choose]
            owner[t:b,l:r][choose]=idx
            support[t:b,l:r][choose]=code
    return xx,yy,h,owner,support


def exclusion_polygons():
    g=read(R09/"冻结空间索引.json")
    extent=shapely.box(X0-10,Y0-10,X1+10,Y1+10)
    buildings=unary_union([shape(row["shape"]).intersection(extent) for row in g["mass_outlines"]])
    boundaries=read(R15/"北门/室内地表保护域.geojson")
    indoor=unary_union([shape(row["geometry"]) for row in boundaries["features"]])
    water=unary_union([shape(row["geometry_local"]).intersection(extent) for row in g["water"]])
    return buildings.union(indoor), water


def cover_mask(geom,xx,yy):
    if geom.is_empty:
        return np.zeros((len(yy),len(xx)),bool)
    return shapely.intersects_xy(geom,xx[None,:],yy[:,None])


def layout(xx, yy, owner, support, surfaces, buildings, water):
    hard=hard_layout()
    bed=planting_layout()
    protection=unary_union(list(hard.values())[:3])
    root_excluded=buildings.buffer(1.0).union(water.buffer(.34)).union(protection)
    dig=[]
    changed=np.zeros_like(support)
    is_ground=np.isin(support,[SOFT,HALL_SITE,DECK,CITY])
    hall_ids=[i for i,(_,v) in enumerate(surfaces.items()) if v["id"]==HALL]
    gate_ids=[i for i,(_,v) in enumerate(surfaces.items()) if v["id"] in DECK_SURFACES]
    changed[np.isin(owner,hall_ids)]=MASKS["fine_aggregate"]
    changed[np.isin(owner,gate_ids)]=MASKS["light_granite"]
    # The lower city plinth, private indoor land, and the road system keep their material.
    green_block=protection.union(buildings.buffer(.28)).union(water.buffer(.32))
    for name,code,g,sources,hedge in bed:
        g=g.difference(green_block)
        if not g.is_empty:
            paint=cover_mask(g,xx,yy)&is_ground
            changed[paint]=code
            dig.append(feature(g,id=name,display_class=code,sources=sources,hedge=hedge,
                               evidence_state="photo_estimated_layout",upper_surface_grid_area_m2=round(float(paint.sum()*STEP**2),2)))
    for name,g in hard.items():
        # Mark hard routes only on the already-grey hall support and on the north deck.
        hit=cover_mask(g,xx,yy)&np.isin(support,[HALL_SITE,DECK])
        changed[hit]=MASKS["light_granite"]
        dig.append(feature(g,id=name,display_class=MASKS["light_granite"],
                           evidence_state="photo_estimated_layout",sources=[AERIAL]))
    changed[(support==WATER)|(support==NO_REPAINT)]=0
    no_trees=cover_mask(root_excluded,xx,yy)
    for name,g in hard.items():
        if name=="牌坊敞开集散面":
            no_trees |= cover_mask(g.difference(unary_union([shape(d["geometry"]) for d in dig if d["properties"]["display_class"] in (1,2)])),xx,yy)
    allowed=(~no_trees)&(((changed==1)|(changed==2))|(support==SOFT))&np.isin(support,[SOFT,HALL_SITE,DECK,CITY])
    return changed,allowed,dig


def crown_geometry(t):
    if "radius_m" in t:
        p=Point(*t["xyz_m"][:2]).buffer(t["radius_m"],quad_segs=12)
    else:
        x,y=t["xy"]
        rx,ry=t["radii_m"]
        theta=math.radians(t["bearing_deg"])
        a=np.arange(48)*math.tau/48
        c,s=math.cos(theta),math.sin(theta)
        p=Polygon(np.column_stack((x+c*rx*np.cos(a)-s*ry*np.sin(a),y+s*rx*np.cos(a)+c*ry*np.sin(a))))
    return p


def zone_stats(zone, original, revised, groups):
    g=unary_union([a["polygon"] for a in groups if a["zone"]==zone])
    if zone=="北湖":
        g=g.union(shapely.box(114,492,211,621))
    old=[q for q in original if g.covers(Point(q["xyz_m"][:2]))]
    new=[q for q in revised if q["zone"]==zone]
    def describe(records,is_new):
        return {"root_count":len(records),
                "median_height_m":round(float(np.median([t["height_m"] for t in records])),2) if records else None,
                "median_crown_diameter_m":round(2.*float(np.median([math.sqrt(math.prod(t["radii_m"])) if is_new else t["radius_m"] for t in records])),2) if records else None,
                "projected_crown_union_m2":round(unary_union([crown_geometry(t) for t in records]).intersection(g).area,1)}
    return {"working_area_m2":round(g.area,1),"r15":describe(old,False),"r151":describe(new,True)}


def choose_trees(xx,yy,h,allowed,original):
    geom=[]
    for label,zone,xy,radii,heights,spacing,coverage in crown_groups():
        geom.append({"id":label,"zone":zone,"polygon":Polygon(xy),"radii":radii,"heights":heights,
                     "spacing":spacing,"target_cover":coverage})
    by_id={g["id"]:g for g in geom}
    photo=np.asarray(Image.open(WORK/"影像/北湖至北门配准.png")).astype(np.float32)/255.
    # Use green contrast and local shading only within manually checked crown groups.
    v=gaussian_filter(photo[:,:,1]-.52*photo[:,:,0]-.48*photo[:,:,2],2.0)
    l=gaussian_filter(photo.mean(axis=2),3.5)
    color_conf=np.clip(.48+4.2*v-.32*np.maximum(0.,l-.43),.32,1.)
    clearance=distance_transform_edt(allowed)*STEP
    usable=allowed&(clearance>=.52)
    eligible=np.column_stack(np.nonzero(usable))
    xy=np.column_stack((xx[eligible[:,1]],yy[eligible[:,0]]))
    lookup=cKDTree(xy)
    rng=np.random.default_rng(SEED)
    height_ref=read(R09/"树冠试配点位与来源.json")["points"]
    heights=np.asarray([t["xy_z_m"][:2] for t in height_ref])
    chm=cKDTree(heights)
    rows=[]

    def place(x,y,g,radius,height,shape,mode,snap):
        distance,i=lookup.query((x,y),k=1)
        if distance>snap:
            return False
        x1,y1=xy[i]
        a,b=eligible[i]
        if not g["polygon"].buffer(.9).covers(Point(x1,y1)):
            return False
        for q in rows:
            if math.hypot(x1-q["xy"][0],y1-q["xy"][1]) < max(3.35,.58*(radius+sum(q["radii_m"])*.5)):
                return False
        near,j=chm.query((x1,y1))
        reference=height_ref[j] if near<=7.5 else None
        if height is None:
            h_min,h_max=g["heights"]
            clue=float(reference["height_m"]) if reference else rng.triangular(h_min,(h_min+h_max)*.53,h_max)
            height=float(np.clip(clue*rng.uniform(.94,1.10),h_min,h_max+1.5))
        anisotropy=float(rng.uniform(.81,.98))
        bearing=float(rng.uniform(0.,360.))
        rows.append({"group":g["id"],"zone":g["zone"],"xy":[round(float(x1),4),round(float(y1),4)],
                     "raw_candidate_xy_m":[round(float(x),3),round(float(y),3)],
                     "root_adjustment_m":round(float(distance),3),"support_grid_z_m":round(float(h[a,b]),5),
                     "clear_ground_radius_grid_m":round(float(clearance[a,b]),2),"height_m":round(height,2),
                     "radii_m":[round(radius,2),round(radius*anisotropy,2)],"habit":shape,"bearing_deg":round(bearing,2),
                     "source_mode":mode,"source_canopy_height_hint_id":reference["id"] if reference else None,
                     "visual_sources":[AERIAL,PALM_PHOTO] if shape=="palm" else [AERIAL],
                     "source_canopy_hint_m":round(float(reference["height_m"]),2) if reference else None,
                     "evidence_state":"inferred_root_and_height_photo_estimated_crown_group"})
        return True

    missed=[]
    for name,x,y,height,radius,form in ANCHORS:
        mode="paired_palms_observed_individual_stem_inferred" if form=="palm" else "aerial_hand_read"
        if not place(x,y,by_id[name],radius,height,form,mode,3.2):
            missed.append([name,x,y])

    for g in geom:
        gx,gy,hx,hy=g["polygon"].bounds
        region=cover_mask(g["polygon"],xx,yy)
        candidate=usable&region
        target=min(g["polygon"].area*g["target_cover"], candidate.sum()*STEP**2*1.38)
        candidates=[]
        step=g["spacing"]*.71
        for x in np.arange(gx,hx,step):
            for y in np.arange(gy,hy,step):
                px=x+rng.uniform(-.32,.32)*step
                py=y+rng.uniform(-.32,.32)*step
                distance,i=lookup.query((px,py))
                a,b=eligible[i]
                if distance>step*.41 or not region[a,b]:
                    continue
                confidence=float(color_conf[a,b])
                candidates.append((confidence+rng.uniform(0,.37)-distance*.035,px,py,confidence))
        candidates.sort(reverse=True)
        cover=unary_union([crown_geometry(t) for t in rows if t["group"]==g["id"]]).intersection(g["polygon"])
        for _,px,py,confidence in candidates:
            if cover.area>=target:
                break
            lo,hi=g["radii"]
            rad=lo+(hi-lo)*np.clip(.64*confidence+.36*rng.uniform(.12,1),.08,1)
            if place(px,py,g,float(rad),None,"broadleaf","within_aerial_crown_group",step*.42):
                cover=cover.union(crown_geometry(rows[-1]).intersection(g["polygon"]))
    for i,q in enumerate(rows,1):
        q["id"]=f"R151/LANDSCAPE/TREE/{i:03d}"
    return rows,geom,missed,zone_stats


def run():
    ART.mkdir(exist_ok=True)
    records=read(WORK/"R15真实表面索引.json")
    surfaces=records["surfaces"]
    xx,yy,h,owner,support=upper_raster(surfaces,np.load(WORK/"R15真实表面三角组.npz"))
    buildings,water=exclusion_polygons()
    labels,allowed,layout_features=layout(xx,yy,owner,support,surfaces,buildings,water)
    rows,geom,missed,_=choose_trees(xx,yy,h,allowed,records["trees"])
    groups=unary_union([g["polygon"] for g in geom])
    # Rebuild the tree layer only inside the read crown groups. Keep earlier outlying reference trees.
    supersede=set()
    for t in records["trees"]:
        x,y,z=t["xyz_m"]
        overlaps_plan=any(math.hypot(x-r["xy"][0],y-r["xy"][1]) <
                        max(2.5,.55*(t["radius_m"]+max(r["radii_m"]))) for r in rows)
        if groups.buffer(1.8).covers(Point(x,y)) or overlaps_plan:
            supersede.add(t["id"])
    # Render-facing maps remain reproducible without the private aerial once approved.
    # PNG channel categories: grass, understory soil, fine aggregate. Granite is the default.
    rgb=np.stack([(labels==1)*255,(labels==2)*255,(labels==4)*255],axis=2).astype(np.uint8)
    Image.fromarray(rgb).save(ART/"场地表面PBR分区.png")
    layout_features += [feature(g["polygon"],id=g["id"],zone=g["zone"],sources=[AERIAL],
                                interpreted_crown_radius_m=g["radii"],
                                evidence_state="photo_estimated_group") for g in geom]
    triangles=np.load(WORK/"R15真实表面三角组.npz")
    old_water=unary_union([Polygon(face[:,:2]) for key,s in surfaces.items() if s["id"]==LAKE for face in triangles[key]])
    layout_features.append(feature(old_water,id="R15实际显示北湖边缘",sources=["way/291549766",PALM_PHOTO],
                                   evidence_state="existing_display_shore"))
    write(ART/"北湖北门地表与冠群.geojson",features(layout_features))
    write(ART/"树木显示位置与冠幅.json",{"input_sha256":BASE_SHA,"extent_v01_m":EXTENT,
          "modelled_habits":["broadleaf","palm"],"part_ids_protected":["000049","000289"],
          "trees":rows,"superseded_r15_tree_ids":sorted(supersede),"missed_hand_anchors":missed,
          "source_aerial_tiles_sha256":digest(WORK/"影像/影像元数据.json"),
          "source_chm_reference_sha256":digest(R09/"树冠试配点位与来源.json")})
    np.savez_compressed(WORK/"显示地表索引.npz", label=labels, eligible=allowed, owner=owner, z=h, role=support)
    write(CHECK/"树冠条件与地表分区初算.json",
          {"r15_tree_count":len(records["trees"]),"replaced":len(supersede),"r151_candidates":len(rows),
           "retained":len(records["trees"])-len(supersede),
           "old_tree_median_height_m":float(np.median([q["height_m"] for q in records["trees"]])),
           "old_tree_median_diameter_m":float(np.median([2.*q["radius_m"] for q in records["trees"]])),
           "raster_step_m":STEP,"surface_classes_m2":{k:round(float((labels==v).sum()*STEP**2),3) for k,v in MASKS.items()},
           "sectors":{zone:zone_stats(zone,records["trees"],rows,geom) for zone in ZONES},
           "coverage_method":"union of projected display crown envelopes within reviewed crown regions, not field cover"})
    print("tree plan",len(rows),"replace",len(supersede),"left",len(records["trees"])-len(supersede),
          "by zone",Counter(r["zone"] for r in rows),"unplaced aerial anchors",len(missed))


if __name__=="__main__":
    run()
