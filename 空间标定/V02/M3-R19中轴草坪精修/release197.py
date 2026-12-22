from publish197 import *
from collections import Counter
import csv
def test_scene():
 sig=sha(target197)
 assert sha(target196)==basehash
 for name in ['总图独立回读','启动面板联测','最终相机核验','窗洞内外及接校道复测','室内漫游核验','细部实面复核']:
    assert sig==load197(name)['sha'],name
 qa=load197('细部实面复核')
 s=load197('总图独立回读');control=load197('启动面板联测')
 assert not any(s[q]for q in ['tree_routes','retained_old','crossings','no_nodes','missing','legacy_footprints_in_access','library','unpacked'])
 assert all(not row[2] for row in s['walk'])
 assert len(qa['roads'])==len(control['routes'])==29 and control['views']==108 and control['original_camera_restored']
 assert len(qa['objects'])==42 and not qa['intersections']
 assert all(not row[2] for row in qa['roads']+qa['paving'])
 assert all(a['best']and a['best'][0]<.03 for a in qa['contacts'])
 assert not any(t['fail']for t in load197('室内漫游核验')['trips'])
 assert all(not v['bad'] for v in load197('坡道实面抽查')) and all(v['high']==0 for v in load197('窗洞内外及接校道复测')['windows'])
 for b in s['bodies'].values():
    assert b['error_m']<.01 and not any(b[n]for n in ['blockers','missing_fixtures','terrain_through_walk','missing_paths','absent_feet','indoor_ground_high'])
 rows=load197('物件台账')
 stats=dict(sha=sig,old=basehash,by_group=dict(Counter(t['group']for t in rows)),meshes=len(qa['objects']),items=len(rows),net_delta=target197.stat().st_size-target196.stat().st_size,routes=len(qa['roads']),rays=sum(r[1]for r in qa['roads']),contact=len(qa['contacts']),peak_mm=max(q['best'][0]*1000 for q in qa['contacts']),slabs=sum(q[1]for q in qa['paving']),sweeps=sum(q['sweeps'] for q in rows))
 log197('交付统计',stats)
 with (root197/'物件位置.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['编号','分类','对象','模型东坐标 m','模型北坐标 m','原点标高 m','参照项','定位性质','登记组件','抽样位置数','最大取样间距 mm'])
    for t in rows:
        best=[a['best'][0]for a in qa['contacts']if a['id']==t['item']]
        w.writerow([t['item'],t['group'],t['title'],*np.round(t['origin'],4),t['ref'],'情境推定' if t['ref']in ('avenue','reading')else '同址参照，落位推定',' '.join(t['components']),len(best),round(max(best)*1000,3)if best else ''])
 (root197/'打开说明.md').write_text(f"""# 康乐园里的日常 · 中轴草坪 R19.7

从 [十二处生活近景](日常近景.html) 查看。选择前后滑动可以比 R19.6 与 R19.7。带现场依据的机位可切换照片，L01 至 L09 还可以对照中性白模。另有 [构件近看](构件近看.png)、[四处近景](四处近景.png) 与 [同机位前后](同机位对照.png)。图片包只供审阅，Blender 工程另存。

## 在 Blender 中查看

Windows 工作站可双击「去中轴漫游.cmd」，在三维视图按 N 打开「校园」，在全区定点观察下选 L01 至 L12。直接打开「{target197.name}」也能看全部网格，若手动启用面板请运行同目录「校园与入楼巡览.py」和「全区取景.py」。两个脚本也都内嵌在场景。已在 Blender 5.2.3 LTS 验证。

- 校医院一侧使用照片记录的临时布置。隐藏「日常 · 临时服务棚」可同时撤去棚、桌、椅和桌面物品。
- 其余几组为停车、接地、沿街设施、阅读与雨具、庭园管护。可单独隐藏情境物件。「接地」对应停车板与旧草场边界修改，若要恢复原地面请打开保留的 R19.6。
- 中轴以榕树下的车和零星落叶为主。树下留空，主草坪及纪念空间未摆放新设施。
- 核验图使用模型网格。按机位裁掉视野以外的远景、部分室内及植物实例，前后采用同一摄影参数。原版为 660 像素宽、4 次采样，新版为 930 像素宽、8 次采样。棚拍图仅单独照亮保存件，棚景没有写入校园。

## 覆盖范围

本轮增加 {stats['items']} 组对象、{stats['meshes']} 个网格、12 个细节机位，净增 {stats['net_delta']/1e6:.2f} MB。108 个巡检机位均可切换。保留旧地形基准、建筑模型、原有 96 个机位和 29 条路线。新硬铺只在马丁堂西面和 501 门侧，按已有地面逐块定高，剪除对应草层。

- {stats['rays']:,} 条垂直净空射线覆盖 9 条室外和 20 条入楼路线。对新增实体自脚面上方 35 毫米至 2.08 米检测，横向取 7 条线，室外各侧最多 48 厘米，入楼按原通行宽度缩窄。无拦路命中。不含自由漫游的所有可能路径。
- {stats['contact']} 个接触位置。对每处在中心、周边 8 个邻点向上探测可见承托表面，取最近实面距离，最大 {stats['peak_mm']:.2f} 毫米。埋入件在地表高度取水平双向射线。单独复核 {stats['slabs']} 块新铺板的中心点。接触位置抽检不能保证所有细杆、边角或每片落叶都无误。
- 新增物件按组检查实面相交，检查不含铺面、地面落叶和排水件。场地既有植物、老建筑及物件内装配按定点图核看，未穷举任意两个零件。纸张、篷布、植物叶片与挡泥板保留薄片几何。

[物件位置](物件位置.csv)　[现场资料与推定](资料与建模依据.md)　[接地和通行](核验/细部实面复核.json)　[总图复核](核验/总图独立回读.json)　[面板](核验/启动面板联测.json)

照片使用和日期详见资料页。场地沿用 R19.6 的 V01 坐标和项目高程。道路数据包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。此版本仅作校园场景展示，不用于实际导向。
""",'utf8')
 print(stats,flush=True)
def pack():
 test_scene()
 q=load197('阅览页测试');assert q['passed'] and q['source']==load197('交付统计')['sha']
 src=root197/'复现脚本';src.mkdir(exist_ok=True)
 for p in [*D.glob('*197.py'),D/'day197.tpl',D/'复现流程197.md']:
    if p.suffix=='.py':compile(p.read_text('utf8'),str(p),'exec')
    shutil.copyfile(p,src/p.name)
 idx=root197/'SHA256SUMS.txt'
 assets={p.relative_to(root197).as_posix():sha(p) for p in sorted(root197.rglob('*'))if p.is_file()and p!=idx}
 idx.write_text(''.join(v+'  '+k+'\n' for k,v in assets.items()),'utf8')
 book=D/'SYSU-R19.7-日常近景.zip';tmp=tmp197/'proof.zip'
 slim={k:v for k,v in assets.items()if not k.startswith('复现脚本/')and k.endswith(('.png','.jpg','.json','.md','.csv','.html'))}
 with ZipFile(tmp,'w',ZIP_DEFLATED)as z:
    for k,v in slim.items():
        if k.endswith(('.json','.html','.md','.csv')):
            doc=(root197/k).read_text('utf-8-sig')
            for phrase in ('UserData','Users/','Users\\','root@','Authorization:'):assert phrase not in doc,k
        z.write(root197/k,k,ZIP_STORED if k.endswith(('.jpg','.png'))else ZIP_DEFLATED)
    z.writestr('SHA256SUMS.txt',''.join(v+'  '+k+'\n' for k,v in slim.items()))
 with ZipFile(tmp)as z:
    assert z.testzip()is None
    for k,v in slim.items():assert sha256(z.read(k)).hexdigest()==v
    assert all('..'not in p and not p.startswith('/')for p in z.namelist())
 if book.exists():assert not book.is_symlink()and book.is_file()and book.stat().st_nlink==1
 tmp.replace(book)
 print(len(assets),len(slim),book.stat().st_size,sha(book),flush=True)
if __name__=='__main__':
 if 'verify'in sys.argv:test_scene()
 else:pack()
