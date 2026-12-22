from base23 import *
from urllib.parse import quote
geo='https://gp.sysu.edu.cn/article/4872'
nf='https://static.nfnews.com/content/202411/11/c10241960.html'
mainarea='https://huacheng.gz-cmc.com/pages/2024/11/11/SF12901525cb9b97328aef476aa1aafc.html'
ground='https://zwc.sysu.edu.cn/article/437'
ref2016='https://commons.wikimedia.org/wiki/File:Swasey_Hall_of_Lingnan_University_03_2016-05.jpg'
refeast='https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/227548/427146'
rows=[
('怀士堂广场','弧边与前场','怀士堂 · 往北门前看','沿两侧校道之间的弧线看过去。前场横向打通，两处为旧树位让出的缺口已经补齐，树位向靠近楼体的种植带收拢。',nf,'北立面与弧形草坪'),
('怀士堂正面','双塔正面','怀士堂 · 双塔正面','正中留出通向门廊的开敞视线。绿色通花砖分段嵌在砖墩内，两座悬山顶加深出挑。近地机位可同时核对草坪与铺面的分界。',ref2016,'2016 年北面原照'),
('门廊与台阶','门廊近景','怀士堂 · 柱头与门廊','沿两根前柱向上查看叠涩柱头、深色窗扇和陶格。校徽图形为简化浮雕，构造尺寸依据照片估计。',ref2016,'正面细节'),
('英东田径场','田径场全景','英东 · 田径场全景','沿弧形看台红、黄、蓝三色座排检查连续性。六段因旧推测树位被截断的座排重新贯通，树干和低植被避开座席及楼梯。',geo,'英东运动会地面照片'),
('英东看台','看台侧面','英东 · 从跑道看座排','白色前栏、彩色台阶和后栏形成连续层次。两段看台之间保留灰色楼梯，后排树冠可从栏杆上方伸出。',geo,'跑道与观众区'),
('东区步道','宿舍间步道','东区 · 通往园东路','旧步道停在绿地中。新铺面顺原坡接到道路，绿化从路缘向外过渡。三条补接均属模型推定。',refeast,'138 栋一带的正射影像'),
('东区宿舍','东区宿舍','东区 · 院间树冠','航片可辨楼间树带与林冠开口。新增树位在校道、建筑和原树之间筛选，树冠位置没有被当作精确树干坐标。',ground,'161、162 栋东侧的绿化记录'),
('02 四墩与东区院落','东区鸟瞰','东区 · 片区鸟瞰','树冠在多排宿舍之间展开。对照东侧操场、入口和道路净空。局部航片的视角偏移与拍摄时间仍有不确定性。',refeast,'卫星影像'),
('03 图书馆至一教中轴','中轴灰带','中轴 · 楼下的灰带','按原网格分开通用场地、建筑入口与独立道路。部分楼侧改为种植面，图书馆前庭、台阶和保留的维护通道仍然使用硬铺。',mainarea,'中轴建筑与实地照片'),
('图书馆西侧','图书馆西侧','图书馆 · 西侧引道','这一处主要用来检查保留区域。入口台阶和引道维持原位，本轮没有统一改用草面。','https://commons.wikimedia.org/wiki/File:中山大学南校园_-_图书馆_-_2026-05-12_01.jpg','西入口照片'),
('05 怀士堂及红楼街区','红楼街区','怀士堂 · 中轴南端','正交鸟瞰可见广场接入两侧校道的关系，近处细节请切换到前场和门廊相机。',nf,'怀士堂斜向实景'),
('校园全图','全校总图','南校园 · 同方向全图','同一总图的材质代表色和几何投影。分区之外仍含体量建筑，未逐栋核准的灰色区域保留原有状态。',mainarea,'校园图集')]
oldshots={'怀士堂正面':'实景机位/05 怀士堂','英东田径场':'实景机位/06 英东田径场与球场','东区宿舍':'实景机位/02 东区宿舍院落','图书馆西侧':'实景机位/03 图书馆西门引道'}
def copybase():
 for k,*rest in rows:
    if k=='英东看台':continue
    if k in oldshots:
        ref=OLD/(oldshots[k]+'.png');j=OLD/'记录'/(ref.stem+'.json')
    elif k[:2]in ('02','03','05'):
        ref=OLD/'各区鸟瞰'/(k+'.png');j=OLD/'记录'/(ref.stem+'.json')
    elif k=='校园全图':
        ref=VIEWS/'R184_校园总览.png';j=ref.with_suffix('.json')
    else:continue
    shutil.copyfile(ref,PRE/(k+'_原版.png'));shutil.copyfile(j,PRE/(k+'_原版.json'))
def html(for_release):
 template=(BASE21/'green.html').read_text('utf8')
 template=template.replace('草木之间','前场与树荫').replace('绿地对照','同机位复核').replace('R18.3　绿地复核','R18.5　建筑与环境').replace('从树根到道路边缘，沿十个地面机位回看校园。','从怀士堂到东区宿舍，查看同一场景的地面、树冠与建筑变化。')
 href=MAIN.name if for_release else MAIN.as_uri()
 folder='检查图/东区与怀士堂/' if for_release else '对照/'
 a=template.index('<nav>');b=template.index('</nav>')
 template=template[:a]+'<nav><a href="'+('校园导览.html' if for_release else '地面照片核对.html')+'">'+('校园导览' if for_release else '地面照片核对')+'</a><a href="技术报告.md">技术记录</a><a href="'+href+'">Blender 总图 ↗</a>'+template[b:]
 a=template.index('<details>');b=template.index('</main>',a)
 template=template[:a]+"""<details><summary>取景、修改依据与限制</summary>
<p>左右为 R18.4 和 R18.5 的模型画面。选择「原场」和「修订」可单独查看，也可点开原图。看台侧面使用新版单图。地面图由 Blender Cycles 从保存总图取景，裁去部分远景。远景留白不作为建设现状证据。鸟瞰按视口材质代表色显示，近处细草随相机距离淡出。</p>
<p>地面实景用于判断位置，航片用于估计轮廓和密度，校内登记道路和建筑控制落位。新增连接、具体树位、构件尺寸、色泽与铺装板缝属于推定。来源链接指向公开页面，不随包分发未经许可的现场照片。</p></details>
"""+template[b:]
 template=template.replace('原场　R18.2','原场　R18.4').replace('修订　R18.3','修订　R18.5').replace("dir='检查图/绿地/'","dir='"+folder+"'")
 template=template.replace('R18.3 地表修订','R18.5 现场修订').replace('R18.2 原场','R18.4 原场')
 a=template.index('const cards=');b=template.index('let cur=',a)
 template=template[:a]+'const cards='+json.dumps(rows,ensure_ascii=False)+';const where=cards.map(v=>v[1]);\n'+template[b:]
 template=template.replace('id="desc"></p>','id="desc"></p><a id="ref" style="color:#8a4228;text-decoration:underline" target="_blank" rel="noopener"></a>')
 template=template.replace('cur===10','cur>=7').replace('function setSplit(p){split=',"function setSplit(p){if(cur===4)p=0;split=")
 a=template.index(' cur=i;let [key');b=template.index(" $('seq').textContent",a)
 template=template[:a]+""" cur=i;let [key,label,title,desc,ref,src]=cards[i];let sky=i===11,air=[7,8,10,11].includes(i);
 zoom(false);$('old').src=dir+key+(i===4?'_更新.png':'_原版.png');$('now').src=dir+key+'_更新.png';
 stage.style.aspectRatio=sky?'2280/1830':air?'1.5':'1.6';$('title').textContent=title;$('desc').textContent=desc;
 $('meta').textContent=air?'正交视图  /  材质代表色':'Cycles  /  模型画面';
 $('ref').href=ref;$('ref').textContent='取景依据 · '+src+' ↗';
 document.querySelector('.actions .group').style.display=i===4?'none':'flex';
 split=i===4?0:42;stage.style.cursor=i===4?'default':'ew-resize';
"""+template[b:]
 template=template.replace('怀士堂 · 往北门前看','怀士堂 · 北面广场')
 if (PRE/'英东看台_原版.png').exists():
    template=template.replace("i===4?","i===-1?").replace("cur===4)","cur===-1)").replace("看台侧面使用新版单图。","")
 template=template.replace('R18.5　建筑与环境','R18.5　建筑与环境')
 (DELIVERY if for_release else HOME).joinpath('现场对照.html').write_text(template,'utf8')
def evidence():
 field=HOME.parent/'M4-南校园三分钟宣传片/表演/英东/本机/英东资料'
 store=[('怀士堂北广场','弧形草坪边缘开敞，树池靠近楼体两侧。校庆陈设有特定时间背景，本轮未把它固定在草坪上。',WORK/'nfd-11.jpg','怀士堂广场',nf,'南都 2024 年图组'),
 ('怀士堂正面','双塔窗间有绿色通花条与砖墩，前方为硬铺及草地。模型的校徽与局部雕饰仍为简化。',WORK/'nfd-03.jpg','怀士堂正面',nf,'南都 2024 年图组'),
 ('门廊柱与窗格','绿色格带位于前柱和塔楼的砖框内。照片为较早时期，用于核对构造。',HALL/'开放原图/02_2016北面.jpg','门廊与台阶',ref2016,'猫猫的日记本 · CC BY-SA 4.0'),
 ('英东座排','在跑道及场内照片能看清的段落，座排连续，楼梯承担通行。照片与模型的观察方向不同，不能逐段量取尺寸。',field/'geo26_15.jpg','英东看台',geo,'中山大学地理科学与规划学院 · 2026 年运动会'),
 ('看台背后的树','从场内看向有棕榈的一侧，树干在后栏杆之外。下图右侧为整体校核机位，其余树的精确位置并非实测。',field/'geo26_03.jpg','英东田径场',geo,'中山大学地理科学与规划学院 · 2026 年运动会')]
 details=[]
 page='''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>现场取证与模型 · R18.5</title><link rel="icon" href="data:,"><style>body{max-width:1480px;color:#193c32;padding:20px 4.5% 40px;margin:auto;background:#f6f4ed;font:16px/1.7 system-ui,sans-serif}article{border-top:1px solid #bfccbf;padding:18px 0 30px}section{display:grid;grid-template-columns:1fr 1fr;gap:20px}img{display:block;width:100%;height:auto}a{color:#87462e}h2,p{margin:3px 0 12px}small{display:block;margin-bottom:8px}nav{float:right}@media(max-width:850px){section{grid-template-columns:1fr}}</style><nav><a href="现场对照.html">返回版本对照</a></nav><h1>地面照片与模型</h1><p>工作站内部核对 · 点击照片看原图。拍摄角度与时间不同，仅对读画面中可辨认的构造和树位。请勿转发本机参考材料。</p>'''
 for title,desc,src,view,url,credit in store:
    rel='对照/'+view+'_更新.png'
    page+=f'<article><h2>{title}</h2><p>{desc}</p><section><div><small>实景　<a href="{url}">{credit} ↗</a></small><a href="{src.as_uri()}"><img src="{src.as_uri()}"></a></div><div><small>模型　R18.5</small><a href="{rel}"><img src="{rel}"></a></div></section></article>'
    details.append(dict(label=title,observations=desc,link=url,credit=credit,source_sha=digest(src),model=view))
 (HOME/'地面照片核对.html').write_text(page+'</html>','utf8')
 write(QA/'现场取证.json',dict(photos=details,scope='2024 前场照片、2016 构造、同址运动会地面视角与本机正射核对；未进场测绘。',facts='图示有门廊、两侧种植带、前场及连续座排。',inferred='具体位置、铺装尺寸、纹样比例、植被及廊下构造补全。'))
if __name__=='__main__':
 copybase();html(False);html(True);evidence()
