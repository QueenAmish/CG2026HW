"""Reproduce the 586 source-aligned takeoff without running a building generator."""
import gzip
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
from pyproj import Transformer
from shapely import LineString, Point, Polygon, STRtree, geometry
from shapely.geometry import box

HERE=Path(__file__).resolve().parent


def source(name):
    return json.loads((HERE/name).read_text(encoding="utf-8-sig"))


def sha(name):
    return hashlib.sha256((HERE/name).read_bytes()).hexdigest()


def main():
    c=source("campus_input.json")
    with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
        data=json.load(f)
    gp=geometry.shape(c["frozen_plan"])
    mid=np.asarray(gp.centroid.coords[0])
    ring=np.asarray(gp.exterior.coords)
    axis=(ring[2]-ring[3])/np.linalg.norm(ring[2]-ring[3])
    across=np.array((-axis[1],axis[0]))
    origin=c["coordinates"]["origin_v01"]
    origin=np.asarray([origin["easting_m"],origin["northing_m"]])
    convert=Transformer.from_crs(32649,4326,always_xy=True)
    inverse=Transformer.from_crs(4326,32649,always_xy=True)
    lon,lat=convert.transform(*(mid+origin))

    def world(u,v):
        return mid+axis*u+across*v

    def uv(x,y):
        delta=np.array([x,y])-mid
        return (float(delta@axis),float(delta@across))

    verts=np.array(data["vertices"])
    triangles=verts[np.asarray(data["faces"])]
    polys=[Polygon(x[:,:2]) for x in triangles]
    index=STRtree(polys)

    def z(u,v):
        p=world(u,v)
        for k in index.query(Point(*p),predicate="intersects"):
            tri=triangles[k]
            curve=np.linalg.solve(np.column_stack((tri[:,:2],np.ones(3))),tri[:,2])
            return float(curve[0]*p[0]+curve[1]*p[1]+curve[2])
        return None

    scale=2**19
    tx=(lon+180)/360*scale
    ty=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)*scale/2
    tile_x,tile_y=int(tx)-1,int(ty)-1
    start_x,start_y=int(256*(tx-tile_x)-320),int(256*(ty-tile_y)-235)

    def at_pixel(x,y):
        xx=tile_x+(x+start_x)/256
        yy=tile_y+(y+start_y)/256
        loc=inverse.transform(xx/scale*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*yy/scale)))))
        return np.array(uv(*(np.array(loc)-origin)))

    glass_pts={"NW":[304,161],"NE":[351,173],"SE":[329,250],"SW":[286,241]}
    perimeter_pts={"NW":[284,134],"NE":[383,146],"SE":[354,291],"SW":[259,272]}
    glass_coords={name:at_pixel(*p) for name,p in glass_pts.items()}
    perimeter_coords={name:at_pixel(*p) for name,p in perimeter_pts.items()}
    barrel_metrics=[
        .5*(np.linalg.norm(glass_coords["NW"]-glass_coords["NE"])+np.linalg.norm(glass_coords["SW"]-glass_coords["SE"])),
        .5*(np.linalg.norm(glass_coords["NW"]-glass_coords["SW"])+np.linalg.norm(glass_coords["SE"]-glass_coords["NE"])),
    ]
    image_offset=np.mean(list(perimeter_coords.values()),axis=0)
    center_shift=np.mean(list(glass_coords.values()),axis=0)-image_offset
    def polygon(corners):
        p=box(*corners)
        return Polygon([world(*q) for q in p.exterior.coords])

    walls=polygon((-12.21,-19.54,12.21,19.54))
    roof=polygon((-12.49,-19.79,12.49,19.79))
    barrel=polygon((-.33-6.15,1.15-11.20,-.33+6.15,1.15+11.20))
    canopy=polygon((12.19,-5.10,17.28,5.10))
    steps=polygon((12.18,-4.21,17.0,4.21))
    end=LineString([world(-40,0),world(43,0)])
    roads=[]
    for item in c["nearby_roads"]:
        seg=geometry.shape(item["geometry_local"])
        distance=seg.distance(gp)
        if distance>23:
            continue
        intersection=end.intersection(seg)
        b=[]
        for p in intersection.geoms if hasattr(intersection,"geoms") else (intersection,):
            if p.geom_type=="Point" and not p.is_empty:
                u,v=uv(*p.coords[0])
                b.append({"uv_m":[u,v],"z_m":z(u,v)})
        roads.append({"way":item["osm_id"],"name":item["name"],"distance_from_R001_m":distance,"section_hits":b})
    u_samples=[(u,0) for u in (-35,-27,-22.45,-19,-14,-12.23,-10,0,9,12.23,13.62,14.8,15.6,16.2,17.0,18.5,20,22,26,30,35)]
    v_samples=[(u,v) for v in (-24.,-19.54,-15.5,0,15.5,19.54,26.0) for u in (-12.22,0,12.22)]
    locations=[{"uv_m":[u,v],"xy_m":world(u,v).tolist(),"TIN_z_display_m":z(u,v)} for u,v in u_samples+v_samples]
    output={
      "part_id":c["part_id"],"geometry_revision":c["geometry_revision"],"coordinates":c["coordinates"],
      "inputs_sha256":{name:sha(name) for name in ("campus_input.json","terrain_input.json.gz")},
      "stable_origin_xy_m":mid.tolist(),"stable_origin_utm_m":(origin+mid).tolist(),"longitude_latitude":[lon,lat],
      "u_basis_world":axis.tolist(),"v_basis_world":across.tolist(),"u_azimuth_grid_deg":math.degrees(math.atan2(*axis))%360,
      "frozen_plan_area_m2":gp.area,"frozen_wall_box_dimensions_approx_m":[24.4266,39.0819],
      "roof_ortho_19_controls":{"contour_px":perimeter_pts,"barrel_px":glass_pts,
        "roof_apparent_center_uv_offset_m":image_offset.tolist(),"barrel_relative_to_roof_center_uv_m":center_shift.tolist(),
        "barrel_read_width_len_m":barrel_metrics,"approx_pixel_field_m":.274,
        "note":"Roof plane parallax and tree canopy prevent direct use of this apparent plan offset for wall position.",
        "evidence_id":"WZ-07","tile_upper_left_xy":[tile_x,tile_y],"reference_crop_top_left_offset_pixels":[start_x,start_y]},
      "candidate_outlines":{name:{"world_ring_xy_m":list(p.exterior.coords),"area_m2":p.area}
           for name,p in (("walls",walls),("roof_main_eaves",roof),("barrel",barrel),("entry_canopy",canopy),("entry_steps",steps))},
      "ref_roads":roads,"ground_TIN_checks":locations,"ground_source_triangle_count":len(triangles),
      "display_candidate":{"L1":8.42,"L2":12.12,"L3":15.36,"L4":18.60,"L5":21.84,"L6":25.08,
       "flat_roof_slab_z_m":28.46,"highest_roof_sky_z_m":30.75,"estimated_peak_range_display_Z_m":[29.6,32.1],
       "stair_rises_candidate":9,"stair_start_u_m":17.0,"upper_landing_start_u_m":13.64,
       "lower_walk_display_z_m":7.08,"candidate_canopy_lower_height_over_L1_m":3.03,
       "normal_hall_clearance_m":2.72,"design_bust_pedestal_top_over_L1_m":1.07,
       "display_assumptions":"Length and axis from imagery and the old surveyed-reference context. Height and site are only display proposals.",
       "true_base_H_m":None,"true_height_m":None,"active_display_profile":None}
    }
    (HERE/"证据校准.json").write_text(json.dumps(output,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    for name in ("Microsoft YaHei","SimHei"):
        try:
            font_manager.findfont(name,fallback_to_default=False)
        except ValueError:
            continue
        plt.rcParams["font.family"]=name
        break
    plt.rcParams["axes.unicode_minus"]=False
    fig=plt.figure(figsize=(13.7,8.3),facecolor="#f5f7f5",layout="constrained")
    fig.suptitle("伍沾德堂（586）｜冻结平面、屋面候选与入口",fontsize=15,x=.02,ha="left")
    layout=fig.add_gridspec(2,2,width_ratios=(1.34,1.))
    plan=fig.add_subplot(layout[:,0])
    plan.set_title("同一坐标中的候选轮廓",loc="left")
    for item in c["nearby_roads"]:
        p=geometry.shape(item["geometry_local"]).intersection(box(31,409,151,533))
        q=p.geoms if hasattr(p,"geoms") else (p,)
        for u in q:
            if u.geom_type=="LineString" and not u.is_empty:
                plan.plot(*u.xy,color="#8c9a9c",lw=1)
    for neighbor in c["nearby_buildings"]:
        p=geometry.shape(neighbor["shape"])
        plan.fill(*p.exterior.xy,fc="#d3dbd7",ec="#7d8f88",alpha=.85)
    for name,p,col,fill in (
        ("独立墙脚候选",walls,"#3b737d","#cadcdd"),("主屋面",roof,"#9c6550",None),
        ("玻璃筒拱",barrel,"#229292","#98b9b5"),("东雨篷",canopy,"#94615b",None),
        ("主阶",steps,"#b77e57",None),
    ):
        if fill:
            plan.fill(*p.exterior.xy,fc=fill,ec=col,lw=1.4,label=name)
        else:
            plan.plot(*p.exterior.xy,color=col,lw=1.6,label=name)
    plan.plot(*gp.exterior.xy,"--",lw=1.25,color="#25282a",label="R001")
    profile=np.array([world(-29,0),world(38,0)])
    plan.plot(*profile.T,ls=":",color="#3c5a68")
    plan.text(113,473,"逸仙路",color="#395d5d")
    plan.text(42,440,"丰盛堂局部",color="#375956")
    plan.text(102,516,"学人馆局部",color="#375956")
    plan.text(64,421,"向南往 576 伍舜德图书馆",fontsize=8.5,color="#445453")
    plan.annotate("格网北",xy=(141,517),xytext=(141,504),ha="center",fontsize=8.5,
                  arrowprops={"arrowstyle":"->","color":"#313937"})
    plan.set_xlim(29,150)
    plan.set_ylim(409,532)
    plan.set_aspect("equal")
    plan.set_xlabel("V01 X（m）")
    plan.set_ylabel("V01 Y（m）")
    plan.grid(alpha=.18)
    plan.legend(loc="upper left",fontsize=8,ncols=2)
    elev=fig.add_subplot(layout[0,1])
    elev.set_title("东向楼层标高候选",loc="left")
    h=output["display_candidate"]
    elev.plot([-19.54,-19.54,19.54,19.54],[h["L1"],28.46,28.46,h["L1"]],lw=1.6,c="#556e72")
    for k in range(1,7):
        z0=h[f"L{k}"]
        elev.plot([-19.54,19.54],[z0,z0],lw=1.4,color="#446966")
        elev.text(20.2,z0-.13,f"L{k} {z0:.2f}",fontsize=8)
    elev.plot([-11.2,-11.2,11.2,11.2],[28.46,30.75,30.75,28.46],lw=1.7,ls="--",color="#92776b")
    elev.text(-10.5,31.23,"中央筒拱沿当地南北长轴",fontsize=8)
    elev.axhline(c["display_roof_z_m"],ls=":",lw=1.4,c="#6a7e8c")
    elev.text(-18,26.5,"旧体量平顶（显示）",fontsize=8)
    elev.set_xlabel("局部 v（m）")
    elev.set_ylabel("显示 Z（m）")
    elev.set_xlim(-24,26)
    elev.set_ylim(6.5,33.4)
    elev.grid(alpha=.18)
    sec=fig.add_subplot(layout[1,1])
    sec.set_title("西路到东门的地形参考剖面",loc="left")
    q=np.linspace(-29,37,200)
    sec.plot(q,[z(u,0) for u in q],lw=2,label="冻结 TIN",color="#596855")
    sec.plot([-12.2,13.64],[8.42,8.42],lw=1.5,label="首层候选完成面",color="#416d7b")
    ts=np.linspace(13.64,17.,10)
    zs=np.linspace(8.42,7.08,10)
    sec.step(ts,zs,where="post",color="#b9785e",label="主门候选石阶")
    sec.set_xlim(-29,37)
    sec.set_ylim(5.8,9.22)
    sec.set_xlabel("局部 u（m）")
    sec.set_ylabel("显示 Z（m）")
    sec.grid(alpha=.18)
    sec.legend(loc="upper right",fontsize=8)
    fig.savefig(HERE/"同坐标定位与候选剖面.png",dpi=165,bbox_inches="tight")
    plt.close(fig)
    print(output["inputs_sha256"],"glass",barrel_metrics,"apparent",image_offset,"roads",roads)


if __name__=="__main__":
    main()
