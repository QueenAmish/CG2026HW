"""Compare sealed 341 dimensions, the surrounding display terrain, and a study layout."""

from __future__ import annotations

from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager, tri
from matplotlib.patches import Rectangle
import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Point, Polygon, shape

DIR=Path(__file__).resolve().parent
COLORS={'outline':'#344753','candidate':'#ac5d3d','platform':'#437f7b','path':'#794e91','text':'#223039','context':'#9caba9'}
AREA_REFERENCE=195.8


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def fingerprint(path):
    with path.open('rb') as opened:
        return file_digest(opened,'sha256').hexdigest()


def setup_font():
    path=Path('C:/Windows/Fonts/msyh.ttc')
    font_manager.fontManager.addfont(path)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=path).get_name()
    plt.rcParams['axes.unicode_minus']=False
    plt.rcParams['axes.spines.top']=False
    plt.rcParams['axes.spines.right']=False
    plt.rcParams['savefig.facecolor']='#fafaf8'
    plt.rcParams['text.color']=COLORS['text']


def metric_context(campus):
    outline=shape(campus['frozen_plan'])
    corners=np.asarray(outline.exterior.coords)[:-1]
    axis=((corners[1]-corners[0])+(corners[2]-corners[3]))*.5
    u=axis/np.linalg.norm(axis)
    v=np.array((-u[1],u[0]))
    o=np.array(outline.centroid.coords[0])
    frame=np.array([u,v]).T
    local=(corners-o)@frame
    a,b=np.min(local,axis=0),np.max(local,axis=0)
    shrink=math.sqrt(AREA_REFERENCE/float(np.prod(b-a)))
    width,length=(b-a)[1]*shrink,(b-a)[0]*shrink
    l,w=length*.5,width*.5
    slab_local=[(-l,-w),(l,-w),(l,w),(-l,w),(-l,-w)]
    return outline, o, frame, (a,b), Polygon(o+np.asarray(slab_local)@frame.T),l,w


def job_rooms():
    return {
        'B1': {'extent':[-8.65,-5.14,8.65,5.14], 'names':[
            ('B1-LAB','低层台架与仪器准备',[-8.54,-1.42,2.80,4.99], '海洋传感器样机、通用工作台、记录册、周转箱'),
            ('B1-STORE','干燥储藏',[-8.54,-4.99,1.35,-1.42], '货架、周转箱、工具柜'),
            ('B1-RECORD','资料与工具间',[1.35,-4.99,4.40,-1.42], '资料柜、部件工作台、清洁设施'),
            ('B1-STAIR','楼梯及平台',[4.40,1.64,8.54,4.99], '折返楼梯、扶手、独立上下平台'),
            ('B1-SERVICE','辅助间',[4.40,-4.99,8.54,-1.42], '设备柜、保洁储藏、机械通风末端'),
        ],'route':[(-5.,0.),(2.95,0.),(5.23,0.),(5.23,1.98)]},
        'L1': {'extent':[-8.65,-5.14,8.65,5.14], 'names':[
            ('L1-FOYER','西入口与门厅',[-8.54,-1.64,-5.09,1.64], '双扇木门、历史与建筑说明板、换鞋或等候座'),
            ('L1-ARCHIVE','史料阅览',[-8.54,1.64,-5.09,4.99], '书架、阅览桌、目录抽屉、旧阅读用途线索'),
            ('L1-COLLAB','接待与会务',[-8.54,-4.99,-5.09,-1.64], '工作桌、接待椅、装订架'),
            ('L1-HALL','会议和分享厅',[-5.09,-4.99,4.40,2.12], '移动桌椅、低台、屏幕、讲台、显示模型。附小礼堂年代备选陈设独立'),
            ('L1-OPEN','北侧过道展架',[-5.09,2.12,4.40,4.99], '连续门廊、展板、轻陈设，预留主通行净宽'),
            ('L1-STAIR','楼梯及平台',[4.40,1.64,8.54,4.99], '实体折返梯、墙扶手、踏步收口'),
            ('L1-SERVICE','后勤及设备',[4.40,-4.99,8.54,-1.42], '文件柜、配线柜、清洁与设备设施'),
        ],'route':[(-8.72,0.),(-6.63,0.),(-3.89,0.),(0.,0.),(3.49,0.),(5.23,0.),(5.23,1.98)]},
        'L2': {'extent':[-7.64,-3.73,8.50,3.73], 'names':[
            ('L2-WEST','集中办公与阅图',[-7.49,-3.58,-1.29,1.22], '连续案台、电脑模型、椅背、可编辑柜体'),
            ('L2-DATA','模型处理与记录',[-1.29,-3.58,3.60,1.22], '数据工作站、图架、电器柜和资料柜'),
            ('L2-MEETING','小组讨论',[-7.49,1.22,-2.17,3.58], '8–10 席桌椅、便携白板、侧边书橱'),
            ('L2-STAIR','楼梯口',[4.40,1.64,8.35,3.58], '楼梯平台、联排扶手、护边、顶面洞口'),
            ('L2-STORE','器材、文印与高柜',[3.60,-3.58,8.35,1.22], '文印桌、收纳柜、设备支承'),
        ],'route':[(-6.1,1.42),(-2.03,2.64),(1.95,2.64),(4.13,2.64),(5.23,1.98)]},
    }


def terrain_samples(source):
    with gzip.open(source,'rt',encoding='utf-8') as opened:
        mesh=json.load(opened)
    points=np.array(mesh['vertices'],dtype=float)
    triangles=tri.Triangulation(points[:,0],points[:,1],triangles=np.asarray(mesh['faces'],dtype=int))
    interp=tri.LinearTriInterpolator(triangles,points[:,2])
    return mesh, points, triangles, interp


def main():
    setup_font()
    campus=load_json(DIR/'campus_input.json')
    ref,origin,frame,(frozen_low,frozen_high),cand,l,w=metric_context(campus)
    metric=lambda p: origin+np.asarray(p)@frame.T
    buildings=[(r['part_id'],r['name'],shape(r['shape'])) for r in campus['nearby_buildings']]
    roads=[(r['osm_id'],shape(r['geometry_local'])) for r in campus['nearby_roads']]
    mesh,points,triangles,interp=terrain_samples(DIR/'terrain_input.json.gz')

    def elevation(local):
        x,y=metric(local)
        h=interp(x,y)
        return None if np.ma.is_masked(h) else float(h)

    main_axis=LineString(metric([(-30,0),(10,0)]))
    road_cross=roads[0][1].intersection(main_axis)
    if road_cross.geom_type!='Point':
        raise ValueError('West reference axis does not have one road crossing')
    road_u=float((np.asarray(road_cross.coords[0])-origin)@frame[:,0])
    road_z=elevation((road_u,0))
    key_points={
        'road_west_center':[road_u,0], 'foot_of_south_preview_stair':[-l-3.0,-1.96],
        'foot_of_north_preview_stair':[-l-3.0,1.96], 'entry_axis_wall':[-l,0],
        'northwest_wall':[-l,w],'southwest_wall':[-l,-w],'northeast_wall':[l,w],'southeast_wall':[l,-w],
        'back_axis_wall':[l,0],'under_building_center':[0,0],
    }
    spots={k:{'building_local_uv_m':p, 'v01_xy_m':metric(p).tolist(), 'display_terrain_z_m':elevation(p)} for k,p in key_points.items()}
    stoop_y=1.96
    # Rise approximates the visible split stair and daylit basement in the west frontal record.
    entry_floor=round(float(np.median([spots['foot_of_south_preview_stair']['display_terrain_z_m'],spots['foot_of_north_preview_stair']['display_terrain_z_m']]))+1.38,2)
    levels={'B1':round(entry_floor-2.44,2),'L1':entry_floor,'L2':round(entry_floor+2.79,2)}
    roof={'lower_eaves_z':round(entry_floor+2.58,2),'upper_eaves_z':round(entry_floor+5.04,2),
          'upper_ridge_z':round(entry_floor+7.08,2),'chimney_preview_z':round(entry_floor+7.38,2)}
    site_footprint=Polygon(metric([(-l-2.59,-1.60),(-l,-1.60),(-l,1.60),(-l-2.59,1.60)]))
    fscale=(float(frozen_high[0]-frozen_low[0]),float(frozen_high[1]-frozen_low[1]))
    steps=14
    stair_in_tent=round((levels['L1']-levels['B1'])/steps,4),round((levels['L2']-levels['L1'])/16,4)
    center_easting=campus['coordinates']['origin_v01']['easting_m']+origin[0]
    center_northing=campus['coordinates']['origin_v01']['northing_m']+origin[1]
    geoloc=Transformer.from_crs(32649,4326,always_xy=True).transform(center_easting,center_northing)
    record={
        'part_id':campus['part_id'],'entity_id':campus['entity_id'],'geometry_revision':campus['geometry_revision'],
        'candidate_revision':'CJK341-AREA-PHOTO-STUDY-01','state':'design_study_unapproved',
        'campus_building_no':'341','historic_building_no':'45','crs':campus['coordinates'],
        'center_v01_xy_m':origin.tolist(),'center_utm_xy_m':[float(center_easting),float(center_northing)],'center_lonlat':list(geoloc),
        'basis_u_east':frame[:,0].tolist(),'basis_v_north':frame[:,1].tolist(),
        'west_outward_grid_heading_degrees':(math.degrees(math.atan2(-frame[0,0],-frame[1,0]))+360)%360,
        'frozen_wall_proxy':{'area_m2':ref.area,'bounds_dimensions_m':fscale,'source':campus['osm_id']},
        'documented_area_reference':{'occupied_m2_approx':AREA_REFERENCE,'total_m2_approx':391.7,'source_id':'CJK-06','measurement_definition_available':False},
        'registered_wall_candidate':{'dimensions_u_v_m':[2*l,2*w],'area_m2':cand.area,'vs_frozen_iou':cand.intersection(ref).area/cand.union(ref).area,
                                     'revision_method':'same center and averaged opposing edge directions, reference occupied area proportional fit',
                                     'v01_ring':list(cand.exterior.coords),'max_boundary_difference_m':ref.boundary.hausdorff_distance(cand.boundary)},
        'terrain_reference':{'type':mesh['kind'],'input_points':len(points),'input_triangles':len(mesh['faces']),
                             'analysis_kind':'linear reads of existing triangles for grading; no interpolation precision upgrade',
                             'points':spots},
        'near_neighbors':[{'part_id':p,'name':n,'candidate_edge_gap_m':float(cand.distance(g))} for p,n,g in buildings],
        'closest_frozen_road':{'osm_id':roads[0][0],'distance_to_wall_candidate_m':float(cand.distance(roads[0][1])),
                               'center_axis_u_m':road_u,'elevation_display_z_m':road_z},
        'west_landing_study':{'projection_m2':site_footprint.area,'v01_ring':list(site_footprint.exterior.coords),
                             'known':'front granite entry steps and marked plaque in photographed lobby',
                             'unverified':'upper flights and riser count partially occluded; side arrival is design candidate'},
        'proposed_floor_Z_display_m':levels,'roof_Z_display_m':roof,'proposed_stair_riser_m':list(stair_in_tent),
        'nominal_frozen_preview_roof_Z_m':campus['display_roof_z_m'],'true_height_m':None,'true_base_H_m':None,
        'frozen_input_sha256':{name:fingerprint(DIR/name) for name in ('campus_input.json','terrain_input.json.gz')},
        'room_scenario':'present-era coastal field-research setting based on 2020 use; room assignments inferred',
        'room_static_study':job_rooms(),
        'historic_seats_study':{'spaces_contact_id':'L1-HALL','rows':6,'pattern_per_row':[4,4],'candidate_chairs':48,
                                 'main_aisle_m':1.18,'pitch_m':.91,'low_stage_display_m':.18,'historic_capacity_verified':False,
                                 'normal_render_default':False,'design_only':'Separate historical visualization furniture and low dais, based on primary-school assembly function.'},
    }
    (DIR/'平面高程与路线策划.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    fig,(a,b)=plt.subplots(1,2,figsize=(15,6.8),width_ratios=[1.,1.13],layout='constrained')
    fig.suptitle('东北区 341 · 陈嘉庚堂首层边界与西入口高程研究',fontweight='bold',fontsize=18)
    a.plot(*ref.exterior.xy,color=COLORS['outline'],lw=2.1,label='V01 冻结建筑面')
    a.plot(*cand.exterior.xy,color=COLORS['candidate'],lw=1.6,ls='--',label='约 195.8 m² 同心候选')
    a.plot(*site_footprint.exterior.xy,color=COLORS['platform'],lw=1.5,label='入口平台 · 推定试显')
    for p,n,g in buildings:
        for item in ([g] if g.geom_type=='Polygon' else g.geoms):
            a.plot(*item.exterior.xy,color=COLORS['context'],lw=1.05,zorder=0)
            pt=item.representative_point()
            if item.distance(cand)<31: a.text(pt.x,pt.y,n.replace('南校园建筑 ',''),ha='center',va='center',color='#687c7b',fontsize=8,clip_on=True)
    for k,line in roads:
        a.plot(*line.xy,color='#9a824d',lw=1.9,label='冻结邻近道路中心线')
    only=points[(abs(points[:,0]-origin[0])<22)&(abs(points[:,1]-origin[1])<22)]
    a.scatter(only[:,0],only[:,1],s=4,color='#a8a8aa',alpha=.45,label='参考地形节点',zorder=1)
    a.plot(*LineString(metric([(road_u,stoop_y),(-l-3,stoop_y),(-l-1.1,stoop_y),(-l-1.1,0.),(-l,0.)])).xy,
           color=COLORS['path'],marker='.',markersize=5,lw=1.45,label='西口拟用步行支路')
    a.annotate('北',xy=(origin[0]-17,origin[1]+19),xytext=(origin[0]-17,origin[1]+13),
               arrowprops={'arrowstyle':'->','color':COLORS['outline']},ha='center',fontsize=11)
    a.set(xlim=(origin[0]-22,origin[0]+23),ylim=(origin[1]-22,origin[1]+22),aspect='equal',
          xlabel='V01 东向 X  /  m',ylabel='V01 北向 Y  /  m',title='近场平面 | 原点、轴向及相邻关系')
    a.legend(loc='lower right',fontsize=8,frameon=True)
    xs=np.linspace(max(-27,road_u-2),min(l+4.2,18),220)
    b.plot(xs,[elevation((x,0)) for x in xs],color='#887043',lw=2.0,label='校园显示地形 · 西门中轴')
    b.plot(xs,[elevation((x,stoop_y)) for x in xs],color='#ad975e',lw=1.3,ls='--',label='校园显示地形 · 北侧拟走线')
    b.axvline(road_u,color='#ddc699',lw=1.05); b.text(road_u+.25,17.4,'道路中心',rotation=90,fontsize=8)
    b.axvline(-l,color=COLORS['outline'],lw=1.05);b.axvline(l,color=COLORS['outline'],lw=1.05)
    for name,height in levels.items():
        b.plot([-l,l],[height,height],color=COLORS['candidate'],lw=1.7 if name=='L1' else 1.15,ls='-' if name=='L1' else '--')
        b.text(l+.25,height,f'{name}  {height:.2f} m',va='center',fontsize=9,color=COLORS['candidate'])
    b.axhline(campus['display_roof_z_m'],color=COLORS['outline'],lw=1.05,ls=':',label='原体量平顶试显示')
    b.plot([-l,l],[roof['upper_ridge_z']]*2,color='#277d71',lw=1.2,ls='--',label='主脊展示候选（未测）')
    b.set(xlim=(xs.min(),xs.max()),ylim=(16.4,max(roof['chimney_preview_z']+.35,27.9)),xlabel='建筑轴向 u   /   m（西向在左）',ylabel='EGM2008 显示 Z   /   m',title='垂直设想 | 冻结三角面高程、楼板与屋脊')
    b.legend(loc='upper left',fontsize=8,frameon=True)
    fig.savefig(DIR/'平面与高程叠图.png',dpi=165,bbox_inches='tight');plt.close(fig)

    fig,axs=plt.subplots(3,1,figsize=(12,13.5),layout='constrained')
    fig.suptitle('陈嘉庚堂 · 三层功能与通行策划',fontweight='bold',fontsize=19)
    for a,(lev,data) in zip(axs,record['room_static_study'].items(),strict=True):
        x0,y0,x1,y1=data['extent'];a.add_patch(Rectangle((x0,y0),x1-x0,y1-y0,lw=1.6,fill=False,ec=COLORS['outline']))
        for k,name,(l0,b0,r0,t0),fixtures in data['names']:
            a.add_patch(Rectangle((l0,b0),r0-l0,t0-b0,facecolor='#dedfde' if 'STAIR' in k else '#e9e5d9',edgecolor='#a39270'))
            a.text((l0+r0)/2,(b0+t0)/2,name,ha='center',va='center',fontsize=11)
        v=np.asarray(data['route']);a.plot(v[:,0],v[:,1],color=COLORS['path'],lw=2.05,ms=4,marker='o')
        a.set(xlim=(-9.9,9.9),ylim=(-5.85,5.85),aspect='equal',ylabel='北向 v / m',title=f'{lev} · 显示候选 Z {levels[lev]:.2f} m')
        a.text(-9.6,5.32,'西',ha='center');a.text(9.5,5.32,'东',ha='center')
    axs[-1].set_xlabel('建筑轴向 u / m')
    fig.savefig(DIR/'楼层与动线策划图.png',dpi=155,bbox_inches='tight');plt.close(fig)
    print(json.dumps({key:record[key] for key in ('center_v01_xy_m','center_utm_xy_m','registered_wall_candidate','west_outward_grid_heading_degrees','closest_frozen_road','proposed_floor_Z_display_m','roof_Z_display_m')},ensure_ascii=False))


if __name__=='__main__':
    main()
