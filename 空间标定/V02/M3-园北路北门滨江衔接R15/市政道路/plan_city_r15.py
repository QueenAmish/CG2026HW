"""Build a source-anchored cross-level representation of Binjiang East Road."""

import argparse
from collections import Counter
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import numpy as np
from pyproj import Transformer
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
import shapely as shp
from shapely.geometry import LineString, Point, Polygon, box, shape

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from project_r15 import CITY, GATE, ORIGIN, REVIEW, ROADS, TIN, digest, read, write
from plan_common import features, gridded, read_geometry, shapes


OSM=CITY/"北门滨江OSM快照.osm"
OSM_SHA="f585c7ec12384373d95261e330ca6ca418e215008e26a44a65e0668fc9d17522"
X0,X1=-68.,412.
WEST,EAST=124.6,225.15
DISPLAY_PROFILE=[
    [-68.,3.08],[-36.,3.08],[-8.,2.81],[65.,.10],[124.6,-3.65],
    [168.,-4.24],[225.15,-3.75],[271.,-1.00],[350.,2.29],[385.,3.23],[412.,3.35]
]
MAINWAYS=((509576236,291549767,291549768),(443805251,440447744,440439559))
SLOWWAYS=(699236923,699236924,699236925)
LINKS=(292244578,292244579,292244584,292244585,292244586)


def map_data():
    assert digest(OSM)==OSM_SHA
    doc=ET.parse(OSM).getroot()
    t=Transformer.from_crs(4326,32649,always_xy=True)
    nodes={}
    for item in doc.iterfind("node"):
        node=item.attrib
        x,y=t.transform(float(node["lon"]),float(node["lat"]))
        nodes[int(node["id"])]=(x-ORIGIN[0],y-ORIGIN[1])
    ways={}
    for item in doc.iterfind("way"):
        way=int(item.attrib["id"])
        pts=[nodes[int(n.attrib["ref"])] for n in item.iterfind("nd")]
        tags={n.attrib["k"]:n.attrib["v"] for n in item.iterfind("tag")}
        ways[way]={"xy":pts,"tags":tags}
    return ways


def interpolate_lateral(ways, ids):
    p=np.asarray(sorted(set(p for way in ids for p in ways[way]["xy"])))
    _,ix=np.unique(p[:,0],return_index=True)
    return PchipInterpolator(p[ix,0],p[ix,1],extrapolate=True)


def profile(rows):
    return PchipInterpolator(*np.asarray(rows,dtype=float).T,extrapolate=True)


def panel(low,high,start,stop,step=1.0):
    x=np.linspace(start,stop,int(np.ceil((stop-start)/step))+1)
    return Polygon(np.vstack([np.c_[x,low(x)],np.c_[x,high(x)][::-1]]))


def along(path,pitch=1.):
    d=np.linspace(0,path.length,int(np.ceil(path.length/pitch))+1)
    return np.asarray([path.interpolate(s).coords[0] for s in d]),d


def basis(ways):
    s,n=[interpolate_lateral(ways,ids) for ids in MAINWAYS]
    xy=np.asarray(sorted(set(q for way in (699236922,*SLOWWAYS) for q in ways[way]["xy"])))
    slow=PchipInterpolator(xy[:,0],xy[:,1],extrapolate=False)
    # This long OSM ring includes both banks. Isolate the south bank using the
    # registered aerial image and the quay crossings that lie in the sample.
    shore=np.asarray(sorted(set((x,y) for x,y in ways[9768213]["xy"]
                               if -170.<=x<=555. and 720.<=y<=810.)))
    _,si=np.unique(shore[:,0],return_index=True)
    bank=PchipInterpolator(shore[si,0],shore[si,1],extrapolate=False)
    assert np.all(np.isfinite(bank(np.asarray([X0,X1]))))
    main=profile(DISPLAY_PROFILE)
    south=lambda x:s(x)-3.47
    north=lambda x:n(x)+3.47
    median=lambda x:(s(x)+n(x))/2.
    highway=panel(south,north,X0,X1,.8)
    slow_route=panel(lambda x:slow(x)-1.45,lambda x:slow(x)+1.45,X0,xy[-1,0],.8)
    south_edge=profile([[-68.,624.],[-10.,624.],[58.,629.],[124.,635.],[175.,632.],
                        [221.,630.],[288.,623.],[350.,616.],[412.,635.]])
    full_land=panel(south_edge,bank,X0,X1,1.0)
    land=full_land
    box_envelope=panel(lambda t:median(t)-14.0, lambda t:median(t)+13.0,WEST,EAST,.8)
    cuts=shp.union_all([highway,slow_route]).difference(box_envelope)
    return (s,n,slow,bank,main,south,north,median,highway,slow_route,land,box_envelope,cuts)


def top_grade():
    approach=profile([[624.,2.78],[644.77,2.56],[658.,2.71],[684.,3.0],
                      [704.,3.41],[715.,3.46],[746.,3.46],[793.,3.46]])
    source=read(GATE/"广场四周接口.json")
    def find_points(data):
        if isinstance(data,dict):
            for v in data.values():
                yield from find_points(v)
        elif isinstance(data,list):
            if len(data)==3 and all(isinstance(t,(float,int)) for t in data):
                if 130.<data[0]<231. and 632.<data[1]<740. and 2.<data[2]<5.:
                    yield data
            else:
                for v in data:
                    yield from find_points(v)
    edge=np.asarray(list(find_points(source)))
    assert len(edge)>90
    kdtree=cKDTree(edge[:,:2])

    def z(x,y):
        points=np.c_[x.ravel(),y.ravel()]
        distance,index=kdtree.query(points,k=1)
        weight=np.maximum(1.-distance/21.,0.)**2
        alt=approach(np.clip(y.ravel(),624.,790.))
        h=alt*(1.-weight)+edge[index,2]*weight
        return h.reshape(x.shape)
    return z


def pack_surface(sets,name,poly,z,step=1.5):
    if not poly.is_empty:
        q=gridded(poly,z,step)
        if len(q):
            sets[name]=q.astype(np.float32)


def turn_lanes(ways,main,top,land):
    rows={}
    for wid in LINKS:
        raw=LineString(ways[wid]["xy"])
        xy,stations=along(raw,.65)
        alt=top(xy[:,0],xy[:,1])
        # The only joins to the public carriageway are mapped shared nodes.
        if wid in (292244578,292244586):
            correction=main(xy[0,0])-alt[0]
            alt+=correction*np.maximum(1.-stations/42.,0.)**2
        if wid in (292244579,292244585):
            correction=main(xy[-1,0])-alt[-1]
            alt+=correction*np.maximum(1.-(stations[-1]-stations)/32.,0.)**2
        width=5.1 if wid==292244584 else 3.5
        rows[wid]={"path":raw,"shape":raw.buffer(width/2.,cap_style="flat",join_style="round").intersection(land),
                   "samples":np.c_[xy,alt],"width":width}
    return rows


def city_surfaces(ways, r):
    s,n,slow,bank,main,south,north,median,highway,slow_route,land,cover,cuts=r
    top=top_grade()
    road_z=lambda x,y:main(x)-.012*abs(y-median(x))
    slow_profile=profile([[-68.,3.03],[62.,2.70],[92.,.1],[123.,-3.34],
                          [167.,-3.93],[224.,-3.39],[246.,-.95],[275.,2.48],[278.05,2.58]])
    slow_top=lambda x,y:slow_profile(x)
    links=turn_lanes(ways,main,top,land)
    plaza=Polygon(ways[301035491]["xy"])
    old=read_geometry(REVIEW/"校园接续原地面.geojson")
    oldroad=read_geometry(ROADS/"道路精确承托域.geojson")
    buildings=[read_geometry(f) for f in (GATE/"学人馆自带地表投影.geojson",GATE/"地环大楼需去重区域.geojson") if f.exists()]
    campus=shp.union_all([old,oldroad,*buildings],grid_size=1.e-6)
    shared=land.difference(shp.union_all([plaza,campus,cuts,*[i["shape"] for i in links.values()]],grid_size=1.e-6))
    greens=[Polygon(ways[wid]["xy"]) for wid in (1487530543,1487530544)]
    green=shp.union_all(greens).intersection(shared)
    path=LineString(ways[309206794]["xy"]).intersection(box(56.,690.,330.,785.))
    promenade=path.buffer(2.05, cap_style="flat").intersection(shared)
    green=green.difference(promenade)
    shared=shared.difference(shp.union_all([green,promenade],grid_size=1.e-6))
    upper=shared.intersection(box(60.,703.,330.,790.))
    outer=shared.intersection(shp.union_all([box(X0,675.,47.,808.),box(316.,674.,X1,801.)]))
    upper=upper.difference(outer)
    other=shared.difference(shp.union_all([upper,outer],grid_size=1.e-6))
    sets={}
    # Keep the exact longitudinal crown as a mesh edge so paint and wheel paths
    # remain on the road instead of over an interpolation chord.
    halves=[gridded(panel(a,b,X0,X1,.8),road_z,1.) for a,b in ((south,median),(median,north))]
    sets["carriageway"]=np.concatenate(halves).astype(np.float32)
    pack_surface(sets,"slow_grade_black",slow_route.difference(cover),slow_top,1.)
    pack_surface(sets,"slow_covered_concrete",slow_route.intersection(cover),slow_top,1.)
    pack_surface(sets,"promenade",promenade,top,1.35)
    pack_surface(sets,"edge_paving",upper,top,1.5)
    pack_surface(sets,"withheld_planting",green,top,1.7)
    pack_surface(sets,"city_ground",other,top,2.0)
    pack_surface(sets,"registered_context",outer,top,2.0)
    # Coincident surface branches are merged once along the north gate side road.
    taken=highway.difference(cover)
    for wid,item in links.items():
        coordinates,heights=item["samples"][:,:2],item["samples"][:,2]
        stations=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(coordinates,axis=0),axis=1))]
        def lane_z(x,y):
            q=shp.line_locate_point(item["path"],shp.points(x.ravel(),y.ravel()))
            return np.interp(q,stations,heights).reshape(x.shape)
        poly=item["shape"].difference(shp.union_all([taken,plaza,campus],grid_size=1.e-6))
        pack_surface(sets,f"link_{wid}",poly,lane_z,.85)
        taken=shp.union_all([taken,poly],grid_size=1.e-6)
    for name,geo in (("北岸",panel(bank,lambda u:np.full_like(u,851.),X0,X1,2.)),):
        pack_surface(sets,"pearl_water",geo,lambda x,y:np.full_like(x,1.28),2.6)
    np.savez_compressed(CITY/"市政分层铺面.npz",**sets)
    return sets,{"walk":promenade,"planters":green,"ground":shared,"links":links,"shore":path,"top":top,
                 "main_z":road_z,"slow_z":slow_top,"campus":campus,"plaza":plaza}


def solid_inputs(r,extra):
    s,n,slow,bank,main,south,north,median,highway,slow_route,land,cover,cuts=r
    top,road_z,slow_z=extra["top"],extra["main_z"],extra["slow_z"]
    x=np.linspace(X0,X1,641)
    shape={}
    for side,func,sign in (("south",south,-1.),("north",north,1.)):
        y=func(x)
        lo=road_z(x,y)
        # In the box the wall remains capped; the top of each open cut follows display grade.
        hi=np.maximum(top(x,y)+.24,lo+.13)
        wall=np.c_[x,y,lo,hi]
        shape[f"wall_{side}"]=wall.tolist()
    for name,us in (("west",WEST),("east",EAST)):
        z=main(us)
        shape[f"mouth_{name}"]={"x_m":us,"center_y_m":float(median(us)),"deck_low_m":float(top(np.array(us),np.array(median(us)))-.57),
                                "clear_width_m":27.,"road_z_m":float(z)}
    c=np.linspace(WEST,EAST,174)
    yc=median(c)-.5
    shape["roof_stations"]=np.c_[c,yc,top(c,yc)-.18].tolist()
    shape["bank_stations"]=np.c_[x,bank(x),top(x,bank(x))].tolist()
    shape["walk_edge_controls"]=[]
    path=LineString(extra["shore"])
    if not path.is_empty:
        p,_=along(path,1.0)
        shape["walk_edge_controls"]=np.c_[p,top(p[:,0],p[:,1])].tolist()
    shape["carriage_route"]={"east":np.c_[x,s(x),road_z(x,s(x))].tolist(),
                            "west":np.c_[x[::-1],n(x[::-1]),road_z(x[::-1],n(x[::-1]))].tolist()}
    xl=np.linspace(66.293,275.096,212)
    shape["slow_stations"]=np.c_[xl,slow(xl),slow_z(xl,slow(xl))].tolist()
    xs=np.linspace(WEST-.13,EAST+.13,209)
    ys=slow(xs)
    zs=slow_z(xs,ys)
    shape["slow_covered_structure"]=np.c_[xs,ys,zs].tolist()
    shape["slow_open_walls"]={}
    for name,a,b in (("west",58.,123.95),("east",225.20,276.8)):
        steps=np.linspace(a,b,int(np.ceil((b-a)/.52))+1)
        for sign in (-1,1):
            y=slow(steps)+1.45*sign
            base=slow_z(steps,y)
            shoulder=np.maximum(top(steps,y)+.045,base+.075)
            shape["slow_open_walls"][f"{name}_{sign:+d}"]=np.c_[steps,y,base,shoulder].tolist()
    ways=map_data()
    campus_edge=np.asarray(sorted(set((x,y) for x,y in ways[300917756]["xy"]
                                      if 70.<x<162. and 638.<y<652.)))
    with np.load(TIN) as data:
        points=data["vertices"]
        faces=data["faces"][:,:3]
        local=(points[:,0]>82.)&(points[:,0]<147.)&(points[:,1]>639.)&(points[:,1]<655.)
        simpl=points[faces[local[faces].any(axis=1)]]
    spatial=shp.STRtree(shapes(simpl[...,:2]))
    edge=[]
    for ex in np.linspace(87.5,141.1,143):
        ey=float(np.interp(ex,campus_edge[:,0],campus_edge[:,1]))
        # Interior offsets read the original campus slope; the narrow face follows
        # the original boundary in XY and meets the lower city grade.
        matches=spatial.query(Point(ex,ey-.10),predicate="intersects")
        if len(matches):
            tri=simpl[matches[0]]
            plane=np.cross(tri[1]-tri[0],tri[2]-tri[0])
            high=tri[0,2]-np.dot(np.asarray([ex,ey])-tri[0,:2],plane[:2])/plane[2]
            low=float(top(np.array(ex),np.array(ey)))-.08
            if high>low+.02:
                edge.append([ex,ey,low,high+.025])
    assert len(edge)>65
    shape["campus_west_collar"]=edge
    # The shore station and both gangways follow the mapped access and the aerial footprint.
    # Heights refer to the current display-water state.
    shape["ferry_dock"]={
        "east_walk":[[154.17,746.98,3.46],[154.26,753.58,3.10],[151.99,754.67,3.02],[152.53,770.35,2.38]],
        "west_walk":[[129.54,749.54,3.46],[129.34,771.33,2.38],[137.68,771.34,2.38]],
        "shore_header":[[131.9,751.2,3.21],[150.7,750.4,3.21]],
        "pontoon":[[102.6,775.6,2.38],[163.4,774.1,2.38]]
    }
    # Two dashed lane dividers and a bilateral centre marking.
    shape["markings"]={}
    for name,ys in (("east_lanes",s(x)),("west_lanes",n(x)),
                    ("median_s",median(x)-.10),("median_n",median(x)+.10)):
        shape["markings"][name]=np.c_[x,ys,road_z(x,ys)+.005].tolist()
    return shape


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cut-only",action="store_true")
    args=p.parse_args()
    ways=map_data()
    r=basis(ways)
    *_,highway,slow_route,land,cover,cuts=r
    write(CITY/"市政切槽.geojson",features([(cuts,{"layer":"open_cut_or_carriageway","state":"geometry estimate"})]))
    if args.cut_only:
        return
    sets,more=city_surfaces(ways,r)
    assert all(len(q)>0 for q in sets.values())
    m=solid_inputs(r,more)
    m["revision"]="R15-NORTH-CITY-02"
    m["raw_osm_sha256"]=OSM_SHA
    m["reference_display_profile"]=DISPLAY_PROFILE
    m["areas_m2"]={name:poly.area for name,poly in [("lower_motor",highway),("lower_slow",slow_route),
                ("covered_box",cover),("hard_land",more["ground"]),("upper_shaded_beds",more["planters"])]}
    m["meshed_triangle_count"]={k:len(v) for k,v in sets.items()}
    write(CITY/"市政道路装配.json",m)
    rows=[(LineString(ways[i]["xy"]).intersection(box(X0,620.,X1,800.)),
           {"osm_id":i,"highway":ways[i]["tags"].get("highway"),
            "layer":ways[i]["tags"].get("layer","0"),"source":ways[i]["tags"]})
           for i in (*sum((tuple(x) for x in MAINWAYS),()),*SLOWWAYS,*LINKS,309206794)]
    rows += [(cover,{"role":"箱涵投影，宽度参考历史工程记录"}),
             (more["ground"],{"role":"地面显示层，已扣除上下层冲突范围"}),
             (more["planters"],{"role":"OSM 林地参照可植区"}),
             (more["walk"],{"role":"滨江慢行道几何"})]
    write(CITY/"市政分层道路.geojson",features(rows))
    print("R15 city surfaces",sum(len(v) for v in sets.values()),m["areas_m2"])


if __name__=="__main__":
    main()
