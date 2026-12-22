from center194 import *
import numpy as np,shutil,os,html,json
from urllib.parse import quote
from PIL import Image
from plan194 import folder
from shots194 import cameras
from playwright.sync_api import sync_playwright
cases=[
(115,306,'黑石屋','黑石屋','原有同栋网格从错位处移回 306 号地块。西门前低分叉树、南侧宽根颈榕形树和北缘斜干分别建模。白刷高度、树种和精确位置为推定。',['11f'],[('校方修缮史','BS-FUND'),('西入口照片','BS-WGB-W')]),
(91,305,'希伦高屋','希伦高屋 · 姜立夫旧居','同址资料显示此楼在黑石屋以东、陈寅恪故居以南。重做北门两根白柱、返廊双券、南向柱廊和组合瓦顶。建筑朝向有校方资料，平面和陈设为推定。',['11h','11a'],[('校方图文','Photo')]),
(89,304,'美臣屋二号','美臣屋二号 · 陈耀真、毛文书故居','从旧版单层体量改为两层主体、地下室和阁楼。结合照片中的门券、木窗、旧檐带和两座烟囱。西侧入口、内部办公布局为推定。',['11c'],[('校方沿革','Campus'),('近期实拍','Photo')]),
(81,501,'第四寄宿舍','原岭南大学附中第四寄宿舍','北面开敞廊道与三层房间沿原长边布置。依据校方道路图和历史记录区分东侧 501 与西侧 502。门廊净空已重查，细部开间和屋面坡度有推定。',['07f','07e'],[('道路方位','E081-MAP'),('校史','E081-HISTORY')]),
(80,279,'护养院','马应彪夫人护养院','按实照重建三层、北侧绿瓦雨篷、底层拱窗与浅色竖带。入口步道接康乐路，灯具连同配光移到侧面。医护与教学功能分区为推定。',['10e'],[('同址实拍','080-N26'),('校内楼号','080-REGISTER')]),
(124,277,'校医院','校医院 · 南校园门诊部','根据保护图则与同址影像分开处理长翼、东转翼、北门楼和后方退层。两组楼梯通往各层，东入口位置和各诊室设备布局为推定。',['10f','10c'],[('医院北门','CLINIC-N24'),('保护图则','HZ69')]),
(288,335,'图书馆西阶','图书馆 · 西阶林荫','保留原有两跑台阶，校正西阶地砖、石面与题字材质。重做两侧弯干和横向大枝，补入坡肩地被与套接灯座。图书馆沿用原楼，本轮只改入口环境。',['04d','04e'],[])]
diff={'11f':'看西门前的白刷主干、树下地被和石径。R19.3 的黑石屋在另一地块，未挪用旧坐标作对照。','11c':'同机位可看清原单层暗窗体量变为两层砖屋，现场入口朝向仍需补证。','11a':'此处旧版显示黑石屋，修订后是 305 号的北门双柱与北阶。','11h':'双层南廊和东侧两个回转拱跨。实景主枝与模型树位未做测绘配准。','07f':'北向外廊沿坡延伸。注意门前石阶下口与两侧散水。','07e':'由校道看向穿堂和楼梯，上层外廊连续开敞。','10e':'康乐路转向门厅，入口中段的推定灯杆已退往路侧。','10f':'从门前树阵看诊疗入口、侧阳台和门上琉璃檐。','10c':'从低空看长翼、东翼与老树的关系。场外背景止于本次切片。','04d':'沿原西阶轴线观察横枝、入口柱列、台阶、题字和红砖路的相对位置。','04e':'从较远端查看西阶两侧绿化和前坪。前景树冠厚度与光照为推定。'}
terms={'exterior':'外观斜视','entry':'门厅近景','north_entry':'北门细部','wall_site':'入口与墙脚','roof':'屋面','section':'剖面','interior':'首层室内','north':'北面','east':'东面','south':'南面','west':'西面','upper_room':'楼上房间','loggia':'南面柱廊','stair_section':'楼梯剖切','stairs':'楼梯与平台','guest_room':'客房','vault':'拱顶','spiral_close':'螺旋梯','gallery_L2':'二楼廊道','treatment':'诊疗室','dentistry':'牙科设施','radiography':'影像设备','interview_107':'107 室','microphone_103':'103 室话筒','north_portal':'北门'}
def rel(p):return Path(os.path.relpath(p,here)).as_posix()
def cp(p,q):
 q.parent.mkdir(exist_ok=True,parents=True)
 if not q.exists()or sha(p)!=sha(q):shutil.copyfile(p,q)
 return rel(q)
def data194():
 survey=read(report/'总图独立回读.json');rec0=read(NEW/'核对/分区资料与机位.json')
 out=dict(region=rec0['area'],blocks=[],paths=rec0['lines'],zones=[])
 footprints=read(job/'avoid.json')['blocks']
 for i,r in ids.items():out['blocks'].append(footprints.get(str(i),r['shape']['coordinates'][0]))
 for i,number,short,name,note,selected,sources in cases:
    xy=np.array(ids[i]['shape']['coordinates'][0][:-1]).mean(axis=0)
    z=dict(part=f'{i:03}',id=str(number),name=name,short=short,note=note,views=[],whites=[],loc=np.round(xy,2))
    if i!=288:
        d=folder(i);m=read(d/'model.json');r=survey['bodies'][str(i)]
        z.update(file=quote(rel(d/'model.blend')),doc=quote(rel(d/'资料与建模依据.md')),counts=f"{r['layers']} 层位　/　{r['rooms']} 登记空间　/　{r['fixtures']} 组陈设")
        ev={v['id']:v for v in read(d/'evidence.json')['records']}
        z['sources']=[[t,ev[k].get('url')or ev[k]['source_url']]for t,k in sources]
        keys=['exterior','section','interior']+['floor_'+f['id'] for f in m['levels']]+[j for j in terms if j not in ('exterior','section','interior')]
        for j in keys:
            f=d/'visual'/(j+'.png')
            if not f.is_file():continue
            title=terms.get(j,j.replace('floor_','层位 · '))
            z['whites'].append(dict(key=f'{number}-{j}',src=cp(f,here/'白模取景'/str(number)/f.name),caption=title))
    else:
        z.update(sources=[rec0['zones'][3]['links'][0],['馆藏分布','https://library.sysu.edu.cn/node/111']],counts='原楼沿用　/　两株近景树　/　两盏庭灯')
    for k in selected:
        f=here/'巡检照片/review'/k;meta=read(f.with_suffix('.json'));assert meta['source']==survey['sha'] and sha(f.with_suffix('.png'))==meta['hash']
        bright=f.with_name(k+'-shade.png');assert sha(bright)==meta['shade']
        v=dict(key=k,caption=k+'　'+cameras()[k][1],diff=diff[k],src=rel(f.with_suffix('.png')),light=rel(bright),ev=meta['added'])
        if (NEW/'照片/after'/(k+'.png')).is_file():
            p=rec('after/'+k+'.json')
            assert np.allclose(meta['camera'],p['camera'],atol=1.e-6)and p['lens']==meta['lens']
            v['old']=cp(NEW/'照片/after'/(k+'.png'),here/'前版同机位'/(k+'.png'))
        z['views'].append(v)
    out['zones'].append(z)
 auditlog('六栋照片索引',out)
 js=json.dumps(out,ensure_ascii=False,default=lambda a:a.tolist()).replace('</','<\\/')
 (here/'六栋巡检.html').write_text((D/'album194.tpl').read_text('utf8').replace('MODEL_DATA',js),'utf8')
 return out
def board(data):
 h="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><style>*{box-sizing:border-box}body{margin:0;color:#1b3d33;background:#f6f4ed;padding:40px 52px 32px;font:21px/1.65 "Microsoft YaHei",sans-serif}header,figcaption{display:flex;align-items:center;justify-content:space-between}header{border-bottom:2px solid #c4ccbf;padding-bottom:17px;margin-bottom:28px}h1{margin:0;font-size:43px}main{display:grid;grid-template-columns:1fr 1fr;gap:27px 26px}figure{margin:0}img{width:100%;display:block;aspect-ratio:1.6}b{font:600 23px system-ui;color:#9a4d2e}strong{font-size:23px}figcaption{margin-top:10px}small{font-size:17px;color:#506659}footer{margin-top:26px;padding-top:15px;border-top:1px solid #becdbd;font-size:18px;color:#496055}</style><header><h1>中轴片区　六栋建筑</h1><div>中山大学南校园　 /　R19.4</div></header><main>"""
 for z in data['zones'][:6]:
    m=z['views'][0]
    h+=f"""<figure><img src="{(here/m['light']).as_uri()}"><figcaption><strong><b>{z['id']}</b>　{z['short']}</strong><small>{m['caption']}　+{m['ev']:.2f} EV</small></figcaption></figure>"""
 f=job/'overview.html';f.write_text(h+'</main><footer>全部画面从同一份 Blender 合并工程重开取景。此页使用提亮检查图，原曝光、分层平面与室内见「六栋巡检」。</footer></html>','utf8')
 with sync_playwright() as pp:
    b=pp.chromium.launch(headless=True,executable_path=str(next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))))
    p=b.new_page(viewport={'width':1660,'height':820})
    err=[];p.on('pageerror',lambda e:err.append(str(e)))
    p.goto(f.as_uri());assert p.evaluate('Array.from(document.images).every(x=>x.naturalWidth>1)')
    p.screenshot(path=str(here/'六栋速览.png'),full_page=True)
    p.goto((here/'六栋巡检.html').as_uri())
    assert p.url.endswith('#11f'),err
    count=0
    for j,z in enumerate(data['zones']):
        p.locator('#menu button').nth(j).click()
        assert p.locator('#name').text_content()==z['name']
        for row,qid in [('views','film'),('whites','white')]:
            for t,q in enumerate(z[row]):
                p.locator('#'+qid+' button').nth(t).evaluate('b=>b.click()')
                p.wait_for_function('document.querySelector("#photo").naturalWidth>0')
                assert p.url.endswith('#'+q['key'])
                if q.get('old'):
                    p.click('#pair');p.press('#range','End');assert p.input_value('#range')=='100';p.click('#normal')
                count+=1
    for w in (1270,820,385):
        p.set_viewport_size({'width':w,'height':824});assert p.evaluate('document.documentElement.scrollWidth')<=w
    assert not err,err
    b.close()
 print('reviewed',count,'photos')
if __name__=='__main__':board(data194())
