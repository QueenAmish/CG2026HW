"""Rebuild the maker report from the final saved-mesh audit and signature checks. No ledger updates."""
from position import *
from record import verify_old
import struct
def make():
 oldcount=verify_old()
 c=load('自检回读.json');r=load('保存版原位专项回读.json');j=load('保存版构件接合.json')
 cads=load('CAD原图量读.json');doors=load('contacts_R172.json')
 q=load('保存版测线.json');q1=load('与336追加复核.json')
 signed=load('相机参数.json');w=r['white'];a=r['appearance']
 assert c['passed']and c['required_views_verified']and q1['passed']and q1['part_count']==2
 assert signed['source_white_sha256']==w['sha256']==sha(HERE/'model.blend')==j['white_sha256']==q['model_sha256']
 assert signed['source_color_sha256']==a['sha256']==sha(HERE/'scene.blend')
 assert w['mesh_digest']==a['mesh_digest']and r['passed']
 assert not any(j[key]for key in ['boundary_edge_alerts','inverted_volume_alerts','unconnected_to_structure'])
 assert not q['route_shoulder_overlap']
 assert len(load('冻结输入只读核验.json'))==11
 v=r['visual_sweep'];sg=r['seat_grid'];wall=r['junction'];roof=r['roof'];surface=r['surface']
 keys=r['walk']['transverses'];walk=r['walk']['routes']
 image_info=[]
 for im in sorted((HERE/'visual').glob('*.png')):
  with im.open('rb')as fp:width,height=struct.unpack('>II',fp.read(24)[16:24])
  assert width>=700 and height>=480,im.name
  image_info.append(dict(file='visual/'+im.name,width=width,height=height,sha256=sha(im)))
 assert all((HERE/'visual'/f'{name}.png').is_file()for name in signed['views']if name not in ['above','eastern'])
 assert all((HERE/'visual'/f'首版_{name}.png').is_file()for name in signed['views']if name.startswith('compare_'))
 assert all((HERE/'visual'/f'彩色_{name}.png').is_file()for name in ['exterior','entry','gallery','eastern','above','interior'])
 text=f"""# 旧第二教学楼 · 实图复核 R2

[证据与取舍](资料与建模依据.md) · [原位对照](建造前骨架.png) · [详细网格回读](保存版原位专项回读.json) · [CAD 矢量记录](CAD原图量读.json)

## 新图改变的内容

保留首版全部原件，已按撤回清单重算 {oldcount} 个文件的 SHA256。围蔽方案对轮廓有约束，五座控制点配准的 RMS 约 {cads['RMS_m']:.2f} m。保留冻结身份，R2 选择 18.40 × 19.76 m 墙身和南面折角，将原场景用途限定为历史教学。门窗、上行方向、层高、柱廊立面、厅内陈设和实物色调都有推定成分。

| 观察 | R1 同机位 | R2 复核 | 修订 |
|---|---|---|---|
| 西侧 | [宽阶旧案](visual/首版_compare_entry.png) | [平行短阶](visual/compare_entry.png) | 沿西墙向北上七级，顶部折入厅内 |
| 东侧 | [板书外墙](visual/首版_compare_east.png) | [东门和六级](visual/compare_east.png) | 实门替代板书背景，保留侧采光 |
| 南侧 | [旧空隙](visual/首版_compare_link.png) | [四柱接廊](visual/compare_link.png) | 廊下接东西短阶，后端不穿入 336 |
| 北侧 | [旧出口](visual/首版_compare_north.png) | [北向实墙](visual/compare_north.png) | 撤销北门和旧径，端面高窗，北端布板书和双空调 |
| 室内 | [原讲台](visual/首版_compare_inside.png) | [重排后](visual/compare_inside.png) | 讲台转至北面，横向贯通东西两门 |

以上十幅按同一个 V01 相机位置分别打开首版和本版文件重拍。首版矩形与 CAD 在南北方向差异明显。北门原属首版推定，无门阶证据，通行记录已完全替换。

## 与 336 北墙的接边

从矢量底图量得南接体约 2.878 × 3.588 m。照搬拟合坐标会越过既有 336 北侧外壁，故把 050 的南廊主体板长收至 2.962 m，宽 2.876 m。上盖继续向南，在 336 实墙前收口。后缘按开敞廊设挡杆及排水收边，未开凿邻墙。

初查窗框端部时误将中轴判作实墙。保存后将 336 签名实网与 050 一并重开，按 25 mm 断面和洞缘二分查到正中窗宽 {wall['window_edges_x_m'][1]-wall['window_edges_x_m'][0]:.3f} m。撤销原窄舌，四柱外移，抬高廊盖与中部灯罩。两根后柱的内边距窗洞分别为 {wall['horizontal_margins_to_window_m'][0]*1000:.1f}、{wall['horizontal_margins_to_window_m'][1]*1000:.1f} mm，盖板底高出窗头 {wall['clearance_above_head_m']:.3f} m，后栏顶低于窗台 {wall['clearance_below_sill_m']:.3f} m。上方构造缝为 {wall['upper_joint_gap_m'][0]*1000:.1f}–{wall['upper_joint_gap_m'][1]*1000:.1f} mm。{wall['window_test_rays']} 条通过窗口的法向测试线没有击中廊体，实测相交三角对 {wall['triangle_overlaps']}。柱脚、柱帽、梁顶与盖板另核查四组上下承托。既有 336 北窗位置本身为数字展示推定。

[量读图](visual/336窗接点量读.png) · [廊内看中窗](visual/rear_pier.png) · [跨窗剖面](visual/gallery_section.png) · [实柱剖面](visual/gallery_postcut.png) · [廊盖](visual/gallery_roof.png) · [侧面](visual/gallery_columns.png) · [实测断面](336窗间墙逐线复核.json)

## 每一席至通道和幕面

重排后为 12 排，第一排 16 席，第 2 至 8 排各 20 席，后四排各 21 席，合计 {sg['count']} 席。两端最偏席移到后区，排中部以半个座距错开。座距 558 mm，排距 1,009 / 1,048 mm，桌面前缘至相邻椅背最小空带 {v['clearance_strip_min_m']:.3f} m。离纵道边最远 {v['to_aisle_edge_max_m']:.3f} m，至相邻通道中线最远 {v['to_aisle_center_max_m']:.3f} m。全部 {sg['footpads']} 块椅脚底板均直接对实楼板复核。沿排间离席带按七个高度反查到两侧通道，阻挡记录 {v['exit_road_failures']}。

第一轮 20 席前排最外端平偏约 64.25°。原直立显示器与话筒影响 59 个座位的幕面下沿采样。讲桌显示器改为台面斜嵌，收短鹅颈话筒并调高投影区域，再把首排外侧四席移到后区。以约 1.174 m 坐姿眼高检查，首排最大平偏 {v['front_max_offaxis_deg']:.1f}°、最大朝上仰角 {v['front_max_vertical_deg']:.1f}°。首排 {v['front_row_vision_samples']} 条、全厅 3,600 条静态视线无遮挡，投影镜头至 15 个幕面点畅通。画面边缘仍为斜视。以上测试不包含真实观众、活动讲员或使用时临时遮挡，不构成观影舒适度或疏散安全认证。

[席位与视线图](visual/240席通道与视线.png) · [240 席逐座 JSON](240席逐座量读.json) · [座椅](visual/seat.png) · [极端视角](visual/eye_front.png) · [讲桌](visual/console.png) · [横道](visual/cross_corridor.png) · [首层](visual/floor_L1.png)

## 路面到厅内

[接路数据](contacts_R172.json) 保留 W、E、S-W、S-E 四条 polyline_xyz，另列踏面中心、前沿两端和门槛。坐标为 V01 世界米。西侧两条路共用首段。西侧起点落在逸仙路铺面板缝与承托，沿建筑 X 轴西移 0.19 m、东移 0.04 m 均回读到花岗岩铺面，三点高度约 18.225、18.224、18.228 m。各门前踏面由本件提供。公共地坪保持原样，完整铺装和树冠避让由全图处理。南侧两条路径只至廊下，开敞方向和踏数均属推定。北檐下的 R17_CHM_FILL_0588_1158 与 R17_CHM_FILL_0585_1149 已报告总装。

| 路线 | 踏级 | 真实路面起点 Z | 阶下中心 Z | 门槛 Z | 首级横向实测升高 m |
|---|---:|---:|---:|---:|---:|
"""
 for entry,stance in zip(doors['paths'],surface['steps']):
  text+=f"| {entry['id']} | {entry['steps_count']} | {entry['start_xyz'][2]:.3f} | {entry['end_xyz'][2]:.3f} | {entry['threshold_xyz'][2]:.3f} | {stance['first_cardinal_grade_rise_m'][0]:.3f}–{stance['first_cardinal_grade_rise_m'][1]:.3f} |\n"
 text+=f"""
四组踏面共 {sum(row['samples']for row in surface['steps'])} 个保存件支承点，最大踏面偏差 {max(z['top_delta_m']for z in surface['steps'])*1000:.2f} mm。每条公面抵达线按中心、各侧半幅及边界复核，详见 [保存版测线](保存版测线.json) 和 [四组踏步](visual/四阶纵断量读.png)。南廊东阶靠北端首级较浅，原有地表有横坡，未声称为无障碍入口。

全厅 13 条细化路线，沿中心与肩侧实测 {sum(u['samples'] for u in walk)} 个站点，最小头顶净空 {min(q['min_headroom_lower_bound_m'] for q in walk):.3f} m。两纵道最窄约 {min(q['minimum_cross_clear_m']for q in keys if q['zone'].endswith('.aisle')):.3f} m。西、东、南门框内的多层净宽分别约 {keys[-3]['minimum_cross_clear_m']:.3f}、{keys[-2]['minimum_cross_clear_m']:.3f}、{keys[-1]['minimum_cross_clear_m']:.3f} m。厅内前后席组之间的净带 {v['row_gap_m']:.3f} m，讲台前通道最窄 {keys[5]['minimum_cross_clear_m']:.3f} m。首层板下 {surface['slab_rays']} 点的地表低于板面 {surface['floor_to_surface_m'][0]:.3f}–{surface['floor_to_surface_m'][1]:.3f} m，沿脚线 {surface['toe_samples']} 点的收边相对地表高 {surface['upstand_m'][0]*1000:.1f}–{surface['upstand_m'][1]*1000:.1f} mm。

## 实体接合和版本

新建屋面按近南北向脊重放，主脊 Z {roof['ridge_z_m']:.3f} m，较冻结体量高 {roof['ridge_delta_to_frozen_m']:.3f} m。{roof['surface_rays']} 对射线核得底板厚约 172 mm。{roof['courses_and_pans']:,} 件瓦，8 榀桁架在东西墙顶共 {roof['truss_supports']} 处支承。8 台风扇的扫掠范围与相邻构件下界至少 {min(x['minimum_clearance_lower_bound_m']for x in r['fans']):.3f} m。运行[保存版构件接合](保存版构件接合.json)核对 {j['audited_meshes']} 份网格，仅计物件间接合，未连至结构的非座椅组件、开边、倒体积告警均为 0。

- [白模](model.blend) 含 Campus_Model，公共面参照和相机在集合外。SHA256 `{w['sha256']}`
- [入图库](scene.blend) 仅含 R172_Out_000050 与 R172_In_000050，原坐标，历史题字仍默认关闭。SHA256 `{a['sha256']}`
- 两版共 {w['instances']} 个实体、{w['materials']} 种材质，{w['vertices']:,} 个展开顶点和 {w['triangles']:,} 个三角面。按 component_id 逐一比对世界网格、面索引、角色、功能归属，两版摘要一致。
- [共享检查](自检回读.json) · [与 336 追加](与336追加复核.json) · [定位 GeoJSON](原位有效占地.geojson) · [冻结输入](冻结输入只读核验.json)。回读精度仅表示工程一致性。制作方未代替主审登记验收。
- [外观](visual/彩色_exterior.png) · [西门](visual/彩色_entry.png) · [室内](visual/彩色_interior.png) · [东侧](visual/彩色_eastern.png) · [接廊](visual/彩色_gallery.png) · [接廊补光](visual/彩色_接廊转入.png) · [屋顶](visual/彩色_above.png)。场地为公共三角面简化色，未附总装树冠和后续材料。补光图为检查收边临时加灯，未写入保存网格。

## 复建

在本目录，Blender 5.2.3、系统 Python 3.13。字模用工作站楷体或后备字库，仅实体网格入库。原 R17 正式输入在位时直接附加 336 实网。独立运行可用 R171.window.json.gz 和 R171.336.north.json.gz 同签名检查裁片。下列为 PowerShell 复验入口。

```powershell
$bl = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P build.py
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P readback.py -P junctions.py -P measure_sections.py
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P render.py -- white
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P render.py -- color
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P gallery_probe.py
python -B draw_sections.py
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P ../../共享/check_model.py -- . --output 自检回读.json
& $bl -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P ../../共享/check_link.py -- . ../../批次14/000043_数学楼 --output 与336追加复核.json
```

完整工作站可另运行 render.py -- before，以同坐标相机读首版，复现首版对照。重新取证时依次运行 survey_cad.py、plan.py、prebuild.py、record.py、site_io.py，需原公告 PDF、首版封存清单、全图公面和相邻 336、系统 Python 的 PyMuPDF、NumPy、Shapely、Pillow。仅留来源和量读结果，不向公开包写入原始图、私有取证和测试帧。
"""
 (HERE/'模型交付与复核.md').write_text(text,encoding='utf8')
 files=sorted(q for q in HERE.iterdir()if q.is_file() and q.name not in ('制作方锁件.sha256','制作方交接.json') and '主审'not in q.name)
 manifest={p.name:sha(p)for p in files}
 write('制作方交接.json',dict(**ID,version=REV,name='旧第二教学楼 · 单厅 · 实图修订',building_number=None,cad_label='336 / 1956 / B',state='maker_checked',
    requires_independent_review=True,deliverables=manifest,active_mesh_sha256=w['mesh_digest'],same_geometry=True,original_ground_sha256=SURFACE,assembly=load('model.json')['scene_library'],
    images=image_info,summary=dict(scope='仅制作方回读，主审状态以台账为准',sha256_white=w['sha256'],sha256_appearance=a['sha256'],seats=sg['count'],junction=wall)))
 allfiles=files+[HERE/'制作方交接.json']+sorted((HERE/'visual').glob('*.png'))
 (HERE/'制作方锁件.sha256').write_text(''.join(f'{sha(p)}  {p.relative_to(HERE).as_posix()}\n'for p in allfiles),encoding='utf8')
 print('signed',len(allfiles),'images',len(image_info),'old',oldcount)
if __name__=='__main__':make()

