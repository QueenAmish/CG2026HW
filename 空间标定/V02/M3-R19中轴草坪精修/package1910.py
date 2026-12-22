"""Make the core-model download, split into independently verifiable parts. All paths are local."""
from context1910 import *
from public1910 import dist
import sys,subprocess,zipfile,shutil,json
site=D.parents[2]
review=site/'docs'/'campus-axis-r19.10';review.mkdir(exist_ok=True,parents=True)
modelzip=T10/'SYSU-Axis-R19.10.zip'
assembled=T10/'public-readback'
def chunk(source,ver):
    stem=source.name;parts=[];size=256*1024*1024
    with source.open('rb')as f:
        while data:=f.read(size):
            p=dist/(stem+'.'+str(1+len(parts)).zfill(3))
            if not p.exists()or sha(p)!=hashlib.sha256(data).hexdigest():p.write_bytes(data)
            parts.append([p.name,len(data),sha(p)])
    helper=site/'tools'/('join_axis_'+ver+'.py')
    with zipfile.ZipFile(source)as z:count=len(z.infolist())
    base=(site/'tools/join_campus_r189.py').read_text('utf8')
    intro=f'#!/usr/bin/env python3\n"""Verify and join the {len(parts)} {ver} parts using Python 3.9+. No internet connection needed."""\n'
    text=intro+base[base.index('import hashlib'):base.index('PARTS = [')]+'PARTS = '+json.dumps(parts,indent=4)+'\nTARGET = '+repr(stem)+'\nSHA256 = '+repr(sha(source))+'\n\n\n'+base[base.index('def join('):].replace('!= 865:',f'!= {count}:')
    compile(text,helper.name,'exec')
    helper.write_bytes(text.encode('utf8'));shutil.copyfile(helper,dist/helper.name)
    return dict(filename=stem,byte_count=source.stat().st_size,sha256=sha(source),parts=parts,helper=helper.name,entries=count)
def core():
    record=get10('公开路径整理')
    assert record['output']==sha(M10)
    data=read(D.parent/'M3-R18.7岭南路与北湖东岸/交付R18.9/复核/扫描来源.json')
    dump(R10/'扫描出处.json',data)
    (R10/'打开说明.md').write_text("""# 中山大学广州校区南校园 · 中轴草坪 R19.10

用 Blender 5.2.3 LTS 打开「南校园_中轴草坪R19.10.blend」。文件已嵌入贴图，检查光照、法线和材质时使用 Cycles 渲染视图。普通实体模式只显示简化的颜色。

- Windows 可运行「去中轴漫游.cmd」。手动操作时，在 Blender 文本编辑器打开并运行「校园与入楼巡览.py」和「全区取景.py」。在三维视图按 N 打开“校园”，选择 29 条路线或 108 个固定机位。使用 L 系列近景时临时切换曝光，退出观察后恢复日照控制。建议退出后再保存副本。
- 建议先看 L01、L09、35a、50a，再从东侧林荫道走到中轴北段。P 系列属于审阅包中的独立诊断机位。路线按保存路径插值，未提供任意行走的实时碰撞控制。
- 这个场景单独覆盖校园中轴片区，边缘保留了相邻建筑。完整校园请用仓库 R18.9。道路、绿植、室内、铺砖尺度、灯位及光照参数含推定，不用于导航或施工。
- 新植株和附生叶以实际表面定位。主路分缝使用米制材质与凹凸着色。旧单头灯在项目中保留为隐藏对象，临时显示它时也要留意旧光源。
- 图源与制作说明见「资料与建模依据.md」。底图包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，扫描及天空使用 [Poly Haven](https://polyhaven.com/license) 等工程内原有资产。各自权利声明沿用原出处。

[源代码与更新](https://github.com/QueenAmish/CG2026HW)
""",'utf8')
    files=[M10]+[R10/q for q in ['全区取景.py','校园与入楼巡览.py','漫游路线.csv','物件位置.csv','材质目录.csv','去中轴漫游.cmd','打开说明.md','扫描出处.json','资料与建模依据.md','evidence.json']]
    manifest={p.name:sha(p)for p in files}
    with zipfile.ZipFile(modelzip,'w',zipfile.ZIP_DEFLATED,allowZip64=True)as z:
        for f in files:z.write(f,f.name,zipfile.ZIP_STORED if f==M10 else zipfile.ZIP_DEFLATED)
        z.writestr('SHA256SUMS.txt',''.join(v+'  '+k+'\n'for k,v in manifest.items()))
    x=chunk(modelzip,'r1910')
    hist=chunk(dist/'SYSU-Axis-R19.1-public.zip','r191')
    dump(T10/'splits.json',dict(current=x,archive=hist))
    assembled.mkdir(parents=True,exist_ok=True)
    for rec in (x,hist):
        archive=assembled/rec['filename']
        if not archive.exists():
            j=dist/rec['helper'];subprocess.run([sys.executable,str(j),str(dist),'--output',str(archive)],check=True)
        assert sha(archive)==rec['sha256']
        if rec is x:
            with zipfile.ZipFile(archive)as z:z.extractall(assembled)
            for n,v in manifest.items():assert sha(assembled/n)==v
        archive.unlink()
    print('distributable',x['sha256'],len(x['parts']),flush=True)
if __name__=='__main__':core()
