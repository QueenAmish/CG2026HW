
"""Build the 204 west-side ramp registered to the sealed plan."""

from math import ceil, hypot
import json
from pathlib import Path

from white_mesh import Geometry


RAMPSOURCE = ["D204-RAMP-GRAPHIC", "D204-ACCESS-DESIGN"]


def segment_stations(polyline, limit=.24):
    stations = [polyline[0]]
    for a,b in zip(polyline,polyline[1:]):
        count = ceil(hypot(b[0]-a[0],b[1]-a[1])/limit)
        for i in range(1,count+1):
            stations.append(tuple(a[j]+(b[j]-a[j])*i/count for j in range(2)))
    return stations


def extrude_strip(sections):
    """Join successive cross sections into a single closed slab."""
    points = []
    for a,b in sections:
        points.extend((a[0],a[1],b[1],b[0]))
    faces = [(0,1,2,3)]
    for offset in range(0,len(points)-4,4):
        faces.extend((offset+j,offset+4+j,offset+4+(j+1)%4,offset+(j+1)%4)
                     for j in range(4))
    i = len(points)-4
    faces.append((i+3,i+2,i+1,i))
    shape = Geometry()
    shape.push(points,faces)
    return shape


def add_204_access(project, site_height):
    rules = json.loads(Path(__file__).with_name("access_204_plan.json").read_text("utf-8"))
    west = project.lift.left - rules["drawn_strip_width_m"]
    east = project.lift.left + .008
    center = (west+east)/2
    south, north = rules["strip_south_north_local_v_m"]
    platform_end = south + rules["landing_depth_m"]
    turn_v = (south+platform_end)/2
    bridge_z = project.base
    high = bridge_z-.003
    low = max(site_height(x,north) for x in (west,center,east))+.010
    assert high>low

    def ramp_z(v):
        portion=max(0.,(v-platform_end)/(north-platform_end))
        return high+(low-high)*portion

    def ramp_sections():
        for v in (south,platform_end,north):
            z = ramp_z(v)
            yield tuple(((x,v,site_height(x,v)-.040),(x,v,z)) for x in (west,east))

    ramp = extrude_strip(list(reversed(list(ramp_sections()))))
    item, positions = project.b.add("lift-access-ramp",ramp,"ramp","paving",
                                     layer=project.b.site,walk="both",src=RAMPSOURCE)
    project.b.add_checks(item,positions,[1,5,9])
    rails = Geometry()
    side_paths=(
        ((west+.043,south+.052),(west+.043,platform_end),(west+.043,north-.045)),
        ((east-.058,platform_end+.051),(east-.058,north-.045)),
        ((west+.043,south+.052),(east-.058,south+.052)),
    )
    for polyline in side_paths:
        for a,b in zip(polyline,polyline[1:]):
            for offset in (.68,.935):
                rails.tube((*a,ramp_z(a[1])+offset),(*b,ramp_z(b[1])+offset),.024,16)
        for u,v in segment_stations(polyline,.59):
            z = ramp_z(v)
            rails.chamfer_box(u-.037,u+.037,v-.038,v+.038,z-.004,z+.034,.008)
            rails.tube((u,v,z+.030),(u,v,z+.945),.016,14)
    project.b.create("lift-access-ramp-handrails",rails,"railing","metal",
                     layer=project.b.site,walk="obstacle",src=RAMPSOURCE)

    # Attach the foot to the surveyed road context with a short apron that follows the grade.
    # The north bypass uses its previous envelope, clear of this ramp branch.
    road = next(r for r in project.input["nearby_roads"] if r["osm_id"]=="way/301016466")
    road_line = [project.f.uv(*p[:2]) for p in road["geometry_local"]["coordinates"]]
    a,b=road_line[0],road_line[-1]
    road_u=project.lift.left-4.52
    road_v=a[1]+(b[1]-a[1])*(road_u-a[0])/(b[0]-a[0])
    road_connection = (road_u,road_v)
    first_turn = (project.lift.left-3.23,14.95)
    du,dv = (b-a for a,b in zip(road_connection,first_turn))
    step = .17/hypot(du,dv)
    road_overlap = (road_u-step*du,road_v-step*dv)
    apron_line = [road_overlap,road_connection,first_turn,
                  (project.lift.left-2.16,14.80),(center,14.10),(center,north)]
    apron = segment_stations(apron_line)
    other = apron[-1][1]+.70
    sections=[]
    apron_centers=[]
    for i,(u,v) in enumerate(apron):
        prev=apron[max(0,i-1)]
        next_=apron[min(len(apron)-1,i+1)]
        u_dir,v_dir=(next_[0]-prev[0],next_[1]-prev[1])
        length=hypot(u_dir,v_dir)
        offsets = ((east-west)/2*v_dir/length, -(east-west)/2*u_dir/length)
        sides=[]
        section_grade = max(site_height(u+dx*offsets[0],v+dx*offsets[1])
                            for dx in (-1,-.5,0.,.5,1))
        for sign in (1,-1):
            x,y=u+sign*offsets[0],v+sign*offsets[1]
            ground=site_height(x,y)
            blend=max(0.,min(1.,(other-v)/.70))
            top=section_grade+.013 if i else ground
            z=top*(1-blend)+low*blend
            sides.append(((x,y,ground-.040),(x,y,z)))
        sections.append(tuple(sides))
        apron_centers.append((u,v,(sides[0][1][2]+sides[1][1][2])/2))
    approach = extrude_strip(sections)
    project.b.create("lift-access-approach",approach,"site","paving",
                     layer=project.b.site,walk="both",src=["D204-ACCESS-DESIGN"])
    path=list(apron_centers[1:])
    ramp_stations=segment_stations([(center,north),(center,platform_end),(center,turn_v)])
    path.extend((u,v,ramp_z(v)) for u,v in ramp_stations[1:])
    path.extend([(east-.045,turn_v,high),(east+.27,turn_v,bridge_z),
                 (project.lift.mid,turn_v,bridge_z),(project.lift.mid,project.lift.div-.43,bridge_z)])
    project.path("accessible-west-ramp-to-gallery","L1",path,.215)
    project.path("ramp-landing-to-main-corridor","L1",
                 [(project.lift.mid,turn_v,bridge_z),(project.lift.mid,project.s+.295,bridge_z),
                  (project.lift.mid,project.s-.375,bridge_z),(project.lift.mid,project.cy,bridge_z)],.215)
    contacts = project.surface["contacts"]
    for label,p in (("坡道北端接线",(center,north,low)),("坡道首层平台",(center,turn_v,high)),
                    ("坡道接入校道",path[0])):
        contacts.append({"id":label,"xyz":project.f.xyz(p)})

    project.lift.west_ground_opening = (south+.09,platform_end-.057)
    project.ramp_readback = {
        "source_ids":RAMPSOURCE,
        "documented_placement":"附梯西侧，呈南北向窄长带",
        "drawing_scale_estimate_local_uv_m":[west,south,project.lift.left,north],
        "modeled_bounds_local_uv_m":[west,south,east,north],
        "walk_state":"inferred",
        "road_id":road["osm_id"],
        "path_id":"accessible-west-ramp-to-gallery",
        "landing_route_id":"ramp-landing-to-main-corridor",
        "steps":[{"v_m":v,"z_m":ramp_z(v)} for v in (south,platform_end,north)],
        "levels":{"landing":high,"toe":low},
        "slope_m_per_m":(high-low)/(north-platform_end),
        "landing_opening_local_v_m":project.lift.west_ground_opening,
        "expected_route_center_local_u_m":center,
    }

