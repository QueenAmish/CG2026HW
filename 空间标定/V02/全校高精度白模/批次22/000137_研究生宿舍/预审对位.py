from pathlib import Path
import os
import gzip
import json
import math

ROOT = Path(__file__).resolve().parent
os.environ['MPLCONFIGDIR'] = str(ROOT / 'evidence_local' / 'matplotlib_cache')
import fitz
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.tri as tri
import numpy as np
from matplotlib.lines import Line2D
from scipy.optimize import minimize
from shapely.affinity import affine_transform, translate
from shapely.geometry import Polygon, Point, shape
from shapely.ops import unary_union

# Long printed dimensions of 14500, 7800 and 8300 mm in the fence drawing
# correspond to 95.079, 51.211 and 54.505 points in the file.
POINTS_PER_M = np.median([95.079/14.5,51.211/7.8,54.505/8.3])
SOURCE_SCALE_DIMS = [[14.5,95.079],[7.8,51.211],[8.3,54.505]]


def source_outline():
    with fitz.open(ROOT / 'evidence_local' / 'sysu-fence2026.pdf') as doc:
        page=doc[0]
        paper=page.rotation_matrix
        footprints=[]
        for path in page.get_drawings():
            if not (2000 < path['seqno'] < 3000 and path['fill']==(0.,1.,1.) and len(path['items'])==3):
                continue
            rect=path['rect'] * paper
            if not (870<rect.x0<rect.x1<1240 and 375<rect.y0<rect.y1<660):
                continue
            polygon=Polygon([tuple(item[1]*paper) for item in path['items']])
            if polygon.is_valid and polygon.area > 1e-4:
                footprints.append(polygon)
    ring=unary_union(footprints).buffer(0.11).buffer(-0.11)
    inside=max((Polygon(hole) for hole in ring.interiors),key=lambda p:p.area)
    outside=Polygon(ring.exterior)
    outer_pts=np.array(outside.exterior.coords)
    inside_pts=np.array(inside.exterior.coords)
    # Center the wide linework. This remains a paper-scale comparison.
    stroke=(outside.area-inside.area) / inside.length
    return inside.buffer(stroke/2,join_style=2).simplify(0.65,preserve_topology=True)


def long_axis(p):
    coords=np.array(p.minimum_rotated_rectangle.exterior.coords)
    lines=np.diff(coords,axis=0)
    v=lines[np.argmax(np.linalg.norm(lines,axis=1))]
    if v[0]<0:
        v=-v
    return math.atan2(v[1],v[0])


def draw_polygon(ax, geom, **args):
    x,y=geom.exterior.xy
    ax.plot(x,y,**args)


def main():
    meta=json.loads((ROOT/'campus_input.json').read_text(encoding='utf-8-sig'))
    with gzip.open(ROOT/'terrain_input.json.gz','rt',encoding='utf-8') as f:
        terrain=json.load(f)
    original=shape(meta['frozen_plan'])
    source=source_outline()
    converted=affine_transform(source,[1/POINTS_PER_M,0,0,-1/POINTS_PER_M,0,0])
    theta=long_axis(original)-long_axis(converted)
    cs=math.cos(theta)
    sn=math.sin(theta)
    rotated=affine_transform(converted,[cs,-sn,sn,cs,0,0])
    seed=np.array(original.centroid.coords[0])-np.array(rotated.centroid.coords[0])

    def loss(offset):
        return 1-translate(rotated,*offset).intersection(original).area/translate(rotated,*offset).union(original).area
    adjustment=minimize(loss,seed,method='Nelder-Mead',options={'xatol':0.0002,'fatol':0.000004})
    candidate=translate(rotated,*adjustment.x)
    new_shape=Polygon(list(candidate.exterior.coords))
    record={
        'part_id':meta['part_id'],
        'crs':meta['coordinates']['crs'],
        'paper_points_per_m':POINTS_PER_M,
        'printed_scale_checks_m_and_pt':SOURCE_SCALE_DIMS,
        'transform_screen_xy_to_v01': [cs/POINTS_PER_M, sn/POINTS_PER_M, sn/POINTS_PER_M, -cs/POINTS_PER_M, *adjustment.x],
        'alignment_method':'Printed CAD fence dimension scale and frozen long-axis rotation, translation maximizing overlap. Overall cyan perimeter is a planning outline, with scale and line width uncertainties.',
        'registration_status':'photo_estimated',
        'paper_outline_area_m2':float(new_shape.area),
        'frozen_area_m2':float(original.area),
        'overlap_iou':float(new_shape.intersection(original).area/new_shape.union(original).area),
        'paper_outline_xy':list(new_shape.exterior.coords),
        'paper_outline_xy_bbox':list(new_shape.bounds),
        'height_difference_m':36.80-meta['nominal_relative_display_height_m'],
    }
    verts=np.array(terrain['vertices'])
    xy=verts[:,:2]; heights=verts[:,2]
    topology=tri.Triangulation(xy[:,0],xy[:,1],np.array(terrain['faces']))
    interp=tri.LinearTriInterpolator(topology,heights)
    x_center,y_center=original.centroid.coords[0]
    candidate_entry=affine_transform(Point(895,428), record['transform_screen_xy_to_v01'])
    north_y=np.linspace(y_center-35,y_center+36,401)
    north_x=np.full_like(north_y,candidate_entry.x)
    profile=interp(north_x,north_y)
    ground=float(interp(candidate_entry.x,candidate_entry.y))
    record['fence_northwest_enclosure_xy']=[candidate_entry.x,candidate_entry.y]
    record['frozen_contact_at_enclosure_m']=ground
    record['frozen_section_samples']=[[x,y,z] for x,y,z in zip(north_x,north_y,profile) if not np.ma.is_masked(z)]
    record['selected_documented_relative_height_m']=36.8
    (ROOT/'预审同坐标数据.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')

    font=Path('C:/Windows/Fonts/msyh.ttc')
    if font.exists():
        fm.fontManager.addfont(font)
        plt.rcParams['font.family']=fm.FontProperties(fname=font).get_name()
    plt.rcParams['axes.unicode_minus']=False
    fig,(plan,sec)=plt.subplots(2,1,figsize=(11.5,13),height_ratios=(1.57,1),layout='constrained')
    fig.patch.set_facecolor('#fbfbfa')
    fig.suptitle('488 栋研究生宿舍   同坐标体量与接地预审',fontsize=20,fontweight='bold',color='#152d46')
    for ax in (plan,sec):
        ax.set_facecolor('#fbfbfa')
        ax.grid(color='#e8edf2',zorder=0)
    for b in meta['nearby_buildings']:
        poly=shape(b['shape'])
        if poly.geom_type!='Polygon': continue
        draw_polygon(plan,poly,color='#aeb9c4',lw=1,zorder=2)
        if poly.distance(original)<35 and b['name']:
            point=poly.representative_point()
            plan.text(point.x,point.y,b['name'],color='#5d6e7c',ha='center',fontsize=9)
    for road in meta['nearby_roads']:
        rx,ry=shape(road['geometry_local']).xy
        plan.plot(rx,ry,color='#bdc8d4',lw=2,alpha=.7,zorder=2)
    draw_polygon(plan,original,color='#254e75',lw=2,ls='--',zorder=3)
    draw_polygon(plan,new_shape,color='#aa5030',lw=2,zorder=4)
    plan.plot(north_x,north_y,ls=':',color='#54876f',lw=1.5,zorder=3)
    plan.scatter([candidate_entry.x],[candidate_entry.y],color='#54876f',s=33,zorder=6)
    plan.annotate('围蔽图西北小围合\n入口以建筑图为准',xy=(candidate_entry.x,candidate_entry.y),
                  xytext=(x_center-45,y_center+19),ha='left',color='#305b47',arrowprops={'arrowstyle':'-','color':'#54876f'},fontsize=10)
    plan.set(xlim=(x_center-56,x_center+52),ylim=(y_center-44,y_center+50),aspect='equal',xlabel='V01 世界 X 东向 / m',ylabel='V01 世界 Y 北向 / m')
    plan.set_title('总图描线与冻结轮廓',loc='left',fontsize=15,color='#152d46')
    plan.annotate('北',xy=(x_center+46,y_center+42),xytext=(x_center+46,y_center+35),ha='center',fontsize=10,arrowprops={'arrowstyle':'->','color':'#152d46'})
    plan.legend(handles=[Line2D([0],[0],ls='--',color='#254e75',label='V01 冻结轮廓'),Line2D([0],[0],color='#aa5030',label='2026 围蔽图青色外边线（定尺对位）'),Line2D([0],[0],ls=':',color='#54876f',label='南北接地剖切线')],loc='upper left',frameon=False,fontsize=9)
    sec.plot(north_y,profile,color='#54876f',lw=2,label='冻结地形')
    cut=LineStringFrom(north_x,north_y)
    for footprint,color,top,label in [(original,'#254e75',meta['display_roof_z_m'],'冻结包络 13.31 m'),(new_shape,'#aa5030',ground+36.8,'图纸建筑高度 36.80 m 的参考包络')]:
        section=footprint.intersection(cut)
        pieces=getattr(section,'geoms',[section]); labeled=False
        for piece in pieces:
            if piece.geom_type!='LineString' or piece.is_empty: continue
            ys=sorted([piece.coords[0][1],piece.coords[-1][1]])
            sec.plot([ys[0],ys[0],ys[-1],ys[-1]],[ground,top,top,ground],color=color,lw=2,ls='--' if footprint==original else '-',label=label if not labeled else None)
            labeled=True
    sec.scatter([candidate_entry.y],[ground],color='#54876f',s=40,zorder=6)
    sec.annotate(f'冻结采样 Z {ground:.2f} m',xy=(candidate_entry.y,ground),xytext=(candidate_entry.y+4,18.8),arrowprops={'arrowstyle':'-','color':'#54876f'},ha='left',fontsize=10,color='#305b47')
    sec.set(xlim=(y_center-33,y_center+34),ylim=(11,55),xlabel='同坐标剖切线 Y / m （左南、右北）',ylabel='项目显示 Z / m')
    sec.set_title('冻结地形与两种包络高度',loc='left',fontsize=15,color='#152d46')
    sec.legend(loc='upper left',frameon=False,fontsize=9)
    fig.savefig(ROOT/'预审_同坐标体量与接地.png',dpi=155,bbox_inches='tight')
    print(json.dumps({k:record[k] for k in ('paper_outline_area_m2','frozen_area_m2','overlap_iou','paper_outline_xy_bbox','frozen_contact_at_enclosure_m','height_difference_m')},ensure_ascii=False))


def LineStringFrom(x,y):
    from shapely.geometry import LineString
    return LineString(np.column_stack((x,y)))


if __name__=='__main__':
    main()
