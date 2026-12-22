from base23 import *
intro="""<!doctype html><html lang=zh-CN><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><link rel=icon href=data:,><title>校道与前场 · R18.5</title><style>
*{box-sizing:border-box}body{margin:0 auto;padding:32px 44px 30px;font-family:system-ui,'Microsoft YaHei',sans-serif;color:#18382e;background:#f5f3ec;max-width:1800px}
header,h2,footer{display:flex;align-items:baseline;justify-content:space-between;gap:10px;flex-wrap:wrap}h1{font:600 36px/1.2 'Songti SC',SimSun,serif;letter-spacing:.05em;margin:8px 0 15px}header{border-bottom:1px solid #9eb1a6}small{font-size:16px;letter-spacing:.08em;color:#466357}h2{margin:22px 0 10px;font-size:21px}h2 span{font-weight:normal;font-size:16px;color:#485f50}b{color:#9a4322;font-size:17px;margin-right:14px}section{display:grid;grid-template-columns:1fr 1fr;gap:18px}
a{color:#2a503e;text-decoration:none;position:relative}img{display:block;width:100%;height:auto}em{font-style:normal;position:absolute;left:12px;top:12px;color:#fffaf3;background:#173b31e6;font-size:14px;letter-spacing:.08em;padding:4px 12px;border-radius:3px}a:first-child em{background:#272e2cbd}footer{font-size:15px;color:#496354;border-top:1px solid #a6b4ae;padding-top:12px;margin-top:20px}
@media(max-width:760px){body{padding:15px}h1{font-size:27px}h2{font-size:18px}section{grid-template-columns:1fr}small,h2 span{font-size:14px}}</style>"""
def page(name,rows,desc,place,folder):
 doc=intro+f'<header><h1>{name}</h1><small>中山大学广州校区南校园　 /　 R18.5</small></header>'
 for j,(a,title,sub)in enumerate(rows,1):
    doc+=f'<h2><div><b>{j:02d}</b>{title}</div><span>{sub}</span></h2><section>'
    for item,code in [('原场','原版'),('更新','更新')] if a not in ('正北','檐托','柱头')else [('原场','旧'),('更新','新')]:
        src=folder+a+'_'+code+'.png'
        doc+=f'<a href="{src}"><img src="{src}" alt="{title}{item}"><em>{item}　'+('R18.4' if item=='原场'else 'R18.5')+'</em></a>'
    doc+='</section>'
 doc+='<footer><span>'+desc+'</span><a href="现场对照.html">查看全部机位 ↗</a></footer></html>'
 (place/(name+'.html')).write_text(doc,'utf8')
def build():
 for p,folder in [(HOME,'对照/'),(DELIVERY,'检查图/东区与怀士堂/')]:
    page('怀士堂构造核对',[('正北','北立面','双塔出檐与首层基座'),('檐托','山花与檐托','破风板、陶格、砖券和檐下支承'),('柱头','通高门廊','出挑叠涩、陶格与二层砖栏')],'从两版独立外壳重开，仅用中性材质读形。地表与周边树木请在总图核对。',p,folder+'怀士堂构造/')
    page('场地修订一览',[('怀士堂广场','怀士堂广场','恢复连续弧边，树池退到建筑两肩'),('英东田径场','英东田径场','彩色座排连贯，保留段间楼梯'),('东区步道','宿舍间步道','沿现有地势接至园东路'),('03 图书馆至一教中轴','中轴两侧','保留门前通路，区分楼侧种植带和旧场地底色')],'前三组为 Cycles 模型场景，末组为正交几何检查。各组保留相同的相机位置。',p,folder)
if __name__=='__main__':build()
