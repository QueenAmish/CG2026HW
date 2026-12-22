"""Lay localized, solid repairs and contact edges against signed road triangles."""

from collections import Counter,defaultdict
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point,Polygon,mapping,shape

from road_detail_data import AVOID, HERE, PLAN, SCOUT, SIGNATURE, TERRAIN, read,write
from road_ground import Ground, blockers,frame


def polygons(g):
    if g.geom_type=="Polygon":
        if g.area>1e-8:
            yield g
    elif hasattr(g,"geoms"):
        for part in g.geoms:
            yield from polygons(part)


def offset(route,s,across):
    p,_,n=frame(route,s)
    return p+n*across


def footprint(route,corners):
    return sh.make_valid(Polygon([offset(route,s,y) for s,y in corners]))


def asphalt_patches(route):
    # Within the real lane. Width and ends vary like old saturated edge repairs.
    for side in (-1,1):
        for i,s in enumerate((8.7,19.2,33.4,48.1,61.2,71.0)):
            if (i+int(side>0))%3==2:
                continue
            length=2.2+(i*13%7)*.46
            outer=side*(2.25+(i%3)*.018)
            inside=side*(1.98-(i%2)*.095)
            yield (footprint(route,[(s,inside+.04*side),(s+.38,outer-.04*side),
                                    (s+length*.47,outer),(s+length,outer-.03*side),
                                    (s+length-.21,inside),(s+length*.54,inside+.11*side)]),
                   "asphalt_shoulder",i%3)
    for i,(s,y) in enumerate(((16.4,-1.46),(43.0,.96),(62.5,-1.0))):
        yield (footprint(route,[(s,y-.16),(s+.11,y+.34),(s+1.7,y+.31),
                                (s+2.2,y+.09),(s+2.09,y-.24),(s+.45,y-.26)]),
               "bitumen_old_patch",i%3)


def concrete_patches(route):
    for i,s in enumerate((12.7,21.8,34.4,48.3,63.1,80.5,91.0)):
        side=-1 if i in (0,2,3,6) else 1
        edge=side*1.62
        inner=side*(1.13+i%3*.074)
        end=s+1.24+(i%4)*.31
        yield (footprint(route,[(s,inner),(s+.07,edge),(end-.06,edge),(end,inner*.94)]),
               "concrete_foot",i%3)
    for i,s in enumerate((26.3,51.6,71.1,86.6)):
        # Narrow contraction-cut trace, in a low part of the existing concrete slab.
        yield (footprint(route,[(s,-1.42),(s+.027,-1.42),(s+.052,1.40),(s+.031,1.40)]),
               "concrete_joint",i%3)


def grit_spots(route):
    # Small variations near the confirmed flush stone margin, with alternate unfilled stretches.
    for i,s in enumerate((9.0,15.0,28.2,37.2,50.1,62.9,74.7,77.0)):
        sign=1 if i%3 else -1
        p=4.065*sign
        width=(.068+i%3*.043)*sign
        yield (footprint(route,[(s,p),(s+.21,p+width),(s+1.17+(i%2)*.56,p+width*.5),
                                (s+.88,p-.045*sign),(s+.31,p-width*.31)]),
               "grit_granite_edge",i%3)


def stones(route,case):
    axis_start=3.5 if case=="YX-E" else 11.2
    axis_end=min(route.length-2.8,68.) if case=="YX-E" else min(route.length,72.3)
    limit=1.83 if case=="YX-E" else 1.54
    pitch=.705 if case=="YX-E" else .608
    cross=.590 if case=="YX-E" else .472
    n=int((2*limit)//cross)+1
    for i in range(n):
        y0=-limit+i*cross
        y1=min(y0+cross-.007,limit)
        if y1-y0<.105:
            continue
        stagger=.47*pitch if i%2 else 0
        for j,s in enumerate(np.arange(axis_start-stagger,axis_end,pitch)):
            t0=max(s+.004,axis_start)
            t1=min(s+pitch-.005,axis_end)
            if t1-t0<.11:
                continue
            points=[(t0+.009,y0),(t1-.012,y0),(t1,y0+.008),(t1,y1-.012),
                    (t1-.009,y1),(t0+.012,y1),(t0,y1-.008),(t0,y0+.010)]
            finish="gray_axis_granite" if case=="YX-E" else "warm_lingnan_granite"
            yield footprint(route,points),finish,(i*3+j*7+(j//4)*2)%4


def desired_ground(case,ground,i):
    identity=ground.source(i)
    family=ground.label[i]
    if case=="YX-S":
        return identity.startswith("CAMPUS/PAVE/way/539998327/") and family=="plate"
    if case=="YX-E":
        return identity.startswith("CAMPUS/TERRAIN/") and family=="plate"
    if case=="LN-E":
        return identity.startswith("CAMPUS/TERRAIN/") and family=="asphalt"
    needed="asphalt" if case=="YD-L" else "concrete"
    return identity.endswith("/1") and identity.startswith("CAMPUS/TERRAIN/") and family==needed


def working_mask(case,ground,route,exclude):
    corridor=route.buffer(4.32 if case=="YX-S" else 2.62,cap_style="flat")
    if case=="YX-E":
        protect=[g for i,g in enumerate(ground.g) if not ground.source(i).startswith("CAMPUS/TERRAIN/")]
    elif case=="YX-S":
        protect=[g for i,g in enumerate(ground.g) if not ground.source(i).startswith(("CAMPUS/TERRAIN/","CAMPUS/PAVE/way/539998327/"))]
    else:
        protect=[g for i,g in enumerate(ground.g) if not ground.source(i).startswith("CAMPUS/TERRAIN/")]
    if protect:
        exclude=sh.union(exclude,sh.union_all(protect,grid_size=.0005).buffer(.017),grid_size=.0005)
    wanted=[g for i,g in enumerate(ground.g) if desired_ground(case,ground,i)]
    skin=sh.union_all(wanted,grid_size=.00015).intersection(corridor)
    return sh.difference(skin,exclude,grid_size=.00015),protect


def drape(polygon,ground,case,lift,taper):
    selected=ground.index.query(polygon,predicate="intersects")
    selected=[i for i in selected if desired_ground(case,ground,i) and ground.normz[i]>.88]
    if not selected:
        return None
    overlap=sh.intersection(ground.g[selected],polygon)
    accepted=[]
    points=[];faces=[];refs=Counter();seen={}
    for idx,p in zip(selected,overlap):
        if p.area<1e-8:
            continue
        pos=np.asarray(tuple(p.representative_point().coords)[0])
        base=ground.top(pos)
        if base is None or not desired_ground(case,ground,base[1]):
            continue
        predicted=ground.heights(pos,np.array([idx]))[0]
        if abs(predicted-base[0])>.0015:
            continue
        refs[ground.source(idx)]+=1
        accepted.append(p)
        for poly in polygons(p):
            for small in polygons(sh.constrained_delaunay_triangles(poly)):
                if small.area<1e-8:
                    continue
                ring=np.asarray(sh.orient_polygons(small).exterior.coords)[:3]
                fade=sh.distance(sh.points(ring),polygon.boundary) if taper else np.full(3,.1)
                built_lift=.0012+(lift-.0012)*np.minimum(fade/.065,1.)
                heights=ground.heights(ring,np.full(3,idx))+built_lift
                f=[]
                for point in np.column_stack([ring,heights]):
                    value=tuple(np.round(point,6))
                    if value not in seen:
                        seen[value]=len(points)
                        points.append(value)
                    f.append(seen[value])
                if len(set(f))==3:
                    faces.append(f)
    if not faces:
        return None
    land=sh.union_all(accepted,grid_size=.00001)
    if land.area<polygon.area*.98:
        return None
    projected_area=sh.area(sh.polygons(np.asarray(points)[np.asarray(faces),:2])).sum()
    if projected_area>land.area+.00006 or projected_area<land.area-.00006:
        return None
    for p in points:
        top=ground.top(p[:2])
        if top is None or not (.00045<p[2]-top[0]<lift+.002):
            return None
    controls=[]
    for f in faces:
        center=np.asarray([points[i] for i in f]).mean(0)
        actual=ground.top(center[:2])
        if actual is None or not (.00045<center[2]-actual[0]<lift+.002):
            return None
        controls.append([*np.round(center,6),ground.source(actual[1]),round(float(center[2]-actual[0]),6)])
    return points,faces,controls,land,refs


def fit_case(case,ground,route,guard):
    study=case["id"]
    path={"YX-S":grit_spots,"YX-E":lambda x:stones(x,study),"YD-L":asphalt_patches,
          "LN-E":lambda x:stones(x,study),"KL-H":concrete_patches}[study]
    mask,_=working_mask(study,ground,route,guard)
    geometry=[];features=[];skipped=0;claimed=Polygon()
    for i,(candidate,style,variation) in enumerate(path(route)):
        if candidate.area<.005:
            continue
        candidate=candidate.intersection(mask).difference(claimed)
        stone="granite" in style and "grit" not in style
        lift=.008 if stone else .0035
        for j,part in enumerate(polygons(candidate)):
            if part.area<(.042 if "granite" in style and "grit" not in style else .0045):
                continue
            solid=drape(part,ground,study,lift,taper=not stone)
            if solid is None:
                skipped+=1
                continue
            points,faces,checks,land,refs=solid
            tag=f"R171/ROAD/{study}/{i+1:04d}/{j+1:02d}"
            geometry.append({"id":tag,"case":study,"finish":style,"variant":variation,"meters":round(land.area,5),
                             "lift":lift,"points":points,"faces":faces,"checks":checks,
                             "support":dict(refs),"evidence":case["source"]})
            features.append({"type":"Feature","id":tag,"geometry":mapping(land),
                             "properties":{"id":tag,"kind":"paving","case":study,
                                           "surface":style,"source_component":sorted(refs)}})
            claimed=sh.union(claimed,land,grid_size=.00002)
    return geometry,features,skipped


def landscape_masks(features,source_sha):
    shapes=defaultdict(list)
    refs=defaultdict(set)
    for row in features:
        props=row["properties"]
        key=props["case"]
        shapes[key].append(shape(row["geometry"]))
        refs[key].update(props["source_component"])
    masks=[]
    for key,parts in shapes.items():
        area=sh.union_all(parts,grid_size=.001).buffer(.012).buffer(-.010)
        identity=f"R171/ROAD/{key}"
        masks.append({"type":"Feature","id":identity,"geometry":mapping(area),
                      "properties":{"id":identity,"kind":"paving","component_id":identity+"/CONTACT-FINISH",
                                    "source_component":sorted(refs[key]),"projected_m2":round(area.area,3)}})
    write(HERE/"校道实面园林避让.geojson",{"type":"FeatureCollection",
          "coordinate_contract":"V01 local EPSG:32649 metre east/north","source_sha":source_sha,"features":masks})


def main():
    lookup=read(SCOUT)
    index=read(SIGNATURE)
    solids=[];features=[];cases=[]
    with np.load(TERRAIN) as archive:
        for case in lookup["studies"]:
            if case["id"]=="YX-D":
                continue
            guide=shape(case["control"])
            ground=Ground(case,index["objects"],archive)
            guard,trees=blockers(case,lookup)
            added,shapes,skipped=fit_case(case,ground,guide,guard)
            solids.extend(added);features.extend(shapes)
            counts=dict(Counter(p["finish"] for p in added))
            report={"id":case["id"],"count":len(added),"finish":counts,
                    "plan_m2":round(sum(x["meters"] for x in added),3),
                    "tested_tree_positions":trees,"rejected_samples":skipped}
            cases.append(report)
            print(case["id"],report["count"],report["plan_m2"],report["finish"],skipped,flush=True)
    checks=[q for patch in solids for q in patch["checks"]]
    write(PLAN,{"source_sha":index["source_sha"],"cases":cases,"solids":solids,
                "control_count":len(checks),"component_count":len(solids)})
    write(AVOID,{"type":"FeatureCollection","coordinate_contract":"V01 local EPSG:32649 metre east/north",
                 "source_sha":index["source_sha"],"features":features})
    landscape_masks(features,index["source_sha"])


if __name__=="__main__":
    main()
