"""Draw original review figures from the model manifest and saved mesh observations.

Pillow and Shapely are used for figures only. No source photographs enter the public images.
"""
from pathlib import Path
import json
import math
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Polygon, LineString, Point

P=Path(__file__).resolve().parent
def read(file):
    return json.loads((P/file).read_text(encoding="utf-8"))

sheet=(250,249,246)
ink="#263443"
sub="#56636d"
blue="#0b7792"
violet="#715b89"
red="#a64f42"
tan="#ad711e"
teal="#397355"
gray="#c8d0d2"
font_path=Path("C:/Windows/Fonts/msyh.ttc")

def label(draw,x,y,text,px=20,fill=ink):
    draw.text((x,y),text,font=ImageFont.truetype(str(font_path),px),fill=fill)

def figure_geometry(model,design,campus):
    orig=design["transform"]["v01_origin_of_local_grid"]
    vec_u=design["transform"]["east_along_long_axis"]
    vec_v=design["transform"]["north_inward_axis"]
    origin=Point(orig)
    def uv(p):
        dx,dy=p[0]-orig[0],p[1]-orig[1]
        return (dx*vec_u[0]+dy*vec_u[1],dx*vec_v[0]+dy*vec_v[1])
    def xy(v):
        u,vv=v
        return [round(orig[0]+u*vec_u[0]+vv*vec_v[0],5),round(orig[1]+u*vec_u[1]+vv*vec_v[1],5)]
    freeze=Polygon([uv(row) for row in design["frozen_xy_world"]])
    office=Polygon(model["geometry_boundary"]["office_storey_polygon_local"])
    plinth=Polygon(model["geometry_boundary"]["occupied_base_polygon_local"])
    p2=Polygon([uv(v) for v in campus["nearby_buildings"][0]["shape"]["coordinates"][0]])
    north=next(r for r in campus["nearby_roads"] if r["name"]=="园南路")
    lane=[uv(r) for r in north["geometry_local"]["coordinates"]][:3]
    west_gate=[uv(r) for r in next(r for r in campus["nearby_roads"] if r["name"]=="园西路")["geometry_local"]["coordinates"]][-2:]
    distances=[]
    for u in (8.4,28.3,48.0,59.0):
        probe=LineString(((u,-15),(u,38)))
        r=probe.intersection(LineString(lane))
        f,o,b=(shape.intersection(probe).bounds for shape in (freeze,office,plinth))
        difference={
            "station_u_m":u,"north_office_extension_m":round(o[3]-f[3],3),
            "south_office_recession_m":round(o[1]-f[1],3),
            "north_plinth_extension_m":round(b[3]-f[3],3),
            "office_to_north_lane_center_y_m":round(r.y-o[3],3) if r.geom_type=="Point" else None,
            "plinth_to_north_lane_center_y_m":round(r.y-b[3],3) if r.geom_type=="Point" else None,
            "office_local_v_interval_m":[round(o[1],3),round(o[3],3)],
            "plinth_local_v_interval_m":[round(b[1],3),round(b[3],3)],
        }
        distances.append(difference)
    raw={"google_z21":{"west":[15.93,.76],"east":[70.28,-4.46]},
         "esri_z19":{"west":[1.01,21.77],"east":[53.13,13.71]}}
    for dataset in raw.values():
        dataset["east_minus_west"]=[round(b-a,2) for a,b in zip(dataset["west"],dataset["east"])]
    upper_scale={"plan_2024_A13_px_area":428*487,"plan_2024_A11_px_area":686*535,
                 "rent_area_ratio_m_per_px":[.02224,.02228],
                 "a13_north_edge_pixel_anchors":[[118,152],[2951,164]],
                 "a13_south_wall_edge_pixel_anchors":[[859,1315],[2945,1322]]}
    stats={"stage":"候选显示工程几何","blend_geometry_revision":model["display_revision"],
           "axis_origin_world":list(origin.coords)[0],
           "source_ids":["A-2024-LEASE","A-GOOGLE","A-ESRI","A-CAMPUS-2024","A-MAP"],
           "frozen_outline_area_m2":round(freeze.area,4),"podium_outline_area_m2":round(plinth.area,4),
           "office_outline_area_m2":round(office.area,4),
           "office_outside_frozen_m2":round(office.difference(freeze).area,4),
           "frozen_outside_office_m2":round(freeze.difference(office).area,4),
           "floor_plan_rental_scale_anchors":upper_scale,
           "east_mid_axis_is_utm_not_facade_normal":True,
           "nearest_EPSG_ground_polygon_distance_to_neighbor_frozen_113_m":
               round(plinth.distance(p2),4),
           "plan_sections":distances,"georeferenced_roof_observation_before_parallax_compensation_local_m":raw,
           "chosen_ring_centers_local":{k:design["roofs"][k+"_ring"]["center_local"] for k in ("east","west")},
           "low_anchors_world":{"west_stair_path_from_west_gate":xy((-10.86,13.06)),
                                  "east_hall":xy((65.60,13.06)),"metro_exit":xy((13.88,-1.25)),
                                  "west_car_entrance":xy((.10,5.93))},
           "scope":"房源平面没有工程比例标版，按标注面积校尺；塔顶在两套坐标中的位移只作视差约束。北墙定位依赖低处固定边界与园南路，在现场复核前作为显示候选。"}
    (P/"同坐标差异量测.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

    im=Image.new("RGB",(1520,900),sheet)
    d=ImageDraw.Draw(im)
    label(d,52,31,"中大科技园 A 座  |  轮廓与屋顶同坐标核验",37)
    label(d,54,87,"V01  EPSG:32649  ·  建筑局部坐标以世界西南锚点换算  ·  米",20,sub)
    gap=14.1
    def loc(uv):
        return 309+uv[0]*gap,584-uv[1]*gap
    def line(points,color,w=3):
        d.line([loc(q) for q in points],fill=color,width=w,joint="curve")
    d.rectangle((51,127,1470,632),outline=gray,width=2)
    for h in (0,10,20,30):
        line([(-18,h),(79,h)],"#e1e5e4",1)
    d.polygon([loc(i) for i in office.exterior.coords],fill="#e2edf0")
    d.polygon([loc(i) for i in p2.exterior.coords if i[0]>-60]+[loc((-18,20)),loc((-18,0))],fill="#ebe9e5")
    line(plinth.exterior.coords,tan,3)
    line(freeze.exterior.coords,red,3)
    line(office.exterior.coords,blue,4)
    line(lane,"#637c70",3)
    line(west_gate,"#637c70",3)
    for row in distances:
        u=row["station_u_m"]
        x,y0=loc((u,16.44));_,y1=loc((u,26.7))
        d.line((x,y0,x,y1),fill=violet,width=2)
        label(d,x-35,y0-42,"+"+format(row["north_office_extension_m"],".2f"),16,violet)
    for key,col in (("west","#567085"),("east","#567085")):
        item=design["roofs"][key+"_ring"]
        x,y=loc(item["center_local"])
        r=item["radius_m"]*gap
        d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=3)
        d.ellipse((x-4,y-4,x+4,y+4),fill=col)
    for u,v,n in ((-10.86,13.06,"园西路步行"),(.1,13.06,"西大堂"),(65.6,13.06,"东大堂"),(13.88,-1.25,"B 口")):
        x,y=loc((u,v))
        d.ellipse((x-6,y-6,x+6,y+6),fill=teal)
        label(d,x-30,y+9,n,17,teal)
    label(d,250,553,"二期端",17,sub)
    label(d,484,148,"园南路中心线",18,teal)
    label(d,1176,545,"新港西路侧",19,sub)
    x,y=loc((68.5,27.7))
    d.line((x,y,x+4,y-43),fill=ink,width=3)
    d.polygon([(x+4,y-50),(x-2,y-37),(x+9,y-37)],fill=ink)
    label(d,x+19,y-45,"北",19)
    label(d,54,657,f"冻结 {freeze.area:,.1f} m²  /  首层投影 {plinth.area:,.1f} m²  /  办公层投影 {office.area:,.1f} m²",22)
    label(d,54,699,"冻结边线",19,red);label(d,174,699,"首层裙房",19,tan);label(d,294,699,"办公层墙线",19,blue)
    label(d,438,699,"同轴剖面的北端差值",19,violet)
    label(d,54,741,"房源图尺由 11F 北 181.74 m² 与 13F 南 105.33 m² 互校。南窗带和 B 口控制街侧。",20)
    label(d,54,780,"两套影像的屋冠坐标各有视差。东西冠间向东分量为 52.12 / 54.35 m，南退分量约 8.06 / 5.22 m。",20)
    label(d,54,820,"此图仅含本次绘制的轮廓和数据。原件位置与校尺记录见 evidence.json 和同坐标差异量测。",17,sub)
    im.save(P/"同坐标_轮廓校核.png")

def plot_site(data):
    im=Image.new("RGB",(1450,900),sheet)
    d=ImageDraw.Draw(im)
    label(d,55,28,"保存版地形支承剖测",37)
    label(d,56,83,"西门、东入口、园南路和临街裙脚  ·  EGM2008 项目显示高程",21,sub)
    heads={"west_ramp":"西大堂走廊与坡道","east_steps":"东大堂台阶",
           "north_lane":"北墙到园南路","south_apron":"临街前场到裙脚"}
    for i,(name,table) in enumerate(data["representative_site_sections"].items()):
        x=56+(i%2)*700
        y=143+(i//2)*330
        d.rectangle((x,y,x+657,y+289),outline=gray,width=2)
        label(d,x+21,y+16,heads[name],24)
        start=table[0]["local_xy"]
        far=table[-1]["local_xy"]
        length=math.dist(start,far)
        def p(distance,height):
            return (x+89+541*distance/length,y+237-(height-13.25)*193)
        for height in (13.40,13.60,13.80,14.00):
            a,b=p(0,height),p(length,height)
            d.line((a,b),fill="#dfdfd9",width=1)
            label(d,x+22,a[1]-8,f"{height:.2f}",15,sub)
        for prop,color in (("frozen_surface_m",red),("geometric_surface_m",blue)):
            pts=[(math.dist(row["local_xy"],start),row[prop]) for row in table]
            for first,second in zip(pts,pts[1:]):
                if first[1] is not None and second[1] is not None:
                    d.line((p(*first),p(*second)),fill=color,width=3)
            for l,h in pts:
                if h is not None:
                    xx,yy=p(l,h)
                    d.ellipse((xx-2,yy-2,xx+2,yy+2),fill=color)
        label(d,x+89,y+251,"0 m",15,sub)
        label(d,x+578,y+251,f"{length:.2f} m",15,sub)
    label(d,57,805,"冻结地形",18,red);label(d,181,805,"保存网格",18,blue)
    g=data["site_grade_difference"]
    label(d,57,840,f"外侧三角带共同覆盖 {g['patch_area_m2']:.1f} m² · 挖 {g['cut_m3_centroid_sample']:.2f} m³ · 填 {g['fill_m3_centroid_sample']:.2f} m³ · 最大局部切差 {g['max_cut_m']:.3f} m",20)
    im.save(P/"场地支承剖测.png")

if __name__=="__main__":
    figure_geometry(read("model.json"),read("预审骨架.json"),read("campus_input.json"))
    plot_site(read("实体专项回读.json"))

