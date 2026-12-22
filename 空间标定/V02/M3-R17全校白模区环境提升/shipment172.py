"""Private project delivery: the current map and its physical dependencies only."""
from phase171 import *
import zipfile,sys,time,html
from collections import Counter
import open172
NAME='南校园R17.2_总图与八区'
HUB=ROOT/'独立白模交付';PACKAGE=HUB/(NAME+'.zip')
keys={'000039':'340 原附小二栋','000041':'345 原附小第六栋','000042':'342 旧校舍','000044':'344 原附小第五栋','000045':'346 通讯楼','000046':'338 马岗堂','000050':'336 北侧单层厅','000053':'331 马岗顶','000054':'327 马岗顶','000055':'330 马岗顶','000056':'326 马岗顶','000057':'325 马岗顶','000058':'323 马岗顶','000082':'324 白德理屋','000087':'332 惠师礼屋','000100':'329 威林宾屋','000112':'328 教工住宅'}
def nav(reports):
    site=read(ROOT/'全图推进/用户选定核心区配准.json');d=read(TAGS/'全校部件XY.json')
    regions={k:t['relative_file']for t in reports for k in t['regional_interiors']}
    core={v['code']for v in site['parts']if v['relation']!='outside'}
    def to_svg(geo):
        groups=geo['coordinates'];groups=[groups]if geo['type']=='Polygon'else groups
        return ''.join('M'+'L'.join('%.2f,%.2f'%(p[0],-p[1])for p in ring)+'Z'for g in groups for ring in g)
    shapes=[];listings=[]
    def add(k,title,kind,geo,loc,flag):
        shapes.append(f'<path id="p{k}" class="i{kind}" data-v="{k}" d="{to_svg(geo)}"><title>{html.escape(k+" · "+title)}</title></path>')
        listings.append([k,title,kind,loc,flag])
    for feat in d['features']:
        r=feat['properties'];k=r['part_id'][-6:];mode=2 if k in keys else 1 if k in regions else 0
        add(k,keys.get(k,r['name']),mode,feat['geometry'],regions.get(k,reports[0]['relative_file']),k in core)
    g=read(HIGH/'补录01/SCX339_一九一五原附小/地下层墙芯裁地.geojson')['features'][0]['geometry']
    add('SCX339','原附小旧址候选 · 墙芯示意',3,g,reports[0]['relative_file'],True)
    stat=Counter((v[2],v[4])for v in listings)
    assert stat[1,True]==93 and stat[2,True]==17 and stat[0,True]==70
    text="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>康乐园 · 连片底图</title><style>*{box-sizing:border-box}body{margin:0;color:#18372f;background:#f7f4e9;font:15px 'Microsoft YaHei',sans-serif}main{display:grid;grid-template-columns: minmax(390px,1fr) 380px;max-width:1450px;margin:auto}section{padding:24px}aside{padding:34px 28px;background:#fffcf5;min-height:100vh}svg{width:100%;height:86vh}h1{font:700 32px serif;margin:.6em 0}.outline{fill:#e3ecdc;stroke:#4d7f66;stroke-width:2;stroke-dasharray:9 7}.i0{fill:#c8c6b9}.i1{fill:#1f6c62}.i2{fill:#c66541}.i3{fill:#a9902c}path[data-v]{cursor:pointer;stroke-width:1.5;stroke:#fff8;color:#000;fill-rule:evenodd}path[data-v]:hover,.live{stroke:#122f2a!important;stroke-width:4!important;fill:#f6c665!important}small{letter-spacing:1.6px}a{color:#247267;text-decoration:underline;text-underline-offset:3px}article{padding:16px;margin:21px 0;background:#ecf1e7;line-height:1.9;min-height:157px}b{font-size:20px}ul{list-style:none;padding:0;margin:0}li{margin:9px 0;line-height:1.65;cursor:pointer}input,select{padding:10px;border:1px solid #ccd0bf;background:white;border-radius:4px;min-width:24%;font-size:14px}input{width:60%}button{border:0;background:none;cursor:pointer;color:#24554b}#found{max-height:36vh;overflow:auto}em{display:inline-block;font-style:normal;font-size:14px;margin-right:14px}@media(max-width:820px){main{display:block}svg{height:60vh}aside{min-height:auto}section{padding:13px}}</style><main><section><small>SYSU　·　GUANGZHOU　 /　 R17.2　　　　　↑ 北</small><svg viewBox="-1030 -865 2060 1740"><path class="outline" d="__outline__"/>__shapes__</svg></section><aside><small>南校园　·　总图与八个室内分区</small><h1>康乐园建筑索引</h1><p><em style="color:#1f6c62">● 原有高模 98</em><em style="color:#c66541">● 补建 17</em><em style="color:#898575">● 体量 181</em><em style="color:#a9902c">● 补录候选 1</em></p><p>虚线内为用户指定的近似核心范围，180 件中已纳入高模 110 件，保留体量 70 件。补录候选单列。</p><a href="__full__">打开总图</a>　<a href="说明.md">复核与限制</a><article id="note">在平面图上选择建筑，查看相应室内分区。</article><input id="q" type="search" placeholder="楼号、名称或部件号"> <select id="show"><option value="-1">全部</option><option value="2">本轮</option><option value="1">原有</option><option value="0">体量</option><option value="3">补录</option></select><div id="found"></div></aside></main><script>let data=__rows__,by=id=>document.getElementById(id);function pick(k){let t=data.find(z=>z[0]==k);if(!t)return;document.querySelectorAll('.live').forEach(p=>p.classList.remove('live'));by('p'+k).classList.add('live');by('note').replaceChildren();let head=document.createElement('b');head.textContent=t[1];let path=document.createElement('a');path.href=t[3];path.textContent=t[3].split('/').at(-1);by('note').append(head,document.createElement('br'),k+'　·　'+['体量','原有高模','原位补建','补录候选'][t[2]]+(t[4]?'　核心区':''),document.createElement('br'),path)}document.querySelectorAll('[data-v]').forEach(p=>p.onclick=()=>pick(p.dataset.v));function list(){let a=data.filter(d=>(by('show').value<0||d[2]==by('show').value)&&(d[0]+' '+d[1]).includes(by('q').value.trim()));let ul=document.createElement('ul');for(let r of a){let li=document.createElement('li');li.textContent=r[0]+' · '+r[1];li.onclick=()=>pick(r[0]);ul.appendChild(li)}by('found').replaceChildren(ul);if(a.length)pick(a[0])}by('q').oninput=list;by('show').onchange=list;list();pick('000046')</script></html>"""
    h=text.replace('__outline__',to_svg(site['outline'])).replace('__shapes__',''.join(shapes)).replace('__rows__',json.dumps(listings,ensure_ascii=False).replace('</','<\\/')).replace('__full__',reports[0]['relative_file'])
    (REV/'康乐园建筑索引.html').write_text(h,'utf8')
    write(TAGS/'建筑索引R172.json',listings)
def main():
    qa=VER/'全图原位重开.json';tests=[qa,*sorted((VER/'连片实核').glob('*.json'))]
    reports=[read(f)for f in tests];assert len(reports)==9 and all(r['passed'] for r in reports)
    nav(reports)
    qa0=reports[0]
    allj=read(VER/'细杆与接头/全源独立导入复验.json')
    totals={}
    for a in reports:
        for ob in a['extra']['rods']['report']:totals[ob['id']]=ob
    assert sorted(totals)==sorted(m['id']for m in allj['report'])
    copy_verified(ROOT/'open172.py',REV/'复核重开.py')
    (REV/'说明.md').write_text("""# 中山大学广州校区南校园  ·  拍摄底图 R17.2

解压到短路径，保留同级的装配与公共设施目录。建议用 Blender 5.2.3 LTS 禁用自动执行后打开“南校园_核心连续总图R17.2.blend”。用“康乐园建筑索引.html”查楼号和室内所在分区。八个分区保留完整地图，按分区载入最早的 98 件室内。本次补建和补录候选的室内在总图中可见。分区只需打开一个，不能相互叠加。

## 范围和判断

- 原登记 296 个部件的 115 个有精细外观。其余 181 个保留体量，含有身份未定或显示高度推定项。核心约 180 件，110 件有高模，70 件为体量。339 旧校舍单独补录，候选图形只是墙芯示意。331、327 仍为批次 25 版本，新图纸调整和 536、537 在独立修订与影片阶段复核。未变更基础台账身份、未知实高、109 层叠或 394 归属。
- 同一校园原点与公面。EPSG:32649，东 734809.8384190148、北 2556389.1946327644 米，东 X 北 Y。1 单位为 1 米，EGM2008 显示参照 H0 为 0。单栋接地、土方、配植、历史与当代混合的功能展示均含推定，active_display_profile 保持空。
- 18 份新增场景含候选，25 条由原位路径到门阶的实网复核，在 26,420 个采样点未发现漏面。另有 76,777 个下层点位、7,347 个乔木锚点和 37,640 个近地植被锚点参与适用范围内复查。见 复核/总图接地实测。结果只覆盖指定样线、地面与脚点，不能替代室内通行权限及全图逐三角形检查。
- 马岗堂南庭以实拍的三窗、台地和右侧露土定位，麦冬 26,590 个实网丛位来自 104 种形态与叶色组合。叶数为投放实例换算，树龄、种类和逐点位置为推定。校内地面仍需拍摄时目视审查。
- 细杆以原轴线及截面重建。总图和八区合计按唯一构件去重，1,646 组栏杆、160 支话筒和 362 组其他细件，经求值验证整岛移除、替代件封闭、端部和材质。106 个花栏环按实网反算椭圆。另有 338 栋的 12 支话筒和批次 27 的扶手、吊件在单栋原生模型中修正。未能明确归类的分支和不同所有者间的相邻点仍须逐案查，不将候选数量说成实际断裂数。关闭对象的“细杆与弯接”节点可回看旧件。
- 这是影片转向前的可续作场地。它仍有局部通景、动态光照、树群、体量衔接与素材时代的问题。拍摄专用的排演、灯光和故事道具保存在 M4，不写回地理台账。未做全图实景盲测承诺。

## 复验与来源

使用 Python 3.11 或以上运行 python 复核重开.py 比对指纹。Blender 命令为 blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 复核重开.py -- reopen。请勿用二次保存文件覆盖指纹对应的原件。

项目内部使用。地图资料 © OpenStreetMap contributors，ODbL，https://www.openstreetmap.org/copyright 。原地形 FABDEM v1.2，植被依据 ESA WorldCover 与 Meta/WRI 冠高资料，显示场地含工程推定。环境材质使用 Poly Haven 的开放贴图和程序化着色器。未附工作站私有照片，公开传播前另核各源文件的分发范围。""",'utf8')
    files=[REV/'说明.md',REV/'康乐园建筑索引.html',REV/'复核重开.py',TAGS/'建筑索引R172.json',*tests,*[REV/r['relative_file']for r in reports]]
    for r in reports:files+=[REV/n for n in r['links']]
    for root in [VER/'总图接地实测',VER/'细杆与接头',SHAPES/'细杆与弯接',STATIC/'细杆近核']:
        files+=list(p for p in root.glob('*')if p.is_file())
    files+=[VER/'南庭麦冬形态与植床.json',VER/'麦冬原位实网复验.json',SHAPES/'麦冬根点.npz']
    ordered=sorted(set(p.relative_to(REV).as_posix() for p in files))
    manifest=''.join(digest(REV/p)+'  '+p+'\n'for p in ordered)
    dest=HUB/'R172签名.txt';dest.write_bytes(manifest.encode())
    folder=ROOT/'工作'/'解包试验172';folder.mkdir(exist_ok=True,parents=True)
    if PACKAGE.exists():raise FileExistsError(PACKAGE)
    with zipfile.ZipFile(PACKAGE,'w',compression=zipfile.ZIP_STORED,allowZip64=True)as z:
        for p in ordered:z.write(REV/p,p)
        z.write(dest,'SHA256SUMS.txt')
    with zipfile.ZipFile(PACKAGE)as z:
        assert z.testzip()is None;z.extractall(folder)
    open172.verify(folder)
    print('size',PACKAGE.stat().st_size,digest(PACKAGE))
if __name__=='__main__':main()
