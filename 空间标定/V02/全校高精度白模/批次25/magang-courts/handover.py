"""Verify fingerprints, summarize the final library checks and produce the slice hand-off."""
from reference import *
import shapely as sh
from collections import Counter
import runpy
data=read(HERE/'原位色库及近邻网格.json');ctx=read(HERE/'context.json')
treepath=R17/'全图推进/乔冠与场地过渡/现行实例树位.npz';meta=read(treepath.with_suffix('.json'))
assert meta['environment_sha256']==data['scene_sha256']==ctx['source_sha256'] and meta['data_sha256']==sha(treepath)
trees=np.load(treepath);arr=trees['plants']
xy=sh.points(arr[:,:2]);canopy=sh.points(arr[:,:2]+arr[:,5:])
geos={int(k):sh.Polygon(v['hull'])for k,v in data['buildings'].items()}
out=[];counts=Counter()
header="""# 马岗顶教工楼分片交接

## 最终库

六栋均按冻结中心原位制作。查阅单栋目录的 model.blend 白模或直接追加 scene.blend 的 R172_Out_000xxx 和 R172_In_000xxx。两者均无额外位移。本记录供主审查阅，未自行改动台账、公共地形、既有邻栋和冻结输入。

| 部件 | 校号 | 住层 | 构件 | 功能房 | 设施或家具组 | 门洞 | 住层和梯亭窗洞 | 脚线对 | 入口门槛 Z |
|---|---|---|---|---|---|---|---|---|---|
"""
changes={
 53:'北门牌按室外朝向翻正；东户通道退回梯后墙端；更正窗侧信箱、厨房吊柜、面层及空调位置。加座垫放样、分扇滑轨、折帘、书架、灯、踢脚和插座。按小空间重排镜头。',
 54:'北面工作廊和南角卧室阳台独立开门，东卧往阳台的路线先越过门扇再转向。低信箱与窗框、服务晒架与东门已错开。',
 55:'西偏楼梯和西南凸台分开处理。放高东厅双窗及台下外机，移开支架和台基。南面餐桌椅与电视矮柜分别落地，屋面小间门上保留过梁。',
 56:'正面窄开口、南向两厅和北面两端工作廊分设。西北卧房缩回帘轨，复查最低侧台基、东向切片、北面五级门阶两端。',
 57:'东部低屋有短架棚和两段晒廊。复核入口双立柱及分隔屏。书桌与折帘退开，扩展原公面查读区至延长的支路起点。',
 58:'首层落在北侧高处，按东南坡逐段收石基，八个通气洞贯穿基座。另加十道扶壁、九处梁下独基及分格承梁，结合全域穿入实测与近景剖面核对。'}
for n in range(53,59):
 p=root(n);s=Site(n)
 m=read(p/'model.json');a=read(p/'独立网格复验.json');v=read(p/'共享自检.json');c=read(p/'contacts_R172.json');b=data['buildings'][str(n)];imgs=read(p/'视图机位.json')
 assert a['status']=='pass'and a['profiles_equal']and v['passed']and v['required_views_verified']
 assert a['scene_sha256']==sha(p/'scene.blend')==b['sha']and a['model_sha256']==sha(p/'model.blend')==imgs['white_sha256']
 assert len(imgs['views'])==len(list((p/'visual').glob('*.png')))
 assert all((p/'visual'/(name+'.png')).is_file()for name in imgs['views'])
 assert m['part_id']==a['part_id']==v['part_id']==c['part_id']
 assert c['source_sha']==data['scene_sha256']
 rooms=[r for r in m['rooms']if r['use']!='circulation'];nr=len(rooms)
 assert all(r['fixture_ids']for r in rooms)
 assert all(r['level']+'.'+r['id'].split('.')[-1] in {path['id']for path in m['paths']}for r in rooms)
 poly=geos[n];line=sh.LineString([pt[:2]for pt in m['approach']])
 clear=sh.distance(poly,xy);check=sh.distance(poly,canopy)-arr[:,3]
 clearance=sh.distance(line,xy)
 walls={str(k):round(poly.distance(u),5)for k,u in geos.items()if k!=n}
 paths={str(k):round(line.distance(u),5)for k,u in geos.items()if k!=n}
 assert min(walls.values())>0 and min(paths.values())>.55 and min(clearance)>.60
 caution=[dict(tree=str(trees['id'][i]),form=str(trees['form'][i]),radius_overlap_estimate_m=round(float(-check[i]),4),center_xyz=arr[i,:3].tolist())for i in np.where(check<.00)[0]]
 card=dict(school=SCHOOL[n],id=m['part_id'],library=str(p.relative_to(BATCH)/'scene.blend'),contact_file=str(p.relative_to(BATCH)/'contacts_R172.json'),
   scene_sha256=b['sha'],white_sha256=a['model_sha256'],geometry_equal=a['profiles_equal'],controls=b['controls'],check_link_delta=b['readback_error_m'],
   road_xyz=c['road_xyz'],toe_xyz=c['toe_left_center_right_xyz'][1],door_xyz=c['threshold_xyz'],route_distance_m=line.length,
   shell_hull_distances_m=walls,path_to_other_hulls_m=paths,path_to_tree_point_min_m=round(float(min(clearance)),4),hull_to_tree_point_min_m=round(float(min(clear)),4),crown_candidates=caution)
 left,right=min(c['first_rise_range_m']),max(c['first_rise_range_m'])
 # Independent 65-point front support profile in addition to the left, centre and right post checks.
 coords=np.asarray(c['toe_left_center_right_xyz'])
 edge=np.linspace(coords[0],coords[2],65)
 grade=[s.z(*s.loc(*q[:2]))for q in edge]
 heights=np.subtract(c['treads'][0]['center_xyz'][2],grade)
 card['front_edge_profile_m']=[round(float(d),6)for d in heights]
 out.append(card)
 snap=dict(components=v['components'],rooms=nr,furniture=v['physical_room_fixtures'],levels=len(m['levels'])-1,controls=v['control_point_count'],doors=a['doorway_checks'],windows=a['window_checks'],public_pairs=a['face_pairs'],interior_floor_probes=a['interior_floor_checks'],walking_samples=v['path_stations'],side_rays=v['path_clearance_rays'],headroom=a['overhead_checks'],views=len(imgs['views']))
 counts.update(snap)
 header+=f"| {n:06d} | {s.school} | {snap['levels']} | {v['components']} | {nr} | {snap['furniture']} | {snap['doors']} | {snap['windows']} | {a['face_pairs']} | {c['threshold_xyz'][2]:.3f} |\n"
 notes=f"""# {s.school} 栋制作自检

## 范围与修订

{changes[n]} 现场用途来源及推定界限见 [资料与建模依据](资料与建模依据.md)。没有可核对的住户现状室内图。各住层、房间配置及楼梯细部为显示推定。

禁自动脚本从终稿重开。白模 [model.blend](model.blend) 与全图 [scene.blend](scene.blend) 逐对象的网格顶点、面环、面起点及矩阵相符。色库外部 {a['exterior_count']} 个和内部 {a['interior_count']} 个 Mesh，支持原位追加，无地表副本、外链贴图或镜头。白模中供诊断的公共面及旧邻栋另放在参照集合，未进入 Campus_Model。

- 共享检验实读 {v['control_point_count']} 个实体点，最大回读误差 {v['maximum_world_roundtrip_m']:.8f} m。全组同坐标追加另见分片目录。
- 建模 {snap['levels']} 个住层和 1 个屋顶检修层。{nr} 间功能房分别有进门路线，共 {snap['furniture']} 组实体家具或设施。共享脚底采样 {v['path_stations']} 次，双高横向通行射线 {v['path_clearance_rays']} 条，逐点最大支承差 {v['max_support_difference_m']:.6f} m。额外检查头顶净空 {a['overhead_checks']} 条，样本最小 {a['minimum_overhead']:.3f} m。
- {a['doorway_checks']} 处户门、房间门、出入口及阳台门，沿墙深多断面读取通道最窄间隙 {a['doorway_clear_min']:.3f} m。{a['window_checks']} 处外窗及梯亭窗单独对主体墙发射穿过洞心的法向射线，核实左右、上下收口及厚度。测量属于工程一致性，不用作建筑规范或通行权判断。
- 公面至勒脚沿四边 {a['face_pairs']} 对，勒脚顶相对公面 {min(a['foot_top_above_surface_m']):.3f}–{max(a['foot_top_above_surface_m']):.3f} m。门阶表面 {a['exterior_step_points']} 处，最大高差 {a['max_nosing_z_error']:.5f} m。起步前缘左中右升高依次 {a['first_rise'][0]:.3f}、{a['first_rise'][1]:.3f}、{a['first_rise'][2]:.3f} m，另沿整宽取 65 点为 {min(heights):.3f}–{max(heights):.3f} m。门前短径由全图另处理，未另铺地坪。
- 首层下实面网格抽样 {a['interior_floor_checks']} 点，板面至地面范围 {a['min_floor_clearance_over_ground']:.3f}–{a['max_floor_clearance_over_ground']:.3f} m，未发现穿入。外墙、阳台及门阶在内的全外壳凸包与最近邻栋保守净距 {min(walls.values()):.3f} m。路线中心至其它建筑凸包 {min(paths.values()):.3f} m以上。读取既有 5421 个树点，路线中心最近树点 {min(clearance):.3f} m，树冠投影近似需总装查证 {len(caution)} 处。
"""
 if n==58:
  notes+=f"""
东南坡脚。外肋和内基底面向上复查 {len(a['rib_foundations'])} 处，最小嵌入 {min(u[2]for u in a['rib_foundations']):.3f} m。8 个基础通气口逐一从格栅间隙检查通透。北门首阶较浅并有横坡，未擅改公共坡面。参见 [角部](visual/slope_corner.png)、[石基](visual/slope_SE.png)、[坡面贯墙剖](visual/slope_cut.png)、[梁下支承](visual/base_pier.png)。
"""
 notes+=f"""
## 复查入口

- [共享机检](共享自检.json) · [两库独立回读](独立网格复验.json) · [门前接合](contacts_R172.json) · [白模机位](视图机位.json)
- [室外](visual/exterior.png) · [门阶](visual/wall_site.png) · [室内](visual/interior.png) · [层间](visual/landing.png) · [剖面](visual/section.png) · [屋面](visual/roof.png)
- 逐栋回看了四向、转角、入户、分层平面、屋顶、厨卫和书卧样间。影像对位及后续模型限制见分片组验。全图材料实渲中只以简化色显示原公面，树木与入户道路由全图装配负责。
- 单栋脚本和同批 magang-courts 目录一起保留。复建命令、软件和依赖见分片说明。
"""
 (p/'制作与复验.md').write_text(notes,encoding='utf8')
 m['review_state']='self_checked_awaiting_lead';m['review_records']=['共享自检.json','独立网格复验.json','制作与复验.md']
 save(p/'model.json',m)
top=dict(state='awaiting_lead',scope='R17.2',surface_sha256=ctx['source_sha256'],upward_ground_records=sha(HERE/'context.npz'),frozen_inputs_count=len(read(HERE/'冻结输入复核.json')),checks=dict(counts),
  group_clearance_rays=data['approach_occupancy_rays'],notes='同坐标回读误差不等于实测精度。树冠按平面圆包络预警，未声称实枝穿墙。公共步面保持不变。',libraries=out)
save(HERE/'六栋交接实录.json',top)
header+=f"""
住层共 {counts['levels']} 层，功能房共 {counts['rooms']} 个，入图库按 {counts['components']} 个实体对象逐一核对。工作站回看 {counts['views']} 张白模图和六张着色近景。

## 复验与分工

- [六栋交接实录](六栋交接实录.json) 包含最终文件 SHA256、入口控制、65点整宽门阶剖线和冠幅候选。冠幅圆与外壳投影相交仅作候选，需全图在树下判读。四个近邻旧体量和两座已建高模均未改动。
- [六栋追加](六栋同坐标追加.json) 与 [原位色库及近邻](原位色库及近邻网格.json) 分别对应白模、着色库。前者由共享 check_link.py 生成，后者重读六个入图库、278/290高模、082/087/100/112及046保存体量，在同坐标执行 {data['approach_occupancy_rays']} 条路面向上占用测试。几何间距使用全外壳世界顶点投影的凸包，属于保守值。
- [原位旧体量](组验/A01_0712.jpg) · [北侧同帧拟合](组验/B01_0712.jpg) · [东南修订前](组验/A02_SSE.jpg) · [东南修订后](组验/B02_SSE.jpg) · [北侧轴测](组验/C01_NW.jpg) · [顶视](组验/C02_Top.jpg)。使用原始公面局部裁片，裁边和邻楼体量仅作定位。分片组图隐去树冠并使用诊断底色，非校园精修展示图。
- 支路接入由全图处理，门阶和附着部件由本片提供。中央路口的327、326、325共用道路起点，326、325前3个路径点基本重合。323北门第一踏浅且存在横坡。未经证实的门位、层数、房间、用途细分、设备与修缮年份保留推定。
- 运行共享 update_review.py --verify-frozen 核对 11 项输入，[校验结果](冻结输入复核.json)。未签署主审回读和 accepted_white_model。

## 复建与工具

本地 Python 需要 numpy、shapely、Pillow、pyproj，拟合另需 scipy。Blender 5.2.3 自带 numpy。常规复建保留六个楼目录和 magang-courts 目录，置于同个批次下，保留上层共享检验脚本。check_room.py 从保存版独立回读，fit_check.py 是候选交叠筛查工具，需人工剔除管线入墙、桌面陈设落座等合法接触。组验另依赖 R17 正式地表索引和近邻实网格。

```text
python site_map.py
python evidence.py 53 54 55 56 57 58
blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P run.py -- 53 54 55 56 57 58 build
blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P run.py -- 53 54 55 56 57 58 audit render check pbr
blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P group_audit.py
```

已有 context.json 与 context.npz 足以在不重提原公面的情况下复建，site_map.py 用于审计来源。运行 handover.py 前需先由共享脚本在此目录更新六栋同坐标追加.json 和冻结输入复核.json。航片研究中间件及私有帧不随公开包分发。

各栋单独定义主体、开间、窗洞、层高、隔墙、走廊和室内陈设，用 craft.py 组织网格，用 openings.py 生成单扇窗、户门、阳台和外机，用 support.py 在公面落脚并按单栋真实参数放样梯段，用 roofing.py 完成梯亭、排水与薄盖，interiors.py 和 placement.py 只生成单件并记录功能归属。shades.py 将相同几何按白模和材质两种库输出。模型不含外链图像。

## 工时

2026-12-15 UTC 分片连续作业约 68 分钟。按时间段估计，首轮取证、现状定位与初审约12分钟，首件程序、建模与复验约20分钟，其余五座资料、设计、建模约22分钟，返工与视图检查约9分钟，同坐标追加与交接约5分钟。部分渲染与编辑重叠，不能视为独立CPU耗时；尚未按主审通过数计算均值。
"""
(HERE/'马岗顶分片制作与复验.md').write_text(header,encoding='utf8')
print(dict(counts))

