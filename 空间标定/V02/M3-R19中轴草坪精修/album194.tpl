<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>康乐园 · 六栋建筑与西阶</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#1b3930;background:#f6f5ef;font:15px/1.65 "Microsoft YaHei",sans-serif}main{max-width:1500px;margin:auto;width:93%;padding:27px 0}header,.strip,.line,nav,.group{display:flex;flex-wrap:wrap;align-items:center;gap:9px}header,.line{justify-content:space-between}header{border-bottom:1px solid #b5c6bb;padding-bottom:15px}.k{font:600 13px/1.5 system-ui;letter-spacing:2px;color:#975131}a{color:#205340;text-underline-offset:4px}button{background:#fffef9;padding:8px 12px;border-radius:6px;border:1px solid #c3cfc4;font:inherit;color:inherit;cursor:pointer}button:hover{border-color:#356453}button[aria-pressed=true]{background:#214a3d;color:white}button:focus-visible,a:focus-visible{outline:3px solid #c35e2d}button[disabled]{opacity:.46;cursor:default}h1,h2,h3,p{margin:0}h1{font-size:clamp(27px,3.1vw,42px);letter-spacing:1px}h2{font-size:23px;margin:5px 0}p{margin:7px 0}.sub,small{color:#566c62}h3{font-size:17px}.intro{margin:17px 0 13px}nav{gap:7px;margin:9px 0 17px}nav button{font-size:14px}.main{display:grid;grid-template-columns:minmax(0,2.5fr) minmax(265px,1fr);gap:28px;align-items:start}.screen{background:#192e27;position:relative;aspect-ratio:1.6;border-radius:6px;overflow:hidden;--pct:48%}.screen img{display:block;object-fit:contain;position:absolute;inset:0;width:100%;height:100%}#old{clip-path:inset(0 calc(100% - var(--pct)) 0 0)}#bar{position:absolute;left:var(--pct);top:0;bottom:0;width:2px;background:white}#flag{position:absolute;bottom:10px;left:10px;background:#17372cda;color:white;padding:4px 10px;font-size:12px;border-radius:4px}#range{width:100%;margin:9px 0 0;accent-color:#275349}.controls{margin:10px 0 5px;font-size:14px}#focus{scroll-margin-top:14px}#summary{border-top:1px solid #bcc9bf;border-bottom:1px solid #bcc9bf;padding:11px 0;margin:11px 0;font-weight:bold;font-size:14px}#sources{font-size:14px}#diagram{margin-top:11px;background:#e9ede4;width:100%;border-radius:6px;display:block}#diagram text{font:600 13px system-ui;fill:white;text-anchor:middle;dominant-baseline:central}#diagram g{cursor:pointer}#diagram g:hover circle{fill:#a95d36}.s{border-top:1px solid #bcc9bf;margin-top:21px;padding:12px 0}.tiles{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(199px,1fr));margin-top:13px}.tiles button{background:none;border:none;padding:0;color:#214638;text-align:left;font-size:14px}.tiles img{display:block;width:100%;aspect-ratio:1.6;border-radius:4px;object-fit:contain;background:#e3e6de;margin-bottom:4px}.tiles button[aria-pressed=true] img{outline:4px solid #a15334;outline-offset:-4px}.tiles button[aria-pressed=true]{color:#944828;font-weight:bold}footer{margin:20px 0;font-size:14px;border-top:1px solid #bcc9bf;padding-top:12px}#orig{font-weight:600}.line b{font-size:17px}#film{margin-top:8px}.hidden,[hidden]{display:none!important}
@media(max-width:860px){.main{grid-template-columns:100%;gap:10px}#diagram{max-height:268px}.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}button,nav button{padding:7px;font-size:13px}.line b{font-size:15px}main{padding:14px 0}.intro{margin:14px 0 8px}nav{gap:5px}aside{display:grid;grid-template-columns:1fr 1fr;gap:14px}}@media(max-width:540px){aside{display:block}#flag{font-size:11px;left:5px;bottom:5px}.controls{gap:5px}#summary{margin:6px 0}h2{font-size:20px}}
</style>
<main>
<header><b>中山大学　广州校区南校园</b><div class="group"><a href="六栋速览.png">速览</a>　<a href="工程说明.md">打开说明</a>　<a href="核对/总图独立回读.json">总图检查</a></div></header>
<div class="line intro"><div><span class="k">KANGLE GARDEN　/　R19.4</span><h1>中轴六栋与图书馆西阶</h1></div><b>19 个层位　·　174 个登记空间</b></div>
<nav id="menu"></nav>
<section id="focus" class="main"><div><div class="screen" id="screen"><img id="photo" alt="工程照片"><img id="old" alt="修订前" hidden><span id="bar" hidden></span><span id="flag"></span></div>
<input type="range" value="48" min="0" max="100" id="range" aria-label="比较前后图" hidden>
<div class="line controls"><div class="strip"><button id="prev" aria-label="上一幅">←</button><button id="next" aria-label="下一幅">→</button><button id="bright">提亮检查</button><button id="normal">原曝光</button><button id="pair">前后对比</button></div><a id="orig" target="_blank" rel="noopener">原尺寸</a></div>
<div class="line"><b id="legend"></b><small id="idx"></small></div>
<p class="sub" id="note"></p>
</div><aside><div><div id="number" class="k"></div><h2 id="name"></h2><p id="desc"></p><div id="summary"></div><p id="sources"></p><p id="modelLinks"></p></div><div><svg id="diagram" viewBox="-175 -186 465 420" aria-label="中轴切片校舍位置"></svg><small>北 ↑　数字为校内楼号。点选切换。橙色为当前建筑。</small></div></aside></section>
<section class="s"><h2>校园内取景</h2><p class="sub">均从本版合并工程重开拍摄。前后对比沿用同一机位和原曝光，部分机位只在本轮设置。渲染采样数与输出尺寸可能不同。</p><div id="film" class="tiles"></div></section>
<section class="s" id="model"><h2 id="modelTitle">单栋白模与层位</h2><p class="sub">剖视与室内来自同批单栋白模。点击任一图片返回主图。</p><div id="white" class="tiles"></div></section>
<footer>原有台账编号沿用。黑石屋按 306 号位置展示，305 号采用独立修订方案。房间、陈设和部分构造为推定。照片中薄雾以外没有补建切片外的完整背景。平面图沿用 M2 数据，含 <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>。<br>按 ← → 切换同一组的取景。完整工作站目录包含模型链接。单独携带照片时可浏览本页与检查记录。</footer>
</main>
<script>
const data=MODEL_DATA,$=i=>document.getElementById(i),zones=data.zones;
let zone=zones[0],view=zone.views[0],mode='bright',pool=[],tabs={},pins={};
function button(host,label,click){const b=document.createElement('button');b.textContent=label;b.onclick=click;host.append(b);return b}
function svg(tag,attrs,parent=$('diagram')){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(let k in attrs)n.setAttribute(k,attrs[k]);parent.append(n);return n}
const poly=arr=>arr.map(([x,y])=>x+','+(-y)).join(' ');
svg('polygon',{points:poly(data.region),fill:'#d1dbc8',stroke:'#849682'});
for(const d of data.blocks)svg('polygon',{points:poly(d),fill:'#aca799',stroke:'#827b70','stroke-width':.6});
for(const q of data.paths)svg('polyline',{points:poly(q),fill:'none',stroke:'#7b9686','stroke-width':1.8});
for(const z of zones){tabs[z.id]=button($('menu'),z.id+'　'+z.short,()=>choose(z,z.views[0]));let g=svg('g',{transform:'translate('+z.loc[0]+' '+(-z.loc[1])+')'});pins[z.id]=svg('circle',{r:17,stroke:'#f5f4eb','stroke-width':2},g);svg('text',{y:1},g).textContent=z.id;g.onclick=()=>choose(z,z.views[0])}
function press(el,on){el.setAttribute('aria-pressed',String(on))}
function link(host,label,url){let a=document.createElement('a');a.textContent=label;a.href=url;a.target='_blank';a.rel='noopener noreferrer';host.append(a,'　')}
function show(){
 const pair=mode==='pair'&&!!view.old,bright=mode==='bright'&&!!view.light;
 $('photo').src=bright?view.light:view.src;$('photo').alt=view.caption;$('orig').href=$('photo').src;
 $('old').hidden=$('bar').hidden=$('range').hidden=!pair;
 if(pair)$('old').src=view.old;else $('old').removeAttribute('src');
 $('flag').textContent=pair?'左 R19.3　｜　右 R19.4':bright?'R19.4　+'+view.ev.toFixed(2)+' EV':view.light?'R19.4　原曝光':'独立白模　'+zone.id;
 $('bright').disabled=!view.light;$('normal').disabled=!view.light;$('pair').disabled=!view.old;
 for(let k of ['bright','normal','pair'])press($(k),!!view.light&&mode===k);
 $('legend').textContent=view.caption;$('idx').textContent=(pool.indexOf(view)+1)+' / '+pool.length;
 $('note').textContent=pair?'拖动滑杆对照同一机位。'+(view.diff||''):view.diff||'从单栋工程重开后取景，平面及设施含推定。';
 history.replaceState(null,'','#'+view.key)
}
function choose(z,q,scroll=false){
 zone=z;view=q;pool=q.light?z.views:z.whites;mode=q.light?'bright':'normal';
 for(const other of zones){press(tabs[other.id],z===other);pins[other.id].setAttribute('fill',z===other?'#a04a2e':'#265243')}
 $('number').textContent='校内 '+z.id+'　/　部件 '+z.part;
 $('name').textContent=z.name;$('desc').textContent=z.note;$('summary').textContent=z.counts;
 $('sources').replaceChildren();for(const [t,url]of z.sources)link($('sources'),t+' ↗',url);
 $('modelLinks').replaceChildren();if(z.file){link($('modelLinks'),'单栋工程',z.file);link($('modelLinks'),'依据',z.doc)}
 $('model').hidden=!z.whites.length;$('modelTitle').textContent=z.short+' · 白模与层位';
 for(const [ls,id]of [[z.views,'film'],[z.whites,'white']]){
 const el=$(id);el.replaceChildren();for(const m of ls){
 const b=button(el,m.caption,()=>choose(z,m,true)),im=document.createElement('img');im.src=m.light||m.src;im.alt=m.caption;b.prepend(im);press(b,m===view)}
 }
 show();if(scroll)$('focus').scrollIntoView({block:'start'});
}
for(const k of ['bright','normal','pair'])$(k).onclick=()=>{mode=k;show()}
$('range').oninput=ev=>$('screen').style.setProperty('--pct',ev.target.value+'%');
function step(i){choose(zone,pool[(pool.indexOf(view)+i+pool.length)%pool.length])}
$('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);
document.addEventListener('keydown',ev=>{if(ev.target.tagName==='INPUT')return;if(ev.key==='ArrowRight')step(1);if(ev.key==='ArrowLeft')step(-1)});
const request=location.hash.slice(1);let picked=false;for(let z of zones)for(let m of [...z.views,...z.whites])if(request===m.key&&!picked){picked=true;choose(z,m)}if(!picked)choose(zone,view)
</script></html>
