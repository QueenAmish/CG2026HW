from detail22 import *
import json
def build():
 rows=[
 ['球场东门','园东湖 · 球场入口','看红色运动面层怎样接到草地。柱脚在场内独立落座，浅色收边在开口处降低，门前铺面连接外侧步道。','近景/球场东门_近景','近景/球场东门_定版','围网初装','接边修订'],
 ['南区路肩','生命科学楼 · 北侧支路','近处的深灰窄带来自 408 栋入口铺面与道路的重叠。修订后车行面连续，靠草一侧铺石并设排水箅。画面右侧红楼为 415 栋，柱脚另有两组放大对照。','绿地/南区路肩_原场','近景/南区路肩_柱脚复核','原场　R18.2','修订　R18.4'],
 ['415 西南端','415 栋 · 西南角柱座','去掉树木遮挡的独立外壳检查。旧壁柱与坡地之间露出接近一米的墙脚，修订后下端与勒脚共同接地。','近景/415西南端_前','近景/415西南端_后','原柱脚','补齐后'],
 ['415 南立面','415 栋 · 南立面','沿墙脚看相邻壁柱。新柱座沿用上部轴线和退台关系，底缘随各自的地面高度变化。','近景/415南立面_前','近景/415南立面_后','原柱脚','补齐后'],
 ['415 西侧踏步','415 栋 · 西侧踏步','这根壁柱下方有两级踏面。下沿在实测的模型折点处变高约 88 毫米，分别接住两侧。','近景/415西侧踏步_前','近景/415西侧踏步_后','原柱脚','补齐后'],
 ['园东路树脚','园东路 · 树根与路肩','关注树干底部、贴地的伏根和脚下薄土。湿润处与干土的反光不同，矮灌、贴地叶和弓形长叶的尺度也各有变化。','绿地/园东路树脚_原场','近景/园东路树脚_定版','原场　R18.2','修订　R18.4'],
 ['柱脚压边','球场东侧 · 立柱与石边','沿立柱向下看钢柱、底板和石座。围网的下横杆在场面上方留缝，边石与基础独立。',None,'近景/柱脚压边_定版','','场边近看'],
 ['步道交口','门外 · 从场地接到步道','入口铺面沿原有坡度延伸。观察近处横向步道和新铺面相遇的位置，检查板边与草根的退让。',None,'近景/步道交口_定版','','交口近看'],
 ['南区雨箅','排水位置 · 石材与金属','近看顺坡路缘、槽底与排水构件。沟槽、间距、色泽和箅位属于模型设计推定。',None,'近景/南区雨箅_定版','','路缘近看'],
 ['园东近根','园东路 · 伏根入土','沿树皮走向看根部向土中变细。树干位置取自总图，根系的分布和实际树种未逐株实测。',None,'近景/园东近根_定版','','树下近看'],
 ['隔湖看球场','园东湖 · 对岸球场','用与原总图相同的相机看对岸。树带之间可以辨认球架与围网，入口细节请切回第一处查看。','环境/湖岸全景_特写','近景/隔湖看球场_定版','原场　R18.2','修订　R18.4'],
 ['球网压脚','球场 · 网丝与横杆','实体网丝随透视逐渐变密。远景为加载范围的边界，仅用于判断网丝，不据此推断背景完成度。',None,'近景/球网压脚_定版','','网丝近看'],
 ['全校总览','总图 · 地表颜色连续性','原鸟瞰漏掉了对象指定的有效材质。新总览统一读取方式，消除 658 段共边的旧色差。总览按视口代表色绘制，请在近景检查实际材质。','环境/R182_校园总览','近景/R184_校园总览','原场　R18.2','修订　R18.4']]
 s=(BASE21/'green.html').read_text('utf8')
 s=s.replace('南校园_连续绿地R18.3.blend',HOST.name).replace('草木之间','场边与林下').replace('R18.3　绿地复核','R18.4　近景复核').replace('从树根到道路边缘，沿十个地面机位回看校园。','从园东湖的场边，到生命科学楼的路肩。')
 s=s.replace('<a href="场地实景对照.html">校道与广场</a>','<a href="绿地近景对照.html">草地前一版</a>')
 start=s.index('<details>');end=s.index('</main>',start)
 s=s[:start]+"""<details><summary>取景、依据和待核范围</summary>
<p>首组比较围网初装和接边完成后的模型。415 栋三组白模单独检查同坐标楼体和地面。其余可拖动的近景比较 R18.2 与 R18.4，原场和修订使用同机位、同焦距。单图项目可放大细看。近景由保存版重开后对局部取景，远处不加载的物体可能形成空白。</p>
<p>园东湖对岸球场围栏依据使用者的现场记忆。七组场地按冻结场界和原设施挑选，柱高、网格、具体开口、接路方案及其余场地围网均属推定。18 个开口中有 6 个沿已有道路接通。另 3 组与既有标线、设备或有效场地存在冲突，暂未加网。</p>
<p><a href="技术报告.md">制作与复验 ↗</a>　<a href="复核/近景/evidence.json">球场依据 ↗</a>　<a href="复核/近景/穿过场门.json">接路断面 ↗</a>　<a href="打开说明.md">查看场景 ↗</a></p>
</details>
"""+s[end:]
 s=s.replace("dir='检查图/绿地/'","dir='检查图/'")
 a=s.index('const cards=');b=s.index('let cur=',a)
 s=s[:a]+'const cards='+json.dumps(rows,ensure_ascii=False)+';const where=cards.map(c=>c[0]);\n'+s[b:]
 s=s.replace('cur===10','cur===9').replace('sky=i===10','sky=i===9')
 l=s.index(" $('old').src=sky?");r=s.index(' stage.style.aspectRatio=',l)
 s=s[:l]+""" let [, , ,before,after,oldLabel,newLabel]=cards[i];
 $('old').src=dir+(before||after)+'.png';$('now').src=dir+after+'.png';
 $('beforetag').textContent=oldLabel;$('aftertag').textContent=newLabel;
 $('old').alt=oldLabel||newLabel;$('now').alt=newLabel;
 document.querySelector('.actions>.group').style.display=before?'flex':'none';
 stage.style.cursor=before?'ew-resize':'zoom-in';split=before?(i===2?51:38):0;
 stage.setAttribute('role',before?'slider':'img');stage.setAttribute('aria-label',before?'拖动对比新旧地表':title);
"""+s[r:]
 s=s.replace("function setSplit(p){split=","function setSplit(p){if(!cards[cur][3])p=0;split=").replace("stage.onpointerdown=e=>{stage.setPointerCapture","stage.onpointerdown=e=>{if(!cards[cur][3]){zoom(!large);move(e);return}stage.setPointerCapture").replace("Cycles  /  草下 · ","Cycles  /  ")
 s=s.replace('拖动白线比较同机位。','有白线时可拖动对照。单图可点击放大。')
 s=s.replace("cur===9","cur===12").replace("sky=i===9","sky=i===12")
 (OUT/'球场与校道对照.html').write_text(s,'utf8')
 write(NOTES/'图对.json',rows)
if __name__=='__main__':build()
