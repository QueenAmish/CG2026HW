from context1910 import *
from sources1910 import sources
from playwright.sync_api import sync_playwright
from PIL import Image
import shutil,json
listing=[
('P06','林荫路口','逸仙路','以路口、电动车与东侧大树为参照，望向北面的林荫道。实拍右侧有多头园灯，左侧留出望向草坪的空隙。','隐藏旧推定单灯，按照片重建带弧形支臂的园灯，补横枝上的附生叶、路砖的交错分缝与浅凹凸。'),
('P04','林荫北望','逸仙路','观察行走中树干的交叠和行道树之间的光线。','在既有树群上增加随枝面朝向散生的小蕨与嫩梢，保留原树形和路面净空。'),
('P05','抬头看枝叉','逸仙路','从榕树底下向上看，注意横枝顶部和分叉外缘。','附着点由实际三角面选取，叶片朝向与大小随表面法向和高度变化。'),
('L01','榕树下的车','逸仙路','砖道侧边、车后座和两边的大草坪可作为定位参照。','草坪中间保持开敞。低角度看主路砖缝与树荫边界的关系。'),
('L12','近看铺砖','逸仙路','沿车轮附近的暖色中带看向远处，观察压边石和车道分缝。','微分缝顺着路向，用材质表现表面高差。下方原铺板、排水件和道路接合保持原位。'),
('P01','棕榈与北廊','希伦高屋','看门廊上方的两棵棕榈。实拍中一株有多层下垂的枯叶与残柄，另一株树干较清爽。','依据树脚和檐口修订上段弯曲及冠幅，分开老叶与嫩叶，再复核棕榈和屋檐、阳台的三角面。'),
('P02','院前草坡','希伦高屋','从较低处对照低叶覆盖、旧草丛间的泥色和小片黄花。','用匍匐茎与对生叶连接原有斑块，加入刚出土的阔叶、短草芽和少量零星花头。'),
('N04','墙脚石带','希伦高屋','从百叶下面斜看墙根散水和花带。','降低前景空地的规律性。留出浅色散水与墙脚，并让灰缝与湿痕在侧光下有变化。'),
('L09','从台阶看花带','希伦高屋','从柱廊侧面查看草丛如何过渡到路旁。','按手工限定的种植边界渐疏。幼树、门廊台阶和室内入口保持不动。'),
('P03','501 系牌','501 北门','留意斜枝后方的系牌、门口铭牌和砖面。','微调原有牌面和立体文字的颜色、金属度与粗糙度。小字的辨认仍受视角与出图尺寸影响。'),
('N05','窗下与树根','501 北门','北门两旁有低灌木，与树根下的草层相接。','补树下低木和向外散开的对叶。靠近墙根处增加零散的溅水和褪色。'),
('L02','501 门前','501 北门','台阶和车位是需要保持畅通的位置。','新增叶丛退到停车板和主入口外，保留原树脚及灌木。'),
('N02','护养院坡旁','医院与西坡','沿坡观察原有细叶丛、树根和路牌前的空隙。','在西缘低矮的薄弱处补短叶与小芽，保留路口及坡道。'),
('L05','坡边路牌','医院与西坡','从人眼高度看向草地两侧和坡道的扶手。','在细叶层外围补贴地植被，保留原指示牌与坡面。'),
('N03','门诊部墙脚','医院与西坡','从林下看建筑下缘和砖墙的受潮位置。','原有草叶和入口保留，重点处理低处的雨痕。')]
def assemble(test=False):
 refs={r['code']:r for r in read(R10/'evidence.json')['photo']}
 (R10/'实景').mkdir(exist_ok=True)
 for item in refs.values():
    if not (R10/item['local']).exists():shutil.copyfile(R9/item['local'],R10/item['local'])
    assert sha(R10/item['local'])==item['sha256']
 data=[];report=[];final=get10('公开路径整理')['output']
 for k,label,group,observe,change in listing:
    if not k.startswith('P'):
        for ex in ['.json','.png']:shutil.copyfile(I9/'新版'/(k+ex),I10/'原版'/(k+ex))
    pic=[]
    for stage,digest in [('原版',s199),('新版',final)]:
        f=I10/stage/(k+'.png')
        if not f.exists()and test:f=I10/'原版'/f.name
        row=read(f.with_suffix('.json'));assert row['hash']==sha(f)
        if not test:assert row['sha']==digest
        with Image.open(f)as im:assert im.width==int(row['width']);im.verify()
        pic.append((f.relative_to(R10).as_posix(),row))
    a,b=[v[1]for v in pic];delta=float(np.max(np.abs(np.array(a['matrix'])-np.array(b['matrix']))))
    assert delta<.000001 and all(float(a[t])==float(b[t])for t in ['ev','width','mm','samples'])
    data.append(dict(id=k,name=b['name'],category=group,short=label,focus=observe,change=change,before=pic[0][0],after=pic[1][0],mm=b['mm'],ev=b['ev'],width=b['width'],ref=b['ref']))
    report.append(dict(id=k,sha=final,before=a['hash'],after=b['hash'],max_delta=delta,mm=b['mm'],ev=b['ev'],samples=b['samples']))
 raw=json.dumps(dict(shots=data,refs=refs),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
 f=R10/('排版预检.html' if test else '中轴对照.html');f.write_text((D/'detail1910.tpl').read_text('utf8').replace('DATA1910',raw),'utf8')
 if not test:keep10('同机位前后',report)
 return f,data,refs

def board(rows,i):
 variants=[('中轴草坪　/　逸仙路',['P06','P04','P05']),('中轴草坪　/　希伦高屋',['P01','P02','L09']),('中轴草坪　/　北门与西坡',['P03','N05','L05'])]
 title,keys=variants[i];out='''<!doctype html><meta charset=utf-8><style>body{margin:0;background:#f6f4ec;color:#193e36;padding:36px 48px 24px;font:23px/1.55 "Microsoft YaHei",sans-serif}header,figcaption,section,.cols{display:flex;align-items:center;justify-content:space-between;gap:20px}header{border-bottom:2px solid #b9c3b8;padding:0 0 17px}h1{font:700 44px SimSun;margin:0}.cols{padding:13px 0;color:#96542f}.cols b,img{width:49.42%;min-width:0}img{border-radius:4px}figcaption{margin:8px 0 22px}b{font-size:21px}small,footer{color:#617164;font-size:17px}footer{border-top:1px solid #bac7bb;padding-top:12px}</style>'''
 out+=f'<header><h1>{title}</h1><span>中山大学广州校区南校园</span></header><div class="cols"><b>R19.9　原版</b><b>R19.10　修订后</b></div>'
 for k in keys:
    q=next(r for r in rows if r['id']==k);a=(R10/q['before']).as_uri();b=(R10/q['after']).as_uri()
    out+=f'<section><img src="{a}"><img src="{b}"></section><figcaption><b>{k}　{q["name"]}</b><small>{q["mm"]} mm　/　{q["ev"]:.2f} EV</small></figcaption>'
 return out+'<footer>两侧均由保存版场景出图。相机、焦距、采样和曝光保持一致。植物品种、密度与裸土边界为模型推定。</footer>'
def launch(file,data,refs,test=False,archive=False):
 with sync_playwright()as pp:
    exe=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    browser=pp.chromium.launch(headless=True,executable_path=str(exe));p=browser.new_page(viewport={'width':1720,'height':925});errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)));p.on('requestfailed',lambda e:errors.append(e.url))
    if not test and not archive:
        for j,k in enumerate(['逸仙路','希伦高屋','北门与西坡']):
            t=T10/(k+'.html');t.write_text(board(data,j),'utf8');p.goto(t.as_uri());p.wait_for_function('Array.from(document.images).every(x=>x.naturalWidth>0)')
            p.screenshot(path=str(R10/(k+'.png')),full_page=True)
    p.set_viewport_size({'width':1440,'height':965})
    p.goto(file.as_uri());assert not errors,errors
    assert p.locator('#gallery button').count()==len(data)==15
    if not archive:p.screenshot(path=str(T10/'screen.png'))
    for j,q in enumerate(data):
        p.locator('#gallery button').nth(j).evaluate('(e)=>e.click()');assert p.url.endswith('#'+q['id'])
        for mode in ['mix','before','after','draft','photo','zoom']:
            item=refs.get(q['ref'],{})
            b=p.locator('[data-mode='+mode+']')
            if (mode=='photo'and not item.get('local'))or(mode=='draft'and not q.get('draft')):assert b.is_hidden();continue
            b.evaluate('n=>n.click()');p.wait_for_function("document.querySelector('#a').naturalWidth>1 && document.querySelector('#b').naturalWidth>1")
            assert p.locator('#a').get_attribute('src')==(item['local']if mode=='photo'else q['before']if mode=='before'else q['draft']if mode=='draft'else q['after'])
            if mode=='mix':assert p.locator('#b').get_attribute('src')==q['before']
    p.locator('#next').click();assert p.url.endswith('#P06')
    p.locator('[data-mode=mix]').click();p.locator('#bar').press('Home');assert p.locator('#bar').input_value()=='0'
    p.locator('#bar').press('End');assert p.locator('#bar').input_value()=='100'
    p.click('#bright');assert p.locator('#bright').get_attribute('aria-pressed')=='true';p.click('#bright')
    for j,total in enumerate([15,5,4,3,3]):
        p.locator('#filters button').nth(j).click();assert p.locator('#gallery button:visible').count()==total
    for width in [1390,1010,769,412,360]:
        p.set_viewport_size({'width':width,'height':832});assert p.evaluate('document.documentElement.scrollWidth')<=width
    assert not errors,errors
    browser.close()
 if not test and not archive:keep10('离线页面',dict(scene=sha(M10),rows=15,modes=5,passes=True))
 if test:file.unlink()
 print('offline review passed',flush=True)
if __name__=='__main__':
 flag='test' in sys.argv;launch(*assemble(flag),test=flag)
