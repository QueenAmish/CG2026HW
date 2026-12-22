<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中央草坪 · R19 现场复看</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f2eb;color:#18362f;font:16px/1.7 "Microsoft YaHei",sans-serif}main{max-width:1140px;margin:auto;padding:36px 4vw 60px}a{color:#236454;text-underline-offset:.25em}header,nav,.bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}header{border-bottom:1px solid #b7c4b9;padding:10px 0}small,figcaption{color:#54665d;font-size:14px}h1{font-size:clamp(29px,5vw,52px);margin:28px 0 0;letter-spacing:1px}h2{margin:30px 0 10px}p{margin:5px 0 18px}figure{margin:0}img{width:100%;display:block;border-radius:6px}figcaption{margin:7px 0 16px}.slider{position:relative;overflow:hidden;border-radius:6px;--x:42%}.slider img{aspect-ratio:1.5625;object-fit:cover}.slider img+img{position:absolute;inset:0;clip-path:inset(0 calc(100% - var(--x)) 0 0)}.line{position:absolute;inset:0 auto 0 var(--x);width:2px;background:#fff}.bar{flex-wrap:nowrap;margin-top:12px;font-size:14px}input{flex:1;min-width:40px;accent-color:#226b58}.two{display:grid;grid-template-columns:1fr 1fr;gap:15px}table{width:100%;font-size:14px;border-collapse:collapse}td,th{padding:10px 4px;text-align:left;border-bottom:1px solid #ccd2c6}td:nth-child(n+3){white-space:nowrap;text-align:right;font-variant-numeric:tabular-nums}th:nth-child(n+3){text-align:right}footer{margin-top:35px;border-top:1px solid #b7c4b9;padding:16px 0}summary{cursor:pointer;font-weight:bold}details{margin-top:24px}@media(max-width:580px){.two{grid-template-columns:1fr}main{padding:15px}table{font-size:12px}}
</style><main>
<header><strong>中山大学　广州南校园</strong><nav><a href="#look">实景机位</a><a href="#routes">巡览路线</a><a href="#check">交接复核</a></nav></header>
<h1>怀士堂至惺亭</h1>
<p>R19　中央草坪独立工作版　·　9 公顷核心　·　13 个区内建筑部件与 7 个跨界部件</p>
<figure><img src="复核/final_color-wide.png" alt="中轴选区俯视"><figcaption>俯瞰工作区，外缘留给跨界建筑的支承地表随楼体延伸。地块外侧是人为裁界。</figcaption></figure>
<h2 id="look">沿石径向北</h2>
<p>以下为模型同机位对照。拖动滑块可比较两轮切出版本，左侧为初切，右侧为修订。使用相同的相机矩阵和焦距，采样数与分辨率略有差异。</p>
<section id="list"></section>
<h2 id="routes">五条步行路线</h2>
<p>Windows 可运行同目录的「去中轴漫游.cmd」。也可以在 Blender 5.2 中打开工程，从文本编辑器运行「中央草坪巡览.py」，回到三维视图按 N 选「校园」。</p>
<table><thead><tr><th>序号</th><th>路线</th><th>三维长度</th><th>采样站</th></tr></thead><tbody>ROUTE_ROWS</tbody></table>
<figcaption>路线有共用段。北侧林带随步行视角显示，低空模式收起。边缘和远景未补全全校建筑。</figcaption>
<h2 id="check">台阶和校道交接</h2>
<div class="two"><figure><img src="复核/before_white-pavilion.png" alt="修正前"><figcaption>惺亭南阶上沿 · 修正前</figcaption></figure><figure><img src="复核/repair_white-pavilion.png" alt="修正后"><figcaption>圆台在梯口处内收 · 修正后</figcaption></figure>
<figure><img src="复核/before_white-hall.png" alt="怀士堂"><figcaption>怀士堂北侧与前坪</figcaption></figure><figure><img src="复核/before_white-entry.png" alt="史达理堂"><figcaption>史达理堂东阶与室内长廊</figcaption></figure></div>
<details><summary>显示四处实测网格剖面</summary><img src="复核/交接剖面.svg" alt="测线标高变化"></details>
<details><summary>查看切出时的白模顶视</summary><img src="复核/before_white-top.png" alt="顶视"></details>
<footer><nav><a href="复核/主审回读.json">保存版复核数据</a><a href="evidence.json">证据与取舍</a><a href="复核/坐标锁定.json">坐标基准</a><a href="SHA256SUMS.txt">文件校验</a></nav>
<small>工作图使用 Cycles 取景，按内存裁去部分远处对象和室内，保留原模型。植被补植、石材老化与局部尺寸为推定。原始地图含 © OpenStreetMap contributors。</small></footer></main>
<script>
for(const [id,title] of [['walk','从中央草坪看惺亭'],['pavilion','从南阶看悬钟和环形石栏'],['north','铜像北侧石径与两翼树丛']]){
 const f=document.createElement("figure");
 f.innerHTML='<div class="slider"><img src="复核/final_color-'+id+'.png" alt="'+title+'修订后"><img src="复核/before_color-'+id+'.png" alt="'+title+'修订前"><span class="line"></span></div><div class="bar"><span>初切</span><input type="range" min="0" max="100" value="42" aria-label="'+title+'对照"><span>修订</span></div><figcaption>'+title+'</figcaption>';
 f.querySelector('input').oninput=e=>f.querySelector('.slider').style.setProperty('--x',e.target.value+'%');
 document.getElementById('list').append(f)
}
</script></html>
