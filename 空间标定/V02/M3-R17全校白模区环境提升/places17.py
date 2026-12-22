"""R17 public realm. Candidate positions for light standards, benches and bins.
A candidate becomes a displayed object only after surface, route and vegetation tests.
"""
from project17 import *
from shapely.geometry import Point,LineString,shape,box
from scipy.spatial import cKDTree
import scipy,numpy as np
import shapely as sh,math,hashlib
from views17 import KEYS
HERE=ROOT/'公共设施'
OLD=R16/'生活细节'
AXIS="https://xiaobao.sysu.edu.cn/phone/content.aspx?id=4774"
SOURCES=[
 ('axis','南校园景观轴沿革与林带',AXIS,'轴线与树荫参照，灯柱尺寸、间距、亮度均为试显。'),
 ('repair','逸仙路及岭南路西段改修公告','https://zwc.sysu.edu.cn/article/413','分段改修，支持接缝、石面磨光与构件新旧差异，未给逐件安装年。'),
 ('shade','中山大学校园总务与养护资料','https://zwc.sysu.edu.cn/article/542','校园公共设施的使用背景，未给精确落位。'),
 ('gardenlamp','丰盛堂东庭院示意及周边','https://ce.sysu.edu.cn/zh-hans/article/4041','同址资料与原环境五球庭灯，推定近场数量。'),
 ('lane','松涛园开业与南弧照片','https://news.sina.cn/gn/2020-09-29/detail-iivhuipp7204960.d.html?wm=3049_0015','单头步道细杆灯，杆高和配光按显示需要推定。'),
 ('cycle','校内自行车管理通告','https://bwc.sysu.edu.cn/notices','双车和车架按留用骑行空间放置，不指示停车许可。'),
 ('lawn','北湖南端看北门','https://bus.sysu.edu.cn/sites/default/files/2020-09/North%20Gate.jpg','保留校门可读的中心轴。从 R16.2 取园灯试显位置，现场数量待核。'),
 ('front','第二教学楼改造报道','https://news.sina.cn/gn/2023-08-30/detail-imziwzmr8660962.d.html?vt=4','二教退台和活动面，优先保留正面开口与台阶使用。'),
 ('heritage','怀士堂及红楼沿革','https://wgb.sysu.edu.cn/article/194','匹配历史建筑环境，不擅自安装附墙灯或改动文物。')]
def road_type(a):
    raw=a['source_tags'];kind=raw.get('highway')
    if raw.get('area')=='yes' or kind in ('steps','construction','proposed') or raw.get('bridge')=='yes' or raw.get('tunnel')=='yes':return None
    if raw.get('layer','0') not in ('0',0):return None
    if a.get('name')=='逸仙路':return ('lantern',2.0,23.)
    if kind in ('service','residential','unclassified','living_street'):return ('street',3.35 if kind=='residential'else 2.35,31.)
    if kind in ('footway','pedestrian','path','track'):return ('lantern',1.4,25.5)
    return None
def mat(v,offset):
    return int(hashlib.blake2s((str(v)+'/'+str(offset)).encode(),digest_size=4).hexdigest(),16)
def plan():
    HERE.mkdir(exist_ok=True)
    site=read(R09/'冻结空间索引.json')
    source=read(V02/'M3-全校园环境集成/全校园空间要素.json')
    roads={w['osm_id']:w for w in source['roads']}
    paths=[shape(r['geometry_local']) for r in site['roads'] if roads[r['osm_id']]['source_tags'].get('area')!='yes']
    ways=sh.STRtree(paths)
    walk=[w.buffer(.74 if road_type(r) is None else max(.88,road_type(r)[1]-.55)) for w,r in [(shape(row['geometry_local']),roads[row['osm_id']]) for row in site['roads']if roads[row['osm_id']]['source_tags'].get('area')!='yes']]
    walk=sh.union_all(walk)
    plantfile=ROOT/'园林/北湖标志群落/北湖落位与旧植被修整.json.gz'
    anchors=read(plantfile);old=read(ROOT/'园林/接地复筛/tree_candidates.json')['proposed']
    alltrees=[r['xy_z_m'][:2]for r in old]+[r['source_root_m'][:2]for r in anchors['trees']]
    tree=cKDTree(alltrees)
    groups=read(PRE/'分区放行.json')['regions']
    by={b:g for g,w in groups.items()for b in w['parts']}
    dense=[shape(o['shape'])for o in site['mass_outlines']if o['part_id'][-6:]in by]
    tails=[o['part_id'][-6:]for o in site['mass_outlines']if o['part_id'][-6:]in by]
    buildings=[shape(o['shape']) for o in site['mass_outlines']]
    exclusion=[g.buffer(1.75)for g in buildings]
    exclusion += [shape(w['geometry_local']).buffer(1.2)for w in site['water']]+[shape(w['geometry_local']).buffer(.42) for w in site['open_areas']if w['kind']=='pitch']
    # Account for visible external stairs, airport-style canopies and aprons as well as footprints.
    ext=read(WORK/'外观构件索引.json.gz')
    for b,l in ext.items():
        for o in l:
            if o['hidden'] or o['role'] not in ['canopy','stair','site_path','entrance','landing','ramp','porch','steps']:continue
            lo,hi=o['bounds'];dx=hi[0]-lo[0];dy=hi[1]-lo[1]
            if dx*dy<.22 or dx*dy>420. or lo[2]>30.:continue
            exclusion.append(box(lo[0]-.68,lo[1]-.68,hi[0]+.68,hi[1]+.68))
    for f in read(ROOT/'道路/R17片区道路与岸缘避让.geojson')['features']:exclusion.append(shape(f['geometry']).buffer(.35))
    exclusion += [shape(read(PRE/'一教压边避让.geojson')['geometry']).buffer(.36)]
    for item in read(PRE/'北湖/两处门坪接砖.json')['controls'].values():
        exclusion.append(shape(item['shape']).buffer(.45))
    no=sh.union_all(exclusion)
    hi=sh.STRtree(dense);full=sh.union_all(dense);bounds=shape(site['terrain_clip_local_xy']).buffer(-.50)
    pool={};rejections=0
    sh.prepare(no);sh.prepare(bounds);sh.prepare(walk)
    def propose(key,kind,xy,angle,label,cause,late,priority,orig,force_group=None):
        nonlocal rejections
        p=Point(xy)
        occupied=p.buffer({'bench':1.03,'bin':.78,'cycle_pair':1.5}.get(kind,.28))
        distance=float(tree.query(xy)[0])
        nearest=hi.nearest(p);onzone=force_group or by[tails[nearest]]
        if not sh.contains(bounds,occupied) or sh.intersects(no,occupied) or sh.intersects(walk,occupied) or distance<{'bench':1.90,'cycle_pair':2.40,'bin':1.60,'street':1.90}.get(kind,1.55) or p.distance(dense[nearest])>115:
            rejections+=1;return
        row=dict(key=key,kind=kind,xy=list(xy),yaw=round(float(angle),6),name=label,source=cause,late=bool(late),
          survey_target=list(orig),nearest_part=tails[nearest],district=onzone,tree_clearance=round(distance,3),
          priority=round(float(priority),4),position_status='inferred',construction='inferred')
        pool.setdefault(key,[]).append(row)
    prior=read(R16/'参数/园路灯柱落位.json')['placements']
    for j,r in enumerate(prior):
        p=np.array(r['xyz'][:2]);group='north_lakes'
        if 360<p[0]<475 and p[1]>345:continue
        for theta in np.arange(0,math.tau,.3927):
            for d in ([0.,.47,.84,1.35,1.94] if theta==0 else [.56,1.16,1.78]):
                xy=p+np.array([np.cos(theta),np.sin(theta)])*d
                propose('KEEP-'+r['id'],'lantern',xy,0.,r['name'],['axis','lawn','R162/'+r['id']],r['late'],d,p,group)
    # Specific quiet spots are preferred for street furniture. These are design estimates.
    focal=[
      ('LINGNAN-A','globe',[35.1,432.2],'丰盛堂东庭'),('LINGNAN-B','globe',[47.2,412.9],'丰盛堂东庭'),
      ('SONG-L1','slim',[387.3,317.4],'松涛园南步道'),('SONG-L2','slim',[418.5,293.4],'松涛园南弧'),
      ('TEACH-E','bench',[188.,255.5],'第一教学楼东廊外'),('TEACH-W','bench',[121.,246.],'一教西侧林下'),
      ('LIB-W','bench',[128.,85.],'图书馆西阶侧'),('LIB-S','bench',[155.,27.1],'图书馆南侧'),
      ('HALL-N','bench',[8.,-105.],'怀士堂前林荫'),('HALL-S','bin',[33.,-163.],'怀士堂后径'),
      ('W-BRIDGE','bench',[-480.,-398.],'园西湖步桥树荫'),('W-KLY','bin',[-414.,-416.],'康乐园餐厅近路'),
      ('E-LAKE','bench',[581.,-114.],'园东湖转折'),('E-KONG','bin',[507.,-189.],'广寒宫阶侧'),
      ('E-YI','bin',[287.,-29.],'英东体育馆场外'),('LINGNAN-C','cycle_pair',[44.75,431.25],'丰盛堂庭边单车与车架'),
      ('LINGNAN-D','bench',[68.,429.],'丰盛堂与伍沾德堂之间'),
      ('S-FL','bench',[-48.,-487.],'外院门廊侧'),('S-BIO','bin',[-141.,-415.3],'生物博物馆附近'),
      ('C-YARD','bench',[-63.,-31.],'政管庭院'),('D-WEST','cycle_pair',[635.,322.],'东区161栋旁'),
      ('D-FRONT','bin',[643.,302.],'东区居住组团'),('D-G','bench',[401.,276.],'春晖园树下'),
      ('D-H','bench',[606.,425.],'东区180栋外围'),('S-C','cycle_pair',[170.,-320.],'南侧教学组团'),
      ('S-D','bin',[62.2,-440.2],'紫荆园近路'),('H-C','bench',[122.,-80.],'黑石屋及林缘'),
      ('N-ALUMNI','bench',[329.,367.],'同舟轩西侧'),('ST-GATE','bench',[-77.,-144.],'逸夫中心入口外'),
      ('D-DIN','bin',[358.,242.],'春晖园西南路'),('C-WEST','bin',[-100.,-19.],'政管学院西径')]
    for j,(tag,kind,xy,label)in enumerate(focal):
        target=np.asarray(xy)
        for d in np.arange(0,10.55,.73):
            for i in range(1 if d==0 else 19):
                theta=math.tau*i/19.+j*.193
                pos=target+d*np.array([math.cos(theta),math.sin(theta)])
                p=Point(pos);line=paths[ways.nearest(p)];station=line.project(p)
                side=np.array(line.interpolate(station).coords[0])-pos
                if kind not in ['globe','slim']and np.linalg.norm(side)>8.2:continue
                yaw=math.atan2(side[1],side[0])+math.pi/2
                cause={'globe':'gardenlamp','slim':'lane','cycle_pair':'cycle'}.get(kind,'shade')
                propose('FOCAL-'+tag,kind,pos,yaw,label,[cause,'axis'],j%2,d+abs(np.linalg.norm(side)-3.4)*.63,target)
    for route in site['roads']:
        meta=roads[route['osm_id']];ty=road_type(meta)
        if ty is None:continue
        kind,radius,gap=ty;line=shape(route['geometry_local']);key=route['osm_id'];nm=route['name']
        if line.length<29.:continue
        # A clear carriageway and changing rhythm on the smaller link paths.
        n=max(1,int(line.length/gap+.34));length=line.length/n
        if not nm and length<16:continue
        for j in range(n):
            u=mat(key,j);fac=(-1,1)[(j+mat(key,1))%2]
            s0=length*(j+.50)+((u%13)-6)*.25
            loc=np.asarray(line.interpolate(s0).coords[0])
            near=dense[hi.nearest(Point(loc))].distance(Point(loc))
            if not nm and (near>38. or u%4==1):continue
            if 113<loc[0]<210 and 460<loc[1]<639:continue
            if 242.<loc[0]<474 and 316<loc[1]<403:continue
            if 35<loc[0]<126 and 343<loc[1]<484:continue
            pid=key.split('/')[-1]+'-'+str(j).zfill(3)
            for shift in [0.,-1.55,1.55,-3.2,3.2]:
                s=s0+shift
                a=np.array(line.interpolate(s-.73).coords[0]);b=np.array(line.interpolate(s+.73).coords[0])
                tan=(b-a)/max(.0001,np.linalg.norm(b-a))
                for side in [fac,-fac]:
                    norm=np.array([-tan[1],tan[0]])*side
                    yaw=math.atan2(-norm[1],-norm[0])
                    for extra in [.45,.85,1.35,1.98]:
                        xy=np.asarray(line.interpolate(s).coords[0])+norm*(radius+extra)
                        propose('PATH-'+pid,kind,xy,yaw,nm or '组团步道',[key,'repair' if kind=='street'else'axis'],u%3==0,
                            abs(shift)*.34+abs(extra-.85)+(0 if side==fac else 1.16),loc)
    ready={}
    for key,rows in pool.items():
        ready[key]=sorted(rows,key=lambda row:row['priority'])[:22]
    info=dict(source='R17 scene layout candidates, Z pending actual surface ray checks',assumptions='灯型、角度、安放、功率和用途均属显示推定。不得由候选位置认定现实灯位或通行许可。',proposals=ready,
        stats=dict(pool=len(pool),precluded=rejections,kept=sum(map(len,ready.values())),types=__import__('collections').Counter(k[0]['kind']for k in ready.values())))
    write(HERE/'落位候选.json.gz',info)
    write(HERE/'evidence.json',dict(assumptions=info['assumptions'],sources=[dict(id=k,title=n,url=u,scope=s)for k,n,u,s in SOURCES],
        prior=read(OLD/'evidence.json'),site=read(R16/'参数/园路灯柱落位.json')['source']))
    print(info['stats'])
if __name__=='__main__':plan()
