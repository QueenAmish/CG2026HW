<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>康乐园 · 实景与模型方位对照</title>
<style>
:root{--paper:#f6f4ed;--ink:#123d34;--rule:#bccac0;--sub:#48655d;--ochre:#984326;--brass:#b84c25}
*{box-sizing:border-box}body{margin:0;font:15px/1.62 "Microsoft YaHei","Noto Sans SC",sans-serif;background:var(--paper);color:var(--ink)}
main{margin:auto;padding:21px 0 48px;width:min(94%,1660px)}h1,h2,h3,figure,p{margin:0}h1{font-size:clamp(25px,3vw,43px);line-height:1.26;letter-spacing:1px}h2{font-size:23px}h3{font-size:17px}
a{color:var(--ink);text-underline-offset:4px}a:hover{color:var(--ochre)}button,select{background:#fffef8;color:var(--ink);font:inherit;cursor:pointer;line-height:1.45;border:1px solid var(--rule);padding:7px 13px;border-radius:6px}
button:hover,select:hover{border-color:var(--ink)}button:disabled{opacity:.42;cursor:default}button.active{color:white;background:var(--ink);border-color:var(--ink)}:focus-visible{outline:3px solid var(--brass);outline-offset:3px}
header,.line,.grp,nav,.titlebar{display:flex;align-items:center;gap:11px;flex-wrap:wrap}
header,.line,.titlebar{justify-content:space-between}header{padding-bottom:12px;border-bottom:1px solid var(--rule)}
header .grp{font-size:14px;gap:15px}.top{padding:17px 0 15px}.eyebrow{font:600 13px/1.8 system-ui;letter-spacing:2.1px;color:var(--ochre)}
nav{gap:8px;padding-bottom:15px}.sub,small,figcaption{color:var(--sub);font-size:14px}.titlebar{margin:6px 0 10px}.titlebar .grp{gap:6px}.titlebar b{font-size:21px}
#stage{scroll-margin-top:17px}.photos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:17px}
.view{position:relative;background:#d6ded6;aspect-ratio:4/3;overflow:hidden;border-radius:6px}
.view img{width:100%;height:100%;object-fit:contain;display:block;position:absolute;inset:0}
.badge{position:absolute;left:12px;top:11px;border-radius:4px;background:#163c32ea;color:white;padding:4px 10px;letter-spacing:.4px;font-size:14px}
#stampA{background:#713923e8}figcaption{margin-top:6px;display:flex;align-items:start;justify-content:space-between;gap:10px}figcaption a{white-space:nowrap}
#credit{margin:6px 0 0;font-size:13px;color:var(--sub)}#credit a{color:inherit}
#all{padding-top:18px;margin-top:23px;border-top:1px solid var(--rule)}
#gallery{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:18px 14px;padding-top:12px}
#gallery button{padding:0;border:none;text-align:left;background:none;font-size:14px}
#gallery img{display:block;width:100%;aspect-ratio:4/3;object-fit:contain;background:#e4e7df;margin-bottom:5px;border-radius:4px}
#gallery .active{font-weight:700;color:var(--ochre)}#gallery .active img{outline:4px solid var(--ochre);outline-offset:-4px}#gallery button:hover img{outline:3px solid #41816f;outline-offset:-3px}
#compare{display:grid;grid-template-columns:minmax(300px,.84fr) minmax(280px,1fr) minmax(270px,.89fr);gap:24px;border-top:1px solid var(--rule);margin-top:18px;padding-top:17px}
#compare p{margin-top:6px}aside{background:#e8ede3;border-radius:6px;padding:9px 15px}
#map{display:block;width:100%;height:245px}#map g.pin{cursor:pointer}#map text{font:bold 12px system-ui;text-anchor:middle;dominant-baseline:middle;fill:#fff}
#map g.pin:hover circle{stroke:#be6948;stroke-width:3}#mapKey{font-size:13px}#mapKey span{display:inline-block;vertical-align:middle;width:15px;height:3px;margin:0 3px 2px 5px}
#stations{display:flex;flex-direction:column;gap:7px;margin-top:11px}#stations button{text-align:left;padding:6px 9px;font-size:14px}
#stations button.active{background:#e1ebe2;color:var(--ink);border-color:#668574;font-weight:600}
#measure{font-size:14px;padding:10px 0;border-top:1px solid var(--rule);margin-top:13px;font-variant-numeric:tabular-nums}
#origLink a{display:inline-block;margin-right:8px}
#split{position:relative;margin:auto;width:min(100%,1032px)}#split .view{--cut:48%}
#clip{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}#bar{position:absolute;width:2px;top:0;bottom:0;background:#fff;left:var(--cut)}
#slider{width:100%;accent-color:#99432e;cursor:ew-resize}#split .badge{top:auto;bottom:11px}
footer{margin-top:24px;border-top:1px solid var(--rule);padding-top:13px;color:var(--sub);font-size:14px}
[hidden]{display:none!important}
@media(max-width:1050px){#compare{grid-template-columns:1fr 1fr;gap:16px}aside{grid-row:span 2}#gallery{grid-template-columns:repeat(4,minmax(0,1fr))}button{font-size:14px;padding:6px 10px}.titlebar b{font-size:19px}}
@media(max-width:750px){body{font-size:14px}main{width:94%;padding-top:13px}.photos,#compare{grid-template-columns:minmax(0,1fr);gap:12px}header .grp{font-size:13px;gap:10px}#gallery{grid-template-columns:repeat(2,minmax(0,1fr))}.sub,small,figcaption{font-size:13px}nav,.grp{gap:6px}.badge{font-size:12px;left:7px;top:7px}button,select{font-size:13px;padding:6px 8px}#stations{flex-direction:row;flex-wrap:wrap}#map{height:221px}#compare{display:flex;flex-direction:column}#compare>section{order:-1}#all{scroll-margin-top:9px}#gallery button{font-size:13px}}
</style>
<main>
<header><strong>中山大学　广州校区南校园</strong><div class="grp"><a href="#all">全部视角</a><a href="实景与修订.png">实景速览</a><a href="方位机位.csv">方位表</a><a href="核验与说明.md">复核说明</a></div></header>
<div class="top line"><div><div class="eyebrow">KANGLE GARDEN　 /　 R19.6</div><h1>实景与模型方位对照</h1></div><span class="sub">21 个新视角　·　点击地图切换位置</span></div>
<nav id="nav"></nav>
<section id="stage">
<div class="titlebar"><div class="grp"><b id="headline"></b><small id="count"></small></div>
<div class="grp"><button data-m="ref">实景对读</button><button data-m="old">前后并排</button><button data-m="slide">滑动对比</button><button id="lift" aria-label="实景对读时切换提亮显示">林下提亮</button><button id="prev" aria-label="上一个机位">←</button><button id="next" aria-label="下一个机位">→</button></div></div>
<div id="pair" class="photos">
<figure><div class="view"><img id="a" alt="参照"><span class="badge" id="stampA"></span></div><figcaption><span id="capA"></span><a target="_blank" rel="noopener" id="fullA">原图 ↗</a></figcaption></figure>
<figure><div class="view"><img id="b" alt="修订后模型"><span class="badge">R19.6　修订后</span></div><figcaption><span id="capB"></span><a target="_blank" rel="noopener" id="fullB">原图 ↗</a></figcaption></figure>
</div>
<div id="split" hidden><div class="view" id="wipe"><img id="bottom" alt="R19.6"><img id="clip" alt="R19.5"><div id="bar"></div><span class="badge">左 R19.5 ｜ 右 R19.6</span></div><input type="range" min="0" max="100" id="slider" value="48" aria-label="同机位前后滑动对比"></div>
<p id="credit"></p>
<div id="compare">
<aside><div class="line"><strong>所在位置</strong><span class="sub">北 ↑　V01</span></div><svg viewBox="-176 -181 464 419" id="map"></svg>
<div id="mapKey"><span style="background:#ad532b"></span>照片方位　<span style="background:#126948"></span>模型视线</div></aside>
<section><h3 id="state"></h3><p id="basis"></p><div id="measure"></div><p class="sub" id="match"></p><p id="origLink"></p></section>
<div><h3>这处的其他角度</h3><div id="stations"></div><p class="sub" id="hint"></p></div>
</div>
</section>
<section id="all"><div class="line"><h2>全片巡检</h2><small>按 ← → 切换机位　/　缩略图为修订后的 Blender 取景</small></div><div id="gallery"></div></section>
<footer>相机经纬度来自公开照片记录。照片定位、方位和模型原点各有误差，角度、构图和焦距为近似匹配。只有两版模型的同机位对照使用滑杆。实景与保护图则的日期及范围不同，未实测的尺寸、装饰、遮挡面和树位含推定。<br>
<a href="图源与许可.md">照片出处与许可</a>　<a href="核验/最终相机核验.json">相机清单</a>　<a href="核验/总图独立回读.json">保存版回读</a>　底图含 <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>。</footer>
</main>
<script>
const db=SCENE196,rows=db.rows,refs=db.refs,$=t=>document.getElementById(t),ns='http://www.w3.org/2000/svg';
const pins={},tabs={},thumbs={};let ix=0,mode='ref',lift=true;
function add(tag,el,label){let b=document.createElement(tag);b.textContent=label;el.append(b);return b}
function btn(el,name,f){let b=add('button',el,name);b.onclick=f;return b}
function active(el,on){el.classList.toggle('active',on);el.setAttribute('aria-pressed',String(on))}
function link(el,text,url){let l=add('a',el,text);l.href=url;l.target='_blank';l.rel='noopener';return l}
function svg(tag,attrs,el=$('map')){let z=document.createElementNS(ns,tag);for(const k of Object.keys(attrs))z.setAttribute(k,attrs[k]);el.append(z);return z}
const poly=a=>a.map(t=>t[0]+','+(-t[1])).join(' ');
svg('polygon',{points:poly(db.region),fill:'#d4e1ce',stroke:'#93a984','stroke-width':1.5});
db.paths.forEach(p=>svg('polyline',{points:poly(p),fill:'none',stroke:'#819b83','stroke-width':2.1}));
db.blocks.forEach(p=>svg('polygon',{points:poly(p),fill:'#b8a68d',stroke:'#85755d','stroke-width':1.1}));
const rays=svg('g',{'pointer-events':'none'});
function go(id){select(rows.findIndex(r=>r.unit===id))}
for(let z of db.groups){
 let id=z.unit;
 tabs[id]=btn($('nav'),z.label,()=>go(id));
 let g=svg('g',{class:'pin',transform:'translate('+z.pin[0]+' '+(-z.pin[1])+')'});
 pins[id]=svg('circle',{r:15.3,stroke:'#fbfff5','stroke-width':1.1},g);svg('text',{x:0,y:0},g).textContent=z.number;g.onclick=()=>go(id)
}
function ray(pos,az,c,width){
 let g=svg('g',{transform:'translate('+pos[0]+' '+(-pos[1])+') rotate('+(az-90)+')'},rays);
 svg('path',{d:'M0 0 L58 -'+width+' L58 '+width+' Z',fill:c,'fill-opacity':.14},g);svg('path',{d:'M0 0H57L50 -4M57 0L50 4',fill:'none',stroke:c,'stroke-width':2.6},g);
 svg('circle',{cx:0,cy:0,r:3.9,fill:c},g)
}
function display(){
 const r=rows[ix],ref=refs[r.ref],allowed=!!ref&&!!ref.file;
 if(mode==='ref'&&!allowed)mode='old';
 const slide=mode==='slide',real=mode==='ref';
 $('pair').hidden=slide;$('split').hidden=!slide;
 for(let el of document.querySelectorAll('[data-m]')){active(el,el.dataset.m===mode);el.disabled=el.dataset.m==='ref'&&!allowed}
 $('lift').disabled=!real;active($('lift'),real&&lift);$('b').src=$('fullB').href=real&&lift?r.light:r.after;$('bottom').src=r.after;$('clip').src=r.before;
 $('a').src=$('fullA').href=real?ref.file:r.before;
 const hasAngle=Number.isFinite(r.heading_offset);
 const angle=hasAngle?'　·　方位差 '+Math.abs(r.heading_offset).toFixed(1)+'°':'';
 $('stampA').textContent=real?((hasAngle&&Math.abs(r.heading_offset)>15?'换向参照':ref.kind)+angle):'R19.5　修订前';
 $('capA').textContent=real?ref.name+(ref.name.includes(ref.date)?'':'　·　'+ref.date):'同一相机与曝光设置，采样数和画幅尺寸有差别。';
 $('capB').textContent=r.name+'　·　'+r.mm+' mm　·　'+(real&&lift?'提亮 +'+r.light_ev.toFixed(2)+' EV':'模型原曝光');
 $('credit').replaceChildren();
 if(real){$('credit').append('图源　');link($('credit'),ref.author,ref.source);if(ref.rights){$('credit').append('　/　');link($('credit'),ref.license,ref.rights)}else $('credit').append('　·　本地资料核查') }
 else if(ref&&!allowed){$('credit').append('图则照片仅在工作站显示，此处为修订前后模型。');link($('credit'),'查看图则第 71 页 ↗',ref.source)}
 else $('credit').textContent='前后均为模型画面。场外背景止于切片，机位取景时按距离简化了部分远景实例和室内。'
}
function select(i,scroll=false){
 ix=(i+rows.length)%rows.length;const r=rows[ix],z=db.groups.find(t=>t.unit===r.unit),ref=refs[r.ref];
 $('headline').textContent=r.id+'　'+r.name;$('count').textContent=(ix+1)+' / '+rows.length;
 $('state').textContent=r.state;$('basis').textContent=r.fact;
 $('measure').textContent='模型机位　X '+r.eye[0].toFixed(2)+'　Y '+r.eye[1].toFixed(2)+'　Z '+r.eye[2].toFixed(2)+' m　·　朝向 '+r.heading.toFixed(1)+'°';
 $('match').textContent=ref&&ref.xy?'实拍记录方位 '+ref.az.toFixed(1)+'°。换算至模型坐标后两机位平面相距约 '+r.approx_delta.toFixed(1)+' m，方位差约 '+Math.abs(r.heading_offset).toFixed(1)+'°。':ref?'原照没有用于对位的相机记录，按可见构件判断。':'此机位用于检查保存模型。';
 $('origLink').replaceChildren();if(ref)link($('origLink'),'查原始出处 ↗',ref.source);if(z.link)link($('origLink'),'补充资料 ↗',z.link);
 $('hint').textContent=z.hint;
 for(let [n,b]of Object.entries(tabs)){let on=Number(n)===r.unit;active(b,on);pins[n].setAttribute('fill',on?'#994829':'#254e41')}
 for(let [n,b]of Object.entries(thumbs))active(b,n===r.id);
 rays.replaceChildren();if(ref&&ref.xy)ray(ref.xy,ref.grid,'#ad532b',17);ray(r.eye,r.heading,'#126948',18);
 $('stations').replaceChildren();
 rows.forEach((p,j)=>{if(p.unit===r.unit)active(btn($('stations'),p.id+'　'+p.name.split(' · ').pop(),()=>select(j)),ix===j)});
 if(mode!=='slide')mode=ref&&ref.file?'ref':'old';
 display();history.replaceState(null,'','#'+r.id);if(scroll)$('stage').scrollIntoView({block:'start'})
}
rows.forEach((r,j)=>{let b=btn($('gallery'),r.id+'　'+r.name,()=>select(j,true)),im=document.createElement('img');im.loading='lazy';im.alt=r.name;im.src=r.after;b.prepend(im);thumbs[r.id]=b});
$('prev').onclick=()=>select(ix-1);$('next').onclick=()=>select(ix+1);
$('lift').onclick=()=>{lift=!lift;display()};
$('slider').oninput=e=>$('wipe').style.setProperty('--cut',e.target.value+'%');
document.querySelectorAll('[data-m]').forEach(el=>el.onclick=()=>{mode=el.dataset.m;display()});
document.addEventListener('keydown',e=>{if(e.target.tagName!=='INPUT'){if(e.key==='ArrowRight')select(ix+1);if(e.key==='ArrowLeft')select(ix-1)}});
select(Math.max(0,rows.findIndex(r=>r.id===location.hash.slice(1))))
</script></html>
