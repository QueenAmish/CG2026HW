"""Register the independent survey and the three construction plans before building the mesh."""
from position import *
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon,Rectangle
from shapely.geometry import Polygon as Pg
from urllib.parse import quote
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False})
def docs():
    zone=HERE.parents[2]
    june=zone/'九栋待验工作-20261203/私有取证-347348'
    nov=zone/'M3-R16北湖西岸岭南学院连续景观/园林/工作/FS-CAD-2021.pdf'
    src=load(june/'official-notice-asset-links.json')['road-377']['assets'][1][0]
    url='https://zwc.sysu.edu.cn/sites/default/files/2021-11/'+quote('南校园逸仙路、岭南路西段（含博物馆周边）道路维修工程第四施工段（逸仙路西侧）围蔽方案.pdf')+'#page=1'
    rec=[]
    def row(id,title,url,locator,state='documented',**kw):rec.append(dict(id=id,title=title,url=url,locator=locator,state=state,distribution='link_only',**kw))
    row('JUN','2021 逸仙路东侧围蔽方案',src,'2021-06-17 CAD，附图中轴东、347 与 336 之间。346 标号、B2、B3、南北各 B 及北外阶。红线遮年份。',archive_sha256=sha(june/'逸仙路东侧原图.pdf'),origin='https://zwc.sysu.edu.cn/article/377')
    row('NOV','道路维修工程第四施工段（逸仙路西侧）围蔽方案',url,'2021-11-12 CAD 第1页，以左上为原点图内 848–947 pt、864–924 pt。346、1948、后勤集团通讯服务中心和北阶。西 B2，东 B3，东段南北外接 B。',archive_sha256=sha(nov),limit='CAD 底图的年代和用途注记可能早于施工公告。1948 只按图注登记，并不证明各翼均建于当年。')
    row('CAMPUS','数学学院会议手册，2024 年 10 月制校图','https://math.sysu.edu.cn/sites/default/files/2024-12/China%20Southeastern%20AG%20Symposium_Conference%20Handbook.pdf#page=10','PDF第10页，印刷页9。校道东、347以南、旧二教北的红色教学科研办公小楼。339、340均在路东。')
    row('NORTH10','通讯楼 · Panoramio / Wikimedia Commons','https://commons.wikimedia.org/wiki/File:通讯楼_-_panoramio.jpg','EXIF 2010-12-01 15:19:48。画面右端转角上下两排窗、下窗铁花、砖砌过梁、连续浅灰勒脚；中部退进处写有通訊樓。左侧为折臂布篷、玻璃门、台阶与侧墙。','photo_estimated',archive_sha256=sha(HERE/'取证暂存/tel.jpg'),author='燕难飞',source_license='CC BY-SA 3.0',license_url='https://creativecommons.org/licenses/by-sa/3.0/',image_use='建筑判读及对应机位复拍。原图未嵌入纹理或发布包。',limit='原坐标北偏约 50 m，不能作单点定位。结合楼名、东西错进、北长阶、路与邻栋判定西北朝东。旧营业广告与电话缴费终端不推作现状。')
    row('TEL22','2022年4月30日停电通知','https://zwc.sysu.edu.cn/article/463','第二条楼栋清单，346栋电话所。339与340以及第二教学楼分列。')
    row('OCE','中山大学继续教育办公室部门概况','https://oce.sysu.edu.cn/basic/97','东北区 346 栋、首层，列出非学历教育项目及综合业务等职责。')
    row('OCE25','非学历教育项目变更流程说明','https://oce.sysu.edu.cn/article/2162','2025，纸件报送继续教育办公室，南校园 346 栋一楼。')
    row('HALL21','中国近现代史前沿问题漫谈','https://history.sysu.edu.cn/event/1218','2021，地点写 346 栋一楼讲学厅。','documented',limit='条目未给平面、朝向和面积。保留首层小型讲学功能作为推定，无法确认现状和历史地址是否仍完全相同。')
    row('AIR21','2021 南校园航片','https://www.bilibili.com/video/BV1Y3411i7wY/?t=322','05:20.5–05:26 对准中轴东侧，336 后、347 前能见浅色长坡、深色脊及靠东树冠间一组白色竖状构件。','photo_estimated',limit='右端、底层和附房被树冠遮住。白色件来源及归属未核。')
    row('AIR24','2024 图书馆东北斜俯','https://www.bilibili.com/video/BV12mydYWE2o/?t=259','04:18–04:19.8 右下，336 以北、347 以南的深青绿屋面和局部灰白竖件。','photo_estimated',limit='仅确认两坡关系和局部色调。植被遮挡严重。')
    row('G20','卫星影像','https://www.google.com/maps/@23.10122275,113.29385765,20z/data=!3m1!1e3','Z20，X=854279–854280，Y=455099–455100，近东西长脊，南坡受光，东端隐约有斜收。拍摄年不详。','photo_estimated')
    row('E19','Esri World Imagery','https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/19/227549/427140','Z19，X=427139–427140，Y=227549–227550。复查道路与树冠下长楼，不能数窗。','photo_estimated')
    row('R171','全校真实网格窗口','R17原位测录.json','当前上向地表三角面、周边原体量与 347、341 和已做 050 保存网格，限工程量读。','measured',sha256=SURFACE)
    row('DESIGN','本栋用途推定','建造前骨架.png','门窗、标高、坡度、楼梯、上层净高和各室陈设量均按本栋有限资料推定，1948、2010、2021 和 2025 的信息分层记录。','inferred')
    write('evidence.json',dict(**ID,part='346 栋通讯楼',year_label='1948 见 NOV',use_epoch='2025 继教办首层，历史讲学功能留作候选',display_revision=REV,records=rec,
        exclusions=['未据阁楼或 B 注新增地下层','未采用 339 或 340 的附小楼立面','未复建 2010 的旧电信营业广告、充值亭及归属不明的树冠上竖件。']))
def plan():
    f=plt.figure(figsize=(14.8,9.6),dpi=127,facecolor='#faf8f1')
    fg='#264442';orange='#9e543b';soft='#faf8f1'
    f.text(.046,.93,'346 通讯楼  /  北向入口与分段体量',weight='bold',color=fg,size=21)
    f.text(.047,.889,'2021 校务 CAD 的层数与外廓   ·   2010 北面实照校向   ·   首层按 2025 继续教育使用分区   ·   内部分隔为推定',color=fg,size=11)
    def block(name,box,poly):
        a=f.add_axes(box);a.set_aspect('equal');a.axis('off');a.set_xlim(-1.,35.6);a.set_ylim(-4.39,15.286)
        a.add_patch(Polygon(poly,closed=True,facecolor='#e9e8df',edgecolor=fg,lw=2))
        a.set_title(name,loc='left',color=fg,fontsize=12,weight='bold')
        return a
    def fill(a,x,y,w,h,label,c='#c5d8ce',size=9):
        a.add_patch(Rectangle((x,y),w,h,facecolor=c,edgecolor=fg,lw=.86))
        a.text(x+w/2,y+h/2,label,ha='center',va='center',color=fg,size=size)
    a=block('01   首层    +0.00 m',(.04,.472,.45,.354),MAIN)
    fill(a,0,0,7.52,6.7,'综合业务')
    fill(a,7.52,0,5.6,3.91,'进修访学');fill(a,13.12,0,5.73,3.91,'办事审核')
    fill(a,18.85,-3.18,6.65,3.18,'档案与用印')
    fill(a,25.5,-3.18,5.25,3.18,'盥洗')
    fill(a,18.85,6.70,11.9,7.,'一楼讲学厅\n42 席推定','#e3ccaf')
    fill(a,7.68,8.25,10.97,2.7,'北长阶  /  三步估计','#e3ccaf')
    fill(a,26.9,.3,3.55,4.37,'楼梯','#a3beb9')
    a.text(13.12,5.9,'入口接待',ha='center',color=fg,size=9)
    a.text(22.8,2.2,'访客等候',ha='center',color=fg,size=9)
    a.annotate('北侧门',xy=(13.12,7.88),xytext=(13.12,13.53),ha='center',color=orange,arrowprops=dict(arrowstyle='->',color=orange))
    a=block('02   二层    +3.62 m',(.50,.472,.45,.354),[(0,0),(30.75,0),(30.75,6.7),(18.85,6.7),(18.85,8.25),(7.52,8.25),(7.52,6.7),(0,6.7)])
    fill(a,0,0,7.52,6.7,'工作会议')
    fill(a,7.52,0,6.84,4.05,'项目教研');fill(a,14.36,0,4.49,4.05,'负责人')
    fill(a,18.85,0,8.05,4.05,'资料查阅')
    fill(a,26.9,.30,3.55,4.37,'双跑','#a3beb9')
    a.text(13,6.1,'开放交流廊',size=9,color=fg,ha='center')
    a.text(21.3,10.92,'老楼双开间    /    北墙后退约 1.55 m',size=10,color=orange,ha='center')
    a=block('03   三层    +6.94 m    /    东段',(.04,.083,.45,.33),[(18.85,0),(30.75,0),(30.75,6.7),(18.85,6.7)])
    fill(a,18.85,0,4.55,4.2,'档案','#e3ccaf');fill(a,23.4,0,3.5,4.2,'设备')
    fill(a,26.9,.30,3.55,4.37,'上口','#a3beb9')
    a.text(0,6.83,'西段 2 层\n上覆东西向瓦坡\n翼端细部待核',size=11,color=fg,va='top',linespacing=1.8)
    a.text(0,10.45,'一层两座附房均置于东段，屋面略低。',color=fg,size=10)
    a=block('04   CAD 与冻结轮廓    /    局部构造米制',(.50,.083,.45,.33),MAIN)
    old=np.array([inv(*v,0)[:2]for v in P+[P[0]]]);a.plot(*old.T,'--',color=orange,lw=2)
    a.text(7.52,3.13,'B2',size=13,color=fg)
    a.text(24,3.13,'B3',size=13,color=fg)
    a.text(24,10.67,'B',size=13,color=fg)
    a.text(24,-2.2,'B',size=13,color=fg)
    a.text(2.,12.05,'虚线为冻结矩形',color=orange,size=10)
    a.annotate('N',xy=(34.02,13.66),xytext=(34.74,10.22),arrowprops=dict(arrowstyle='->',color=fg),color=fg)
    f.text(.046,.047,'校务底图仅可判层数、邻接、部分短阶与年代注记。独立显示修正保留原位置与 ID，图内家具数量、房间名称、开门位置及通行范围待核。',size=10,color=fg)
    f.savefig(HERE/'建造前骨架.png')
if __name__=='__main__':docs();plan()

