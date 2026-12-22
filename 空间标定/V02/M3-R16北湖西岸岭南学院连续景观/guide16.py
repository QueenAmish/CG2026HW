"""Assemble an offline viewer for renders made from the delivered file."""
from project_r16 import *
import html
from PIL import Image
folder="林缘终检"
def view(group,k):
    group={"接缝白模":"白模终检","暮色":"暮色终检","室内":"室内终检"}.get(group,group)
    f=next((PREVIEW/group).glob(k+"_*.png"))
    receipt=read(f.parent/"保存件出图记录.json")
    assert digest(f)==receipt["views"][f.name]["sha256"]
    return f.relative_to(ROOT).as_posix()
def run():
    pairs=[]
    for name,old,new,k,note in [
        ("西廊林缘","室外定稿",folder,"B12","按五期航片补植，修整圆厅与阶前的露地，树下保留通路。"),
        ("伍沾德堂墙脚","整坡前",folder,"B03","看柱脚两侧。原场地悬留在砖墙外，修改后草坡连续接到近处地面。"),
        ("伍舜德图书馆","接缝白模",folder,"K01","看长券窗、门楣、东阶和石铺接头。"),
        ("丰盛堂东庭","接缝白模",folder,"B07","看孔窗、弧廊和广阶两端的收边。"),
        ("岭南堂双狮","接缝白模",folder,"B04","看下部弧阶、两侧石狮和北庭铺地。"),
        ("超泉时段",folder,"暮色","B05","白天默认静水。傍晚水柱仅用于展示喷泉效果。"),
        ("临湖旧裁边","修前白模","接缝白模","A08","检查旧场地封边是否仍挡住前往北湖的路。")]:
        a,b=view(old,k),view(new,k)
        records=[read((ROOT/u).parent/"保存件出图记录.json")["views"][Path(u).name] for u in (a,b)]
        assert records[0]["matrix"]==records[1]["matrix"]
        pairs.append([name,{"室外定稿":"补植前"}.get(old,old),new,a,b,note])
    def cards(group,keys):
        return "".join('<figure><a href="'+view(group,k)+'"><img loading="lazy" src="'+view(group,k)+'" alt="'+title+'"></a><figcaption>'+title+'</figcaption></figure>' for k,title in keys)
    g=cards(folder,[("B14","楼群与北湖西岸"),("B15","正射与街廓"),("B12","丰盛堂至伍沾德堂西廊"),("B11","超泉压顶与花坛 · 后方是片区裁边")])
    inside=cards("室内",[("H10","伍舜德图书馆 · 前厅"),("I10","东南阅览区"),("H11","伍沾德堂 · 铜像厅"),("I11","214 会议室"),("H37","丰盛堂 · B 座中庭"),("I37","A101 讲学厅"),("H38","岭南堂 · 圆形中庭"),("I38","302 讲学厅")])
    full=read(REVIEW/"成品综合验收.json")
    report=full["perimeter"]["pairs"]
    tr="".join("<tr><td>"+name+"</td><td>"+str(report[k]["count"])+"</td><td>%.3f</td><td>%.3f</td></tr>"%(report[k]["prior_max_m"],report[k]["now_max_m"]) for name,k in
       [("伍沾德堂","a09"),("丰盛堂","a10"),("伍舜德图书馆","a08"),("岭南堂","a11"),("东门过渡","a13"),("西门过渡","a14")])
    viewer="""<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>湖岸往西 · 岭南学院 | R16</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f4ec;color:#193b34;font:16px/1.75 'Microsoft YaHei',system-ui,sans-serif}main{max-width:1240px;margin:auto;padding:0 4vw 55px}header,nav,.tabs,.line{display:flex;align-items:center;gap:1.2rem;flex-wrap:wrap}header{justify-content:space-between;border-bottom:1px solid #abbbb0;padding:20px 0}header strong,.number{font:600 14px/1.5 Georgia,serif;letter-spacing:.16em;color:#8c4d2b}a{color:inherit;text-decoration-color:#91a79b;text-underline-offset:4px}nav a{font-size:14px;text-decoration:none}a:hover{color:#b14c1e}h1,h2{font-family:'STZhongsong','SimSun',serif;line-height:1.25;letter-spacing:.018em}h1{font-size:clamp(34px,5vw,65px);margin:28px 0 12px}h2{font-size:clamp(25px,3.5vw,38px);margin:8px 0 22px}p,figcaption{color:#466159}p{max-width:52em;margin:10px 0 21px}img{display:block;width:100%;height:auto}figure{margin:0}figcaption{margin:.48em 0;font-size:15px}.grid,.tablegrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:23px}section{padding:36px 0;border-top:1px solid #bcc9bd}section:first-of-type{border:0}.hero{margin-bottom:32px}.hero img{aspect-ratio:1.6;object-fit:cover}.hero figcaption{display:flex;justify-content:space-between}.tabs{gap:7px;margin-bottom:16px}.tabs button{border:1px solid #9baea1;background:transparent;color:inherit;padding:.55em .85em;font:inherit;cursor:pointer;border-radius:4px;font-size:15px}.tabs button[aria-pressed=true]{background:#193b34;border-color:#193b34;color:white}#compare{position:relative;overflow:hidden;--q:40%}#one{position:absolute;top:0;clip-path:inset(0 calc(100% - var(--q)) 0 0)}#mark{position:absolute;inset:0 auto 0 var(--q);width:2px;background:white;box-shadow:1px 0 7px #183e36}#mark:after{position:absolute;top:48%;left:-18px;display:grid;place-items:center;content:'↔';border-radius:50%;background:white;width:38px;height:38px;font:700 21px sans-serif}input{position:absolute;inset:0;opacity:0;cursor:ew-resize;width:100%;height:100%;margin:0}#compare:focus-within{outline:3px solid #97866c}.line{justify-content:space-between;margin-top:10px}#note{margin-top:8px}table{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;text-align:right}td,th{border-bottom:1px solid #c0cdbe;padding:10px 2px}th{font-size:14px}td:first-child,th:first-child{text-align:left}.end{border-top:1px solid #abb9ac;font-size:14px;padding-top:18px}.tablegrid{align-items:center}@media(max-width:740px){.grid,.tablegrid{grid-template-columns:1fr}header{gap:.4em}nav{gap:12px}.hero figcaption span+span{display:none}main{padding:0 14px 24px}section{padding:20px 0}td,th{font-size:13px}}
</style><main><header><strong>SYSU　/　R16</strong><nav><a href="#check">对照</a><a href="#walk">室外</a><a href="#inside">室内</a><a href="#ground">接地复查</a></nav></header>
<h1>从北湖，走到超泉</h1><p>沿逸仙路西侧进入岭南学院。四栋原有高精度白模和 341 间登记空间，接在同一份场地上。</p>
<figure class="hero"><a href="__H__"><img alt="从超泉南端望向岭南堂" src="__H__"></a><figcaption><span>岭南堂南庭 · 超泉、棕榈与玻璃幕墙</span><span>Blender Cycles　/　日间</span></figcaption></figure>
<section id="check"><div class="number">01　/　COMPARE</div><h2>同机位对照</h2><div class="tabs" id="tabs"></div>
<div id="compare"><img id="two" alt="右侧"><img id="one" alt="左侧"><div id="mark"></div><input type="range" min="0" max="100" value="40" id="slider" aria-label="拖动调整左右对照图"></div>
<div class="line"><a id="a"></a><small>拖动分界线</small><a id="b"></a></div><p id="note"></p></section>
<section id="walk"><div class="number">02　/　LANDSCAPE</div><h2>林缘、路口与池岸</h2><div class="grid">__G__</div>
<div class="tablegrid"><a href="预览/导览/树冠高度与偏移.png"><img loading="lazy" src="预览/导览/树冠高度与偏移.png" alt="85 株乔木冠形与定位"></a>
<div><h3>树冠往哪里长</h3><p>按相邻树冠和空隙调整分枝与偏冠，保留超泉两侧的行列树、北庭中间的开口和林下层次。图中以每株的根脚为基准，显示树冠包络范围。点击左图可放大。</p>
<p>首轮布置 85 株，西廊和北庭复查后再补 20 株。位置、树形和年龄特征仍为推定。</p></div></div></section>
<section id="inside"><div class="number">03　/　INTERIORS</div><h2>门厅到功能房</h2><p>沿用四栋单体校核机位。室内布局和照明包含用途推定。点击图片查看原尺寸。</p><div class="grid">__I__</div></section>
<section id="ground"><div class="number">04　/　SITE SECTIONS</div><h2>沿墙脚复查地形接合</h2><div class="tablegrid"><div><table><thead><tr><th>边界</th><th>对测点</th><th>修前最大差 m</th><th>修后最大差 m</th></tr></thead><tbody>__T__</tbody></table><p>数值来自场景网格。真实台阶、室内板下区域和独立水池另查，未按地表接缝归零。</p></div><a href="预览/导览/三处外墙接地剖面.png"><img src="预览/导览/三处外墙接地剖面.png" alt="三处墙脚剖面"></a></div>
<div class="grid"><a href="预览/导览/四栋与北湖接续图.png"><img src="预览/导览/四栋与北湖接续图.png" alt="导览图"></a><a href="预览/导览/五条步行纵剖.png"><img src="预览/导览/五条步行纵剖.png" alt="纵断面"></a></div>
<p>片区边界仍可见，树位、种类、喷泉水位与部分道路宽度仍为显示推定。样点检查不代表实际通行许可或无障碍验收。</p></section>
<div class="end line"><a href="R16技术报告.md">技术报告</a><a href="预览/导览/29段路面检查.csv">道路记录</a><a href="北湖西侧岭南学院_接缝复查白模R16.blend">接缝白模</a><a href="北湖西侧岭南学院_环境精修R16.blend">完整场景</a></div></main>
<script>const p=__DATA__,E=id=>document.getElementById(id);
function go(i){let [s,l,r,x,y,n]=p[i];E('one').src=x;E('two').src=y;E('one').alt=l+s;E('two').alt=r+s;E('note').textContent=n; E('a').href=x;E('b').href=y;E('a').textContent=l+'原图'; E('b').textContent=r+'原图';[...E('tabs').children].forEach((v,j)=>v.setAttribute('aria-pressed',j===i));}
p.forEach(([label],i)=>{const btn=document.createElement('button');btn.textContent=label;btn.onclick=()=>go(i);E('tabs').append(btn)});go(0);
E('slider').oninput=e=>E('compare').style.setProperty('--q',e.target.value+'%');</script></html>"""
    for k,v in {"H":view(folder,"B05"),"G":g,"I":inside,"T":tr,"DATA":json.dumps(pairs,ensure_ascii=False)}.items():viewer=viewer.replace("__"+k+"__",v)
    (ROOT/"打开导览.html").write_text(viewer.replace("85 株乔木冠形","105 株乔木冠形"),encoding="utf-8")
if __name__=="__main__":run()
