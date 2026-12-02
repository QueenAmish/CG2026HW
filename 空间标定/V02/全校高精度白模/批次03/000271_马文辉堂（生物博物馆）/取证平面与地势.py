"""Compare frozen R001 with the 475 outline drawn in the official 2022 traffic sheet."""

from pathlib import Path
import math
import json
import gzip
import hashlib

import numpy as np
from pyproj import Transformer
from shapely.geometry import Point, Polygon, LineString, shape, mapping
from shapely.ops import nearest_points
from shapely.strtree import STRtree
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager


HERE=Path(__file__).resolve().parent
INPUT=HERE/"campus_input.json"
TERRAIN=HERE/"terrain_input.json.gz"
BOUNDARY_SHEET="https://zwc.sysu.edu.cn/article/485"
# Manual picks on p.1 at the seven-times raster crop with PDF page origin (431, 413).
# Red building outline only. Green bed/landscape marks and blue traffic arrows are separate.
PDF_PIXELS=np.array([(499,394),(562,407),(561,418),(599,425),(612,444),(603,480),(613,483),
                     (585,607),(601,633),(598,653),(571,673),(545,666),(526,702),(496,728),
                     (466,738),(444,742),(425,738),(418,767),(393,785),(374,781),(355,756),
                     (230,728),(230,719),(196,714),(180,688),(189,656),(182,653),(196,587),
                     (382,626),(395,566),(457,578)],dtype=float)
CONTROLS=((27,5),(28,6),(29,7),(30,8),(0,9))


def display_ground():
    with gzip.open(TERRAIN,"rt",encoding="utf-8") as f:
        raw=json.load(f)
    vertices=np.asarray(raw["vertices"])
    triples=vertices[np.asarray(raw["faces"])]
    geometry=[Polygon(pts[:,:2]) for pts in triples]
    spatial=STRtree(geometry)

    def h(x,y):
        point=Point(x,y)
        found=spatial.query(point,predicate="intersects")
        for at in found:
            a,b,c=triples[at]
            coefficients=np.linalg.solve(np.column_stack((b[:2]-a[:2],c[:2]-a[:2])),[x-a[0],y-a[1]])
            return float(a[2]+coefficients[0]*(b[2]-a[2])+coefficients[1]*(c[2]-a[2]))
        return None

    return h,len(vertices),len(triples)


def fit_plan(old_outline):
    flipped=PDF_PIXELS*np.array([1,-1])
    targets=np.asarray(old_outline.exterior.coords[:-1])
    matrix=[]
    rhs=[]
    for px_id,osm_id in CONTROLS:
        x,y=flipped[px_id]
        matrix.extend([[x,-y,1.,0.],[y,x,0.,1.]])
        rhs.extend(targets[osm_id])
    a,b,tx,ty=np.linalg.lstsq(matrix,rhs,rcond=None)[0]
    angle=math.degrees(math.atan2(b,a))
    projected=flipped@np.array([[a,b],[-b,a]])+np.array([tx,ty])
    errors=[]
    for pdf,osm in CONTROLS:
        errors.append({"pdf_pixel_index":pdf,"R001_vertex_index":osm,
                       "fitted_local_xy_m":projected[pdf].tolist(),"frozen_local_xy_m":targets[osm].tolist(),
                       "error_m":float(np.linalg.norm(projected[pdf]-targets[osm]))})
    params={"method":"least-squares similarity, pixel y reversed", "scale_m_per_crop_pixel":math.hypot(a,b),
            "rotation_deg_after_y_flip":angle,"translation_xy_m":[tx,ty],"points":errors,
            "rms_control_error_m":math.sqrt(sum(r["error_m"]**2 for r in errors)/len(errors))}
    return projected,params


def front_arc(nodes):
    q=nodes[11:17]
    a=q.mean(axis=0)
    v=q-a
    cx,cy,c=np.linalg.lstsq(np.column_stack((2*v[:,0],2*v[:,1],np.ones(len(v)))),
                          np.linalg.norm(v,axis=1)**2,rcond=None)[0]
    center=a+np.array([cx,cy])
    radius=math.sqrt(c+cx*cx+cy*cy)
    arc_angles=np.unwrap(np.arctan2((q-center)[:,1],(q-center)[:,0]))
    angle_mid=(arc_angles[0]+arc_angles[-1])/2
    direction=np.array([math.cos(angle_mid),math.sin(angle_mid)])
    normal_side=np.array([-direction[1],direction[0]])
    middle=center+radius*direction
    return center, radius, middle, direction, normal_side, np.linalg.norm(q-center,axis=1)-radius


def main():
    data=json.loads(INPUT.read_text(encoding="utf-8"))
    old=shape(data["frozen_plan"])
    nodes,params=fit_plan(old)
    new=Polygon(nodes)
    assert new.is_valid
    terrain,vert_count,tri_count=display_ground()
    midpoint=np.array(new.centroid.coords[0])
    center, radius, front_mid, forward, side, residual=front_arc(nodes)

    road=[(row,shape(row["geometry_local"])) for row in data["nearby_roads"]]
    nearby=[(row,shape(row["shape"])) for row in data["nearby_buildings"]]
    route_names={"way/300949478":"东侧教学组团通路","way/301016424":"近侧支路","way/301016544":"园南路"}
    adjacent=[]
    marks={"弧窗入口中轴":front_mid,"三道弧阶外沿候选":front_mid+1.70*forward,
           "东侧随坡接入候选":front_mid+3.25*side+2.15*forward,"入口西侧接脚":front_mid-4.8*side+1.23*forward,
           "西端墙脚":nodes[24]+np.asarray([-.35,-.16]),"西侧后场":nodes[27]+np.asarray([-.51,.47]),
           "东北返回角":nodes[2]+np.asarray([.31,.42]),"门前旧院地":front_mid+6.1*forward}
    for src,g in road:
        if new.distance(g)>33.:
            continue
        key=src["osm_id"]
        _c,p=nearest_points(Point(front_mid),g)
        if key in {"way/300949478","way/301016544"}:
            marks[route_names[key]+"交接点"]=np.array(p.coords[0])
        adjacent.append({"id":key,"name":src.get("name") or route_names.get(key,"未命名"),
                         "candidate_min_distance_m":new.distance(g),"frozen_min_distance_m":old.distance(g),
                         "closest_to_entry_centerline_xy_m":list(p.coords[0])})
    other=[{"name":row["name"],"part_id":row["part_id"],"distance_to_frozen_m":old.distance(g),
           "distance_to_candidate_m":new.distance(g),"intersection_m2":new.intersection(g).area}
           for row,g in nearby]
    ll={}
    to_wgs=Transformer.from_crs(32649,4326,always_xy=True)
    o=data["coordinates"]["origin_v01"]
    txy=np.array([o["easting_m"],o["northing_m"]])
    for k,xy in marks.items():
        utm=xy+txy
        ll[k]={"local_xy_m":xy.tolist(),"utm_easting_northing":utm.tolist(),"wgs84_lon_lat":list(to_wgs.transform(*utm)),
               "frozen_display_terrain_z_m":terrain(*xy),"status":"display_diagnostic_only"}
    extent={"frozen_m2":old.area,"candidate_m2":new.area,"intersection_m2":old.intersection(new).area,
            "iou":old.intersection(new).area/old.union(new).area,"frozen_only_m2":old.difference(new).area,
            "candidate_only_m2":new.difference(old).area,"max_edge_distance_m":old.boundary.hausdorff_distance(new.boundary)}
    profile=[]
    for s in np.linspace(-2.,8.,21):
        x,y=front_mid+s*forward
        profile.append({"signed_station_m":float(s),"xy":[x,y],"terrain_display_z_m":terrain(x,y)})
    result={"part_id":data["part_id"],"entity_id":data["entity_id"],"geometry_revision":data["geometry_revision"],
            "display_revision":"MWH475-PDF-PHOTO-CANDIDATE-01","status":"for_review_photo_and_construction_map",
            "source_document":BOUNDARY_SHEET,"document_caption":"逸仙路南段第三施工段交通围蔽方案图第1页",
            "rendered_figure_pick_info":{"pdf_crop_origin_pt":[431,413],"render_scale":7,"pixels":PDF_PIXELS.tolist()},
            "frozen_outline":mapping(old),"candidate_outline":mapping(new),"areas":extent,"alignment":params,
            "campus_v01_crs":"EPSG:32649 local using original origin translation", "frozen_origin_m":txy.tolist(),
            "neighbors":other,"adjacent_roads":adjacent,
            "candidate_front_geometry":{"curve_center_xy_m":center.tolist(),"radius_m":radius,
                                         "curve_diagnostic_max_residual_m":float(np.abs(residual).max()),
                                         "facade_bisector_xy_m":front_mid.tolist(),"forward_world_vector":forward.tolist(),
                                         "direction_cw_from_grid_north_degrees":math.degrees(math.atan2(*forward))%360.,
                                         "source_scope":"2022 map red outline approximated with a curve; full-size curvature not surveyed"},
            "existing_terrain":{"native_preview_vertices":vert_count,"native_preview_triangles":tri_count,
                                "statistics":ll,"front_profile":profile},
            "frozen_inputs_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (INPUT,TERRAIN)}}
    (HERE/"新旧平面与近场证据.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fontManager.addfont(str(font))
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,(plan,section)=plt.subplots(1,2,figsize=(13.8,6.2),gridspec_kw={"width_ratios":[1.45,1.]})
    for row,g in nearby:
        plan.fill(*g.exterior.xy,alpha=.17,color="#68788a")
        plan.plot(*g.exterior.xy,c="#77868f",lw=1.0)
        plan.annotate(row["name"],(g.centroid.x,g.centroid.y),ha="center",fontsize=9)
    for row,line in road:
        if line.distance(new)>27:
            continue
        plan.plot(*line.xy,color="#9d9d9d",lw=1.3)
    plan.plot(*old.exterior.xy,color="#2d435c",lw=2.1,ls="--",label="冻结 R001")
    plan.plot(*new.exterior.xy,color="#b46526",lw=1.9,label="交通围蔽图定位候选")
    plan.fill(*new.exterior.xy,color="#f7a55b",alpha=.15)
    plan.scatter(*front_mid,c="#a63b42",s=30,zorder=5)
    plan.arrow(*front_mid,*(forward*6.7),color="#9a3e41",length_includes_head=True,width=.16)
    text=front_mid+5.2*forward+2.9*side
    plan.text(*text,"入口/立面朝向",ha="center",fontsize=9,color="#893c3a")
    plan.set(xlim=(-192,-125),ylim=(-418,-337),xlabel="V01 局部 X（m）",ylabel="V01 局部 Y（m）",
             title="475 栋平面证据与近场道路")
    plan.set_aspect("equal")
    plan.legend(loc="upper left",fontsize=8)
    plan.grid(alpha=.21)
    z=[r["terrain_display_z_m"] for r in profile]
    section.plot([r["signed_station_m"] for r in profile],z,"o-",c="#447b8b",lw=1.5,markersize=3)
    section.axvline(0.,c="#8c4141",lw=.96,ls="--")
    section.set(xlabel="沿入口外向的距离（m）",ylabel="冻结显示地形 Z（m）",
                title="入口中轴地势对比基线")
    section.grid(alpha=.25)
    fig.text(.49,.057,"控制点用于把无独立地理坐标的工程图定位到现有校园。入口阶高、窗列与屋顶尺寸还需按照片调整。",ha="center",fontsize=9)
    fig.tight_layout(rect=(0,.082,1,1))
    fig.savefig(HERE/"新旧平面与入口地势.png",dpi=188)
    print(json.dumps({"areas":extent,"neighbors":other,"fit":params,"front":result["candidate_front_geometry"],
                      "terrain":{k:v["frozen_display_terrain_z_m"] for k,v in ll.items()}},ensure_ascii=False))


if __name__=="__main__":
    main()
