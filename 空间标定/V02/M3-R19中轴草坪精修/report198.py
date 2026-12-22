from context198 import *
from collections import Counter
import csv,shutil
types={'clay':'墙砖与砖饰','mortar':'砖缝砂浆','glaze':'釉瓦和陶质构件','step':'室外石阶与局部石材','stone':'石墙及基座','lime':'抹灰和浅色涂料','glass':'窗玻璃','casewood':'室内木饰面与家具','interior':'室内地面','paving':'室外铺板与石缘','joint':'道路接缝','mark':'地面标线','bark':'树干和树根','soil':'土与草底','lawn':'低茬草','leaf':'叶面','timber':'露天长凳及木质小件','paper':'纸张与浅色小件','metal':'金属与底漆','rubber':'轮胎与橡胶','textile':'织物','enamel':'彩漆与搪瓷','leather':'皮面与坐垫'}
def materials():
 refs=read(root197/'evidence.json')['refs'];a=read8('材质分组');c=read8('局部坐标')
 assert set(types)==set(a['families'])
 obj=inv8('examples')
 with (R8/'材质目录.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['材质名称','表面类型','共享节点组','新增层的扫描通道','原模型中的代表对象'])
    for name,t,n in sorted(a['entries'],key=lambda v:(v[1],v[0])):
        p=obj.get(name);w.writerow([name,types[t],'R198 · '+t,a['maps'][t]or'程序化叠加，沿用原材质','、'.join(q[1]for q in p[:3])if p else'实例或材质槽间接引用'])
 with (R8/'取景索引.csv').open('w',encoding='utf-8-sig',newline='')as f:
    w=csv.writer(f);w.writerow(['机位','场景','东 X','北 Y','上 Z','焦距 mm','曝光 EV','来源','检查范围'])
    for key0 in [*(f'T{i:02}'for i in range(1,11)),*(f'L{i:02}'for i in range(1,13))]:
        x=read(I8/'对照'/(key0+'.json'))
        w.writerow([key0,x['name'],*np.round(x['eye'],4),x['mm'],x['ev'],x['ref'],'检查用相机，未加入巡检列表' if key0.startswith('T')else'保存工程内已有机位'])
 lines='';licenses=[]
 for k,r in refs.items():
    if 'local'not in r:continue
    lines+=f"- [{r['where']}]({r['link']}) · {r['date']} · {r['author']} · [{r['license']}]({r['rights']})。{r['seen']}\n"
    licenses.append(dict(id=k,**r))
 files=sorted({q.split('-')[0]for p in a['maps'].values()for q in p.split(' / ')if q})
 links='、'.join('[%s](https://polyhaven.com/a/%s)'%(k.replace('_',' '),k)for k in files)
 table='\n'.join(f"| {types[t]} | {n} | R198 · {t} |"for t,n in a['families'].items())
 summary=f"""# 康乐园中轴片区 · R19.8 资料与制作

本轮以 R19.7 的 14 个分区为范围。先核对 [原场景与几何指纹](核验/基线与几何.json)、单栋记录及路线，再读取用到的材质与扫描通道。保留 V01 原点米制坐标、EGM2008 项目显示高程及原始单栋文件。手工修正只进入集成场景。图像为同一光照环境下的检查用出图，近景按取景范围裁除部分远景实例和室内。两次输出采用相同焦距、相机矩阵、曝光、图幅与采样预算。因渲染抽样和降噪，像素细节仍有变化。

## 实景与推定

{lines}
现场照片用于判断树形、砖色关系、材料种类、磨损和开敞度，均沿用 R19.7 归档的授权照片。L06、L07 的随身物件及 L08 的布置属于情境推定。室内按现有功能房的家具和饰面处理，没有将照片贴到家具或建筑表面。六张照片与渲染的机位、天气和树荫不同。粗糙度、湿润程度和色彩没有现场仪器标定。

## 几何和着色

- 501 号北、南、东、西四面逐层砖皮与北侧十二根砖墩只调整外层。依据实拍，砖与砂浆之间有浅缝。直墙模型的凸出量由约 13–15 mm 收浅到 3.5–5.5 mm。原墙体、窗框、实体券口和门槛保持原位。该值是显示推定。
- 逸仙路照片近侧的榕树只调整根颈至主干的过渡。以原表面为邻接关系保留树根和上方分枝，依据是树形延续和消除旧网格横向折线。树位、树龄和树径未经实测。详见 [实面剖面](构造剖面.svg)。
- 识别实体砌块可映射的四边面，按每面长轴及短轴选取扫描图砖心，避开扫描原有的灰缝。{c['counts']['faces']:,} 个是命中的面数，同一块砖可以涉及几面。不能判定的表面保留既有砌法。大面旧化使用米制尺度，小面有独立色差。
- 包布及椅背织物、木板、皮革用局部 UV 控制纹理方向和尺寸。{c['counts']['directional']} 个网格获得这类方向坐标。长凳、帆布和家具木件使用切线空间法线。石材采用扫描高度和纹理凹凸，保留砌块和板缝几何。仅对部分石阶使用 Cycles 着色器柔化边缘，实时模式可能有差异。
- 树皮沿用原扫描与树干映射，叠加沟槽、斑驳和下缘暗化。叶面保留已有透光关系，补入表面起伏和反射差异。土色与草底使用原有地表分区。临时设施和衣物配件均为静态网格。
- 这版保留原有照明、世界环境和相机。Blender 中用材质预览或 Cycles 渲染视图检查。实体模式单色显示无法体现法线与粗糙度。自研渲染器直接读取基础颜色时，程序化材质需要在导出时烘焙或接入等效着色。

## 扫描素材

本轮新节点引用现有工程内置的 [Poly Haven CC0 资源](https://polyhaven.com/license)，各组原始资源为 {links}。漫反射输入以 sRGB 读取，粗糙度、高度和法线按 Non-Color 处理。原有树皮及草地扫描沿用旧工程的来源记录。附图、模型及其他素材分别沿用各自权利状态。场地路网包含 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。

## 调整范围

[完整材质清单](材质目录.csv) 含 {len(a['entries'])} 个材质数据块。这一数字包含共享实例引用的材质，不代表有相同数量的楼栋或独立贴图。材质节点的 R198 组可单独查看。调整前后不可在同一坐标重叠显示。

| 表面 | 材质数据块 | 节点组 |
|---|---:|---|
{table}
"""
 (R8/'资料与制作.md').write_text(summary,'utf8')
 dump(R8/'evidence.json',dict(source=s197,model=sha(M8),edition='R19.8',photo=licenses,shading='inferred',root='inferred',repointing='photo_estimated',relief_amount='inferred',scans=[dict(name=k,link='https://polyhaven.com/a/'+k,license='CC0')for k in files]))
def certify():
 sig=sha(M8);assert sha(target197)==s197
 for name in ('材质与网格重开','总图独立回读','细部实面复核','室内漫游核验','窗洞内外及接校道复测','最终相机核验','启动脚本切换'):
    assert read8(name)['sha']==sig,name
 a=read8('材质与网格重开');s=read8('总图独立回读');q=read8('细部实面复核');w=read8('启动脚本切换')
 assert read8('几何指纹回验')['expected']==read8('几何指纹回验')['actual']
 assert all(not s[k]for k in ['missing','unpacked','crossings','tree_routes','library','no_nodes','legacy_footprints_in_access','retained_old'])
 assert not any(v[2]for v in s['walk']+q['roads']+q['paving'])
 assert len(w['routes'])==len(q['roads'])==29 and w['restore'] and w['walk_unchanged'] and w['panel_script']==sha(R8/'全区取景.py')
 assert not any(p['fail']for p in read8('室内漫游核验')['trips'])
 assert not any(p['bad']for p in read8('坡道实面抽查'))
 assert all(not p['high']for p in read8('窗洞内外及接校道复测')['windows'])
 assert all(not p['miss']for p in s['apron'])
 assert not q['intersections'] and all(r['best']and r['best'][0]<.03 for r in q['contacts'])
 for b in s['bodies'].values():
    assert b['error_m']<.01 and all(not b[n]for n in ['blockers','missing_paths','absent_feet','missing_fixtures','indoor_ground_high','terrain_through_walk'])
 metrics=dict(source=s197,sha=sig,items=len(q['contacts']),route_count=len(q['roads']),assets=len(read8('材质分组')['entries']),groups=len(a['groups']),images=len(a['images']),poses=a['cameras'],rays=sum(q1[1]for q1 in q['roads']),paths=sum(b['paths']for b in s['bodies'].values()),fixed_roots=1,foot_max_mm=max(row['best'][0]for row in q['contacts'])*1000,rooms=sum(b['rooms']for b in s['bodies'].values()),max_control_mm=max(b['error_m']for b in s['bodies'].values())*1000)
 record('交付汇总',metrics);print(metrics,flush=True)
 return metrics
if __name__=='__main__':materials()
