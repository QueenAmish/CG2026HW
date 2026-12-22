from sites28 import *
from pathlib import Path
from html import escape
from urllib.parse import quote
from PIL import Image
import os
# A local index. It never copies third-party images into the distributable directory.
folder=W/'私有取证'
folder.mkdir(exist_ok=True)
d=next((SCHOOLS/'批次30').glob('000133*'));original=d/'私有取证'
lookup=read(TALK/'实走图册.json')
def link(f):return quote(os.path.relpath(f,folder).replace('\\','/'),safe='/')
def image_tag(f,label):
 assert f.exists(),f
 with Image.open(f)as photo:photo.verify()
 return '<a href="'+link(f)+'" target="_blank" title="打开原始尺寸"><img loading="lazy" alt="'+escape(label)+'" src="'+link(f)+'"></a>'
def row(code,title,subject,sources,caption,url,observation,change,limits):
 data=next(x for x in lookup if x['title']==subject)
 photo=''.join(image_tag(f,caption)for f in sources)
 image=image_tag(RELEASE/data['img'],title+' · 保存模型')
 idx=lookup.index(data)+1
 return f"""<section id="v{code}"><h2><em>{code}</em>{title}</h2>
 <div class="pair"><article><div class="image ref">{photo}</div><p><b>同址记录</b><a href="{url}" target="_blank" rel="noopener">{caption} ↗</a></p></article>
 <article><div class="image model">{image}</div><p><b>校园总图</b><a href="{link(RELEASE/'南校园实走.html')}#{idx}">在图册中打开 ↗</a></p></article></div>
 <div class="facts"><p><b>看得到什么</b>{observation}</p><p><b>改动</b>{change}</p><p><b>待核</b>{limits}</p></div></section>"""
rows=[
 row('01','顺客隆 · 园东路侧','顺客隆',[original/'shop_yct2019.jpg'],'2019 羊城通报道 · 店面与玻璃外街景','https://m.thepaper.cn/newsDetail_forward_5048545',
 '原图左侧能看到竖向门头、宽玻璃门和浅色灯顶。右侧设备背后的两层店面与沿街走拍相符。','将入口从北侧宽翼调整到南侧窄翼，保留内退、门头灯、收银台和货架，并补副阶支承。','2019 年照片带旧联营标记，模型用简化店名。门头颜色、实际步数与门扇分格还需近期照片。'),
 row('02','快递站 · 玻璃门与右侧台阶','快递站门口',[original/'gallery-7.jpg'],'聚宝屋运营方 · 南校区服务站旧照','https://www.jubaowu.com.cn/business',
 '玻璃主门接着前坪，右侧金属门独立升高。照片里的“中山大学南校区”字样和营业信息可与早期学生会记录交叉核对。','撤去整段下沉台阶，主门改为平进，补了金属门前低台、勒脚、门框、玻璃条和两侧花池。入图复核又清掉穿过门洞的旧土带。','参考图拍摄年月未核实。现经营方标志和门向保留推定，模型用中性的“校园快递服务中心”。'),
 row('03','从路西看沿街商铺','园东路的商店',[original/'w23_night_460.50.jpg'],'路过商街的夜间视频 · 07:40.50','https://www.bilibili.com/video/BV1eh4y1F72y/?t=460',
 '从晨光文具、蓝色店面和楼梯到旁边的树干，能读出二层退廊和沿街开间的顺序。','替换三层体量，按两层退廊实建，补上下跑楼梯、店前坡口和三处树穴。复验图采用日光，便于看柱脚和地面关系。','镜头不同向同轴误差未标定，房号和南面店名尚待进一步核实。'),
 row('04','广寒宫南侧球场 · 图幅拼读','广寒宫网球场',[REF/'取证_19_227556_427144.jpg',REF/'取证_19_227556_427145.jpg'],'Esri World Imagery · 相邻图幅 19/227556','https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer',
 '把长楼、校道和广寒宫位置对齐，可以数出四组网球线位、三个白顶。右侧边线被树冠局部遮住。','将旧篮球架与两组篮球标线撤下，按四个双打场布置，补球网、外网、场灯和场间座棚。','图幅日期与细部未测量。灯杆数量、进场门、棚下设施和坡度取值属于工程推定。'),
 row('05','沿长楼看球场与田径场','南侧训练场地',[REF/'field173.jpg'],'飞翔 xmfly · 2024 航拍约 02:53','https://www.bilibili.com/video/BV12mydYWE2o/?t=173',
 '贴近场地的是低矮的长楼和一条校道。球场蓝色的边区与绿色的场心清晰可见。','根据同栋资料接入拖曳水池并复验室内。围网沿球场实际排布另行落基座。','可见场地关系相同，俯角、方位和景深不同。水池深浅端及绿篱个体按用途和场地推定。'),
 row('06','松涛园 · 南弧侧门','弧廊与树荫',[V/'第17批白模验收记录/工作暂存/songtao278/private/wechat-03.png'],'开业资料 · 松涛园侧门','https://mp.weixin.qq.com/s/n6Dnd1btVYhB-0SHPOdkvw',
 '玻璃门外有盆栽和活动牌，短阶顺弧形门廊展开。','沿原弧墙下边和踏步底补实支承，并按门廊尺寸布置前场石板、盆栽和立牌，接回楼内空间。','同址近景只能约束门檐与踏步关系，隐蔽的承托形式按现有校园模型推定。'),
 row('07','西片 · 近街楼群','蒲园的屋顶',[REF/'west48.jpg'],'666花下客666 · 2021 年航拍约 00:48','https://www.bilibili.com/video/BV1Y3411i7wY/?t=48',
 '西片楼间树荫、屋顶设备、浅色修补和不等高围边相互交错。','利用原窗和屋顶坐标增加窗框、局部空调、遮棚、水箱、压顶和沿路种植。','这一组只作街区尺度对读。设备点位和逐窗位置没有逐户查实，仍按背景体量管理。')]
page="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>同址对读 · 351 与园东路</title><link rel="icon" href="data:,"><style>
*{box-sizing:border-box}body{margin:0;background:#f7f5ed;color:#153e35;font:16px/1.75 'Microsoft YaHei UI',sans-serif}header{background:#143d35;color:#f8f0dc}header div,main{width:min(1440px,93%);margin:auto}header div{display:flex;justify-content:space-between;padding:17px 0}header a{color:inherit}h1,h2{letter-spacing:.01em;font-family:'SimSun','Microsoft YaHei UI',serif}h1{font-size:clamp(28px,4vw,50px);margin:30px 0 0}p{margin:0}h2{font-size:clamp(22px,2.3vw,32px);margin:0 0 16px}a{color:#8f4c2f;text-underline-offset:4px;text-decoration:none}a:hover{text-decoration:underline}em{font:25px Georgia;letter-spacing:.04em;color:#ae5232;margin-right:16px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:22px}article p{display:flex;justify-content:space-between;gap:6px;font-size:13px;padding-top:5px}section{margin-top:34px;border-top:1px solid #a3b6a8;padding:24px 0 2px}.image{display:flex;aspect-ratio:1.6;background:#e5e9df;align-items:center;justify-content:center;border-radius:4px;overflow:hidden}.image a{display:block;min-width:0;height:100%;flex:1}.image img{width:100%;height:100%;object-fit:contain}.facts{display:grid;grid-template-columns:1fr 1fr 1fr;gap:25px;font-size:15px;color:#445b50;margin-top:19px}.facts b{display:block;color:#143a32;margin-bottom:4px}.facts p:last-child b{color:#985230}nav{display:flex;gap:24px;margin:13px 0;flex-wrap:wrap}footer{padding:40px 0;font-size:14px;color:#526459}small{color:#56695e}@media(max-width:780px){.pair,.facts{grid-template-columns:1fr}.facts{gap:8px}.facts b{display:inline;margin-right:8px}article p{flex-wrap:wrap}header div{font-size:13px}body{font-size:15px}}
</style></head><body><header><div>中山大学广州南校园　·　R18.9 <a href="../交付R18.9/南校园实走.html">进入实走图册 ↗</a></div></header>
<main><h1>从现场看回模型</h1><p>重点复看顺客隆、快递站和门外的这段校道。点击任一图片可看原始尺寸。</p>
<small>工作站本地核对页。图片按地物关系对读，焦距、光照和视角未严格配准。历史资料只用于判断当时可见的建筑构造。</small>
<nav><a href="#v01">顺客隆</a><a href="#v02">快递站</a><a href="#v03">对街商铺</a><a href="#v04">网球场</a><a href="#v06">松涛园</a><a href="#v07">西片</a></nav>
"""+"".join(rows)+"""<footer>同址影像归原发布方所有。此页仅引用工作站内的取证文件，不在公开交付包内。<a href="../交付R18.9/范围与资料.html">范围与资料 ↗</a></footer></main></body></html>"""
(folder/'同址对读.html').write_text(page.replace('镜头不同向同轴误差未标定','两张图的视点和朝向没有精确标定'),'utf8')
print('ok',len(rows))
