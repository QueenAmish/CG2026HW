from context196 import *
from views196 import spots
from pathlib import Path
from pyproj import Transformer,Geod
from urllib.parse import unquote,quote
from shutil import copyfile
import os,math,json,csv
planURL='https://www.haizhu.gov.cn/gzhzgh/attachment/7/7431/7431216/9000395.pdf#page=71'
def refs():
    T=Transformer.from_crs(4326,32649,always_xy=True);geod=Geod(ellps='WGS84');res={}
    names={'社会学与社会工作系':'501N','陈耀真故居_01':'304NW','陈耀真故居_02':'304N','博雅学院':'305NW','逸仙路_02':'axisN','门诊部_01':'277NW','门诊部_02':'279SW'}
    source=read(private196/'licensed.json')
    folder=root196/'实景';folder.mkdir(exist_ok=True)
    for name,code in names.items():
        r=source[name];lat,lon=map(float,r['metadata'][0].split('OpenStreetMap ')[-1].split(';'));az=float(r['metadata'][-1].split('image')[-1])
        point=np.array(T.transform(lon,lat));x,y=point-[734809.8384190148,2556389.1946327644]
        ex=geod.fwd(lon,lat,az,100.)
        dx,dy=np.array(T.transform(*ex[:2]))-point
        pdf=private196/(name+'.jpg');assert sha(pdf)==r['sha256']
        f=folder/(code+'.jpg');copyfile(pdf,f)
        res[code]=dict(name=r['title'].replace('_',' ')[:-4],file='实景/'+f.name,source=r['url'],author=r['author'],license='CC BY-SA 4.0',rights='https://creativecommons.org/licenses/by-sa/4.0/',sha256=r['sha256'],kind='同址实拍',date='2026-05-12',xy=[round(x,3),round(y,3)],az=az,grid=math.degrees(math.atan2(dx,dy))%360,meta=r['metadata'])
    p=batch.parent/'批次01/000091_黑石屋/开放许可原图';r=read(p/'作者与许可.json')
    f=folder/'306W.jpg';copyfile(p/r['filename'],f);assert sha(f)==r['sha256']
    res['306W']=dict(name=r['title'],author=r['author'],source=r['source'],file='实景/306W.jpg',sha256=r['sha256'],license=r['license'],rights=r['license_url'],kind='历史实拍',date=r['date'])
    import fitz
    pdf=next(Path(z[0])for z in read(cache/'space.json')if z[0].endswith('海珠保护图则.pdf'))
    doc=fitz.open(str(pdf));page=doc[70]
    for k,title,j in [('277N','北立面',1),('277W','西立面',2),('277S','南立面',3),('277E','东立面',4),('277G','阳台装饰',8),('277H','阳台栏杆',6),('277M','建筑保护范围',0)]:
        q=private196/(k+'.png')
        if j==0:rect=fitz.Rect(22,50,557,427)
        else:rect=fitz.Rect(page.get_image_info()[j]['bbox'])
        page.get_pixmap(matrix=fitz.Matrix(670/rect.width,670/rect.width),clip=rect).save(q)
        res[k]=dict(name='海珠区风貌图则 HZ_01_0069 · '+title,file=Path(os.path.relpath(q,root196)).as_posix(),source=planURL,author='海珠区传统风貌建筑保护利用图则',kind='保护图则',date='拍摄日期未注明',private=True,sha256=sha(q))
    journal('方位与原照',res)
    return res
def dxdy(v,photo):
    a=np.asarray(v['eye'][:2]);b=np.asarray(v['aim'][:2]);s=(b-a);d=math.degrees(math.atan2(*s))%360
    if not photo or 'xy'not in photo:return dict(heading=round(d,1))
    return dict(heading=round(d,1),approx_delta=round(float(np.linalg.norm(a-photo['xy'])),2),heading_offset=round((d-photo['grid']+180)%360-180,1))
def table(ref):
    examples={
     '50a':('501N','正面入口、上两层上下分窗和山花对位。铁花门保留通行开度，门前停放物未复制。','北门正向'),
     '50b':('501N','沿楼看砖柱、腰线、窗墙和老虎窗。照片只显示中段及部分端跨，端部延续为推定。','换向核查'),
     '50c':(None,'走廊内侧查看窗下小格、室内开门和原有交通线。暂无对应走廊同址照片。','网格核查'),
     '30a':('304N','门额改用实物名称。券门向北，左侧矮栏和右侧两列蓝釉花砖可辨。模型采用开门状态。','北向门额'),
     '30b':('304NW','北墙三类高窗和转角管线依右侧西墙对位。实际前庭与校道宽度尚待测。','西北转角'),
     '35a':('305NW','沿西北方向对照白柱、门间凸出、西翼百叶和檐口高差。树冠和台阶进深按尺度推定。','西北侧'),
     '35d':('305NW','靠近白柱和入口阳台检查梁头、铁栏与西侧退台，棕榈位置为推定。','同侧近看'),
     '35b':('305NW','用相反侧观察组合屋脊、侧山花和返廊。实拍为西北面，并非东面开间依据。','换向核查'),
     '35c':(None,'南面沿用文献部资料中的底层券廊和二层白柱。点击资料链接可查看校方图 1、图 2。','校方资料'),
     '36a':('306W','以西门拱窗和两侧斜干为参照。补南侧院灯、根颈弧边和门楣色玻璃。旧照与近期树干刷白状态不同。','西面门厅'),
     '27a':('277NW','由入口西北侧看西翼竖窗、浅凸砖墙和上下排列的外机。树冠和施工时期的临时帐篷没有照搬。','西北侧'),
     '27b':('277W','从西端看小阳台、砖花格及西墙窗洞，部分实景被老树遮挡。','西立面'),
     '27c':('277S','查看南长翼尽端浅色门、外机和管线。现场用途与门后高差未核，作为关闭的服务门展示。','南立面'),
     '27d':('277E','由南向北检查东翼阳台、挑板和雨水管。近地立面及栏板尺寸有推定。','东立面'),
     '27e':('277G','从树隙观察新旧立面交接。此处树枝遮住部分细节，另设 27f。','林下视线'),
     '27f':('277G','近看两枚一组的菱形透花、孔壁深度与绿色釉面。原图只作为细部构造依据。','局部细节'),
     '27g':('277M','低空核对长翼、北折端和分段屋面。图则为平面控制，未标定航摄相机，切片边缘仍可见。','低空与平面'),
     '79a':('279SW','照片左侧是护养院西墙，合并场景以拱窗、窗下竖砖和灰台基核对。背景楼群不作本栋证据。','西向短面'),
     '79b':('279SW','检查台基、窗前标高、两扇窄窗及弧形砖券。西侧半地下层平面和使用分区是推定。','近景核查'),
     '79c':('279SW','对照低端与折接处栏杆和铺面。照片未给出坡度和上端去向，转角与收口为展示推定。','坡脚方位'),
     '13e':('axisN','按右侧分枝和开敞草坪定位。保留原轴线和路宽，树种、枝径和具体偏冠方向仅作画面估计。','轴路北望')}
    rows=[]
    for k,v in spots().items():
        code,note,state=examples[k];p=ref.get(code);dest=dxdy(v,p)
        rows.append(dict(v,ref=code,fact=note,state=state,**dest))
    journal('机位与原照对应',rows)
    with (root196/'方位机位.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(['机位','建筑与视角','模型东X','模型北Y','相机Z','模型方位角','模型焦距mm','记录类别','参考图','图片方位角','EXIF换算平面差m','模型与照片方位角差','证据界限','出处'])
        for r in rows:
            p=ref.get(r['ref'],{});w.writerow([r['id'],r['name'],*[round(x,3)for x in r['eye']],r['heading'],r['mm'],r['state'],p.get('name',''),round(p['az'],2) if 'az'in p else '',r.get('approx_delta',''),r.get('heading_offset',''),r['fact'],p.get('source','')])
    return rows
if __name__=='__main__':
 refs0=refs();print(len(refs0),len(table(refs0)))
