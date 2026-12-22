"""Make a road-use and boundary register from the frozen campus geometry and R14 evidence."""
from collections import Counter
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from pyproj import Transformer
import shapely as shp
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import transform

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r14 import R09,R11,REPORTS,ROOT,digest,read,write

# Approximate previous display boundary. Use the actual visible road mesh for QA.
BASE_SCOPE = shp.union_all([box(163,274,485,434),box(141.6,322,163,390.8),
                       box(369,434,482,504.4),box(351,438,376,467),box(479,389,487.7,505)])
PARENT_INDEX = R09/"冻结空间索引.json"
OLDER_TRACKS = R11/"道路/道路端点复量.json"
WATER_OUTLINE = R11/"湖岸/岸线坐标.json"

SOURCES={
  "road_report":"https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774",
  "gym_design":"https://m.fx361.com/news/2021/1221/20027314.html",
  "west_shuttle":"https://zwc.sysu.edu.cn/article/469",
  "campus_access":"https://fgw.sysu.edu.cn/zhuhai/article/2667",
  "campus_map":"https://www.sysu.edu.cn/xxg/zdxq.htm",
  "city_position":"https://www.gz.gov.cn/hdjlpt/yjzj/api/attachments/view/c97c61e9b198202a0cd0bb40d5c9f21e#page=117",
  "north_gate":"https://mpacc.sysu.edu.cn/uploads/202509/11/1757570208897431.pdf#page=1",
  "paving_project":"https://news.sina.cn/gn/2020-09-03/detail-iivhuipp2296957.d.html",
}


def lines(geometry):
    if geometry.is_empty:
        return
    if geometry.geom_type=="LineString":
        yield geometry
    elif hasattr(geometry,"geoms"):
        for part in geometry.geoms:
            yield from lines(part)


def kind(item):
    key=item["id"]
    if key in ("way/1001934875","way/1001934876"):
        return "车辆接驳道", "沥青，院脚有浅色人行侧带", ("west_shuttle","gym_design")
    if key=="way/301016548":
        return "校内石铺混行路", "花岗岩；工程路幅沿用原版，现行通行权限待核", ("road_report",)
    if key in ("way/301016530","access_road"):
        return "两馆共用硬质场地", "浅色硬铺，部分侧连校园接驳道", ("gym_design",)
    if key=="way/1555357798":
        return "校内接线", "接回冻结支路，片外铺面待核", ()
    return "人行", "石铺、硬地或既有园路", ()


def finite_interfaces(coverage, shape_lines, north):
    spurs={
      "way/1001934875":("体育馆东侧接园北路","way/301016543",0),
      "way/1001934876":("体育馆西侧接园北路","way/301016543",-1),
      "way/1555357798":("体育馆东南支路接园东路","way/301016542",-1),
      "way/301016548":("松园路东向延伸接园东路","way/301016542",-1),
    }
    items=[]
    for key,(label,other,position) in spurs.items():
        link=shape_lines[key]
        tip=Point(link.coords[position])
        rendered=list(lines(link.intersection(coverage)))
        gap=min((tip.distance(obj)for obj in rendered),default=float(tip.distance(coverage)))
        new_port=next((r for r in north if r["approach_way"]==key),None)
        items.append({"name":label,"from":key,"to":other,"connection_xy_m":list(tip.coords[0]),
              "frozen_centerline_gap_m":round(tip.distance(shape_lines[other]),5),
              "distance_from_context_approx_boundary_m":round(gap,3),
              "geometry_status":"R14 实体短接通过回读" if new_port else "冻结路网接续参考",
              "reviewed_short_connection":new_port})
    return items


def draw(rows,snapshot,known_links,coverage,new_surfaces,zones,water):
    font=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    fig,ax=plt.subplots(figsize=(13.1,10.9),dpi=170)
    fig.patch.set_facecolor("#f7f7f2")
    ax.set_facecolor("#ecf0ed")
    palette={"车辆接驳道":"#322967","校内石铺混行路":"#923518","两馆共用硬质场地":"#805c09",
             "人行":"#216467","校内接线":"#795738"}
    for p in getattr(BASE_SCOPE,"geoms",[BASE_SCOPE]):
        x,y=p.exterior.xy
        ax.fill(x,y,fc="#f3f2e9",ec="#8b969a",ls="--",lw=.88,zorder=1)
    for p in shp.get_parts(new_surfaces):
        x,y=p.exterior.xy
        ax.fill(x,y,fc="#e6e8d6",ec="#626741",lw=.85,zorder=3)
    x,y=water.exterior.xy
    ax.fill(x,y,facecolor="#a0cacc",edgecolor="#558189",zorder=2)
    for row in snapshot["mass_outlines"]:
        p=shape(row["shape"])
        if not p.intersects(coverage):
            continue
        for q in getattr(p,"geoms",[p]):
            x,y=q.exterior.xy
            ax.fill(x,y,fc="#dad8cd",ec="#9c9e99",lw=.49,zorder=3)
    for row in zones:
        geometry=shape(row["geometry"])
        hard=row["properties"]
        asphalt=(hard.get("class")=="asphalt" or hard.get("r14_road_zone") in (102,103,104,105,111,114))
        for p in getattr(geometry,"geoms",[geometry]):
            if p.geom_type=="Polygon":
                x,y=p.exterior.xy
                ax.fill(x,y,fc="#998cdd" if asphalt else "#83bdad",
                        ec="none",alpha=.74,zorder=4)
    for row in rows:
        g=shape(row["geometry_local"])
        if row["coverage"]=="冻结接续参考":
            x,y=g.xy
            ax.plot(x,y,ls="--",lw=1.22,c="#575b65",zorder=5)
            continue
        if row["id"] in {"access_road","shansi_entry","songtao_south"}:
            continue
        c=palette[row["road_role"]]
        x,y=g.xy
        ax.plot(x,y,color=c,lw=1.7 if row["road_role"]!="人行" else 1.05,zorder=7)
    for link in known_links:
        x,y=link["connection_xy_m"]
        if x>545 or y<247:
            continue
        ax.scatter(x,y,s=29,color="#91361a",edgecolor="#fff5e1",zorder=8)
    for text,x,y,offset in [
      ("善思堂",216,368,(0,0)),("松园湖",268,359,(0,0)),("同舟轩",345,368,(0,0)),
      ("松涛园",406,332,(0,0)),("新体育馆",416,453,(0,0)),
      ("松园路",257,311,(-17,-13)),("园北路（接续）",466,506,(4,14)),
      ("西 T 口",360,452,(-26,-8)),("东球场过街口",480,395,(17,12)),
      ("两馆共享广场",416,380,(3,-6)),("西夹道",368,406,(-17,8)),("东夹道",478,465,(18,8)),
      ("湖东人行路径",315,348,(8,-7))
    ]:
        ax.annotate(text,(x,y),xytext=offset,textcoords="offset points",fontproperties=font,
                    fontsize=9,color="#1c3439",ha='center',va='center',zorder=10,
                    bbox=dict(boxstyle="round,pad=.21",facecolor="#f8f8f3",alpha=.88,edgecolor="none"))
    ax.text(.96,.905,"北",transform=ax.transAxes,ha="center",fontproperties=font,color="#273431",fontsize=10.4)
    ax.annotate("",(.96,.963),(.96,.931),xycoords=ax.transAxes,arrowprops=dict(arrowstyle="-|>",color="#263931"))
    ax.plot([146,196],[259,259],c="#344044",lw=2.2,zorder=11)
    ax.text(171,254,"50 米",ha="center",va="top",fontproperties=font,fontsize=8.3)
    ax.set_aspect("equal")
    ax.set_xlim(135,550)
    ax.set_ylim(246,538)
    ax.set_xlabel("V01 东向 X（米）",fontproperties=font,fontsize=8)
    ax.set_ylabel("V01 北向 Y（米）",fontproperties=font,fontsize=8)
    ax.grid(alpha=.18)
    for spine in ax.spines.values():
        spine.set_color("#c4c4bd")
    handles=[Line2D([],[],color=c,lw=2,label=k) for k,c in palette.items() if k!="校内接线"]
    handles.extend([Patch(facecolor="#998cdd",label="R14 重分沥青"),
                    Patch(facecolor="#83bdad",label="R14 重分人行带"),
                    Line2D([],[],ls="--",c="#575b65",label="冻结路网接续参考")])
    fig.legend(handles=handles,bbox_to_anchor=(.53,.062),loc="center",ncol=4,prop=font,frameon=False,labelcolor="#1b343a")
    fig.text(.095,.953,"松园湖样板道路分层与接续",fontproperties=font,fontsize=25,color="#152f37")
    fig.text(.096,.922,"同址影像与保存网格叠核  /  园北路、松园路与校园内部台阶前场",fontproperties=font,
             fontsize=11,color="#415859")
    fig.text(.096,.019,"紫线为样板内车行连接，虚线表示样板外的冻结道路。路面影像估宽与通行口径见登记表。",
             fontproperties=font,fontsize=8.4,color="#566164")
    fig.subplots_adjust(bottom=.125,top=.882,right=.96,left=.085)
    fig.savefig(ROOT/"预览/道路用途与接续.png",facecolor=fig.get_facecolor(),bbox_inches="tight")
    plt.close(fig)


def draw_apron_profiles(final_check):
    font=font_manager.FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
    before=read(ROOT/"道路/馆北交界保存复验.json")["wall_to_asphalt_sections"]
    after=final_check["gym_north_apron"]["wall_to_asphalt_sections"]
    old={r["x_m"]:r for r in before}
    final={r["x_m"]:r for r in after}
    choice=(381.,421.,439.)
    fig,axes=plt.subplots(3,1,figsize=(11.1,7.9),dpi=160,sharex=True,sharey=True)
    fig.patch.set_facecolor("#f7f7f2")
    for x,ax in zip(choice,axes,strict=True):
        coords=np.asarray([p["saved_xyz_m"] for p in final[x]["points"]])
        original=np.asarray([p["saved_xyz_m"] for p in old[x]["points"]])
        assert np.allclose(coords[:,:2],original[:,:2],atol=.00001)
        t=coords[:,1]-coords[0,1]
        h=(coords[:,2]-coords[0,2])*100.
        present=np.asarray([p["old_ground"] for p in old[x]["points"]],dtype=bool)
        ax.set_facecolor("#f3f2e9")
        ax.grid(alpha=.20)
        ax.plot(t,h,color="#2b746a",lw=2.6)
        ax.plot(t,np.where(present,h,np.nan),lw=1.13,ls="--",c="#555f70")
        if not np.all(present):
            segment=t[~present]
            ax.axvspan(segment.min(),segment.max(),facecolor="#c4dbd3",alpha=.58)
        ax.text(.018,.84,f"X {x:.0f} 米   /   原 {np.count_nonzero(~present)} 个空点",transform=ax.transAxes,
                fontproperties=font,fontsize=11,color="#324947")
        ax.axhline(0,color="#8c9d98",alpha=.4,lw=.8)
    axes[1].set_ylabel("相对墙脚高程差（厘米）",fontproperties=font)
    axes[-1].set_xlabel("从体育馆北墙脚向北到车道的距离（米）",fontproperties=font)
    fig.text(.115,.935,"馆北浅硬带接回原地表",fontproperties=font,fontsize=23,color="#163336")
    fig.text(.115,.895,"三条代表横断面  /  14 条保存实射中的选点",fontproperties=font,fontsize=11,color="#465b59")
    handles=[Line2D([],[],color="#2b746a",lw=2.6,label="R14 保存面"),
             Line2D([],[],color="#555f70",lw=1.13,ls="--",label="修补前已存在的承托"),
             Patch(facecolor="#c4dbd3",label="原缺面范围")]
    fig.legend(handles=handles,loc="center",bbox_to_anchor=(.52,.055),ncol=3,prop=font,frameon=False)
    fig.subplots_adjust(top=.85,bottom=.154,left=.117,right=.965,hspace=.13)
    fig.savefig(ROOT/"预览/馆北墙脚接合横断面.png",facecolor=fig.get_facecolor(),bbox_inches="tight")
    plt.close(fig)


def main():
    snapshot=read(PARENT_INDEX)
    old=read(OLDER_TRACKS)
    assembly=read(REPORTS/"装配记录.json")
    final_check=read(REPORTS/"样板保存件交叉验收.json")
    assert final_check["scene"]==assembly["scene_hash"]
    north=assembly["stages"]["north_road_edges"]["network_interfaces"]
    new_surfaces=read(ROOT/"道路/园北路接头原地形.geojson")["features"]
    ring_hard=read(ROOT/"道路/园北路中段硬地.geojson")["features"]
    ring_soft=read(ROOT/"道路/园北路中段原软缘.geojson")["features"]
    apron=assembly["stages"]["gym_north_apron"]["planting_exclusion"]["features"]
    extension=shp.union_all([shape(row["geometry"]) for row in [*new_surfaces,*ring_hard,*ring_soft,*apron]])
    coverage=shp.union_all([BASE_SCOPE,extension])
    water=Polygon(read(WATER_OUTLINE)["outline_xy"]).simplify(.07,preserve_topology=True)
    zones=read(ROOT/"道路/道路禁植边界.geojson")["features"]
    zones+=read(ROOT/"道路/道路收边硬地.geojson")["features"]
    zones+=ring_hard+apron
    estimates={
        "way/1001934875":{"straight_asphalt_range_m":[6.13,7.65],"quality":"正射影像估算，接头另加宽"},
        "way/1001934876":{"straight_asphalt_range_m":[7.74,8.70],"pedestrian_band_m":[1.14,1.35],
                         "quality":"正射影像估算，沥青含图上可见停车侧带"},
    }
    index={row["osm_id"]:shape(row["geometry_local"]) for row in snapshot["roads"]}
    rows=[]
    for row in old["inventory"]:
        category,material,source=kind(row)
        geom=shape(row["geometry"])
        osm=index.get(row["id"])
        if osm is not None:
            parts=list(lines(osm.intersection(coverage)))
            if parts:
                geom=max(parts,key=lambda g:g.length)
        rows.append({
            "id":row["id"],"name":row["name"],"coverage":"样板路线索引",
            "road_role":category,"material_use":material,"previous_display_width_m":row["width"],
            "photo_width":estimates.get(row["id"]),
            "access_observed":"保留冻结标签，现场交通权限需独立核实",
            "osm_tags":row["tags"],"geometry_local":mapping(geom),
            "evidence":[SOURCES[s]for s in source],"length_m":round(geom.length,3),
        })
    yid="way/301016543"
    north_fragment=LineString([north[0]["junction_xy_m"],north[1]["junction_xy_m"],
                               north[1]["new_through_outer_ends_xy_m"][0]])
    rows.append({"id":yid,"name":"园北路","coverage":"样板路线索引","road_role":"车辆接驳道",
                 "material_use":"北半连续沥青，馆侧保留原浅硬带","geometry_local":mapping(north_fragment),
                 "length_m":round(north_fragment.length,3),"evidence":[SOURCES["campus_map"],SOURCES["paving_project"]]})
    edges=index[yid].difference(north_fragment.buffer(.35))
    for key,name,source in ((yid,"园北路",edges),("way/301016542","园东路",index["way/301016542"])):
        for part in lines(source):
            rows.append({"id":key,"name":name,"coverage":"冻结接续参考","road_role":"校内接线",
                         "geometry_local":mapping(part)})
    for key in ("way/1001934875","way/1001934876","way/1555357798","way/301016548"):
        for part in lines(index[key].difference(coverage)):
            rows.append({"id":key,"name":None,"coverage":"冻结接续参考",
                         "road_role":"校内接线","geometry_local":mapping(part)})
    known=finite_interfaces(coverage,index,north)
    lonlat=Transformer.from_crs("EPSG:32649","EPSG:4326",always_xy=True)
    east,north=Transformer.from_crs("EPSG:4326","EPSG:32649",always_xy=True).transform(113.2925,23.0996)
    geo=[]
    for row in rows:
        geometry=transform(lambda x,y:lonlat.transform(np.asarray(x)+east,np.asarray(y)+north),shape(row["geometry_local"]))
        geo.append({"type":"Feature","properties":{k:v for k,v in row.items() if k!="geometry_local"},"geometry":mapping(geometry)})
    for row in zones:
        geometry=transform(lambda x,y:lonlat.transform(np.asarray(x)+east,np.asarray(y)+north),shape(row["geometry"]))
        geo.append({"type":"Feature","properties":{"coverage":"R14 改动硬地投影",**row["properties"]},
                    "geometry":mapping(geometry)})
    water_geo=transform(lambda x,y:lonlat.transform(np.asarray(x)+east,np.asarray(y)+north),water)
    geo.append({"type":"Feature","properties":{"coverage":"保存场景水缘参考","name":"松园湖"},
                "geometry":mapping(water_geo)})
    write(REPORTS/"道路用途与几何.geojson",{"type":"FeatureCollection","features":geo})
    write(REPORTS/"道路登记与外部接口.json",{
        "projection":"EPSG:32649","datum":"V01 EGM2008 scene display","original_utm_xy_m":[east,north],
        "frozen_index_sha256":digest(PARENT_INDEX),"original_route_readback_count":len(old["inventory"]),
        "final_scene_sha256":assembly["scene_hash"],"checked_scene_widths":final_check["cross_sections"],
        "north_corridor":{k:v for k,v in final_check["north_corridor"].items()
                          if k not in ("center_probes","asphalt_probes","actual_join_seams")},
        "present":dict(Counter(r["road_role"] for r in rows if r["coverage"]=="样板路线索引")),
        "routes":rows,"campus_boundary_nodes":known,"situating_sources":SOURCES,
        "municipal_interfaces":[{"name":"新港西路","position":"校南城市路，南门对外联络","evidence":SOURCES["campus_access"]},
                                {"name":"滨江东路","position":"校北珠江沿线，北门对外联络","evidence":SOURCES["north_gate"]},
                                {"name":"怡乐路","position":"校西外部道路，与西门周边联络","evidence":SOURCES["city_position"]}],
        "not_a_turn_restriction_dataset":True,
    })
    draw(rows,snapshot,known,coverage,extension,zones,water)
    draw_apron_profiles(final_check)


if __name__=="__main__":
    main()
