from views197 import *
import shutil,json,sys,collections
from PIL import Image
from playwright.sync_api import sync_playwright
from html import escape
from hashlib import sha256
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
captions={
'L01':('榕下停车','把小电车停在树根外侧，车篮里留了一只布袋，头盔搁在后座。榕树之间仍能望见草坪。'),
'L02':('501 北门','下课后从路口经过，先看到停放的两辆车，再看到入口右侧的立管。停车铺面到门阶前收住。'),
'L03':('马丁堂西墙','六辆车沿西墙错位停放。注意前叉、辐条、脚撑的做法，还有停车带如何接上校道。'),
'L04':('门诊部外','折叠棚靠门的一侧展开，留出中间的台阶。桌边摆了两把椅子，栏杆外的车沿标线停放。'),
'L05':('坡道旁的路牌','在草地边回看护养院。绿框导向牌立在坡道外侧，留出扶手转折和窗前通行空间。'),
'L06':('长凳上的书','学生暂时离座。帆布袋里夹着一本笔记，翻开的书上搁着铅笔，右侧放了一只随行杯。'),
'L07':('折伞与布帽','黑石屋北侧的林间长凳上放着一把收起的弯柄伞。帽檐和布料微微起伏，伞面沿伞骨折拢。'),
'L08':('怀士堂西侧','长凳朝向小径，旁边停着一辆红色单车。分类桶退到另一端的草缘，留出坐下的地方。'),
'L09':('希伦高屋','棕榈附近保留了一排很低的护桩，松弛的细绳顺着幼株起伏。院门和砖墙仍然清晰。'),
'L10':('临时咨询桌','从檐下看棚架、伸缩卡扣和斜撑。桌上有登记夹、笔和泵瓶。整组临时陈设可以在工程中隐藏。'),
'L11':('前篮与支脚','两辆车的轮径和前叉不同。前篮由两根支杆托起，后座放了软包。没有复刻实拍车牌。'),
'L12':('沿逸仙路北行','从接近孩子视线的高度看路边，观察车轮、路砖与树根之间的距离。')}
def atlas(test=False):
 d=read(root197/'evidence.json');r=d['refs'];dir1=root197/'实景';dir1.mkdir(exist_ok=True)
 for k,p in r.items():
    if 'local'not in p:continue
    f=next((D.parent/'全校高精度白模/批次01/000004_马丁堂/开放原图').glob('MT-W1*jpg'))if k=='MT-W1'else root196/p['local']
    assert p['sha256']==sha(f)
    shutil.copyfile(f,root197/p['local'])
 rows=[];am=load197('最终相机核验');cams={x[0]:x for x in am['catalog']}
 logs=[]
 for k,row in views197().items():
    short,note=captions[k];row.update(short=short,note=note);rows.append(row);md={}
    for s,field in [('prior','old'),('final','latest'),('clay','clay'),('neutral','white')]:
        if s in ['clay','neutral'] and int(k[1:])>9:continue
        f=shots197/s/(k+'.png')
        if test and not f.exists():f=shots197/('prior'if s=='final'else 'clay')/(k+'.png')
        with Image.open(f)as im:im.verify()
        md[s]=q=read(f.with_suffix('.json'))
        assert sha(f)==q['hash']
        if not test:
            assert q['sha']==(basehash if s in ['clay','prior']else am['sha'])
            assert q['ev']==row['ev'] and q['mm']==row['mm']
            assert np.max(np.abs(np.array(cams[k][3])-np.array(q['matrix'])))<1.e-5
        row[field]=f.relative_to(root197).as_posix()
    if not test:
        error=max(float(np.max(np.abs(np.array(q['matrix'])-np.array(md['prior']['matrix']))))for q in md.values())
        assert error<1.e-6
        logs.append(dict(id=k,delta=error,ev=row['ev'],outputs=len(md),lens=row['mm']))
 if not test:log197('前后机位矩阵',logs)
 rows.sort(key=lambda x:'L04 L01 L02 L03 L05 L06 L07 L08 L09 L10 L11 L12'.split().index(x['id']))
 data=dict(refs=r,rows=rows)
 f=root197/('排版预检.html'if test else'日常近景.html')
 f.write_text((D/'day197.tpl').read_text('utf8').replace('DAY197',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),'utf8')
 return f,rows,r
def board(rows,side=False):
 h='''<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}body{padding:36px 42px 22px;margin:0;color:#1a4037;background:#f6f4eb;font:22px/1.6 "Microsoft YaHei",sans-serif}header,section,figcaption{display:flex;justify-content:space-between;align-items:center}
 header{border-bottom:2px solid #a3b3a2;padding-bottom:13px;margin-bottom:22px}h1{letter-spacing:2px;font:bold 44px SimSun;margin:0}
 figure{margin:0 0 18px;width:49.3%}img{width:100%;border-radius:6px;display:block}figcaption{padding-top:8px}small{font-size:18px;color:#5d7467}b{color:#a1492b}footer{font-size:18px;border-top:1px solid #a3b3a2;padding-top:14px}</style>'''
 h+='<header><h1>'+('中轴草坪　/　同机位前后'if side else '康乐园里的日常')+'</h1><span>中山大学广州校区南校园　　R19.7</span></header>'
 keys=['L04','L03','L01','L06']if side else ['L04','L02','L03','L06']
 for i,k in enumerate(keys):
    v=next(q for q in rows if q['id']==k)
    for j,tag in enumerate(['old','latest'] if side else ['latest']):
        if (not side and not i%2)or (side and not j):h+='<section>'
        f=root197/v[tag]
        extra=('修订前 · R19.6' if tag=='old' else '修订后 · R19.7')if side else('情境推定'if k=='L06'else'参照同址实拍')
        h+=f'<figure><img src="{f.as_uri()}"><figcaption><div><b>{k}</b>　{v["name"]}</div><small>{extra}</small></figcaption></figure>'
        if (not side and i%2)or(side and j):h+='</section>'
 h+='<footer>Blender 保存版近景。车辆型号、数量与具体摆放为推定。门诊部临时绿棚根据 2026 年 5 月实景制作。各处效果可以在「日常近景」中逐一检查。</footer>'
 return h
def check(test=False):
 f,rows,r=atlas(test)
 with sync_playwright()as pp:
    app=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    b=pp.chromium.launch(headless=True,executable_path=str(app));page=b.new_page(viewport={'width':1600,'height':960})
    errs=[];page.on('pageerror',lambda err:errs.append(str(err)));page.on('requestfailed',lambda req:errs.append(req.url))
    if not test:
        for j,title in enumerate(['四处近景','同机位对照']):
            t=tmp197/(title+'.html');t.write_text(board(rows,bool(j)),'utf8');page.goto(t.as_uri());page.wait_for_function('Array.from(document.images).every(x=>x.naturalWidth>1)')
            page.screenshot(path=str(root197/(title+'.png')),full_page=True)
    page.set_viewport_size({'width':1440,'height':920});page.goto(f.as_uri());assert not errs,errs
    page.screenshot(path=str(tmp197/'desktop.png'));assert page.locator('#thumb button').count()==12
    for i,q in enumerate(rows):
        page.locator('#thumb button').nth(i).evaluate('(x)=>x.click()')
        assert page.url.endswith('#'+q['id'])
        for tag,v in [('new','latest'),('compare','latest'),('clay','white'),('photo',None)]:
            want=q.get(v)if v else r[q['ref']].get('local')
            c=page.locator('button[data-mode='+tag+']')
            if not want:assert c.is_disabled();continue
            c.evaluate('(x)=>x.click()')
            page.wait_for_function('document.querySelector("#show").naturalWidth > 0 && document.querySelector("#old").naturalWidth > 0')
            assert page.locator('#show').get_attribute('src')==want
            if tag in ('clay','compare'):assert page.locator('#old').get_attribute('src')==q['clay' if tag=='clay'else'old']
        page.locator('button[data-mode=new]').evaluate('(x)=>x.click()')
    page.locator('#next').click();assert page.url.endswith('#L04')
    page.locator('[data-mode=compare]').click();page.press('#drag','End');assert page.input_value('#drag')=='100'
    page.locator('[data-mode=new]').click()
    for width in [1366,980,800,768,390,360]:
        page.set_viewport_size({'width':width,'height':846});assert page.evaluate('document.documentElement.scrollWidth')<=width,width
    page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(tmp197/'mobile.png'));b.close()
    assert not errs,errs
 if test:f.unlink()
 else:log197('阅览页测试',dict(views=12,source=load197('最终相机核验')['sha'],modes=['场景','滑动','实景','中性'],passed=True))
 print('page ok',flush=True)
if __name__=='__main__':check('layout'in sys.argv)
