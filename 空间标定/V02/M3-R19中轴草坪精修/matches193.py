"""Private side-by-side index. No copies of source images in the review package."""
from base193 import *
from urllib.parse import unquote,quote
from html import escape
from playwright.sync_api import sync_playwright
outdir=ref.parent
target=outdir/'全区实景对照R19.3.html'
def href(p):return quote(Path(os.path.relpath(p,outdir)).as_posix()) 
def write_page():
 data=read(NEW/'核对/分区资料与机位.json')
 views={r['id']:r for r in data['views']}
 zref={r['id']:r for r in data['zones']}
 previous=json.JSONDecoder().raw_decode((outdir/'中轴多角度实景对照.html').read_text('utf8').split('const data=')[1])[0]
 earlier={r['hint'].split(' · ')[1]:r for r in previous}
 sources=read(ref/'sources.json')
 fixed={'507':(D.parent/'第17批白模验收记录/工作暂存/public067/取证私存/26-08-28-6.jpg','2026 年南面实拍','bd7371aa4b363a4b03389c3b787e495ec2f37cd54d8ca5a7042c9437d5e18418'),
 'LQ':(D.parent/'全校高精度白模/批次05/000135_梁銶琚堂/取证暂存/市保护照片2026.png','2026 年市保护资料','f9e75c92ba8b5fed0f9b43c1b7491b597e7c00eb6b09cfce6efb0807897770ea')}
 pairs=[
 ('01a','537-N','十友堂北面重点看花墙上的开口与小树。枝下净空和门前植被厚度仍有推定。'),
 ('02a','m209','用铺石中线找北门，参考图是修缮前的季节状态。'),
 ('03a',None,'校方资料为 550 栋南向正视图。以入口和左右开间核对，点击左侧原始页面。'),
 ('04a','lib193_7','先看乔木的覆盖宽度与主枝走势。实景中横枝向入口上方伸展，模拟树冠间留缝更大。'),
 ('04d','lib193_2','以台阶、石栏和门厅对齐。实景树荫更重，踏步色泽和修缮痕迹待细化。'),
 ('05a','MT-W1','马丁堂长墙与西南角斜视。观察树干与外墙的间距，实景自行车没有逐辆复建。'),
 ('05b','martin192_5','格兰堂街角主要核对入口的开敞范围，路灯实际位置待核。'),
 ('06a','507','从南面核对外廊、柱列、门前铺石与草地分界。'),
 ('07a','ya193_3','以中间券门辨认广场。照片视点偏高，场地深度和石板规格按门前台阶估计。'),
 ('08c','LQ','参考合图中的东向宽阶和挑檐。横幅随活动变化，未作为固定构件。'),
 ('09a','NF03','按双塔中线核对开口与草坪弧边，注意季节造成的树冠差异。'),
 ('09b','school192_9','怀士堂另一面保留高干棕榈，避免将南侧树列套到北侧草坪。'),
 ('10a',None,'校方校工会旧址照片仅用于核对建筑。历史影像不能确定今天的绿化和路砖。'),
 ('11d','chen193_7','西门外有向内合拢的斜干和厚树冠。保留通向台阶的林间空隙，树体细部仍为推定。'),
 ('11e','chen193_7','近看门口树干、根脚和台阶。实景树干有刷白，现场个体位置与模型仅近似。'),
 ('12a','hs193_1','正对北侧林庭。比较扇叶的形态、坐像偏移与两侧植被。'),
 ('12b','hs193_8','从侧面看草地与棕榈的层次，侧逆光和影像年份不同。'),
 ('12d','hs193_3','核对坐像、底座和主入口的关系，地面砖缝和小径宽度仍需近距实测。'),
 ('12e','hs193_10','由侧面看坐像与旧路面的关系。原图地面早于本版采用的铺装修订。'),
 ('13a','imgSet_7','侧向实景用来比较底座尺度、低篱和开阔空间，模型为正视。'),
 ('13c','lane192_1','树下视线沿校道延伸。对照分叉、偏冠和道路两边的草缘。'),
 ('14b','pav192_11','从亭侧看石栏、台阶和树下通道，保留亭身外围的开口。'),
 ('14c','along192_3','实景俯拍用于核对林带和开敞绿地的范围。模型从低空斜看，边缘是切片终点。')]
 items=[];sections=[];images=0
 for k,code,comment in pairs:
    v=views[k];z=zref[k[:2]];label,url=z['links'][0];path=None
    if code in fixed:
        p,label,digest=fixed[code];assert sha(p)==digest;path=href(p)
    elif code in earlier:
        record=earlier[code];path=record['left'];url=record['url'];label=record['title']+' · '+record['hint'].split(' · ')[-1]
        if not path:
            local=outdir/'补图192'/(code+'.jpg')
            assert sha(local)==next(r['sha256']for r in read(OLD/'evidence.json')['references192']if r['code']==code)
            path=href(local)
        assert (outdir/unquote(path)).is_file(),path
    elif code:
        path=href(ref/(code+'.jpg'));url=sources[code]['page'];label='同址参考 · 拍摄日期未核实'
    mode='light' if v['highlight'] else 'after'
    exp=(' · 提亮 +'+str(v['ev'])+' EV')if mode=='light'else''
    left=('<a href="'+path+'"><img src="'+path+'" alt="实拍"></a>') if path else '<a class="external" rel="noreferrer" target="_blank" href="'+escape(url)+'">打开校方图文　↗<br>本地只保留出处链接</a>'
    images+=int(bool(path))+1
    img=href(NEW/v[mode]);back=href(NEW/'全区照片.html')+'#'+k
    if k[:2]not in sections:
        items.append('<h2 id="z'+k[:2]+'">'+z['id']+'　'+z['name']+'</h2>');sections.append(k[:2])
    items.append(f'<article><div class="grid"><div>{left}<a class="credit" href="{escape(url)}" rel="noreferrer" target="_blank">实景　{escape(label)} ↗</a></div><div><a href="{img}"><img src="{img}" alt="{v["name"]}"></a><a class="credit" href="{back}">模型　{k} · {v["name"]}{exp} →</a></div></div><p>{comment}</p></article>')
 assert len(sections)==14
 nav=''.join(f'<a href="#z{i}">{i}　{zref[i]["name"]}</a>' for i in sections)
 page="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中轴片区 · 同址实景与模型</title>
<style>body{margin:auto;max-width:1420px;padding:20px 4%;font:16px/1.7 "Microsoft YaHei",sans-serif;background:#f5f2ea;color:#173e34}h1,h2,p{margin:8px 0}h2{margin-top:34px;font-size:23px}p{max-width:65em}a{color:#225543;text-underline-offset:4px}.credit{display:block;font-size:14px;margin-top:7px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px}img,.external{display:grid;place-items:center;text-align:center;width:100%;height:auto;aspect-ratio:1.6;object-fit:contain;background:#e6e7df}header{display:flex;flex-wrap:wrap;justify-content:space-between;color:#93432a}article{padding:17px 0 20px;border-top:1px solid #ccd3c9}nav{margin:15px 0;display:flex;gap:9px;flex-wrap:wrap}nav a{background:#e1e8dd;font-size:14px;border-radius:6px;padding:6px 10px;text-decoration:none}@media(max-width:720px){.grid{grid-template-columns:100%}h1{font-size:26px}body{font-size:14px}}</style>
<header><b>康乐园　/　中轴片区 R19.3</b><a href="../中轴草坪R19.3/全区照片.html">全部 50 个机位 →</a></header><h1>同址实景与模型</h1><p>左侧为不同年份的参考照片或校方原文，右侧为工程取景。视角、焦距与季节并未逐一配准。点模型标题查看同机位修改前后，点图片查看原尺寸。</p><p>仅供本机核查。实拍照片留在各自取证目录，权利归原作者所有。</p>"""
 target.write_text(page+'<nav>'+nav+'</nav>'+''.join(items)+'</html>','utf8')
 with sync_playwright() as pp:
    b=pp.chromium.launch(headless=True,executable_path=str(next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))))
    pg=b.new_page();pg.goto(target.as_uri())
    broken=pg.evaluate('Array.from(document.images).filter(q=>q.naturalWidth===0).map(q=>q.src)')
    assert not broken,broken
    assert pg.locator('img').count()==images
    pg.set_viewport_size({'width':390,'height':812});assert pg.evaluate('document.documentElement.scrollWidth')<=390
    b.close()
 print(len(sections),'zones',len(pairs),'pairs',images,'images')
if __name__=='__main__':write_page()
