<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中轴草坪 · 多角度现场手册</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f3ec;color:#183c33;font:15px/1.72 'Microsoft YaHei',sans-serif}main{max-width:1440px;margin:auto;padding:25px 4.5vw 3vw}header,nav,.meta,.photos,.rows{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
header{justify-content:space-between;padding-bottom:15px;border-bottom:1px solid #bacac2;letter-spacing:1px}h1{font-size:clamp(27px,4vw,44px);margin:18px 0 0}p{margin:3px 0 12px}small{color:#50685e}.meta{justify-content:space-between}a{color:#266453;text-underline-offset:.26em}
button{cursor:pointer;font:inherit;color:inherit;border:1px solid #bfccc2;background:transparent;border-radius:4px;padding:5px 13px;line-height:1.6}button[aria-pressed=true]{background:#18483d;color:#fff;border-color:#18483d}
nav{margin:16px 0}.photos{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));align-items:start;gap:18px;margin-top:10px}.photos button{border:1px solid transparent;border-radius:6px;box-shadow:0 1px 4px #0e341111;background:#fffdf7;color:#1a382e;text-align:left;overflow:hidden;padding:0 0 9px}.photos button[aria-pressed=true]{box-shadow:0 0 0 2px #087058}.photos button span{display:block;margin:7px 12px 0}
img{display:block;width:100%;object-fit:contain;background:#e1e3df}
.photos img{height:140px;object-fit:cover}.large{display:grid;grid-template-columns:1fr 1fr;align-items:start;gap:13px}.large img{aspect-ratio:1.54;border-radius:4px;background:#182e27}.large.single{grid-template-columns:1fr;max-width:1024px;margin:auto}.large.single img{aspect-ratio:auto;max-height:78vh}
h2{margin:0 0 6px;font-size:21px}.stage{scroll-margin-top:8px}figure{margin:0}figcaption{margin-top:5px;font-size:14px;color:#425e55}.note{padding:12px 0;border-bottom:1px solid #bdccc3}footer{margin-top:24px;border-top:1px solid #bdccc3;padding:13px 0}
table{width:100%;border-collapse:collapse}td,th{padding:8px 6px;text-align:left;border-bottom:1px solid #d8dfd8}td:last-child,th:last-child{text-align:right;white-space:nowrap}summary{cursor:pointer;padding:16px 0 4px;font-weight:bold}
@media(max-width:760px){main{padding:16px}.large{grid-template-columns:1fr}.photos{grid-template-columns:1fr 1fr;gap:8px}.photos img{height:98px}.photos button span{margin:4px 7px 0;font-size:13px}button{padding:5px 8px}.rows{gap:6px}}
</style>
<main><header><b>中山大学　广州校区南校园</b><small>中轴草坪　/　R19.2</small></header>
<h1>HEAD_LABEL</h1><p>SUB_LABEL</p>
<nav aria-label="按区域选择" id="groups"></nav>
<details id="mini"><summary>定位模型相机与九条路线</summary><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:24px;align-items:center"><svg id="plan" viewBox="-104 -129 316 316" width="100%" style="max-height:450px" aria-label="中轴片区北向上平面图"></svg><div><h2 id="position"></h2><p>北向上，绿色线为巡览路线，橙色方向标表示已保存的模型取景。原照片与模型未做精确相机标定。</p><p>图中楼体按 M2 冻结轮廓简绘。图示范围外的楼体可在模型中查看。</p><small>V01 局部坐标，单位为米。地图数据含 © OpenStreetMap contributors。</small></div></div></details>
<section class="stage" id="stage"><div class="meta"><h2 id="title"></h2><div class="rows"><button id="prev">← 上一张</button><span id="n"></span><button id="next">下一张 →</button></div></div><div id="pair" class="large"></div>
<div class="note"><p id="detail"></p><small id="credit"></small></div></section>
<div id="tiles" class="photos"></div>
<details><summary>九条步行路线与取景说明</summary><table><thead><tr><th>路线</th><th>折线长度</th></tr></thead><tbody>TABLE_ROWS</tbody></table><p>路线含共用路段。可在 Blender 的「校园」面板切换路线或低空观察。画面为工程检查取景，部分远处物件与室内在拍摄时按内存裁去。草地颜色、树位和花坛尺寸仍有推定。</p></details>
<footer>FOOT_LABEL</footer></main>
<script>
const data=JSON_ROWS;
const el=id=>document.getElementById(id);
const mapdata=PLAN_DATA;
function add(tag,attrs,label){
 const v=document.createElementNS('http://www.w3.org/2000/svg',tag);
 Object.entries(attrs).forEach(([k,t])=>v.setAttribute(k,t));if(label)v.textContent=label;
 el('plan').append(v);return v
}
add('rect',{x:-96,y:-121,width:300,height:300,fill:'#e5ebdd',stroke:'#98ab9d'});
function coords(points){return points.map(([x,y])=>x+','+(-y)).join(' ')}
for(const r of mapdata.buildings)add('polygon',{points:coords(r),fill:'#c2b7a6',stroke:'#a89980','stroke-width':.46})
for(const r of mapdata.lines)add('polyline',{points:coords(r),stroke:'#236c58','stroke-width':1.6,fill:'none'})
for(const [x,y,lab] of mapdata.labels)add('text',{x,y:-y,'font-size':7,'text-anchor':'middle',fill:'#183c33'},lab)
const mark=add('path',{d:'M-3 -4L12 0L-3 4L-1 0Z',fill:'#d15526',stroke:'#fff','stroke-width':.7})
function track(r){
 const k=r.right.split('/').pop().replace('.png',''),q=mapdata.views[k]
 mark.style.display=q?'':'none'
 if(q)mark.setAttribute('transform','translate('+q[0]+' '+(-q[1])+') rotate('+q[2]+')')
 el('position').textContent=q?r.title+'　·　('+q[0]+', '+q[1]+')':r.title+'　·　整体或方向参考'
}
let z='全部',i=0,rows=data;
function button(label,action){const b=document.createElement('button'); b.type='button';b.textContent=label;b.onclick=action;return b}
function figure(src,cap){
 const fig=document.createElement('figure'),a=document.createElement('a'),im=document.createElement('img'),label=document.createElement('figcaption');a.href=src;a.target='_blank';im.src=src;im.alt=cap;label.textContent=cap;a.append(im);fig.append(a,label);return fig
}
function focus(j,scroll){
 i=(j+rows.length)%rows.length;
 const r=rows[i];track(r);el('title').textContent=r.title;el('detail').textContent=r.comment;el('n').textContent=(i+1)+' / '+rows.length;
 const pair=el('pair');pair.replaceChildren();pair.classList.toggle('single',!r.left);
 if(r.left)pair.append(figure(r.left,r.label));pair.append(figure(r.right,r.caption));
 el('credit').textContent=r.hint+'　';if(r.url){const link=document.createElement('a');link.href=r.url;link.textContent='查看来源';link.target='_blank';link.rel='noopener noreferrer';el('credit').append(link)}
 Array.from(el('tiles').children).forEach((b,k)=>b.setAttribute('aria-pressed',String(k===i)));
 if(scroll) el('stage').scrollIntoView({block:'start'});
}
function select(label){
 z=label;rows=z==='全部'?data:data.filter(x=>x.zone===z);
 Array.from(el('groups').children).forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===z)));
 el('tiles').replaceChildren();
 rows.forEach((r,k)=>{const b=button('',()=>focus(k,true)),im=document.createElement('img'),s=document.createElement('span');im.src=r.left||r.right;im.alt=r.title;im.loading='lazy';s.textContent=r.title;b.append(im,s);el('tiles').append(b)});
 focus(0,false);
}
for(const label of ['全部',...new Set(data.map(r=>r.zone))])el('groups').append(button(label,()=>select(label)));
el('prev').onclick=()=>focus(i-1,false);el('next').onclick=()=>focus(i+1,false);
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')focus(i+1,false);if(e.key==='ArrowLeft')focus(i-1,false)});
select('全部')
</script></html>
