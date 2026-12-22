from sector25 import *
import os,json,html,shutil,zipfile
def htmlfile():
 target=OUT/'实景校核';target.mkdir(exist_ok=True)
 for p in VIEW.glob('*.png'):shutil.copyfile(p,target/p.name)
 for p in [ROOT24/'对照/P000005_实观.png',ROOT24/'对照/P000014_试放.png']:
    if p.exists():shutil.copyfile(p,target/p.name)
 title='岭南路两堂 · 南校园 R18.7'
 text=f"""<!doctype html><html lang="zh-Hans"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
 body{{background:#f7f6ef;color:#1c443a;margin:27px auto;max-width:1280px;width:94%;font:16px/1.65 'Microsoft YaHei UI',sans-serif}}
 a{{color:#165342}}nav{{display:flex;gap:18px;flex-wrap:wrap}}h1{{font:600 clamp(32px,4.4vw,64px)/1.27 STSong,serif;margin:22px 0}}h2{{margin:22px 0 12px}}
 img{{width:100%;display:block}}section{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}figure{{margin:0}}
 figcaption{{font-weight:600;margin-top:6px}}p{{line-height:1.85}}article{{margin:26px 0;border-top:1px solid #c7c7bf}}
 small{{color:#536860}}@media(max-width:700px){{section{{grid-template-columns:1fr}}}}
 </style></head><body><nav><b>康乐园　 /　现场复核</b><a href="{ENTRY[0].name}">Blender 总图</a><a href="打开说明.md">使用说明</a><a href="复核/重开/0.json">重开记录</a></nav>
 <h1>{title}</h1><p>两栋既有高精模型在原位替换了旧体量。沿墙芯处理地下空间，五条接道与现状坡面逐块对接。打开总图后，在大纲中搜索「岭南路 ·」可定位核查相机。</p>"""
 def fig(k,n):
    return f'<figure><a href="实景校核/{k}.png"><img src="实景校核/{k}.png" alt="{n}" /></a><figcaption>{n}</figcaption></figure>'if(target/(k+'.png')).exists()else ''
 text+='<section>'+fig('P000005_实观','R18.6　原楼体，岭南路转角')+fig('536岭南路转角_更新','R18.7　史达理堂，保留同机位')+'</section>'
 text+='<article><h2>从校道到门口</h2><section>'+''.join(fig(k+'_更新',k)for k in ['536北庭','536东阶','537北阶','537东门','两堂林径','西廊低空'])+'</section></article>'
 text+='<article><h2>从地面以下检查</h2><p>3,037 条地下室区域射线均落在设计下沉面。沿入口中心和两侧抽查 2,715 个位置，逐层检查 958 处行走支承点。本报告表示保存模型内部的一致性，门厅内部分隔、设备布局和铺面尺寸含推定。视图为同坐标低采样日照检查，远景受内存裁减。</p></article>'
 text+='<article><h2>接下来需要核对的视线</h2><p>北湖东侧的两栋楼及英东南侧长楼均保留本版的原始状态，以下作为下一轮精修前的基线。</p><section>'+fig('北湖东岸_更新','北湖东侧院楼')+fig('体育场南_更新','英东南侧长楼')+'</section></article>'
 text+='<small>中山大学广州校区南校园重建工程　 /　米制原位显示，场地来源见复核记录。林荫和背面材料仍需实景校准。</small></body></html>'
 (OUT/'两堂现场核对.html').write_text(text,'utf8')
def copy():
 for i in range(9):
    r=read(OUT/f'复核/重开/{i}.json');check=read(REPORT/f'集成回读{i}.json')
    assert r['passed']and r['revision']=='R18.7' and r['libraries']==131 and r['B28']==2 and check['ok']
    assert check['sha']==digest(ENTRY[i])==r['sha256']
 src=OUT/'复现/岭南路';src.mkdir(parents=True,exist_ok=True)
 for p in ['sector25','scan25','walk25','white25','prereview25','grades25','stage25','implant25','inspect25','views25','edition25','audit25','cam25','release25']:
    shutil.copyfile(W/(p+'.py'),src/(p+'.py'))
 for p in REPORT.glob('*.json'):
    if p.name.startswith(('286','北湖院楼','岭院','分层','衬景','校界')):continue
    shutil.copyfile(p,OUT/'复核/岭南路与北湖东岸'/p.name)
 for k in CODES:
    q=OUT/'复核/岭南路与北湖东岸'/k;q.mkdir(exist_ok=True)
    for name in ('model.json','evidence.json','资料与建模依据.md','地下层墙芯裁地.geojson'):shutil.copyfile(H[k]/name,q/name)
 txt=(OUT24/'去校园漫游.cmd').read_text('utf8').replace(CAMPUS.name,ENTRY[0].name)
 (OUT/'去校园漫游.cmd').write_text(txt,'utf8')
 (OUT/'打开说明.md').write_text(f"""# 岭南路 · R18.7

[机位和校核图](两堂现场核对.html)　 [打开总图]({ENTRY[0].name})

将工程完整解压到短路径，保留「公共设施」「装配」「连片分区」。在 Windows 双击去校园漫游.cmd 可用 Blender 5.2 打开总图和沿路巡览面板。进入 3D 视图按 N，选择校园。可切换步行眼高或相对路面 43 米的低空视角，拖动进度或在每个站点转头。未启用自动脚本时亦可直接打开总图。大场景宜用实体视口换位置，停稳后再打开渲染预览。

从 R18.6 保留 115 个有材质的高模登记部件、23 段路线和八分区。增加第 28 批 536 史达理堂与 537 十友堂的室内和外观，原体量在本版关闭。其余建筑保留上版状态。两栋入图前的建筑材质清单及测点为上版基准。模型和实地不同的部分可从复核记录追查。导览点是显示建议，与实地出入规则无关。北湖东侧院楼在本版仍为原体量，候选另行制作。两栋的入图状态与原始白模台账审批分开记录。

当前工作站上的 125 个未变资源库由原版硬链接复用。修改这些库请另存副本，压缩包解压不依赖旧版。完整性可用 Python 3.11 或更新版本运行归档核验.py。用 Blender 后台执行独立复核.py，双连字符后为 0 至 8 的场景编号。复现脚本依赖工作站的前序工程。原图及未获单独授权的资料仅作本地核对。""",'utf8')
def pack():
 from archive21 import pack
 root=Path.home()/'Documents/SYSU-R18.7'
 root.mkdir(parents=True,exist_ok=True)
 stage=root/'SYSU-R18.7.zip.part';out=root/'SYSU-R18.7.zip'
 files=sorted(f for f in OUT.rglob('*')if f.is_file()and f.name!='SHA256SUMS.txt')
 assert not any(f.name.startswith('R187_build_')for f in files)
 hashes={f.relative_to(OUT).as_posix():digest(f)for f in files};src=OUT/'SHA256SUMS.txt';src.write_text(''.join(v+'  '+k+'\n'for k,v in hashes.items()),'utf8');hashes['SHA256SUMS.txt']=digest(src)
 for key,sha in read(REPORT/'复用基线.json')['reused_libraries'].items():assert hashes[key]==sha
 assert shutil.disk_usage(root).free>sum((OUT/k).stat().st_size for k in hashes)+1600000000
 with zipfile.ZipFile(stage,'w',compression=zipfile.ZIP_STORED,allowZip64=True)as z:
    for k in hashes:z.write(OUT/k,'SYSU-R18.7/'+k)
 with zipfile.ZipFile(stage)as z:
    import hashlib
    assert len(hashes)==len(z.namelist())
    for key,sha in hashes.items():
        with z.open('SYSU-R18.7/'+key)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha
 stage.replace(out);sha=digest(out)
 out.with_suffix('.zip.sha256').write_text(sha+'  '+out.name+'\n','utf8')
 write(REPORT/'R187存档.json',dict(archive=str(out),sha256=sha,size=out.stat().st_size,files=len(hashes),master=digest(ENTRY[0])))
 print(out,out.stat().st_size,len(hashes),sha,flush=True)
if __name__=='__main__':
 copy();htmlfile()
 if 'pack'in sys.argv:pack()
