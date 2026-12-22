from center195 import *
from views195 import views
import json,os,csv,html,shutil,sys,re
from PIL import Image
from playwright.sync_api import sync_playwright
from urllib.parse import unquote,urlsplit
from html.parser import HTMLParser
places=[
 (91,'305','希伦高屋','希伦高屋 · 博雅学院','一楼有办公室，二楼有会议室。活动实拍能辨认长桌、黑色座椅、玻璃书柜和屏幕。动线及家具按东侧房间试排，座数及具体房号未核实。',[('校方会议照片','https://lac.sysu.edu.cn/news/1408560.htm'),('红楼资料','https://wgb.sysu.edu.cn/article/222')],[
 ('31a','从长桌望向北窗','校正长桌与两侧座椅，后方增设落地屏幕与玻璃柜。核查窗格及室内侧灰泥。'),
 ('31b','会议室与两侧通道','两层东侧隔墙向西调整约 49 厘米，门扇随墙移动。原窗洞位置保留。'),
 ('11a','北门双柱和树下入口','在相同的树下位置观察校牌和北窗。外墙保留红砖，室内侧改为浅色抹灰。'),
 ('11h','南面上下两层廊道','低角度复核砖拱、栏板和白柱，保留开敞底廊的深度与朝向。')]),
 (124,'277','校医院','校医院 · 南校区门诊部','医院 2024 年文章图示门前硬铺和黄线。义诊记录显示活动在三楼，照片可见浅绿隔帘和橙褐地砖。诊室门位、器械组合及广场尺寸仍按模型推定。',[('门前实景','https://www.gzsys.org.cn/article/28527'),('三楼现场','https://www.gzsys.org.cn/article/28148')],[
 ('32a','门诊入口与黄线','对照外墙砖色、深色门窗、灯具、双语院牌及入口前的铺地。门扇保持通行状态。'),
 ('10f','从林间校道望向前院','将原有窄路接入约 61 平方米的硬铺前院。调整两处推定树位，左侧增加一株向院内伸展的老树。'),
 ('31c','从门口看三层诊室','保留原诊桌与病人座椅，增设电脑、墙上设备带、诊床和帘轨。桌位与通行留白按房间尺度布置。'),
 ('31d','诊床与隔帘转角','可看见顶面吊点、弯折处轨道、帘环、褶帘与床边踏凳。设备为视觉模型。')]),
 (80,'279','护养院','马应彪夫人护养院','北门照片可见柱牌、门廊、矮花池与停放的自行车。花池长度、车型、树下种植和候诊厅布局含推定。',[('正面与亭式门楼','https://www.sina.cn/news/detail/5338286220642398.html'),('校方楼号表','https://inc.sysu.edu.cn/article/481')],[
 ('10e','校道与护养院前庭','约 22 平方米的前院顺着既有地面铺设，石边与灌木分组处理。两辆自行车停在一侧，门前保持通行。'),
 ('32b','砖柱竖牌与门廊','门牌按北立面尺度布置，补了木护墙和吸顶灯。日间关闭门廊灯。'),
 ('31h','登记和候诊入口','从门口检查顶棚、等候区和内走道照度。墙上简化标识和内部布局为推定。')]),
 (81,'501','第四寄宿舍','原第四寄宿舍 · 社会学与社会工作系','校方讲座通知可确认 103 室的使用。教室内部开间、座位和廊灯间距依旧为推定。',[('103 室活动','https://ssa.sysu.edu.cn/node/3999'),('校史资料','https://www.sysu.edu.cn/news/info/1961/247001.htm')],[
 ('31e','103 室后排视角','沿原有灯壳定位发光面与配光。讲台、座椅和前排过道均保留。'),
 ('32e','二楼外廊','沿廊柱看向转折处。六盏新增廊灯只在两处启用，主体沿用自然光。'),
 ('07f','北侧坡道与三层开间','从入口侧向检查地面、上层廊道和窗后亮度。主体轮廓未变。')]),
 (89,'304','美臣屋二号','美臣屋二号 · 陈耀真、毛文书故居','同址影像用于核对西向候选入口的石券、门牌和旧檐带。室内房间位置、院额、桌椅和细部尺寸属于推定。',[('旧居实拍','https://www.sina.cn/news/detail/5337964607443466.html'),('校方沿革','https://www.sysu.edu.cn/news/info/1961/246961.htm')],[
 ('31g','一楼东北讨论室','讨论室补顶灯和台面资料。另将两层南侧隔墙挪离窗洞，保留原外墙尺度。'),
 ('32c','券门与石阶','检查踏步两侧短栏，门头及墙面小牌补充辨识细节。'),
 ('11c','从南北向校道望向旧居','在林下观察入口、室内外明暗及两座烟囱所在的屋面。')]),
 (115,'306','黑石屋','黑石屋 · 西翼会见厅','校方修缮资料与接待活动报道确认黑石屋用途，家具与灯具按现有西翼实体布置。门前树木的分叉与根颈参照西向实景，精确树位仍待测。',[('修缮记录','https://edf-edaao.sysu.edu.cn/article/624'),('校史','https://www.sysu.edu.cn/news/info/1961/246961.htm')],[
 ('31f','壁炉前会谈区','西翼原有的壁炉、茶几和座椅用作定位。增加两处顶灯配光，核对墙面和原有门套。'),
 ('11f','榕树围合的西门','复看主干之间的视线、根颈与人行道边缘。西门外通往各层的路线列在下方。'),
 ('32d','从院灯旁看西门台阶','使用靠近树干的侧向机位，展示树枝遮挡与门牌的实际关系。')])]
def build():
 r=read(V/'总图独立回读.json');walk=read(V/'室内漫游核验.json')
 sig=r['sha'];assert sha(delivery)==sig==walk['sha']
 assert not any(v['fail']for v in walk['trips'])
 assert len(walk['trips'])==19
 db={'places':[],'rows':[],'sha':sig,'parent':sig0}
 cams=views()
 for n,k,short,title,notes,links,photos in places:
    route=[dict(index=a['index'],length=a['length'],title=a['title'].split(' · ')[-1],level=a['level'])for a in walk['trips']if a['unit']==n]
    db['places'].append(dict(id=k,unit=n,short=short,label=title,evidence=notes,links=links,routes=route))
    for code,label,note in photos:
        q=dict(id=code,group=k,name=label,note=note)
        m=[]
        for stage,sha0 in [('before',sig0),('after',sig)]:
            x=R/'照片'/stage/(code+'.png');a=read(x.with_suffix('.json'))
            assert sha(x)==a['hash']and sha0==a['source'],code
            with Image.open(x)as im:im.verify()
            q[stage]=x.relative_to(R).as_posix();m.append(a)
        assert m[0]['ev']==m[1]['ev']and m[0]['lens']==m[1]['lens'] and np.allclose(m[0]['camera'],m[1]['camera'],atol=1.e-7,rtol=0.)
        q.update(focal=m[1]['lens'],ev=m[1]['ev'],kind='室内'if code.startswith('31')else'室外')
        db['rows'].append(q)
 assert len(db['rows'])==20
 wr('逐栋影像',db)
 (R/'从门前到室内.html').write_text((D/'atlas195.tpl').read_text('utf8').replace('DATA195',json.dumps(db,ensure_ascii=False).replace('</','<\\/')),'utf8')
 return db
def board(db):
 files={r['id']:r for r in db['rows']}
 h="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;padding:40px 50px 27px;font:22px/1.5 "Microsoft YaHei",sans-serif;background:#f7f5ed;color:#173f37}header,figcaption{display:flex;align-items:baseline;justify-content:space-between;gap:12px}header{margin-bottom:19px;border-bottom:2px solid #c0cec3;padding-bottom:13px}h1{font-size:42px;margin:0}main{display:grid;grid-template-columns:1fr 1fr 1fr;gap:21px 20px}figure{margin:0}img{width:100%;display:block;aspect-ratio:1.6;object-fit:contain}figcaption{font-size:20px;margin-top:7px}strong{font-weight:650}span{font:650 21px system-ui;color:#9e5437}small{color:#52655f}footer{border-top:1px solid #c0cec3;margin-top:22px;padding-top:15px;font-size:17px}</style><header><h1>康乐园　从门前到室内</h1><div>中山大学南校园　 /　 R19.5</div></header><main>"""
 for k in ['11a','10f','10e','31a','31c','31h','07f','11c','11f','31e','31g','31f']:
    f=files[k];h+=f'<figure><img src="{(R/f["after"]).as_uri()}"><figcaption><strong><span>{f["group"]}</span>　{f["name"]}</strong><small>{k}</small></figcaption></figure>'
 h+='</main><footer>六栋建筑 · 同列上下对应外景与室内　｜　全部画面由 Blender 存盘模型取景，室内陈设与局部尺寸含推定。</footer></html>'
 p=W/'board.html';p.write_text(h,'utf8')
 with sync_playwright() as pp:
    b=pp.chromium.launch(headless=True,executable_path=str(next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))))
    pg=b.new_page(viewport={'width':1772,'height':865})
    errors=[];pg.on('pageerror',lambda e:errors.append(str(e)))
    pg.goto(p.as_uri());assert pg.evaluate('document.images.length===12&&Array.from(document.images).every(i=>i.naturalWidth>1)')
    pg.screenshot(path=str(R/'总览.png'),full_page=True)
    pg.set_viewport_size({'width':1390,'height':920});pg.goto((R/'从门前到室内.html').as_uri())
    assert pg.url.endswith('#31a')and not errors
    assert pg.locator('#nav button').count()==6 and pg.locator('#film button').count()==20 and pg.locator('#paths p').count()==19
    for el in pg.locator('#nav button').all():el.click()
    pg.click('[data-mode=compare]');pg.press('#slider','End')
    assert pg.input_value('#slider')=='100' and pg.is_visible('#old')
    pg.press('#slider','Home')
    for i,r in enumerate(db['rows']):
        pg.locator('#film button').nth(i).evaluate('e=>e.click()')
        assert pg.url.endswith('#'+r['id'])and pg.locator('#old').get_attribute('src')==r['before']and pg.locator('#new').get_attribute('src')==r['after']
        pg.wait_for_function("document.querySelector('#new').naturalWidth>0&&document.querySelector('#old').naturalWidth>0")
    pg.click('[data-mode=old]');pg.click('#next');assert pg.url.endswith('#31a')
    pg.click('[data-mode=new]');pg.click('#prev');assert pg.url.endswith('#32d')
    pg.click('#next')
    for w in [1390,790,375]:
        pg.set_viewport_size({'width':w,'height':920})
        assert pg.evaluate('document.documentElement.scrollWidth')<=w
        if w==1390:
            pg.evaluate('document.documentElement.scrollHeight')
            pg.screenshot(path=str(W/'checkpage.png'))
    b.close();assert not errors,errors
 print('verified 20 paired views, 6 buildings, 19 routes',flush=True)
if __name__=='__main__':board(build())
