from plate191 import *
from report19 import render_sections
import zipfile,re
Z=D/'SYSU-Central-Lawn-R19.1.zip'
def assemble():
 record();paired()
 pic=B/'复核';pic.mkdir(exist_ok=True)
 render_sections(pic/'交接剖面.svg')
 for src in ['主审回读.json','原位边界.geojson','坐标锁定.json','北侧借景.json','树冠与林缘.json','中轴饰面.json','现场调整.json','草缘抽查.json','before-三线剖面.json','repair-三线剖面.json','边界裁切.json','191树体回读.json','191分叉与梢叶.json','191边植.json','191实景树位.json']:
    shutil.copyfile(QA/src,pic/src)
 for folder,names in [('final_color',['walk','photo','hall']),('v191b_color',['wide','walk','photo','viewbell','eastwalk','lowfork','facade','hall']),('before_white',['top','north','hall','entry','pavilion','join']),('repair_white',['pavilion','join'])]:
    for n in names:
        for ext in ['.png','.json']:shutil.copyfile(QA/folder/(n+ext),pic/(folder+'-'+n+ext))
 model=next(B.glob('*.blend'));roll=read(QA/'主审回读.json');trees=read(QA/'191树体回读.json')
 assert roll['sha256']==sha(model)==trees['sha256'] and not roll['crossings'] and roll['source_unchanged']
 assert not trees['wood_intersections'] and len(trees['samples'])==30 and min(q['radial_hits']for q in trees['samples'])==34
 assert not any(c[2]or c[3]for r in roll['tour']for c in r['checks'])
 assert all(r['checks'][0][5]<.03 for r in roll['tour'])
 for k in ['walk','photo','hall']:assert read(QA/'final_color'/(k+'.json'))['camera']==read(QA/'v191b_color'/(k+'.json'))['camera']
 page=(D/'index.tpl').read_text('utf8').replace('R19　中央','R19.1　中央').replace('final_color-','v191b_color-').replace('before_color-','final_color-').replace('左侧为初切，右侧为修订','左侧为 R19，右侧为 R19.1').replace('初切</span>','R19</span>').replace('修订</span>','R19.1</span>')
 page=page.replace("['pavilion','从南阶看悬钟和环形石栏'],['north','铜像北侧石径与两翼树丛']","['photo','从铜像北侧看向怀士堂'],['hall','怀士堂前坪与树下空间']")
 assert "['photo','从铜像北侧看向怀士堂']" in page
 tr=''.join(f'<tr><td>{i}</td><td>{o["name"]}</td><td>{o["length"]:.1f} m</td><td>{o["checks"][0][1]:,}</td></tr>' for i,o in enumerate(roll['tour'],1))
 page=page.replace('ROUTE_ROWS',tr)
 extra='<h2>从人眼高度看枝下空间</h2><div class="two">'
 for n,desc in [('viewbell','惺亭南侧 · 檐角与悬钟'),('eastwalk','红楼东侧校道 · 树下透光'),('facade','怀士堂北门 · 两肩与前坪'),('lowfork','怀士堂西肩 · 低分叉和篱缘')]:
    extra+=f'<figure><a href="复核/v191b_color-{n}.png"><img alt="{desc}" src="复核/v191b_color-{n}.png"></a><figcaption>{desc}</figcaption></figure>'
 extra+='</div><small>模型取景，非原照片。可追溯的实景出处见下方链接，树形和冠幅按视觉推定。</small><nav>'
 for label,_,_,_,url,_ in pairs:extra+=f'<a href="{escape(url)}">{label}</a>'
 extra+='</nav>'
 page=page.replace('<h2 id="routes">',extra+'<h2 id="routes">')
 (B/'离线审阅.html').write_text(page,'utf8')
 for dest in re.findall(r'(?:href|src)="([^"]+)"',page.split('<script>')[0]):
    if not dest.startswith(('https:','#')) and dest!='SHA256SUMS.txt':assert (B/dest).is_file(),dest
 rep=B/'复现脚本';rep.mkdir(exist_ok=True)
 scripts=['base19','survey','research19','extract19','pack19','clip19','probe19','details19','repairplan19','repair19','paths19','botany19','grove19','horizon19','skyline19','finish19','sites191','shoot191','trees191','garden191','visual19','verify19','check191']
 for n in scripts:shutil.copyfile(D/(n+'.py'),rep/(n+'.py'))
 (rep/'说明.md').write_text("""# 制作记录
打开交付文件不需要执行这些脚本。此处保存工程改动的源程序，重新生成依赖原工作区。请在 V02 下单独建工作目录，放入这些脚本，并保留原版 R18.9 全套、V01/M2 冻结数据、R16.2 的树木构件工具、R17 布局格网、已登记的现场取证和同版材料库。原始取证仅用于本机核对。脚本会在运行目录重建工作文件，不要在解压版上原位覆盖。

普通 Python 入口使用 NumPy、SciPy 和 Shapely。Blender 入口使用 5.2.3 LTS 的后台模式，从同一个工作目录运行，采用 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P 入口.py -- 参数`。按序逐个运行并检查记录。

1. 普通 Python 运行 research19.py，Blender 运行 survey.py、extract19.py、pack19.py、clip19.py。
2. Blender 运行 probe19.py，参数 before，再运行 details19.py、botany19.py。普通 Python 运行 repairplan19.py，再用 Blender 运行 repair19.py 和 paths19.py。
3. 普通 Python 运行 grove19.py。Blender 运行 horizon19.py、finish19.py、verify19.py，保留 R19。
4. Blender 运行 sites191.py、trees191.py、check191.py。visual19.py 使用参数 `color v191b 960 8 walk photo eastwalk viewbell` 复拍地面角度，`color v191b 1120 4 wide` 复拍全区俯视。使用 R19 前一版时将 v191b 改为 final。
5. 检查相机矩阵、复验/主审回读.json 和复验/191树体回读.json。保存时间、Blender 数据块次序及浮点运算可能影响哈希，模型一致性还需按采样点和视角复核。
""",'utf8')
 checks=sorted(p for p in B.rglob('*')if p.is_file() and p.name!='SHA256SUMS.txt')
 (B/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(B).as_posix()+'\n' for p in checks),'utf8')
def archive():
 with zipfile.ZipFile(Z,'w',allowZip64=True)as z:
    for p in sorted(B.rglob('*')):
        if p.is_file():z.write(p,B.name+'/'+p.relative_to(B).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.blend','.png')else zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(Z)as z:
    for line in (B/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split('  ',1)
        with z.open(B.name+'/'+n)as src:assert hashlib.file_digest(src,'sha256').hexdigest()==h,n
    print('archive verified',len(z.namelist()),Z.stat().st_size)
 Z.with_suffix('.zip.sha256').write_text(sha(Z)+'  '+Z.name+'\n','ascii')
if __name__=='__main__':assemble();archive()
