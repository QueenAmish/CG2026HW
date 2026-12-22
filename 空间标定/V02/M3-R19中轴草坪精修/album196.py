from context196 import *
from pathlib import Path
from urllib.parse import unquote
from html import escape
from PIL import Image
import json,os,zipfile
from playwright.sync_api import sync_playwright
def content(final=True):
    prev=read(NEW/'核对/分区资料与机位.json')
    refs=readback('方位与原照');rows=readback('机位与原照对应')
    ledger=readback('最终相机核验')
    cams={x[0]:x for x in ledger['catalog']};support=[]
    for r in rows:
        k=r['id'];images=[];fields=[]
        for stage in ['before','after']:
            file=root196/'机位'/stage/(k+'.png')
            if not file.exists() and not final:file=temp196/'second_pass'/(k+'.png')
            with Image.open(file)as im:im.verify()
            meta=read(file.with_suffix('.json'));assert meta['hash']==sha(file)
            fields.append(meta);r[stage]=Path(os.path.relpath(file,root196)).as_posix()
            if stage=='before':assert meta['source']==parentSig
            elif final:assert meta['source']==ledger['sha']
        left,right=fields
        assert abs(left['mm']-right['mm'])<1.e-6 and left['ev']==right['ev']and left['shift_y']==right['shift_y']
        diff=float(np.max(np.abs(np.array(left['matrix'])-np.array(right['matrix']))))
        shift=float(np.max(np.abs(np.array(cams[k][3])-np.array(right['matrix']))))
        assert diff<1.e-6 and shift<1.e-5 and abs(cams[k][4]-right['mm'])<1.e-4,(k,shift)
        pic=root196/'机位/light'/(k+'.png')
        if final or pic.exists():
            assert right['light_sha']==sha(pic)
            r.update(light_ev=right['light_ev'],light='机位/light/'+pic.name)
        else:r.update(light_ev=0.,light=r['after'])
        support.append(dict(camera=k,pair_matrix_max=diff,saved_camera_max=shift,ev=left['ev'],lens=left['mm'],shift=left['shift_y']))
    if final:journal('相机矩阵和曝光对读',support)
    groups=[]
    hints={
    81:('501','第四寄宿舍','北门、两侧窗列与楼梯方向。屋顶中央山花按北照调整，两端的精确尺寸为推定。','https://ssa.sysu.edu.cn/node/3999'),
    89:('304','美臣屋二号','原西门假设已撤回。北门、院墙、弧窗和西墙构件均按两张斜向与正向照片重审。','https://www.sysu.edu.cn/news/info/1961/246961.htm'),
    91:('305','希伦高屋','北门用照片定位，南廊参考校方文献。照片墙后、卧梁纵深和树位未作现场测量。','https://wgb.sysu.edu.cn/article/222'),
    124:('277','校医院','交叉核查四面、折翼、阳台和屋面。保护图则附图仅在本机资料目录内读取。','https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=71'),
    80:('279','护养院','门诊部照片左侧为护养院西墙。坡道只按可见折点和项目标高估计，不作测绘说明。','https://ghzyj.gz.gov.cn/gkmlpt/content/10/10678/post_10678213.html'),
    115:('306','黑石屋','保留近期门口树干的刷白。2011 年旧照只用于核对色窗、弧边和庭灯。','https://wgb.sysu.edu.cn/article/201'),
    0:('路','逸仙路','草坪保持开敞。使用方位接近的照片观察树冠和行进方向，未推定每株树的准确身份。','https://www.sysu.edu.cn/news/info/2171/897521.htm')}
    for n,(no,label,hint,link)in hints.items():
        xy=frames[n].o if n else (61.,-33.)
        groups.append(dict(unit=n,number=no,label=(no+'　'if n else'')+label,pin=list(xy),hint=hint,link=link))
    order='50a 50b 50c 30a 30b 35a 35d 35b 35c 27a 27b 27c 27d 27e 27f 27g 79c 79a 79b 36a 13e'.split()
    rows=sorted(rows,key=lambda r:order.index(r['id']))
    for r in rows:
        if r['id']=='79c':r['fact']='低端与折接按实景方向估计。西墙窗前露出两处半地下窗，向西接既有校道；远端纵深与落位仍属推定。'.replace('；','，')
        if r['id']=='27g':r['fact']='低空核对长翼、北折端和分段屋面。保护范围图仅作平面参照。远处可见切片边界。'
    block=[v['shape']['coordinates'][0]for v in ids.values()]
    block[list(ids).index(115)]=read(job/'avoid.json')['blocks']['115']
    return dict(refs=refs,rows=rows,groups=groups,region=prev['area'],blocks=block,paths=prev['lines'])
def renderpage(a,public=False):
    a=json.loads(json.dumps(a,ensure_ascii=False))
    if public:
        for v in a['refs'].values():
            if v.get('private'):v['file']=''
    raw=json.dumps(a,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    return (D/'atlas196.tpl').read_text('utf8').replace('SCENE196',raw)
def board(a,real=True):
    rows={p['id']:p for p in a['rows']}
    keys=['50a','30a','35a','79c']if real else['50a','30b','35a','27b','27f','79c']
    h="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;padding:38px 45px 26px;background:#f7f5ee;font:21px/1.5 'Microsoft YaHei',sans-serif;color:#163d33}header,figcaption,.heads{display:flex;align-items:center;justify-content:space-between;gap:15px}h1{font-size:42px;margin:0}header{border-bottom:2px solid #c5cdbf;padding-bottom:12px}.heads{padding:12px 0;color:#9a462b;font-size:20px;font-weight:600}.heads span{width:49.5%}section{display:grid;grid-template-columns:1fr 1fr;gap:16px}img{width:100%;aspect-ratio:4/3;object-fit:contain;display:block;background:#e1e6dc}figcaption{margin:6px 0 18px}b{color:#99482f}small{font-size:16px}footer{padding-top:12px;color:#4e6659;border-top:1px solid #b7c9bd;font-size:16px}a{color:#245448}</style>"""
    h+='<header><h1>康乐园　'+('实景与模型'if real else'模型修订对照')+'</h1><div>广州南校园　 /　 R19.6</div></header>'
    h+='<div class="heads"><span>'+('现场照片　 /　2026.05.12' if real else '修订前　 /　R19.5')+'</span><span>修订后　 /　R19.6</span></div>'
    for k in keys:
        v=rows[k];z=a['refs'][v['ref']]
        x=root196/(z['file']if real else v['before']);y=root196/(v['light'] if real else v['after'])
        sub='方位差约 %.1f°　·　模型提亮 +%.2f EV'%(abs(v['heading_offset']),v['light_ev'])if real else '同相机、焦距和曝光'
        h+=f'<section><img src="{x.as_uri()}"><img src="{y.as_uri()}"></section><figcaption><strong><b>{k}　</b>{v["name"]}</strong><small>{sub}</small></figcaption>'
    if real:h+='<footer>左列照片 © 瑞丽江的河水，Wikimedia Commons，CC BY-SA 4.0。各原图未裁切。原始链接和署名见「图源与许可」。右列为 Blender 取景，位置与焦距近似，遮挡和植被保留推定。</footer>'
    else:h+='<footer>同机位复验用图。两列均为 Blender 网格取景，不同采样数以及渲染尺寸会影响细部观感。</footer>'
    return h+'</html>'
def test(a):
    with sync_playwright() as pp:
        browser=pp.chromium.launch(headless=True,executable_path=str(next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))))
        p=browser.new_page(viewport={'width':1500,'height':985});errs=[];p.on('pageerror',lambda err:errs.append(str(err)));p.on('requestfailed',lambda r:errs.append(r.url))
        for b,tag in [(True,'实景与修订'),(False,'六处前后')]:
            f=temp196/(tag+'.html');f.write_text(board(a,b),'utf8');p.goto(f.as_uri());assert p.evaluate("Array.from(document.images).every(x=>x.naturalWidth>0)")
            p.screenshot(path=str(root196/(tag+'.png')),full_page=True)
        p.goto((root196/'多向实景对照.html').as_uri())
        assert not errs,errs
        assert p.locator('#nav button').count()==7 and p.locator('#gallery button').count()==21
        p.screenshot(path=str(temp196/'screen196.png'))
        for j,z in enumerate(a['groups']):
            p.locator('#map .pin').nth(j).dispatch_event('click');assert p.locator('#nav button.active').text_content()==z['label']
        for i,row in enumerate(a['rows']):
            p.locator('#gallery button').nth(i).evaluate('(el)=>el.click()')
            assert p.url.endswith('#'+row['id'])
            p.wait_for_function('Array.from(document.querySelectorAll("#pair img")).every(x=>x.naturalWidth>1)')
            if row['ref']:
                assert p.locator('#a').get_attribute('src')==a['refs'][row['ref']]['file']
                p.click('#lift');p.click('#lift')
            p.click('[data-m=old]');assert p.locator('#a').get_attribute('src')==row['before']
            p.click('[data-m=slide]');p.press('#slider','End');assert p.input_value('#slider')=='100'
            p.click('[data-m=old]')
        p.click('#next');assert p.url.endswith('#50a');p.click('#prev');assert p.url.endswith('#13e')
        for width in [1400,800,380]:
            p.set_viewport_size({'width':width,'height':815});assert p.evaluate('document.documentElement.scrollWidth')<=width
        assert not errs,errs;browser.close()
    print('Gallery, metadata, map, images and controls passed',flush=True)
def publish():
    a=content();page=renderpage(a)
    (root196/'多向实景对照.html').write_text(page,'utf8')
    test(a)
    journal('阅览页测试',dict(rows=len(a['rows']),map_pins=len(a['groups']),sha=sha(target196),passed=True))
if __name__=='__main__':publish()
