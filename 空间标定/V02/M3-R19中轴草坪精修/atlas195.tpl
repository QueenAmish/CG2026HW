<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>康乐园 · 从门前到室内</title>
<style>
:root{--paper:#f7f5ee;--ink:#163c32;--rust:#9d4027;--rule:#c4d0c6;--muted:#52675e}
*{box-sizing:border-box}body{margin:0;color:var(--ink);font:16px/1.62 "Microsoft YaHei","PingFang SC",sans-serif;background:var(--paper)}
main{margin:auto;width:min(94%,1520px);padding:20px 0 40px}h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(27px,3.8vw,49px);letter-spacing:2px;line-height:1.26}h2{font-size:24px;line-height:1.38}h3{font-size:18px}small,.muted{color:var(--muted);font-size:14px}a{text-underline-offset:4px;color:var(--ink)}a:hover{color:var(--rust)}
header,.spread,.cluster,nav,.line,.loc{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
header,.spread,.line{justify-content:space-between}header{padding-bottom:14px;border-bottom:1px solid var(--rule)}header .cluster{gap:18px;font-size:14px}.intro{margin:21px 0 18px}
.stamp{color:var(--rust);font:600 13px/1.6 system-ui;letter-spacing:1.5px}
button{border:1px solid var(--rule);border-radius:6px;background:#fffef8;padding:8px 13px;font:inherit;font-size:15px;line-height:1.45;color:var(--ink);cursor:pointer;transition:background-color .1s}
button:hover{border-color:var(--ink)}button.active{background:var(--ink);color:white;border-color:var(--ink)}button:focus-visible,a:focus-visible,input:focus-visible{outline:3px solid #b3593b;outline-offset:3px}
#stage{display:grid;grid-template-columns:minmax(0,2.37fr) minmax(290px,1fr);gap:clamp(20px,2.1vw,36px);margin:17px 0 26px;scroll-margin-top:12px}
#frame{position:relative;aspect-ratio:1.6;background:#17251e;border-radius:6px;overflow:hidden;--cut:44%}
#frame img{display:block;position:absolute;inset:0;width:100%;height:100%;object-fit:contain}
#old{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
#bar{position:absolute;left:var(--cut);top:0;bottom:0;width:2px;background:#fff;box-shadow:0 0 0 1px #192b2144}
#tag{position:absolute;bottom:12px;left:12px;background:#153f35ec;color:white;font-size:13px;padding:5px 10px;border-radius:4px}
#slider{display:block;width:100%;accent-color:var(--rust);cursor:ew-resize;margin:13px 0 5px}.line{margin-top:12px}.line a{font-size:14px}
aside{display:flex;flex-direction:column;gap:14px}.loc{color:var(--rust);font-size:14px;letter-spacing:1.1px;font-weight:bold}aside section{padding-top:12px;border-top:1px solid var(--rule)}aside p{margin-top:6px}
#seq{display:flex;flex-direction:column;gap:7px;margin:10px 0 2px}#seq button{background:none;text-align:left;font-size:14px;padding:7px 10px}
#seq button.active{background:#e4ece3;color:var(--ink);border-color:#738f7b;font-weight:bold}
#credit{font-size:14px;margin-top:7px}#credit a{display:inline-block;margin:2px 12px 2px 0}
.rule{border-top:1px solid var(--rule);margin:20px 0 16px;padding-top:18px}
.grid{display:grid;gap:20px 15px;grid-template-columns:repeat(4,minmax(0,1fr));margin-top:13px}
.grid button{background:none;text-align:left;border:0;padding:0}.grid button.active{background:none;color:var(--rust);font-weight:bold}
.grid img{width:100%;display:block;aspect-ratio:1.6;object-fit:cover;border-radius:4px;margin-bottom:6px}
.grid button.active img{outline:4px solid var(--rust);outline-offset:-4px}.grid button:hover img{outline:2px solid #567a69;outline-offset:-2px}
#paths{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));margin-top:14px;gap:18px}
.route{padding:10px 0 0;border-top:1px solid var(--rule)}.route p{font-size:14px;margin-top:4px}footer{border-top:1px solid var(--rule);margin-top:32px;padding-top:13px}
[hidden]{display:none!important}
@media(max-width:900px){#stage{display:block}.grid{grid-template-columns:repeat(3,minmax(0,1fr))}aside{margin-top:18px;display:grid;grid-template-columns:1fr 1fr;gap:16px}header .cluster{gap:10px}.intro{margin:14px 0}#seq button{font-size:13px}body{font-size:15px}}
@media(max-width:600px){main{width:93%;padding:13px 0}button{font-size:14px;padding:7px 9px}header .cluster{font-size:13px}nav,.cluster,header{gap:6px}aside{display:flex}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.grid button{font-size:13px}#stage{margin:13px 0}#tag{bottom:5px;left:5px;font-size:11px}h2{font-size:21px}.line{gap:6px}#seq{flex-direction:row;flex-wrap:wrap}.line a{font-size:13px}}
</style>
<main>
<header><strong>中山大学　广州校区南校园</strong><div class="cluster"><a href="#all">全部机位</a><a href="#tour">入楼路线</a><a href="总览.png">六栋速览</a><a href="打开说明.md">使用说明</a></div></header>
<div class="intro spread"><div><div class="stamp">KANGLE GARDEN　 /　 R19.5</div><h1>从门前到室内</h1></div><span class="muted">6 栋建筑　·　20 组同机位　·　19 条入楼路线</span></div>
<nav id="nav" aria-label="选择建筑"></nav>
<div id="stage">
<div><figure id="frame"><img id="new" alt="修订后"><img id="old" alt="修订前" hidden><i id="bar" hidden></i><span id="tag"></span></figure>
<input id="slider" type="range" min="0" max="100" value="44" aria-label="比较原版和本版" hidden>
<div class="line"><div class="cluster"><button data-mode="new">本版</button><button data-mode="compare">前后对比</button><button data-mode="old">旧版</button><a id="open" target="_blank" rel="noopener">原图</a></div><div class="cluster"><button id="prev" aria-label="上一幅">←</button><small id="count"></small><button id="next" aria-label="下一幅">→</button></div></div>
<p class="muted" style="margin-top:10px" id="info"></p></div>
<aside><div><div class="loc" id="place"></div><h2 id="title"></h2><p id="note"></p></div>
<section><h3>同栋视角</h3><div id="seq"></div></section>
<section><h3>实景依据与推定</h3><p id="extent" class="muted"></p><div id="credit"></div></section>
<div id="walk" class="muted"></div>
</aside></div>
<section class="rule" id="all"><div class="spread"><h2>全部机位</h2><small>点击缩略图看大图，左右方向键切换</small></div>
<div id="film" class="grid"></div></section>
<section id="tour" class="rule"><h2>从入口出发</h2>
<p>在本机启动「去中轴漫游」，到三维视图按 N，选「校园」。前九条为原校道路线，下表从第十条起列出本次入楼路线。进入后拖动进度条或逐步前进，可以调整观察方向。</p>
<div id="paths"></div></section>
<footer class="muted">图片来自 Blender 工程，实拍照片由原作者保留。旧版与本版使用同一相机矩阵、焦距和曝光设置，采样数及图幅有所不同。室内取景只保留本组建筑及道路，方便比较室内采光、材料和陈设。室外按距离裁减画外物件。成果用于画面及模型核查，不作实测平面或导航。<br>
<a href="复验/总图独立回读.json">保存版核查</a>　<a href="复验/室内漫游核验.json">入楼检查</a>　<a href="资料与建模依据.md">资料记录</a></footer>
</main>
<script>
const data=DATA195,rows=data.rows,places=data.places,$=s=>document.getElementById(s),tabs={},thumbs={};
let current=0,mode='new';
function elem(tag,host,t=''){let a=document.createElement(tag);a.textContent=t;host.append(a);return a}
function active(b,v){b.classList.toggle('active',v);b.setAttribute('aria-pressed',String(v))}
function href(host,t,url){let a=elem('a',host,t+' ↗');a.href=url;a.target='_blank';a.rel='noopener noreferrer'}
function show(){const r=rows[current],split=mode==='compare';
 $('new').src=mode==='old'?r.before:r.after;$('old').src=r.before;
 $('old').hidden=$('bar').hidden=$('slider').hidden=!split;
 $('open').href=$('new').src;$('new').alt=r.name;
 $('tag').textContent=split?'左 R19.4　 /　右 R19.5':mode==='old'?'R19.4　修订前':'R19.5　修订后';
 document.querySelectorAll('button[data-mode]').forEach(b=>active(b,b.dataset.mode===mode))
}
function select(j,scroll=false){
 current=(j+rows.length)%rows.length;
 let r=rows[current],p=places.find(t=>t.id===r.group);
 $('title').textContent=r.name;$('count').textContent=(current+1)+' / '+rows.length;
 $('place').textContent=p.id+'　'+p.label+'　｜　'+r.id;$('note').textContent=r.note;$('extent').textContent=p.evidence;
 $('info').textContent='焦距 '+r.focal+' mm　 ·　 取景补偿 +'+r.ev.toFixed(2)+' EV　 ·　 '+r.kind+'观察';
 $('walk').textContent='漫游路线 '+p.routes.map(t=>t.index).join(' / ')+'　 ·　 '+p.routes.length+' 个目的层';
 $('credit').replaceChildren();for(const link of p.links)href($('credit'),...link);
 $('seq').replaceChildren();rows.forEach((v,i)=>{if(v.group===p.id){let b=elem('button',$('seq'),v.id+'　'+v.name);active(b,j===i||current===i);b.onclick=()=>select(i)}});
 for(const [id,b] of Object.entries(tabs))active(b,id===p.id);
 for(const [id,b] of Object.entries(thumbs))active(b,id===r.id);
 show();history.replaceState(null,'','#'+r.id);if(scroll)$('stage').scrollIntoView({block:'start'})
}
for(let p of places){
 let b=elem('button',$('nav'),p.id+'　'+p.short);b.onclick=()=>select(rows.findIndex(t=>t.group===p.id));tabs[p.id]=b;
 const d=elem('div',$('paths'));d.className='route';elem('h3',d,p.id+'　'+p.short);
 for(let v of p.routes)elem('p',d,v.index+'　'+v.title+'　'+v.length.toFixed(1)+' m')
}
rows.forEach((r,j)=>{let b=elem('button',$('film'),r.id+'　'+r.name),im=document.createElement('img');im.src=r.after;im.loading='lazy';im.alt=r.name;b.prepend(im);b.onclick=()=>select(j,true);thumbs[r.id]=b});
$('prev').onclick=()=>select(current-1);$('next').onclick=()=>select(current+1);
$('slider').oninput=e=>$('frame').style.setProperty('--cut',e.target.value+'%');
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;show()});
document.addEventListener('keydown',e=>{if(e.target.tagName==='INPUT')return;if(e.key==='ArrowRight')select(current+1);if(e.key==='ArrowLeft')select(current-1)});
let ix=rows.findIndex(t=>t.id===location.hash.slice(1));select(Math.max(ix,0));
</script></html>
