"""Plot registered plan lines and site sections without embedding source artwork."""

import argparse
import gzip
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent/'124-125宿舍'),str(here.parent/'批八构件基准')]
from plate_layout import PlatePlan
from plan_120 import CourtyardFrame, rectangle


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def line(axis, coordinates, label, **style):
    x,y = zip(*coordinates)
    axis.plot(x,y,label=label,**style)


def label(axis, font, title):
    axis.set_title(title,fontproperties=font,fontsize=15,pad=14)
    axis.set_aspect('equal')
    axis.set_xlabel('X (m), V01')
    axis.set_ylabel('Y (m), V01')
    axis.grid(color='#d6d9dc',linewidth=.5,alpha=.8)
    axis.set_axisbelow(True)


def plot_plan(folder, font):
    model = read(folder/'model.json')
    inputs = read(folder/'campus_input.json')
    is_court = model['part_id'].endswith('000030')
    frame = (CourtyardFrame if is_court else PlatePlan)(inputs['frozen_plan'])
    frozen = inputs['frozen_plan']['coordinates'][0]
    plan = model['design_ground_outline']['coordinates'][0]
    gate = model['entry_approach']
    fig,axis = plt.subplots(figsize=(10.7,7.4),layout='constrained')
    axis.add_patch(Polygon(plan,closed=True,color='#e7efee',alpha=.92,linewidth=0))
    line(axis,plan,'展示墙脚外线',color='#227569',linewidth=2.1,zorder=4)
    line(axis,frozen,'冻结矩形',color='#3e495d',linewidth=1.5,linestyle='--',zorder=5)
    if is_court:
        align = model['courtyard_alignment']
        court = model['design_ground_outline']['coordinates'][1]
        line(axis,court,'通天内院',color='#24776a',linewidth=1.9,zorder=5)
        axis.add_patch(Polygon(court,closed=True,color='white',linewidth=0,zorder=3))
        solid = [frame.xy(u,v) for u,v in rectangle(.073,frame.length-.073,1.234,frame.depth-1.234)]
        line(axis,solid,'2024 核实图主体实线估读',color='#789287',linewidth=1.2,linestyle=':')
        annex = align['lift_annex_outline']['coordinates'][0]
        axis.add_patch(Polygon(annex,closed=True,color='#ffdeae',linewidth=0,zorder=6))
        line(axis,annex,'2024 双梯附体外包',color='#a85919',linewidth=1.7,zorder=7)
        wa,wv,ea,ev = align['lift_annex_local_bounds_m']
        x0,y0,x1,y1 = align['court_local_bounds_m']
        for v in (wv,ev):
            bounds = (y0,wv) if v==wv else (ev,y1)
            points = [frame.xy(u,y) for u,y in rectangle(wa,ea,*bounds)]
            line(axis,points,'与翼相接的展示走廊' if v==wv else '_nolegend_',color='#ac733a',
                 linestyle=':',linewidth=1.25,zorder=6)
        for lx,rx in frame.shaft_x:
            edges = [frame.xy(u,v) for u,v in rectangle(lx,rx,*frame.shaft_y)]
            line(axis,edges,'两口井道，分隔及出入口推定' if lx==frame.shaft_x[0][0] else '_nolegend_',
                 color='#8b4e18',linewidth=1.15,zorder=7)
        p,q = frame.xy(ea,y0-.61),frame.xy(x1,y0-.61)
        axis.annotate('',xy=p,xytext=q,arrowprops={'arrowstyle':'<->','color':'#94500e','linewidth':1.05})
        axis.text((p[0]+q[0])/2,(p[1]+q[1])/2-.66,'2.44 m',ha='center',va='top',color='#94500e')
    else:
        overlay = model['above_ground_display_outline']['coordinates'][0]
        line(axis,overlay,'高处北廊弧线',color='#9a4f1d',linewidth=1.8,zorder=8)
        for row in model['gallery_alignment']['survey_stations_local_m']:
            u,v = row['u'],row['edge_v']
            x,y = frame.xy(u,v)
            axis.scatter(x,y,facecolor='#c07135',edgecolor='white',linewidth=.75,s=26,zorder=9)
        ax_zoom = axis.inset_axes([.07,.10,.43,.24])
        station = model['gallery_alignment']['survey_stations_local_m'][1]['u']
        points = [frame.uv(u,v) for u,v in overlay]
        line(ax_zoom,points,'高处轮廓',color='#9a4f1d',linewidth=1.6)
        ax_zoom.axhline(frame.depth,color='#3e495d',linestyle='--',linewidth=1.1)
        ax_zoom.set_xlim(station-5.,station+5.)
        ax_zoom.set_ylim(frame.depth-.17,frame.depth+.64)
        ax_zoom.set_xlabel('u (m)',fontsize=9)
        ax_zoom.set_ylabel('v (m)',fontsize=9)
        ax_zoom.tick_params(labelsize=8)
        ax_zoom.set_title('中段弧线和冻结边',fontproperties=font,fontsize=10,pad=4)
    road = next(row for row in inputs['nearby_roads'] if row['osm_id']==gate['road_id'])
    line(axis,road['geometry_local']['coordinates'],'邻接支路中心线',color='#b5bbc1',linewidth=1.5)
    entry_route = next(row for row in model['paths'] if row['id']=='public-road-to-entry')
    line(axis,[p[:2] for p in entry_route['points']],'可走入楼路径',color='#165581',linewidth=1.75,zorder=9)
    x,y = gate['outer_foot_xyz_m'][:2]
    axis.scatter(x,y,s=25,facecolor='#1576a8',edgecolor='white',linewidth=.7,zorder=9)
    x_bounds,y_bounds = zip(*frozen)
    axis.set_xlim(min(x_bounds)-3,max(x_bounds)+3)
    setback = 5.2 if is_court else 14.4
    axis.set_ylim(min(y_bounds)-(setback if is_court else 11.7),max(y_bounds)+(6 if is_court else setback))
    xaxis = max(x_bounds)-.05
    yaxis = max(y_bounds)+3.45
    axis.annotate('N',xy=(xaxis,yaxis+2),xytext=(xaxis,yaxis-.28),ha='center',va='top',
                  arrowprops={'arrowstyle':'-|>','color':'#222f43'})
    label(axis,font,model['display_name']+'｜统一坐标叠图')
    axis.legend(prop=font,loc='upper left',framealpha=.95,fontsize=9)
    visual = folder/'visual'
    visual.mkdir(exist_ok=True)
    fig.savefig(visual/'plan_alignment.png',dpi=180)
    plt.close(fig)


def plot_site(folder, font):
    spec = json.loads(gzip.decompress((folder/'site_display.json.gz').read_bytes()))
    entry = spec['entry']
    sek = entry['section']
    x,base,grade = zip(*sek)
    fig,axis = plt.subplots(figsize=(9.7,4.7),layout='constrained')
    axis.plot(x,base,ls='--',color='#4e5c76',linewidth=1.7,label='冻结地面')
    axis.plot(x,grade,color='#2c7f70',linewidth=2.0,label='显示地面')
    floor = spec['floor_z_m']
    start = entry['wall_to_top_platform_end_m']
    tread = entry['stair_tread_m']
    rise = entry['step_rise_m']
    n = entry['steps']
    xs = [-.78, start]+[start+i*tread for i in range(1,n+1)]
    values = [floor,floor]+[floor-i*rise for i in range(1,n+1)]
    axis.step(xs,values,where='post',color='#ac5c1e',linewidth=2.1,label='完成楼面与踏步')
    axis.axvline(0,color='#a3a7ac',linewidth=1.,ls=':')
    axis.axvline(entry['shoulder_edge_distance_m'],color='#a3a7ac',linewidth=1.,ls=':')
    axis.set_xlabel('入口墙线向室外距离 (m)',fontproperties=font)
    axis.set_ylabel('EGM2008 项目显示高程 (m)',fontproperties=font)
    axis.set_title('入口接地剖面',fontproperties=font,fontsize=14)
    axis.grid(color='#d6d9dc',linewidth=.6)
    axis.legend(prop=font,loc='best')
    fig.savefig(folder/'visual'/'site_profile.png',dpi=180)
    plt.close(fig)


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('buildings',nargs='+',type=Path)
    for folder in p.parse_args().buildings:
        family = Path('C:/Windows/Fonts/msyh.ttc')
        font = FontProperties(fname=str(family)) if family.is_file() else FontProperties(family='Noto Sans CJK SC')
        plot_plan(folder,font)
        plot_site(folder,font)
