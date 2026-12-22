from top20 import *
def evidence():
 paths=[ROOT/'道路/evidence.json',ROOT/'园林/evidence.json',ROOT/'道路/校道实景层次/evidence.json',V02/'M3-R15.1北湖北门实景修正/场地数据/北湖北门地表与冠群.geojson',ROOT/'道路/取证本机/E03/正射与白模_工作站.jpg',V02/'M3-园东湖岸实景01/取证暂存/2024-fine/164.jpg',V02/'M3-园东湖岸实景01/取证暂存/2024-fine/168.jpg',V02/'M3-园东湖岸实景01/取证暂存/2026-lake/044.jpg',V02/'M3-R15.1北湖北门实景修正/工作/影像/北门与滨江_米制.png']
 write(QC/'依据与边界.json',dict(inputs=[dict(source=p.relative_to(V02).as_posix(),sha=digest(p))for p in paths],places=[
    dict(site='逸仙路及道路用料',state='documented',source='https://xiaobao.sysu.edu.cn/index.aspx?conid=4774',note='校报2022竣工报道，核各路段材料类别和中轴范围。'),
    dict(site='园东湖和院落林荫',state='photo_estimated',source='https://www.bilibili.com/video/BV12mydYWE2o/?t=164',note='2024同址航拍，树冠间距、临水林缘和开口。'),
    dict(site='园东湖',state='photo_estimated',source='https://www.sysu.edu.cn/news/info/1911/1418401.htm',note='校方影像档案 00:44，东岸朝湖。原石栏、低岸与高干掌形树。'),
    dict(site='北门广场',state='photo_estimated',source='R15.1 场地数据与工作站米制正射图',note='牌坊两侧树林、横向及纵向通道、南缘花床。石材旧化与树池高度为推定。'),
    dict(site='校内乔灌',state='inferred',source='R18.1 根脚实读、WorldCover 及 Meta/WRI 冠高层',note='冠高作统计条件。每个新增根位、树形、株龄和灌丛品种均为显示补全。'),
    dict(site='亲新广场',state='inferred',source='way/262345156 和 R18.1 已铺区实际地面',note='四边原多边形，铺装方向与边线对齐。拼花、材料细分、街具和朝向未获得测绘确认。')]))
def closure():
 z=read(QC/'端头复核.json');a=read(QC/'原位预审.json')
 caps=[]
 for p in sorted((TMP/'saved').glob('caps_*.npz')):
    if p.name.endswith('0003.npz'):continue
    t=np.load(p)['t'];caps.extend(t)
 tree=sh.STRtree(sh.polygons(np.asarray(caps)[:,:,:2]))
 records=[]
 for r in z:
    k=r['osm'];pt=Point(r['xy'])
    ix=tree.query(pt,predicate='covered_by')
    desc={'hold_steep_endpoint':'陡坡上末段待实景补证','retain_original_courtyard':'邻楼外墙脚旁既有场地保留','cover_grass_intrusion':'恢复登记范围内被旧草面盖住的通行带','preserve_observed_extent':'按冻结路端保留，不外推','inset_terminal_band':'硬面内增加横向收边'}[r['decision']]
    covers=bool(len(ix))
    public=r['codes'][3][1] in ('3','4','13','2')
    records.append([k,round(pt.x,3),round(pt.y,3),'端点'if r['terminal']else'交界',desc,'是'if public else '否','是'if covers else '否'])
 with (REL/'道路节点.csv').open('w',encoding='utf-8-sig',newline='')as f:
    writer=csv.writer(f);writer.writerow(['登记道路','X','Y','类型','模型处置','向路内4cm处命中原硬地','本次硬面接续覆盖中心']);writer.writerows(records)
 assert len(records)==20
 qc=read(QC/'校道设施落位.json');p=read(QC/'场地库.json')
 print('nodes',sum(r[5]=='是'for r in records),sum(r[6]=='是'for r in records),'fixtures',collections.Counter(t['kind']for t in qc),flush=True)
 write(QC/'范围与统计.json',dict(active=read(QC/'植被分组.json'),objects=p['total'],street=collections.Counter(t['kind']for t in qc),new_probes=read(QC/'原位植被复验.json'),ends=records,actual_bases=read(QC/'生科台阶收口.json')))
if __name__=='__main__':evidence();closure()
