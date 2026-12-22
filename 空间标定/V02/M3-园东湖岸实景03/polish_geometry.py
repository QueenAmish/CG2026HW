"""Replace the visible trial paving with cut stone units and resolve its ground interfaces."""

import gzip
import json
from collections import Counter
from math import ceil, floor
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points


ROOT = Path(__file__).resolve().parent
V02 = ROOT.parent
R01 = V02 / "M3-园东湖岸实景01"
R02 = V02 / "M3-园东湖岸实景02"
sys.path[:0] = [str(R02), str(R01), str(V02 / "M3-校园地图与环境试制")]
from compose_terrain import Output, Terrain, curve_parts, load, triangles
from extract_readback import top_at
from local_context import outline_crop


PREFIX = "SYSU-SC/B3A-01/EASTBANK-R03/"
SOURCE_NAMES = ["R02-SAVED", "PHOTO26-44", "R01-SAVED", "OSM-WATER"]
WINDOW = box(548., -108., 617., -54.)
PALETTE = ("#c8bca7", "#c5b9a4", "#c4b8a1", "#c3b6a0", "#c7bba6")


def terrain(row, faces=None):
    return Terrain(row["vertices"], row["faces"] if faces is None else faces, [])


def point3(xy, z):
    return float(xy[0]), float(xy[1]), float(z)


def normalize(vec):
    return vec / np.linalg.norm(vec)


def taper(t):
    t = float(np.clip(t, 0., 1.))
    return t*t*(3.-2.*t)


def pieces(geom):
    if geom.geom_type == "Polygon":
        if not geom.is_empty:
            yield sh.orient_polygons(geom)
    else:
        for child in getattr(geom, "geoms", ()):
            yield from pieces(child)


def add_row(result, name, code, role, color, body, sources=SOURCE_NAMES):
    result.append({
        "name": name, "feature_id": PREFIX + code, "role": role, "hex": color,
        "source_ids": sources, "vertices": body.vertices, "faces": body.faces,
    })


def solid(out, domain, top, bottom, bevel=0.):
    """Closed extruded bands and slabs with a flat underside and optional stone chamfer."""
    for poly in pieces(domain):
        inner = poly.buffer(-bevel, join_style="mitre") if bevel else poly
        if inner.is_empty or not inner.is_valid:
            inner = poly
        rim = poly.difference(inner)
        for facet in triangles(poly):
            out.add([point3(p,bottom(p)) for p in reversed(facet)],0)
        for facet in triangles(inner):
            out.add([point3(p,top(p)) for p in facet],0)
        for facet in triangles(rim):
            points = [point3(p,top(p)-(0. if inner.boundary.distance(Point(p))<.00008 else bevel)) for p in facet]
            out.add(points,0)
        reveal = bevel if not rim.is_empty else 0.
        for ring in [poly.exterior,*poly.interiors]:
            for a,b in zip(ring.coords,list(ring.coords)[1:]):
                a0,b0 = point3(a,bottom(a)),point3(b,bottom(b))
                a1,b1 = point3(a,top(a)-reveal),point3(b,top(b)-reveal)
                out.add([a0,b0,b1],0)
                out.add([a0,b1,a1],0)


def closed_solid(out):
    edges=Counter(tuple(sorted(edge)) for a,b,c,_ in out.faces for edge in ((a,b),(b,c),(c,a)))
    return bool(edges) and all(count==2 for count in edges.values())


def fine_surface(zone, height, step=.29):
    out = Output()
    x0,y0,x1,y1 = zone.bounds
    for x in np.arange(x0,x1,step):
        for y in np.arange(y0,y1,step):
            clipped = zone.intersection(box(x,y,x+step,y+step))
            for face in triangles(clipped):
                out.add([point3(p,height(p)) for p in face],0)
    return out


def half_space(position, direction):
    point = np.asarray(position)
    normal = np.array([-direction[1],direction[0]])
    a,b = point-60.*normal, point+60.*normal
    return Polygon([a,b,b+100.*direction,a+100.*direction])


def nearest_xy(edge, xy):
    point = nearest_points(edge,Point(xy))[0]
    return (point.x,point.y)


def slab_plane(poly,z):
    # A cut stone has one finished plane. Its neighbours follow the underlying grade independently.
    interior=poly.representative_point().coords[0]
    reference=np.asarray(interior)
    boundary=list(poly.exterior.coords)[:-1]
    vertices=np.asarray([interior,*boundary])
    design=np.asarray([z(xy) for xy in vertices])
    model=np.column_stack([vertices-reference,np.ones(len(vertices))])
    cx,cy,c0=np.linalg.lstsq(model,design,rcond=None)[0]

    def top(xy):
        dx,dy=np.asarray(xy)-reference
        return float(c0+cx*dx+cy*dy)

    return top, float(np.max(np.abs(model @ np.array([cx,cy,c0])-design)))


def tiled_field(domain, along, anchor, config, phase):
    """Lay staggered straight rectangles in the field's local plane and cut them at its perimeter."""
    basis = np.column_stack([along,[-along[1],along[0]]])
    uv = sh.set_precision(sh.transform(domain,lambda p:(p-anchor) @ basis), .00001)
    a,b,c,d = uv.bounds
    long,short = config["stone_length_m"],config["stone_width_m"]
    raw=[]
    for i in range(floor(b/short),ceil(d/short)):
        shift = (i%2)*long*.5+phase
        for j in range(floor((a-shift)/long),ceil((c-shift)/long)):
            u,v = j*long+shift,i*short
            raw.extend(p for p in pieces(sh.intersection(uv,box(u,v,u+long,v+short),grid_size=.00001))
                       if p.area>.00005)
    # Bond the lightest edge cuts to a neighbour in the same field before opening the joints.
    for k in sorted(range(len(raw)),key=lambda n:raw[n].area):
        tile=raw[k]
        if tile.is_empty or tile.area>=.017:
            continue
        contacts = [(float(other.boundary.intersection(tile.boundary).length),i)
                    for i,other in enumerate(raw) if i!=k and not other.is_empty and other.intersects(tile)]
        best = max(contacts,default=(0.,-1))
        if best[0]>.020:
            raw[best[1]]=raw[best[1]].union(tile)
            raw[k]=Polygon()
    for tile in raw:
        body=tile.buffer(-config["joint_m"]/2.,join_style="mitre")
        for p in pieces(body):
            if p.area>.0012:
                yield sh.transform(p,lambda xy:xy @ basis.T+anchor)


class Site:
    def __init__(self, saved, previous, shore):
        self.rows=saved["meshes"]
        self.previous=previous
        self.named={o["name"]:o for o in self.rows}
        self.bed_row=next(o for o in self.rows if o["role"]=="walk_bed")
        self.legacy_row=next(o for o in self.rows if o["role"]=="walk_reference")
        self.pad_row=next(o for o in self.rows if o["role"]=="walk_underlay")
        self.bed=terrain(self.bed_row)
        self.legacy=terrain(self.legacy_row)
        self.pad=terrain(self.pad_row)
        self.ground_rows=[o for o in self.rows if o["role"] in {"local_terrain","local_grade","seam_terrain"}]
        self.grounds=[terrain(o) for o in self.ground_rows]
        top_row=next(o for o in self.ground_rows if o["role"]=="local_terrain")
        tris=np.asarray(top_row["faces"])
        self.road=terrain(top_row,tris[tris[:,3]==2])
        self.water=shape(previous["coverage"]["lake"])
        self.terrace=shape(previous["coverage"]["terrace"])
        self.old_pad=shape(previous["coverage"]["old_paving"])
        self.main=sh.set_precision(self.bed.outline(),.00001)
        self.street=sh.union_all(self.road.xy[self.road.index.query(WINDOW,predicate="intersects")])
        parts=list(pieces(self.legacy.outline().intersection(WINDOW)))
        south=max((p for p in parts if p.centroid.y<-90.),key=lambda p:p.area)
        self.north=max((p for p in parts if p.centroid.x>593. and -77.<p.centroid.y<-65.),key=lambda p:p.area)
        self.north=self.north.difference(self.main.union(self.street))
        self.origin,self.along,self.right=(np.array(shore[k]) for k in ("origin_xy","along_xy","land_xy"))
        self.south_reference=south
        self.course=np.array([[p["x_m"],p["y_m"]] for p in previous["path_stations"]])
        self.course_lengths=np.array([p["s_m"] for p in previous["path_stations"]])

    def world(self,u,v):
        return self.origin+u*self.along+v*self.right

    def course_xy(self,s):
        return np.array([np.interp(s,self.course_lengths,self.course[:,i]) for i in (0,1)])

    def heading(self,s):
        return normalize(self.course_xy(s+.13)-self.course_xy(s-.13))

    def ground(self,xy):
        values=[top_at(layer,xy,required=False) for layer in self.grounds]
        matches=[value for value in values if value is not None]
        if not matches:
            value=top_at(self.pad,xy,required=False)
            if value is None:
                raise ValueError(f"R02 地表没有支承值 {xy}")
            return value
        return max(matches)

    def main_z(self,xy):
        z=top_at(self.bed,xy,required=False)
        if z is None:
            z=top_at(self.bed,nearest_xy(self.main,xy))
        return z+.010

    def south_z(self,xy):
        old=top_at(self.legacy,xy,required=False)
        ref=self.ground(xy)+.019 if old is None else old
        pt=Point(xy)
        distance=pt.distance(self.old_pad)
        if distance<2.3:
            pad=nearest_xy(self.old_pad,xy)
            edge=top_at(self.pad,pad,required=False)
            if edge is not None:
                ref+=(edge+.016-ref)*taper(1.-distance/2.3)
        main_dist=pt.distance(self.main)
        if main_dist<.8:
            match=self.main_z(nearest_xy(self.main,xy))
            ref+=(match-ref)*taper(1.-main_dist/.8)
        return ref

    def north_z(self,xy,blend_range):
        ref=top_at(self.legacy,xy,required=False)
        if ref is None:
            ref=top_at(self.legacy,nearest_xy(self.north,xy),required=False)
        if ref is None:
            ref=self.ground(xy)+.019
        reach=Point(xy).distance(self.street)
        if reach<blend_range:
            q=nearest_xy(self.street,xy)
            road=top_at(self.road,q)
            ref+=(road-ref)*taper(1.-reach/blend_range)
        near=Point(xy).distance(self.main)
        if near<.82:
            ref+=(self.main_z(nearest_xy(self.main,xy))-ref)*taper(1.-near/.82)
        return ref


def build(root):
    config=load(root/"精修参数.json")
    saved=load(root/"R02保存版局部网格.json.gz")
    previous=load(R02/"岸弯与接续网格.json.gz")
    shore=load(R01/"岸段几何.json.gz")
    case=Site(saved,previous,shore)
    keys=np.asarray(config["south_apron_uv_m"])
    u=np.linspace(keys[0,0],keys[-1,0],58)
    v0=PchipInterpolator(keys[::-1,0],keys[::-1,1])(u)
    v1=PchipInterpolator(keys[::-1,0],keys[::-1,2])(u)
    apron=Polygon([case.world(a,b) for a,b in zip(u,v0)]+[case.world(a,b) for a,b in zip(u[::-1],v1[::-1])])
    south=sh.set_precision(case.south_reference.union(apron).difference(case.old_pad.union(case.main)),.00001)
    south=south.difference(case.water)
    north=sh.set_precision(case.north,.00001)
    if south.intersection(case.water).area>.0001 or north.intersection(case.street).area>.0004:
        raise ValueError("接点新铺面侵入原水线或道路面")
    new=sh.union_all([south,north])
    if case.main.distance(north)>.001 or case.old_pad.distance(south)>.001:
        raise ValueError("有一处完成面与旧铺装脱开")

    new_rows=[]
    probes=[]
    field_shapes={}
    tessellated=[]
    planarity_errors=[]
    square_cuts=0
    sections=config["path_fields_m"]
    field_defs=[]
    for i,(begin,end) in enumerate(zip(sections,sections[1:]),1):
        shape2d=case.main.intersection(half_space(case.course_xy(begin),case.heading(begin))) if begin else case.main
        if end<sections[-1]:
            shape2d=shape2d.difference(half_space(case.course_xy(end),case.heading(end)))
        axis=case.along if i==1 else case.heading((begin+end)*.5)
        field_defs.append((f"主步道{i:02}",shape2d,axis,case.course_xy(begin),case.main_z))
    z_north=lambda xy:case.north_z(xy,config["road_elevation_blend_m"])
    field_defs.extend([
        ("南侧承接",south,case.along,case.world(-.18,.04),case.south_z),
        ("园东路收口",north,case.heading(sections[-1]),case.course_xy(sections[-1]),z_north),
    ])
    for index,(zone_name,domain,heading,anchor,z) in enumerate(field_defs):
        field_shapes[zone_name]=mapping(domain)
        for j, poly in enumerate(tiled_field(domain,heading,anchor,config,.11 if index%2 else .0),1):
            out=Output()
            slab,max_error=slab_plane(poly,z)
            solid(out,poly,slab,lambda xy:slab(xy)-config["stone_thickness_m"],config["stone_edge_chamfer_m"])
            if not closed_solid(out):
                # A tiny edge cut can be too narrow for a sound chamfer. Keep its true square edge.
                out=Output()
                solid(out,poly,slab,lambda xy:slab(xy)-config["stone_thickness_m"])
                square_cuts+=1
            if not closed_solid(out):
                raise ValueError(f"铺石没有形成闭合壳体 {zone_name} {j}")
            if len(out.faces)<8:
                continue
            code=f"stone-{index+1}-{j:03}"
            add_row(new_rows,f"{zone_name} 石板 {j:03}",code,"finish_stone",PALETTE[(j*3+index)%len(PALETTE)],out)
            p=poly.representative_point().coords[0]
            probes.append({"id":PREFIX+code,"zone":zone_name,"xyz":point3(p,slab(p))})
            planarity_errors.append(max_error)
            tessellated.append(poly)
    base=case.main.union(new)
    top=sh.union_all(tessellated)
    density=top.area/base.area
    double=sum(s.area for s in tessellated)-top.area
    if density<.965 or double>.001:
        raise ValueError(f"铺面有效覆盖不足或有重叠 {density:.6f}, {double:.6f} m²")
    if max(planarity_errors)>.015:
        raise ValueError(f"某块平面石板偏离参考顺坡 {max(planarity_errors):.5f} m")

    # Excavate the display surface only under the receiver and blend its dry shoulder to R02.
    shoulder_width=config["shoulder_blend_m"]
    forbidden=sh.union_all([case.water,case.street,case.old_pad,case.main,case.terrace])
    receivers=((south,case.south_z,"南侧"),(north,z_north,"园东路"))
    shoulders=new.buffer(shoulder_width).difference(forbidden.union(new))
    shoulder_host=sh.union_all([layer.outline() for layer in case.grounds])
    shoulders=shoulders.intersection(shoulder_host).buffer(0)
    for region,z,name in receivers:
        body=Output()
        solid(body,region.segmentize(.26),lambda xy:z(xy)-.011,lambda xy:z(xy)-.112)
        add_row(new_rows,name+"石板承托层",name+"-bed","extension_bed","#a9a18f",body)
        grade=Output()
        solid(grade,region.segmentize(.26),lambda xy:z(xy)-.099,lambda xy:z(xy)-.23)
        add_row(new_rows,name+"下卧路基",name+"-subgrade","extension_subgrade","#9ca88f",grade)

    def grade_z(xy):
        ground=case.ground(xy)
        which,z,_=min(receivers,key=lambda item:item[0].distance(Point(xy)))
        near=nearest_xy(which,xy)
        distance=Point(xy).distance(which)
        # Preserve the road and existing stone sections across the join.
        old_limit=min(Point(xy).distance(s) for s in (case.street,case.main,case.old_pad))
        strength=taper(1.-distance/shoulder_width)*taper(old_limit/.24)
        return ground+(z(near)-.020-ground)*strength

    grade=fine_surface(shoulders,grade_z)
    add_row(new_rows,"步道接点两侧缓坡","edge-grades","local_grade","#a3af90",grade)
    changes=[v[2]-case.ground(v[:2]) for v in grade.vertices]
    for region,z,_ in receivers:
        for poly in pieces(region):
            changes.extend(z(p)-.099-case.ground(p) for p in poly.exterior.coords)
    maximum=max(abs(min(changes)),abs(max(changes)))
    if maximum>config["cut_fill_limit_m"]:
        raise ValueError(f"接地点需要超限土方 {maximum:.3f} m")
    verge_checks=[]
    protected_edge=forbidden.union(new)
    for line in curve_parts(shoulders.boundary):
        for at in np.linspace(.05,line.length-.05,max(2,ceil(line.length/.36))):
            pt=line.interpolate(float(at))
            if pt.distance(protected_edge)<.08:
                continue
            tangent=np.asarray(line.interpolate(at+.041).coords[0])-np.asarray(line.interpolate(at-.041).coords[0])
            if np.linalg.norm(tangent)<.004:
                continue
            dx,dy=normalize(tangent)
            q0=np.asarray(pt.coords[0])+np.asarray([-dy,dx])*.033
            q1=np.asarray(pt.coords[0])-np.asarray([-dy,dx])*.033
            if shoulders.covers(Point(q0))==shoulders.covers(Point(q1)):
                continue
            inner,outer=(q0,q1) if shoulders.covers(Point(q0)) else (q1,q0)
            try:
                verge_checks.append({"inner":point3(inner,grade_z(inner)),"outer":point3(outer,case.ground(outer))})
            except ValueError:
                continue

    cut=new.union(shoulders).difference(case.street).buffer(0)
    clipped=[]
    for row in case.ground_rows+[case.legacy_row]:
        mask=new.buffer(0) if row is case.legacy_row else cut
        old=terrain(row)
        replacement=outline_crop(row,old.outline().envelope.buffer(.02),mask)
        clipped.append({"source_name":row["name"],**replacement})

    seams=[]
    # Read exactly the plane supported by the old road at several points of the mouth.
    road_join=north.boundary.intersection(case.street.boundary.buffer(.00015))
    for line in curve_parts(road_join):
        if line.length<.05:
            continue
        for dist in np.linspace(.06,line.length-.06,max(2,ceil(line.length/.17))):
            q=line.interpolate(float(np.clip(dist,0.,line.length))).coords[0]
            road_pt=nearest_xy(case.street,q)
            across=normalize(np.array(case.street.representative_point().coords[0])-road_pt)
            inward=case.course_xy(sections[-1]-1.)-np.array(q)
            foot=np.array(q)+.038*normalize(inward)
            p2=np.asarray(road_pt)+across*.050
            if north.contains(Point(foot)) and case.street.contains(Point(p2)):
                seams.append({"edge":"road","finished":point3(foot,z_north(foot)),
                    "existing":point3(p2,top_at(case.road,p2))})
    for at in np.linspace(.27,3.48,15):
        q=case.world(-.18,at)
        ahead=q-case.along*.038
        back=q+case.along*.030
        if south.covers(Point(ahead)) and case.old_pad.covers(Point(back)):
            seams.append({"edge":"R01","finished":point3(ahead,case.south_z(ahead)),
                          "existing":point3(back,top_at(case.pad,back)+.016)})
    if sum(p["edge"]=="road" for p in seams)<5 or sum(p["edge"]=="R01" for p in seams)<9:
        raise ValueError(f"接点样本不足 {[(p['edge']) for p in seams]}")
    centre_tests=[]
    for s in np.linspace(.09,sections[-1]-.05,150):
        xy=case.course_xy(s)
        centre_tests.append(point3(xy,case.main_z(xy)))
    water=previous["metrics"]["water_display_z_m"]
    metrics={
        "old_main_length_m":sections[-1],"stone_count":len(probes),
        "stone_area_m2":top.area,"design_paving_area_m2":base.area,
        "closed_joint_coverage":density,"stone_overlap_m2":double,
        "max_slab_plane_geometry_adjustment_m":max(planarity_errors),
        "square_edges_on_tiny_cuts":square_cuts,
        "southern_finish_area_m2":south.area,"road_receiver_area_m2":north.area,
        "controlled_shoulder_area_m2":shoulders.area,
        "max_adjustment_raise_m":max(0.,max(changes)),"max_adjustment_cut_m":max(0.,-min(changes)),
        "water_display_z_m":water,
    }
    corridor=dict(previous["coverage"])
    corridor.update({"south":mapping(south),"north":mapping(north),"r03_shoulder":mapping(shoulders),
                     "street":mapping(case.street),"main":mapping(case.main)})
    data={
        "state":"photo_guided_display_polish","case":config["study"],"coordinates":config["coordinates"],
        "previous_sha256":saved["source_sha256"],"metrics":metrics,
        "replace_objects":clipped,
        "replaced_ids":[o["feature_id"] for o in case.rows if o["role"]=="walk_slab"],
        "cap_ids":[o["feature_id"] for o in case.rows if o["role"]=="shore_cap"],
        "new_meshes":new_rows,"stone_probes":probes,
        "seam_probes":seams,"main_probes":centre_tests,
        "verge_probes":verge_checks,
        "retained_join_probes":previous["seam_probes"],
        "water_probes":previous["water_probes"],
        "terrace_probes":previous["terrace_probes"],
        "terrace_probe_mesh":previous["terrace_probe_mesh"],
        "coverage":corridor,"fields":field_shapes,
    }
    with gzip.open(root/"R03精修几何.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(data,stream,ensure_ascii=False,separators=(",",":"))
    (root/"场地指标.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(json.dumps(metrics,ensure_ascii=False,indent=2),flush=True)


if __name__=="__main__":
    build(ROOT)
