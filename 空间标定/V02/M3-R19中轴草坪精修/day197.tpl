<!doctype html>
<html lang="zh-CN">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>康乐园里的日常 · R19.7</title>
<style>
:root{color-scheme:light;--sea:#143f35;--pale:#f5f3ec;--dim:#566b62;--line:#cdd4c7;--light:#fffcf7;--rust:#9d4629}
*{box-sizing:border-box}
body{margin:0 auto;font:16px/1.55 "Microsoft YaHei",system-ui,sans-serif;color:var(--sea);background:var(--pale);max-width:1660px;padding:0 clamp(14px,3.4vw,66px)}
a{color:inherit;text-underline-offset:4px}
header,footer,.row,nav{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header,footer{border-bottom:1px solid var(--line);padding:19px 0;font-size:14px}
header strong{display:flex;align-items:center;gap:11px;letter-spacing:.1em}
header strong:before{content:"";width:25px;height:14px;background:var(--sea);border-radius:0 100% 0 100%;transform:rotate(-15deg)}
header nav{gap:20px}
h1{font:700 clamp(28px,2.55vw,43px)/1.3 SimSun,serif;letter-spacing:.05em;margin:22px 0}
button{font:inherit;cursor:pointer;color:inherit;background:none;border:1px solid var(--line);padding:8px 15px;border-radius:6px}
button:disabled{display:none}
button:hover{border-color:#668072}button.on,[aria-pressed=true]{background:var(--sea);border-color:var(--sea);color:white}
nav.modes{gap:6px;font-size:14px;margin:8px 0}
main{display:grid;grid-template-columns:minmax(0,2.55fr) minmax(268px,1fr);gap:clamp(20px,2.7vw,42px);align-items:start}
figure{position:relative;margin:0;overflow:hidden;background:#d9dbca;border-radius:8px;aspect-ratio:3/2}
figure img,#old{display:block;width:100%;height:100%;object-fit:cover}
#wipe{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--pct)) 0 0)}
[hidden],#wipe[hidden]{display:none!important}
#drag{position:absolute;inset:0;cursor:ew-resize;width:100%;height:100%;margin:0;opacity:.002}
#rule{position:absolute;top:0;bottom:0;left:var(--pct);width:2px;background:white;pointer-events:none}
#rule:before{content:"↔";position:absolute;left:1px;top:50%;transform:translate(-50%,-50%);border-radius:50%;width:39px;height:39px;background:white;box-shadow:0 3px 24px #0003;text-align:center;font:bold 23px/38px system-ui}
figure:focus-within #rule:before{outline:3px solid #ddbb8a}
.mark{position:absolute;background:#143328df;color:white;border-radius:4px;padding:6px 13px;font-size:14px;top:13px;left:14px;pointer-events:none}
#markB{left:auto;right:14px}
#credit{display:block;font-size:13px;color:var(--dim);padding:7px 0 0;min-height:30px}
aside{display:flex;flex-direction:column;gap:15px}
small,footer,.dim{color:var(--dim);font-size:14px}
#stamp{font:600 15px/1.4 Consolas,monospace;letter-spacing:.09em;color:var(--rust)}
h2{font-size:clamp(21px,1.75vw,30px);line-height:1.38;margin:0;letter-spacing:.02em}
h3{font-size:14px;letter-spacing:.06em;margin:0 0 6px;color:var(--rust)}
p{margin:0;line-height:1.85}
section{border-top:1px solid var(--line);padding-top:14px}
#info{overflow-wrap:anywhere}
#arrows{display:flex;gap:6px}
#arrows button{font-size:23px;line-height:24px;padding:6px 13px}
#ref{font-size:14px;font-weight:bold;line-height:1.5}
#open{background:var(--light);border:1px solid var(--line);padding:8px 12px;border-radius:5px;text-decoration:none;font-size:14px}
small{font-variant-numeric:tabular-nums}
#thumb{display:grid;gap:11px;grid-template-columns:repeat(6,minmax(0,1fr));margin-bottom:23px}
#thumb button{text-align:left;padding:5px 5px 7px;font-size:13px;line-height:1.55;background:var(--light);border-color:#dcdfd3}
#thumb img{display:block;width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:3px;margin-bottom:6px}
#thumb button.on{background:var(--sea);color:white;border-color:var(--sea)}
#thumb button:hover{border-color:var(--sea)}
#index{margin:24px 0 10px}
footer{border-top:1px solid var(--line);border-bottom:none;margin-bottom:12px}
@media(max-width:1050px){main{grid-template-columns:minmax(0,1.8fr) minmax(232px,1fr)}aside{gap:10px}aside p{font-size:15px}#thumb{grid-template-columns:repeat(4,minmax(0,1fr))}h1{margin:10px 0}}
@media(max-width:790px){main{grid-template-columns:minmax(0,1fr);gap:12px}.row.title{gap:0;margin:8px 0}header{gap:10px;padding:13px 0}header nav{gap:11px;font-size:13px}#thumb{grid-template-columns:repeat(3,minmax(0,1fr))}nav.modes button{padding:7px 10px}#arrows button{font-size:21px}figure .mark{font-size:12px;top:8px;left:8px}#markB{left:auto;right:8px}#index small{display:none}#thumb button{font-size:12px}#thumb{gap:6px}}
@media(max-width:440px){#thumb{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>
<header><strong>中山大学　广州校区南校园</strong><nav><a href="#index">全部机位</a><a href="四处近景.png">近景速览</a><a href="构件近看.png">构件近看</a><a href="资料与建模依据.md">实景出处</a><a href="核验/细部实面复核.json">接地记录</a></nav></header>
<div class="row title" id="focus"><h1>康乐园里的日常</h1><nav class="modes" aria-label="查看方式"><button data-mode="new">新版</button><button data-mode="compare">前后滑动</button><button data-mode="photo">现场照片</button><button data-mode="clay">白模</button></nav></div>
<main>
<div><figure id="frame" style="--pct:42%"><img id="show" alt="模型"><div id="wipe" hidden><img id="old" alt="原版"></div><div id="rule" hidden></div><input type="range" min="0" max="100" value="42" id="drag" aria-label="修订前后分界线" hidden><div class="mark" id="markA"></div><div class="mark" id="markB" hidden>R19.7　修订后</div></figure><div id="credit"></div></div>
<aside>
<div class="row"><span id="stamp"></span><div id="arrows"><button id="prev" aria-label="上一处">←</button><button id="next" aria-label="下一处">→</button></div></div>
<h2 id="name" aria-live="polite"></h2><p id="caption"></p>
<section><h3 id="titleRef"></h3><p id="seen"></p><a id="ref" target="_blank" rel="noopener">查阅原始出处 ↗</a></section>
<section><h3>推定与取舍</h3><p id="extra" class="dim"></p></section>
<div class="row"><small id="lens"></small><a id="open" target="_blank" rel="noopener">原图 ↗</a></div>
</aside></main>
<div id="index" class="row"><b>十二处近景</b><small>可用方向键切换机位　 /　 按空格切换前后对比</small></div>
<div id="thumb"></div>
<footer><span>R19.7　中轴草坪片区　·　生活细节</span><span>实拍只用于核对构造和场景关系，机位与季节有差异。</span></footer>
<script>
const data=DAY197,rows=data.rows,ref=data.refs,$=k=>document.getElementById(k),words=(k,text)=>$(k).textContent=text;
let ix=0,mode='new',bar=$('drag'),buttons=document.querySelectorAll('[data-mode]');
function draw(){
 const q=rows[ix],r=ref[q.ref],photo=!!r.local,white=!!q.white;
 if((mode==='photo'&&!photo)||(mode==='clay'&&!white))mode='new';
 const dual=mode==='compare'||mode==='clay',real=mode==='photo',neutral=mode==='clay';
 buttons.forEach(b=>{b.disabled=(b.dataset.mode==='photo'&&!photo)||(b.dataset.mode==='clay'&&!white);b.setAttribute('aria-pressed',b.dataset.mode===mode)});
 $('show').src=$('open').href=real?r.local:neutral?q.white:q.latest;
 $('show').style.objectFit=real?'contain':'cover';$('show').alt=real?r.where:q.name;
 $('old').src=neutral?q.clay:q.old;
 for(let x of ['wipe','drag','rule','markB'])$(x).hidden=!dual;
 words('markA',real?'实景参照':dual?'R19.6　修订前':'R19.7　'+q.id);
 words('stamp',q.id+'　 ·　 '+String(ix+1).padStart(2,'0')+' / 12');words('name',q.name);
 words('caption',q.note);words('titleRef',photo?'现场可见':'布置依据');words('seen',r.seen);words('extra',r.approx);
 $('ref').hidden=!r.link;if(r.link)$('ref').href=r.link;
 words('credit',real?r.author+'　·　'+r.date+'　·　':neutral?'同机位中性表面，隐藏部分植被，便于检查物件连接。':dual?'同一相机、焦距与曝光。左为原模型，右为新版。采样与出图尺寸有差异。':'Blender 实际网格取景　 /　 仅在检查图中简化部分远景与室内');
 if(real){const l=document.createElement('a');l.textContent=r.license;l.href=r.rights;$('credit').append(l)}
 words('lens',q.mm+' mm　·　'+q.ev.toFixed(2)+' EV');
 Array.from($('thumb').children).forEach((b,j)=>b.classList.toggle('on',j===ix));
 history.replaceState(null,'','#'+q.id)
}
function choose(j,scroll){ix=(j+rows.length)%rows.length;draw();if(scroll)$('focus').scrollIntoView({block:'start'})}
buttons.forEach(b=>b.onclick=()=>{mode=b.dataset.mode;draw()});
bar.oninput=()=>$('frame').style.setProperty('--pct',bar.value+'%')
$('prev').onclick=()=>choose(ix-1);$('next').onclick=()=>choose(ix+1)
rows.forEach((q,i)=>{let b=document.createElement('button'),img=document.createElement('img');img.src=q.latest;img.alt='';b.append(img,q.id+'　'+q.short);b.onclick=()=>choose(i,true);$('thumb').append(b)});
document.addEventListener('keydown',e=>{if(e.target.matches('input'))return;if(e.key==='ArrowRight')choose(ix+1);if(e.key==='ArrowLeft')choose(ix-1);if(e.code==='Space'&&!e.target.matches('button,a')){e.preventDefault();mode=mode==='compare'?'new':'compare';draw()}});
choose(Math.max(0,rows.findIndex(r=>r.id===location.hash.slice(1))))
</script>
</html>
