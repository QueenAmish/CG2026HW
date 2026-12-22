from record199 import basis9
from views199 import *
from atlas199 import launch,files
from map199 import map_scene
import tempfile,hashlib,zipfile,shutil
def certify():
 sig=sha(M9);assert sha(M8)==s198
 for k in ['林下独立复验','总图独立回读','启动脚本切换','细部实面复核','室内漫游核验','同机位与图像','窗洞内外及接校道复测']:
    assert check9(k)['sha']==sig,k
 a=check9('林下独立复验');p=a['plants'];d=a['drain'];cross=check9('细部实面复核');sc=check9('总图独立回读');sw=check9('启动脚本切换')
 assert not any(sc[k]for k in ('missing','unpacked','crossings','tree_routes','library','legacy_footprints_in_access','no_nodes','retained_old'))
 assert not any(r[2]for r in sc['walk']+cross['roads']+cross['paving'])
 assert all(r['miss']==0 for r in sc['apron'])and not any(q['high']for q in check9('窗洞内外及接校道复测')['windows'])
 assert not any(p0['bad']for p0 in check9('坡道实面抽查')) and not any(t['fail']for t in check9('室内漫游核验')['trips'])
 assert len(sw['routes'])==len(cross['roads'])==29 and sw['restore']and sw['walk_unchanged'] and sw['panel_script']==sha(R9/'全区取景.py')
 assert all(q['best']and q['best'][0]<.03 for q in cross['contacts'])and not cross['intersections']
 assert a['cameras']==108 and a['baseline']==read8('几何指纹回验')['expected']
 assert not d['bad']and d['tiles']==64 and min(d['sections'])>0
 assert all(r[2]=='soil'and r[3]<.03 for r in d['moved'])
 assert p['tests']==check9('林下落点')['total']and not p['failed']and p['max_offset']<.03 and p['min_clear']>.39
 assert a['field']['image_sha']==check9('表层生长与墙脚')['grid']
 assert len(check9('同机位与图像')['checks'])==17 and check9('离线页面')['passes'] and sig==check9('离线页面')['scene']
 for u in sc['bodies'].values():
    assert u['error_m']<.01 and not any(u[k] for k in ['blockers','missing_paths','absent_feet','missing_fixtures','indoor_ground_high','terrain_through_walk'])
 r=dict(sha=sig,base=s198,contacts=len(cross['contacts']),cameras=108,walks=len(sw['routes']),indoor=sum(b['paths']for b in sc['bodies'].values()),max_control_mm=max(b['error_m']for b in sc['bodies'].values())*1e3,meters=p['min_clear'],instances=p['tests'],tested_tiles=d['tiles'],moved=len(d['moved']),pictures=17,net_delta=M9.stat().st_size-M8.stat().st_size,anchor_mm=1000*p['max_offset'],low_sample_mm=1000*p['max_foot'],over=p['foot_over'],gap=p['outside'])
 save9('交付汇总',r);print(r,flush=True)
 return r
def publish():
 r=certify();live=basis9();map_scene()
 d=check9('林下独立复验')['drain'];q=check9('林下独立复验')['field']
 (R9/'打开说明.md').write_text(f"""# R19.9　中轴草坪片区

[浏览 17 处近景](林下对照.html) 或打开 [林下对照图](林下对照.png)、[散水及墙边](墙脚与路缘.png)、[步行视角](步行视角.png)、[机位定位](生境分布.svg)。

## 重点位置

- N02 护养院路牌前可切换「试作」和「新版」。比较内叶高度、侧向垂叶、裸土与路缘。
- N01 和 T03 为同一棵榕树的近、远两处。新生芽与碎屑在根脊之间错开。
- N04 检查希伦高屋墙根的两段散水。旧地被从石面穿出的试作保留在对应机位。
- N06 与 L08 是怀士堂长凳的两种观察高度。凳前踩踏程度按使用情境推定。
- 「提亮林下」对模型前后图同步使用屏幕显示提亮，不会改动照片或工程文件。N 系列及 T 系列是外部诊断视角。

## Blender 工程

工作站可直接打开「{M9.name}」，或运行「去中轴漫游.cmd」。使用 Blender 5.2.3 LTS。在三维视图按 N 进入「校园」。L 系列可在 108 个巡检机位中找到。选择 L 系列时使用单独曝光，退出定点观察后恢复校园日照。保存个人副本前建议先退出定点观察。在 Cycles 渲染视图查看着色和实体草叶的效果。

物件集合「中轴 · R19.9 林下与墙脚」含散水板和可编辑植株点集。原有两套草叶生成器与土草着色在原组件上修订。隐藏新增集合不能撤回地表着色与旧草丛移位，要看上一版请打开保留的 R19.8。没有改动冻结地形、建筑主体或道路标高。

## 保存版检查

- {live:,} 个低矮植株或小叶丛，{r['instances']-live:,} 个枯叶、断梗和碎屑落点。{len(q['outputs'])} 个参与土草输出的材质和 {len(q['instances'])} 路草叶实例使用同一张位置分布图。工程内置 {q['packed']} 幅图像，含新增非颜色数据图。
- 每个新增落点读取地表支承和朝向，落点标高最大偏差 {r['anchor_mm']:.2f} mm。各实例另取一个局部最低顶点复测，最大绝对差 {r['low_sample_mm']:.2f} mm，超过 30 mm 的样本 {r['over']} 个，范围外 {r['gap']} 个。植株允许根部浅埋，外缘叶片可以探到绿边外。检查不保证每片叶尖都不与相邻叶片重合。
- 新增实例按叶丛水平半径从路线采样线留出的最小距离约 {r['meters']:.2f} m。原有 29 条漫游和 177 条单栋通路均已复查。6 栋建筑共 51 个控制点，最大回读偏差 {r['max_control_mm']:.4f} mm。
- 北墙 64 块石板在中心点测高，另查 {len(d['sections'])} 条横断面。{r['moved']} 丛原地被整簇移位后的中心点回落到土层。抽检只覆盖指定位置和路线，现场尺度、磨损、物种与摆放均有推定。

[证据与取舍](资料与制作.md)　[布置记录](布置记录.csv)　[林下检查](核验/林下独立复验.json)　[建筑与路线](核验/总图独立回读.json)　[面板检查](核验/启动脚本切换.json)

轻量包仅含影像、图表与记录，不含工程和可执行文件。场地路网含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。
""",'utf8')
 src=R9/'复现脚本';src.mkdir(exist_ok=True)
 for f in [*D.glob('*199.py'),D/'复现流程199.md',D/'detail199.tpl']:
    if f.suffix=='.py':compile(f.read_text('utf8'),f.name,'exec')
    shutil.copyfile(f,src/f.name)
 hashes={p.relative_to(R9).as_posix():sha(p)for p in sorted(R9.rglob('*')) if p.is_file()and p.name!='SHA256SUMS.txt'}
 assert hashes[M9.name]==r['sha']
 (R9/'SHA256SUMS.txt').write_text(''.join(v+'  '+k+'\n'for k,v in hashes.items()),'utf8')
 allow={k:v for k,v in hashes.items()if not k.startswith('复现脚本/')and k.endswith(('.html','.png','.jpg','.svg','.md','.csv','.json'))}
 archive=D/'SYSU-R19.9-林下对照.zip';tmp=T9/'roll.zip'
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED)as z:
    for k,v in allow.items():
        if k.endswith(('.json','.html','.md','.csv','.svg')):
            text=(R9/k).read_text('utf-8-sig')
            assert not any(s in text for s in ['Users/','Users\\','UserData','授权令牌','root@','Authorization:','私有取证/']),k
        z.write(R9/k,k,zipfile.ZIP_STORED if k.endswith(('.png','.jpg'))else zipfile.ZIP_DEFLATED)
    z.writestr('SHA256SUMS.txt',''.join(v+'  '+k+'\n'for k,v in allow.items()))
 with zipfile.ZipFile(tmp)as z,tempfile.TemporaryDirectory(dir=T9)as path:
    assert z.testzip()is None and not any('..' in k or k.startswith('/')for k in z.namelist())
    z.extractall(path);folder=Path(path)
    for k,v in allow.items():assert sha(folder/k)==v
    page=folder/'林下对照.html';content=page.read_text('utf8')
    payload=json.JSONDecoder().raw_decode(content.split('const d=',1)[1])[0]
    launch(page,payload['shots'],payload['refs'],archive=True)
 if archive.exists():assert archive.is_file()and not archive.is_symlink() and archive.stat().st_nlink==1
 tmp.replace(archive);print('pack',len(hashes),len(allow),archive.stat().st_size,sha(archive),flush=True)
if __name__=='__main__':publish()
