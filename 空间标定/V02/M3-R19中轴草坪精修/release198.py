from report198 import *
from section198 import draw
from atlas198 import launch,assemble
import tempfile,zipfile,hashlib
def finish():
 materials();stat=certify();draw()
 pair=read8('同机位核对')
 assert pair['final']==stat['sha']==read8('离线页面')['scene'] and len(pair['images'])==22
 assert max(v['matrix_delta']for v in pair['images'])<.000001
 assert read8('离线页面')['passes']
 roof=read8('材质与网格重开');roots=read8('榕树独立剖面')
 (R8/'打开说明.md').write_text(f"""# 康乐园中轴草坪　/　R19.8

打开 [材质对照](材质对照.html)，滑动分界线查看 R19.7 和 R19.8。选择「放大 ×2」可在新版上移动查看，也可直接打开原图。原场景的 L 系列日常机位和 T 系列材质检查共 22 组，分成材料近看、建筑与室内、校园日常三个部分。手机和桌面均可离线浏览。相机位置与光线设置固定，实拍参照只用于视觉核查。

[近看四处](近看四处.png)　[室内与屋面](室内与屋面.png)　[步行视角](步行视角.png)　[构造剖面](构造剖面.svg)

## 工程

在工作站用 Blender 5.2.3 LTS 打开「{M8.name}」，使用 Cycles 渲染视图。运行同目录「去中轴漫游.cmd」可启用巡览及固定机位面板。单独的影像包可用于审阅，不含大型工程与本机启动器。

- 在三维视图按 N 进入「校园」，可切换 108 个机位，另有 29 条校道与入楼路线。材质页面的 T 系列近景仅用于诊断，不会出现在面板中。
- 请用启动器或同目录的「全区取景.py」切换 L 系列近景。外部脚本会临时使用机位曝光，退出观察时恢复日照控制。退出观察后再保存工作副本。工程内嵌的早期文本仍沿用上一版曝光逻辑。
- 想调整某种表面时，查看 [材质目录](材质目录.csv)。在着色器编辑器中选中相应 R198 节点组，按 Tab 进入组内。共享组的修改会影响使用该组的材质。
- [制作依据](资料与制作.md) 区分照片、原模型回读与本次推定。车辆、陈设、庭园物件与灯光继续沿用 R19.7。外观是展示用途的估计，无现场反射率或湿度测量。

## 本次复验

- 新增着色层覆盖 {stat['assets']} 个材质数据块，分 {stat['groups']} 类。该层使用 {stat['images']} 幅原文件内置图像，工程共 {roof['packed']} 幅打包图像。未发现外链丢失。参考 [材质与网格重开](核验/材质与网格重开.json)。
- 逐面坐标覆盖 {roof['mapped_faces']:,} 个可辨砌块面。501 砖皮和砖墩共 24 个对象发生局部外皮调整。榕树 1 个对象局部过渡段发生变化，水平切面每 20 mm 一层，四向最大相邻轮廓差从 {roots['prior_jump']*1000:.1f} mm 减至 {roots['jump']*1000:.1f} mm。其余 {roof['other_meshes_unchanged']:,} 个网格实例几何与对象矩阵通过 [指纹回验](核验/几何指纹回验.json)。本次没有给体量区增加楼栋，也未替换原验收白模。
- 复查了六栋单体的 {stat['paths']} 条登记路线与 {stat['rooms']} 个登记空间。控制点回读最大偏差 {stat['max_control_mm']:.4f} mm。[总图记录](核验/总图独立回读.json)
- R19.7 陈设的 {stat['items']} 个接触位置最大取样间隔 {stat['foot_max_mm']:.2f} mm。29 条路线针对这些陈设执行 {stat['rays']:,} 次净空抽检，无阻挡命中。[实面数据](核验/细部实面复核.json)　[检查机位](核验/同机位核对.json)　[面板抽测](核验/启动脚本切换.json)
- 检查只覆盖已登记的点、视角和路线。所有几何值为工程内部比较结果，不能解释为与实景的测绘误差。木纹、釉色、墙脚老化和室内表面依然存在资料不完整的区域。
""",'utf8')
 src=R8/'复现脚本';src.mkdir(exist_ok=True)
 for p in [*D.glob('*198.py'),D/'detail198.tpl',D/'复现流程198.md']:
    if p.suffix=='.py':compile(p.read_text('utf8'),p.name,'exec')
    shutil.copyfile(p,src/p.name)
 names=sorted(p for p in R8.rglob('*')if p.is_file()and p.name!='SHA256SUMS.txt')
 hashes={p.relative_to(R8).as_posix():sha(p)for p in names}
 assert hashes[M8.name]==stat['sha']
 (R8/'SHA256SUMS.txt').write_text(''.join(v+'  '+k+'\n'for k,v in hashes.items()),'utf8')
 keep={k:v for k,v in hashes.items()if not k.startswith('复现脚本/')and k.endswith(('.png','.jpg','.html','.svg','.md','.json','.csv'))}
 book=D/'SYSU-R19.8-材质对照.zip';tmp=T8/'review.zip'
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED)as z:
    for k,v in keep.items():
        if k.endswith(('.json','.html','.md','.csv','.svg')):
            t=(R8/k).read_text('utf-8-sig')
            assert not any(q in t for q in ['Users/','UserData','Users\\','root@','Authorization:','私有取证/']),k
        z.write(R8/k,k,zipfile.ZIP_STORED if k.endswith(('.jpg','.png'))else zipfile.ZIP_DEFLATED)
    z.writestr('SHA256SUMS.txt',''.join(v+'  '+k+'\n' for k,v in keep.items()))
 with zipfile.ZipFile(tmp)as z,tempfile.TemporaryDirectory(dir=T8)as own:
    assert z.testzip()is None and all('..' not in k and not k.startswith('/')for k in z.namelist())
    z.extractall(own);folder=Path(own)
    for file,expected in keep.items():assert sha(folder/file)==expected
    refs=read(root197/'evidence.json')['refs']
    data=[dict(id=q['id'],ref=q['ref'],before='材质近景/对照/'+q['id']+'.png',after='材质近景/定稿/'+q['id']+'.png')for k in pair['images']for q in [read(folder/'材质近景/定稿'/(k['id']+'.json'))]]
    launch(folder/'材质对照.html',data,refs,archive=True)
 if book.exists():assert not book.is_symlink()and book.stat().st_nlink==1
 tmp.replace(book)
 print('verified',book.name,len(hashes),len(keep),book.stat().st_size,sha(book),flush=True)
if __name__=='__main__':finish()
