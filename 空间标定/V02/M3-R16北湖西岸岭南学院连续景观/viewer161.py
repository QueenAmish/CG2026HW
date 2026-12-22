"""Offline study with a matched-angle wipe and native PNG links. Self-contained companion outside the archive."""
import base64, re,html
from html.parser import HTMLParser
from proof161 import *

def build():
    w="白模终版";b="交付"
    data=read(OUT/"整区成品重开.json")
    assert data["passed"]
    files={}
    def shot(folder,k,desc):
        p=path(folder,k)
        record=read(p.parent/"保存件出图记录.json")
        if folder=="old":target=data["retained_r16_sha256"]
        elif folder==w:target=data["white_sha256"]
        else:target=data["master_sha256"]
        assert target==record["source_sha256"]
        k0=p.relative_to(ROOT).as_posix()
        files[k0]=p
        return k0
    modes=[]
    for camera,info,src,caption in [
        ("B12","林径与广场","old","向北看丰盛堂与伍沾德堂之间。比较右手树干、左侧广场和步道尽头。"),
        ("C03","圆厅外梯",w,"原梯底下方增加独立的内收基座。外梯原位置和阶级保留。"),
        ("C05","广阶与林下",w,"站在广阶望向林缘。石板跟随地表坡面，根颈周围留有短草和低植过渡。"),
        ("B14","片区总览","old","当前范围到原有校园裁切边为止。保留四栋建筑和南庭六株棕榈。")]:
        if src=="old":a="修订前　R16"
        else:a="接地白模"
        x=shot(src,camera,info);y=shot(b,camera,info)
        def lens(p):
            t=read(p.parent/"保存件出图记录.json")["views"][p.name]
            return [t["lens_mm"],t["ortho_scale"],*t["matrix"]]
        assert np.allclose(lens(files[x]),lens(files[y]),atol=.0001)
        modes.append([info,a,"修订后　R16.1",x,y,caption])
    def figure(k,title):
        u=shot(b,k,title)
        return '<figure><a class="enlarge" href="'+u+'"><img loading="lazy" src="'+u+'" alt="'+title+'"></a><figcaption>'+title+'</figcaption></figure>'
    details="".join(figure(k,v) for k,v in [
      ("C02","根颈、伏根和林下草叶"),("C01","弯曲主干与错层分枝"),("C03","丰盛堂圆厅外梯下缘"),("C05","从广阶朝东看林下"),("C07","林径北端与校界内的混合灌丛"),("B14","北湖西岸与岭南学院")])
    section=VIS/"西廊与外梯地面断面.png"
    files[section.relative_to(ROOT).as_posix()]=section
    body="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>西廊树影 · R16.1</title>
<style>
:root{color-scheme:light;--ink:#133c34;--wood:#90512d;--rule:#c6cfc2}*{box-sizing:border-box}body{margin:0;color:var(--ink);background:#f5f3eb;font:16px/1.75 "Microsoft Yahei",sans-serif}
main{max-width:1320px;margin:auto;padding:0 clamp(16px,4vw,65px) 44px}header,nav,.row,footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}header{padding:24px 0 17px;border-bottom:1px solid var(--rule)}header b,small{font:600 14px/1.6 Georgia,serif;letter-spacing:.115em;color:var(--wood)}
h1,h2{font-family:STSong,SimSun,serif;line-height:1.2}h1{font-size:clamp(36px,5vw,67px);margin:30px 0 11px}h2{font-size:clamp(24px,3vw,38px);margin:7px 0 22px}
p,figcaption{color:#425e55}p{max-width:54em;margin:0 0 20px}a{color:inherit;text-underline-offset:4px;text-decoration-color:#afbfb6}nav a{text-decoration:none;margin-left:.55em}a:hover{color:var(--wood)}section{padding:34px 0 25px;border-top:1px solid var(--rule)}
nav,.row,figcaption,footer{font-size:14px}button{cursor:pointer;border-radius:4px;border:1px solid #a6b7ab;background:none;color:inherit;font:inherit;padding:6px 15px}
button[aria-pressed=true]{background:var(--ink);border-color:var(--ink);color:white}#choices{display:flex;gap:7px;flex-wrap:wrap;margin:17px 0 13px}
img{display:block;width:100%;height:auto}figure{padding:0;margin:0}figcaption{padding:6px 0 10px}
#stage{position:relative;--split:36%;overflow:hidden;background:#eaebe2;min-height:90px}#pre{position:absolute;top:0;left:0;height:100%;clip-path:inset(0 calc(100% - var(--split)) 0 0)}#rule{position:absolute;inset:0 auto 0 var(--split);width:2px;background:white;box-shadow:0 0 6px #355346}
#rule:after{content:'↔';font-size:22px;display:grid;place-items:center;position:absolute;top:46%;width:38px;height:38px;left:-18px;background:white;border-radius:50%;color:var(--ink)}input{position:absolute;inset:0;width:100%;height:100%;opacity:0;margin:0;cursor:ew-resize}#stage:focus-within{outline:3px solid #ad7945}
.row{margin:8px 0 12px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:19px 22px}.grid figure img{aspect-ratio:1.6;object-fit:contain;background:#e4e6dd}
.metric{font:500 32px Georgia,serif;color:var(--wood)}.chart{align-items:center}footer{border-top:1px solid var(--rule);padding-top:19px}dialog{max-width:96vw;padding:6px;border:0;background:#f5f3eb}dialog img{max-height:87vh;object-fit:contain}dialog::backdrop{background:#0b221edb}dialog button{display:block;margin:4px 4px 6px auto}body:has(dialog[open]){overflow:hidden}
@media(max-width:740px){.grid{grid-template-columns:1fr}button{font-size:14px;padding:5px 10px}.row{font-size:12px}nav a{margin:0}#rule:after{width:30px;height:30px;left:-14px}.grid figure img{aspect-ratio:auto}}
</style><main><header><b>SYSU　 /　 R16.1</b><nav><a href="#compare">前后对照</a><a href="#near">走近树下</a><a href="#sections">地面断面</a></nav></header>
<h1>丰盛堂西廊树影</h1>
<p>从丰盛堂东庭沿林径走向伍沾德堂。拖动分界线，观察树干、台阶和广场的交接。点击左右图名可单独放大。</p>
<div id="compare"><div id="choices"></div>
<div id="stage"><img id="post" alt=""><img id="pre" alt=""><div id="rule"></div><input id="handle" type="range" min="0" max="100" value="36" aria-label="调节对照位置"></div>
<div class="row"><a id="l" class="enlarge"></a><span>拖动比较</span><a id="r" class="enlarge"></a></div><p id="note"></p></div>
<section id="near"><small>01　/　UNDER THE TREES</small><h2>根、枝和树下空间</h2>
<p>本轮在既有根位上重做 99 株阔叶树。保留 6 株棕榈的原有树形和位置。枝干、伏根和林下草叶为可编辑几何，单株树种和确切年龄仍是未知项。</p><div class="grid">__CARDS__</div></section>
<section id="sections"><small>02　/　SECTIONS</small><h2>台阶与路面的接合</h2><div class="grid chart"><a class="enlarge" href="西廊近景R16.1/预览/西廊与外梯地面断面.png"><img loading="lazy" src="西廊近景R16.1/预览/西廊与外梯地面断面.png" alt="广场与外梯断面"></a><div><div class="metric">966</div><p>丰盛堂圆厅外梯底面接触检查点。新基座沿原楼梯底部内收，向下接入坡地。</p><div class="metric">4,480</div><p>从原机位投向右侧草地细缝附近的视线。均在近处落到地表或接边立面。</p><p>断面采用工程显示高程。树冠缺图部分、地面过渡和收口按场景需要推定。林径北端和超泉以南仍是裁切边界。</p></div></div></section>
<footer>__FOOT__</footer></main>
<dialog id="pop"><button id="close">关闭</button><img alt="" id="zoom"></dialog>
<script>
const paths=__PATHS__,photos=__PAIRS__,e=id=>document.getElementById(id),url=x=>paths[x]||x;
function pick(i){const [title,a,b,x,y,note]=photos[i];e('post').src=url(y);e('pre').src=url(x);e('post').alt=title+b;e('pre').alt=title+a;e('l').href=url(x);e('r').href=url(y);e('l').textContent=a;e('r').textContent=b;e('note').textContent=note;[...e('choices').children].forEach((node,j)=>node.setAttribute('aria-pressed',i===j))}
photos.forEach(([label],i)=>{const b=document.createElement('button');b.textContent=label;b.onclick=()=>pick(i);e('choices').append(b)});pick(0);
e('handle').oninput=evt=>e('stage').style.setProperty('--split',evt.target.value+'%');
document.querySelectorAll('img[data-src]').forEach(img=>{img.src=url(img.dataset.src)});
document.querySelectorAll('a.enlarge').forEach(a=>a.addEventListener('click',ev=>{ev.preventDefault();e('zoom').src=url(a.getAttribute('href'));e('pop').showModal()}));
e('close').onclick=()=>e('pop').close();e('pop').onclick=ev=>{if(ev.target===e('pop'))e('pop').close()};
</script></html>"""
    footer='<a href="西廊近景R16.1/返修说明.md">返修说明</a><a href="北湖西侧岭南学院_西廊近景R16.1.blend">完整场景</a><a href="北湖西侧岭南学院_西廊白模R16.1.blend">接地白模</a><a href="西廊近景R16.1/复核/105株乔木保存版数据.csv">树木记录</a>'
    body=body.replace("__CARDS__",details).replace("__PAIRS__",json.dumps(modes,ensure_ascii=False))
    body=body.replace('src="西廊近景','data-src="西廊近景')
    (ROOT/"西廊审图.html").write_text(body.replace("__PATHS__","{}").replace("__FOOT__",footer),encoding="utf-8")
    payload={k:"data:image/png;base64,"+base64.b64encode(file.read_bytes()).decode('ascii') for k,file in files.items()}
    page=body.replace("__PATHS__",json.dumps(payload,ensure_ascii=False)).replace("__FOOT__","R16.1　/　独立审图版。场景文件与验收记录见完整压缩包。")
    out=V02/"R16.1_西廊离线对照.html";out.write_text(page,encoding="utf-8")
    for k,v in payload.items():
        assert base64.b64decode(v.split(",",1)[1])==files[k].read_bytes()
    write(OUT/"离线审图自检.json",{"png_files":len(files),"compare_modes":len(modes),"portable_sha256":digest(out),
        "full_assets":[k for k in files]})
    print("offline PNGs",len(files),out.stat().st_size)
if __name__=="__main__":build()
