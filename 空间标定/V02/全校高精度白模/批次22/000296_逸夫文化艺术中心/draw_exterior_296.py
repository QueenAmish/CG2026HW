"""V01 comparison of the raw CAD trace, frozen OSM and saved R03 display geometry."""

import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))


def document(file,data):
    (ROOT/file).write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


frozen=read("campus_input.json")
source=read("同坐标概念.json")
plan=read("构造定位与路径.json")
frame=source["local_building_frame"]
a,b,o=frame["u_unit"],frame["v_unit"],frame["origin_xy_m"]


def world(p):
    return tuple(o[j]+a[j]*p[0]+b[j]*p[1] for j in range(2))


def building(p):
    return tuple(sum((p[j]-o[j])*axis[j] for j in range(2)) for axis in (a,b))


def cad_local(point):
    px,py=point
    e=(458.8,170.8); w=(86.6,94.3)
    length=math.dist(e,w); x=(e[0]-w[0])/length; y=(e[1]-w[1])/length
    dx,dy=px-e[0],py-e[1]
    return (54.22+(x*dx+y*dy)/7.02,40.27+(y*dx-x*dy)/7.02)


# Extracted node positions on the two CAD lines. The dashed line has an unknown projection/edge definition.
cad_vector=[(557.52,300.38),(557.52,307.8),(559.32,314.78),(563.15,321.07),(568.32,326.25),(572.82,328.95),
            (576.43,330.53),(585.65,332.1),(595.32,331.88),(604.77,330.53),(613.32,327.6),(625.25,321.07),
            (630.88,316.58),(636.72,310.27),(642.8,302.4),(646.85,294.3),(650.22,284.63),(650.67,276.3),
            (649.77,270.0),(648.42,264.15),(646.85,260.55),(644.82,257.18),(637.4,252.0),(631.33,249.3),
            (625.02,247.28),(619.17,247.28),(612.42,247.50),(606.35,248.85),(596.67,252.23),(589.70,255.83),
            (581.37,261.23),(575.30,266.63),(566.75,276.97)]
cad_dashed=[(548.07,317.48),(560.67,334.35),(580.47,343.8),(591.95,344.02),(613.77,339.75),(630.65,331.65),
            (641.45,321.3),(648.65,312.53),(656.52,295.65),(660.12,285.08),(658.77,270.22),(654.28,260.1),(647.97,250.88),(637.4,240.08)]
cad_wall=[world(cad_local(x)) for x in cad_vector]
cad_edge=[world(cad_local(x)) for x in cad_dashed]
frozen_rings=frozen["frozen_plan"]["coordinates"]


def lines_cross(a,b,c,d):
    x,y=a; u,v=c
    ax,ay=b[0]-x,b[1]-y; bx,by=d[0]-u,d[1]-v
    t=((u-x)*by-(v-y)*bx)/(ax*by-ay*bx)
    return (x+t*ax,y+t*ay)


south_west=lines_cross((50.8,266.2),(36.0,337.3),(56.7,369.7),(152.8,389.5))
site_data=source["site"]
controls=[
    ("A","北翼西端外墙转角",(86.6,94.3),(.10,40.27),"初配锚／冻结"),
    ("B","北翼东角",(458.8,170.8),(54.25,40.27),"初配锚／冻结"),
    ("C","南翼西、南直墙交点",south_west,(0.,0.),"独立复核／冻结；校图直段外推"),
    ("D","南翼东、南直墙交点",(406.10,428.80),(54.15,0.),"独立复核／冻结"),
    ("E","东凸体南端外墙转折",(525.60,383.60),(67.42,8.45),"独立复核／冻结"),
    ("F","东大梯梯脚中点",((623+637.4)/2,(192.15+240.08)/2),site_data["stair_foot_uv_m"],"R02沿用控制；同源，不计入拟合"),
    ("G","引桥北缘与北翼接点",(449.3,219.8),site_data["approach_landing_uv_m"][0],"R02沿用控制；同源，不计入拟合"),
]
cad_complex=[complex(*cad_local(row[2])) for row in controls[:4]]
osm_complex=[complex(*row[3]) for row in controls[:4]]
centre=lambda values:sum(values)/len(values)
cm,om=centre(cad_complex),centre(osm_complex)
factor=sum((c-cm).conjugate()*(osm-om) for c,osm in zip(cad_complex,osm_complex))/sum(abs(c-cm)**2 for c in cad_complex)
translation=om-factor*cm


def improved(uv):
    q=complex(*uv)*factor+translation
    return (q.real,q.imag)


control_rows=[]
for key,name,pixel,anchor,basis in controls:
    pos=cad_local(pixel)
    residual=math.dist(pos,anchor)
    all_resid=math.dist(improved(pos),anchor) if key not in {"F","G"} else None
    control_rows.append({"id":key,"name":name,"cad_pixel":pixel,"cad_v01_xy_m":world(pos),"target_v01_xy_m":world(anchor),
                         "two_anchor_residual_m":residual,"four_anchor_residual_m":all_resid,"role":basis})
raw_centre=(77.949626,27.805841)
target_centre=(70.383824,22.917554)
shape_old=[(67.44,16.09),(69.70,16.23),(72.96,17.66),(76.00,20.80),(77.14,23.48),
           (77.08,26.74),(75.01,28.82),(72.55,29.80),(68.88,29.04),(66.58,27.10)]


def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(p,(a[0]+dx*t,a[1]+dy*t))


arc_deltas=[min(segment_distance(building(p),x,y) for x,y in zip(shape_old,shape_old[1:])) for p in plan["round_hall"]["wall_arc_xy"]]
arc_rms=math.sqrt(sum(v*v for v in arc_deltas)/len(arc_deltas))
centre_delta_before=math.dist(raw_centre,target_centre)
centre_delta_after=math.dist(improved(raw_centre),target_centre)
revision=[]
for key,data in plan["hip_eaves"].items():
    for direction in sorted({probe["id"].split("-")[0] for probe in data["probes"]}):
        axis,sign={"east":(0,1),"west":(0,-1),"north":(1,1),"south":(1,-1)}[direction]
        index=axis+2 if sign>0 else axis
        old=abs(data["old_eaves_uv_m"][index]-data["bearing_uv_m"][index])
        new=next(p["normal_to_wall_m"] for p in data["probes"] if p["id"].startswith(direction))
        revision.append({"hip":key,"direction":direction,"previous_projection_m":round(old,3),"r03_projection_m":round(new,3)})


def box(bounds):
    u,v,x,y=bounds
    return [world(r) for r in [(u,v),(x,v),(x,y),(u,y),(u,v)]]


document("外部修订量测.json",{
    "period":"2014／2023 东入口与 2024 南西航拍约束；部件尺寸为显示试值",
    "coordinates":frozen["coordinates"],"source_ref":{"campus_plan":"S-MAP24, p1, crop 270 dpi origin (5200,1800)",
        "cad_north_wall_anchor_px":[[86.6,94.3],[458.8,170.8]],"cad_test_px_per_m":7.02,
        "entry_silhouette":["S-ENTRY23 画面左圆厅、中央08右翼檐底和右牌墙挑檐","S-ENTRY14 入口斜角，近端窗格/檐下线交点"],
        "air_silhouette":"S-AIR24 03:36–03:38，西塔和南长檐的拐角及转带"},
    "raw_CAD_solid_arc_world_xy_m":cad_wall,"raw_CAD_outer_dash_world_xy_m":cad_edge,
    "cad_ellipse_centre_uv":[77.949626,27.805841],"cad_ellipse_axis_m":[7.338286,5.257151],"cad_ellipse_rotation_deg":48.55733,
    "r03_ellipse_centre_uv":[70.383824,22.917554],"r03_ellipse_axis_m":plan["round_hall"]["axes_m"],
    "cad_vs_r03_offset_uv_m":[7.565802,4.888287],
    "registration_controls":control_rows,
    "four_corner_fit":{"scale":abs(factor),"rotation_deg":math.degrees(math.atan2(factor.imag,factor.real)),
        "rms_controls_m":math.sqrt(sum(row["four_anchor_residual_m"]**2 for row in control_rows[:4])/4),
        "cad_round_centre_residual_two_anchor_m":centre_delta_before,"cad_round_centre_residual_four_anchor_m":centre_delta_after},
    "smooth_arc_versus_r02_GIS_polyline":{"maximum_distance_m":max(arc_deltas),"rms_m":arc_rms,"stations":len(arc_deltas)},
    "registration_note":"课堂主楼北墙双锚的CAD初配在圆厅处分歧。保留冻结圆厅场位和R02低圆厅门及东侧梯桥，校图用于确定圆弧曲率和二道轮廓关系。断线的具体构造定义待校方核实。照片裁影只作比例比对。",
    "ridge_unmoved_display":{key:data["ridge_xyz"] for key,data in plan["hip_eaves"].items()},
    "projections":revision,"round_projection_from_wall_m":plan["round_hall"]["round_eave_projection_from_wall_m"],
    "round_horizontal_segments":plan["round_hall"]["arc_mesh_segments"],
    "from_photographs":[
        {"section":"门前东向牌墙长楣","relative_opening":"约为单窗开间的接近一扇至略大","r03_projection_m":1.33},
        {"section":"南翼外长檐","relative_opening":"约一扇普通窗或约2/3较宽拱窗","r03_projection_m":1.45},
        {"section":"西中梯上亭转角","relative_opening":"约中央宽梯窗的1/2，四角完整连续","r03_projection_m":1.105},
        {"section":"圆厅弧檐","relative_opening":"约半间弧窗宽，明分多道灰白垂带","r03_projection_m":.877}],
})

bg="#f0ede4"; paper="#fefdf8"; text="#233836"; dim="#536862"; cl_og="#2d4d77"; cl_cad="#a87542"; cl_new="#237d72"; cl_roof="#624e80"
font="C:/Windows/Fonts/msyh.ttc"
bold="C:/Windows/Fonts/msyhbd.ttc"
page=Image.new("RGB",(1740,1450),bg)
d=ImageDraw.Draw(page)


def label(x,y,s,size=19,color=text,weight=False):
    d.text((x,y),s,font=ImageFont.truetype(bold if weight else font,size),fill=color)


def dashed(pts,project,c,width=2):
    for a,b in zip(pts,pts[1:]):
        x,y=project(a); xx,yy=project(b)
        distance=math.hypot(xx-x,yy-y)
        n=max(1,math.ceil(distance/10))
        for i in range(n):
            p=i/n; q=min(p+.67/n,1)
            d.line((x+(xx-x)*p,y+(yy-y)*p,x+(xx-x)*q,y+(yy-y)*q),fill=c,width=width)


def draw(pts,project,c,width=2):
    d.line([project(p) for p in pts],fill=c,width=width)


label(51,29,"494 逸夫文化艺术中心 · 弧厅和挑檐 R03",38,weight=True)
label(54,84,"V01 米制平面与构造剖面 · 2014/2023 入口、2024 航拍及校方工程图对读",18,dim)
d.rounded_rectangle((49,133,1110,799),17,fill=paper)
d.rounded_rectangle((1130,133,1695,799),17,fill=paper)
d.rounded_rectangle((49,821,1695,1070),17,fill=paper)
d.rounded_rectangle((49,1092,1695,1410),17,fill=paper)
label(72,158,"统一坐标下的外轮廓和坡屋面",25,weight=True)
label(72,196,"屋脊及坡面主体沿用 R02。紫色为追加外挑带外缘，绿色为连续圆厅墙线。",16,dim)


def site(p):
    return 124+(p[0]+190)*9.45, 762-(p[1]+168)*9.45


for ring in frozen_rings:
    dashed(ring,site,cl_og,3)
for key,h in plan["hip_eaves"].items():
    draw(box(h["r03_eaves_uv_m"]),site,cl_roof,2)
    dashed(box(h["old_eaves_uv_m"]),site,"#aaa4a6",2)
    draw(h["ridge_xyz"],site,"#62514d",3)
    pos=h["bearing_uv_m"]
    q=site(world(((pos[0]+pos[2])*.5,(pos[1]+pos[3])*.5)))
    labels={"NorthLongHip":"北翼东回檐", "SouthLongHip":"南翼长檐", "East08Hip":"东08挑檐", "WestRaisedStairPavilion":"西梯塔四角"}
    label(q[0]-25,q[1]-22,labels[key],16,dim,True)
draw(plan["round_hall"]["wall_arc_xy"],site,cl_new,4)
draw(plan["round_hall"]["roof_arc_xy"],site,cl_roof,3)
stair=source["site"]["stair_outline_v01_xy_m"]
bridge=source["site"]["approach_landing_v01_xy_m"]
for ring in (stair,bridge):
    draw(ring+[ring[0]],site,"#666b62",2)
for j in range(1,20):
    f=j/20
    left=tuple(stair[0][k]+f*(stair[1][k]-stair[0][k]) for k in (0,1))
    right=tuple(stair[3][k]+f*(stair[2][k]-stair[3][k]) for k in (0,1))
    draw([left,right],site,"#929691",1)
for c in control_rows:
    pos=site(c["cad_v01_xy_m"]); dst=site(c["target_v01_xy_m"])
    d.line((*pos,*dst),fill=cl_cad,width=2)
    d.ellipse((dst[0]-4,dst[1]-4,dst[0]+4,dst[1]+4),fill=cl_og)
    label(dst[0]-17,dst[1]+4,c["id"],16,cl_og,True)
label(93,236,"北",20,cl_og,True)
d.line((105,301,105,262),fill=cl_og,width=3);d.polygon([(105,255),(100,266),(110,266)],fill=cl_og)
draw([(-182,-163),(-172,-163)],site,cl_og,3)
label(195,724,"10 m",15,cl_og)
label(72,758,"坐标 EPSG:32649 ，X东、Y北，1 m 为 1 Blender Unit。",15,dim)

label(1154,158,"东端放大 · 校图配准差与弧线",24,weight=True)
label(1154,196,"北墙双锚得试配，CAD 实线叠图保留原差。",15,dim)


def close(p):
    u,v=building(p)
    return 1170+(u-62.3)*16.7, 731-(v-12.4)*16.7


for pts,c,w,is_dash in [(cad_wall,cl_cad,3,False),(cad_edge,cl_cad,2,True),
    ([world(p) for p in [(67.44,16.09),(69.70,16.23),(72.96,17.66),(76.,20.80),(77.14,23.48),(77.08,26.74),(75.01,28.82),(72.55,29.80),(68.88,29.04),(66.58,27.10)]],cl_og,2,True),
    (plan["round_hall"]["wall_arc_xy"],cl_new,3,False),(plan["round_hall"]["roof_arc_xy"],cl_roof,3,False),(stair+[stair[0]],"#666b62",2,False)]:
    (dashed if is_dash else draw)(pts,close,c,w)
door=close(world(plan["round_hall"]["door_r02_unchanged_station"]))
d.ellipse((door[0]-5,door[1]-5,door[0]+5,door[1]+5),fill=cl_og)
ca=close(world((77.949626,27.805841))); cb=close(world((70.383824,22.917554)))
for x,y in (ca,cb):
    d.line([(x-5,y),(x+5,y)],fill=dim,width=1);d.line([(x,y-5),(x,y+5)],fill=dim,width=1)
dashed([world((77.949626,27.805841)),world((70.383824,22.917554))],close,dim)
label(1160,695,"青 实体弧墙     紫 弧檐     蓝 冻结折线",14,dim)
label(1160,722,"棕 CAD实／断线     ● R02 原门位",14,dim)
label(1160,751,f"中心差 {centre_delta_before:.2f} m，四角复配后 {centre_delta_after:.2f} m。",16,dim,True)

label(72,838,"同栋照片局部比对和最终挑出量",23,weight=True)
notes=[("东主翼 1.33 m", "2014/2023 入口右牌墙；檐底折角约跨单窗宽。"),
       ("南主翼 1.45 m", "2024 航拍长檐；约一扇普通窗或约 2/3 拱窗。"),
       ("西梯塔 1.07–1.11 m", "航拍见西、南、北回角，约中央宽梯窗一半。"),
       ("圆厅 0.88 m", "2023 左半弧窗；挑出约半间，檐底层层收束。")]
for i,(k,v) in enumerate(notes):
    x=74+810*(i%2); y=888+67*(i//2)
    label(x,y,k,20,cl_roof,True); label(x+208,y+3,v,15,dim)
label(74,1039,"照片未标定，裁影用窗格、拐角与檐底读比例；按学校原图和 R02 架构约束定尺。",15,dim)
label(73,1112,"配准控制与数据偏差",23,weight=True)
for j,c in enumerate(control_rows):
    x=75+813*(j%2); y=1162+50*(j//2)
    verify=c["four_anchor_residual_m"]
    description=f"初配 {c['two_anchor_residual_m']:.2f} m，四角复配 {verify:.2f} m" if verify is not None else f"保留 R02，回对 {c['two_anchor_residual_m']:.2f} m（同源）"
    label(x,y,c["id"]+"  "+c["name"],17,cl_og,True);label(x+269,y,description,16,dim)
label(74,1378,f"弧墙相对 R02 折线最高偏 {max(arc_deltas):.2f} m、RMS {arc_rms:.2f} m。校图成图年代与原测绘时间分开登记。",15,dim)
page.save(ROOT/"圆厅与檐口同坐标叠图.png")
