"""Reconcile reopened measurements, view records, source evidence and the frozen site contract.
Only maker-side reports are written. The main review and shared queue are separate.
"""
from reference import *
from shapely.geometry import Polygon,shape
from shapely.ops import nearest_points
from collections import Counter
from PIL import Image
import datetime
GROUP=HERE/'组验'
FILES=HERE/'只读复核'
N=(87,100,112)
revision='B27-MG-R3'
detail={
 87:[
  ('西南转角','ALBUM CAD','L1.Window.FrontGallery、L2.Window.SideGallery','历史相片右段的两座拱窗、低窗与图上 F3 东翼相互定位。左段为西折廊，两层正交，楼下平头、楼上弧顶。木框与低栏后面保留可见纵深，竖向分片及栏高推定。','corner_SW'),
  ('穿花腰带','ALBUM','L1.Gallery.Caps','两向水平线脚在转角收住。四叶花心、竖隔、柱头和下档分开。花内可见内凹底板，未把背后的承重梁作开口。图中花叶只够辨认总体节奏。','waist'),
  ('东端','ALBUM CAD','L1.Window.EastPair、L2.Window.EastPair、B1.Window.Low.S','首层双拱、二楼两直窗、下方低窗组。压顶和厚墙内券为实体。窗铰、低窗分格与侧墙采光列按层位推定。','arches'),
  ('屋面','ALBUM ORTHO','Roof.Hipped.Tiles、Roof.Low.Return','四坡檐背连续，斜脊归中，两个小气楼有落座、百叶和小山花。单层西附屋低檐贴主墙。屋脊坡比与百叶层数推定。','section_lantern'),
  ('西附屋吊灯','CAD DES','Roof.Low.Return、L1.A.Pendant','原檐底板高于墙头和灯盘 21 mm，本次把下皮接至 22.498 m。封边三角的起点取坡底与压顶的实际交点。','annex_joint'),
  ('入口','CAD R17','Site.Step.N、Site.Step.S、L1.Door.InnerGallery.02','北侧转向梯、南侧短梯各七级，按实面确定高差。南面平开门后保留廊道，内推拉双扇在墙前错开，净开检查覆盖两层。','threshold'),
  ('室内','DEPT DES','L1.E.Table、L1.E.Relief、B1.B.Survey','地理类研讨用途由活动线索推定，每层会商桌配十椅、书架和带底座的两丘等高分层教具。模型不指称实有藏品。半地下沿低窗使用矮柜，另把通高档案架放在内隔墙前。','relief')],
 100:[
  ('北侧栏廊','ALBUM','Site.Terrace.Airwell、Site.Terrace.Balusters','按同物照左半部的底座，只设两扇短竖窗，实体窗井与主墙分开。短窗尺寸 0.869 × 1.114 m。窗间留砌体，侧边石带转回低翼。','balusters'),
  ('东端及三联','ALBUM','L1.Window.East.01、L2.Window.East.01、L1.Window.Front.05、Roof.Stone.Eastern','近端两地上层各一樘拱窗，北面中央大窗与两窄侧窗的中心 x 取 2.084、3.404、4.724 m。主扇净洞约 1.476 m，拱眉沿券面二次出挑。东端地下三个独立低窗按落坡推定。','triptych'),
  ('门廊','ALBUM ORTHO','Site.Penn.GablePorch、Site.Step.N','影中双砖柱承木梁、斜撑、三角山花和短坡盖。上阶从西侧坡地转入，栏杆与平台保持在踏面外沿。主门朝向按同址北坡两处突窗推定。','porch'),
  ('屋脊','ALBUM ORTHO','Roof.Penn.Roof、Roof.Stack.-1、Roof.Stack.1','主屋面沿两烟囱各留宽 0.764 m、进深 0.712 m 实口。脊、瓦垄及横条在基座处断开，四周有泛水。砌体落至屋架基座，烟道通气能力和内部管线待核。','section_stack'),
  ('老虎窗','ALBUM ORTHO','Roof.Dormer.0、Roof.Dormer.1','北坡两处独立截断，向上支承四格窗、侧封、上槛及短坡，侧封贴合两处斜坡底面。两翼檐口较低。没有据此补作可住的阁层。','section_dormer'),
  ('西北墙脚','R17 BEND','Site.Toe','外侧勒脚条沿 R17.2 最终短坡重新采样。调坡范围内局部地面比母面低约 0.15 m，修订只改变贴地条和参考地形。现行门阶、墙芯和接路点逐项复验。','wall_site'),
  ('室内','ALBUM DES','B1.NW.range_sink、B1.NE.washboard、L2.Wall.Washroom','按早期教师住宅场景推定铸铁炉、壶、壁搁架、木洗盆、卧室和餐桌。两处湿房分隔，卫生器具和灯具为尺度示意。二楼纵墙落在窗间实垛。没有声称还原 1914 年室内原物。','kitchen')],
 112:[
  ('两端收肩','CAD A21 B21','L1.Masonry.S、L1.Masonry.E.North、L1.Masonry.W.South','2021 图元 56574 标 1982 和 C4。长墙中段向南北凸出，端间退入，转折处有短侧墙。南北房间及窗位按居住与湿区要求独立推定。','corner_SW'),
  ('北入口','CAD STAFF R17','Site.Step.N、L1.Stair.Bands、L1.Door.N.04','北长面中部入口。三阶、护栏、门扇、薄板雨篷、斜撑、信箱和候选楼号牌均为实体。牌式、户数与邮箱数量未有同物特写。','entrance'),
  ('南向生活面','B21 ORTHO DES','L1.South.Sunshade、L1.Window.S.02、L1.OutdoorAC.W.Living','长排窗用跨窗遮阳板、低栏片、各扇窗台和转角雨水管区分层带。空调外机落在托臂上，回管接墙。实际风格、颜色和机器位置待核。','south'),
  ('屋顶','CAD B21 ORTHO','R.RoofPlate、Stair.Continuous、R.Stepped.Parapet','四住层之外单设可到达检修层，梯亭开侧门，梯井端有上口护栏，屋面保留收肩女儿墙和通气帽。亭高与设备数量为推定。','section_head'),
  ('室内','STAFF RES DES','L1.WL.couch、L1.WT.laundry、L1.EK.kitchen','按两户生活空间配置卧床、餐饮、空调、灶台与洗涤。西卫洗面台后移至门扇扫掠范围外，两边浴室各有带水管的洗衣设备。实际户内隔断、家具、住户信息和开放权限未确认。','bath')
 ]}
notes={
 87:'复核中发现北门和南门室内视线相通，南线入户引道从 328 共用段转来。旧版查地窗口未包含共用路南端的若干采样点。本轮已扩大只读地形三角网的覆盖范围，保留原路点。撤去跨南门的低线脚，推拉扇改用墙前轨道，降低挡窗书柜，复核转角穿花连接与两侧入口防护。',
 100:'中断保存版已含北栏廊两扇短窗、地上东端每层一拱窗及三联拱眉。本轮重开查出二层纵墙背压拱窗，按窗间实垛重设两面内墙。另做烟囱穿屋面口、泛水、老虎窗侧封和脊瓦截断，补分湿房与历史用途陈设。总图短坡定案后，沿西北角重新按实际新面放样 88 mm 宽的勒脚外沿，主体、基座与门阶维持同坐标。',
 112:'旧西卫台盆边缘侵入检查路线，移至门后更深的直墙处。补两户洗衣设备、屋面梯井栏和端部立管接头。保留原来的收肩轮廓、入口及全部标高，室内正视移到打开门扇之后。'}
def pairwise(d):
 results={}
 for n in N:
  k=str(n);poly=Polygon(d[k]['hull'])
  nearby=[]
  for j,g in d.items():
   if j==k:continue
   p=Polygon(g['hull']);a,b=nearest_points(poly,p)
   nearby.append(dict(school=g['school'],part_id=g['part_id'],separation_m=poly.distance(p),own_xy=list(a.coords[0]),neighbour_xy=list(b.coords[0])))
  results[k]=sorted(nearby,key=lambda r:r['separation_m'])
 assert min(p['separation_m']for row in results.values() for p in row)>0
 return results
def references(n):
 h=root(n);ev=read(h/'evidence.json');model=read(h/'model.json')
 points=read(FILES/'331与327图纸量读.json')
 ev['display_revision']=revision
 ev['review_scope']=[dict(item=t,sources=src.split(),mesh_ids_or_prefixes=[model['scene']+'.'+x for x in ids.split('、')],state='inferred',note=note,image='visual/'+im+'.png')for t,src,ids,note,im in detail[n]]
 ev['changes']=notes[n];ev['interiors']=model['rooms']
 ev['fabrication']=dict(state='inferred',main_handrail=model['scene']+'.Stair.Continuous',
    fabrication_report='细杆实网复验.json',notes='各层踏高和平台不同。按实际梯段轴线放样连续圆弧，栏杆支承件开鞍口，方立条落入上下承槛。管径及连接样式为推定。')
 if n!=100:
  raw=points['plans'][str(n)]
  ev['CAD_alignment']=dict(source_sha256=points['source_sha256'],drawing=raw['drawing'],rms_m=points['rms_m'],cad_centre=raw['cad_center'],old_centre=raw['old_center'],cad_minus_old_m=raw['delta_center'],
    scope='图纸自身局部尺寸用于约束进退。建筑位置、轴线以 V01 占址和已定入口为准，不以五点粗配准的绝对值平移。')
 if n==100:
  ev['orientation_note']='校史影像取北立面为候选，即拍摄者在楼北略偏东，镜头朝南略偏西。CAD 页面在东排之前截断。'
  ev['scope'][1]=ev['scope'][1].replace('以同址卫星北坡两处突窗推定照片朝北','以同址卫星北坡两处突窗推定所摄立面向北，摄影机大致朝南')
 save(h/'evidence.json',ev)
 src=(h/'资料与建模依据.md').read_text(encoding='utf8').split('## 本轮补充核查')[0].strip()
 src=src.replace('以同址卫星北坡两处突窗推定照片朝北','以同址卫星北坡两处突窗推定所摄立面向北，摄影机大致朝南')
 txt=[x for x in src.splitlines()];levels={v['id']:v for v in model['levels']}
 for i,line in enumerate(txt):
  for k,row in levels.items():
   if line.startswith('- '+k+' 取'):
    names=[r['name']for r in model['rooms']if r['level']==k and r['use']!='circulation']
    txt[i]=f'- {k} 取 {row["floor_z_m"]:.3f} m。'+('、'.join(names)or'屋顶检修到达层')+'。'
 txt.extend(['','## 本轮补充核查','',notes[n],''])
 if n!=100:
  p=ev['CAD_alignment'];x,y=p['cad_minus_old_m']
  txt.extend([f'2021 年原图第 1 页图元 {p["drawing"]}。局部轮廓用于确定退台和开间。沿用五点配准后，图纸包络中心相对 V01 冻结中心的东、北分量为 {x:+.3f}、{y:+.3f} m，控制点均方根误差 {p["rms_m"]:.3f} m。原位方案保留冻结轴向、现行占址和入口。图纸数值和楼位偏差单列，未改基准。',''])
 else:txt.extend([ev['orientation_note'],''])
 for row in ev['review_scope']:
  txt.extend([f'### {row["item"]}','',row['note'],'',f'证据索引 {"、".join(row["sources"])}。构件或构件前缀 '+ '、'.join('`'+t+'`'for t in row['mesh_ids_or_prefixes'])+f'。[同版复核图]({row["image"]})',''])
 txt.extend(['### 细杆修订','',ev['fabrication']['notes']+' [同一转角内外面](visual/rail_in.png) 与 [另一侧](visual/rail_out.png) 对照，检查量见 [细杆实网复验](细杆实网复验.json)。',''])
 if n==87:txt.extend(['二层楼梯口内门开向厅内。旧向试摆会碰到贯通扶手，改向后逐扇复验。',''])
 (h/'资料与建模依据.md').write_text('\n'.join(txt),encoding='utf8')
def images(n):
 h=root(n);wm=sha(h/'model.blend');pbr=sha(h/'scene.blend')
 views=read(h/'视图机位.json');before=read(h/'visual/before/视图机位.json');colors=read(h/'材质近景机位.json')
 prior=read(h/'visual/prepipe/视图机位.json')
 assert views['white_sha256']==wm==colors['white_sha256'] and colors['scene_sha256']==pbr
 assert all(views['views'][k]==v for k,v in before['views'].items())
 table={}
 assert all(views['views'][k]==v for k,v in prior['views'].items())
 for folder,v,stamp,ext in [('white',views,wm,'.png'),('comparison',before,before['white_sha256'],'.png'),('prepipe',prior,prior['white_sha256'],'.png'),('colour',colors,pbr,'.jpg')]:
  for key,camera in v['views'].items():
   path=h/'visual'/('before'if folder=='comparison'else'prepipe'if folder=='prepipe'else'')/(('PBR_'if folder=='colour'else'')+key+ext)
   with Image.open(path)as im:
    assert im.width>=700 and im.height>=480
    im.load();lo,hi=im.convert('L').getextrema()
    assert hi-lo>24
   sig=sha(path)
   if folder=='colour':assert sig==camera['sha256']
   table[path.relative_to(h).as_posix()]=dict(kind=folder,source=stamp,sha256=sig,width=im.width,height=im.height)
 files=[z for z in (h/'visual').rglob('*') if z.suffix in ('.jpg','.png')]
 assert len(files)==len(table)
 save(h/'图像与保存版.json',table)
 return dict(Counter(v['kind']for v in table.values()))

def joints_report(n):
 home=root(n);fine=read(home/'细杆实网复验.json');plate=read(home/'门扇与节点实网.json')
 assert fine['passed'] and plate['passed']
 assert fine['model_sha256']==sha(home/'model.blend')==plate['model_sha256']
 assert fine['library_sha256']==sha(home/'scene.blend')
 sockets=fine['fixed_ends'];dose=fine['square_end_seats'];rim=fine['saddles']
 mitres=[row for row in fine['elbows']if row[1]=='mitre']
 counts=fine['fittings']
 drawings=['# '+str(SCHOOL[n])+' 栋 · 金属细杆、木扶手与栏板支承','',
 '主杆、设备管路及栏杆均以可编辑实体网格检查。本轮由保存版重开后读取面、边和顶点，按构件内的索引再次定位转角。尺寸用于项目显示，不作为建筑安全评定。','',
 '## 检查结果','',
 '| 部位 | 已保存几何 | 独立复验 |','|---|---|---|',
 f'| 连续管件 | {fine["sweeps"]} 段，含 {counts.get("closed-hoop",0)} 个闭环 | 对每段的所有边计数，开放边、非流形边及额外内端盘为零 |',
 f'| 转角 | {len(fine["elbows"])-len(mitres)} 个弧弯，{len(mitres)} 个斜切 | 共用截面，检查曲率换向、管径和斜切平面 |',
 f'| 横杆与柱 | {len(rim)} 个鞍口，{fine["saddle_samples"]:,} 个口缘顶点 | 逐顶点到实际承管表面最大 {fine["maximum_saddle_distance_m"]*1000:.3f} mm，口缘均咬入受管近侧 |',
 f'| 方支杆 | {len(dose)//2} 根，每端中心和靠四角取点 | {fine["square_end_sample_count"]} 次反测，最小入座 {min(t[2]for t in dose)*1000:.2f} mm |',
 f'| 固定端 | {len(sockets)} 个端座 | 最小轴向入座 {min(t[2]for t in sockets)*1000:.2f} mm。另有 {len(fine["rounded_ends"])} 个自由端收圆 |',
 f'| 外梯脚座 | {sum(len(t)for t in plate["guard_shoes"].values())} 个 | 座底至实际台阶最大差 {max(max(t)for t in plate["guard_shoes"].values())*1000:.3f} mm |','',
 '## 工艺与照片核对','',
 '内梯从起步段到最高平台采用一条连续扶手。每段转角由前后轴线的两条切线和圆弧控制，转角内外共用环形剖面。扶手弯曲处没有叠放圆柱或额外封口。入口扶手在坡顶接水平返回段，靠墙端下弯落座。横杆根据立管半径及交角切出鞍口，端缘带微小焊根。设插座的支杆伸入横槛或底板，在软件内逐端反查接触深度。','',
 '抽查口径为该版明确登记的管段、支杆和端座。瓦垄、花叶以及织物不作受力管段计数。铸花闭环单独验证环面拓扑，固定花枝的起末点由近景检查。手动核对如下。','',
 '| 位置 | 第一面 | 对向或放大 |','|---|---|---|',
 '| 外梯与平台交接 | [外侧](visual/rail_out.png) | [内侧](visual/rail_in.png) |',
 '| 半层回转 | [梯段侧](visual/return_1.png) | [平台侧](visual/return_2.png) |',
 '| 管壁及接柱 | [内圆角](visual/rail_turn.png) | [鞍口](visual/rail_weld.png) |',
 '| 栏杆承槛 | [第一面](visual/balcony_1.png) | [第二面](visual/balcony_2.png) |',
 '| 设备弯头 | [左前](visual/faucet_1.png) | [右前](visual/faucet_2.png) |']
 if n==100:drawings.append('| 炉管斜切 | [长边](visual/stove_elbow.png) | [短边](visual/stove_joint.png) |')
 if n==112:drawings.append('| 外机与支架 | [风扇](visual/external_device.png) | [回管](visual/ac_bracket.png) |')
 drawings.extend(['','### 同机位修订对照','',
  '| 专项前 | 当前保存版 |','|---|---|',
  '| ![旧外梯](visual/prepipe/rail_out.png) | ![外梯连续弯头](visual/rail_out.png) |',
  '| ![旧转角](visual/prepipe/rail_turn.png) | ![半层回弯](visual/rail_turn.png) |',
  '| ![旧接柱](visual/prepipe/rail_weld.png) | ![横杆鞍口](visual/rail_weld.png) |',
  '| ![旧水嘴](visual/prepipe/faucet_1.png) | ![弯管与端座](visual/faucet_1.png) |','',
  '专项前的 [外梯](visual/prepipe/rail_out.png)、[回转](visual/prepipe/rail_turn.png)、[横杆](visual/prepipe/rail_weld.png)、[龙头](visual/prepipe/faucet_1.png) 和 [栏片](visual/prepipe/balcony_1.png) 保持同一相机参数，便于和上表复核。前版存档仅保留在本机。','',
  '单件结果见 [细杆实网复验](细杆实网复验.json)。三维索引位于 [模型清单](model.json) 的 `fittings` 和 `stanchions`，交接件与门扇复测在 [门扇与节点](门扇与节点实网.json)。',''])
 (home/'细杆与接头.md').write_text('\n'.join(drawings),encoding='utf8')
 return fine
def report(n,group,distances):
 home=root(n);references(n);info=read(home/'model.json');stats=images(n);m=read(home/'共享自检.json');land=read(home/'保存版原位复核.json')
 joints=read(home/'门扇与节点实网.json');fine=joints_report(n);after=read(home/'补地后全边与首级.json')
 g=group['buildings'][str(n)];white=sha(home/'model.blend');color=sha(home/'scene.blend')
 assert white==m['white_sha256']==land['white_sha256']==joints['model_sha256']==after['model_sha256']
 assert color==land['scene_sha256']==g['sha256']==after['scene_sha256']
 assert all(v['passed']for v in (m,land,joints,fine,after,group)) and land['geometry_equal']
 contacts=read(home/'contacts_R172.json');inputs=read(HERE/'原位公面依据.json')['checks'][f'{n:06d}']
 assert inputs['contact']==sha(home/'contacts_R172.json')and inputs['outline']==sha(home/'原位有效占地.geojson')
 if 'cut'in inputs:assert inputs['cut']==sha(home/'地下层墙芯裁地.geojson')
 time=[json.loads(line) for line in (HERE/'用时.jsonl').read_text(encoding='utf8').splitlines()if line.strip()]
 costs=Counter()
 for row in time:
  if row['part']==n:costs[row['stage']]+=row['seconds']
 nearby=distances[str(n)][0]
 paths={k:v for k,v in group['approach'].items()if k.startswith(f'{n:06d}')}
 rooms=[v for v in info['rooms']if v['use']!='circulation']
 assert len(rooms)==len(joints['room_targets'])
 features=read(home/'正立面与屋面实测.json')
 assert features['passed'] and features['scene_sha256']==color
 summary=dict(display=revision,part_id=info['part_id'],entity_id=info['entity_id'],geometry_revision=info['geometry_revision'],school=SCHOOL[n],
  status='maker_verified_review_separate',model_sha256=white,scene_sha256=color,collections=g['collections'],
  levels=m['levels'],functional_rooms=len(rooms),fixtures=m['physical_room_fixtures'],meshes=m['components'],clear_routes=len(joints['connected_routes']),
  base_geometry_identity=land['geometry_equal'],min_throat_m=land['minimum_door_clear_m'],min_head_m=land['lowest_overhead_m'],
  closed_to_open_states=31,leaves=len(joints['doors']),survey_sites=after['survey']['station_count'],foot_max_error_m=after['survey']['max_abs_m'],
  peak_roof_m=land['highest_actual_roof_vertex_m'],images=stats,input_references=inputs,contact_thresholds={p['id']:p['threshold_xyz']for p in contacts['paths']},
  adjacent=nearby,attendance_sec={k:round(v,3)for k,v in costs.items()},source_record='evidence.json',maker_verifications=['共享自检.json','正立面与屋面实测.json','保存版原位复核.json','门扇与节点实网.json','细杆实网复验.json','补地后全边与首级.json','图像与保存版.json'])
 save(home/'制作方交接.json',summary)
 text=[f'# {SCHOOL[n]} 栋　{info["school_name"].replace("328栋","")}　制作与复验','',
  f'本次交制作方复验版 {revision}，主审独立复核并登记。保留冻结部件 `{info["part_id"]}` 和原始修订标识。','',
  '[几何白模](model.blend)　[材质库](scene.blend)　[取证依据](资料与建模依据.md)　[细杆与接头](细杆与接头.md)　[复现步骤](../magang-neighbours/制作与组验.md)','',
  '![原位外观](visual/exterior.png)','',
  '## 核对与修订','',notes[n],'',
  '四向图沿本栋局部长短轴正射。方向由 V01 原点回读，非正南北的墙面按同栋本地朝向命名。正射在最前方构件外保留地形实剖线，线下阴影是读图辅助。每层均在楼面上 1.228 m 平剖。机位、环境光和临时剖切均不进入入图库。','',
  '| 核对项 | 保存版结果 |','|---|---|',
  f'| 几何 | {m["components"]} 个可编辑构件，内外两库逐件顶点、面索引与变换相同。{m["control_point_count"]} 个控制点最大差 {m["maximum_world_roundtrip_m"]:.6f} m |',
  f'| 住用与设备 | {m["levels"]} 个建模层位，{len(rooms)} 间功能房，{m["physical_room_fixtures"]} 组有房间 ID 的实体陈设。逐层核实家具设备与门扇 |',
  f'| 通达 | {len(joints["connected_routes"])} 条路线连接主门和全部房间目标，{m["path_stations"]} 个脚面站，{land["clear_route_samples"]:,} 个净高点。最小抽样净高 {land["lowest_overhead_m"]:.3f} m |',
  f'| 门窗 | {land["door_count"]} 樘门，{len(joints["doors"])} 扇各试 31 个开合位置，最小通口抽样 {land["minimum_door_clear_m"]:.3f} m。{land["window_count"]} 组墙窗实洞检查未见中线封堵 |',
  f'| 交接 | {joints["masonry_head_and_base"]["contacts"]} 处墙顶或墙底与板面交接。{fine["saddle_seams"]} 个鞍口与 {len(fine["square_end_seats"])} 个方杆端面复核 |',
  f'| 屋面 | {joints["roof_coverage"]["tested"]:,} 条垂线，无裸露通孔。最高网格点 {land["highest_actual_roof_vertex_m"]:.3f} m |',
  f'| 接地 | {after["survey"]["station_count"]:,} 处外沿三列成对量读，最大差 {after["survey"]["max_abs_m"]:.5f} m。室外踏面 {land["door_steps"]} 处抽样，最大差 {land["step_maximum_z_error_m"]:.6f} m |',
  f'| 邻接 | 片内三栋和批次 25 六栋邻楼原位追加。最近的 {nearby["school"]} 栋与本栋外壳投影凸包之间 {nearby["separation_m"]:.3f} m，包含挑檐和台阶 |','',
  f'本栋另外由实际入图库在 {len(features["primary_masonry"])} 条立面水平线上逐 2 mm 取样，复核 {len(features["nodes"])} 处转角或屋面关系。见 [实测逐项记录](正立面与屋面实测.json)。','',
  '## 路与首级','',
  '![原位控制及接合剖面](轮廓与坡脚.png)','',
  '| 入户线 | 原地走向长度 m | 方案最小宽 m | 纵断面最大坡度 | 首级高差范围 m | 含两侧检查点 |','|---|---:|---:|---:|---:|---:|']
 for a in after['entrances']:
  q=paths[f'{n:06d}-'+a['entry']];low,high=a['first_rise_m']
  text.append(f'| {a["entry"]} | {q["total_span"]:.3f} | {q["effective_span_in_plan_m"]:.3f} | {100*q["controller_max_slope"]:.2f}% | {low:.4f}–{high:.4f} | {q["geometry_samples"]} |')
 if n==100:
  b=after['before'];text.extend(['',f'旧外沿投到修坡后的新面，最不利下空 {-b["min_embed_m"]*1000:.2f} mm。修订阶段只改外缘勒脚，其他 {b["identical_other_components"]} 件保留原几何。细杆专项后再次逐项核对基床、外沿及门阶，沿线最小埋深 {after["survey"]["min_embed_m"]*1000:.2f} mm。高差从首级踏鼻外 12 mm 的实铺面算起，19 列全部复验。'])
 text.extend(['','入口线与铺装表面采用 R17.2 总装数据。上表坡度取总装对应中心纵断面标记，横向踏面和支承由本轮独立射线检查。通行路线是模型内空间验证，现场通行权限、具体设备型号和室内用途分配仍待核。','',
  '## 按图查看','',
  '[南](visual/south.png)　[东](visual/east.png)　[北](visual/north.png)　[西](visual/west.png)　[入口](visual/entrance.png)　[墙脚](visual/wall_site.png)　[屋面](visual/roof.png)　[顶视](visual/roof_top.png)　[剖切](visual/section.png)　[室内](visual/interior.png)　[陈设](visual/furniture.png)','',
  '　'.join(f'[{p["id"]} 平剖](visual/floor_{p["id"]}.png)'for p in info['levels']),'',
  '　'.join(f'[{p.stem}](visual/{p.name})'for p in sorted((home/'visual').glob('PBR_*.jpg'))),'',
  '重开旧版按当前参数补拍。[本轮修订前](visual/before/exterior.png) 与 [修订后](visual/exterior.png) 为同机位。[视图签名](图像与保存版.json) 区分了正式白模、正式色库及两次旧版对照。','',
  '## 文件核验','',
  '　'.join('['+p[:-5]+']('+p+')'for p in summary['maker_verifications']),'',
  '白模 SHA-256　`'+white+'`','', '入图库 SHA-256　`'+color+'`',''])
 (home/'制作与复验.md').write_text('\n'.join(text),encoding='utf8')
 files=[p for p in home.rglob('*')if p.is_file()and p.suffix in ('.json','.blend','.npz','.py','.geojson','.png','.md','.jpg')and not p.name.startswith('主审')]
 (home/'制作方锁件.sha256').write_text(''.join(sha(p)+'  '+p.relative_to(home).as_posix()+'\n'for p in sorted(files)),encoding='utf8')
 return summary

def overview():
 group=read(GROUP/'三栋与六邻楼同坐标回读.json');links=read(HERE/'同坐标追加.json')
 assert links['passed'] and group['passed'] and len(group['buildings'])==9
 dist=pairwise(group['buildings']);save(GROUP/'邻栋凸包最短线.json',dist)
 text=['# 马岗顶相邻三栋　原位制作与复验','',
 '本片采用 V01 平移后的 EPSG:32649 米制坐标，东 X、北 Y、上 Z，标高按项目 EGM2008 显示。提交单栋制作方记录供主审复核，分片程序不登记接受状态。','',
 '![组内及相邻六栋原位顶视](组验/C_top.jpg)','',
 '## 单栋成果','',
 '| 楼号 | 依据与修订 | 建模层位 | 功能房 | 陈设组 | 实网构件 | 细杆鞍口 | 末次复验 |','|---|---|---:|---:|---:|---:|---:|---|']
 rows={}
 types=Counter()
 for n in N:
  h=root(n);base='../'+h.name.replace(' ','%20')
  record=report(n,group,dist);rows[n]=record;types.update(record['images'])
  fine=read(h/'细杆实网复验.json');asset=SCHOOL[n]
  text.append(f'| [{asset}]({base}/制作与复验.md) | [证据]({base}/资料与建模依据.md) · [接头]({base}/细杆与接头.md) | {record["levels"]} | {record["functional_rooms"]} | {record["fixtures"]} | {record["meshes"]} | {fine["saddle_seams"]} | [签名]({base}/制作方锁件.sha256) |')
 sources=read(HERE/'原位公面依据.json');bend=sources['bend329'];nsteps=sum(v['geometry_samples']for v in group['approach'].values())
 summ=dict(white=types['white'],colour=types['colour'],prior_geometry=types['comparison'],prior_fittings=types['prepipe'])
 text.extend(['',
  f'正式视图包括 {summ["white"]} 张中性白模、{summ["colour"]} 张 Cycles 材质图。另留 {summ["prior_geometry"]} 张中断保存版对照及 {summ["prior_fittings"]} 张细杆修订前对照。相机与同版文件指纹逐图写入单栋记录。','',
  '### 骨架和推定范围','',
  '- 332 惠师礼屋按 2021 图元 56597 分单层西附屋、双层中段和带半地下的东翼。校史照识别敞廊、上下弧直开间、腰带、双气楼。学术办公和研讨布局为推定。北转梯与南短梯均走到各房间，西附屋原 21 mm 檐底缝由调整附屋顶板底面封合。',
  '- 329 威林宾屋位于施工图截边之外。以同物老照片和同点屋面判断北侧长栏廊、低窗、贯穿屋面的双烟囱和两组四格老虎窗。早期教师住宅用途下补足炉具、盥洗与家具，朝向、层高及背面仍属推定。',
  '- 328 教工住宅按图元 56574 及 1982、C4 标注建造。短肩墙、四住层与屋面检修口分别控制，窗列、户型和设备按居住用途补全。',
  '- 三座建筑各自脚本定义轮廓、开间、梯井和房间。共享模块只作几何运算与门窗、柜、椅、洗面台、扶手和设备单件。每个房间有独立构件索引和路点，设备型号与真实户内布置待核。','',
  '### 原位核对','',
  f'读取母地形指纹 `{sources["public_source"]}` 的现场窗口，329 另用短坡终版替换四张原始三角面。两处地下裁地止于原墙芯。各楼入户、有效占地和裁地文件的原始指纹未变，见 [公共面输入](原位公面依据.json)。','',
  f'329 的末转弯控制断面纵坡峰值从 {bend["from_peak"]*100:.2f}% 调为 {bend["to_peak"]*100:.2f}%。本片读取这版公共面，重算外沿踢脚高度。既有调整涉及挖方显示 {sources["grade329"]["cut_m3"]:.3f} m³、填方显示 {sources["grade329"]["fill_m3"]:.3f} m³。该量仅描述总图显示修坡。','',
  f'同一场景追加三栋与 053 至 058 六栋，回读 {group["object_ids"]:,} 个构件 ID。四条入户线按中线和两侧 0.448 m 共 {nsteps:,} 处查地面与净空，未发现缺面或主体遮挡。每个首级另以踏鼻为基准宽向取 19 列，前后共 9 处。不能由此确认真实通行权。','',
  '组验图采用现场公共面窗口、地面接缝与建筑实网。图面边界是窗口裁断。组验没有加载树冠或全图灯光，便于读清建筑与台阶。','',
  '| 检查 | 同一视角 |','|---|---|',
  '| 航拍 07:12 拟合 | [冻结体量](组验/A_match0712.jpg) · [提交版](组验/B_match0712.jpg) |',
  '| 东南俯视 | [冻结体量](组验/A_mass.jpg) · [提交版](组验/B_mass.jpg) |',
  '| 原位道路 | [332 与 328 共用段](组验/D_shared.jpg) · [329 末转弯](组验/E_turn.jpg) |',
  '| 铺地至首级 | [332 北](组验/F_87_N.jpg) · [332 南](组验/F_87_S.jpg) · [329](组验/F_100_N.jpg) · [328](组验/F_112_N.jpg) |','',
  '[同坐标追加](同坐标追加.json)　[六邻楼与实铺路线](组验/三栋与六邻楼同坐标回读.json)　[邻栋最短线](组验/邻栋凸包最短线.json)　[冻结输入](冻结输入复核.json)','',
  '### 单独的邻栋资料复核','',
  '批次 25 的 331 和 327 只读，旧楼和台账均未改写。图纸 56571、56575 南侧外挑和北侧退台与旧实面存在偏差。几何投影不能直接认定阳台用途或逐层分格。见 [读图及差值](只读复核/读图及差值.md) 和 [原位路网](只读复核/2021原位红线和路网.geojson)。','',
  '## 复现','',
  '在本片文件夹复制到独立工作副本后使用下述入口。默认处理三栋，命令末尾可加单栋部件尾号，独立重开时始终关闭脚本自动执行。复建依赖同级单栋的资料和三角面文件。原始 CAD 和同物照片只在工作站保留。','',
  '```powershell',
  "$blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'",
  "$flags = @('-b','-t','2','--factory-startup','--disable-autoexec','--python-exit-code','1')",
  '& $blender @flags -P run.py -- build',
  '& $blender @flags -P run.py -- white,formal,joints,finecheck',
  '& $blender @flags -P run.py -- color',
  '```','',
  '在完整工程中，`python -B context172.py` 由本片已存 R17 面片及总装数据取得联合查地窗口，再按上面的标记用 Blender 的 `-P seams172.py`、`-P group_check.py` 和 `-P run.py -- link` 及 `-P bays.py` 各自重开。首件前后对照需要本机的上轮封存件，使用 `-P run.py -- before,prepipe`。单栋原有的 `build332.py`、`build329.py` 和 `build328.py` 也可单独运行。','',
  '若需从源图重取，完整工程可运行 `python -B cad_check.py --extract`，随后 `python -B profiles.py` 输出单栋测线图。`python -B handoff.py` 最终核对图片来源和指纹，需前述封存对照、邻栋及联合回读均已就绪。请保留统一坐标，不要给链接集合另加位移。','',
  '## 时间范围和交付边界','',
  '上轮中断前没有可核对的分项工时记录。此次续做从 2026-12-20 01:22 UTC 开始，阶段按运行进程计时，包含重做。表格不能当作人员工时，建楼前的史料整理和人工核对未混入机器用时。','',
  '| 楼号 | 累计生成 s | 中性渲染与对照 s | 材质渲染 s | 单栋检查 s |','|---|---:|---:|---:|---:|'])
 for n,r in rows.items():
  t=r['attendance_sec'];acc=lambda keys:sum(t.get(k,0.)for k in keys.split())
  text.append(f'| {SCHOOL[n]} | {acc("build"):.1f} | {acc("white before retake prepipe fine"):.1f} | {acc("color"):.1f} | {acc("audit joints formal finecheck"):.1f} |')
 text.extend(['','[过程计时](用时.jsonl) 对应本机实际运行记录。上轮原件、私有实拍照片和原 CAD 均不列入公开交付。制作方未签主审，也未变更统一台账。',''])
 (HERE/'制作与组验.md').write_text('\n'.join(text),encoding='utf8')
 save(HERE/'三栋锁件与接合.json',dict(display=revision,view_totals=summ,items=rows,group_sha256=sha(GROUP/'三栋与六邻楼同坐标回读.json'),approach_rays=nsteps,
   current_runs=True,principal_review_separate=True))
 print('locked',summ)
if __name__=='__main__':overview()
