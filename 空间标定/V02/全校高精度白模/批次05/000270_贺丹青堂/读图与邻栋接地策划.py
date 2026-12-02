"""Read the 2022 engineering sketch against V01 and the saved adjoining 475 asset."""
from __future__ import annotations
from hashlib import file_digest
import gzip
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager,tri
from matplotlib.patches import Rectangle
import numpy as np
from pyproj import Transformer
from shapely import get_parts, union_all
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import nearest_points
from shapely.strtree import STRtree

DIR=Path(__file__).resolve().parent
PLAN_2022={'page':1,'crop_origin_pt':[458.,401.],'scale_px_per_pt':10.,
 'upper_a6_px':[(165,165),(728,285),(703,398),(686,394),(669,472),(663,488),(654,500),(641,507),
                (626,510),(575,497),(124,400),(149,302),(154,301),(159,279),(141,274)],
 'lower_a2_px':[(124,400),(575,497),(532,702),(83,605)],'register_to_475_min_display_gap_m':.90}
DISPLAY_LEVELS={'L1':16.56,'L2':19.88,'L3':22.88,'L4':25.86,'L5':28.84,'L6':31.83}
ROOF={'A2_low':22.38,'A6_plate':34.89,'A6_parapet':35.53,'roof_frame_candidate':36.63}


def read(name):
    return json.loads((DIR/name).read_text(encoding='utf-8'))


def checksum(path):
    with path.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def triangles_475(component):
    raw=np.array(component['vertices_xyz_v01'],dtype=float)
    parts=[]
    coords=[]
    for ids in component['triangles']:
        vv=raw[ids]
        pg=Polygon(vv[:,:2])
        if pg.area>1e-6:
            parts.append(pg)
            coords.append(vv)
    return parts,coords


def ground_interpolator(data):
    a=np.asarray(data['vertices'])
    t=tri.Triangulation(a[:,0],a[:,1],triangles=np.asarray(data['faces'],dtype=int))
    f=tri.LinearTriInterpolator(t,a[:,2])
    def sample(x,y):
        z=f(x,y)
        return None if np.ma.is_masked(z) else float(z)
    return sample


def seam_sample(path,old_parts,old_xyz,raw_sample):
    index=STRtree(old_parts)
    result=[]
    known=0.
    for line in get_parts(path):
        if line.geom_type!='LineString' or line.length<.38:
            continue
        known+=line.length
        for s in np.linspace(.025,max(.026,line.length-.025),max(2,math.ceil(line.length/1.4))):
            pt=line.interpolate(float(s))
            for ind in index.query(pt.buffer(.002)):
                if old_parts[ind].distance(pt)>.001:
                    continue
                p,q,r=old_xyz[ind]
                w=np.linalg.solve(np.array(((p[0]-r[0],q[0]-r[0]),(p[1]-r[1],q[1]-r[1]))),[pt.x-r[0],pt.y-r[1]])
                z=float(w[0]*p[2]+w[1]*q[2]+(1-w[0]-w[1])*r[2]);old=raw_sample(pt.x,pt.y)
                if old is not None:
                    result.append({'x_y_v01':[pt.x,pt.y],'preserved_475_display_z_m':z,'478_raw_display_z_m':old,'delta_m':z-old})
                break
    return known,result


def plan_program():
    intro=[('101','讲学厅',[-19.60,-15.075,5.46,-2.78],'官方房号与250座，阶席、活动面板、台口、电声、栏杆与吊顶依现场重建。'),
        ('103','会议室',[-4.0,8.14,7.2,13.86],'官方房号与40人，家具按会议用途推定。'),
        ('L1-FOYER','东门厅与候场',[5.46,-11.18,10.48,-2.70],'玻璃门、立墙门牌、接待台、座凳、检索板。'),
        ('L1-CONTROL','会务与器材',[5.48,-15.10,10.43,-11.25],'音响放置、折叠椅架、讲座白板。'),
        ('L1-ARCHIVES','管理图文资料',[-19.64,8.14,-12.11,13.80],'文件柜、标签、书写台、陈列解释；方案。'),
        ('L1-OFFICE','开放办公',[-11.94,8.14,-4.18,13.80],'工作盘、四组工位和等候靠柱椅；方案。'),
        ('L1-READING','学院访客与等候',[7.38,8.14,16.24,13.80],'接待桌椅、应用成果展示；方案。'),
        ('L1-NORTH-UTIL','服务与资料间',[-14.75,-1.18,-8.28,5.53],'工具柜、清洁端与现场附录；方案。'),
        ('L1-PREP','共用准备台',[-8.10,-1.14,0.58,5.53],'整备台、容器架、专用改造的公共教学展示，方案。'),
        ('L1-PRACTICE','公开教学工作室',[.76,-1.14,10.15,5.48],'光学教学器材、桌脚、书柜；方案。'),
        ('L1-CORRIDOR','过道与垂直节点',[-19.2,5.54,15.52,8.14],'干路连东口、讲学厅和两梯，厚玻璃、电梯前室；均为方案。')]
    generic=[('N1',[-19.55,8.14,-12.0,13.81]),('N2',[-11.82,8.14,-4.04,13.81]),('N3',[-3.86,8.14,3.68,13.81]),
             ('N4',[3.86,8.14,10.83,13.81]),('N5',[11.0,8.14,16.22,13.81]),('S1',[-14.76,-1.10,-7.24,5.52]),
             ('S2',[-7.06,-1.10,1.12,5.52]),('S3',[1.30,-1.10,10.11,5.52])]
    functions={
       'L2':['图文阅览','团体讨论','公开显微教学','备课教室','资料柜区','辅助办公','训练桌列','器材周转'],
       'L3':['研究席位','培训桌列','通用仪器示教','数据工作','交流室','处理演示台','样本分类示意','工具资料'],
       'L4':['科研办公','小型交流','图文归档','数据分析','读图工作','光学展示','模块实训','准备间'],
       'L5':['项目办公室','专题讨论','教学展示','学习与设备','档案','光电示教','空间运维','共用器材'],
       'L6':['通用科研','图书资料','人员讨论','演示与白板','成果资料','观察台架','办公辅助','机械设施'],
    }
    result={'L1':intro}
    for lv,types in functions.items():
        rows=[(lv+'-'+r,name,rect,'功能为设计补全。配置桌柜、屏架、地面有效视距、设备支座或操作工位。')
              for (r,rect),name in zip(generic,types,strict=True)]
        rows.append((lv+'-CIRC','贯通走廊与楼梯前室',[-19.3,5.55,15.4,8.14],
                     '东和西两侧各设独立梯段，大走廊可通过。圆角窗内留停留区，房位按方案。'))
        result[lv]=rows
    return result


def main():
    data=read('campus_input.json')
    own=shape(data['frozen_plan'])
    o=np.asarray(own.centroid.coords[0]); q=np.asarray(data['frozen_plan']['coordinates'][0])
    u=(q[1]-q[0]);u/=np.linalg.norm(u);v=np.asarray((-u[1],u[0]));basis=np.array([u,v]).T
    def world(pt):return (o+np.asarray(pt)@basis.T).tolist()
    def local(pt):return ((np.asarray(pt)-o)@basis).tolist()
    ref=read('同坐标配准参考.json')
    r=ref['alignment'];f=ref['rendered_figure_pick_info'];t=math.radians(r['rotation_deg_after_y_flip'])
    rot=np.array(((math.cos(t),-math.sin(t)),(math.sin(t),math.cos(t))))
    def transform(p):
        pp=(np.array(PLAN_2022['crop_origin_pt'])+np.asarray(p)/PLAN_2022['scale_px_per_pt']-np.array(f['pdf_crop_origin_pt']))*f['render_scale']
        return (np.array(r['translation_xy_m'])+r['scale_m_per_crop_pixel']*(rot@(pp*np.array((1,-1))))).tolist()
    a6=Polygon([transform(x) for x in PLAN_2022['upper_a6_px']]);a2=Polygon([transform(x) for x in PLAN_2022['lower_a2_px']])
    raw=a6.union(a2)
    with gzip.open(DIR/'邻475保存场地与底板读回.json.gz','rt',encoding='utf-8') as f1:
        prev=json.load(f1)
    pieces=prev['components']
    pl,_=triangles_475(pieces['PLATE-L1']);foot=union_all(pl)
    lnd,old_coords=triangles_475(pieces['COURTYARD-DISPLAY']);preserved=union_all(lnd)
    rb,_=triangles_475(pieces['ENTRY-RAMP']);old_ramp=union_all(rb)
    clearance=foot.buffer(PLAN_2022['register_to_475_min_display_gap_m'],join_style='mitre')
    kept_upper=a6.difference(clearance);kept_lower=a2.difference(clearance)
    shape_478=kept_upper.union(kept_lower)
    if shape_478.geom_type!='Polygon':
        raise ValueError('Check sibling footprint clip')
    site_domain=Polygon([world(p) for p in ((-33,-29),(29,-29),(29,24),(-33,24),(-33,-29))]);roads=[shape(r['geometry_local']) for r in data['nearby_roads']]
    clip_mask=preserved.union(old_ramp)
    owned=site_domain.difference(clip_mask).difference(foot).difference(shape_478)
    full_contact=owned.boundary.intersection(preserved.boundary)
    seam=full_contact.difference(foot.buffer(.025))
    with gzip.open(DIR/'terrain_input.json.gz','rt',encoding='utf-8') as f1:
        terrain=json.load(f1)
    height=ground_interpolator(terrain)
    seam_len,seams=seam_sample(seam,lnd,old_coords,height)
    entrance=world((10.94,-7.90)); nearby_road=min(roads,key=lambda w:w.distance(Point(entrance)))
    road_hit=nearest_points(nearby_road,Point(entrance))[0]
    road_l=local(road_hit.coords[0]);spot=height(*entrance)
    profile=[{'route_m':i*.25,'world_xy':list(nearby_road.interpolate(max(0,nearby_road.project(road_hit)+i*.25)).coords[0])} for i in range(-120,82)]
    profile=[{**r,'reference_z_m':height(*r['world_xy'])} for r in profile]
    grade_co=world((11.69,-7.91));r1=height(*grade_co)
    old_under=max((float(max(v[:,2])) for pg,v in zip(lnd,old_coords,strict=True)
                   if pg.intersection(shape_478).area>1e-5),default=None)
    road_grade=height(*road_hit.coords[0]);landing_grade=DISPLAY_LEVELS['L1']-.45
    crosswalk=LineString([road_hit.coords[0],entrance])
    fstage=15*17-5
    pro={'part_id':data['part_id'],'entity_id':data['entity_id'],'geometry_revision':data['geometry_revision'],'working_display_revision':'HDQ478-2022-PHOTO-DIMENSION-01',
      'state':'for_review_before_construction','official_no':478,'name_aliases':['贺丹青堂','贺丹青楼','贺丹清堂（2018转载通知异写）'],
      'v01_origin_utm':[data['coordinates']['origin_v01'][k] for k in ('easting_m','northing_m')],
      'center_v01_xy':o.tolist(),'grid_basis_u':u.tolist(),'grid_basis_v':v.tolist(),
      'planning_drawing':PLAN_2022,'related_475_registration':r,'related_475_source_sha256':prev['source_scene_sha256'],
      'frozen_outline_area_m2':own.area,'engineering_sketch_area_m2':raw.area,'display_outline_area_m2':shape_478.area,
      'engineering_a6_area_m2':kept_upper.area,'engineering_a2_area_m2':kept_lower.area,
      'display_vs_R001_iou':shape_478.intersection(own).area/shape_478.union(own).area,
      'hausdorff_difference_vs_R001_m':own.boundary.hausdorff_distance(shape_478.boundary),
      'engineering_raw_overlap_with_475_m2':raw.intersection(foot).area,'original_registered_gap_to_475_m':own.distance(foot),
      'display_gap_to_475_m':shape_478.distance(foot),'display_overlap_with_475_m2':shape_478.intersection(foot).area,
      'area_trimmed_for_475_m2':raw.area-shape_478.area,'boundary_scope':'at wall/bottom footprints; terminal ground and roof appendages to be checked against neighboring mesh',
      'outlines':{'frozen':mapping(own),'raw_engineering_sketch':mapping(raw),'preview_full':mapping(shape_478),'a6':mapping(kept_upper),'a2':mapping(kept_lower),'saved_475_footprint':mapping(foot),
              'prior_475_land':mapping(preserved),'prior_475_ramp':mapping(old_ramp),'478_ground_candidate_mask':mapping(owned),'boundary_seam':mapping(seam)},
      'height_preview':{'floors_m':DISPLAY_LEVELS,'roof_m':ROOF,'nominal_old_roof_z_m':data['display_roof_z_m'],'true_base_m':None,'true_height_m':None,
                        'scope':'preview height uses six floors, visible fascia lines and EGM2008 display; legacy reported heights and site datum are not verified as common'},
      'coverage':{'draft_478_domain_area_m2':site_domain.area,'old_landmask_in_draft_domain_m2':site_domain.intersection(clip_mask).area,
                  'new_mask_overlap_with_old_land_m2':owned.intersection(clip_mask).area,'redirected_site_over_478_footprint_m2':shape_478.intersection(clip_mask).area,
                  'reusable_seam_length_m':seam_len,'seam_samples':seams,'preliminary_boundary_length_m':full_contact.length,
                  'exclusion_reason':'Exclude 475 structure-edge micrometre remnants from the exposed ground-ground interface only.','maximum_475_grade_under_preview_footprint_m':old_under,
                  'west_east_ground_match':'retain 475 surface as edge constraint and blend to 478 raw terrain for 2m in new-owned ground only'},
      'foot_access':{'display_entry_edge_xy_v01':entrance,'approach_road_center_xy_v01':list(road_hit.coords[0]),'approach_center_in_building_uv':road_l,
                     'entrance_reference_ground_z_m':spot,'tentative_stair_foot_ground_z_m':r1,'entry_to_road_distance_m':float(Point(entrance).distance(nearby_road)),
                     'reference_road_center_z_m':road_grade,'new_approach_buffer_overlap_with_prior_475_site_m2':crosswalk.buffer(.90).intersection(preserved).area,
                     'road_to_entry_study':{'apron_target_z_m':landing_grade,'display_steps':3,'riser_m':.15,'remaining_total_rise_from_road_m':landing_grade-road_grade,'raw_road_to_wall_distance_m':crosswalk.length,'walk_along_same_ground_datum':True},
                     'public_plan_annotations_m':{'near_construction_approach':17.68,'west_context':15.80},'annotation_scope':'point labels in 2021 diagram, exact measured points and vertical datum not published',
                     'east_road_profile':profile},
      'observed_floor_count':6,'area_approx_2003_m2':4000,'combined_plates_trial_m2_excluding_unknown_mezzanine':shape_478.area+5*kept_upper.area,
      'room_design':plan_program(),
      'auditorium_candidate':{'public_room_no':101,'official_capacity':250,'illustrative_seat_rows':15,'regular_seats_per_row':17,
                                'number_of_regular_positions':250,'deduction_from_trial_rows':5,'actual_seat_layout_confirmed':False,'veiling_to_confirm':'left, center and right trial banks 6+5+6, waive 5 at aisle/late row; physical readable but site rows to verify',
                                'stage_orientation':'toward western part of podium following entrance and width, inferred', 'roof_treatment':'double-height hall and lobby low wing, with independent ceiling frame and no upper audience balcony claimed'},
      'public_conference_103_capacity':40,'input_sha256':{n:checksum(DIR/n) for n in ('campus_input.json','terrain_input.json.gz','邻475保存场地与底板读回.json.gz')},
    }
    (DIR/'平面高程与功能策划.json').write_text(json.dumps(pro,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    fonts=Path('C:/Windows/Fonts/msyh.ttc');font_manager.fontManager.addfont(fonts)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=fonts).get_name();plt.rcParams['axes.unicode_minus']=False
    fig,(a,b)=plt.subplots(1,2,figsize=(17,7.7),width_ratios=(1.12,.93),layout='constrained')
    fig.suptitle('贺丹青堂 478 · 工程图修正、保存版 475 与统一接地',fontsize=19,fontweight='bold')
    for polygon,style,kind,alpha in ((preserved,'#e3dcd0','475 保存近场',.9),(owned,'#e1ecea','478 接地权属候选',.75),
                (foot,'#bcb7a9','475 保存首层',.7),(kept_upper,'#b4c8c3','478 A6 高翼',.9),(kept_lower,'#aab9d1','478 A2低翼',.9)):
        for n,pg in enumerate(get_parts(polygon)):
            if pg.geom_type=='Polygon':
                a.fill(*pg.exterior.xy,facecolor=style,edgecolor='#83918c',lw=.45,alpha=alpha,label=kind if n==0 else None)
    a.plot(*own.exterior.xy,c='#40434c',lw=1.50,ls=':',label='冻库 R001')
    a.plot(*raw.exterior.xy,c='#8b6351',lw=1.20,ls='--',label='2022 工程图注册')
    a.plot(*shape_478.exterior.xy,c='#21395c',lw=1.50,label='独立模型候选')
    for line in get_parts(seam):
        if line.geom_type=='LineString':a.plot(*line.xy,c='#b5444d',lw=1.07)
    a.plot(*nearby_road.xy,c='#977d3d',ls='-.',lw=1.2,label='冻库东侧中心线')
    a.plot([road_hit.x,entrance[0]],[road_hit.y,entrance[1]],c='#784979',marker='o',ms=3,lw=2.1,label='拟用入口短接')
    a.annotate('北',xy=(-194,-313),xytext=(-194,-321),arrowprops={'arrowstyle':'->'},ha='center',fontsize=10)
    a.set(xlim=(-199,-108),ylim=(-386,-301),aspect='equal',xlabel='V01 X · 米',ylabel='V01 Y · 米',title='墙脚、邻栋场地接缝与道路 · 世界同坐标')
    a.legend(loc='lower left',fontsize=8,frameon=True,ncols=2)
    records=[x for x in profile if x['reference_z_m'] is not None]
    b.plot([x['route_m'] for x in records],[x['reference_z_m'] for x in records],c='#967138',lw=1.6,label='东路原显示地形')
    b.scatter([0],[spot],c='#816281',s=28,label='主入口原参考点')
    b.axhline(DISPLAY_LEVELS['L1'],c='#6f8a9c',ls='--',lw=1.4,label='L1 试显门槛 16.56 m')
    if seams:
        b.scatter([nearby_road.project(Point(p['x_y_v01']))-nearby_road.project(road_hit) for p in seams],
                  [p['preserved_475_display_z_m'] for p in seams],s=11,c='#b74355',alpha=.55,label='475 接边高度 · 投影到东路站位')
    b.set(xlabel='东路弧长轴 / 米 · 入口横接站为零',ylabel='EGM2008 显示 Z / 米',title='场地高程 · 邻楼已保存样本与东侧路')
    b.legend(loc='upper right',fontsize=9);b.grid(alpha=.2)
    fig.savefig(DIR/'同坐标轮廓接地叠图.png',dpi=165,bbox_inches='tight');plt.close(fig)

    fig,axs=plt.subplots(3,2,figsize=(16,12),layout='constrained')
    fig.suptitle('贺丹青堂 · 六层功能、会务厅与人行策划',fontsize=20,fontweight='bold')
    for ax,lev in zip(axs.flat,DISPLAY_LEVELS,strict=True):
        footprint=shape_478 if lev=='L1' else a6
        xx=[local(p) for p in footprint.exterior.coords]
        ax.plot(*zip(*xx),c='#425764',lw=1.5)
        for key,label,seam_rect,notes in pro['room_design'][lev]:
            x,y,x1,y1=seam_rect;ax.add_patch(Rectangle((x,y),x1-x,y1-y,facecolor='#ece8db',edgecolor='#aea387',lw=.95))
            ax.text((x+x1)/2,(y+y1)/2,label,ha='center',va='center',fontsize=8.3)
        ax.plot((-19.2,15.35),(7.05,7.05),c='#654c83',lw=1.4)
        for ux in (-18.41,13.10):
            ax.add_patch(Rectangle((ux-1.30,.1),2.60,5.31,fill=False,hatch='///',edgecolor='#625679',lw=.9))
        if lev=='L1':
            ax.annotate('东入口',xy=(10.8,-7.8),xytext=(17.9,-8.90),arrowprops={'arrowstyle':'->','color':'#713b83'},fontsize=8.5)
        ax.set_xlim(-22.7,20.4);ax.set_ylim(-17.55,16.10);ax.set_aspect('equal')
        ax.set_title(f'{lev} · 试显 Z {DISPLAY_LEVELS[lev]:.2f} m',fontsize=11)
    fig.savefig(DIR/'六层功能交通策划.png',dpi=155,bbox_inches='tight');plt.close(fig)
    print(json.dumps({k:pro[k] for k in ('engineering_sketch_area_m2','display_outline_area_m2','engineering_a6_area_m2','display_vs_R001_iou','display_gap_to_475_m','redirected_site_over_478_footprint_m2','combined_plates_trial_m2_excluding_unknown_mezzanine') if k in pro},ensure_ascii=False))
    print('seam',seam_len,len(seams),'max delta',max((abs(p['delta_m']) for p in seams),default=None),'under_478',pro['coverage']['redirected_site_over_478_footprint_m2'],'entry old',spot,r1,pro['foot_access']['entry_to_road_distance_m'])


if __name__=='__main__':
    main()
