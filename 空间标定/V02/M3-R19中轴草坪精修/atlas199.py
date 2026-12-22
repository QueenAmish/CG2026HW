from views199 import *
from playwright.sync_api import sync_playwright
from PIL import Image
import shutil,json,sys
rows=[
('N02','路牌前的细叶','林下近看','护养院坡旁实拍可见连续的细叶层，树下散着少量枯叶。旧模型在路牌前露出一块光滑的绿面。','缩短内叶，弯下外叶。在大丛之间补矮小侧芽和零散枯叶，使叶丛相接。树下与路边局部留出稀疏带。'),
('N01','榕根的缝隙','林下近看','贴近逸仙路东侧老榕，观察粗根之间的土面，以及土色与叶色如何过渡。','沿实模的根脊分布微小枝梗、碎叶与新芽，根部露土向外围错开。主干、主根和铺装沿用上一版。'),
('N06','长凳前的草地','林下近看','从靠近座板的高度看凳前、两侧石脚下和远离座位的草。','踩踏按使用情境推定。把较重的磨损拆到常落脚的位置，保留中间零散回长的小草。'),
('N03','校医院西北侧','林下近看','低角度看校医院入口西侧。照片中厚密细叶之间仍能看见一小块一小块泥土。','细叶和林间低草有不同高度与生长方向。随树冠空间变化保留草丛密度起伏和地面反光。'),
('N04','希伦高屋墙根','墙脚与路缘','靠近百叶窗和蓝釉通风花砖。实拍中墙基外侧能辨别浅色散水，草在石带边缘结束。','新增两段随墙散水，保留门廊通道。将老地被整丛移出板面，湿痕从墙基向上渐弱。'),
('N05','501 北窗下','墙脚与路缘','看北门旁的树、灌木脚下和沿窗墙面。','补入零散匍匐小叶、卷叶和根际腐屑。砖面增加不连续的低处溅水痕。'),
('N07','黑石屋西门','墙脚与路缘','在浓荫下检查两侧林缘、矮墙脚和门前小径。','沿旧有绿边补细叶和小蕨，保留通往门厅的铺面和门廊原貌。'),
('N08','马丁堂西墙','墙脚与路缘','对比竖牌底脚、行道树和停车带转角。','低矮侧芽延伸到两道石边之间，给车架和连接校道的小径留净空。'),
('T03','逸仙路树根','原位复查','这棵榕树上一轮已修正主干。这次观察地面与木质根之间的过渡。','同一份位置数据同时调节土、草、粗糙度和微小起伏。没有重做树干。'),
('T05','501 入口阶石','原位复查','检查台阶、砖墙下部和侧边种植带的关系。','沿用上一版台阶尺寸和砖面深度，关注墙脚受潮和粗糙度的轻微区别。'),
('L01','逸仙路东侧','步行视角','从榕树旁的车后看向主草坪。','不向草坪中央添加成排灌木。近树根草短且稀，远离树干仍有修剪整齐的开敞草面。'),
('L02','501 北门','步行视角','入口两边的灌木带与停放位置。','保留旧车位，减少树下绿底的均匀度。新增矮叶与铺面错开。'),
('L03','马丁堂停车带','步行视角','从远一些的位置复查导向牌和树旁草缘。','将林下植物限制在绿地，保留从校道到车位的硬铺通路。'),
('L05','护养院坡旁','步行视角','从坡道前回看双柱路牌。','地被向树干、坡角与路缘过渡，保持折返平台、地下窗和指示牌可见。'),
('L08','怀士堂长凳','步行视角','长凳旁保留开阔草地，观察磨损是否集中在凳前。','座位前的土与草参考落脚位置推定，保留长凳两端和后面的连续绿地。'),
('L09','希伦高屋北面','步行视角','从柱廊侧面检查散水、花带和树脚。','浅色石条贴合墙基，处于地被后方。两侧种植高度保持低于窗台。'),
('L12','林荫路北望','步行视角','沿砖路看前方榕树、车轮和草缘。','不改变车道轮廓，保留近处车与树根之间的空间。')]
trials={'N02':('testB','第一轮草叶太直，间距在低机位上特别明显。此试作来自保存前的同向取景，采样和尺寸低于终版。'),
'N01':('testA','第一轮只有地表过渡，露土面积偏大，颜色也偏黄。该图为中途试作。'),
'N04':('testB','浅色石带中间仍有旧草穿出。新版将相应草丛整株回移。该图为中途试作。'),
'N06':('testB','此时已按凳脚拆分磨损带，尚未调整细小草芽和碎屑。该图为中途试作。'),
'L08':('testA','第一轮把长凳前的磨损估计成了一块规则的椭圆。后续按脚点拆分并收小。')}
def files():
 refs=read(root197/'evidence.json')['refs'];q=readback('方位与原照')['306W']
 refs['306W']=dict(where='黑石屋西门旧照，2011 年',local=q['file'],author=q['author'],link=q['source'],sha256=q['sha256'],license=q['license'],date=q['date'],rights=q['rights'])
 (R9/'实景').mkdir(exist_ok=True);(I9/'试作').mkdir(exist_ok=True)
 for k,r in refs.items():
    if k=='avenue':r.pop('link',None)
    if not r.get('local'):continue
    src=(root196 if k=='306W'else R8)/r['local']
    assert sha(src)==r['sha256']
    shutil.copyfile(src,R9/r['local'])
 for k in stations():
    if k[0]!='N':
        for ex in ['.png','.json']:shutil.copyfile(I8/'定稿'/(k+ex),I9/'原版'/(k+ex))
    if k in trials:
        for ex in ['.png','.json']:shutil.copyfile(T9/trials[k][0]/(k+ex),I9/'试作'/(k+ex))
 return refs
def assemble(test=False):
 refs=files();data=[];comparisons=[]
 sig=sha(M9)
 for k,title,cat,focus,change in rows:
    pictures=[]
    for j,side in enumerate(['原版','新版']):
        f=I9/side/(k+'.png')
        if test and not f.exists():f=I9/'原版'/f.name
        r=read(f.with_suffix('.json'))
        with Image.open(f)as im:assert im.width==int(r['width']);im.verify()
        assert sha(f)==r['hash'] and (r['sha']==[s198,sig][j]or test)
        pictures.append((f.relative_to(R9).as_posix(),r))
    a,b=[r for _,r in pictures]
    diff=float(np.max(np.abs(np.array(a['matrix'])-np.array(b['matrix']))))
    assert diff<1e-6 and a['ev']==b['ev']and a['mm']==b['mm']and int(a['samples'])==int(b['samples'])and int(a['width'])==int(b['width']),k
    v=dict(id=k,short=title,name=b['name'],category=cat,focus=focus,change=change,before=pictures[0][0],after=pictures[1][0],mm=b['mm'],ev=b['ev'],width=b['width'],ref=b['ref'])
    if k in trials:
        draft=I9/'试作'/(k+'.png');x=read(draft.with_suffix('.json'));assert x['hash']==sha(draft) and np.max(np.abs(np.array(a['matrix'])-np.array(x['matrix'])))<1.e-6
        v.update(draft=draft.relative_to(R9).as_posix(),why=trials[k][1])
    data.append(v)
    comparisons.append(dict(id=k,before=a['hash'],after=b['hash'],mm=b['mm'],ev=b['ev'],width=b['width'],max_delta=diff))
 raw=json.dumps(dict(shots=data,refs=refs),ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
 f=R9/('草案检查.html'if test else'林下对照.html')
 f.write_text((D/'detail199.tpl').read_text('utf8').replace('DATA199',raw),'utf8')
 if not test:save9('同机位与图像',dict(base=s198,sha=sig,checks=comparisons))
 return f,data,refs

def board(rows,i):
 variants=[('中轴草坪　/　林下对照',['N02','N01','N06','N03']),('中轴草坪　/　墙脚与路缘',['N04','N05','N07','N08']),('中轴草坪　/　步行视角',['L05','L01','L08','L09'])]
 title,keys=variants[i];out='''<!doctype html><meta charset=utf-8><style>body{margin:0;background:#f6f4ec;color:#193e36;padding:36px 48px 24px;font:23px/1.55 "Microsoft YaHei",sans-serif}header,figcaption,section,.cols{display:flex;align-items:center;justify-content:space-between;gap:20px}header{border-bottom:2px solid #b9c3b8;padding:0 0 17px}h1{font:700 44px SimSun;margin:0}.cols{padding:13px 0;color:#96542f}.cols b,img{width:49.42%;min-width:0}img{border-radius:4px}figcaption{margin:8px 0 22px}b{font-size:21px}small,footer{color:#617164;font-size:17px}footer{border-top:1px solid #bac7bb;padding-top:12px}</style>'''
 out+=f'<header><h1>{title}</h1><span>中山大学广州校区南校园</span></header><div class="cols"><b>R19.8　原版</b><b>R19.9　修订后</b></div>'
 for k in keys:
    q=next(r for r in rows if r['id']==k);a=(R9/q['before']).as_uri();b=(R9/q['after']).as_uri()
    out+=f'<section><img src="{a}"><img src="{b}"></section><figcaption><b>{k}　{q["name"]}</b><small>{q["mm"]} mm　/　{q["ev"]:.2f} EV</small></figcaption>'
 return out+'<footer>两侧均由保存版场景出图。相机、焦距、采样和曝光保持一致。植物品种、密度与裸土边界为模型推定。</footer>'
def launch(file,data,refs,test=False,archive=False):
 with sync_playwright()as pp:
    exe=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    browser=pp.chromium.launch(headless=True,executable_path=str(exe));p=browser.new_page(viewport={'width':1720,'height':925});errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)));p.on('requestfailed',lambda e:errors.append(e.url))
    if not test and not archive:
        for j,k in enumerate(['林下对照','墙脚与路缘','步行视角']):
            t=T9/(k+'.html');t.write_text(board(data,j),'utf8');p.goto(t.as_uri());p.wait_for_function('Array.from(document.images).every(x=>x.naturalWidth>0)')
            p.screenshot(path=str(R9/(k+'.png')),full_page=True)
    p.set_viewport_size({'width':1440,'height':965})
    p.goto(file.as_uri());assert not errors,errors
    assert p.locator('#gallery button').count()==len(data)==17
    if not archive:p.screenshot(path=str(T9/'screen.png'))
    for j,q in enumerate(data):
        p.locator('#gallery button').nth(j).evaluate('(e)=>e.click()');assert p.url.endswith('#'+q['id'])
        for mode in ['mix','before','after','draft','photo','zoom']:
            item=refs.get(q['ref'],{})
            b=p.locator('[data-mode='+mode+']')
            if (mode=='photo'and not item.get('local'))or(mode=='draft'and not q.get('draft')):assert b.is_hidden();continue
            b.evaluate('n=>n.click()');p.wait_for_function("document.querySelector('#a').naturalWidth>1 && document.querySelector('#b').naturalWidth>1")
            assert p.locator('#a').get_attribute('src')==(item['local']if mode=='photo'else q['before']if mode=='before'else q['draft']if mode=='draft'else q['after'])
            if mode=='mix':assert p.locator('#b').get_attribute('src')==q['before']
    p.locator('#next').click();assert p.url.endswith('#N02')
    p.locator('[data-mode=mix]').click();p.locator('#bar').press('Home');assert p.locator('#bar').input_value()=='0'
    p.locator('#bar').press('End');assert p.locator('#bar').input_value()=='100'
    p.click('#bright');assert p.locator('#bright').get_attribute('aria-pressed')=='true';p.click('#bright')
    for j,total in enumerate([17,4,4,2,7]):
        p.locator('#filters button').nth(j).click();assert p.locator('#gallery button:visible').count()==total
    for width in [1390,1010,769,412,360]:
        p.set_viewport_size({'width':width,'height':832});assert p.evaluate('document.documentElement.scrollWidth')<=width
    assert not errors,errors
    browser.close()
 if not test and not archive:save9('离线页面',dict(scene=sha(M9),rows=17,modes=6,passes=True))
 if test:file.unlink()
 print('offline review passed',flush=True)
if __name__=='__main__':
 flag='test' in sys.argv;launch(*assemble(flag),test=flag)
