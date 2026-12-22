from axis24 import *
from html import escape
import json
d=read(WD24/'look.json')
places=[
 ('000286','北湖东侧围合楼','先确认哪些楼翼属于同一院落，再重做朝湖开间、檐口和入口。树木只能遮住局部，视点处仍可见一整段空墙。OSM 关系名为叶保定堂，实际楼翼对应关系仍要对照校方资料。'),
 ('000005','史达理堂 · 536 栋','处在岭南路和逸仙路的共同视野内。当前体量从街角看缺少历史建筑的砖砌、窗套和屋顶特征。第 28 批已有单栋，先做接地和入口接路。'),
 ('000103','英东南侧长楼','行人沿球场走时，大片立面重复单一窗格。先从路侧核实入口位置、楼段变化和首层用途。保留楼号待核。'),
 ('000133','松园路与园东路之间','林冠间仍能看到条形楼和转角。先核底层与坡道、转角窗列、屋面和树后露出的侧墙。旧地图标记为 351，项目台账尚未确认。')]
s="""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>四处现场视线 · R18.6</title><style>
body{max-width:1340px;width:92%;margin:28px auto 65px;background:#f6f4eb;color:#173f36;font:16px/1.75 'Microsoft YaHei UI',sans-serif}
nav{display:flex;flex-wrap:wrap;gap:20px}h1{font-size:clamp(32px,4vw,60px);font-family:STSong,serif;line-height:1.16}h2{font-size:22px;margin:10px 0}p{margin:7px 0 16px}small{color:#577367}section{display:grid;grid-template-columns:1fr 1fr;gap:20px}article{padding:16px;background:white;border-radius:8px}img{display:block;width:100%}a{color:#28604f}header{border-bottom:1px solid #c3cabe;padding:8px 0 22px;margin-bottom:22px}strong{color:#a04b32}table{border-collapse:collapse}td,th{padding:6px 14px;border-bottom:1px solid #c3cabe;text-align:left}@media(max-width:750px){section{grid-template-columns:1fr}}</style></head>
<body><header><nav><b>康乐园　 /　路侧实看</b><a href="交付/体量优先级.html">181 项分级图</a><a href="交付/沿路看校园.html">路线导览</a></nav><h1>从行人视角决定先做哪些楼</h1><p>下图是重开 R18.6 保存模型的观察结果。按 1.63 米眼高，从巡览路线转向候选建筑，保留了近处树木和邻楼。四张图均为模型预览，远处按内存预算裁减。编号沿用项目台账。</p></header><section>"""
for i,(k,name,note) in enumerate(places):
 v=d['P'+k];key='对照/P'+k+'_实观.png'
 assert (ROOT24/key).exists()
 s+=f"""<article><a href="{key}"><img src="{key}" alt="{name}"></a><h2><strong>0{i+1}</strong>　{name}</h2><small>P{k}　 /　{v['where']} · 路线进度 {v['percent']:.1f}%</small><p>{note}</p></article>"""
s+='</section>'
if (CHECK24/'第28批现场预查.json').exists():
 t=read(CHECK24/'第28批全域预查.json')
 s+='<h1>已有单栋的原坐标试放</h1><p>以下只在内存中暂时隐藏旧体量，原样加载两栋单体的室内与外壳。总图已归档，这组试放没有改写总图、公共地面、室内清单或验收状态。保存版地形仍可能穿入地下室，图中缺少的接路与基坑都需要单独处理。</p><section>'
 for k,title in [('000005','536 史达理堂 · 与上方同机位'),('000014','537 十友堂 · 东侧观察')]:
    im='对照/P'+k+'_试放.png';r=next(a for a in t if a['id']==k)
    if (ROOT24/im).exists():s+=f'<article><a href="{im}"><img src="{im}" alt="{title}"></a><h2>{title}</h2><p>中心原地表比地下层地面高 {r["overB1"]:.2f} 米。需按墙芯裁地，并实走复查各处门口。</p></article>'
 s+='</section><h2>现地面与原入口记录</h2><table><tr><th>楼栋</th><th>方向</th><th>取样点</th><th>旧设计与当前地面最大差值</th></tr>'
 for b in t:
    for j in b['public']:
        s+=f"""<tr><td>{536 if b["id"]=="000005" else 537}</td><td>{dict(east="东门",west="西门",north="北门")[j['entrance']]}</td><td>{len(j['samples'])}</td><td>{1000*j["worst"]:.4f} 毫米</td></tr>"""
 s+='</table><p>比较的是入口下脚控制点与 R18.6 公共地表沿竖直方向的高差。它不含墙芯切挖或通行完工的判定。<a href="复验/第28批全域预查.json">查看取样</a></p>'
s+='</body></html>'
(ROOT24/'四处现场视线.html').write_text(s,'utf8')
print('review',len(s))
