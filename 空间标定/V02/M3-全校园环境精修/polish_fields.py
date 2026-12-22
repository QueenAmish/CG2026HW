"""Fit the three edited scene junctions on the archived V01 world coordinates."""

import gzip
from math import ceil, floor
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points


ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/"M3-全校园环境集成"
sys.path.insert(0,str(BASE))
from fit_campus import road_nodes, station_gate, zip_compact
from mesh_fields import CampusTIN, GRID, Output, Terrain, append_arrays, digest, height_at, load, polygons, put_gzip, shape2d, triangles, write


SOURCE_SCENE=BASE/"中山大学南校园_全校园环境.blend"
SOURCE_SHA="0e298146de173646a05ec0acf4a887b06ad84dc63824c88acc0da24306ac6299"


def ease(x):
    q=np.clip(x,0.,1.)
    return q*q*(3.-2.*q)


def unit(v):
    return v / np.linalg.norm(v)


def sample(field,xy):
    value=height_at(field,xy)
    if value is None:
        p=Point(xy)
        inds=field.index.query(p,predicate="dwithin",distance=.024)
        if not len(inds):
            raise ValueError(f"地表缺少参考样点 {xy}")
        i=min(inds,key=lambda idx:field.xy[idx].distance(p))
        xy=nearest_points(field.xy[i],p)[0].coords[0]
        value=field.z(xy,int(i))
    return value


def patches(domain,spacing):
    a,b,c,d=domain.bounds
    for x in np.arange(a,c,spacing):
        for y in np.arange(b,d,spacing):
            w=shape2d(domain.intersection(box(x,y,x+spacing,y+spacing)))
            if w.area>5e-8:
                yield from triangles(w)


def area_m2(tri):
    a,b,c=np.asarray(tri)
    a1,b1=b-a,c-a
    return abs(a1[0]*b1[1]-a1[1]*b1[0])*.5


def add_buffer(palette,name,color):
    palette.append({"name":name,"hex":color})
    return len(palette)-1


def row(code,name,role,out,palette,sources):
    return {"id":code,"name":name,"role":role,"vertices":out.vertices,"faces":out.faces,
            "materials":palette,"source_ids":sources}


def prism(out,p,z_top,thickness,material):
    for tri in triangles(p):
        out.add([(*q,z_top(q)) for q in tri],material)
        out.add([(*q,z_top(q)-thickness) for q in reversed(tri)],material)
    for poly in polygons(p):
        for outline in (poly.exterior,*poly.interiors):
            for a,b in zip(outline.coords,list(outline.coords)[1:]):
                aa,bb=z_top(a),z_top(b)
                pair=[(*a,aa-thickness),(*b,bb-thickness),(*b,bb),(*a,aa)]
                out.add(pair[:3],material)
                out.add([pair[0],pair[2],pair[3]],material)


def road_domains(line,shape_world,width,indices):
    active=shape_world
    frames=list(road_nodes(line,55.))
    result=[]
    for i,(a,b,direction) in enumerate(frames):
        start=station_gate(a,direction)
        height=b+direction*width*.35 if i==0 or i==len(frames)-1 else b
        stop=station_gate(height,direction)
        cut=shape2d(active.intersection(start.difference(stop)).intersection(LineString([a,b]).buffer(width)))
        if i+1 in indices:
            result.append(cut)
        if cut.area>.25:
            active=shape2d(active.difference(cut))
    return shape2d(sh.union_all(result))


class RoadFit:
    def __init__(self,tin,geo,info,cfg):
        key=cfg["road_osm_id"]
        raw=next(r for r in geo["roads"] if r["osm_id"]==key)
        self.line=shape(raw["geometry_local"])
        record=next(r["changed_segments"][0] for r in info["roads"] if r["osm_id"]==key)
        self.width=record["width_m"]
        self.domain=road_domains(self.line,shape(record["shape"]),self.width,cfg["road_chunk_numbers"])
        self.start=np.array(self.line.interpolate(0).coords[0])
        self.end=np.asarray(list(road_nodes(self.line,55.))[cfg["road_chunk_numbers"][-1]-1][1])
        self.axis=unit(self.end-self.start)
        self.side=np.array([-self.axis[1],self.axis[0]])
        self.length=float(np.linalg.norm(self.end-self.start))
        self.verge=cfg["road_verge_m"]
        self.end_blend=cfg["road_end_blend_m"]
        forbidden=sh.union_all([shape(o["shape"]) for o in geo["mass_outlines"]],grid_size=GRID).buffer(.42)
        self.outer=shape2d(self.domain.buffer(self.verge,join_style="round").difference(forbidden))
        self.field=tin.surface(self.outer,margin=2.4)
        s=np.linspace(0,self.length,ceil(self.length/.34)+1)
        offsets=np.linspace(-self.width*.46,self.width*.46,13)
        records=[]
        for q in s:
            records.append([sample(self.field,self.xy(q,float(v))) for v in offsets])
        z=np.asarray(records)
        self.center=PchipInterpolator(s,gaussian_filter1d(np.median(z,axis=1),9.1,mode="nearest"))
        side=(np.median(z[:,-4:],axis=1)-np.median(z[:,:4],axis=1))/(offsets[-2]-offsets[1])
        self.cross=PchipInterpolator(s,np.clip(gaussian_filter1d(side,8.0),
                                              -cfg["road_crossfall_cap"],cfg["road_crossfall_cap"]))

    def xy(self,s,v):
        return self.start+float(s)*self.axis+float(v)*self.side

    def uv(self,point):
        off=np.asarray(point)-self.start
        return float(self.axis@off),float(self.side@off)

    def expected(self,point):
        s,v=self.uv(point)
        s=float(np.clip(s,0.,self.length))
        return float(self.center(s)+self.cross(s)*v-.0088*abs(v))

    def profile_weight(self,point):
        s,_=self.uv(point)
        return float(ease(min(s,self.length-s)/self.end_blend))

    def height(self,xy):
        old=sample(self.field,xy)
        pt=Point(xy)
        if self.domain.covers(pt):
            return old+(self.expected(xy)-old)*self.profile_weight(xy)
        edge=nearest_points(self.domain,pt)[0].coords[0]
        weight=float(ease(1.-pt.distance(self.domain)/self.verge))
        delta=self.expected(edge)-sample(self.field,edge)
        return old+weight*delta*self.profile_weight(edge)


def fit_stones(road,domain,config,matset):
    psize=config["stone_pitch_m"]
    joint=config["stone_joint_m"]
    basis=np.column_stack([road.axis,road.side])
    origin=road.start
    grid=sh.transform(domain,lambda p:(p-origin) @ basis)
    a,b,c,d=grid.bounds
    staggered=[]
    for j in range(floor(b/psize),ceil(d/psize)):
        shift=(j%2)*psize*.5
        for i in range(floor((a-shift)/psize),ceil((c-shift)/psize)):
            square=box(i*psize+shift+joint/2,j*psize+joint/2,
                       (i+1)*psize+shift-joint/2,(j+1)*psize-joint/2)
            selected=shape2d(grid.intersection(square))
            for part in polygons(selected):
                if part.area>.014:
                    staggered.append((sh.transform(part,lambda p:p@basis.T+origin),(i+j*3)%len(matset)))
    target=Output()
    anchors=[]
    for poly,idx in staggered:
        q=poly.representative_point().coords[0]
        coords=np.asarray([*list(poly.exterior.coords)[:-1],q])
        o=np.asarray(q)
        m=np.column_stack([coords-o,np.ones(len(coords))])
        value=np.asarray([road.height(p) for p in coords])
        slope=np.linalg.lstsq(m,value,rcond=None)[0]
        # Preserve a durable, approximately planar walking face even where the incoming TIN was faceted.
        max_diff=float(np.max(value-m@slope))
        if max_diff>.036:
            raise ValueError(f"石板局部顺坡变化超过 3.6 cm {q} ({max_diff:.4f})")
        correction=max(0.,max_diff*.30)

        def finish(pt):
            p0,p1=np.asarray(pt)-o
            return float(slope[2]+slope[0]*p0+slope[1]*p1+correction+.0025)

        prism(target,poly,finish,.075,matset[idx])
        if len(anchors)<800:
            anchors.append((float(q[0]),float(q[1]),finish(q),max_diff))
    return target,anchors,len(staggered)


def road_work(tin,geo,info,config,source,palette):
    road=RoadFit(tin,geo,info,config)
    mortar=add_buffer(palette,"R04 · 平接花岗岩铺底","#bab6a9")
    skin=add_buffer(palette,"R04 · 校道低植被过渡","#a6ad94")
    tile_mats=[add_buffer(palette,"R04 · "+name,hex_) for name,hex_ in
               (("浅暖灰花岗岩","#cbc7ba"),("自然灰花岗岩","#c4c2b5"),("细砂灰花岗岩","#ccc9bc"),
                ("微冷灰花岗岩","#c5c5be"),("暖灰花岗岩","#c9c4b6"))]
    steel=add_buffer(palette,"R04 · 排水盖板与嵌框","#58605a")
    pit=add_buffer(palette,"R04 · 排水井内壁","#727771")
    holes=[]
    drains=Output()
    notable=[]
    for s in config["drain_line_stations_m"]:
        for side in (-1,1):
            base=road.xy(s,side*config["drain_offset_from_center_m"])
            basis=np.column_stack([road.axis,road.side])
            world=lambda g:sh.transform(g,lambda p:p@basis.T+base)
            pocket=world(box(-.262,-.172,.262,.172))
            if not road.domain.buffer(-.031).covers(pocket):
                continue
            frame=pocket.difference(world(box(-.205,-.124,.205,.124)))
            prism(drains,frame,lambda p:road.height(p)+.001,.068,steel)
            z=road.height(base)
            opening=world(box(-.205,-.124,.205,.124))
            lining=world(box(-.232,-.150,.232,.150)).difference(opening)
            prism(drains,opening,lambda p:z-.134,.028,pit)
            # Close the chamber between the grate frame and the sump so a low angle sees masonry.
            prism(drains,lining,lambda p:z-.040,.106,pit)
            for m in np.arange(-.181,.19,.048):
                bar=world(box(m,-.125,m+.017,.125))
                prism(drains,bar,lambda p:road.height(p)-.002,.035,steel)
            holes.append(pocket)
            slot=base-.149*road.axis
            tiny_bar=base-.172*road.axis
            notable.append({"drain_id":f"R04-DRAIN-{len(notable)+1:02d}",
                            "position_xyz_m":[*base,road.height(base)],
                            "slot_probe_xyz":[*slot,z-.134],
                            "bar_probe_xyz":[*tiny_bar,road.height(tiny_bar)-.002],
                            "chamber_probe_xyz":[*base,z-.097],
                            "chamber_probe_ray":[*road.side,0.],
                            "source_state":"documented_drainage_pattern_inferred_position"})
    solid_lane=shape2d(road.domain.difference(sh.union_all(holes)))
    paving,samples,n=fit_stones(road,solid_lane,config,tile_mats)
    support=Output()
    shoulder=Output()
    z_deviation=[]
    volume=[0.,0.]
    for domain,mat,out,offset in (
        (solid_lane,mortar,support,-.0045),
        (shape2d(road.outer.difference(road.domain)),skin,shoulder,0.),
    ):
        for tri in patches(domain,.43):
            z=[road.height(p) for p in tri]
            out.add([(*p,h+offset) for p,h in zip(tri,z,strict=True)],mat)
            dd=np.array(z)-np.array([sample(road.field,p) for p in tri])
            area=area_m2(tri)
            volume[0]+=np.maximum(dd,0.).mean()*area
            volume[1]+=np.maximum(-dd,0.).mean()*area
            z_deviation.extend(dd)
    if max(np.abs(z_deviation))>.317:
        raise ValueError(f"校道修接需超限调整 {max(np.abs(z_deviation)):.3f} m")

    # Reuse the actual building model court as a site surface, with a small transition into the new road.
    original=source["000094"]["components"]["258-west-forecourt"]
    forecourt=trim_component(original,road.domain,road=road)
    tests=[]
    relief=[]
    for s in np.linspace(3.,road.length-3.,51):
        sides=(-3.95,0.,3.95)
        values=[]
        for v in sides:
            p=road.xy(s,v)
            c=road.height(p)
            tests.append({"kind":"south_road_profile","xyz":[*p,c]})
            values.append({"old_z_m":sample(road.field,p),"new_grade_m":c,"offset_m":v,"xy_m":list(p)})
        relief.append({"station_m":float(s),"points":values})
    solids=[row("R04/road/slabs","逸仙路南段 · 平整花岗岩板与实体缝","polished_road_stone",paving,palette,
                [config["road_osm_id"],"SYSU-2022-YIXIAN"]),
            row("R04/road/drain","逸仙路南段 · 嵌入式排水与检修井可视试配","polished_drain",drains,palette,
                ["SYSU-2022-YIXIAN","SYSU-ROAD-WORKS"])]
    checks=[{"kind":"south_stone_check","xyz":list(p[:3])} for p in samples[::max(1,len(samples)//38)]]
    for item in notable:
        checks.extend({"kind":key,"xyz":item[attr],"drain_id":item["drain_id"]} for key,attr in (
            ("drain_slot","slot_probe_xyz"),("drain_bar","bar_probe_xyz")))
    detail={"length_m":road.length,"documented_width_m":road.width,"area_m2":road.domain.area,
            "count_planar_slabs":n,"drain_openings":len(holes),"drains":notable,
            "max_ground_adjustment_m":float(max(np.abs(z_deviation))),
            "approx_display_fill_m3":volume[0],"approx_display_cut_m3":volume[1],
            "mean_local_panel_fit_error_m":float(np.mean([p[3] for p in samples])),
            "height_sections":relief,"display_scope_polygon":mapping(road.domain)}
    return road.outer,[support,shoulder],solids,forecourt,tests+checks,detail


def trim_component(record,mask,road=None):
    """Turn only a visible site surface into a bounded integration copy."""
    terrain=Terrain(record["vertices"],record["faces"],record["materials"])
    out=Output()
    for i,tri in enumerate(terrain.xy):
        remaining=shape2d(sh.difference(tri,mask,grid_size=GRID))
        for face in triangles(remaining):
            listed=[]
            for xy in face:
                z=terrain.z(xy,i)
                if road is not None:
                    at=Point(xy)
                    distance=at.distance(mask)
                    if distance<1.17:
                        near=nearest_points(mask,at)[0].coords[0]
                        z+=(road.height(near)-z)*float(ease(1-distance/1.17))
                listed.append((*xy,z))
            out.add(listed,int(terrain.faces[i,3]))
    return {"vertices":out.vertices,"faces":out.faces,"materials":record["materials"]}


def gather_arc_points(source):
    points=[]
    for k,p in sorted(source["000287"]["components"].items()):
        if k.startswith("lake.arc.round_column."):
            a,b=np.asarray(p["bounds"])
            points.append((a[:2]+b[:2])/2.)
    return np.asarray(points)


def softened(geometry,width):
    core=geometry.buffer(-width,quad_segs=8).buffer(width,quad_segs=8)
    return shape2d(core.buffer(width,quad_segs=8).buffer(-width,quad_segs=8))


def lake_work(tin,geo,info,config,source,palette):
    shade=add_buffer(palette,"R04 · 荫下水平水面","#668e96")
    soil=add_buffer(palette,"R04 · 湖岸透水坡脚","#9fa88e")
    toe=add_buffer(palette,"R04 · 水线石土过渡","#899783")
    edits=[]
    buffers=[]
    audit=[]
    checks=[]
    trim=None
    columns=gather_arc_points(source)
    data={r["id"]:r for r in info["water"]}
    for key,kind,width in (("way/300917761","园西湖",config["west_outline_smoothing_m"]),
                           ("way/300957326","松园湖",config["pine_outline_smoothing_m"])):
        lake=shape(next(p["geometry_local"] for p in geo["water"] if p["osm_id"]==key))
        old=data[key]
        primary=shape(old["water_outline_display"])
        wet=softened(primary,width)
        H=float(old["display_z_m"])
        extent=lake
        expansion_area=0.
        if kind=="松园湖":
            anchor=LineString(columns)
            tide=anchor.buffer(config["pine_pier_water_margin_m"],quad_segs=13)
            merged=[]
            for xy in columns:
                p=Point(xy)
                q=nearest_points(primary,p)[0]
                merged.append(LineString([p,q]).buffer(.73))
            joint=sh.union_all([tide,*merged]).convex_hull
            wet=softened(shape2d(wet.union(joint)),.41)
            extent=shape2d(lake.union(joint.buffer(config["pine_bank_extension_m"],quad_segs=8)))
            expansion_area=wet.difference(lake).area
            transition=source["000287"]["components"]["site.lakeshore_transition"]
            # Retain the authored walking and footing geometry. Clip its shore display only on wet land.
            trim=trim_component(transition,wet.buffer(.095))
        patch=shape2d(extent)
        field=tin.surface(patch,margin=.95)
        skirt=shape2d(patch.difference(wet))
        outside=patch.boundary
        water_edge=wet.boundary
        tilt=Output()
        plain=Output()
        deltas=[]
        for tri in triangles(wet):
            plain.add([(*p,H) for p in tri],shade)
        wet_edge=shape2d(skirt.intersection(wet.buffer(.27,quad_segs=10)))
        dry_edge=shape2d(skirt.difference(wet_edge))
        for land,code in ((dry_edge,soil),(wet_edge,toe)):
            if land.is_empty:
                continue
            for tri in patches(land,.43):
                zs=[]
                for xy in tri:
                    point=Point(xy)
                    a,b=outside.distance(point),water_edge.distance(point)
                    f=a/max(a+b,1.e-9)
                    original=sample(field,xy)
                    # Refit only the shoreline band within the edited display contact.
                    foot=H+.007
                    z=original+(foot-original)*float(ease(f))
                    deltas.append(z-original)
                    zs.append(z)
                tilt.add([(*p,z) for p,z in zip(tri,zs,strict=True)],code)
        for poly in polygons(wet):
            for ring in [poly.exterior,*poly.interiors]:
                for a,b in zip(ring.coords,list(ring.coords)[1:]):
                    points=[(*a,H-.045),(*a,H+.007),(*b,H+.007),(*b,H-.045)]
                    tilt.add(points[:3],toe)
                    tilt.add([points[0],points[2],points[3]],toe)
            for tri in list(triangles(poly))[::max(1,len(poly.exterior.coords)//15)]:
                c=np.mean(tri,axis=0)
                checks.append({"kind":key,"xyz":[*c,H]})
        for c in columns if kind=="松园湖" else []:
            p=Point(c)
            if not wet.covers(p):
                raise ValueError(f"实拍湖廊支承点与水面接合未完整 {c}")
            # Offset clear of the actual round support when testing for the water plane.
            shifted=c+np.array([.43,-.015])
            if wet.contains(Point(shifted)):
                checks.append({"kind":"lake_pier_water","xyz":[*shifted,H]})
        buffers.extend([plain,tilt])
        edits.append(patch)
        audit.append({"id":key,"name":kind,"level_display_m":H,"old_area_m2":primary.area,
                      "new_area_m2":wet.area,"area_outside_frozen_outline_m2":expansion_area,
                      "replaced_surface_area_m2":extent.area,"max_bank_surface_difference_m":max(map(abs,deltas)),
                      "water_outline_display":mapping(wet),"integration_mask":mapping(patch),
                      "underwater_supports_retained":len(columns) if kind=="松园湖" else 0})
    return edits,buffers,checks,trim,audit


def main():
    if digest(SOURCE_SCENE)!=SOURCE_SHA:
        raise ValueError("全校环境母版内容发生变化")
    config=load(ROOT/"精修参数.json")
    info=load(BASE/"全校园空间要素.json")
    geo=load(BASE/"冻结空间索引.json")
    coords=load(ROOT/"邻接资产保存网格.json.gz")
    palette=info["surface_palette"]
    with np.load(BASE/"全校园连续地表.npz") as archive:
        tin=CampusTIN({"vertices":archive["vertices"],"faces":archive["faces"],"materials":palette})
    road_mask,road_beds,new,forecourt,road_tests,road_report=road_work(tin,geo,info,config,coords,palette)
    lake_masks,water,water_tests,shore,water_report=lake_work(tin,geo,info,config,coords,palette)
    masks=[road_mask,*lake_masks]
    areas=sh.union_all(masks,grid_size=GRID)
    edited_margin=areas.buffer(.025)
    affected=set()
    for g in masks:
        indices=tin.index(g.bounds)
        for x,y in np.floor(tin.v[tin.f[indices,:3],:2].mean(axis=1)/config["tile_size_m"]).astype(int):
            affected.add((int(x),int(y)))
    v,f,detritus=tin.outside(masks)
    for item in [detritus,*road_beds,*water]:
        v,f=append_arrays(v,f,item.vertices,item.faces)
    v,f=zip_compact(v,f)
    np.savez_compressed(ROOT/"精修后连续地表.npz",vertices=v.astype(np.float32),faces=f.astype(np.int32))
    omit=[f"CAMPUS/PAVE/{config['road_osm_id']}/逸仙路南段/{i:03}" for i in config["road_chunk_numbers"]]
    changes={
        "source_sha256":SOURCE_SHA,"affected_tiles":sorted(affected),"palette":palette,
        "new_objects":new,"omit_environment_ids":omit,
        "building_site_changes":{"000094":{"258-west-forecourt":forecourt},
             "000287":{"site.lake_surface_near_386":None,"site.lakeshore_transition":shore}},
        "road_checks":road_tests,"water_checks":water_tests,"mask":mapping(areas),
        "retained_controls":[r for r in info["controls"]
                             if not edited_margin.intersects(Point(r["xyz"][:2]))],
    }
    report={
        "parent_scene_sha256":SOURCE_SHA,"road":road_report,"lakes":water_report,"affected_tiles":sorted(affected),
        "terrain_faces":len(f),"terrain_vertices":len(v),
    }
    put_gzip(ROOT/"精修场地网格.json.gz",changes)
    write(ROOT/"精修几何指标.json",report)
    print({k:v for k,v in road_report.items() if k not in {"height_sections","display_scope_polygon","drains"}},flush=True)
    print([(r["name"],r["new_area_m2"],r["area_outside_frozen_outline_m2"]) for r in water_report],flush=True)


if __name__=="__main__":
    main()
