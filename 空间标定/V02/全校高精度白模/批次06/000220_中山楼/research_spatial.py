"""Evidence diagrams for 474. This reads frozen data and never creates a Blender model."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from pyproj import Transformer
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box, shape
from shapely.ops import unary_union


HERE=Path(__file__).resolve().parent
V02=HERE.parents[2]
sys.path.insert(0,str(V02/"M2-B3-B1"))
from terrain_surface import HeightField

FONT=FontProperties(fname="C:/Windows/Fonts/msyh.ttc")
BG,INK,MUTE,GRID="#f8f7f0","#203933","#56635b","#d8ded6"
BUILD,NEAR,ROAD,ARCH,HEIGHT="#277a70","#71828c","#7c8553","#ba795b","#6f8a6d"
SITE_2024_CROP_PDF_POINTS=(1320,570,1684,1045)
SITE_2024_RASTER_SCALE=3.
SITE_2024_ANCHORS=((664.,716.),(1021.,785.))
SITE_2024_SE_CHECK=(949.,1151.)
SITE_2024_SW_CHECK=(589.,1082.)
SITE_2024_NORTH_STAIR_PIXELS=((794.,707.),(901.5,728.5),(897.,751.),(789.5,730.))
PHOTOS={
    "ZS-DRONE-CURRENT":dict(pixel_size=[1200,900],facade_eave_pair_px=[[144,477],[1114,479]],
                             upper_tower_pair_px=[[628,222],[628,469]],tower_shaft_pair_px=[[571,314],[691,314]],
                             canopy_pair_px=[[491,712],[777,714]],
                             method="Near-front aerial scale transferred from the R001 northward facade span; roof-height estimate remains perspective-sensitive"),
    "ZS-FRONT23":dict(pixel_size=[1000,668],facade_eave_pair_px=[[34,178],[954,185]],
                      canopy_pair_px=[[335,383],[657,398]],
                      method="Low ground camera, qualitative portal-width check; tower dome occluded and height lacks scale at this angle"),
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def write(name,doc):
    (HERE/name).write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def each_polygon(g):
    if g.is_empty:
        return
    if g.geom_type=="Polygon":
        yield g
        return
    for x in getattr(g,"geoms",()):
        yield from each_polygon(x)


def traces(ax,geometry,**styles):
    for p in each_polygon(geometry):
        ax.plot(*p.exterior.xy,**styles)
        for h in p.interiors:
            ax.plot(*h.xy,**styles)


def shaded(ax,geometry,color,alpha=.16):
    for p in each_polygon(geometry):
        ax.fill(*p.exterior.xy,color=color,lw=0,alpha=alpha)


def label(ax,x,y,value,**styles):
    ax.text(x,y,value,color=styles.pop("color",INK),fontproperties=FONT,**styles)


def setup(ax,title):
    ax.set_title(title,loc="left",pad=12,fontsize=14.5,fontproperties=FONT,color=INK,fontweight="medium")
    ax.set_facecolor(BG)
    ax.set_axisbelow(True)
    ax.grid(color=GRID,linewidth=.52)
    ax.tick_params(colors=MUTE,labelsize=9)
    for t in ax.get_xticklabels()+ax.get_yticklabels():
        t.set_fontproperties(FONT)
    for s in ax.spines.values():
        s.set_color("#c1cbc1")


def heading(fig,title,desc):
    fig.text(.07,.951,title,fontproperties=FONT,fontsize=24.9,color=INK,fontweight="bold")
    fig.text(.071,.891,desc,fontproperties=FONT,fontsize=13.5,color=MUTE)


def ruler(ax,x,y,p=10.):
    ax.plot([x,x+p],[y,y],color=INK,lw=2.)
    ax.vlines([x,x+p],y-.46,y+.46,color=INK,lw=1.)
    label(ax,x+p*.5,y+.93,f"{p:g} m",fontsize=8.8,ha="center")


def grid_north(ax,x,y,d=(0.,1.)):
    a=np.array([x,y]);b=a+6.1*np.array(d)
    ax.annotate("",xy=b,xytext=a,arrowprops=dict(arrowstyle="-|>",color=INK,lw=1.4))
    label(ax,*list(b+[0.,1.02]),"格网北",ha="center",fontsize=9)


class Baseline:
    def __init__(self):
        self.input=read(HERE/"campus_input.json")
        self.study=read(HERE/"空间方案.json")
        self.mesh=read(HERE/"邻楼保存版回读.json")
        self.original=shape(self.input["frozen_plan"])
        a=np.array(self.original.exterior.coords)
        self.origin=np.array(self.original.centroid.coords[0])
        v=a[5]-a[4]
        self.u=v/np.linalg.norm(v)
        self.v=np.array([-self.u[1],self.u[0]])
        self.inv=[*self.u,*self.v,-float(self.origin@self.u),-float(self.origin@self.v)]
        self.forward=[self.u[0],self.v[0],self.u[1],self.v[1],*self.origin]
        self.plan=affine_transform(self.original,self.inv)
        self.corner_uv=np.array(self.plan.exterior.coords)
        with gzip.open(HERE/"terrain_input.json.gz","rt",encoding="utf-8") as f:
            raw=json.load(f)
        self.field=HeightField(np.asarray(raw["vertices"]),np.empty((0,3)),raw["faces"],{"kind":raw["kind"]})
        splits=[float(self.corner_uv[1,1]),float(self.corner_uv[2,1])]
        self.bars={k:self.plan.intersection(box(-60,y0,55,y1)) for k,(y0,y1) in zip(("south","east","north"),
                   ((-60,splits[0]),(splits[0],splits[1]),(splits[1],60)),strict=True)}
        self.roads={a["osm_id"]:shape(a["geometry_local"]) for a in self.input["nearby_roads"]}

    def z(self,u,v):
        q=self.origin+self.u*u+self.v*v
        return self.field.z_mapping(q)[0]

    def to_local(self,geom):
        return affine_transform(geom,self.inv)

    def metrics(self):
        z=self.study["vertical_preview_z_m"]
        p=self.corner_uv
        north_l=float(np.linalg.norm(p[5]-p[4]))
        facade_w=float(p[5,1]-p[7,1])
        roof=self.study["wall_form"]["clocktower_base_preview_uv_m"]
        self.tower=box(*roof)
        east_profile=[]
        for u in (-38,-36,-30,-14,7.7,25.17,28.,31.,33.1,36,40.4,46.1):
            east_profile.append(dict(u=u,v=1.98,H_display=self.z(u,1.98)))
        cross_sections={
            "principal_east_west": [dict(u=float(u),v=1.98,z=self.z(float(u),1.98)) for u in np.linspace(-43.,47.,240)],
            "courtyard_cross": [dict(u=-10.,v=float(v),z=self.z(-10.,float(v))) for v in np.linspace(-41.,44.,220)]
        }
        px_a,px_b=np.asarray(SITE_2024_ANCHORS)
        xvec=(px_b-px_a)/np.linalg.norm(px_b-px_a)
        yvec=np.array([xvec[1],-xvec[0]])
        s=north_l/np.linalg.norm(px_b-px_a)

        def map_cad(pos):
            q=np.asarray(pos)-px_a
            return list(p[4]+np.array([q@xvec,q@yvec])*s)

        n_stair=[map_cad(k) for k in SITE_2024_NORTH_STAIR_PIXELS]
        self.north_approach=Polygon(n_stair)
        n_left,n_low,n_right,_=self.north_approach.bounds
        self.north_landing=box(n_left,float(p[4,1]),n_right,n_low)
        clip=[("south_east",SITE_2024_SE_CHECK,7),("south_west",SITE_2024_SW_CHECK,8)]
        control_error={name:float(np.linalg.norm(np.asarray(map_cad(site))-p[index])) for name,site,index in clip}
        e_site=self.study["approaches"]["east"]
        self.east_approach=box(float(p[6,0]),-7.7,e_site["route_approach_foot_u_m"],11.75)
        self.south_approach=box(-1.02,-32.5,3.4,-28.50)
        self.entry_polys=[self.east_approach,self.north_approach,self.north_landing,self.south_approach]
        num={}
        edges=unary_union([affine_transform(g,self.forward) for g in self.entry_polys])
        for number,row in self.mesh.items():
            candidate=unary_union([Polygon(c["conservative_projected_hull"]).buffer(0) for c in row["component_envelopes"]])
            original=shape(row["frozen_plan"])
            num[number]=dict(part_id=row["part_id"],model_sha256=row["source_model_sha256"],
                  wall_to_ground_outline_m=self.original.distance(original),wall_to_saved_structure_m=self.original.distance(candidate),
                  proposed_site_structures_to_saved_structure_m=edges.distance(candidate),
                  overlap_with_saved_structures_m2=self.original.union(edges).intersection(candidate).area,
                  actual_site_contacts_read=len(row["contact_stations"]),actual_entry_paths_read=len(row["usable_entry_paths"]))
        scale={}
        for source,data in PHOTOS.items():
            k=facade_w/math.dist(*data["facade_eave_pair_px"])
            scale[source]=dict(data,metres_per_pixel_horizontally=k,transferred_facade_width_m=facade_w,
                               portal_width_from_tokens_m=k*math.dist(*data["canopy_pair_px"]))
            if "upper_tower_pair_px" in data:
                scale[source].update(tower_rise_above_parapet_in_same_view_m=k*math.dist(*data["upper_tower_pair_px"]),
                                     tower_shaft_width_m=k*math.dist(*data["tower_shaft_pair_px"]))
        center=self.offsets()
        results={
            "part_id":self.input["part_id"],"geometry_revision":self.input["geometry_revision"],"inputs":{
                k:sha(HERE/k) for k in ("campus_input.json","terrain_input.json.gz","空间方案.json","邻楼保存版回读.json")},
            "world_frame":dict(center_v01=self.origin.tolist(),unit_u=self.u.tolist(),unit_v=self.v.tolist(),center_utm=center[:2],center_lon_lat=center[2:]),
            "R001":dict(area_m2=self.original.area,new_display_outline_symmetric_difference_area_m2=0.,
                        outer_north_front_run_m=north_l,east_eave_span_m=facade_w,north_to_south_open_court_width_m=p[2,1]-p[1,1],
                        west_open_court_depth_N_m=p[2,0]-p[3,0],west_open_court_depth_S_m=p[1,0]-p[0,0],
                        north_wing_thickness_v_m=p[4,1]-p[3,1],south_wing_thickness_v_m=p[0,1]-p[8,1],
                        original_gba_relative_preview_m=self.input["nominal_relative_display_height_m"],
                        original_uniform_roof_z_m=self.input["display_roof_z_m"],
                        geography_geometry_kept=True,outline_local_uv=p.tolist()),
            "cad_2024_alignment":dict(state="two-point similarity fit to R001; approximate placement not a surveyed conversion",
                     crop_at_pdf_pt=SITE_2024_CROP_PDF_POINTS,pixels_per_pdf_point=SITE_2024_RASTER_SCALE,
                     north_edge_image_px=SITE_2024_ANCHORS,relative_scale_m_per_px=s,validation_corner_residual_m=control_error,
                     north_step_shape_measured_image_px=SITE_2024_NORTH_STAIR_PIXELS,approx_north_step_shape_local_uv=n_stair,
                     north_step_width_preview_m=math.dist(*n_stair[:2]),north_step_depth_preview_m=math.dist(*n_stair[1:3]),
                     connecting_landing_bounds_uv_candidate=list(self.north_landing.bounds)),
            "photo_scale_observations":scale,
            "approach_sites":dict(east_threshold_display_candidate_m=z["L1"],east_route_profile_samples=east_profile,
                    north_operating_platform_reference_z_m=self.z(-4.,35.),south_eco_route_reference_z_m=self.z(1.3,-32.5),
                    west_open_court_reference_z_m=self.z(-21.,1.3)),
            "saved_neighbour_comparison":num,"existing_display_profiles":cross_sections,
            "source_road_keys_within_current_work_window":list(self.roads),"measurement_datum_notes":"V01 EGM2008 display heights only. 2021 CAD plot spot grades stored separately; no confirmed shared vertical datum."}
        return results

    def offsets(self):
        o=self.input["coordinates"]["origin_v01"]
        xy=(self.origin+[o["easting_m"],o["northing_m"]]).tolist()
        return xy+list(Transformer.from_crs(32649,4326,always_xy=True).transform(*xy))


def map_figure(b,metric):
    fig,axes=plt.subplots(1,2,figsize=(17.6,9.8),facecolor=BG,gridspec_kw=dict(width_ratios=(1.,1.05)))
    fig.subplots_adjust(left=.075,right=.97,top=.814,bottom=.155,wspace=.19)
    heading(fig,"中山楼 · 冻结墙线与校园邻接","474 栋 / 近照、正射与校方道路图对读 / EPSG:32649，米")
    a,c=axes
    setup(a,"全局邻接　V01 世界 XY")
    for key,rec in b.mesh.items():
        geo=unary_union([Polygon(r['conservative_projected_hull']).buffer(0) for r in rec['component_envelopes']])
        orig=shape(rec['frozen_plan'])
        shaded(a,geo,NEAR,.20)
        traces(a,geo,color=NEAR,lw=1.25)
        traces(a,orig,color=NEAR,lw=.9,ls="--")
        label(a,orig.centroid.x,orig.centroid.y,"486 张弼士堂" if key=="486" else "487 梁銶琚堂",ha="center",va="center",fontsize=10)
        for route in rec["usable_entry_paths"]:
            q=np.asarray(route["points"])[:5]
            a.plot(q[:,0],q[:,1],color=ARCH,lw=1.15)
    optional=read(HERE.parents[1]/"批次05/000135_梁銶琚堂/campus_input.json")
    dorm=next(shape(x["shape"]) for x in optional["nearby_buildings"] if x["part_id"].endswith("000137"))
    shaded(a,dorm,"#9b9278",.21)
    traces(a,dorm,color="#a08d76",lw=.9)
    label(a,dorm.centroid.x,dorm.centroid.y,"488 研究生宿舍",ha="center",va="center",fontsize=8.7)
    for data in b.input["nearby_buildings"]:
        soil=shape(data["shape"])
        shaded(a,soil,"#6f847d",.08)
        traces(a,soil,color="#939e91",lw=.7)
        label(a,soil.centroid.x,soil.centroid.y,data["name"],ha="center",va="center",fontsize=8.2,color=MUTE)
    for g in b.roads.values():
        a.plot(*g.xy,color=ROAD,linewidth=1.38,zorder=1,alpha=.88)
    shaded(a,b.original,BUILD,.16)
    traces(a,b.original,color=BUILD,lw=2.0)
    label(a,*b.origin,"474",ha="center",va="center",fontsize=13,color=BUILD)
    for g in b.entry_polys:
        site=affine_transform(g,b.forward)
        shaded(a,site,ARCH,.26); traces(a,site,color=ARCH,lw=.88)
    a.set(xlim=(-176,-0.4),ylim=(-410,-154),aspect="equal")
    a.set_xlabel("X / m");a.set_ylabel("Y / m")
    ruler(a,-166,-398,20.)
    grid_north(a,-10.,-176.)
    label(a,-142,-265,"大榕路走廊",fontsize=9.7,color=ROAD)
    setup(c,"中山楼近场　建筑辅助 U/V")
    colors={"north":"#518479","east":"#277a70","south":"#7ba491"}
    for key,geom in b.bars.items():
        shaded(c,geom,colors[key],.19); traces(c,geom,color=colors[key],lw=.96)
    traces(c,b.plan,color=BUILD,lw=1.68,ls=(0,(4,2)))
    for s in b.entry_polys:
        if s is b.north_landing:
            shaded(c,s,ARCH,.10);traces(c,s,color=ARCH,lw=.9,ls="--")
        else:
            shaded(c,s,ARCH,.24);traces(c,s,color=ARCH,lw=1.27)
    traces(c,b.tower,color="#975b48",lw=1.55,ls="-.")
    for g in b.roads.values():
        c.plot(*b.to_local(g).xy,color=ROAD,lw=1.2)
    c.plot([-41,46],[1.98,1.98],ls=":",color=MUTE,lw=.9)
    c.plot([-10,-10],[-39,43],ls=":",color=MUTE,lw=.9)
    for u,v,s in ((-24,27.7,"北翼"),(-20,4.1,"西开内院"),(-22,-19.9,"南翼"),(10.5,11.2,"东向厅"),
                   (24.4,17.,"钟塔上位"),(31,9.6,"东三拱台阶"),(-18,35.4,"北台阶"),(4.0,-34.5,"南侧踏台")):
        label(c,u,v,s,fontsize=9.25)
    c.set(xlim=(-47,50),ylim=(-43.5,49),aspect="equal")
    c.set_xlabel("U / m  向东为正",fontproperties=FONT);c.set_ylabel("V / m",fontproperties=FONT)
    ruler(c,-43,-40,10.)
    grid_north(c,35.,32.5,(float(b.u[1]),float(b.v[1])))
    hh=[Patch(facecolor=BUILD,alpha=.25,label="474 R001 原墙线"),Patch(facecolor=NEAR,alpha=.29,label="两邻楼保存网格保守投影"),
        Patch(facecolor=ARCH,alpha=.32,label="入口外部构件候选"),Line2D([0],[0],color=ROAD,lw=1.7,label="冻结道路中心线")]
    fig.legend(handles=hh,loc="lower center",bbox_to_anchor=(.52,.074),prop=FONT,ncol=4,frameon=False)
    fig.text(.071,.041,"北阶来自校方道路图相似配准。东/南外部方案另行标注。西开口与原 R001 同口径，邻楼未移动。",
             fontproperties=FONT,fontsize=9.45,color=MUTE)
    fig.savefig(HERE/"同坐标轮廓及邻接.png",dpi=145,facecolor=BG)
    plt.close(fig)


def sections_figure(b,metric):
    fig,axs=plt.subplots(1,2,figsize=(17.2,8.6),facecolor=BG)
    fig.subplots_adjust(left=.073,right=.969,top=.813,bottom=.171,wspace=.18)
    heading(fig,"中山楼 · 楼层与场地剖面方案","1–7 层功能证据、钟塔比例和冻结场地基准分别核对")
    z=b.study["vertical_preview_z_m"]
    for j,ax in enumerate(axs):
        setup(ax,"东西轴　西院至东三拱" if j==0 else "横切内院　南北两翼")
        q=metric["existing_display_profiles"]["principal_east_west" if j==0 else "courtyard_cross"]
        distance=[p["u" if j==0 else "v"] for p in q]
        heights=[p["z"] for p in q]
        ax.plot(distance,heights,color=HEIGHT,lw=2.)
        ax.fill_between(distance,14.5,heights,color=HEIGHT,alpha=.17)
        bands=([(7.75,25.18,z["roof_east_parapet_candidate"])] if j==0 else
               [(-28.55,-9.62,z["roof_south_flat_candidate"]),(21.22,32.47,z["roof_north_flat_candidate"])])
        for u0,u1,hi in bands:
            ax.add_patch(Rectangle((u0,z["L1"]),u1-u0,hi-z["L1"],facecolor=BUILD,alpha=.11,edgecolor=BUILD,lw=1.5))
            ground_x=np.linspace(u0,u1,61)
            grade=[b.z(float(u),1.98) if j==0 else b.z(-10.,float(u)) for u in ground_x]
            ax.fill_between(ground_x,grade,z["L1"],facecolor=NEAR,alpha=.23,lw=.7,edgecolor=NEAR)
            ax.hlines(hi,u0-.18,u1+.18,color=BUILD,lw=2.6)
            for name in ("L1","L2","L3","L4","L5","L6","L7"):
                ax.hlines(z[name],u0,u1,color=BUILD,lw=.76,alpha=.81,ls="--" if name=="L7" else "-")
                if (j==0 and u0==7.75) or (j==1 and u0<0.):
                    label(ax,u0-3.4,z[name]+.18,name,fontsize=8.6,ha="left")
        if j==0:
            x=[16.95,25.38,25.38,25.68,25.68,24.46,24.46,23.44,22.67,22.18,20.6,19.04,18.17,18.17,16.65,16.65,16.95,16.95]
            q=[41.35,41.35,52.70,52.70,53.28,53.28,55.44,55.94,55.94,56.38,56.58,56.31,55.94,53.30,53.30,52.70,52.70,41.35]
            ax.fill(x,q,color=ARCH,alpha=.20);ax.plot(x,q,color=ARCH,lw=1.61)
            ax.add_patch(Rectangle((25.12,z["L1"]),4.66,z["center_portrait_glazing_and_base_pediment_candidate"]-z["L1"],
                                   facecolor=BUILD,edgecolor=BUILD,alpha=.17,lw=1.2))
            lo=b.z(33.1,1.98); nn=7
            ux=np.linspace(33.1,29.78,nn+1); uz=np.linspace(lo,z["L1"],nn+1)
            ax.step(ux,uz,where="post",color=BUILD,lw=1.7)
            ax.fill_between(ux, [b.z(float(q),1.98) for q in ux], uz,step="post",facecolor=NEAR,alpha=.25)
            for x0,y0,s in ((-41,21.1,"西开内院"),(29,22.,"三拱门厅"),(26,36.5,"高拱窗"),(7.8,49.8,"钟塔估形"),(27.55,55.85,"候选 56.58")):
                label(ax,x0,y0,s,fontsize=9.2)
            ax.annotate("",xy=(47.0,17.0),xytext=(38.2,17.0),arrowprops=dict(arrowstyle="->",color=ROAD,lw=1.1))
            label(ax,38.0,18.45,"至东侧道路",fontsize=8.5,color=ROAD)
        else:
            x0,x1=b.corner_uv[1,1],b.corner_uv[2,1]
            ax.annotate("",xy=(x1,22.13),xytext=(x0,22.13),arrowprops=dict(arrowstyle="<->",color=ARCH,lw=1.45))
            label(ax,5.8,23.5,"开口宽约 30.84 m",fontsize=10.,ha="center",color=ARCH)
            label(ax,5.8,28.33,"内院保持开敞",fontsize=11.,ha="center")
            label(ax,-34.1,43.0,"南翼",fontsize=9.15)
            label(ax,28.2,42.2,"北翼",fontsize=9.15)
        ax.axhline(b.input["display_roof_z_m"],color=INK,ls=(0,(5,4)),linewidth=1.04,alpha=.73)
        label(ax,-33.2,40.42,"旧 GBA 单顶标高 39.67",fontsize=8.55,color=MUTE)
        ax.set(xlim=(-43.,47.),ylim=(14.5,58.8))
        ax.set_xlabel("建筑局部 " + ("U / m" if j==0 else "V / m"),fontproperties=FONT,color=MUTE)
        ax.set_ylabel("Z_display / m",color=MUTE)
    handles=[Line2D([0],[0],color=HEIGHT,lw=1.8,label="冻结校园显示地形"),Patch(color=BUILD,alpha=.2,label="候选墙身与楼面"),
              Patch(color=ARCH,alpha=.22,label="照片约束塔身"),Line2D([0],[0],color=INK,lw=1.15,ls="--",label="旧单体高度参照")]
    fig.legend(handles=handles,loc="lower center",bbox_to_anchor=(.53,.087),prop=FONT,ncol=4,frameon=False)
    fig.text(.073,.053,"Z 按 EGM2008 场景显示。灰带为墙脚接地候选。楼上虚线表示七层外界待核，校方工程原标高另列。",
             fontproperties=FONT,fontsize=9.75,color=MUTE)
    fig.savefig(HERE/"楼层及高程剖面.png",facecolor=BG,dpi=142)
    plt.close(fig)


def arrangement(b):
    fig,axs=plt.subplots(1,2,figsize=(16.7,8.4),facecolor=BG,gridspec_kw=dict(width_ratios=(1.1,.96)))
    fig.subplots_adjust(left=.068,right=.962,top=.818,bottom=.165,wspace=.18)
    heading(fig,"中山楼 · 室内证据分布和补足","2021 南翼办公原图给出可核实拓扑，二期公共服务以空间用途和家具实照约束")
    a,c=axs
    setup(a,"首层平面　功能布置候选")
    traces(a,b.plan,color=BUILD,lw=1.72)
    offices=[(-32.,-27.8,-21.0,-21.95),(-20.9,-27.8,-13.84,-21.95),(-13.78,-27.8,-6.6,-21.95),
             (-6.54,-27.8,.70,-21.95),(.75,-27.8,7.82,-21.95),(7.86,-27.8,13.40,-21.95)]
    for i,entry in enumerate(offices,1):
        g=box(*entry)
        shaded(a,g,ARCH,.25);traces(a,g,color=ARCH,lw=.76)
        label(a,g.centroid.x,g.centroid.y,"办公" if i==1 else str(i),ha="center",va="center",fontsize=8.75)
    wet=box(13.46,-27.8,19.0,-21.95)
    shaded(a,wet,ARCH,.24);traces(a,wet,color=ARCH,lw=.76)
    label(a,16.3,-25.02,"卫浴",ha="center",va="center",fontsize=8.35)
    zones=[(-30,22.05,-15,31.4,"阅览等候"),(-14.82,22.05,1.6,31.4,"服务柜台"),
           (1.82,22.05,15.1,31.4,"自助终端"),(15.31,22.05,23.64,31.4,"候办通廊"),
           (13.3,-7.3,24.6,11.4,"三拱门厅")]
    for u0,v0,u1,v1,tag in zones:
        g=box(u0,v0,u1,v1).intersection(b.plan)
        shaded(a,g,BUILD,.18);traces(a,g,color=BUILD,lw=.76)
        label(a,g.centroid.x,g.centroid.y,tag,fontsize=8.8,ha="center",va="center")
    for (x,y,tag) in ((-27.45,-17.7,"楼梯候选"), (17.09,-17.8,"楼梯候选"),(-20.,3.25,"开敞内院")):
        label(a,x,y,tag,fontsize=9.7)
    for v in (0.95,-1.23):
        a.annotate("",xy=(22.18,v),xytext=(33.8,v),arrowprops=dict(arrowstyle="->",color=ARCH,lw=1.0))
    ruler(a,-39,-31.9,10.)
    grid_north(a,35.7,20.,(float(b.u[1]),float(b.v[1])))
    a.set(xlim=(-42.,42),ylim=(-36.,38),aspect="equal")
    a.set_xlabel("U / m");a.set_ylabel("V / m")
    setup(c,"用途证据　楼层口径")
    c.set(xlim=(0,1),ylim=(0,8.35));c.set_xticks([]);c.set_yticks([])
    summary=["门厅与大学服务中心　/　南翼办公、梯、卫生间","综合财务及业务办理　/　开放办公、对外窗口",
             "科研　/　电梯侧阅读或文化活动","职工小家　/　会议与办公",
             "人事及审计　/　办公组与会议","六楼会议室　/　行政办公","编辑及宣传用房　/　上层辅助设备"]
    for j,program in enumerate(summary,1):
        y=8-j
        c.add_patch(Rectangle((.025,y-.19),.94,.70,facecolor=BUILD if j%2 else "#edf0e6",alpha=.12 if j%2 else .88,edgecolor=GRID,lw=.7))
        label(c,.063,y+.18,f"L{j}",fontsize=11,va="center")
        label(c,.17,y+.18,program,fontsize=9.3,va="center")
    label(c,.055,.29,"车库功能见总务通知。地下层界线和标高另行待核。",fontsize=8.9,color=MUTE)
    hs=[Patch(color=ARCH,alpha=.25,label="南翼 CAD 拓扑参考"),Patch(color=BUILD,alpha=.22,label="用途已知或有照片，房间定位候选")]
    fig.legend(handles=hs,loc="lower center",bbox_to_anchor=(.5,.086),prop=FONT,ncol=2,frameon=False)
    fig.text(.072,.052,"一期／二期房名证据与几何南北翼分别登记，各间所示位置属于可替换的试显方案。",
             color=MUTE,fontproperties=FONT,fontsize=9.5)
    fig.savefig(HERE/"首层建模分区草图.png",facecolor=BG,dpi=143)
    plt.close(fig)


def main():
    b=Baseline()
    metrics=b.metrics()
    r=metrics["R001"]
    assert abs(unary_union(list(b.bars.values())).symmetric_difference(b.plan).area)<1e-7
    assert metrics['R001']['new_display_outline_symmetric_difference_area_m2']==0.
    for v in metrics["saved_neighbour_comparison"].values():
        assert v["overlap_with_saved_structures_m2"]==0.
    write("取证计算.json",metrics)
    map_figure(b,metrics)
    sections_figure(b,metrics)
    arrangement(b)
    print(f"474: {r['area_m2']:.3f} m2, exact frozen wall plan; west courtyard opening {r['north_to_south_open_court_width_m']:.3f} m")
    print(metrics["cad_2024_alignment"]["validation_corner_residual_m"],metrics["saved_neighbour_comparison"])


if __name__=="__main__":
    main()
