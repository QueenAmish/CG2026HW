"""Fit editable markings to the MLS ground and record field-specific appearance masks."""

from collections import Counter, defaultdict
from math import acos, pi, sqrt
import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.strtree import STRtree

from sports_common import FROZEN, HERE, INDEX, MODS, ORIGINAL_SLOT, PLAN, V02, put, read, sha
from survey_sports import frame, frozen_fields, polygons, signed_sports


EAST_PITCH="way/613244308"
WEST_PITCH="way/1100873669"
EAST_TRACK="relation/9086264"
WEST_TRACK="way/1100873670"
WEST_STADIUM="way/572066134"
SWIM="relation/4006663"
EAST_TENNIS="way/262345165"
EAST_VOLLEY="way/262345164"
PERMUTATIONS=[(0,0),(.95,0),(-.95,0),(0,.9),(0,-.9),(1.7,1),(-1.7,1),(1.7,-1),
              (-1.7,-1),(2.6,0),(-2.6,0),(0,2.1),(0,-2.1),(1.9,-2.8),(-1.9,-2.8),
              (1.9,2.8),(-1.9,2.8),(0,-3.3),(0,3.3)]


def arc(cx,cy,rx,angles):
    return np.column_stack([cx+rx*np.cos(angles),cy+rx*np.sin(angles)])


def band(curves,width,limit):
    shapes=[l.buffer(width*.5,cap_style="flat",join_style="round") for l in curves]
    return sh.make_valid(sh.union_all(shapes,grid_size=.00005).intersection(limit))


def line(*points):
    return LineString(points)


def local(geometry,center,basis):
    return sh.transform(geometry,lambda coordinates: coordinates@basis+center)


def paint(plan,key,shape,kind,confidence,axis=None):
    if shape.area>.005:
        data={"field":key,"finish":kind,"confidence":confidence,"plan_m2":round(shape.area,3),
              "geometry":mapping(shape)}
        if axis is not None:
            data["axis"]=axis.tolist()
        plan["zones"].append(data)


def mark(plan,key,geom,limit,width,confidence,offset,finish="chalk"):
    piece=band(geom,width,limit)
    if piece.area>.002:
        plan["marks"].append({"field":key,"geometry":piece,"finish":finish,"confidence":confidence,
                              "offset":offset,"width":width})


def soccer(plan,key,footprint,safe):
    center,basis,(length,width)=frame(footprint)
    bounds=footprint.intersection(safe)
    paint(plan,key,footprint,"east_turf" if key==EAST_PITCH else "west_turf",
          "photo_estimated",basis[0])
    # Keep the game rectangle parallel to the signed inset and size it inside the grass envelope.
    size_l=length-9.5 if key==EAST_PITCH else length-9.1
    size_w=width-5.9 if key==EAST_PITCH else width-5.1
    hx,hy=size_l*.5,size_w*.5
    while not bounds.buffer(.04).covers(local(box(-hx,-hy,hx,hy),center,basis)) and hx>length*.39:
        hx-=.35;hy-=.16
    field=box(-hx,-hy,hx,hy)
    strokes=[field.boundary,line((0,-hy),(0,hy)),Point(0,0).buffer(9.15,quad_segs=32).boundary]
    dots=[Point(0,0)]
    for side in (-1,1):
        goal_x=side*hx
        # Mark only the three edges within the field. The goal line is already shared.
        for depth,halfspan in ((16.5,20.16),(5.5,9.16)):
            middle=side*(hx-depth)
            strokes.append(line((goal_x,-halfspan),(middle,-halfspan),(middle,halfspan),(goal_x,halfspan)))
        px=side*(hx-11)
        dots.append(Point(px,0))
        end=acos(5.5/9.15)
        arc_xy=arc(px,0,9.15,np.linspace(pi-end,pi+end,32))
        if side==-1:
            arc_xy[:,0]=2*px-arc_xy[:,0]
        strokes.append(LineString(arc_xy))
        for s in (-1,1):
            x,y=goal_x,s*hy
            angle=np.linspace(0,pi*.5,12)
            strokes.append(LineString(np.column_stack([x-side*np.cos(angle),y-s*np.sin(angle)])))
        fixture(plan,key,f"GOAL/{'A' if side==-1 else 'B'}","soccer_goal",center+np.array([goal_x,0])@basis,
                basis*side,0,"photo_estimated" if key==EAST_PITCH else "inferred")
    mark(plan,key,[local(s,center,basis) for s in strokes],bounds,.105,"inferred",.004)
    mark(plan,key,[local(p.buffer(.09,quad_segs=10).boundary,center,basis) for p in dots],
         bounds,.08,"inferred",.004)
    plan["fits"].append({"id":key,"kind":"soccer","play_m":[round(hx*2,2),round(hy*2,2)],
                        "verified_ground_m2":round(bounds.area,2)})


def capsule_stations(straight):
    t=np.linspace(-straight*.5,straight*.5,67)
    a=np.linspace(pi*.5,-pi*.5,83)
    b=np.linspace(-pi*.5,-pi*1.5,83)
    zero=np.zeros_like(t)
    anchor=np.concatenate([np.column_stack([t,zero]),np.tile([straight*.5,0],(len(a),1)),
                           np.column_stack([t[::-1],zero]),np.tile([-straight*.5,0],(len(b),1))])
    norm=np.concatenate([np.tile([0,1],(len(t),1)),np.column_stack([np.cos(a),np.sin(a)]),
                         np.tile([0,-1],(len(t),1)),np.column_stack([np.cos(b),np.sin(b)])])
    return anchor,norm


def inset_radii(outside,anchors,normals,nominal):
    valid=[]
    for pt,direction in zip(anchors,normals):
        ray=line(pt,pt+direction*(nominal+2.5))
        hit=ray.intersection(outside)
        projected=(sh.get_coordinates(hit)-pt)@direction
        valid.append(min(nominal,float(np.max(projected))-.20))
    observed=np.asarray(valid)
    # Spread every local inward correction over several bearing samples along the curved boundary.
    cautious=np.min([np.roll(observed,i) for i in range(-3,4)],axis=0)
    smoothed=np.mean([np.roll(cautious,i) for i in range(-4,5)],axis=0)
    return np.minimum(observed,smoothed)


def effective_track(plan,key,footprint,safe,fields):
    east=key==EAST_TRACK
    pitch=fields[EAST_PITCH if east else WEST_PITCH][1]
    outside=footprint if not east else Polygon(footprint.exterior)
    center,basis,(length,width)=frame(outside)
    if east:
        a,b=np.asarray([(317.2,-133.7),(403.3,-142.6)])
        axis=(b-a)/np.linalg.norm(b-a)
        across=np.array([-axis[1],axis[0]])
        basis=np.array([axis,across]);center=(a+b)*.5-across*44.8
        straight=np.linalg.norm(b-a)
        inner,count,spacing=34.95,8,1.16
    else:
        straight=length-width
        inner,count,spacing=width*.5-8.3,6,1.14
    anchors,normals=capsule_stations(straight)
    anchors=anchors@basis+center
    normals=normals@basis
    nominal=inner+count*spacing
    outer=inset_radii(outside,anchors,normals,nominal)
    if np.min(outer)<=inner+count*.75:
        raise ValueError(f"跑道概要不足以拟合连续分道 {key}")
    def positions(radii):
        return anchors+normals*np.broadcast_to(radii,(len(normals),))[:,None]
    grass_inside=Polygon(positions(inner-.17))
    matched_pitch=pitch.intersection(grass_inside)
    run_surface=outside.difference(grass_inside)
    if east:
        paint(plan,key,outside.difference(matched_pitch),"red_apron","photo_estimated")
    else:
        paint(plan,key,grass_inside,"track_verge","inferred")
    paint(plan,key,run_surface,"east_track" if east else "west_track","photo_estimated")
    scope=run_surface.intersection(safe)
    fractions=[]
    for i in range(count+1):
        radius=inner+(outer-inner)*i/count
        path=positions(radius)
        contour=LineString(np.vstack([path,path[0]]))
        fraction=contour.intersection(scope).length/contour.length
        fractions.append(round(fraction,5))
        mark(plan,key,[contour],scope,.055 if i else .061,"photo_estimated" if east else "inferred",.004)
    # Distinguish the visible eastern sprint-tail body and its short, faded race marks.
    if east:
        stretch=box(-86,-54,87,-inner)
        straight_zone=local(stretch,center,basis).intersection(run_surface)
        paint(plan,key,straight_zone,"east_track","photo_estimated")
        curve=[]
        for lane in range(count+1):
            y=-(inner+lane*spacing)
            short=LineString([(-86,y),(-straight*.5-.2,y)])
            far=LineString([(straight*.5+.2,y),(87,y)])
            curve.extend([short,far])
            if lane<count:
                x=-52+lane*.37
                curve.append(line((x,y),(x,y-spacing+.05)))
        curve.append(line((48,-inner),(48,-inner-count*spacing)))
        mark(plan,key,[local(c,center,basis) for c in curve],straight_zone.intersection(safe),.046,
             "inferred",.004)
    plan["fits"].append({"id":key,"kind":"running","lanes_inferred":count,"display_lane_m":spacing,
                        "straight_m":round(straight,3),"display_inner_radius_m":round(inner,3),
                        "min_inferred_lane_m":round(float(np.min(outer-inner)/count),3),
                        "supported_lane_center_fractions":fractions,
                        "infield_track_overlap_avoided_m2":round(pitch.area-matched_pitch.area,2)})
    return matched_pitch


def fixture(plan,key,suffix,kind,center,basis,span,status):
    plan["fixtures"].append({"id":f"R17/SPORT/{key.replace('/','-')}/{suffix}",
                            "field":key,"kind":kind,"center":center.tolist(),"axes":basis.tolist(),
                            "span":span,"confidence":status})


def tennis_geometry():
    dx,dy=11.885,5.485
    play=box(-dx,-dy,dx,dy)
    curves=[play.boundary,line((-dx,-4.115),(dx,-4.115)),line((-dx,4.115),(dx,4.115)),
            line((-6.4,-4.115),(-6.4,4.115)),line((6.4,-4.115),(6.4,4.115)),
            line((-6.4,0),(6.4,0)),line((-dx,0),(-dx+.10,0)),line((dx,0),(dx-.10,0))]
    return play,curves,[(0,-6.42),(0,6.42)]


def volleyball_geometry():
    play=box(-9,-4.5,9,4.5)
    curves=[play.boundary,line((-3,-4.5),(-3,4.5)),line((3,-4.5),(3,4.5)),line((0,-4.5),(0,4.5))]
    return play,curves,[(0,-5.31),(0,5.31)]


def basket_geometry():
    play=box(-14,-7.5,14,7.5)
    curves=[play.boundary,line((0,-7.5),(0,7.5)),Point(0,0).buffer(1.8,quad_segs=24).boundary]
    for side in (-1,1):
        hoop=side*12.425
        yarc=sqrt(6.75**2-5.625**2)
        near=side*(12.425-yarc)
        angles=np.linspace(-np.arctan2(5.625,yarc),np.arctan2(5.625,yarc),37)
        three=np.column_stack([side*(12.425-6.75*np.cos(angles)),6.75*np.sin(angles)])
        curves.extend([LineString(three),line((side*14,-5.625),(near,-5.625)),
                       line((side*14,5.625),(near,5.625)),
                       line((side*14,-2.45),(side*8.2,-2.45),(side*8.2,2.45),(side*14,2.45)),
                       LineString(np.column_stack([side*(8.2-1.8*np.cos(np.linspace(-pi*.5,pi*.5,20))),
                                                  1.8*np.sin(np.linspace(-pi*.5,pi*.5,20))])),
                       LineString(np.column_stack([hoop-side*1.25*np.cos(np.linspace(-pi*.5,pi*.5,18)),
                                                  1.25*np.sin(np.linspace(-pi*.5,pi*.5,18))]))])
    return play,curves,[(-14.62,0),(14.62,0)]


# (playing axis across the longer mapped axis, rows, columns, along/side center spacing).
COURTS={
    "way/262345158":(True,1,6,0,18.3), "way/262345163":(True,1,5,0,18.8),
    EAST_VOLLEY:(False,1,1,0,0), EAST_TENNIS:(False,2,2,35.1,23.5),
    "way/300917753":(True,1,3,0,18.2), "way/301319389":(True,1,3,0,18.6),
    "way/301319390":(False,1,1,0,0), "way/540000491":(True,1,2,0,18.2),
    "way/658734217":(False,2,1,34.8,0), "way/954128484":(True,1,4,0,18.4),
    "way/954128485":(True,1,4,0,18.9),
}
COURT_FORMS={"basketball":basket_geometry,"tennis":tennis_geometry,"volleyball":volleyball_geometry}


def courts(plan,key,kind,footprint,safe):
    center,basis,_=frame(footprint)
    across,rows,cols,spx,spy=COURTS[key]
    if across:
        basis=np.array([basis[1],-basis[0]])
    internal,curves,feet=COURT_FORMS[kind]()
    support=footprint.intersection(safe)
    cleared=support.buffer(-.035)
    status="photo_estimated" if key==EAST_TENNIS else "inferred"
    exterior="volley_sand_finish" if key==EAST_VOLLEY else ("tennis_border" if kind=="tennis" else "court_border")
    paint(plan,key,support,exterior,"photo_estimated" if key==EAST_VOLLEY else status)
    if key==EAST_VOLLEY:
        green=local(box(-26,-8.5,.8,8.5),center,basis).intersection(support)
        paint(plan,key,green,"volley_green_border","photo_estimated",basis[0])
        center=center+np.array([-8.25,-2.45])@basis
        plan["withheld"].append({"id":key,"court":"东侧浅色铺面",
                                 "why":"航片无法确认此浅色分区有排球线、网及立杆"})
    placed=[]
    for i in range(rows):
        for j in range(cols):
            nominal=np.asarray([(i-(rows-1)*.5)*spx,(j-(cols-1)*.5)*spy])
            choice=None
            for nudge in PERMUTATIONS:
                anchor=center+(nominal+nudge)@basis
                poly=local(internal,anchor,basis)
                if any(poly.distance(other)<.7 for other in placed):
                    continue
                if not all(cleared.covers(Point(anchor+np.asarray(p)@basis)) for p in feet):
                    continue
                clipped=poly.intersection(support)
                score=clipped.area/poly.area
                if score>=.975 and (choice is None or score>choice[0]):
                    choice=(score,anchor,poly)
                if score>.9998:
                    break
            if choice is None:
                plan["withheld"].append({"id":key,"court":[i+1,j+1],"why":"边界或实网支承不足"})
                continue
            ratio,anchor,poly=choice
            placed.append(poly)
            finish=("tennis_play" if kind=="tennis" else ("volley_play" if kind=="volleyball"
                    else ("basket_play" if (j%3!=2 or cols==1) else "basket_play_faded")))
            paint(plan,key,poly.intersection(support),finish,
                  "photo_estimated" if key==EAST_VOLLEY else status,basis[0])
            if kind=="basketball":
                for pole in (-1,1):
                    keyzone=box(8.2,-2.45,14,2.45) if pole==1 else box(-14,-2.45,-8.2,2.45)
                    paint(plan,key,local(keyzone,anchor,basis).intersection(support),"basket_key",status)
            suffix=f"COURT/{i+1:02d}-{j+1:02d}"
            mark(plan,key,[local(s,anchor,basis) for s in curves],support,.05,status,.006,
                 "court_chalk")
            if kind=="basketball":
                for side in (-1,1):
                    point=anchor+np.asarray([14.62*side,0])@basis
                    fixture(plan,key,suffix+("/HOOP/A" if side==-1 else "/HOOP/B"),"basket_hoop",
                            point,basis*side,0,status)
            else:
                fixture(plan,key,suffix+"/NET",kind+"_net",anchor,basis,abs(feet[0][1]),status)
            plan["fits"].append({"id":key,"kind":kind,"part":suffix,"center":anchor.tolist(),
                                 "long_axis":basis[0].tolist(),"actual_overlap":round(ratio,6),
                                 "confidence":status})


def sports_layout():
    signed=read(INDEX)
    fields=frozen_fields()
    records=[]
    for record,(xyz,face,slots,_) in signed_sports():
        if ORIGINAL_SLOT in record["slots"]:
            records.append((record,xyz))
    triangles=np.concatenate([x[1] for x in records])
    geom=sh.polygons(triangles[:,:,:2])
    coverage=sh.union_all(geom,grid_size=.0001)
    mass=read(FROZEN)["mass_outlines"]
    bbox=box(*coverage.bounds)
    blocked=sh.union_all([sh.make_valid(shape(r["shape"])).buffer(.18) for r in mass
                          if sh.intersects(sh.envelope(shape(r["shape"])),bbox)],grid_size=.001)
    safe=coverage.difference(blocked)
    plan={"signed_sha256":signed["sha256"],"index":signed["records"],"zones":[],"marks":[],
          "fixtures":[],"fits":[],"withheld":[],"protected":round(coverage.intersection(blocked).area,3)}
    paint(plan,WEST_STADIUM,fields[WEST_STADIUM][1],"stadium_apron","inferred")
    paint(plan,SWIM,fields[SWIM][1],"former_pool_dry","documented")
    for track_id,pitch_id in ((WEST_TRACK,WEST_PITCH),(EAST_TRACK,EAST_PITCH)):
        inside=effective_track(plan,track_id,fields[track_id][1],safe,fields)
        soccer(plan,pitch_id,inside,safe)
    for identity in COURTS:
        tags_,footprint=fields[identity]
        courts(plan,identity,tags_["sport"],footprint,safe)
    return plan,triangles,geom,coverage


def drape(plan,xyz,ground):
    layers=defaultdict(list)
    for layer in plan.pop("marks"):
        layers[(layer["field"],layer["finish"],layer["offset"])].append(layer)
    spatial=STRtree(ground)
    gradients=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0])
    draped=[]
    overlap_removed={}
    for (field,finish,offset),entries in layers.items():
        shapes=[layer["geometry"] for layer in entries]
        # The union keeps one editable paint surface where arcs and runway extension stripes meet.
        mask=sh.union_all(shapes,grid_size=.00005)
        observed=sorted({layer["confidence"] for layer in entries})
        widths=sorted({layer["width"] for layer in entries})
        overlap=max(0.,sum(g.area for g in shapes)-mask.area)
        if overlap>.0001:
            overlap_removed[field]=round(overlap,6)
        candidates=spatial.query(mask,predicate="intersects")
        overlaps=sh.intersection(ground[candidates],mask)
        vert=[];faces=[];dedup={}
        for face,piece in zip(candidates,overlaps):
            if piece.area<1e-8:
                continue
            base=xyz[face][0];normal=gradients[face]
            for tri in polygons(sh.constrained_delaunay_triangles(piece)):
                if tri.area<1e-8:
                    continue
                ring=np.asarray(sh.orient_polygons(tri).exterior.coords)[:3]
                heights=base[2]-(ring-base[:2])@(normal[:2]/normal[2])+offset
                ids=[]
                for pt in np.column_stack([ring,heights]):
                    coords=tuple(np.round(pt,6))
                    if coords not in dedup:
                        dedup[coords]=len(vert)
                        vert.append(coords)
                    ids.append(dedup[coords])
                if len(set(ids))==3:
                    faces.append(ids)
        if faces:
            draped.append({"id":f"R17/SPORT/{field.replace('/','-')}/PAVEMENT-MARKS","field":field,
                           "finish":finish,"confidence":observed[0],"source_confidences":observed,
                           "offset_m":offset,"plan_m2":round(mask.area,4),"stroke_sizes_m":widths,
                           "vertices":vert,"faces":faces})
    if len({row["id"] for row in draped})!=len(draped):
        raise ValueError("同一场地标线需要共享同一饰面和表面高度")
    plan["marking_plan_overlap_removed_m2"]=overlap_removed
    return draped


def make_evidence(plan):
    local_photo=V02/"第19批白模验收记录/工作暂存/yingdong001/private/sat-google20.jpg"
    records=[]
    catalog=frozen_fields()
    for field,(tags,geometry) in catalog.items():
        fits=[x for x in plan["fits"] if x["id"]==field]
        status=("photo_estimated" if field in {EAST_TRACK,WEST_TRACK,WEST_PITCH,EAST_PITCH,EAST_TENNIS}
                else ("documented" if field in {SWIM,"way/575238633"} else "inferred"))
        sources=["R09-OPEN","M3-OSM"]
        if field in {EAST_TRACK,EAST_PITCH,EAST_TENNIS,EAST_VOLLEY}:
            sources+=["YD-ORTHO","YD-2026"]
        if field in {WEST_TRACK,WEST_PITCH,WEST_STADIUM}:
            sources+=["WEST-PHOTO"]
        if field in {SWIM,"way/575238633"}:
            sources+=["POOL-2025","POOL-2026"]
        records.append({"id":field,"mode":tags["leisure"],"sport":tags.get("sport"),"source_ids":sources,
                        "display_status":status,"control_extent_m":list(geometry.bounds),"fits":fits})
    put(HERE/"evidence.json",{
        "project_scope":"R17 广州南校园室外运动场",
        "baseline":plan["signed_sha256"],
        "sources":{
            "R09-OPEN":{"file":str(FROZEN.relative_to(V02)),"measured":"V01 冻结平面索引"},
            "M3-OSM":{"file":"M3-全校园环境集成/全校园空间要素.json","documented":"球类类型和场地名"},
            "YD-ORTHO":{"file":str(local_photo.relative_to(V02)),"sha256":sha(local_photo),
                        "license":"工作站私有取证，原图在原资料目录","orientation":"页面向北，时间待核"},
            "YD-2026":{"url":"https://www.sysu.edu.cn/news/info/2161/1450511.htm","date":"2026-11-07"},
            "YD-FOOTBALL":{"url":"https://www.sysu.edu.cn/news/info/1901/1480211.htm","date":"2026-12-06"},
            "WEST-PHOTO":{"url":"https://bus.sysu.edu.cn/PhotoGallery/Campus","orientation":"斜向全场，拍摄日待核"},
            "POOL-2025":{"url":"https://zwc.sysu.edu.cn/article/781","documented":"旧室外泳池拆除"},
            "POOL-2026":{"url":"https://zwc.sysu.edu.cn/article/942","documented":"后续施工交通"}
        },"fields":records,"withheld":plan["withheld"]})


def main():
    plan,xyz,ground,coverage=sports_layout()
    markings=drape(plan,xyz,ground)
    plan["geometry"]=[{k:v for k,v in x.items() if k not in {"vertices","faces"}} for x in markings]
    plan["aggregate"]={"slot_m2":round(coverage.area,3),"source_triangles":len(xyz),
                       "markings_m2":round(sum(x["plan_m2"] for x in markings),3),
                       "fixture_candidates":len(plan["fixtures"]),
                       "court_fits":dict(Counter(x["kind"] for x in plan["fits"]))}
    make_evidence(plan)
    put(PLAN,plan)
    put(MODS,{"markings":markings,"fixtures":plan["fixtures"]})
    print(plan["aggregate"],"lack of support",plan["withheld"],flush=True)


if __name__=="__main__":
    main()
