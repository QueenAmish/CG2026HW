from publish193 import *
from playwright.sync_api import sync_playwright
from html import escape
from collections import Counter
from itertools import groupby
import re
def write_stats():
    root=NEW/'核对'
    check=rec('主审回读.json');out=rec('铺装三角面复核.json')
    s=out['surfaces'];a=rec('场地分区.json');routes=[r for d in check['routes']for r in d['samples']]
    assert check['sha']==out['sha']==rec('相机标签校正.json')['final_file']==rec('交接剖面.json')['sha']
    assert check['max_shift']<.01 and not any(check[k] for k in ['libraries','missing','unpacked','no_nodes','crossings','point_failures'])
    assert all(v[1]==v[2] and v[3]<.03 and not v[4] for v in check['individual'])
    assert all(v['peak']<=.03 and v['miss']==0 and v['matching'] for v in check['lampchecks'])
    area=sum(row['area'] for row in a)
    ledger=read(root/'分区资料与机位.json')
    expected={row['id']for row in ledger['views']}
    assert set(check['camera_ids'])==expected and len(expected)==50
    counts=Counter(p[-1]for p in rec('新增原位植被.json')['anchors'])
    q={'sha256':check['sha'],'prior':check['source'],'regions':len(ledger['zones']),'cameras':dict(Counter(v['kind']for v in ledger['views'])),'parts':check['parts'],'controls':check['control_points'],'max_shift_m':check['max_shift'],'textures_packed':check['embedded'],'new_tree_anchors':counts['tree'],'ground_layer':sum(counts.values())-counts['tree'],'individuals':len(check['individual']),'palms':len(check['palms']),'support_failures':check['point_failures'],'paving':dict(objects=len(s),area_m2=area,basis=Counter(v['confidence']for v in a),triangles_checked=sum(v['triangle_count']for v in s.values()),under_neighbor=sum(v['within_neighbor']for v in s.values()),unsupported=sum(v['no_hit']for v in s.values()),lift_over_30mm=sum(v['over_limit']for v in s.values()),max_lift_m=max(v['max_positive_lift_m']for v in s.values())),'routes':dict(count=len(check['routes']),samples=sum(v['n']for v in routes),gaps=sum(v['miss']for v in routes),soil=sum(v['soil']for v in routes),center_segments=check['static_segments'],crossings=check['crossings']),'initial_soil_only_misses':sum(v['fail']for v in check['paving'].values()),'retest':{k:[round(z['dz_m']*1000,3)for z in row['original_misses']]for k,row in s.items()if row['original_misses']},'interpretation':'retest 单位毫米。首次从铺装顶面仅查土层的三处未命中，见铺装三角面复核。改从上方查相邻承托，负值表示受相邻表面覆盖。'}
    assert q['paving']['unsupported']==q['paving']['lift_over_30mm']==q['routes']['gaps']==q['routes']['soil']==0
    dump(root/'复核摘要.json',q)
    reference={'revision':'R19.3','coordinate_system':read(D/'evidence.json')['frame'],'height':'EGM2008 project display height','core':core,'apron_rectangles':regions[1:],'source':check['source'],'saved':check['sha'],'evidence_basis':{'documented':'原始出处说明的事实或材料类别','photo_estimated':'参照照片与可见特征判断范围或方向','inferred':'尺寸、树位、细部等画面推定','model_readback':'保存网格内部一致性检查，无实地测量'},'parts':[{k:v for k,v in row.items()if k in ['id','name','level','group']}for row in ids.values()],'reference_by_area':ledger['zones'],'paving':[{k:v for k,v in r.items()if k in ['code','zone','title','basis','confidence','area']}for r in a],'observations':'草地、树位与灯杆施工位置均含推定。与 R19.2 同镜头，实景视向近似。仅引用原始资料链接，未附该批实拍原图。','audit':'核对/复核摘要.json'}
    dump(NEW/'evidence.json',reference)
    return ledger,q
def plot(profile):
    points=profile['samples'];n=len(points)
    z=[t for v in points for t in v[1:]if t is not None]
    lo,hi=min(z)-.006,max(z)+.006
    x=lambda r:62+860*r[0]/points[-1][0]
    y=lambda val:18+(hi-val)/(hi-lo)*116
    lines=[]
    for j,color in [(1,'#306249'),(2,'#b44421')]:
        for exists,rows in groupby(points,lambda row:row[j]!=None):
            if not exists:continue
            coords=' '.join(f'{x(r):.1f},{y(r[j]):.2f}'for r in rows)
            lines.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="1.85"/>')
    return f"""<svg viewBox="0 0 948 168" aria-label="{profile['title']}"><rect x="62" y="18" width="860" height="116" fill="#e4eae0"/><g fill="#314e45" font-size="13"><text x="4" y="29">{hi:.3f}</text><text x="4" y="134">{lo:.3f}</text><text x="62" y="157">0 m</text><text x="922" y="157" text-anchor="end">{points[-1][0]:.2f} m</text></g>{''.join(lines)}</svg>"""
def white(ledger):
    profiles={r['view']:r for r in rec('交接剖面.json')['sections']}
    h="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>入口白模与接地</title><style>body{max-width:1240px;margin:24px auto;padding:0 4%;font:16px/1.6 "Microsoft YaHei",sans-serif;color:#173d32;background:#f6f4ed}header,.row{display:flex;justify-content:space-between;gap:14px}section{margin:28px auto;border-top:1px solid #c5cdc3}h2{font-size:21px}img,svg{display:block;width:100%;margin-top:6px}figure{margin:0;flex:1}p{max-width:68em}a{color:#1e5347;text-underline-offset:4px}svg{max-width:1024px}small{color:#405f56}@media(max-width:680px){.row{display:block}figure{margin-top:8px}body{font-size:14px}}</style>
<header><b>康乐园　/　R19.3</b><a href="全区照片.html">返回彩色相册 →</a></header>
<h1>六处入口的白模与地面交接</h1>
<p>以下照片在同一相机下统一使用中性表面，并隐藏部分植被和设施，以便查看台阶、门洞和铺装。四条剖线直接取自重开后的网格，采样间距不超过 18 毫米。绿线为原有地表，橙线为新增铺装，横轴为距离，左侧为项目标高，单位为米。为显示薄层，纵向单独放大。局部盖住接缝的原有路面保留在曲线上。</p>
<p>对新增铺装朝上的 92,170 个三角面，逐个从质心上方投射。783 个采样位置有相邻表面覆盖，最大正向高差 12.51 毫米以内。没有未命中或者高于支承 30 毫米以上的样本。检测覆盖面中心，不能排除所有边角交叠。</p>
<a href="核对/交接剖面.json">查看剖面坐标</a>　<a href="核对/铺装三角面复核.json">查看铺装复核数据</a>"""
    md={};names={r['id']:r['name']for r in ledger['views']}
    for p in sorted((qdir/'clay').glob('*.png')):
        k=p.stem;f=qdir/'clayfinal'/p.name;copy(f,NEW/'照片/white-final'/p.name)
        x=rec('clay/'+k+'.json');y=rec('clayfinal/'+k+'.json')
        assert x['camera']==y['camera']==rec('after/'+k+'.json')['camera']and x['lens']==y['lens']and sha(p)==x['hash']and sha(f)==y['hash']
        md[k]=[x,y]
        h+=f'<section><h2><a href="全区照片.html#{k}">{k}　{names[k]} ↗</a></h2><div class="row">'
        for ver,sub in [('R19.2','white'),('R19.3','white-final')]:
            url='照片/'+sub+'/'+k+'.png'
            h+=f'<figure>{ver}<a href="{url}"><img alt="{ver} {k}" src="{url}"></a></figure>'
        h+='</div>'
        if k in profiles:
            t=profiles[k];h+=f'<p>{t["title"]}　<small>从 {t["a"]} 至 {t["b"]}，共 {len(t["samples"])} 个采样点</small></p>'+plot(t)
        h+='</section>'
    assert len(md)==6;dump(NEW/'核对/中性机位回读.json',md)
    (NEW/'白模与接地.html').write_text(h+'</html>','utf8')
def board(meta):
    sections=['01a','02a','03a','04d','05b','06a','07a','08c','09a','10a','11d','12a','13c','14b','14c']
    data={r['id']:r for r in meta['views']}
    names={r['id']:r['name']for r in meta['zones']}
    doc="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;padding:42px 52px;background:#f6f4ed;color:#193c33;font:22px/1.5 "Microsoft YaHei",sans-serif}header{display:flex;align-items:baseline;justify-content:space-between;padding-bottom:16px;border-bottom:2px solid #bac7bc;margin-bottom:28px}h1{font-size:40px;margin:0}main{display:grid;grid-template-columns:repeat(3,1fr);gap:26px 20px}figure{margin:0}img{display:block;width:100%;aspect-ratio:1.6}figcaption{display:flex;align-items:baseline;gap:14px;padding-top:8px;font-weight:600}b{color:#9b492e}small{margin-left:auto;color:#536960;font:16px 'Microsoft YaHei'}footer{margin-top:24px;border-top:1px solid #bac7bc;padding-top:15px;font-size:18px;color:#52665e}</style><header><h1>康乐园　中轴片区</h1><span>十四区取景　/　R19.3</span></header><main>"""
    for k in sections:
        v=data[k];img=(NEW/v['light']).as_uri()
        title=names[k[:2]] if k!='14c' else '中轴低空总览'
        doc+=f'<figure><img src="{img}"><figcaption><b>{k}</b>{title}<small>+{v["ev"]:.2f} EV</small></figcaption></figure>'
    doc+='</main><footer>Blender 工程取景　·　速览采用提亮检查图，标出各机位曝光补偿。原曝光和同机位修订前后可在「全区照片」中查看。</footer></html>'
    f=cache/'board.html';f.write_text(doc,'utf8')
    with sync_playwright() as pp:
        b=pp.chromium.launch(headless=True,executable_path=str(next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))))
        p=b.new_page(viewport={'width':1672,'height':800})
        for page,n in [(NEW/'白模与接地.html',12),(f,15)]:
            p.goto(page.as_uri())
            assert p.evaluate("Array.from(document.images).filter(img=>img.naturalWidth>0).length")==n
        p.screenshot(path=str(NEW/'十四区速览.png'),full_page=True)
        b.close()
if __name__=='__main__':
    evidence();extra()
    for f in ['sections193.py','publish193.py','edition193.py','atlas193.tpl','checkrun19.py','review_atlas193.py','garden191.py','skyline19.py']:
        copy(D/f,NEW/'复现脚本'/f)
    for f in cache.glob('court-*.json.gz'):copy(f,NEW/'复现脚本/铺装分块'/f.name)
    for f in [cache/'surface.json',cache/'panes.json',*cache.glob('exclude*.npz')]:copy(f,NEW/'复现脚本/铺装分块'/f.name)
    ledger,metrics=write_stats()
    white(ledger);board(ledger)
    print('final',metrics['sha256'],metrics['paving'])
