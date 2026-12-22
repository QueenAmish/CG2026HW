<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>康乐园 · 中轴片区影像巡检</title>
<style>
:root{--paper:#f6f4ed;--ink:#193f35;--sub:#566c63;--line:#c8d2c9;--accent:#9b492e;--leaf:#245743}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.6 "Microsoft YaHei","PingFang SC",sans-serif}
main{margin:auto;width:min(94%,1510px);padding:24px 0 50px}
header,.row,nav,.tools,.head,.foot{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{padding-bottom:15px;border-bottom:1px solid var(--line)}header b{letter-spacing:1px}a{color:var(--leaf);text-underline-offset:4px}
.label{font:600 12px/1.5 system-ui;letter-spacing:2px;color:var(--accent)}
h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(24px,3.3vw,42px);letter-spacing:1px;line-height:1.3}h2{font-size:22px}h3{font-size:18px}
small,.small,figcaption{font-size:13px;color:var(--sub)}.head{margin:25px 0 16px}.intro{color:var(--sub);margin:8px 0}
button,select{font:inherit;line-height:1.4;padding:8px 12px;cursor:pointer;border:1px solid var(--line);border-radius:6px;background:#fffef8;color:var(--ink)}
button:hover,select:hover{border-color:var(--leaf)}button[aria-pressed=true]{color:#fff;background:var(--leaf);border-color:var(--leaf)}
button:focus-visible,a:focus-visible,select:focus-visible{outline:3px solid #bb7554;outline-offset:3px}
.tools{justify-content:flex-start;margin-bottom:9px}.cluster{display:flex;gap:5px;flex-wrap:wrap}
.layout{display:grid;grid-template-columns:minmax(0,2.5fr) minmax(280px,1fr);gap:clamp(16px,2.2vw,32px)}
#screen{position:relative;aspect-ratio:1.6;background:#1e302d;overflow:hidden;border-radius:7px;--cut:48%}
#screen img{display:block;width:100%;height:100%;object-fit:contain;position:absolute;inset:0}
#old{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
#bar{position:absolute;top:0;bottom:0;left:var(--cut);background:#fff;width:2px}
#mark{position:absolute;bottom:12px;left:13px;color:#fff;background:#19362ad9;padding:3px 9px;font-size:13px;border-radius:4px;pointer-events:none}
#range{width:100%;accent-color:var(--accent);margin:9px 0}
#stage{scroll-margin-top:15px}
.foot{margin:9px 0 5px}.caption{margin:6px 0 13px}
#plan{width:100%;max-height:355px;display:block;fill:none;margin:9px 0;background:#e9eee4;border-radius:7px}
#plan text{fill:#fff;font:600 12px system-ui;text-anchor:middle;dominant-baseline:central}
#plan g.z{cursor:pointer}#plan g.z:hover circle{fill:#b35e31}
#plan g.z circle{fill:var(--leaf);stroke:#f6f4ed;stroke-width:1.2}#plan g.z.active circle{fill:var(--accent)}
#comment{margin:8px 0 8px}#source{font-size:13px}
#catalog{margin-top:26px;border-top:1px solid var(--line);padding-top:20px}
#items section{margin:19px 0 29px}
#items h3 span{color:var(--accent);font:600 16px system-ui;margin-right:12px}
.photos{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(214px,100%),1fr));gap:13px;margin-top:10px}
.photos button{padding:0;background:transparent;border:none;text-align:left;border-radius:6px;overflow:hidden}
.photos img{display:block;width:100%;aspect-ratio:1.6;object-fit:cover;border-radius:5px}
.photos button span{display:block;margin-top:4px;font-size:14px}.photos button[aria-pressed=true]{color:var(--accent);font-weight:bold}
.photos button[aria-pressed=true] img{outline:4px solid var(--accent);outline-offset:-4px}
.photos button:hover img{filter:brightness(1.12)}
footer{border-top:1px solid var(--line);padding-top:16px;font-size:13px;color:var(--sub)}
summary{cursor:pointer}details{margin:12px 0}#info{font-variant-numeric:tabular-nums}
[hidden]{display:none!important}
@media(max-width:890px){.layout{grid-template-columns:1fr}.side{display:grid;grid-template-columns:minmax(140px,40%) 1fr;gap:14px}.photos{grid-template-columns:repeat(2,minmax(0,1fr))}main{width:93%;padding-top:15px}.head{margin:14px 0}#plan{max-height:270px}.tools{gap:7px}button,select{font-size:14px;padding:8px}.photos button span{font-size:13px}.caption{font-size:14px}.side p{font-size:14px}}
@media(max-width:510px){.side{display:block}#plan{max-height:249px}#stage h2{font-size:18px}#stage .tools{margin-bottom:7px}header nav{font-size:13px}#mark{font-size:11px;bottom:5px;left:5px}select{width:100%;max-width:100%}.foot{font-size:13px}footer{font-size:12px}}
</style>
<main>
<header><b>中山大学　广州校区南校园</b><nav><a href="#catalog">浏览全片</a><a href="白模与接地.html">白模与接地</a><a href="拍摄清单.csv">机位表</a><a href="打开说明.md">工程说明</a></nav></header>
<div class="head"><div><div class="label">KANGLE GARDEN　/　R19.3</div><h1>中轴片区影像巡检</h1></div><b>14 个区域　·　50 个机位</b></div>
<section id="stage" class="layout"><div><div class="tools"><select id="region" aria-label="切换区域"></select><div class="cluster"><button id="prev" aria-label="上一张">←</button><button id="next" aria-label="下一张">→</button></div><span class="small" id="index"></span></div>
<div id="screen"><img id="now" alt="修订后模型"><img id="old" alt="原版模型" hidden><span id="bar" hidden></span><span id="mark"></span></div>
<input aria-label="拖动比较原版与修订版" id="range" type="range" min="0" max="100" value="48" hidden>
<div class="foot"><div class="cluster"><button data-mode="after">修订后</button><button data-mode="pair">前后对比</button><button data-mode="before">修订前</button><button data-mode="light">提亮检查</button></div><a id="full" target="_blank" rel="noopener">查看原尺寸</a></div>
<div class="foot"><h2 id="title"></h2><span class="small" id="info"></span></div><p id="description" class="caption"></p></div>
<aside class="side"><div><div class="row"><b>取景方位</b><small>北 ↑　模型坐标</small></div><svg id="plan" viewBox="-187 -195 485 445" aria-label="建筑、记录路线、区域与当前相机"></svg><small>数字切换片区，橙色扇形表示视线。浅色块为楼体轮廓，曲线为已记录路线。图示边缘为工程裁界。</small></div>
<div><h3 id="zoneTitle"></h3><p id="comment"></p><div id="source"></div><div class="small" id="counts"></div></div></aside></section>
<section id="catalog"><div class="row"><h2>全区照片</h2><small>点缩览图查看，方向键切换机位。</small></div><p class="intro">下列均为 Blender 工程取景。前后图使用相同相机与焦距，分辨率和采样数可能不同。“提亮检查”单独标示曝光补偿，不参与前后对比。</p><div id="items"></div></section>
<footer><p>本片区含 13 项核心建筑部件和 7 项跨界部件，编号按冻结轮廓登记。远处室内和部分被遮挡物件在拍摄时按内存裁减，原工程保留完整场景。树形、地表制式与建筑色泽含推定，不能作为测绘数据。</p><p>地图轮廓来自本项目 M2，含 <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>。<a href="资料与建模依据.md">复核依据与限制</a>　<a href="核对/复核摘要.json">网格复验</a></p></footer>
</main>
<script>
const data=MODEL_DATA,views=data.views,zones=data.zones;
const E=id=>document.getElementById(id),svg=E('plan');
function add(tag,obj,label,parent=svg){const t=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.entries(obj).forEach(([k,v])=>t.setAttribute(k,v));if(label)t.textContent=label;parent.append(t);return t}
function points(p){return p.map(([x,y])=>x+','+(-y)).join(' ')}
add('polygon',{points:points(data.area),fill:'#cddbc3',stroke:'#91a488','stroke-width':1.4});
data.blocks.forEach(p=>add('polygon',{points:points(p),fill:'#b89f86',stroke:'#977f6d','stroke-width':.6}));
data.lines.forEach(p=>add('polyline',{points:points(p),stroke:'#658069','stroke-width':1.5}));
const fan=add('path',{fill:'#ca542664',stroke:'#ad4625','stroke-width':1});
const dot=add('circle',{r:4.6,fill:'#c24d22',stroke:'#fff','stroke-width':1.2});
const groups={},thumbs={};
let current=0,mode='after';
for(const z of zones){
 const opt=document.createElement('option');opt.value=z.id;opt.textContent=z.id+'　'+z.name;E('region').append(opt);
 const g=add('g',{class:'z',transform:'translate('+z.pin[0]+' '+(-z.pin[1])+')'});add('circle',{r:15.5},null,g);add('text',{x:0,y:-.5},z.id,g);
 g.addEventListener('click',()=>choose(views.findIndex(v=>v.id.startsWith(z.id)),false));groups[z.id]=g;
 const s=document.createElement('section'),h=document.createElement('h3'),span=document.createElement('span');span.textContent=z.id;h.append(span,z.name);s.append(h);
 const gallery=document.createElement('div');gallery.className='photos';s.append(gallery);E('items').append(s);
 views.forEach((v,i)=>{if(!v.id.startsWith(z.id))return;
 const b=document.createElement('button'),im=document.createElement('img'),title=document.createElement('span');im.loading='lazy';im.src=v.highlight?v.light:v.after;im.alt=v.name;title.textContent=v.id+'　'+v.name+(v.highlight?' · 提亮':'');b.append(im,title);gallery.append(b);thumbs[v.id]=b;
 b.onclick=()=>{if(mode!=='pair')mode=v.highlight?'light':'after';choose(i,true)};
 });
}
function display(){
 const v=views[current];if(mode==='light'&&!v.light)mode='after';
 const pair=mode==='pair';E('old').hidden=!pair;E('bar').hidden=!pair;E('range').hidden=!pair;
 E('now').src=mode==='light'?v.light:mode==='before'?v.before:v.after;E('old').src=v.before;
 E('mark').textContent=pair?'左 R19.2　|　右 R19.3':mode==='light'?'R19.3　+'+v.ev.toFixed(2)+' EV':mode==='before'?'原版 R19.2':'修订版 R19.3';
 E('full').href=E('now').src;
 for(const b of document.querySelectorAll('[data-mode]')){b.setAttribute('aria-pressed',String(b.dataset.mode===mode));if(b.dataset.mode==='light')b.disabled=!v.light}
}
function choose(i,scroll){
 current=(i+views.length)%views.length;
 const v=views[current],z=zones.find(z=>v.id.startsWith(z.id));E('region').value=z.id;
 E('index').textContent=(current+1)+' / '+views.length;
 E('title').textContent=v.id+'　'+v.name;E('zoneTitle').textContent=z.name;
 E('description').textContent=v.detail;E('info').textContent=v.orientation+'　'+v.lens+' mm　'+v.kind;
 E('comment').textContent=z.note;E('counts').textContent=z.counts;
 E('source').replaceChildren();for(const obj of z.links){const l=document.createElement('a');l.textContent=obj[0];l.href=obj[1];l.target='_blank';l.rel='noopener noreferrer';E('source').append(l,'　')}
 for(const [id,b] of Object.entries(groups))b.classList.toggle('active',id===z.id);
 for(const [id,b] of Object.entries(thumbs))b.setAttribute('aria-pressed',String(id===v.id));
 fan.setAttribute('d','M0 0 L49 '+(-v.beam)+' L49 '+v.beam+' Z');fan.setAttribute('transform','translate('+v.x+' '+(-v.y)+') rotate('+v.turn+')');dot.setAttribute('cx',v.x);dot.setAttribute('cy',-v.y);
 display();history.replaceState(null,'','#'+v.id);if(scroll)E('stage').scrollIntoView({block:'start'});
}
E('region').onchange=ev=>choose(views.findIndex(v=>v.id.startsWith(ev.target.value)),false);
E('range').oninput=e=>E('screen').style.setProperty('--cut',e.target.value+'%');
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;display()});
E('prev').onclick=()=>choose(current-1,false);E('next').onclick=()=>choose(current+1,false);
document.addEventListener('keydown',e=>{if(['SELECT','INPUT'].includes(e.target.tagName))return;if(e.key==='ArrowLeft')choose(current-1,false);if(e.key==='ArrowRight')choose(current+1,false)});
let item=views.findIndex(q=>q.id===location.hash.slice(1));if(item<0)item=views.findIndex(v=>v.id==='07a');choose(item,false);
</script></html>
