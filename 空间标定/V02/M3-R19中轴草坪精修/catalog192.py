from base19 import *
from urllib.parse import quote
from html import escape
from PIL import Image
import csv,shutil
root=D/'私有取证/补图192'
new=D/'中轴草坪R19.2'
g=QA/'R192';A=D/'中轴草坪R19.1';T=new/'核对'
p=read(root/'sources.json')
# Group, local id, recorded viewpoint, observation, paired inspection image, dating, confidence.
rows=[
('东侧校道','lane192_1','沿东道向南','同画面可见怀士堂、硬地、浅石边、深铺带和左侧有板根的大树。','eSouth','未注明','同址'),
('东侧校道','lane192_10','反向北望铜像和惺亭','老树低处分叉，枝条伸向草地。把近平行的枝条分成错开高度的侧臂。','eNorth','未注明','同址'),
('东侧校道','lane192_2','从草坪边看树下','可见灰白下干、条状根脊及多层横枝。画面未给出可精确配准的树号。','eCrown','未注明','形态'),
('东侧校道','lane192_3','纵向林荫路','只作近景木质纹理、树干附生和垂根参考，不据此定位单株。','stoneCorner','未注明','形态'),
('东侧校道','lane192_4','向树冠斜上方','分叉、附生叶和林下光斑，未按本图布置路灯。','eCrown','未注明','形态'),
('东侧校道','lane192_9','林道交叉口','冠下纵深与道路交叉，位置未精确定位。','eCrown','未注明','形态'),
('怀士堂','track192_8','从大草坪东缘斜看北门','低路缘和偏冠横枝入画，草边贴合弧形前坪。','eSouth','2023 年发布页','同址'),
('怀士堂','hall192_0','草坪中段向南','塔楼两侧树高、层次和中部视线，未以色温推算材质。','facade','未注明','同址'),
('怀士堂','lane192_6','草坪向西南斜望','开敞草坪与西侧树行的边界，保留空旷区域。','facade','2022 年发布页','同址'),
('怀士堂','martin192_8','由北正对双塔','大冠乔木偏向广场，低层绿篱压在两侧。','facade','未注明','同址'),
('怀士堂','martin192_2','远看怀士堂','旧照片中草地临时隔挡不作为常设设施。','facade','图像元数据为 2018 年','旧状'),
('怀士堂','hall192_1','从南向北看后立面','核对后侧棕榈、校训和开花乔木的方向，后立面部分超出选区。','','2025 年发布页','方位'),
('怀士堂','school192_9','校训一侧斜视','区别南面的高干棕榈与北侧广场绿化。','','图像元数据为 2020 年','方位'),
('铜像','imgSet_0','北侧石径正对铜像','两翼行树和前侧圆剪树，照片标签易混，按台座、双旗杆及后方双塔确认。','photo','图像元数据为 2020 年','同址'),
('铜像','north192_1','北侧近地平视','石径缝、坡面与两旁草地的高度关系。未据此抬高通道。','photo','未注明','同址'),
('铜像','imgSet_7','沿台阶侧向平视','阶宽与栏板、四株剪形树相对位置。','statSide','图像元数据为 2013 年','旧状'),
('铜像','imgSet_10','石台背侧斜望','侧梯、圆剪灌木与背景红楼遮挡。','statSide','图像元数据为 2013 年','旧状'),
('铜像','imgSet_8','从铜像南侧向北','背面、双旗杆与惺亭同框。以树间留空观察前后关系。','statBack','2023 年发布页','同址'),
('铜像','north192_6','历史绿篱前望铜像','记录当年高篱形态。现状判断优先用近期照片和两向航拍。','walk','图像元数据为 2010 年','旧状'),
('惺亭与花坛','along192_3','正俯，两栋红楼夹景','按可见红楼先定朝向。花坛、折角绕行、第二道横路、亭子两侧出入口共同定位。','overhead','2023 年发布页','航拍'),
('惺亭与花坛','along192_2','自北向南远望怀士堂','另一方向核对铜像、横路、花坛、惺亭先后顺序。','round','2024 年发布页','航拍'),
('惺亭与花坛','pav192_11','亭侧平视','连续修剪绿篱与台阶的高度关系，侧边石栏保持连贯。','xingSide','图像元数据为 2018 年','同址'),
('惺亭与花坛','pav192_0','阶梯方向正望','两段绿篱在台阶前断开，不能据此给侧道凿新门。','xingSide','未注明','同址'),
('西侧院落','west192_3','史达理堂屋顶斜视','屋面和林冠遮挡，不用于确定树干位置。','westLawn','2022 年来源目录','航拍'),
('西侧院落','history192_1','十友堂侧前方','早期高棕榈与绿篱对读，现状以 2026 北面实拍为准。','westHall','旧貌，时间待核','旧状'),
('东侧红楼','martin192_5','格兰堂街角','前景大树水平伸展，院内通行和远景层次参考。与马丁堂分开。','','2024 年发布页','同址')]
def records():
 items=[]
 for sector,n,view,detail,k,date,status in rows:
    q=p[n];src=root/(n+'.jpg')
    items.append([sector,n,view,detail,k,date,status,src,q['page']])
 def add(zone,n,view,note,k,date,status,src,url):items.append([zone,n,view,note,k,date,status,src,url])
 area=D.parent/'全校高精度白模'
 a5=next((area/'批次28').glob('000005_*'))/'私有取证'
 for code,angle,note,k in [('m208','自南向北沿轴线俯视','铜像背后可见矩形绿篱、内层植丛和惺亭。','round'),('m209','史达理堂北门正对外侧石径','窄径有两列石板，干草和落叶属拍摄时段。','westLawn'),('m202','史达理堂北面斜视','门前树干和草地开口。未照搬旧设备。','westLawn')]:
    add('西侧院落'if code!='m208'else'惺亭与花坛',code,angle,note,k,'修缮前参考','同址' if code!='m208'else'航拍',a5/(code+'.jpg'),'https://www.beyondvision.cn/show/195.html')
 a14=next((area/'批次28').glob('000014_*'))
 add('西侧院落','537-N','十友堂北面正视','近期底图。花墙后留小乔木，入口开口和苏铁位置沿用原版。','westHall','2026-05-12','同址',a14/'私有取证/cc26.jpg',next(v['url']for v in read(a14/'evidence.json')['records']if v['id']=='NORTH'))
 base=area/'批次01/000004_马丁堂'
 for code,src,k,note in [('MT-W1','MT-W1_southwest_2026.jpg','redCorner','以西南角的横枝和草缘为参照，路旁自行车尚未逐件复建。'),('MT-N1','MT-N1_north_2016_review.jpg','redCorner','北门旧状，枝条从上方探入。方向与模型西南取景不同。')]:
    add('东侧红楼',code,'马丁堂西南角'if code=='MT-W1'else'马丁堂北面',note,k,'2026'if code=='MT-W1'else'2016','同址'if code=='MT-W1'else'旧状',base/'开放原图'/src,next(v['url']for v in read(base/'evidence.json')['records']if v['id']==code))
 for sector,n,view,detail,f,k in [
 ('铜像','front','北侧正面','确定四角圆剪树与双旗杆。','front','photo'),
 ('铜像','angle','北面近看','原有雕像及石台比例复核。','angle','photo'),
 ('惺亭与花坛','pavilion','面向惺亭匾额','栏杆、台阶、悬钟与檐口，照片方位暂按南面。','pavilion','xingSide')]:
    add(sector,n,view,detail,k,'2026-05-12'if n!='pavilion'else'未注明','同址',D.parent/'M3-R18.6中央草坪与纪念建筑/资料核对'/(f+'.jpg'),next(q['url']for q in read(R/'复核/中轴步行/原图来源.json')if q['code']==f))
 for n,label in [('03','正面平视'),('11','偏高斜俯')]:
    add('怀士堂','NF'+n,label,'北门两侧树形和低篱。校庆摆件不按常设处理。','facade','2024 年发布页','同址',D.parent/'M3-R18.5东区院落与中轴草坪/工作'/('nfd-'+n+'.jpg'),'https://static.nfnews.com/content/202411/11/c10241960.html')
 result=[]
 for sector,n,view,note,k,date,status,src,page in items:
    assert src.is_file(),src
    with Image.open(src)as img:wh=list(img.size)
    result.append(dict(zone=sector,code=n,angle=view,judgment=note,frame=k,date=date,scope=status,source=page,sha256=sha(src),size=wh,local=src))
 return result
def export():
 rs=records()
 q=read(A/'evidence.json')
 q['references192']=[{k:v for k,v in row.items()if k!='local'}for row in rs]
 q['R192_scope']='R19.1 derivative, EPSG:32649 / V01. Local camera comparisons without optical registration. Infer hidden details.'
 q['forecourt']=read(g/'花坛定位.json')
 q['lane']=read(g/'东侧铺带.json')
 q['western_path']=read(g/'史达理堂石径.json')
 dump(new/'evidence.json',q)
 with (new/'照片索引.csv').open('w',encoding='utf-8-sig',newline='')as out:
    w=csv.writer(out);w.writerow(['片区','编号','时段','朝向','用途','比对结论','模型视点','原出处','原图 SHA-256'])
    for x in rs:w.writerow([x[k]for k in ['zone','code','date','angle','scope','judgment','frame','source','sha256']])
 print('index',len(rs),len(set(r['sha256']for r in rs)),collections.Counter(x['zone'] for x in rs))
 return rs
if __name__=='__main__':export()
