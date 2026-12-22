from context198 import *
import shutil,json,html
from PIL import Image
from playwright.sync_api import sync_playwright
listing=[
 ('T01','木条与手袋','材料近看','长凳的顺纹和帆布在同一束光下能否分开，铜扣与皮提带是否仍可辨认。','沿木板长轴排列纹理，按座面和靠背分开取样。帆布、皮革和纸张分别控制纤维、压纹与哑光反射。'),
 ('T02','窗下砖墙','材料近看','看右侧砖墩和窗下墙。斜光下，旧模型的灰缝像一排黑色窄槽。','仅在 501 直墙与北面砖墩上收浅面砖高差，灰缝保持可读。砖皮逐面取样，单块砖的边缘随原网格变化。'),
 ('T03','榕树根颈','材料近看','观察离地约 60 厘米处。旧模型的树干在根颈上方有一道突出的环形折线。','调整这棵榕树的过渡段，保留根脚和上方枝叉。沿原树皮纹理补出沟槽、斑驳和接近泥土时的渐暗。'),
 ('T04','车轮与铺装','材料近看','对照轮胎与支撑脚的下缘，再看水泥板的表面和接缝。','石料骨料、细孔与旧磨痕使用不同尺度。轮胎、轮辋与车架分别表现粗橡胶、金属和漆面的反光。'),
 ('T05','入口踏步','材料近看','立面和踏面原先的光泽、色调相近。沿踏步鼻口看亮边是否连续。','按表面朝向控制明度和反射粗糙度，补上石材颗粒及磨痕。折边柔化使用 Cycles 着色，踏步轮廓尺寸沿用原模型。'),
 ('T06','绿篷边角','材料近看','看篷面斜光、绿色垂边和铝管的反射差别。','给篷布分配独立织物坐标。伸缩支架使用细拉丝与亮斑变化，保留原有搭接位置。'),
 ('T10','北向山花','建筑与室内','从高处看绿色瓦垄、山花砖面和屋脊。','保留已有瓦件，让釉面光泽随细小凹凸发生变化。砖面在各自网格内取色。'),
 ('T07','黑石屋会见厅','建筑与室内','看壁炉周边的饰面、茶几木框、座椅与帘布。','木件按板面方向铺纹，软席和浅色墙体使用不同的表面起伏。原有灯具、光照和室内布置保持不变。'),
 ('T08','501 讲座室','建筑与室内','留意靠近镜头的桌面、椅背和讲台后的浅墙。','区分木饰面、座椅面料和内墙涂层。室内表面参数按用途推定。'),
 ('T09','希伦高屋会议室','建筑与室内','观察书架层板、桌脚和灰色椅背在顶灯下的层次。','实木、墙面和织物分别使用不同的方向、纹理尺寸与粗糙度。'),
 ('L01','榕树下的车','校园日常','从正常步行距离观察树干转折，再看地面上车轮的落点。','调整树皮细槽、接地暗部和漆面光泽，同时保留中轴草坪的开敞空间。'),
 ('L02','501 北门','校园日常','在入口外对读砖色、窗框、墙脚及石阶。','窗面保留原来的透光关系，增加反光变化。分别处理墙砖与台阶的纹理方向。'),
 ('L03','马丁堂西墙','校园日常','沿导向牌后的西墙看砖列、台基、近处石板和自行车。','按既有实体砖面控制颜色，停车石板加上细颗粒，金属与橡胶保留材质差别。'),
 ('L04','门诊部外','校园日常','同一画面包含 棚布、木椅、单车与大片硬铺。','降低整片铺面的塑料感，标线与混凝土分开处理。临时物件的位置沿用上一版。'),
 ('L05','护养院坡道','校园日常','在树下回看坡面、导向牌和林地层次。','沿坡保持连续材质，分别控制草底、枝叶和牌面涂层的反射。'),
 ('L06','图书馆长凳','校园日常','靠背木板、木条、石脚和随身物件处在不同的受光面。','木板保留各自的色差，帆布、皮提手、杯盖与杯身增加近距离细节。'),
 ('L07','黑石屋林下','校园日常','树下光照较暗，观察帽檐、雨伞和旧木长凳之间的区别。','织物优先表现漫反射和细纹，木条在低角度光线下保留顺纹。'),
 ('L08','怀士堂西侧','校园日常','从小径看长凳、自行车和草地的接触。','保留同一光照下石脚和草地之间的明暗过渡。草丛、短草和树冠叶片分别调节。'),
 ('L09','庭前幼株','校园日常','看幼株和木百叶背后的砖墙。','区分浅墙、砖面与地被，降低叶面刺眼的高光。'),
 ('L10','棚下桌面','校园日常','看咨询牌、桌边、夹板和靠背椅的边缘。','金属、烤漆、纸张和木件分别保留相应光泽。'),
 ('L11','后座与车篮','校园日常','车篮、皮带、包裹和镜杆靠得很近。','分离布面、皮革、轮胎和车架的纹理，让反射随材质变化。'),
 ('L12','沿路北行','校园日常','沿路看砖面、车身和轮胎的受光关系。','控制铺面微起伏和颗粒尺度，车身保留清漆涂层。')]
def inputfiles():
 for f in sorted((shots197/'final').glob('L*.png')):
    p=I8/'对照';p.mkdir(exist_ok=True)
    for src in [f,f.with_suffix('.json')]:
        if not (p/src.name).exists():shutil.copyfile(src,p/src.name)
 refs=read(root197/'evidence.json')['refs'];(R8/'实景').mkdir(exist_ok=True)
 for k,p in refs.items():
    if 'local'in p:
        file=root197/p['local'];assert sha(file)==p['sha256']
        if not (R8/p['local']).exists():shutil.copyfile(file,R8/p['local'])
        p['approx']=p['approx'].replace('。','。')
    if k=='avenue':p.pop('link',None)
 return refs
def assemble(test=False):
 refs=inputfiles();data=[];checks=[]
 expected=sha(M8)
 for k,short,category,focus,description in listing:
    pics=[]
    for idx,side in enumerate(['对照','定稿']):
        f=I8/side/(k+'.png')
        if test and not f.exists():f=I8/'对照'/f.name
        meta=read(f.with_suffix('.json'))
        assert sha(f)==meta['hash']
        assert (test and idx)or meta['sha']==[s197,expected][idx]
        with Image.open(f)as im:
            assert im.width==int(meta['width'])
            im.verify()
        pics.append((f.relative_to(R8).as_posix(),meta))
    a,b=[p[1]for p in pics]
    assert a['ev']==b['ev'] and a['mm']==b['mm'] and int(a['width'])==int(b['width']) and int(a['samples'])==int(b['samples']),k
    diff=float(np.max(np.abs(np.subtract(a['matrix'],b['matrix']))))
    assert diff<.000001,(k,diff)
    data.append(dict(id=k,short=short,category=category,name=b['name'],ev=b['ev'],mm=b['mm'],width=b['width'],before=pics[0][0],after=pics[1][0],focus=focus,change=description,ref=b['ref']))
    checks.append(dict(id=k,lens=b['mm'],matrix_delta=diff,exposure=b['ev'],samples=b['samples'],width=b['width'],before=a['hash'],after=b['hash']))
 page=(D/'detail198.tpl').read_text('utf8').replace('DATA198',json.dumps(dict(shots=data,refs=refs),ensure_ascii=False).replace('</','<\\/'))
 dest=R8/('预览排版.html'if test else'材质对照.html');dest.write_text(page,'utf8')
 if not test:record('同机位核对',dict(base=s197,final=expected,images=checks))
 return dest,data,refs
def board(rows,i):
 variants=[('中轴草坪　/　近看四处',['T01','T02','T03','T05']),('中轴草坪　/　室内与屋面',['T10','T07','T08','T09']),('中轴草坪　/　步行视角',['L01','L03','L04','L06'])]
 title,keys=variants[i];out='''<!doctype html><meta charset=utf-8><style>body{margin:0;background:#f6f4ec;color:#193e36;padding:36px 48px 24px;font:23px/1.55 "Microsoft YaHei",sans-serif}header,figcaption,section,.cols{display:flex;align-items:center;justify-content:space-between;gap:20px}header{border-bottom:2px solid #b9c3b8;padding:0 0 17px}h1{font:700 44px SimSun;margin:0}.cols{padding:13px 0;color:#96542f}.cols b,img{width:49.42%;min-width:0}img{border-radius:4px}figcaption{margin:8px 0 22px}b{font-size:21px}small,footer{color:#617164;font-size:17px}footer{border-top:1px solid #bac7bb;padding-top:12px}</style>'''
 out+=f'<header><h1>{title}</h1><span>中山大学广州校区南校园</span></header><div class="cols"><b>R19.7　原版</b><b>R19.8　修订后</b></div>'
 for k in keys:
    q=next(r for r in rows if r['id']==k);a=(R8/q['before']).as_uri();b=(R8/q['after']).as_uri()
    out+=f'<section><img src="{a}"><img src="{b}"></section><figcaption><b>{k}　{q["name"]}</b><small>{q["mm"]} mm　/　{q["ev"]:.2f} EV</small></figcaption>'
 return out+'<footer>两侧均由保存版场景出图。相机、焦距、采样和曝光保持一致。材料的色调、磨损与粗糙度按场景推定。</footer>'
def launch(file,data,refs,test=False,archive=False):
 with sync_playwright()as pp:
    exe=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    browser=pp.chromium.launch(headless=True,executable_path=str(exe));p=browser.new_page(viewport={'width':1720,'height':925});errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)));p.on('requestfailed',lambda e:errors.append(e.url))
    if not test and not archive:
        for j,k in enumerate(['近看四处','室内与屋面','步行视角']):
            t=T8/(k+'.html');t.write_text(board(data,j),'utf8');p.goto(t.as_uri());p.wait_for_function('Array.from(document.images).every(x=>x.naturalWidth>0)')
            p.screenshot(path=str(R8/(k+'.png')),full_page=True)
    p.set_viewport_size({'width':1440,'height':965})
    p.goto(file.as_uri());assert not errors,errors
    assert p.locator('#gallery button').count()==len(data)==22
    if not archive:p.screenshot(path=str(T8/'screen.png'))
    for j,q in enumerate(data):
        p.locator('#gallery button').nth(j).evaluate('(e)=>e.click()');assert p.url.endswith('#'+q['id'])
        for mode in ['mix','before','after','photo','zoom']:
            item=refs.get(q['ref'],{})
            b=p.locator('[data-mode='+mode+']')
            if mode=='photo'and not item.get('local'):assert b.is_hidden();continue
            b.evaluate('n=>n.click()');p.wait_for_function("document.querySelector('#a').naturalWidth>1 && document.querySelector('#b').naturalWidth>1")
            assert p.locator('#a').get_attribute('src')==(item['local']if mode=='photo'else q['before']if mode=='before'else q['after'])
            if mode=='mix':assert p.locator('#b').get_attribute('src')==q['before']
    p.locator('#next').click();assert p.url.endswith('#T01')
    p.locator('[data-mode=mix]').click();p.locator('#bar').press('Home');assert p.locator('#bar').input_value()=='0'
    p.locator('#bar').press('End');assert p.locator('#bar').input_value()=='100'
    for j,total in enumerate([22,6,4,12]):
        p.locator('#filters button').nth(j).click();assert p.locator('#gallery button:visible').count()==total
    for width in [1390,1010,769,412,360]:
        p.set_viewport_size({'width':width,'height':832});assert p.evaluate('document.documentElement.scrollWidth')<=width
    assert not errors,errors
    browser.close()
 if not test and not archive:record('离线页面',dict(scene=sha(M8),rows=22,modes=5,passes=True))
 if test:file.unlink()
 print('offline review passed',flush=True)
if __name__=='__main__':
 flag='test' in sys.argv;launch(*assemble(flag),test=flag)
