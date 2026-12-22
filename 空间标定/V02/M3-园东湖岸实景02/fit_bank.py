"""Lay out the editable east-bank bend and trim its overlap with the R01 display."""

import gzip
import json
from math import ceil
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicHermiteSpline, PchipInterpolator
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

from extract_readback import MAIN_TERRAIN, LEGACY_WALK, load, terrain_of, top_at


ROOT = Path(__file__).resolve().parent
R01 = ROOT.parent / "M3-园东湖岸实景01"
MAP = ROOT.parent / "M3-校园地图与环境试制"
MASS = ROOT.parent / "M2-全校园体量"
sys.path[:0] = [str(MAP), str(R01)]
from compose_terrain import Output, Terrain, curve_parts, triangles
from local_context import outline_crop


FEATURE = "SYSU-SC/B3A-01/EASTBANK-R02/"
PAVEMENT = ("#c8bca7", "#c3b9a7", "#c5bba8")


def unit(v):
    return v / np.linalg.norm(v)


def right(v):
    return np.array([v[1], -v[0]])


def ease(t):
    t = min(1.0, max(0.0, t))
    return t*t*(3.0 - 2.0*t)


def xyz(xy, z):
    return (float(xy[0]), float(xy[1]), float(z))


def half_plane(center, heading, offset=0.0):
    cross = 120.0 * right(heading)
    pos = np.asarray(center) + offset*heading
    forward = 120.0 * heading
    return Polygon([pos-cross, pos+cross, pos+cross+forward, pos-cross+forward])


class Walk:
    def __init__(self, cfg, shore, field, objects, course):
        origin, forward, land = (np.array(shore[k]) for k in ("origin_xy", "along_xy", "land_xy"))
        end_u = shore["rail_length_m"] + .18
        rail_end = origin+end_u*forward
        limits = [(np.asarray(xy)-rail_end) @ land for xy in shape(shore["paving_world"]).exterior.coords
                  if abs((np.asarray(xy)-rail_end) @ forward)<.0001]
        near, far = cfg["walk_first_landward_offset_m"], max(limits)
        self.start = rail_end+((near+far)/2.)*land
        self.initial_forward = forward
        self.south_width = (far-near)/2.
        self.south_gate = half_plane(self.start, forward)
        bed = terrain_of(objects["bedding"], Terrain)
        deck_points = [self.start+q*self.south_width*land-.016*forward for q in (-1,1)]
        south_z = [top_at(bed, xy)+.016 for xy in deck_points]

        station = course["stations"][cfg["walk_north_anchor_legacy_station"]]
        self.finish_forward = unit(np.array(station["forward"]))
        end = np.array(station["foot_xyz_m"][:2])
        normal = right(self.finish_forward)
        finish_intersection = field.outline().intersection(LineString([end-3*normal,end+3*normal]))
        endpoints = [np.asarray(p) for line in curve_parts(finish_intersection) for p in line.coords]
        if len(endpoints) < 2:
            raise ValueError("The selected north station is not on the saved walk")
        limits = sorted((p-end) @ normal for p in endpoints)
        self.finish = end+((limits[0]+limits[-1])/2.)*normal
        self.north_width = (limits[-1]-limits[0])/2.
        self.north_gate = half_plane(self.finish, self.finish_forward)
        north_z = [top_at(field,self.finish+(q*self.north_width)*normal) for q in (-1,1)]

        nodes = np.asarray([self.start,*cfg["walk_control_xy_m"],self.finish])
        distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(nodes,axis=0),axis=1))]
        tangents = [forward,*[unit(a-b) for a,b in zip(nodes[2:],nodes[:-2])],self.finish_forward]
        spline = CubicHermiteSpline(distance,nodes,tangents)
        fine = spline(np.linspace(0,distance[-1],1401))
        chain = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fine,axis=0),axis=1))]
        self.length = float(chain[-1])
        self.stations = np.linspace(0,self.length,ceil(self.length/.16)+1)
        self.centres = np.column_stack([np.interp(self.stations,chain,fine[:,i]) for i in (0,1)])
        self.normals = np.asarray([right(unit(v)) for v in np.gradient(self.centres,axis=0)])
        self.normals[0], self.normals[-1] = land, normal
        self.line = LineString(self.centres)
        self.half_width = PchipInterpolator([0.,2.6,6.,self.length-2.,self.length],
            [self.south_width,1.24,cfg["regular_half_width_m"],cfg["regular_half_width_m"],self.north_width])
        above = shore["water_display_z_m"]+cfg["walk_clearance_above_display_water_m"]
        middle_z = max(above, np.mean(south_z))
        self.center_z = PchipInterpolator([0.,4.5,self.length*.62,self.length],
            [np.mean(south_z),middle_z,middle_z+.012,np.mean(north_z)])
        self.crossfall = PchipInterpolator([0.,3.6,self.length-3.0,self.length],
            [(south_z[1]-south_z[0])/(2*self.south_width),cfg["walk_crossfall_landward_per_m"],
             cfg["walk_crossfall_landward_per_m"],(north_z[1]-north_z[0])/(2*self.north_width)])
        self.domain = ribbon(self.stations,self.xy,lambda s:-1.,lambda s:1.)
        self.south_edge = LineString([self.xy(0.,-1.),self.xy(0.,1.)])
        self.north_edge = LineString([self.xy(self.length,-1.),self.xy(self.length,1.)])

    def xy(self, s, f):
        center = np.asarray([np.interp(s,self.stations,self.centres[:,i]) for i in (0,1)])
        return center + self.normal(s)*f*float(self.half_width(s))

    def normal(self, s):
        return unit(np.asarray([np.interp(s,self.stations,self.normals[:,i]) for i in (0,1)]))

    def project(self, xy):
        s=self.line.project(Point(xy))
        f=(np.asarray(xy)-self.xy(s,0.)) @ self.normal(s) / self.half_width(s)
        return s, float(np.clip(f,-1.,1.))

    def z(self, s, f):
        return float(self.center_z(s) + f*self.half_width(s)*self.crossfall(s))

    def section(self, s, f=0.):
        return xyz(self.xy(s,f),self.z(s,f))


def ribbon(stations, sample, left, right_edge):
    result = Polygon([sample(s,left(s)) for s in stations]
                   + [sample(s,right_edge(s)) for s in reversed(stations)])
    if not result.is_valid:
        raise ValueError("The swept display surface overlaps itself")
    return result


def strip(output, stations, sample, top, bottom, lower, upper):
    """A closed strip, with matching longitudinal stations on both sides."""
    frames = []
    for s in stations:
        offsets = lower(s), upper(s)
        points = [xyz(sample(s,u),z(s,u)) for z in (top,bottom) for u in offsets]
        frames.append(points)

    def quad(a,b,c,d):
        output.add([a,b,c],0)
        output.add([a,c,d],0)

    for a,b in zip(frames,frames[1:]):
        quad(a[0],a[1],b[1],b[0])
        quad(a[3],a[2],b[2],b[3])
        quad(a[2],a[0],b[0],b[2])
        quad(a[1],a[3],b[3],b[1])
    a,b=frames[0],frames[-1]
    quad(a[2],a[3],a[1],a[0])
    quad(b[0],b[1],b[3],b[2])


class Bank:
    def __init__(self, cfg, shore, lake):
        origin, along, land = (np.array(shore[key]) for key in ("origin_xy","along_xy","land_xy"))
        self.start = origin+(shore["rail_length_m"]+.18)*along
        ring = LineString(lake.exterior.coords)
        distance = ring.project(Point(self.start))
        stop = ring.project(Point(cfg["bank_core_length_to_xy_m"]))
        if stop >= distance:
            raise ValueError("Frozen bank direction differs from the selected bend")
        self.length = distance-stop
        self.fade = cfg["bank_fade_length_m"]
        self.total = self.length+self.fade
        vertices = [ring.project(Point(p)) for p in ring.coords[:-1]]
        sharp = [distance-v for v in vertices if stop-self.fade < v < distance]
        spacing=cfg["local_mesh_station_max_m"]
        self.stations = np.unique(np.r_[np.linspace(0,self.total,ceil(self.total/spacing)+1),
                                       self.length,sharp])
        self.positions = np.asarray([ring.interpolate(distance-s).coords[0] for s in self.stations])
        normals = np.asarray([right(unit(v)) for v in np.gradient(self.positions,axis=0)])
        normals[0] = land
        self.normals = normals
        self.line = LineString(self.positions)
        self.hard_edge = LineString([self.xy(s,0.) for s in self.stations if s<=self.length])
        self.level = shore["water_display_z_m"]
        end_normal = self.normals[-1]
        outer = [p-6.2*ease((s-self.length)/self.fade)*end_normal
                 for s,p in zip(self.stations,self.positions)]
        inside = [self.positions[-1]-10.0*end_normal, (571.,-91.8), self.positions[0]-9.*land]
        self.water = Polygon(outer+inside).intersection(lake)
        self.soft_edge=LineString([p for s,p in zip(self.stations,outer) if s>=self.length])

    def xy(self,s,v):
        center = np.asarray([np.interp(s,self.stations,self.positions[:,i]) for i in (0,1)])
        normal = unit(np.asarray([np.interp(s,self.stations,self.normals[:,i]) for i in (0,1)]))
        return center+v*normal

    def z(self,s):
        lowering=.076*ease((s-self.length+2.6)/2.6)
        return self.level + .170 + .043*ease(s/(self.length*.86)) - lowering


def features(bank, walk):
    records = []

    def add(code, role, name, color, distances, xy, upper, lower, left, right_edge):
        out = Output()
        strip(out,distances,xy,upper,lower,left,right_edge)
        records.append({"id":FEATURE+code,"role":role,"name":name,"hex":color,
                        "vertices":out.vertices,"faces":out.faces})

    add("bedding","walk_bed","连续铺面承托层","#a9a18e",walk.stations,walk.xy,
        lambda s,v:walk.z(s,v)-.010,lambda s,v:walk.z(s,v)-.115,lambda s:-1.,lambda s:1.)
    add("subgrade","walk_subgrade","铺面下路基显示层","#a3af90",walk.stations,walk.xy,
        lambda s,v:walk.z(s,v)-.103,lambda s,v:walk.z(s,v)-.270,lambda s:-1.,lambda s:1.)
    slab_probes = []
    # Stagger four courses. Their end cuts follow the real taper at the R01 stone deck.
    for lane in range(4):
        f0 = -1+lane*.5+.003
        f1 = -1+(lane+1)*.5-.003
        breaks=np.r_[0.,np.arange(.46 if lane%2 else .92,walk.length,.92),walk.length]
        if breaks[-1]-breaks[-2]<.21:
            breaks=np.delete(breaks,-2)
        for n,(a,b) in enumerate(zip(breaks,breaks[1:])):
            ss=np.r_[a+.003,walk.stations[(walk.stations>a+.003)&(walk.stations<b-.003)],b-.003]
            code=f"slab-{lane+1}-{n+1:02d}"
            add(code,"walk_slab",f"错缝石板 {lane+1}-{n+1:02d}",PAVEMENT[(lane+2*n)%3],
                ss,walk.xy,walk.z,lambda s,v:walk.z(s,v)-.060,lambda s:f0,lambda s:f1)
            slab_probes.append({"id":FEATURE+code,"xyz":walk.section((a+b)/2.,(f0+f1)/2.)})

    core = bank.stations[bank.stations<=bank.length]
    add("wall","shore_wall","素石岸壁","#aa9e8a",core,bank.xy,
        lambda s,v:bank.z(s)-.072,lambda s,v:bank.level-.29,lambda s:-.035,lambda s:.235)
    for n, (a,b) in enumerate(zip(np.linspace(0,bank.length,ceil(bank.length/.99)+1)[:-1],
                                 np.linspace(0,bank.length,ceil(bank.length/.99)+1)[1:]),1):
        start=a if n==1 else a+.004
        ss=np.r_[start,core[(core>start)&(core<b-.004)],b-.004]
        start_width=lambda s: .123+(.15*ease(s/.75))
        add(f"cap-{n:02d}","shore_cap",f"沿岸压顶石 {n:02d}","#bcb09b",ss,bank.xy,
            lambda s,v:bank.z(s),lambda s,v:bank.z(s)-.081,lambda s:-.055,start_width)
    return records, slab_probes


def fine_surface(domain, height):
    result=Output()
    x0,y0,x1,y1=domain.bounds
    for x in np.arange(x0,x1,.46):
        for y in np.arange(y0,y1,.46):
            for face in triangles(domain.intersection(box(x,y,x+.46,y+.46))):
                result.add([xyz(p,height(p)) for p in face],0)
    return result


def water_surface(wet, level):
    result=Output()
    for face in triangles(wet):
        result.add([xyz(p,level) for p in face],0)
    return result


def soft_foot(bank, ground_surface, previous_water):
    """Close the shallow exposed side between the grading and the horizontal water."""
    out=Output()
    edge=bank.soft_edge.difference(previous_water.buffer(.00002)).segmentize(.08)
    for line in curve_parts(edge):
        pairs=[]
        for xy in line.coords:
            s=bank.soft_edge.project(Point(xy))
            p0=np.asarray(bank.soft_edge.interpolate(max(0.,s-.04)).coords[0])
            p1=np.asarray(bank.soft_edge.interpolate(min(bank.soft_edge.length,s+.04)).coords[0])
            outwards=-right(unit(p1-p0))
            z=top_at(ground_surface,xy,required=False)
            if z is None:
                pairs.append(None)
                continue
            pairs.append((xyz(xy,z+.0005),xyz(np.asarray(xy)+.043*outwards,bank.level-.08)))
        for a,b in zip(pairs,pairs[1:]):
            if a is None or b is None:
                continue
            out.add([a[0],a[1],b[1]],0)
            out.add([a[0],b[1],b[0]],0)
    return out


def endpoint_probes(walk, old_bed, legacy):
    seam=[]
    for label, s, direction, old in (("R01",0.,-walk.initial_forward,old_bed),
                ("原试显步道",walk.length,walk.finish_forward,legacy)):
        for f in (-.78,-.52,-.26,0.,.26,.52,.78):
            inside= .031 if s==0 else walk.length-.031
            outside=walk.xy(s,f)+direction*.031
            legacy_z=top_at(old,outside)+(.016 if s==0 else 0.)
            seam.append({"edge":label,"old_xyz":xyz(outside,legacy_z),"new_xyz":walk.section(inside,f)})
    return seam


def build(root):
    cfg=load(root/"场地试显参数.json")
    extracted=load(root/"保存版输入截取.json.gz")
    shore=load(R01/"岸段几何.json.gz")
    course=load(MAP/"环境样段.json")
    geo=load(MASS/"校内空间数据.json")
    lake=shape(next(row["geometry_local"] for row in geo["water"] if row["osm_id"]==cfg["water_id"]))
    by_name={row["name"]:row for row in extracted["objects"]}
    old={row["feature_id"].split("/")[-1]:row for row in by_name.values() if row["feature_id"]}
    base=terrain_of(by_name[MAIN_TERRAIN],Terrain)
    legacy=terrain_of(by_name[LEGACY_WALK],Terrain)
    shoulder=terrain_of(old["shoulders"],Terrain)
    prior_bed=terrain_of(old["bedding"],Terrain)
    terrace_record=next(row for row in by_name.values() if row["component_id"]=="site.south_terrace.base.00")
    terrace=terrain_of(terrace_record,Terrain).outline()
    walk=Walk(cfg,shore,legacy,old,course)
    bank=Bank(cfg,shore,lake)
    if walk.domain.intersection(lake).area>.00001 or walk.domain.distance(terrace)<cfg["terrace_clearance_m"]:
        raise ValueError("Display walking band intersects water or the saved building apron")
    if not bank.water.is_valid or bank.water.intersection(walk.domain).area>.00001:
        raise ValueError("The bank insert is invalid or overlaps the walking band")

    dp=cfg["dry_paving_blend_width_m"]
    db=cfg["bank_dry_blend_width_m"]
    edge_width=1.64
    past=half_plane(walk.start,walk.initial_forward,-.001)
    protected=shape(shore["paving_world"]).union(terrace.buffer(cfg["terrace_clearance_m"]))
    dry=walk.domain.buffer(dp).union(bank.hard_edge.buffer(db)).intersection(past)
    dry=dry.difference(lake.union(protected))
    # Close the exposed, below-water gap at the taper into the original display shore.
    taper_zone=bank.soft_edge.buffer(edge_width)
    wet_indices=base.index.query(taper_zone,predicate="intersects")
    nearby_water=sh.union_all(base.xy[wet_indices[base.faces[wet_indices,3]==3]])
    excluded=bank.water.union(nearby_water).union(protected)
    taper_ground=taper_zone.difference(excluded)
    shore_ground=dry.union(taper_ground)
    shoulder_domain=shore_ground.difference(walk.domain)

    def original(xy):
        z=top_at(shoulder,xy,required=False)
        return top_at(base,xy) if z is None else z

    def grade(xy):
        point=Point(xy)
        level=original(xy)
        bank_d=point.distance(bank.hard_edge)
        if bank_d<db:
            s=bank.hard_edge.project(point)
            factor=ease(1-bank_d/db)
            target=bank.z(s)-.036
            # The blend sets only the visible verge. The submerged wall is independent.
            level+=factor*(target-level)*ease((np.asarray(xy)-walk.start) @ walk.initial_forward/1.50)
        taper_distance=point.distance(bank.soft_edge)
        if taper_distance<edge_width and not nearby_water.contains(point):
            level+=ease(1-taper_distance/edge_width)*max(0.,bank.level+.011-level)
        distance=point.distance(walk.domain)
        if distance<dp:
            s, f=walk.project(xy)
            target=walk.z(s,f)-.021
            f=ease(1-distance/dp)
            end_weight=ease((walk.length-s)/1.60)
            # The cut line ends exactly on the old land mesh away from the finished surfaces.
            seam_weight=ease(((np.asarray(xy)-walk.start) @ walk.initial_forward)/1.45)
            f*=max(seam_weight,.0)*end_weight
            level+=f*(target-level)
        return level

    insert=bank.water.union(shore_ground)
    # Do not leave an old sliver through the newly laid paving or its wet-side coping.
    gate=walk.south_gate.difference(walk.north_gate)
    reach=walk.domain.union(legacy.outline().intersection(walk.domain.buffer(2.0).intersection(gate)))
    insert=insert.union(reach.intersection(walk.domain))

    def trimmed(row, mask):
        clipped=outline_crop(row,Terrain(row["vertices"],row["faces"],[]).outline().envelope.buffer(.05),mask)
        return {"source_name":row["name"],**clipped}

    replaced=[trimmed(by_name[MAIN_TERRAIN],insert),trimmed(old["shoulders"],insert),
              trimmed(old["water-connection"],bank.water),trimmed(by_name[LEGACY_WALK],reach.intersection(gate))]
    pieces,paving_probes=features(bank,walk)
    grade_mesh=fine_surface(shoulder_domain,grade)
    water_mesh=water_surface(bank.water,bank.level)
    slope=soft_foot(bank,Terrain(grade_mesh.vertices,grade_mesh.faces,[]),nearby_water)
    for key,role,name,color,mesh in (
        ("grade","local_grade","岸弯与步道两侧地表过渡","#a3af90",grade_mesh),
        ("soft-foot","soft_shore_toe","岸壁末端入土收边","#a3af90",slope),
        ("water","water","园东湖水平水面到岸脚","#6a99ac",water_mesh),
    ):
        pieces.append({"id":FEATURE+key,"role":role,"name":name,"hex":color,"vertices":mesh.vertices,"faces":mesh.faces})

    # Account for subgrade underneath the paving. The water-band replacement is outside the dry volume.
    walk_heights=fine_surface(walk.domain,lambda p:walk.z(*walk.project(p))-.103)
    deltas=[]
    fill=0.
    cut=0.
    for surface in (grade_mesh,walk_heights):
        for i,j,k,_ in surface.faces:
            points=np.asarray([surface.vertices[q] for q in (i,j,k)])
            diffs=np.asarray([p[2]-original(p[:2]) for p in points])
            area=Polygon(points[:,:2]).difference(lake).area
            if area==0.:
                continue
            deltas.extend(diffs)
            fill+=np.mean(np.maximum(diffs,0.))*area
            cut+=np.mean(np.maximum(-diffs,0.))*area
    if max(abs(min(deltas)),abs(max(deltas)))>cfg["maximum_display_cut_or_fill_m"]:
        raise ValueError("Local dry shaping exceeds the review envelope")

    water_checks=[xyz(bank.xy(s,v),bank.level) for s in np.linspace(.60,bank.length-.65,17)
                  for v in (-.075,-.36,-1.0,-3.4,-6.3) if bank.water.contains(Point(bank.xy(s,v)))]
    terrace_surface=terrain_of(terrace_record,Terrain)
    terrace_probes=[]
    for face in terrace_surface.xy[::17]:
        center=face.representative_point()
        terrace_probes.append(xyz((center.x,center.y),top_at(terrace_surface,(center.x,center.y))))
    bank_probes=[{"head":xyz(bank.xy(s,.095),bank.z(s)-.045),
                  "bed":xyz(bank.xy(s,.095),bank.level-.29)}
                 for s in np.linspace(.33,bank.length-.3,22)]
    softened_edge=[]
    for s in np.linspace(.24,bank.soft_edge.length-.22,30):
        point=np.array(bank.soft_edge.interpolate(s).coords[0])
        tangent=np.array(bank.soft_edge.interpolate(s+.06).coords[0])-np.array(bank.soft_edge.interpolate(s-.06).coords[0])
        normal=right(unit(tangent))
        foot,water=point+.033*normal,point-.075*normal
        if taper_ground.contains(Point(foot)) and bank.water.contains(Point(water)):
            softened_edge.append({"land_xyz":xyz(foot,grade(foot)),"water_xyz":xyz(water,bank.level),
                                  "toe_height_probe":xyz(water,bank.level+.003),
                                  "landward_normal":xyz(normal,0.)})
    if len(softened_edge)<20:
        raise ValueError("The water taper requires more usable boundary probes")
    bounds=shoulder_domain.boundary
    verge_probes=[]
    for line in curve_parts(bounds):
        for at in np.linspace(0,line.length,ceil(line.length/.65)+1)[1:-1]:
            point=line.interpolate(at)
            if point.distance(walk.domain)<.15 or point.distance(bank.water.union(nearby_water))<.2:
                continue
            xy=np.array(point.coords[0])
            tangent=unit(np.array(line.interpolate(at+.04).coords[0])-np.array(line.interpolate(at-.04).coords[0]))
            pair=[xy+.025*right(tangent),xy-.025*right(tangent)]
            if shoulder_domain.covers(Point(pair[0])) == shoulder_domain.covers(Point(pair[1])):
                continue
            inside,outside=pair if shoulder_domain.covers(Point(pair[0])) else pair[::-1]
            try:
                verge_probes.append({"inner_xyz":xyz(inside,grade(inside)),"outer_xyz":xyz(outside,original(outside))})
            except ValueError:
                continue
    rows=[]
    for s in np.linspace(0,walk.length,133):
        xy=walk.xy(s,0.)
        rows.append({"s_m":float(s),"x_m":float(xy[0]),"y_m":float(xy[1]),
                     "old_terrain_z_m":original(xy),"walk_z_m":walk.z(s,0.),
                     "width_m":float(2*walk.half_width(s)),"crossfall_m_per_m":float(walk.crossfall(s))})
    vco=max(abs(np.diff([row["walk_z_m"] for row in rows])))/(rows[1]["s_m"]-rows[0]["s_m"])
    metrics={"walk_length_m":walk.length,"width_m":[min(row["width_m"] for row in rows),max(row["width_m"] for row in rows)],
       "maximum_longitudinal_grade":float(vco),"maximum_crossfall":max(abs(row["crossfall_m_per_m"]) for row in rows),
       "hard_bank_length_m":bank.length,"water_taper_length_m":bank.fade,"water_display_z_m":bank.level,
       "walk_area_m2":walk.domain.area,"dry_footprint_area_m2":shore_ground.difference(lake).area,
       "water_insert_area_m2":bank.water.area,"walk_clearance_from_osm_water_m":walk.domain.distance(lake),
       "walk_distance_from_terrace_m":walk.domain.distance(terrace),"max_dry_raise_m":max(deltas),
       "max_dry_lower_m":max(0.,-min(deltas)),"estimated_fill_m3":float(fill),"estimated_cut_m3":float(cut)}

    scene={"case":cfg["case"],"references":{
          "R01_sha256":extracted["input_sha256"],"lake_id":cfg["water_id"],"coordinates":cfg["coordinates"]},
          "replacement_meshes":replaced,"new_meshes":pieces,"metrics":metrics,"path_stations":rows,
          "coverage":{"dry":mapping(shore_ground.difference(lake)),"walk":mapping(walk.domain),"water":mapping(bank.water),
                      "old_paving":shore["paving_world"],"taper_ground":mapping(taper_ground),
                      "bank_core_xy":list(bank.hard_edge.coords),"terrace":mapping(terrace),"lake":mapping(lake)},
          "section_inputs":{
              "walk_to_bank": [bank.xy(bank.length*.47,-2.2).tolist(),[590.8,-83.5]],
              "walk_to_terrace": [[571.65,-70.64],[590.7,-80.9]],
              "terrace_approach": [[577.,-82.],[571.9,-70.7]]},
          "paving_probes":paving_probes,"water_probes":water_checks,
          "walk_traverse_probes":[walk.section(s,.237) for s in np.linspace(.057,walk.length-.053,145)],
          "bank_probes":bank_probes,"verge_probes":verge_probes,"terrace_probes":terrace_probes,
          "softened_edge_probes":softened_edge,
          "seam_probes":endpoint_probes(walk,prior_bed,legacy),
          "terrace_probe_mesh":terrace_record["name"],
          "retained_ids":sorted(row["feature_id"] for row in old.values() if row["role"] not in {"water_connection","seam_terrain"})}
    with gzip.open(root/"岸弯与接续网格.json.gz","wt",encoding="utf-8",compresslevel=5) as stream:
        json.dump(scene,stream,ensure_ascii=False,separators=(",",":"))
    (root/"岸弯统计.json").write_text(json.dumps(metrics,ensure_ascii=False,indent=2)+"\n","utf-8")
    print(json.dumps(metrics,ensure_ascii=False,indent=2))


if __name__=="__main__":
    build(ROOT)
