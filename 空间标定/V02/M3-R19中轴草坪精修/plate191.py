from base19 import *
from html import escape
from urllib.parse import quote
import shutil
B=D/'中轴草坪R19.1'
V=D.parent
M=V/'全校高精度白模/批次01/000004_马丁堂'
H=V/'全校高精度白模/批次01/000129_怀士堂'
W=V/'M3-R18.6中央草坪与纪念建筑/资料核对'
nf=V/'M3-R18.5东区院落与中轴草坪/工作'
def lookup(p,tag):return next(v['url']for v in read(p/'evidence.json')['records']if v['id']==tag)
photos=read(R/'复核/中轴步行/原图来源.json')
def photo(i):return next(q['url']for q in photos if q['code']==i)
pairs=[
('W26 · 从北侧石径看向铜像','双旗杆与前排四株圆剪树','石阶两侧的树冠下缘较低。透过草坪中段能看到伸向轴线的粗枝。比较石台两端和远处冠带的比例。',W/'front.jpg',photo('front'),'photo'),
('XT · 惺亭石栏与悬钟','檐角附近的开口与横展树冠','参考图竖幅、仰角较高，只用于对照树冠与亭檐的相对高度。保留柱间透光，北面远景仍会露出裁界。',W/'pavilion.jpg',photo('pavilion'),'viewbell'),
('NF03 · 怀士堂北门正面','广场西肩低分叉与东肩高干','左边是较疏的高干，右边的亮冠乔木向内侧伸。纪念活动临时装饰不作常设景物。',nf/'nfd-03.jpg',lookup(H,'HS-05'),'facade'),
('NF11 · 怀士堂西侧低冠','树脚与压低的灌丛','照片略高于人眼，模型从草坪侧斜望西肩。对照冠下空间和低篱范围，机位不重合。',nf/'nfd-11.jpg',lookup(H,'HS-05'),'lowfork'),
('MT-W1 · 马丁堂西南侧','老枝跨向步行视线','原图面向马丁堂楼角，模型朝北沿东侧校道。只比较横枝的高度、冠下通透性和近路遮荫。',M/'开放原图/MT-W1_southwest_2026.jpg',lookup(M,'MT-W1'),'eastwalk')]
def record():
 B.mkdir(exist_ok=True)
 q=read('evidence.json')
 q['evidence']+= [dict(id=label.split(' · ')[0],title=label,url=url,sha256=sha(src),view=n,notes=comment)for label,name,comment,src,url,n in pairs]
 chm=V/'M3-R17全校白模区环境提升/园林/布局草案/layout_fields.npz'
 q['evidence'].append(dict(id='CHM',sha256=sha(chm),source='layout_fields.npz / chm_height_m',usage='0.85 米栅格，参考各树位附近 13 × 13 像元高度分布。不能从冠高推断一级分叉。'))
 q['evidence'].append(dict(id='A19-C',source='Esri World Imagery, z19 x427138..427139, y227551..227554',files={p.name:sha(p)for p in (nf/'现场核查').glob('t42713[89]_22755[1-4].jpg')},usage='仅核对群冠范围，不指定分叉或树种。'))
 q['r191']='R19.1 / 30 tree crowns and understory / 21 existing anchors, 9 inferred'
 dump(B/'evidence.json',q)
 (B/'资料与建模依据.md').write_text((D/'资料与建模依据.md').read_text('utf8')+"""
## R19.1 平视校正

采用 W26、XT、NF03、NF11 和 MT-W1 的地面及略高位照片判读，另看 W26 斜面、马丁堂北面、怀士堂南面和 2012 年旧状。不同方向、年份与拍摄高度分列在 evidence.json。依据 W26 保持修剪灌木在四角，降低下缘并补枝梢。NF03 和 NF11 用于怀士堂两肩的冠型、色差与低篱。马丁堂西南面的横枝只用于该侧林带的树形参考。采用不同朝向的照片时不据此推断精确树位。

13 × 13 像元冠高样本作为量级约束。保留 21 个原有根位，依据冠带缺口、铺装、邻株与通路推定 9 处补植，现场缺乏精确胸径、枝条拓扑和高度测绘。分叉、偏冠与叶色为视觉拟合。树位和根部测点见 191实景树位.json。另有后期修订的 4 个剪形灌木，复核时单独检查根部和修剪范围。新增乔木的木质网格与邻楼检查不包括叶梢或灌丛。入口、场地和石材调整继承自 R19。 
""",'utf8')
 for n in ['漫游路线.csv','中央草坪巡览.py']:shutil.copyfile(OUT/n,B/n)
 (B/'去中轴漫游.cmd').write_text((OUT/'去中轴漫游.cmd').read_text('utf8').replace(final.name,'南校园_中央草坪R19.1.blend'),'utf8')
 shutil.copyfile(D/'交付说明模板.md',B/'打开说明.md')
def paired():
 p=D/'私有取证/平视实景对照.html'
 def rel(src):return quote(Path(os.path.relpath(src,p.parent)).as_posix())
 page='''<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中央草坪 · 平视对读</title>
<style>body{font:16px/1.6 "Microsoft YaHei",sans-serif;background:#f6f4ed;color:#1c3b31;margin:0 auto;width:94%;max-width:1660px}h1{margin:34px 0 0}section{margin-block:22px 42px;border-top:1px solid #b7c0b5}div{display:grid;grid-template-columns:1fr 1fr;gap:14px}img{width:100%;height:auto;aspect-ratio:1.56;background:#e8e9e2;object-fit:contain;display:block}a{color:#216854}figure{margin:0}small{color:#50675c}@media(max-width:690px){div{grid-template-columns:1fr}}</style><h1>中轴草坪 · 地面照片与模型</h1><small>本机审阅，原图仅作取证。照片和模型没有标定为同一相机，点击图片可查看原尺寸。</small>'''
 for label,name,notes,src,url,n in pairs:
    img=QA/'v191b_color'/(n+'.png')
    assert all(p0.exists()for p0 in (img,src)),n
    page+=f'<section><h2>{name}</h2><div><figure><a href="{rel(src)}"><img src="{rel(src)}" alt="{label}"></a><a href="{escape(url)}">{label}</a></figure><figure><a href="{rel(img)}"><img src="{rel(img)}" alt="{name}"></a>R19.1　保存版取景</figure></div><p>{notes}</p></section>'
 p.parent.mkdir(exist_ok=True)
 p.write_text(page+'</html>','utf8')
if __name__=='__main__':record();paired()
