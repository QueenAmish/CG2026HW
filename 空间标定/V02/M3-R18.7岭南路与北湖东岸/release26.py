from edition26base import *
import html,os,json,hashlib,re
def package():
 qa=EXT/'复核/北湖东';qa.mkdir(exist_ok=True,parents=True)
 src=EXT/'复现/北湖与岭南路';src.mkdir(exist_ok=True,parents=True)
 imgs=EXT/'现场复看';imgs.mkdir(exist_ok=True)
 for f in CHECK.glob('*.json'):shutil.copyfile(f,qa/f.name)
 for f in [*W.glob('*26.py'),*W.glob('*286.py'),W/'sector25.py',W/'edition26base.py',W/'eastern25.py',W/'overlay25.py',W/'evid286.py',W/'frame26.py']:
    shutil.copyfile(f,src/f.name)
 for f in [REPORT/'286外阶扶手.json',REPORT/'286独立复核.json',REPORT/'北湖院楼取位.json']:shutil.copyfile(f,qa/f.name)
 for f in [*PICS.glob('*第二轮.png'),*PICS.glob('*第二轮.json'),PICS/'院落平面.png',PICS/'两堂原树与道路.png',VIEW/'北湖东岸_更新.png',VIEW/'北湖东岸_更新.json',VIEW/'537北阶_更新.png',VIEW/'西廊低空_更新.png',VIEW/'两堂林径_更新.png',VIEW/'轮廓核对.png']:
    if f.exists():shutil.copyfile(f,imgs/f.name)
 for f in (B29/'visual').glob('*.png'):
    (imgs/'白模').mkdir(exist_ok=True);shutil.copyfile(f,imgs/'白模'/f.name)
 for f in ['校园巡览.py','林下视点.py','去校园漫游.cmd','归档核验.py']:
    t=EXT/f
    assert not t.exists()or t.stat().st_nlink==1
    t.write_text((BASE/f).read_text('utf8').replace(ENTRY[0].name,MAIN8.name),'utf8')
 stats=[]
 for i,p in enumerate(FILES):
    z=read(EXT/f'复核/重开/{i}.json');area=read(CHECK/f'复验{i}.json')
    assert z['revision']=='R18.8' and z['passed'] and z['libraries']==132 and z['components286']==1210
    assert z['sha256']==digest(p)==area['assembly']
    assert area['over3mm']==0 and area['handrails']==92
    stats.append([p.name,z['sha256'],z['objects'],len(z['interiors']),area['max_root_error']])
 for rel,sha in read(CHECK/'共享基线.json').items():assert digest(EXT/rel)==sha,rel
 info=dict(inputs=stats,links=132,background_only=178,scope='R18.8 on R18.7, display assembly only',check='saved mesh consistency, no as-built certification')
 write(qa/'提交记录.json',info)
 print('verified',len(stats),flush=True)
def report():
 title='北湖东岸与岭南路'
 names=[('北湖低空','从北湖上方看两栋的屋顶高差'),('榕荫与临湖入口','林荫下的侧门与湖侧长窗'),('院内水池','庭院环路、池缘和座凳'),('课程楼内望','沿院路看向教学楼'),('北门落客区','白色北立面与深色带窗'),('北楼石阶','门前阶梯与扶手'),('东侧庭路','东面通廊'),('组团屋顶','两组屋面、楼梯间及中庭'),('536岭南路转角','从岭南路望向史达理堂'),('537北阶','十友堂与通花矮墙')]
 pics=EXT/'现场复看'
 figures=''.join(f'<figure><a href="现场复看/{k}_第二轮.png"><img alt="{v}" loading="lazy" src="现场复看/{k}_第二轮.png"></a><figcaption>{v}</figcaption></figure>' for k,v in names if (pics/(k+'_第二轮.png')).exists())
 page=f"""<!doctype html><html lang="zh-Hans"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>南校园 · {title}</title><style>
 body{{margin:auto;background:#f7f5ed;color:#173a32;max-width:1280px;width:92%;font:16px/1.75 "Microsoft YaHei",sans-serif}}header,nav{{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:18px}}header{{padding:24px 0;border-bottom:1px solid #abbab2}}a{{color:#285e50;text-underline-offset:4px}}h1,h2{{margin:12px 0;font-family:STSong,serif;line-height:1.26}}h1{{font-size:clamp(32px,5vw,65px);margin-top:30px}}h2{{font-size:clamp(27px,3vw,38px)}}p{{max-width:64em;color:#53665e}}small{{font-size:13px}}
 section{{padding:24px 0;border-top:1px solid #bdc9be}}.gallery{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}figure{{margin:0}}img{{width:100%;display:block}}figcaption{{padding:8px 0}}.compare{{aspect-ratio:1.6;position:relative;overflow:hidden}}.compare img,.compare input{{position:absolute;inset:0;width:100%;height:100%;margin:0}}#start{{clip-path:inset(0 54% 0 0)}}.compare i{{position:absolute;left:46%;height:100%;width:3px;background:#fff}}.compare input{{opacity:0;cursor:ew-resize}}.compare b{{position:absolute;top:12px;padding:6px 12px;background:#12352ce3;color:white;font-size:14px}}footer{{padding:30px 0}}@media(max-width:700px){{.gallery{{grid-template-columns:1fr}}}}</style>
 <header><b>康乐园　/　R18.8</b><nav><a href="{MAIN8.name}">总图</a><a href="打开说明.md">使用说明</a><a href="复核/北湖东/提交记录.json">检查记录</a></nav></header>
 <h1>{title}</h1><p>在北湖东岸沿原路面观察。拖动分界线，查看原有围合体量和按施工图分开的 392、394 两栋。两个版本使用相同机位，渲染只在内存中按距离裁减远景。</p>
 <div class="compare"><img src="现场复看/湖东岸首轮对照_第二轮.png" alt="北湖东岸更新后"><img id="start" src="现场复看/北湖东岸_更新.png" alt="原校内体量"><i></i><b style="left:12px">R18.7</b><b style="right:12px">R18.8</b><input aria-label="前后对照滑杆" type="range" min="0" max="100" value="46"></div>
 <p>此组团有 9 个建模层位和 10 处出入口。室内分隔、家具摆放、停车位、局部材料及推定树位仍需分项核实。此页为模型自检，现场照片由原发布者保留。</p>
 <section><h2>从校道进入庭院</h2><div class="gallery">{figures}</div></section>
 <section><h2>图纸与地表</h2><div class="gallery"><figure><a href="现场复看/轮廓核对.png"><img src="现场复看/轮廓核对.png" alt="分栋套合图"></a><figcaption>原有轮廓与施工图在同一坐标下套合。</figcaption></figure><figure><a href="现场复看/院落平面.png"><img src="现场复看/院落平面.png" alt="庭院与步道"></a><figcaption>棕色为楼栋，浅色为硬铺，绿色为草地，蓝色为水池。</figcaption></figure></div>
 <p><a href="现场复看/白模/exterior.png">白模外观</a>　<a href="现场复看/白模/interior.png">讲学厅</a>　<a href="复核/北湖东/evidence.json">资料索引</a></p></section><footer>广州校区南校园  ·  米制坐标与入口支承按保存模型复核</footer><script>document.querySelector('input').oninput=e=>{{let p=e.target.value;document.querySelector('#start').style.clipPath='inset(0 '+(100-p)+'% 0 0)';document.querySelector('i').style.left=p+'%'}};</script></html>"""
 (EXT/'北湖东岸现场核对.html').write_text(page,'utf8')
 for href in re.findall('(?:href|src)="([^"]+)"',page):assert (EXT/href).is_file(),href
def notes():
 text=f"""# 南校园 R18.8　步行与低空观察

[查看对照页](北湖东岸现场核对.html)　[打开总图]({MAIN8.name})

使用 Blender 5.2，保留同级装配、公共设施和连片分区。Windows 可从去校园漫游.cmd 启动，在 3D 视图按 N，打开校园面板，然后选一段路。直接打开 blend 也能操作，可在大纲视图搜索「北湖 ·」与「岭南路 ·」并用 Ctrl 加小键盘 0 设为活动相机。大场景建议移动时用实体预览，停稳后切材质或渲染。路线为原版 23 个已选段，院内新径和台阶可自由观察。场景外的远景轮廓只供环境观察。

## 改动与限制

本版在 R18.7 的史达理堂和十友堂基础上，接入原 000286 位置的教学组团。旧体量留档关闭，实景轮廓由 2021 年施工图、2021 与 2024 年航片校核。校方资料区分 392 与 394，窗列、楼高、室内设备与入口几何含推定。候选入图状态与单栋终验分开记录。此前建筑清单和道路节点保留前版口径。

地表上增加十入口、院内圆池和沿路种植，北侧落客空间依据航拍推定。十友堂北庭参考 2026 年实景调整花墙、砖色和苏铁。校内 115 个既有高模登记部件以及新接入的三项均保留原位约束。入口机位在保存总图上分别检查，图中背景按内存裁剪。校界外建筑和部分屋面仍处于体量阶段。技术指标反映模型内一致性。

125 个未变库在本机以只读输入复用。需要编辑共享库时另存副本，避免影响其它版本。可运行归档核验.py 读取本版 SHA256SUMS.txt。用 Blender 后台执行独立复核.py，双连字符后输入 0 至 8 对应总图或分区。复现脚本依赖本工作站原工程目录。来源照片和私有资料不对外发布。
"""
 (EXT/'打开说明.md').write_text(text,'utf8')
def main():
 package();notes();report()
 files=sorted(f for f in EXT.rglob('*')if f.is_file()and f.name!='SHA256SUMS.txt')
 assert not any('R188_build_'in f.name for f in files)
 out=EXT/'SHA256SUMS.txt'
 sums={p.relative_to(EXT).as_posix():digest(p)for p in files}
 out.write_text(''.join(f'{v}  {k}\n'for k,v in sums.items()),'utf8')
 write(CHECK/'R188本地交付.json',dict(manifest=digest(out),files=len(sums),bytes=sum(p.stat().st_size for p in files),entry=digest(MAIN8)))
 print('sealed R18.8',len(sums),flush=True)
if __name__=='__main__':main()
