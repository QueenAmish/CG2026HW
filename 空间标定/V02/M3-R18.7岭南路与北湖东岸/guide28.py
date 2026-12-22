from sites28 import *
import html,shutil,csv
from shapely.geometry import shape
from collections import Counter
recent=PR/'巡检';before=PR/'原位';after=PR/'修后';court0=PR/'球场原位';court1=PR/'球场修后';early=VIZ/'首轮'
def a(folder,base):return folder/(base+'.png')
def take(tag):return a(VIZ,tag+'_总图')
def polished(tag):return a(recent,tag+'_总图')
def pre(tag):return a(early,tag+'_总图')
def first(tag):return a(before,tag+'_总图')
def improved(tag):return a(after,tag+'_总图')
def sports(tag):return a(court1,tag+'_总图')
def lake(tag):return a(PICS,tag+'_第二轮')
def trail(tag):return a(VIEW/'路线抽查',tag+'_步行_R187')
def index_map():
 import shapely as sh
 data=read(V/'M2-全校园体量/校内空间数据.json')
 def rings(g):
    for p in sh.get_parts(g):
        if p.geom_type not in ['Polygon']:continue
        yield p.exterior
        yield from p.interiors
 def coord(q):return ' '.join('%g,%g'%(round(x,1),round(-y,1))for x,y in q)
 def body(g,fill):
    path=''.join('M'+coord(r.coords)+'Z' for r in rings(g.simplify(.58)))
    return '<path fill="'+fill+'" fill-rule="evenodd" d="'+path+'"/>'
 out=[body(shape(data['terrain_clip_local_xy']),'#e2e8d8')]
 for r in data['water']:out.append(body(shape(r['geometry_local']),'#8ab9bc'))
 for r in data['open_areas']:
    if r.get('kind')in('pitch','track','stadium'):out.append(body(shape(r['geometry_local']),'#bbb894' if r['kind']=='pitch'else'#d8ac8d'))
 for item in read(WD24/'routes.json.gz'):
    q=np.array(item['x']);d=sh.get_coordinates(sh.LineString(q).simplify(.55));out.append('<path d="M'+coord(d)+'" fill="none" stroke="#fffdf8" stroke-linecap="round" stroke-width="%g"/>'%max(3.1,item['w']))
 fresh={'000005','000014','000286','000103','000133','000275'}
 known={r['code']:r['tier']for r in prior}
 for k,row in bodies.items():
    if known.get(k)=='D':continue
    color='#9e543b' if k in fresh else '#657e72' if k not in known else '#b7c3af'
    out.append(body(shape(row['shape']),color))
 road=read(WD24/'finaltour.json')
 for i,r in enumerate(road):
    q=np.array(r['pts']);line=sh.get_coordinates(sh.LineString(q[:,:2]).simplify(.68))
    out.append('<path data-road="%d" d="M%s" fill="none" stroke="#f5efdc" stroke-width="4.2"/>'%(i,coord(line)))
 return '<g>'+''.join(out)+'</g>'
titles=['园东路与松园路','广寒宫与英东','松园湖畔','北湖与岭南路','西片生活区','中轴与林间校道']
def pictures():
 frames=[]
 def row(i,title,desc,shot,old=None,road=None,src='',extra=False):
    if shot.parent==VIZ and (recent/shot.name).is_file() and title in ('顺客隆','快递站门口'):shot=recent/shot.name
    if title=='站在底线' and polished('网前').is_file():shot=polished('网前')
    if title=='史达理堂' and polished('536岭南路转角').is_file():shot=polished('536岭南路转角')
    if title=='院内水池' and polished('院内水池').is_file():shot=polished('院内水池')
    if title=='从北湖看向东岸' and (VIEW/'北湖东岸_更新.json').exists():
        v=read(VIEW/'北湖东岸_更新.json');q=read(shot.with_suffix('.json'))
        if abs(np.array(q['camera'])-v['camera']).max()<.001 and abs(q['lens']-v['lens'])<.001:old=VIEW/'北湖东岸_更新.png'
    if not shot.is_file():
        if extra:return
        raise FileNotFoundError(shot)
    def basis(pic):
        u=read(pic.with_suffix('.json'));return np.array(u['camera']),u
    mat,info=basis(shot)
    if old:
        mat0,meta=basis(old)
        assert abs(mat-mat0).max()<.001 and abs(info['lens']-meta['lens'])<.002,(shot,old)
    p=mat[:3,3];eye=-mat[:3,2];heading=round(math.degrees(math.atan2(eye[0],eye[1])))%360
    images=RELEASE/'现场复看';images.mkdir(exist_ok=True)
    def store(img,version=''):
        filename='_'+title+version+'.png'
        matching=[t for t in images.glob('[0-9][0-9]_*.png') if t.name[2:]==filename]
        if matching:dest=matching[0]
        else:
            idx=len(frames)
            while list(images.glob('%02d_*.png'%idx)) and not any(f.name[2:]=='_'+title+'.png'for f in images.glob('%02d_*.png'%idx)):idx+=1
            dest=images/(('%02d'%idx)+filename)
        if not dest.exists()or digest(img)!=digest(dest):shutil.copyfile(img,dest)
        shutil.copyfile(img.with_suffix('.json'),dest.with_suffix('.json'))
        return dest.relative_to(RELEASE).as_posix()
    if 'hash_image'in info:assert info['hash_image']==digest(shot)
    frames.append(dict(zone=i,title=title,body=desc,img=store(shot),before=store(old,'_先前')if old else '',x=round(p[0],2),y=round(p[1],2),z=round(p[2],2),heading=heading,lens=info['lens'],road=road,source=src,revision=info['model'].split('R')[-1].replace('.blend','')))
 row(0,'园东路的商店','二楼外廊、楼梯口和三棵树共同确定了这排商店的位置。早期画面里的三层封闭窗墙已经撤下。南段铺序与店名有推定。',take('园东商街'),pre('园东商街'),11,'stores')
 row(0,'顺客隆','从松园路口看向南翼。门头下是退进的入口、短阶与收银区。照相时的旧商标只用作参考，现用字样和颜色待核。',take('顺客隆'),pre('顺客隆'),23,'shop')
 row(0,'快递站门口','站前路面接到玻璃主入口，金属门另有低台。拖动对照线可看到原先横穿门洞的土带，现已从墙芯裁除。',take('校园快递站'),pre('校园快递站'),24,'post')
 row(0,'树下的人行道','沿街的铺板绕开树穴。十处柱间缝按相邻商铺的坡面高程收口，外摆的门扇和树干都保留了进出空间。',take('树池净宽'),None,26,'stores')
 row(0,'站在园东路口','原来的体量挡住了售卖面，校道与门廊之间还夹着成片植被。现在从这个路口能看清商店和停放的单车。',take('园东路口'),pre('园东路口'),11,'shop')
 row(0,'沿街走向松园路','从原来的巡览机位复看商街。首层沿街开间、栏板和退廊按走拍画面定位，楼号仍保留待核。',first('R11路面复照'),trail('11_园东路北段'),11,'stores')
 row(0,'宿舍楼上方','351 栋北宽南窄，屋面有两个通风采光开口。首层和低层的商服共用原楼体，内部隔间依实际用途推定。',take('351低空'),None,25,'school')
 row(1,'广寒宫网球场','同址影像可以数出四片网球场和三处白色小棚。早期按地图标签绘制的两片篮球场已撤下。球网按双打场地尺度落位，出入口位置为推定。',sports('球场上方'),a(court0,'球场上方_总图'),17,'tennis')
 row(1,'跨过球场入口','两处入口都从校道路缘接入。围栏立柱、基座和球场表面逐点复核，绿篱在开口处断开。',sports('沿边树下'),None,17,'tennis')
 row(1,'站在底线','近看发球区的标线、下垂的球网和中心压带。四片球场各自找坡，场地外缘接回校园地势。',sports('球场边线'),None,17,'itf')
 row(1,'场地南侧校道','一侧是球网和树篱，另一侧是拖曳水池的长墙。原先的多层窗带和篮球架均已退出。',sports('英东沿场'),a(court0,'英东沿场_总图'),17,'tank')
 row(1,'拖曳水池','沿轨道向西看去，池上有桁架、吊灯和工作设备。水池净长按 204 米建模，深浅段的具体朝向仍待核。',take('池内轨面'),None,28,'tank')
 row(1,'试验厅东门','在校道端头看水池入口。保留宽卷门、山墙和高窗，卷门位置及西端附房内部均属推定。',take('拖曳水池东门'),None,29,'tank')
 row(2,'松涛园南弧','阶底和墙脚原本能透过建筑看见远处地面。现在沿原墙体曲线补齐基础和阶侧承托，原有三级台阶及门槛高度不变。',improved('08_松园湖与林荫小径_0160_-57'),first('08_松园湖与林荫小径_0160_-57'),8,'song')
 row(2,'松涛园侧门','门前按旧照补放盆栽和活动立牌。石板分缝沿弧线展开。盆景品种、布置和开放状态为推定。',improved('松涛园南弧BME'),None,8,'song')
 row(2,'春晖园与松园路','校道和食堂旧铺装曾经交叠，斜坡上能看见破碎的深色面。重铺后，路面、草地和种植层一起接到新的坡度。',improved('R07路面复照'),first('R07路面复照'),7,'spring')
 row(2,'春晖园柱廊前','用实际台阶前缘定位。平台侧面补上承托，坡道分缝在此转向，保留原有台阶高差。',improved('07_松园路_0369_47'),None,7,'spring')
 row(3,'从北湖看向东岸','旧体量改为 392 组团和 394 楼。按 2021 年工程附图及斜向航片恢复院落、相邻楼高和不同窗带。',lake('湖东岸首轮对照'),None,1,'lake')
 row(3,'院落上空','从低空看北湖东岸的层高关系和内院开口。周边建筑有意保留为背景体量。',lake('北湖低空'),None,1,'lake')
 row(3,'院内水池','保留水池和入口之间的通行空间。水边压顶、院内坐凳与植栽位置按航片和使用尺度推定。',lake('院内水池'),None,31,'lake')
 row(3,'史达理堂','转角山墙、外阶和檐下细部都沿用单栋保存模型。主体以改为物理教学实验楼后的使用时期为准。',lake('536岭南路转角'),None,32,'hall')
 row(3,'十友堂北阶','从砖栏外看主门、扇形门楣与老砖墙。地下室和阁楼分别留有通路。',lake('537北阶'),None,34,'hall2')
 row(4,'蒲园路','两侧楼群仍是背景模型。按保存的原窗位补窗框、空调支架与栏板，沿路补充不同尺度的树冠和林下植被。',take('15_蒲园路_步行'),trail('15_蒲园路'),15,'west')
 row(4,'园西路','补树时把车道、球场和楼板作为避让区。树列的空隙和冠幅参考航片，具体落点按原地表推定。',take('14_园西路_步行'),trail('14_园西路'),14,'west')
 row(4,'园南路转角','沿街短窗补了框条、空调罩和防护栏。细部依据居住用途补全，未把这批体量计入独栋高模。',take('13_园南路_步行'),trail('13_园南路'),13,'west')
 row(4,'蒲园的屋顶','旧体量切分线在楼顶形成了多余的斜向矮墙。移除屋内的重复折线，补充推定的检修口、水箱和凉棚。',take('蒲园上空'),pre('蒲园上空'),15,'west')
 row(4,'西片天际线','保持原来楼群高低与院落空隙。设备类型和尺寸有推定。',take('园西球场边'),pre('园西球场边'),14,'west')
 row(5,'惺亭北侧','从中央草坪北侧望向惺亭，草地、石阶和开敞视线在同一场景里复看。',first('22_惺亭北侧_0008_17'),None,22)
 row(5,'岭南路树荫','西段校道沿着老建筑通过，步行时可侧转观察窗台和林下。',first('05_岭南路西段_0380_21'),None,5)
 row(5,'逸仙路与红楼','近处草坡、路口和建筑檐线用于查看地面延续。远端天空受巡检取景范围影响。',first('04_逸仙路向北湖_0141_2'),None,4)
 row(0,'从门外往里看','入口两侧布置了收银区与货架。室内动线、商品陈设和照明是按用途推定的。',first('23_园东路 · 顺客隆前坪与卖场_0034_3'),None,23,'shop')
 row(5,'东侧林径','沿原有小路穿过起伏的林地。林下草层保留零星露土，树种与逐株位置为推定。',first('19_东侧林径_0217_13'),None,19)
 row(4,'园南路林缘','从开敞路段向较密的树群走近，树荫和较低的灌木间留出视线。',first('13_园南路_1142_0'),None,13)
 row(2,'松园路缓弯','向坡顶看，左边低檐和右边的树带顺着地形展开。',first('07_松园路_0000_-12'),None,7)
 row(5,'草坪东侧','站在步道交汇处看草坪与红楼。草坪中央保持开敞，树群主要沿外围分布。',first('03_红楼与草坪东侧_0110_-20'),None,3)
 for k,title,tag,desc,i,link in [
    (1,'从空中看四片球场','广寒宫与球场','球场沿广寒宫南面展开。靠长楼的一侧留出步道，场间有三处白棚。',17,'tennis'),
    (1,'南侧训练场地','英东南侧','从低空同时看田径场南弯、场边小楼和网球场西端。',17,'tennis'),
    (2,'从广场看春晖园','春晖园柱廊','退入的底层与外廊上方连成弧线，端头楼梯在画面的右侧。',7,'spring'),
    (0,'路口取件','前坪取件','观察门前自行车、玻璃防撞条、右侧台阶与金属门之间的关系。',24,'post'),
    (1,'看台与试验厅之间','临场树荫','从沿街的树篱旁观察围网和林下层的连续性。',17,'tennis'),
    (1,'沿轨道回望','水池屋架','真实净长和用途取自校方资料。轨旁设备的布置依照工作空间推定。',28,'tank'),
    (4,'成排窗下','西片临街','按每栋原窗位补充配件。临街设备、楼顶机房和树种仍需逐处找照片。',15,'west'),
    (5,'草坪中段望铜像','草坪中段','中轴纪念像、台阶和草坪两侧的灌木留在同一视线内。',20,''),
    (0,'商廊的转折','商廊斜照','商铺台阶和二楼外廊之间可以直接通行。',26,'stores'),
    (0,'门廊下','门前遮荫','三株乔木把树荫带到沿街步道，店前留出开门的净空。',11,'stores'),
    (2,'弧廊与树荫','南弧近门','从下方复看弧形檐口、门上亮窗和顶灯。',8,'song'),
    (3,'湖畔入口','榕荫与临湖入口','树下走近湖侧入口。',1,'lake'),
    (5,'铜像与中轴','铜像近看','循中央草坪向铜像走近，像身和台座按独立构件保存。',20,''),
    (5,'俯瞰中央草坪','草坪低空','从铜像上方检查中轴草地的连续性和石径交接。',21,''),
    (5,'从南面看惺亭','惺亭南阶','中央草坪靠近亭子的石径。',21,'')]:
    row(k,title,desc,polished(tag),None,i,link,True)
 return frames
if __name__=='__main__':print(len(pictures()))
