"""Build local-only contact prints from existing, unaltered reference and actual render files.
The public document uses original links and the rendering only; the private prints are not part of the release ZIP."""
from project162 import *
from PIL import Image,ImageDraw,ImageFont
from gallery162 import plates
from urllib.parse import unquote
import html
LOC=ROOT/'实景对读_本机'
def comparisons():
    A=R16/'材质/工作';B=R10/'园林/取证暂存';C=R151/'工作/影像'
    photo=read(ROOT/'建筑年代/影像判读.json')
    def link(k,j):return photo[k]['references'][j][3]
    return [
      ("F01","从北湖南端望向校门","校方照片拟合视轴",C/"管院校园风光_北门与北湖.jpg",
       "中山大学管理学院 · 校园风光，原片日期未标","https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg",
       "以学人馆外墙、两岸棕榈列和远处牌坊确定视向。树冠间隙仍有差异，石坊后的高度仅作远景。"),
      ("J01","伍沾德堂东面","15 点相机拟合",A/"011_学院东面.png",
       "岭南学院 · 2025 刊载，拍摄日期待核",link('000011',1),
       "按题额四角、柱顶、门洞与上部徽记做近似投影。660 像素宽视图的均方根残差约 15.4 像素。拱顶高光与树冠遮挡仍不同。"),
      ("65","松园湖东岸望善思堂","同一湖岸视轴",B/"lake_a.jpg",
       "中山大学管理学院 · 校园风光，原片日期未标","https://bus.sysu.edu.cn/sites/default/files/2020-09/SYSBS%281%29.jpg",
       "对照靠水的弧翼、下方架空体与石台。水色与倒影按显示水体和天空计算，拍摄时的真实水位未知。"),
      ("06","同舟轩西廊","近正面",B/"heritage-west.png",
       "海珠区保护图则 · 西立面，资料页 74",link('000274',0),
       "从西门、百叶和廊栏辨认。两棵近树与屋檐的遮挡没有实测，原图和模型拍摄时间不同。"),
      ("B04","岭南堂北门","近正面",A/"038_北门2024.jpg",
       "广州日报 · 2024 年同址北入口",link('000038',0),
       "核对双狮位置、层叠弧阶、石门框和通高幕墙。镜面反射受对向建筑与树冠制约，实拍玻璃更明亮。"),
      ("B02","伍舜德图书馆东侧","同一入口",A/"010_学院东面.png",
       "岭南学院 · 2025 年刊载",link('000010',0),
       "从浅面砖、长拱窗和阔阶确定身份。复核树木尺度和入口退入的阴影，仍保留仰角和焦距差异。"),
      ("B05","超泉喷口与水幕","同物异向",R16/'园林/工作/LN-fountain.png',
       "岭南学院 · 超泉，2025 年刊载","https://lingnan.sysu.edu.cn/node/3224",
       "看中心水柱、内外喷圈和两边棕榈。照片为竖幅局部，模型展示喷圈与岭南堂的位置关系。喷高和时序为展示推定。"),
      ("I11","伍沾德堂会议空间","同室构件",A/"011_214室木饰与U形桌.jpg",
       "伍沾德堂 214 · 2024 年活动照片",link("000011",2),
       "核对桌面、内缘、座席和墙面。活动特有的人物、文字和临时用品不作为长期布置。"),
      ("I37","丰盛堂 A101 讲学厅","同室反向",A/"037_A101座区.jpg",
       "电子与信息工程学院 · 2020 年活动照片",link("000037",1),
       "摄影从前部看向听众席，模型从后部看向台口。校对木扶手、蓝软包和前后场灯光，灯槽亮度与现场照片仍有差距。")]
def font(size,bold=False):
    opts=(['msyhbd.ttc','simhei.ttf'] if bold else ['msyh.ttc','simhei.ttf'])
    p=next((Path('C:/Windows/Fonts')/n for n in opts if (Path('C:/Windows/Fonts')/n).exists()),Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'))
    return ImageFont.truetype(str(p),size)
def print_pair(num,t,model):
    code,title,align,source,by,link,note=t
    canvas=Image.new("RGB",(2280,1050),"#f6f4ef");pen=ImageDraw.Draw(canvas)
    line="#bccbc2";ink="#103e34";muted="#426359";h="#99482c"
    pen.text((50,30),title,ink,font(46,True))
    pen.text((2230,46),f"{code}　/　{align}　·　{num:02d}","#955237",font(26,True),anchor="ra")
    pen.line((50,114,2230,114),line,2)
    pen.text((50,140),"实景　"+by,muted,font(24))
    pen.text((1156,140),"保存网格　·　R16.2  /  Cycles　"+model['mode'],muted,font(24))
    for x,path in [(50,source),(1156,ROOT/unquote(model['src']))]:
        frame=(1074,674)
        pen.rectangle((x,194,x+1074,868),fill="#e8eae3")
        with Image.open(path) as a:
            img=a.convert("RGB");img.thumbnail(frame,Image.Resampling.LANCZOS)
            canvas.paste(img,(x+(frame[0]-img.width)//2,194+(frame[1]-img.height)//2))
    pen.text((50,890),note,ink,font(24))
    pen.line((50,960,2230,960),line,2)
    pen.text((50,982),"中山大学广州校区南校园　/　同址空间研究　·　仅限本机复核，实景权利归原作者。",muted,font(20))
    pen.text((2230,982),"完整出处、校准依据及指纹见实景索引。",muted,font(20),anchor="ra")
    file=LOC/f"{num:02d}_{code}_{title}.jpg";canvas.save(file,quality=96,subsampling=0)
    return file
def index(doc,local):
    htmlbody=['<!doctype html><html lang="zh-CN"><meta charset=utf-8><meta name="viewport" content="width=device-width,initial-scale=1"><title>实景对读 · 南校园</title><style>body{background:#f5f3ed;color:#183c34;max-width:1380px;font:16px/1.8 "Microsoft YaHei",sans-serif;margin:0 auto;padding:38px 5vw}h1,h2{font-family:SimSun,serif}h1{font-size:clamp(36px,5vw,68px);margin:8px 0}article{padding:22px 0 44px;border-top:1px solid #b5c2b9}img{width:100%;height:auto;max-height:82vh;object-fit:contain}p{margin:12px 0 22px}a{color:#93472f;text-underline-offset:4px}header{padding-bottom:18px}span{font-size:.8em;color:#ad4e2b}small{overflow-wrap:anywhere}</style><header>']
    htmlbody.append('<a href="'+('../' if local else '')+'校园影像册.html">← 返回影像册</a><h1>在同一处，辨认细节</h1>')
    htmlbody.append('<p>每个机位说明了能比较的内容。北湖沿用校方照片拟合相机，在千像素宽的原图上复投六处水线，均方根残差 1.54 像素。伍沾德堂另用十五个点拟合。其余参考按场地、视向或实物对应，不能作工程测绘。'+('实景照片只用于本机研究。' if local else '此页提供原始资料链接。照片保留在取证工作站，公开版不再分发原片。')+'</p></header>')
    for row in doc:
        k=row['code'];v=row['image'];note=html.escape(row['note'])
        img=row["board"] if local else v['src']
        htmlbody.append(f'<article><span>{k}　 /　 {row["match"]}</span><h2>{row["title"]}</h2><p><a href="{html.escape(row["source"],quote=True)}" target="_blank" rel="noreferrer">{html.escape(row["attribution"])} ↗</a></p><a href="{img}"><img loading="lazy" src="{img}" alt="{row["title"]}"></a><p>{note}</p><small>原图 SHA-256　{row["sha256"]}</small></article>')
    htmlbody.append('</html>')
    dest=(LOC if local else ROOT)/"实景索引.html"
    dest.write_text('\n'.join(htmlbody),'utf8')
def run():
    images,_=plates();doc=[];LOC.mkdir(exist_ok=True)
    for i,t in enumerate(comparisons(),1):
        k,title,match,source,by,link,note=t
        v=next((r for r in images if r["id"]==k and r["mode"]=="大幅"),next((r for r in images if r["id"]==k),None))
        if not v:continue
        if not source.exists():raise FileNotFoundError(source)
        board=print_pair(i,t,v)
        doc.append(dict(code=k,title=title,match=match,attribution=by,source=link,sha256=digest(source),
                  note=note,image=v,board=board.name))
    write(CHECK/"实景同址对读.json",doc);index(doc,True);index(doc,False)
    print(len(doc),'photos paired')
if __name__=='__main__':run()
