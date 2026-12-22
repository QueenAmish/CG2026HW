"""Derive planted ground and hard edges from the accepted R16 surface projection."""
import math
import sys
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import cKDTree
import shapely as sh
from shapely.geometry import Point, LineString, Polygon, box, shape, mapping
from rasterio.features import rasterize
from rasterio.transform import from_origin
from project_r16 import R152,ROADS,BUILD,R09,SCOPE,WORK,REVIEW,ROOT,WHITE,digest,read,write
from plan_links_r16 import footprint,close_seams
from survey_r16 import Mesh

sys.path.insert(0,str(R152))
import turf_plan152 as sward

GARDEN=ROOT/"园林"
BOUNDS=(-50.,318.,165.,517.)
STEP=.10
X0,Y0,X1,Y1=BOUNDS
SHAPE=(round((Y1-Y0)/STEP),round((X1-X0)/STEP))
TRANSFORM=from_origin(X0,Y1,STEP,STEP)
LAMPS=[(57.65,433.45),(60.2,446.8)]


def mask(g):
    return rasterize([(g,1)],out_shape=SHAPE,transform=TRANSFORM,dtype=np.uint8).astype(bool)


def near_border(g):
    return close_seams(g,.004).simplify(.014)


def make_grounds():
    current=read(REVIEW/"四栋片区白模预审.json")
    assert current["passed"] and current["scene_sha256"]==digest(WHITE)
    info=read(WORK/"衔接支承索引.json")["surfaces"]
    records=np.load(WORK/"衔接支承.npz")
    territories=[]
    force=[]
    for row in info:
        role=row["k"];token=row["token"]
        if role in ("R16/SITE/NATIVE","site/world_display_surface/site","site-ground","site-locally-graded",
                    "site.blended_approaches/terrain","R16/FOUNTAIN/APRON") or role.startswith("R16/BUILDING/"):
            triangles=records[token]
            territories.append(footprint(triangles))
            if token+"_lower" in records:
                under=records[token+"_lower"]>0
                if under.any():force.append(footprint(triangles[under]))
            if role=="R16/SITE/NATIVE":
                tags=records[token+"_code"]
                for values in ((9120,),(1,2,7,8,9,14,68,119,123,144)):
                    hits=np.isin(tags,values)
                    if hits.any():force.append(footprint(triangles[hits]))
            if token+"_walk" in records:
                actual=records[token+"_walk"]>0
                if actual.any():force.append(footprint(triangles[actual]))
    data=read(ROADS/"路网与树根避让.geojson")["features"]
    paths=shape(data[0]["geometry"])
    hard=shape(data[1]["geometry"])
    forecourt=shape(data[2]["geometry"])
    with np.load(REVIEW/"东支路交接面.npz") as patch:
        territories.append(footprint(patch["terrain"]))
        for k in ("stone","service","edge"):
            paths=paths.union(footprint(patch[k]).buffer(.006))
    main=near_border(sh.union_all(territories+[forecourt],grid_size=.0002))
    exclusions=force+[hard,paths]
    for path in ("室内地表保护域.geojson","室外接地保留域.geojson"):
        for f in read(BUILD/path)["features"]:
            exclusions.append(shape(f["geometry"]).buffer(.055))
    for f in read(R09/"冻结空间索引.json")["mass_outlines"]:
        g=shape(f["shape"])
        if g.intersects(Polygon(SCOPE)):
            exclusions.append(g.buffer(.105))
    for f in read(BUILD/"超泉/接地与通行留白.geojson")["features"]:
        if f["properties"].get("plantable")==False:
            exclusions.append(shape(f["geometry"]).buffer(.065))
    # Keep trees and repair works out of the two existing street light bases.
    for x,y in LAMPS+[(126.3,417.7),(139.,415.45)]:
        exclusions.append(Point(x,y).buffer(.275))
    open_land=near_border(main.difference(sh.union_all(exclusions,grid_size=.001)))
    return main,open_land,paths


def canopy_conditions(data):
    result=np.zeros(SHAPE,np.float32)
    circles=[]
    for q in data["trees"]+data["retained_trees"]:
        x,y=q["crown_center_xy_m"]
        rx,ry=q["crown_radii_m"]
        angle=math.radians(q["crown_bearing_deg"])
        d=max(rx,ry)*1.33
        r0=max(0,math.floor((Y1-y-d)/STEP));r1=min(SHAPE[0],math.ceil((Y1-y+d)/STEP))
        c0=max(0,math.floor((x-d-X0)/STEP));c1=min(SHAPE[1],math.ceil((x+d-X0)/STEP))
        if r0>=r1 or c0>=c1:continue
        north=Y1-(np.arange(r0,r1)[:,None]+.5)*STEP-y
        east=X0+(np.arange(c0,c1)+.5)*STEP-x
        f=((east*math.cos(angle)+north*math.sin(angle))/rx)**2
        f+=((north*math.cos(angle)-east*math.sin(angle))/ry)**2
        factor=np.clip(1.-.78*f,0.,1.)*(.52 if q.get("habit")=="palm" else .88)
        patch=result[r0:r1,c0:c1];patch[:]=1.-(1.-patch)*(1.-factor)
        r=q["root_exclusion_radius_m"]
        circles.append(Point(*q["root_xyz_m"][:2]).buffer(r))
    return result,sh.union_all(circles)


def generate_understory(ground,tree_area,tree_records,beds):
    rng=np.random.default_rng(165215)
    soft=ground.difference(tree_area.buffer(.025))
    rows=[]
    for key,g in beds.items():
        area=g.intersection(soft)
        if area.is_empty:continue
        if key=="CHAO":
            # A ring of mixed low flowering and evergreen plants, with reserved stone walk gaps.
            gap=.36
        else:gap=.385
        safe=area.buffer(-.225)
        if safe.is_empty:continue
        x0,y0,x1,y1=safe.bounds
        for y in np.arange(y0,y1,gap):
            for x in np.arange(x0,x1,gap):
                u=x+rng.uniform(-.061,.061);v=y+rng.uniform(-.070,.070)
                if not sh.contains_xy(safe,u,v):continue
                scale=float(rng.uniform(.79,1.03));tone=.55+.25*math.sin(u*.46+v*.78)+.16*math.sin(v*1.51-.58*u)
                if key=="CHAO":
                    kind="flower" if tone>.52 and rng.random()>.16 else ("lime" if tone>.41 else "hedge")
                    scale*=.85
                elif key.startswith("LN-N"):
                    kind="wine" if tone>.58 else "hedge"
                elif key=="FS-SE-LOW":
                    kind="shelter" if tone>.41 else "shrub";scale*=.93
                else:
                    kind="lime" if tone>.62 else "hedge"
                rows.append([u,v,kind,scale,float(rng.uniform(0,math.tau)),int(rng.integers(0,6)),key])
    safe=soft.difference(sh.union_all(list(beds.values())).buffer(.085)).buffer(-.47)
    occ=set()
    sh.prepare(safe)
    for q in tree_records["trees"]:
        x,y=q["root_xyz_m"][:2]
        if q.get("habit")=="palm":continue
        maxr=min(5.6,max(q["crown_radii_m"])*.76)
        for j in range(66):
            a=rng.uniform(0,math.tau)
            r=rng.uniform(.76,maxr)
            px=x+math.cos(a)*r;py=y+math.sin(a)*r
            if not sh.contains_xy(safe,px,py):continue
            cell=(round(px/.68),round(py/.68))
            if cell in occ:continue
            f=.5+.24*math.sin(px*.68+py*.13)+.21*math.cos(px*.43-py*.59)
            if rng.random()>.44+f*.54:continue
            occ.add(cell)
            name=str(rng.choice(["shelter","fern","broad","litter","twig","sedge","shrub"],p=[.065,.19,.24,.24,.08,.12,.065]))
            sz=rng.uniform(.57,1.04) if name not in ("shelter","shrub") else rng.uniform(.46,.82)
            rows.append([px,py,name,sz,a,int(rng.integers(0,6)),q["zone"]])
    return rows


def run():
    main,open_land,paths=make_grounds()
    survey=read(GARDEN/"R16园林实景参考分区.geojson")["features"]
    data=read(GARDEN/"乔木根位与冠幅R16.json")
    shade,roots=canopy_conditions(data)
    beds={}
    for f in survey:
        v=f["properties"]
        if v["role"]=="shrub_bed" and v["action"]=="planting_domain":
            g=shape(f["geometry"]).intersection(open_land)
            if g.area>.20:beds[v["component_id"].split("/")[-1]]=g
    pond=shape(read(BUILD/"超泉/接地与通行留白.geojson")["features"][0]["geometry"])
    beds["CHAO"]=pond.buffer(1.40,join_style="mitre").difference(pond.buffer(.14,join_style="mitre")).intersection(open_land)
    patches=sh.union_all(list(beds.values()))
    lawn=near_border(open_land.difference(roots).difference(patches.buffer(.026)))
    sward.X0,sward.Y0,sward.X1,sward.Y1=BOUNDS
    sward.STEP=STEP;sward.NROW,sward.NCOL=SHAPE;sward.AFFINE=TRANSFORM
    sward.DATA=GARDEN
    measured=mask(lawn)
    dist=distance_transform_edt(~mask(pond))*.1
    shadow=np.clip(.88*shade+.25*gaussian_filter(mask(patches).astype(np.float32),2.),0,1)
    img=np.stack((gaussian_filter(measured.astype(np.float32),.53),shadow,
                  np.exp(-dist/3.5)),axis=2)
    Image.fromarray(np.uint8(img.clip(0,1)*255)).save(GARDEN/"短草根层与环境分区.png")
    params=sward.placement(lawn,measured,shadow,dist)
    (GARDEN/"实际草坪投影.wkb").write_bytes(sh.to_wkb(lawn))
    (GARDEN/"原片区重复绿化清退域.wkb").write_bytes(sh.to_wkb(paths.union(main)))
    # Evaluate roots on the level visible in the current geometrically checked placement.
    plants=generate_understory(open_land,roots,data,beds)
    write(GARDEN/"低植布置.json",{"basis":"same-site photography and released upper surfaces","status":"inferred",
          "fields":["x","y","form","scale","turn","variant","survey_zone"],"rows":plants})
    write(GARDEN/"已核草坪与花池域.geojson",{"type":"FeatureCollection","features":[
      {"type":"Feature","properties":{"name":k,"area_m2":g.area},"geometry":mapping(g.simplify(.014))}
      for k,g in beds.items()]})
    # All pre-existing short grass centres within a new hardscape footprint retire in the revision.
    write(REVIEW/"林下与草皮布置.json",{"basis":read(REVIEW/"接缝修后白模.json")["sha256"],
          "bounds":BOUNDS,"roots":len(data["trees"]),"planned_understory":len(plants),"turf":params,
          "soil_and_garden_m2":open_land.area,"physical_bed_areas":{k:round(g.area,2) for k,g in beds.items()},
          "lamp_centres":LAMPS,"turf_mask_sha256":digest(GARDEN/"短草根层与环境分区.png")})
    print("Active garden m2",open_land.area,params,"low planting",len(plants),flush=True)


if __name__=="__main__":run()
