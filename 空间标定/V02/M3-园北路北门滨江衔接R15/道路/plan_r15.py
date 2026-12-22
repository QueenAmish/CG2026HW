"""Build the R15 road context, its native TIN crop and editable paving controls."""

import gzip
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import substring


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R09=V02/"M3-核心区步行接合R09"
R07=V02/"M3-北门广场精修R07"
R11=V02/"M3-松园湖白模复核R11"
WORK=HERE/"取证暂存"
TIN=R09/"接地网格/精修后连续地表.npz"
PIN="b75ac5f2eddf4fdac272c6c26a1246b0a078b1888505ad7710f02336755aa0d3"
REVISION="R15-CAMPUS-ROAD-WHITE-02"
PLAN=HERE/"道路裁接与铺边.json.gz"
sys.dont_write_bytecode=True
sys.path.insert(0,str(R11/"道路"))
from audit_ground import Mesh
sys.path.insert(0,str(R11/"铺石"))
from plan_finish import clipped_cells


SEAM_E=(369.54,516.416)
CAR_HARD={2,9}
STONE_HARD={123,211}
OTHER_HARD={1,7,8,14,15,47,72,100,119,201,202,203,204,212,213,214}
SOIL={0,5,10,13,19,31,42,46,52,71,99,120,130,142}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def flattened(s):
    if s.geom_type=="Polygon":
        if s.area>2.e-8:
            yield s
    else:
        for p in getattr(s,"geoms",()):
            yield from flattened(p)


def as_poly(s):
    return sh.union_all(list(flattened(s)),grid_size=.000002)


def triangulate(polygon):
    for p in flattened(polygon):
        for t in sh.constrained_delaunay_triangles(p).geoms:
            if t.area>2.e-8:
                yield np.asarray(sh.orient_polygons(t).exterior.coords[:3],dtype=float)


def projected(a):
    p=sh.polygons(a[:,:,:2])
    return p[sh.area(p)>3.e-8]


def where(a,domain):
    l,s,e,n=domain.bounds
    mn,mx=a[:,:,:2].min(axis=1),a[:,:,:2].max(axis=1)
    return (mn[:,0]<e)&(mn[:,1]<n)&(mx[:,0]>l)&(mx[:,1]>s)


def geo(id_,role,poly):
    return {"type":"Feature","properties":{"id":id_,"role":role,"area_m2":poly.area},"geometry":mapping(poly)}


def bundle(features):
    return {"type":"FeatureCollection","features":features}


def routes(frozen):
    roads={r["osm_id"]:shape(r["geometry_local"]) for r in frozen["roads"]}
    west=roads["way/301016543"]
    c=substring(west,west.project(Point(*SEAM_E)),west.length)
    cn=roads["way/300917758"]
    cn=LineString(list(cn.coords)[::-1])
    a,b=list(cn.coords)[-1],list(roads["way/999069195"].coords)[0]
    branch=roads["way/1554389150"]
    link=substring(branch,branch.project(Point(a)),branch.project(Point(b)))
    foot=roads["way/999069195"]
    return (c,cn,link,foot)


def workspans(frozen):
    a,b,c,d=routes(frozen)
    para=read(R07/"北门广场地形与铺装.json")
    plaza=shape(para["plaza_raw"])
    tongue=as_poly(shape(para["plaza_display"]).difference(plaza))
    water=as_poly(sh.union_all([shape(r["geometry_local"]) for r in frozen["water"] if r["osm_id"]=="way/291549766"]))
    # Take the same native strip on both sides of each axial geometry, with a
    # compact route apron at the stone junction and the actual R07 tongue.
    coords=np.asarray(a.coords)
    direction=coords[1]-coords[0]
    clip_return=coords[0]-.98*direction/np.linalg.norm(direction)
    approach=LineString([clip_return,*coords])
    west=as_poly(approach.buffer(6.65,cap_style="flat").union(Point(a.coords[-1]).buffer(7.4))
                 .intersection(box(123.,470.,369.5401,656.)).difference(water))
    east=as_poly(b.buffer(6.20,cap_style="flat").union(Point(b.coords[-1]).buffer(5.2)).difference(water).difference(west))
    feet=as_poly(c.buffer(3.3,cap_style="flat").union(d.buffer(3.0,cap_style="flat")).union(tongue)
                 .difference(plaza).difference(water).difference(west).difference(east))
    total=as_poly(sh.union_all([west,east,feet]))
    return {"yuanbei":west,"yixian_east":east,"northgate_foot":feet},total,tongue,plaza,water


def direct_tin():
    if digest(TIN)!=PIN:
        raise ValueError("R15 当前 R09 原连续地表与 R14 同源指标不符。")
    with np.load(TIN) as s:
        vertices=s["vertices"]
        faces=s["faces"]
    p=vertices[faces[:,:3]]
    mask=where(p,box(140.,501.,380.,671.))
    return p[mask],faces[mask,3],np.flatnonzero(mask)


def source_role(code,ped):
    if code in CAR_HARD:
        return "motor"
    if code in STONE_HARD:
        return "pedestrian" if ped else "shared_stone"
    if code in OTHER_HARD:
        return "pedestrian"
    if code in SOIL:
        return "soft"
    return "adjacent"


def layout(regions,total,terrain,archive):
    vs,codes,source=terrain
    rel=archive["r14_edge"]
    previous=as_poly(sh.union_all(projected(rel)))
    # Only this exact saved R14 tessellation owns the eastern portion.
    cut=as_poly(total.difference(previous))
    grade=Mesh(vs)
    areas={k:[] for k in ("motor","shared_stone","pedestrian","soft","adjacent")}
    mesh=[]
    possible=np.flatnonzero(where(vs,cut))
    for element in possible:
        tri=vs[element]
        plan=Polygon(tri[:,:2])
        if plan.area<1.e-8 or not plan.intersects(cut):
            continue
        plane=(tri[1:,:2]-tri[:1,:2]).T
        for sector,footprint in regions.items():
            if not plan.intersects(footprint):
                continue
            kept=plan.intersection(footprint).difference(previous)
            if kept.area<3.e-8:
                continue
            code=int(codes[element])
            role=source_role(code,sector=="northgate_foot")
            for part in triangulate(kept):
                span=np.linalg.solve(plane,(part-tri[0,:2]).T).T
                z=tri[0,2]+span@(tri[1:,2]-tri[0,2])
                mesh.append([int(source[element]),code,role,np.column_stack([part,z]).round(8).tolist()])
                areas[role].append(part)
    made={k:(as_poly(sh.union_all(sh.polygons(np.asarray(v)))) if v else Polygon()) for k,v in areas.items()}
    area=as_poly(sh.union_all(list(made.values())))
    exact_over=area.intersection(previous).area
    if exact_over>.001:
        raise ValueError("R15 的西接实路与原 R14 地表重叠。")
    return mesh,made,area,previous,grade


def boundary_marks(frozen,terrain,grade):
    lines=routes(frozen)
    codes=terrain[1]
    record=[]
    labels=("园北路车行","逸仙路东线","北湖侧已铺步行","广场步行舌道")
    for label,line in zip(labels,lines,strict=True):
        d=np.linspace(0,line.length,1+int(np.ceil(line.length/.19)))
        p=sh.get_coordinates(sh.line_interpolate_point(line,d))
        z,a=grade.sample(p)
        q=[[*xy,float(alt) if np.isfinite(alt) else None,int(codes[i]) if i>=0 else None] for xy,alt,i in zip(p,z,a,strict=True)]
        record.append({"label":label,"length_m":line.length,"center":mapping(line),"stations":q})
    return record


def tongue_geometry(outline,walk,grade):
    end=np.asarray(walk.coords[-1])
    begin=np.asarray(walk.coords[0])
    along=(end-begin)/np.linalg.norm(end-begin)
    edge_from=np.array([179.73448669333095,645.0947209476736])
    edge_to=np.array([183.1396012908445,644.3727180363372])
    across=edge_to-edge_from
    across/=np.linalg.norm(across)
    normal=np.array([across[1],-across[0]])
    end_z=2.559429
    scale=(2.576351-end_z)/(np.linalg.norm(end-begin))
    upper=LineString([edge_from,end,edge_to])
    frame={"low_node_xyz_m":[*begin,2.576351],"high_node_xyz_m":[*end,end_z],
           "toe_edges_xyz_m":[[*(p),end_z-.006*float(np.dot(p-end,across))] for p in (edge_from,edge_to)],
           "display_crossfall":-.006,"width_m":float(upper.length)}
    x0,y0,x1,y1=outline.bounds
    ground=[]
    for x in np.arange(x0,x1,.38):
        for y in np.arange(y0,y1,.38):
            for piece in triangulate(outline.intersection(box(x,y,x+.38,y+.38))):
                raw=grade.sample(piece)[0]
                inbound=(piece-end)@normal
                fade=np.clip(1.-inbound/1.4,0.,1.)
                target=end_z-.006*((piece-end)@across)+inbound*scale
                raw=np.where(np.isfinite(raw),raw,target)
                z=raw+fade*(target-raw)
                on_toe=sh.distance(sh.points(piece),upper)<.0002
                z[on_toe]=end_z-.006*((piece[on_toe]-end)@across)
                ground.append([-1,14,"pedestrian",np.column_stack([piece,z]).round(8).tolist()])
    # Keep the end band flush at the plaza's own stone interface.
    layout=as_poly(outline.difference(upper.buffer(.07,cap_style="flat")))
    # Only longitudinal sides receive physical curb blocks.
    edge_segments=[]
    for ring in flattened(outline):
        v=np.asarray(ring.exterior.coords)
        for st,en in zip(v[:-1],v[1:],strict=True):
            delta=en-st
            if np.linalg.norm(delta)>2.4 and abs(delta@along)>.91*np.linalg.norm(delta):
                edge_segments.append(LineString([st,en]).buffer(.135,cap_style="flat"))
    trim=as_poly(sh.union_all(edge_segments).intersection(layout)) if edge_segments else Polygon()
    core=layout.difference(trim)
    angle=float(np.degrees(np.arctan2(along[1],along[0])))
    phi=np.radians(angle)
    xaxis=np.array([np.cos(phi),np.sin(phi)])
    yaxis=np.array([-np.sin(phi),np.cos(phi)])
    origin=begin@xaxis
    lateral=begin@yaxis
    pieces=clipped_cells(core,angle,(.82,.58),lateral,(origin,origin+.41),.007,("pedestal",))
    pieces.extend(clipped_cells(trim,angle,(.62,1.8),lateral-.72,(origin,origin),.0048,("edging",),True))
    return ground,pieces,frame


def legacy_footprints(baseline,archive,owned):
    result=[]
    for row in baseline["R09_existing_active_pavers"]:
        if not row["feature_id"].startswith("CAMPUS/PAVE/"):
            continue
        # The R09 archive has separate top/side displays, rather than a closed
        # testable volume per stone. Their top projections give each real joint.
        evidence=archive[row["array"]]
        coverage=as_poly(sh.union_all(projected(evidence),grid_size=.000005))
        units=[]
        inherited_area=0.
        for p in flattened(coverage):
            if p.area<.004 or p.difference(owned).area>.000005:
                continue
            p=p.simplify(.00027,preserve_topology=True)
            inherited_area+=p.area
            hull=p.convex_hull
            if not p.interiors and hull.area-p.area<.000003:
                units.append(np.asarray(sh.orient_polygons(hull).exterior.coords[:-1]).round(7).tolist())
            else:
                units.extend(x.round(7).tolist() for x in triangulate(p) if Polygon(x).area>=.004)
        if not units:
            raise ValueError(f"原 R09 组缺少本阶段内可用石板投影 {row['feature_id']}")
        result.append({**row,"source_projected_area_in_owned_ground_m2":inherited_area,"recovered_closed_outline_candidates":units})
    return result


def main():
    frozen=read(R09/"冻结空间索引.json")
    zones,union,tongue,plaza,water=workspans(frozen)
    masks=bundle([geo(k,"road_context",g) for k,g in zones.items()])
    connections={"datum":"EPSG:32649 V01 origin and meters, project EGM2008 display grade",
                 "R14_approach_boundary_xy_m":[*SEAM_E],
                 "Yuanbei_to_Yixian_turn_xy_m":list(routes(frozen)[0].coords[-1]),
                 "Yixian_to_footpath_link_xy_m":list(routes(frozen)[1].coords[-1]),
                 "plaza_walk_interface_xy_m":list(routes(frozen)[-1].coords[-1]),
                 "geometry_entry_api":"road_r15.apply(scene)","readback_api":"road_r15.review_final(scene)",
                 "gate_pedestrian_tongue":mapping(tongue)}
    write(HERE/"道路工作域.geojson",masks)
    write(HERE/"道路接口.json",connections)
    if "--scope" in sys.argv:
        print("R15 SCOPES",[(k,g.bounds) for k,g in zones.items()],flush=True)
        return
    terrain=direct_tin()
    baseline=read(WORK/"R14接头与R09原铺面索引.json")
    separate={k:as_poly(g.difference(tongue)) for k,g in zones.items()}
    with np.load(WORK/"R14接头与R09原铺面.npz") as archive:
        mesh,made,area,previous,grade=layout(separate,as_poly(union.difference(tongue)),terrain,archive)
        preserved_paving=legacy_footprints(baseline,archive,area)
    inherited=list(mesh)
    pad,panels,gate=tongue_geometry(tongue,routes(frozen)[-1],grade)
    mesh.extend(pad)
    hard=bundle([geo(k,k,made[k]) for k in ("motor","shared_stone","pedestrian")])
    hard_and_tongue=bundle([*hard["features"],geo("gate_tongue","pedestrian_plaza_interface",tongue)])
    # The context can subtract this exact added footprint immediately.
    area=as_poly(area.union(tongue))
    ownership=bundle([geo("road_owned_ground","terrain_including_hard_and_soft",area)])
    plan={"revision":REVISION,"R14_sha256":baseline["source_R14_sha256"],"R09_TIN_sha256":PIN,
          "R09_building_scene_sha256":baseline["source_R09_scene_sha256"],"previous_hard_piece_inventory":preserved_paving,
          "east_handoff_xy_m":[*SEAM_E],"yixian_transition_xy_m":list(routes(frozen)[0].coords[-1]),
          "northgate_pedestrian_interface_xy_m":list(routes(frozen)[-1].coords[-1]),
          "possession":ownership,"planting_exclusion":hard_and_tongue,"work_domains":masks,
          "original_water_boundary":mapping(water),"observed_R07_tongue":mapping(tongue),
          "plaza_lower_edge_reference":mapping(plaza),"northgate_grade_controls":gate,"tongue_closed_units":panels,
          "terra_triangles":mesh,"hard_only_m2":{k:g.area for k,g in made.items()},
          "inherited_face_count":len(inherited),
          "total_base_projection_m2":area.area,"prior_R14_projection_overlap_m2":area.intersection(previous).area,
          "route_profiles":boundary_marks(frozen,terrain,grade)}
    for n,g in (("道路工作域.geojson",masks),("道路精确承托域.geojson",ownership),("道路原硬地.geojson",hard),
                ("道路硬地与排他.geojson",hard_and_tongue)):
        write(HERE/n,g)
    PLAN.write_bytes(gzip.compress(json.dumps(plan,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode(),
                                  mtime=0,compresslevel=6))
    print("R15 PLAN",len(mesh),plan["hard_only_m2"],"gate",len(panels),gate,"recovered",
          [len(x["recovered_closed_outline_candidates"]) for x in preserved_paving],"old overlap",plan["prior_R14_projection_overlap_m2"],
          [(k,g.bounds) for k,g in zones.items()],flush=True)


if __name__=="__main__":
    main()
