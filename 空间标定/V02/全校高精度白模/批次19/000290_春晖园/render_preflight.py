"""Register the 353 construction site study and draw review sheets. No meshes are built."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Polygon as PatchPolygon, Rectangle
import numpy as np
from shapely.geometry import LineString, Point, Polygon, shape


HERE = Path(__file__).resolve().parent
FONT = Path('C:/Windows/Fonts/msyh.ttc')
if FONT.exists():
    font_manager.fontManager.addfont(str(FONT))
    matplotlib.rcParams['font.family'] = font_manager.FontProperties(fname=FONT).get_name()
matplotlib.rcParams['axes.unicode_minus'] = False
matplotlib.rcParams['savefig.facecolor'] = '#fbfcfd'
INK = '#253548'
GRAY = '#66798c'
GOLD = '#ad6b22'
PURPLE = '#614d71'
TEAL = '#1c6e76'
BLUE = '#2d5276'


def coordinates(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def registration(note, campus):
    dorm = next(item for item in campus['nearby_buildings'] if item['part_id'].endswith('000134'))
    positions = dorm['shape']['coordinates'][0]
    observed = note['fit_controls_356']
    rows, expected = [], []
    for pair in observed:
        u, v = pair['pdf_xy']
        rows.extend(((u, v, 1, 0), (-v, u, 0, 1)))
        expected.extend(positions[pair['osm_vertex']])
    a, b, tx, ty = np.linalg.lstsq(rows, expected, rcond=None)[0]
    mat = np.array([[a, b], [b, -a]])
    origin = np.array([tx, ty])

    def xy(uv):
        return np.asarray(uv, dtype=float) @ mat.T + origin

    def residuals(items):
        rows = []
        for item in items:
            local = xy(item['pdf_xy'])
            expected = positions[item['osm_vertex']]
            rows.append({**item, 'registered_xy': local.round(4).tolist(),
                         'frozen_xy': expected, 'residual_m': round(np.linalg.norm(local - expected), 4)})
        return rows
    return xy, {'formula': 'X = a*u + b*v + tx; Y = b*u - a*v + ty',
                'coefficients': [float(v) for v in (a, b, tx, ty)],
                'scale_m_per_pdf_point': float(np.hypot(a, b)),
                'fit': residuals(observed), 'holdout': residuals(note['holdout_controls_356']),
                'reference_part_id': dorm['part_id']}


def surface_lookup(path):
    with gzip.open(path, 'rt', encoding='utf-8') as stream:
        terrain = json.load(stream)
    points = np.array(terrain['vertices'])[np.array(terrain['faces'])]
    start = points[:, 0]
    matrices = (points[:, 1:, :2] - points[:, :1, :2]).transpose(0, 2, 1)
    inverse = np.linalg.inv(matrices)

    def terrain_z(xy):
        bary = np.einsum('nij,nj->ni', inverse, np.asarray(xy) - start[:, :2])
        inside = np.flatnonzero((bary.min(axis=1) >= -1e-8) & (bary.sum(axis=1) <= 1 + 1e-8))
        if not len(inside):
            return None
        number = inside[0]
        return float(start[number, 2] + np.dot(bary[number], points[number, 1:, 2] - start[number, 2]))
    return terrain_z


def outline(ax, polygon, edge, color='none', *, lw=1.5, style='-', label=None, z=5):
    patches = [polygon] if polygon.geom_type == 'Polygon' else list(polygon.geoms)
    for index, part in enumerate(patches):
        ax.add_patch(PatchPolygon(list(part.exterior.coords), facecolor=color, edgecolor=edge,
                                  linewidth=lw, linestyle=style, label=label if index == 0 else None,
                                  zorder=z))
        for hole in part.interiors:
            ax.plot(*hole.xy, color=edge, lw=lw, ls=style, zorder=z+1)


def new_figure(figsize, title, subtitle):
    fig = plt.figure(figsize=figsize, facecolor='#fbfcfd')
    fig.text(.065, .955, title, fontsize=21, weight='bold', color=INK)
    fig.text(.067, .914, subtitle, fontsize=10, color=GRAY)
    return fig


def plan_format(ax, xlim, ylim, grid=True):
    ax.set_aspect('equal'); ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_facecolor('white')
    ax.set_xlabel('X 向东（m）', color=GRAY, fontsize=9)
    ax.set_ylabel('Y 向北（m）', color=GRAY, fontsize=9)
    ax.tick_params(labelcolor=GRAY, colors='#b8c4cd', labelsize=8)
    for side in ax.spines.values():
        side.set_edgecolor('#cdd8df')
    if grid:
        ax.grid(alpha=.24, color='#b6c6d3')
    ax.annotate('N', xy=(.94,.94), xytext=(.94,.85), xycoords='axes fraction', ha='center',
                fontsize=11, fontweight='bold', color=BLUE, arrowprops={'arrowstyle':'-|>','color':BLUE})


def route(ax, points, color=TEAL, lw=1.8, style='-'):
    ax.plot(*np.asarray(points).T, color=color, lw=lw, ls=style, zorder=16)
    for index in range(1, len(points)):
        ax.annotate('', xy=points[index], xytext=points[index-1],
                    arrowprops={'arrowstyle':'-|>','color':color,'lw':0.9,'shrinkA':2,'shrinkB':2}, zorder=17)


def marker(ax, coord, title, offset=(10,12), color=TEAL):
    ax.scatter(*coord, color=color, s=18, zorder=19)
    ax.annotate(title, xy=coord, xytext=offset, textcoords='offset points', fontsize=9,
                color=color, arrowprops={'arrowstyle':'-','color':color}, zorder=20,
                bbox={'boxstyle':'round,pad=.22','fc':'white','ec':'none','alpha':.94})


def save(fig, name):
    fig.savefig(HERE/name, dpi=155, bbox_inches='tight', pad_inches=.27)
    plt.close(fig)


def site_plan(campus, forms, feature, mapped_columns):
    fig = new_figure((13.6,10.2), '春晖园 353 栋 · 同坐标体量与校道',
                     '施工围蔽图 A1 配准到 V01｜353 保留高体和两层裙部｜357 独立轮廓与校道端点')
    ax = fig.add_axes([.07,.10,.77,.77])
    plan_format(ax,(409,554),(241,351))
    for road in campus['nearby_roads']:
        road_xy = np.array(road['geometry_local']['coordinates'])
        ax.plot(*road_xy.T, c='#b8cbce', lw=2, ls=(0,(3,3)), zorder=1)
    for item in campus['nearby_buildings']:
        nearby = shape(item['shape'])
        outline(ax, nearby, '#9baab3', '#edf1f5', lw=.9, z=1)
    ax.text(411,337,'359 松涛园',color=GRAY, fontsize=11, ha='center')
    ax.text(537,312,'356 宿舍',color=GRAY, fontsize=11, ha='center')
    outline(ax, forms['357_low_context'], '#676e89', 'none', lw=1.8, style='-.', label='357 围蔽图地物')
    outline(ax, forms['357_three_floor_context'], '#89849b', 'none', lw=.9, style=':', label='357 图示三层分段')
    outline(ax, forms['skirt_wall'], GOLD, '#f2e7d9', label='353 两层主厅边界', z=4)
    outline(ax, forms['south_portico'], GOLD, '#fff4d8', label='353 柱廊／台阶', z=6)
    outline(ax, forms['east_portico'], GOLD, '#fff4d8', z=6)
    outline(ax, forms['high_ring'], INK, 'none', lw=2.2, label='353 九层建筑轮廓', z=8)
    outline(ax, forms['frozen'], '#b7743d', 'none', lw=1.6, style=(0,(5,3)), label='353 冻结高体投影', z=9)
    for cols in mapped_columns.values():
        for x, y in cols:
            ax.add_patch(Circle((x,y),.43,facecolor=GOLD,edgecolor='white',lw=.5,zorder=13))
    for feature_id, title, offset, color in [
        ('main_south_door','南偏西主门',(-80,-18),TEAL), ('east_secondary_door','东柱廊',(10,-10),TEAL),
        ('west_dorm_stair_core','西侧宿舍竖向核',(-100,15),PURPLE),
        ('south_dorm_stair_core','南侧宿舍竖向核',(20,-18),PURPLE),
        ('east_357_end_of_path','至 357 室外接点',(44,6),BLUE),
    ]:
        marker(ax,feature[feature_id],title,offset,color)
    route(ax,[(442,304),feature['north_359_crosswalk'],feature['north_353_walk'],(431,284),
              (433,279),(442,270),(453,260),feature['south_apron'],feature['main_south_first_tread'],feature['main_south_door']])
    route(ax,[feature['south_apron'],(478,251.8),(484,253.8),(488,268.5),feature['east_approach'],
              feature['east_357_connector'],feature['east_357_end_of_path']], BLUE, 1.7, '--')
    ax.text(491,333,'357 园中园\n运营范围包括春晖东厅',ha='center',va='center',color=PURPLE,fontsize=9)
    ax.text(466,284,'低于九层屋顶的\n两层中央区',ha='center',va='center',color=GRAY,fontsize=9)
    ax.plot([414,424],[246,246], lw=3, c=INK); ax.text(419,247.3,'10 m',ha='center',color=INK,fontsize=8)
    ax.legend(loc='upper left',bbox_to_anchor=(.999,1),fontsize=9,frameon=False,labelcolor=INK)
    fig.text(.085,.04,'来源  2025 校方围蔽图、V01 输入及 2021／2023 同栋航拍。拟建屋缘、墙脚和相邻道路按各自口径复核。',fontsize=9,color=GRAY)
    save(fig,'01_同坐标叠合.png')


def hall_panels(forms, feature, xy):
    fig = new_figure((17.5,8.6), '春晖园 353 栋 · 分层空间与进出关系',
                     '主厅 L1／L2 拟建档口深度、配餐通线和座区独立表达｜L3–L9 按本栋三翼外窗及内缘通行逐层展开')
    axes = [fig.add_axes([.065+i*.30,.16,.275,.69]) for i in range(3)]
    room_style = {
        'hall':('#eaf3ef','#427666'),'queue':('#e7eef7',BLUE),'prep':('#f5e8da',GOLD),
        'service':('#efebf4',PURPLE),'stair':('#e0edf0',TEAL),
    }

    def room(ax, uv, use, label):
        region = Polygon(xy(uv))
        outline(ax, region, room_style[use][1], room_style[use][0], lw=1.1, z=10)
        center=region.representative_point()
        ax.text(center.x,center.y,label,ha='center',va='center',color=INK,fontsize=7.7,zorder=20)

    layouts = [
        ('L1  大众伙食', [
            ('hall','进厅和餐区',[[568,1489],[695,1517],[790,1517],[791,1460],[727,1400],[610,1370]]),
            ('hall','中央餐区',[[496,1342],[601,1252],[709,1196],[736,1302],[713,1392],[617,1362]]),
            ('queue','取餐与排队',[[490,1370],[573,1289],[629,1250],[649,1275],[590,1328],[534,1405]]),
            ('prep','热加工＋水洗',[[445,1350],[519,1262],[605,1205],[626,1244],[561,1293],[487,1371]]),
            ('service','收货\n备料',[[640,1183],[725,1144],[801,1144],[811,1190],[714,1200],[653,1220]]),
            ('service','洗碗间',[[757,1269],[832,1257],[837,1303],[766,1316]]),
            ('service','消毒／回收',[[767,1316],[837,1303],[845,1336],[817,1370],[768,1353]]),
        ]),
        ('L2  风味小吃', [
            ('hall','南、东窗座区',[[558,1486],[698,1518],[780,1510],[802,1457],[758,1416],[639,1416]]),
            ('hall','中央餐区',[[542,1353],[655,1294],[730,1273],[762,1370],[725,1410],[615,1390]]),
            ('queue','斜向排队带',[[465,1377],[698,1218],[715,1251],[489,1408]]),
            ('prep','6 号',[[435,1372],[463,1347],[486,1370],[458,1397]]),
            ('prep','5 号',[[465,1344],[513,1300],[535,1326],[486,1370]]),
            ('prep','4 号',[[510,1292],[558,1252],[581,1280],[533,1320]]),
            ('prep','3 号',[[556,1244],[607,1206],[629,1235],[577,1277]]),
            ('prep','2 号',[[608,1199],[655,1170],[681,1202],[628,1232]]),
            ('prep','1 号',[[659,1166],[710,1145],[729,1178],[681,1198]]),
            ('service','分餐／收残',[[754,1220],[819,1231],[835,1301],[786,1316],[755,1280]]),
        ]),
    ]
    for index, (title, items) in enumerate(layouts):
        ax = axes[index]; plan_format(ax,(428,492),(250,310)); ax.set_title(title,loc='left',color=INK,fontsize=14,weight='bold',pad=14)
        outline(ax,forms['skirt_wall'],INK,'#f9faf9',lw=1.65)
        outline(ax,forms['east_portico'],GOLD,'#fbefdb',lw=1.0)
        outline(ax,forms['south_portico'],GOLD,'#fbefdb',lw=1.0)
        for use,label,uv in items:
            room(ax,uv,use,label)
        room(ax,[[694,1479],[740,1489],[730,1514],[697,1507]],'stair','餐厅梯')
        route(ax,[feature['main_south_door'],xy([641,1470]),xy([665,1417]),xy([618,1340]),xy([651,1303])])
        route(ax,[feature['west_dorm_stair_core'],xy([441,1310])],PURPLE,1.1,'--')
        route(ax,[feature['south_dorm_stair_core'],xy([763,1500])],PURPLE,1.1,'--')
    ax=axes[2]; plan_format(ax,(428,492),(250,310)); ax.set_title('L3–L9  宿舍',loc='left',color=INK,fontsize=14,weight='bold',pad=14)
    outline(ax,Polygon(forms['high_ring'].exterior.coords),INK,'#e7ebef',z=6)
    courtyard=Polygon(forms['high_ring'].interiors[0].coords)
    outline(ax,courtyard,INK,'#e3f1f0',lw=1.7,z=12)
    for color,end_segments in [
        ('#879bad', [([408,1290],[496,1336]),([470,1272],[528,1304]),([520,1224],[565,1267]),([566,1187],[606,1230]),([615,1157],[645,1200]),([667,1134],[688,1175]),([723,1116],[733,1163]),([775,1105],[766,1230])]),
        ('#201c46', [([429,1368],[522,1348]),([479,1408],[558,1372]),([531,1445],[594,1394]),([586,1468],[630,1408]),([645,1492],[670,1420]),([705,1504],[714,1435]),([750,1511],[755,1431])]),
        ('#588488', [([822,1208],[729,1201]),([839,1255],[747,1253]),([851,1298],[757,1293]),([855,1341],[758,1339]),([853,1383],[759,1382]),([850,1429],[752,1423]),([843,1475],[752,1434]),([829,1520],[748,1440])])
    ]:
        for uv_a, uv_b in end_segments:
            segment=LineString(xy([uv_a,uv_b])).intersection(forms['high_ring'])
            if segment.geom_type=='LineString' and not segment.is_empty:
                ax.plot(*segment.xy,c=color,lw=.9,alpha=.7,zorder=9)
    for label,uv in [('北翼住宿',[624,1153]),('南弧住宿',[595,1448]),('东翼住宿',[819,1358]),('中央低屋面',[663,1320])]:
        ax.text(*xy(uv),label,fontsize=8,ha='center',bbox={'fc':'white','ec':'none','alpha':.88},zorder=22,color=INK)
    corridor = courtyard.buffer(1.18, join_style='mitre').exterior
    ax.plot(*corridor.xy,c=TEAL,lw=1.35,ls='--',zorder=16)
    for dist in (8.,24.,52.,73.,91.):
        route(ax,[corridor.interpolate(dist).coords[0],corridor.interpolate(dist+2.4).coords[0]],TEAL,1.0)
    marker(ax,feature['west_dorm_stair_core'],'西梯／电梯',(-12,-28),PURPLE)
    marker(ax,feature['south_dorm_stair_core'],'南梯／电梯',(-42,-23),PURPLE)
    fig.text(.066,.065,'实线表示餐厅顾客通行关系  ｜  紫色表示独立宿舍入口  ｜  房间边界、后操作深度、楼梯位置及住层门套按草图推定。',fontsize=10,color=GRAY)
    save(fig,'02_分层通行草图.png')


def facade_panels(forms, note):
    fig=new_figure((15.8,11.1),'春晖园 353 栋 · 四向开间与屋面',
                   '外立面开间是待核的窗口分组。图纸指明九层高体和两层裙部的平面关系，航拍与入口照约束做法。')
    design=[
        ('南／松园路主入口侧', 52, [3,6,9,12,15,18,21,24,27,30,33,36,39,42,45], (11,39), [13,22,33], [2,47], '宽阶、三圆柱、挑檐和退后门扇'),
        ('东／356 宿舍侧', 54, [7,10,13,16,19,22,25,28,31,34,37,40,43], (16,36), [18,26,34], [2,46], '沿弧东廊、独立辅梯、东侧场地最低'),
        ('北／359 松涛园侧', 52, [5,8,11,14,17,20,23,26,29,32,35,38,41,44,47], (40,49), [], [1,48], '外弧密窗、竖向墙肋及东西两端角体'),
        ('西／松园路转角侧', 54, [8,11,14,17,20,23,26,29,32,35,38,41,44], (9,27), [], [3,45], '可辨弧翼叠接、校道高侧勒脚和西梯核'),
    ]
    for index,(title,width,bays,porch,columns,cores,detail) in enumerate(design):
        row,col=index//2,index%2
        ax=fig.add_axes([.065+col*.365,.575-row*.405,.325,.302]); ax.set_xlim(0,width); ax.set_ylim(10,42.8)
        ax.set_aspect('equal'); ax.set_facecolor('#fff'); ax.grid(axis='y',color='#e8eef0')
        ax.set_title(title,fontsize=13,color=INK,weight='bold',loc='left',pad=9)
        ax.set_xticks([]); ax.set_yticks([12.58,16.38,20,25.64,31.28,36.92,39.74]); ax.tick_params(labelsize=7,colors=GRAY)
        first,last=min(bays)-1.8,max(bays)+1.8
        ax.add_patch(Rectangle((first,11.9),last-first,28.6,fc='#f4f6f7',ec=INK,lw=1.15,zorder=2))
        for z in [q['floor_z_m'] for q in note['levels'][2:]]:
            ax.plot([first,last],[z,z],c='#7b8d99',lw=.8,zorder=3)
            for x in bays:
                ax.add_patch(Rectangle((x-.84,z+.67),1.68,1.26,facecolor='#d8e6eb',edgecolor=GRAY,lw=.53,zorder=4))
        for x in cores:
            ax.add_patch(Rectangle((x,12.05),3.3,28.9,fc='#e5e5ec',ec=PURPLE,lw=.75,zorder=6))
            for z in [q['floor_z_m'] for q in note['levels'][1:]]:
                ax.plot([x+1,x+1],[z+.65,z+1.75],c=PURPLE,lw=.62,zorder=7)
        ax.add_patch(Rectangle((porch[0],12.58),porch[1]-porch[0],7.4,fc='#f9ead7',ec=GOLD,lw=1,zorder=5))
        ax.add_patch(Rectangle((porch[0]-.65,16.13),porch[1]-porch[0]+1.3,.43,fc='#e2c9a7',ec=GOLD,lw=.55,zorder=7))
        for x in columns:
            ax.add_patch(Rectangle((x-.26,12.58),.52,7.5,fc='#d4b695',ec=GOLD,lw=.45,zorder=8))
        ax.plot([0,width],[12.05,12.05],c='#879676',lw=1.3,zorder=8)
        ax.text(.5,-.11,detail,ha='center',va='top',transform=ax.transAxes,color=GRAY,fontsize=8)
    ax=fig.add_axes([.805,.20,.16,.60]); ax.set_aspect('equal'); ax.axis('off'); ax.autoscale_view()
    outline(ax,Polygon(forms['high_ring'].exterior.coords),INK,'#edf0f2',z=6)
    outline(ax,Polygon(forms['high_ring'].interiors[0].coords),TEAL,'#d5e9ed',lw=1.7,z=8)
    outline(ax,forms['east_portico'],GOLD,'#f1e2ce',z=4)
    outline(ax,forms['south_portico'],GOLD,'#f1e2ce',z=4)
    ax.set_xlim(430,490); ax.set_ylim(249,312)
    ax.text(.5,.93,'屋面分段',ha='center',transform=ax.transAxes,color=INK,fontsize=13,weight='bold')
    ax.text(.5,-.15,'三弧屋面、内院低屋面\n局部楼梯／电梯出屋面',ha='center',transform=ax.transAxes,color=GRAY,fontsize=8)
    fig.text(.067,.052,'材料以白模表达。重点表现竖向墙肋、阳台进深、板边线脚、柱脚和檐底、门窗凹进及各端的独立收口。',fontsize=10,color=GRAY)
    save(fig,'03_四向与屋面草图.png')


def sections(forms, note, feature, xy, z_at):
    fig=new_figure((13.5,10.5),'春晖园 353 栋 · 竖向和接地关系',
                   '剖过中央低跨与两侧高体。现场看点是南入口楼板、东侧低场地、开敞内院和沿院宿舍通行。')
    setups=[
        ('A—A  西—东过中院剖',xy([310,1370]),xy([1020,1370])),
        ('B—B  松园路／南入口剖',xy([625,1680]),xy([605,1270])),
    ]
    table={}
    for index,(title,p,q) in enumerate(setups):
        ax=fig.add_axes([.08,.55-index*.425,.79,.30]); ax.set_facecolor('white')
        center=LineString([p,q]); metres=center.length
        ticks=np.linspace(0,metres,200); values=[z_at(center.interpolate(t).coords[0]) for t in ticks]
        if any(v is None for v in values):
            raise ValueError(f'{title} leaves frozen terrain input')
        zs=np.asarray(values); ax.fill_between(ticks,9,zs,color='#e8edde'); ax.plot(ticks,zs,ls='--',lw=1.3,c='#5c7b58',label='冻结地形')
        first=note['levels'][0]['floor_z_m']
        footprint=center.intersection(forms['skirt_wall'])
        for run in list(footprint.geoms) if hasattr(footprint,'geoms') else [footprint]:
            if run.geom_type=='LineString' and not run.is_empty:
                left,right=sorted(center.project(Point(v)) for v in (run.coords[0],run.coords[-1]))
                at=(ticks>=left)&(ticks<=right)
                ax.fill_between(ticks[at],zs[at]-.08,first,color='#ccd0c6',zorder=2,alpha=.87)
        for geom,top,color,edge in [(forms['skirt_wall'],note['roof']['court_deck_z_m'],'#f3e7d6',GOLD),(forms['high_ring'],note['roof']['high_slab_z_m'],'#eef2f7',INK)]:
            found=center.intersection(geom)
            for part in list(found.geoms) if hasattr(found,'geoms') else [found]:
                if part.is_empty or part.geom_type!='LineString':continue
                s0,s1=sorted(center.project(Point(xy0)) for xy0 in (part.coords[0],part.coords[-1]))
                ax.add_patch(Rectangle((s0,note['levels'][0]['floor_z_m']),s1-s0,top-note['levels'][0]['floor_z_m'],fc=color,ec=edge,lw=1.2,zorder=3))
                for lev in note['levels'][1:]:
                    z=lev['floor_z_m']
                    if z<top:
                        ax.plot([s0,s1],[z,z],color=edge,lw=.75,zorder=4)
        if index:
            foot_t=center.project(Point(feature['main_south_first_tread'])); door_t=center.project(Point(feature['main_south_door']))
            foot=note['grade']['south_forecourt_z_m']; finish=note['levels'][0]['floor_z_m']
            ax.plot([max(0,foot_t-5),foot_t],[foot,foot],color=GOLD,lw=2.0,zorder=7)
            ax.step(np.linspace(foot_t,door_t,5),np.linspace(foot,finish,5),where='post',color=GOLD,lw=2.0,zorder=7)
            ax.annotate('高侧路面进入主入口\n局部台阶和前坪整形',xy=(foot_t,foot),xytext=(2,18),fontsize=8,color=GOLD,
                        arrowprops={'arrowstyle':'-','color':GOLD})
        old=center.intersection(forms['frozen'])
        for item in list(old.geoms) if hasattr(old, 'geoms') else [old]:
            if item.geom_type=='LineString' and not item.is_empty:
                lx,rx=sorted(center.project(Point(v)) for v in (item.coords[0],item.coords[-1]))
                ax.plot([lx,rx],[37.6575,37.6575],c='#b7743d',lw=1.2,ls=(0,(3,2)),zorder=7)
        ax.set_ylim(10,42.1); ax.set_xlim(0,metres); ax.set_title(title,loc='left',weight='bold',color=INK,fontsize=13)
        ax.set_xlabel('剖线距离（m）',fontsize=9,color=GRAY); ax.set_ylabel('项目显示 Z（m）',fontsize=9,color=GRAY)
        ax.tick_params(labelsize=8,colors=GRAY); ax.grid(axis='y',lw=.5,alpha=.6)
        for level in note['levels']:
            z=level['floor_z_m']; ax.text(metres*1.013,z, f"{level['id']}  {z:.2f}",va='center',fontsize=7.2,color=BLUE)
        ax.text(metres*1.013,note['roof']['high_slab_z_m'],'高屋面 39.74',va='center',fontsize=7.2,color=INK)
        ax.legend(loc='upper right',frameon=False,fontsize=8)
        table[title]={'endpoint_xy':[p.round(4).tolist(),q.round(4).tolist()],
                       'frozen_terrain_z_range_m':[round(float(zs.min()),4),round(float(zs.max()),4)],
                       'frozen_profile_m':[[round(float(x),3),round(float(z),3)] for x,z in zip(ticks[::5],zs[::5])]}
    fig.text(.08,.04,'围蔽图的广州城建高程保留为来源口径。图示各层 Z 及前坪改动属于工程推定，待保存场地网格复核。',fontsize=9,color=GRAY)
    save(fig,'04_竖向与接地剖面.png')
    return table


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('campus_input_dir',type=Path)
    args=cli.parse_args()
    campus_path=args.campus_input_dir/'campus_input.json'; terrain_path=args.campus_input_dir/'terrain_input.json.gz'
    campus=coordinates(campus_path); note=coordinates(HERE/'草图量读输入.json')
    xy,fit=registration(note,campus); z_at=surface_lookup(terrain_path)
    forms={'frozen':shape(campus['frozen_plan']),
           'high_ring':Polygon(xy(note['high_ring_pdf']['outer']),[xy(note['high_ring_pdf']['court'])]),
           'skirt_wall':Polygon(xy(note['lower_rooms_envelope_pdf'])),
           'south_portico':Polygon(xy(note['south_portico_pdf'])),
           'east_portico':Polygon(xy(note['east_portico_pdf'])),
           '357_low_context':Polygon(xy(note['outline_357_low_pdf'])),
           '357_three_floor_context':Polygon(xy(note['outline_357_three_floor_pdf']))}
    raw_overlap=forms['skirt_wall'].intersection(forms['357_low_context']).area
    for key in ('high_ring','skirt_wall'):
        forms[key]=forms[key].difference(forms['357_low_context'])
    for key,form in forms.items():
        if form.geom_type!='Polygon' or not form.is_valid:
            raise ValueError(f'Invalid review outline {key}: {form.wkt}')
    feature={key:xy(uv) for key,uv in note['features_pdf'].items()}
    columns={key:xy(uv) for key,uv in note['columns_pdf'].items()}
    site_plan(campus,forms,feature,columns); hall_panels(forms,feature,xy)
    facade_panels(forms,note); section_profiles=sections(forms,note,feature,xy,z_at)
    local={key:{'xy':point.round(4).tolist(),'frozen_z':round(z_at(point),4)} for key,point in feature.items()}
    data={'status':note['status'],'review_revision':note['revision'],'part_id':campus['part_id'],'entity_id':campus['entity_id'],
          'geometry_revision':campus['geometry_revision'],'coordinate_system':campus['coordinates'],'pdf_registration':fit,
          'input_sha256':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (campus_path,terrain_path)},
          'polygons':{key:{'outer':np.array(form.exterior.coords).round(4).tolist(),
                           'holes':[np.array(ring.coords).round(4).tolist() for ring in form.interiors],
                           'area_m2':round(form.area,3),'bounds_xy':np.round(form.bounds,4).tolist()}
                      for key,form in forms.items()},
          'high_frozen_ious':round(forms['high_ring'].intersection(forms['frozen']).area/forms['high_ring'].union(forms['frozen']).area,4),
          'relationship_353_357':{'raw_read_overlap_m2':round(raw_overlap,3),'candidate_clips_at_adjacent_outline':'shared edge working assumption','low_353_wall_to_357_m':round(forms['skirt_wall'].distance(forms['357_low_context']),3),
                                  'low_353_wall_overlap_357_m2':round(forms['skirt_wall'].intersection(forms['357_low_context']).area,3)},
          'features':local,'columns_xy':{key:pts.round(4).tolist() for key,pts in columns.items()},
          'section_profiles':section_profiles,'levels':note['levels'],'roof':note['roof'],'grade':note['grade']}
    (HERE/'开工草图坐标.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('353 file registration holdout:',[x['residual_m'] for x in fit['holdout']]); print('353/357 separation, m:',data['relationship_353_357']); print('High ring/frozen IoU:',data['high_frozen_ious'])


if __name__=='__main__':
    main()
