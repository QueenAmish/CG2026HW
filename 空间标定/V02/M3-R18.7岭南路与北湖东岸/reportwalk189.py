from sites28 import *
from guide28 import index_map
import json,html
from collections import defaultdict
walk=read(TALK/'实走独立读验.json')
air=read(TALK/'低空路径实测.json')
near=read(TALK/'低空近距点.json')
print('closest',sorted(near,key=lambda x:x['offset'])[:1])
archive=read(W/'SYSU-South-R18.9.verify.json')
assert walk['scene']==air['master']==digest(MASTER) and not walk['hits']and not air['hits']and archive['all_passed']
assert sum(int(row['stations'])for row in walk['cases'])==13905
assert max(row['max_offset']for row in walk['cases'])<.004
info=[]
for r in walk['cases']:
 records=[]
 for height in (32,43):
    v=sorted([q for q in near if q['station'][0]==r['key']and q['height']==height],key=lambda x:x['offset'])
    records.append(dict(alt=height,n=len(set(q['index']for q in v)),closest=(v[0]if v else None)))
 r['air']=records
 info.append({k:z for k,z in r.items()if k!='positions'})
print('approach',[(c['road'],c['air'][1]['n'])for c in info if c['air'][1]['n']])
write(TALK/'最终步行核对.json',dict(sha=digest(MASTER),routes=info,settings=air))
page="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:,"><title>康乐园 · 校道实测复核</title>
<style>
*{box-sizing:border-box}body{background:#f6f4eb;color:#163c32;font:15px/1.7 "Microsoft YaHei UI",sans-serif;margin:0}main,.head{max-width:1290px;width:93%;margin:auto}header{background:#124033;color:#fffaf0}.head{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:16px 0;flex-wrap:wrap}a{color:#874124;text-underline-offset:4px}header a{color:inherit}h1{font:700 clamp(28px,3.2vw,46px)/1.3 SimSun,serif;margin:22px 0 5px}p{margin:5px 0;color:#41564e}.layout{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(326px,1fr);gap:20px;margin-top:20px}.map{background:#ecede4;border:1px solid #cbd5c9;border-radius:6px;position:relative;display:flex;align-items:center}.map svg{width:100%;height:auto}.label{position:absolute;top:12px;left:20px;font-size:13px}.north{position:absolute;top:16px;right:16px}.stats{display:grid;grid-template-columns:1fr 1fr;border:1px solid #c2ccc1;border-width:1px 0;gap:16px;padding:12px 0}.stats span{display:block;color:#476252;font-size:13px}.stats b{font:32px/1.3 Georgia,serif;color:#924825}select{background:#fffefa;border:1px solid #acbfae;padding:9px 12px;width:100%;font:18px SimSun,'Microsoft YaHei UI',serif;font-weight:700;color:inherit;border-radius:4px}input{width:100%;accent-color:#c05d29}#desc{font-size:14px}#profile{height:100px;width:100%}.chip{display:flex;justify-content:space-between;font-size:13px;gap:12px}section{margin:28px 0}.jump{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:8px}button{font:14px/1.7 'Microsoft YaHei UI',sans-serif;cursor:pointer;border:1px solid #bec8bb;color:#1a483a;background:none;padding:7px 6px;border-radius:4px}button:hover,.on{background:#153f34;color:white}h2{font-size:18px}footer{border-top:1px solid #bdc9bc;padding:16px 0 30px;font-size:13px}#warn{color:#895124;padding-top:8px}#pointer{fill:#cc5222;stroke:#fff;stroke-width:5}strong{font-weight:600}.path{stroke:#b45331;stroke-width:13;fill:none;stroke-linejoin:round;stroke-linecap:round}
@media(max-width:815px){.layout{grid-template-columns:1fr}.stats b{font-size:27px}}
</style></head><body><header><div class="head"><strong>南校园 · 行走与低空</strong><a href="交付R18.9/南校园实走.html">49 个实走视角</a><a href="私有取证/同址对读.html">本机实景对照</a><a href="交付R18.9/范围与资料.html">建筑索引</a></div></header>
<main><h1>23 段校道，沿途查验</h1><p>在 R18.9 保存总图上，按校道每半米取样。选择一条路线，拖动滑块查看相机在地图上的位置和路面标高。</p>
<div class="layout"><div class="map"><span class="label">红线为选中校道，圆点为当前取样位置</span><span class="north">↑ 北</span><svg viewBox="-880 -704 1760 1414">{{MAP}}<path class="path" id="line"/><circle id="pointer" r="17"/></svg></div>
<div><select id="routes" aria-label="校道"></select><div class="stats" id="stats"></div><p id="desc"></p><svg viewBox="0 0 500 100" id="profile" preserveAspectRatio="none"></svg><div class="chip"><span>路面标高变化 · 纵向比例放大</span><span id="number"></span></div><input type="range" min=0 step=1 id="seek" aria-label="沿路进度"><p id="warn"></p><p id="clear"></p></div></div>
<section><h2>全部道路</h2><div class="jump" id="jump"></div></section>
<section><h2>怎么读这些结果</h2><p>全长 6,941 米，共 13,905 个位置。以 1.63 米眼高，以及左右各偏移 0.212 米、距路面 1.43 米的位置，沿相邻站点检查静态网格。未检出中心及两侧射线被静态构件截断。路线支承误差取采样标高与附近静态网格最近命中高程之差，最大约 3.4 毫米。</p>
<p>另沿路面上方 32 米和 43 米两档检查静态构件。单档 13,882 个连续段，未检出路径线段与受检网格相交。仅记录 3 米内的最近距离，标记点供检查画面遮挡。两档不包含自动避障。模型里的测量不代表现实飞行安全或实地通行条件。</p>
<p>检测范围不含动态枝叶、人物和任意自由飞行路径。13 条进楼路线单独用保存网格复核，没有重复计入这 23 条室外路线。近树点仅按已有锚点初筛，不能代表完整树冠或人体外形。</p></section>
<footer>工作站复核页 · <a href="SYSU-South-R18.9.verify.json">异址重开记录</a>　<a href="复核/路口/最终步行核对.json">可读取的数据</a>　<a href="交付R18.9/打开说明.md">操作说明</a></footer>
</main><script>
const data={{DATA}},get=k=>document.getElementById(k),pick=get('routes'),seek=get('seek');let active;
pick.innerHTML=data.map((q,i)=>'<option value="'+i+'">'+String(i+1).padStart(2,'0')+'　'+q.road+'</option>').join('');
get('jump').innerHTML=data.map((q,i)=>'<button data-idx="'+i+'">'+q.road+'</button>').join('');
function update(){const i=+seek.value,p=active.positions[i];get('pointer').setAttribute('cx',p[0]);get('pointer').setAttribute('cy',-p[1]);get('number').textContent=(i/2).toFixed(1)+' m · Z '+p[2].toFixed(2)+' m';get('pos').setAttribute('x1',500*i/(active.positions.length-1));get('pos').setAttribute('x2',500*i/(active.positions.length-1))}
function choose(i){pick.value=i;const r=active=data[i],p=r.positions,c=r.air[1];seek.max=p.length-1;seek.value=c.closest?c.closest.station[1]:Math.round(p.length*.49);get('line').setAttribute('d','M'+p.map(q=>q[0]+','+(-q[1])).join(' '));
const stats=[['路线长度 · 米',r.metres.toFixed(1)],['位置数',p.length],['最大支承差 · 毫米',(1000*r.max_offset).toFixed(2)],['静态遮挡命中',r.eye_blocked+r.left_blocked+r.right_blocked]];
get('stats').innerHTML=stats.map(([n,k])=>'<div><span>'+n+'</span><b>'+k+'</b></div>').join('');
const heights=p.map(q=>q[2]),lo=Math.min(...heights),hi=Math.max(...heights);get('desc').textContent='沿路高程范围 '+lo.toFixed(2)+' 至 '+hi.toFixed(2)+' 米。';
get('profile').innerHTML='<path fill="#cbdccc" stroke="#54765b" d="M0,100 L'+p.map((q,j)=>(500*j/(p.length-1))+','+(90-(q[2]-lo)*78/Math.max(.1,hi-lo))).join(' ')+' L500,100 Z"/><line id="pos" y1=1 y2=100 stroke="#c95c24" stroke-width=2/>';
get('warn').textContent=r.air.map(x=>x.alt+' 米视角'+(x.closest?'有 '+x.n+' 处近距点，最近约 '+x.closest.offset.toFixed(2)+' 米。':'未发现 3 米内的受检构件。')).join(' ');
get('clear').textContent='近距点是离静态表面较近的取样点，连续多点可能对应同一面墙。';
document.querySelectorAll('#jump button').forEach(b=>b.classList.toggle('on',+b.dataset.idx===i));update()}
seek.oninput=update;pick.onchange=()=>choose(+pick.value);get('jump').onclick=e=>{if(e.target.tagName==='BUTTON'){choose(+e.target.dataset.idx);window.scrollTo(0,0)}};choose(7);
</script></body></html>"""
out=page.replace('{{MAP}}',index_map()).replace('{{DATA}}',json.dumps(walk['cases'],ensure_ascii=False,separators=(',',':')))
(W/'沿路复验.html').write_text(out,'utf8')
