from context196 import *
from plan196 import revised,modelinfo
import sys
G=batch.parent
sys.path.insert(0,str(G/'共享'))
import update_review
from html import escape
def projection(n,fd):
    basis=np.array(ids[n]['shape']['coordinates'][0]);inside=frames[n].inv(basis);q=modelinfo(n)
    plans=[('原轮廓','#9b4634',basis)]
    if n==89:
        plans.append(('北门与前庭','#4c8572',np.array(q['garden_boundary_local'])@frames[n].T+frames[n].o))
        gate=next(r for r in q['paths']if r['id']=='street')
    else:
        plans.append(('入口前凸间及门廊','#4c8572',np.array([[-2,4.81],[2,4.81],[2,8.04],[1.5,8.04],[1.5,9],[-1.5,9],[-1.5,8.04],[-2,8.04]])@frames[n].T+frames[n].o))
        gate=next(r for r in q['paths']if r['id']=='GATE')
    scale=27.4;origin=frames[n].o
    def pt(a):return ' '.join(f'{451+(x-origin[0])*scale:.1f},{420-(y-origin[1])*scale:.1f}' for x,y in a[:,:2])
    content='<svg xmlns="http://www.w3.org/2000/svg" width="940" height="720"><rect width="940" height="720" fill="#f7f5eb"/><g font-family="Microsoft YaHei,sans-serif" fill="#193d32"><text x="34" y="40" font-size="24">'+q['display_name']+' · 北立面定位</text>'
    for j,(title,color,poly)in enumerate(plans):
        content+=f'<polygon points="{pt(poly)}" stroke="{color}" stroke-width="2" fill="{color}" fill-opacity=".14"/><text x="{35+j*158}" y="78" font-size="17" fill="{color}">{title}</text>'
    content+=f'<polyline points="{pt(np.array(gate["points"]))}" stroke="#254570" stroke-width="3" fill="none"/>'
    content+='<path d="M879 136V55M868 72L879 55L890 72M48 664H185" stroke="#173d32" stroke-width="3" fill="none"/><text x="875" y="42" font-size="18">N</text><text x="41" y="647" font-size="15">5 m</text><text x="211" y="671" font-size="16">蓝线为新入口路径　·　投影位置按 V01，院落尺寸属推定</text></g></svg>'
    (fd/'北面同坐标叠图.svg').write_text(content,'utf8')
def approve():
    a=readback('总图独立回读');b=readback('室内漫游核验');sig=sha(target196)
    assert a['sha']==b['sha']==sig
    assert all(not q['fail']for q in b['trips'])and not any(a[t]for t in ['crossings','missing','unpacked','legacy_footprints_in_access','tree_routes'])
    assert all(r['bad']==0 for r in readback('坡道实面抽查'))
    assert all(n['miss']==0 for n in a['apron'])
    meta=read(G/'全校建筑推进台账.json');batch32=G/'批次32'
    records=[v for r in meta['parts']for v in r.get('regional_variants',[]) if v.get('batch')=='32']
    assert len(records)==5
    remarks={80:'按西墙照片调整双拱扇、拱心及石墙脚。依据文献补西翼地下层。使用总图西面地形替换独立采样片，原北门不变。由窗位估计需低于窗底的通道，非实测地下楼层标高。',81:'北面从旧通廊修正为窗廊。首层开券、上两层横窗和小窗、入口铁花、题牌及中央山花按同址北向照片核对。两端山花与西南面仍有推定。',89:'用同址北向门牌照和西北转角照修订旧西向入口。校道拐到北院后入厅。蓝釉花格、绿管、框扇、通风小窗和院墙为几何。北院尺寸和入户室内路径为推定。',91:'北面作凸出门间和双柱门廊，西向增设闭合木百叶与退台高差。双层廊与室内楼梯保留。顶部组合瓦面及内侧平面仍有推定。',124:'校医院按西北斜照与保护图则核对四面。北门牌位、室内和入口保持。服务门关闭，东翼花栏的重复位置、个别空调机位为推定。'}
    text=[]
    for v in records:
        n=int(v['part_id'][-6:]);fd=revised(n);m=read(fd/'主审回读.json');t=read(temp196/f'diff{n}.json');r=a['bodies'][str(n)]
        assert m['passed']and m['required_views_verified']and sha(fd/'model.blend')==t['hash']and r['error_m']<.01
        assert not any(r[k] for k in ['absent_feet','blockers','missing_fixtures','missing_paths','terrain_through_walk','indoor_ground_high'])
        if 'basement'in r:assert r['basement'][1]==0
        if n in (89,91):projection(n,fd)
        mark=fd/'区域独立复核.md'
        mark.write_text(f"""# {ident(n)} · 存盘复核

{remarks[n]}

与批次 31 逐构件对读，新增 {len(t['add'])}，几何或分材更新 {len(t['change'])}，旧构件移除 {len(t['removed'])}。实际白模共 {m['components']} 件，{m['levels']} 层位，{m['rooms']} 个登记空间。已重开检查四面、屋顶、入门、室内及分层图。单栋控制点最大偏差 {m['maximum_world_roundtrip_m']:.7f} m，支承最差 {m['max_support_difference_m']:.5f} m。片区替代显示与单栋坐标一致。新增颜色、灯光、院外树木及局部附加装饰见合并文件。

本轮片区共检查本栋 {r['paths']} 条登记路线和 {r['samples']} 个脚面站，覆盖 {r['clearance_rays']} 次侧向分布的通行射线。记录只用于模型内验证。未核实的房间布局、局部遮挡与通行权限不表示实测或实际开放。

[独立检查](主审回读.json)　[实景依据](资料与建模依据.md)　[外观](visual/exterior.png)　[墙脚](visual/wall_site.png)　[剖面](visual/section.png)

文件指纹为 `{t['hash']}`。
"""+('\n[北面叠图](北面同坐标叠图.svg)\n'if n in [89,91]else''),'utf8')
        v.update(state='accepted_white_model',review_file=mark.relative_to(G).as_posix(),file_sha256=t['hash'])
        text.append(f"| {n:03} | {ident(n)} | {m['components']} | {m['levels']} | {m['rooms']} | {m['path_stations']} |")
    (batch32/'中轴多向白模验收与交接.md').write_text("""# 中轴多向 · 第 32 批显示方案

本批只包含五个修订单体。306 号黑石屋沿用第 31 批部件 115，西门院灯和玻璃在合并工程内更新。台账的 regional_variants 保存这次修订。更换同一 part_id 的旧实例后再接入，避免两份楼体重叠。089 和 091 目录内的原位输入仅作复建依赖。

| 部件 | 楼号 | 构件 | 层位 | 登记空间 | 路线站 |
|---|---|---:|---:|---:|---:|
"""+'\n'.join(text)+'\n\n检查与制作时段为 2026 年 12 月 23 日工作站当地时间。各栋按各自同物资料重开复核。门窗、楼层、入口和坡脚仍有局部推定。\n','utf8')
    journal('冻结闭合检查',update_review.current_fingerprints(G));p=G/'全校建筑推进台账.json';tmp=p.with_suffix('.196.pending');dump(tmp,meta);tmp.replace(p)
    print('records',len(text))
if __name__=='__main__':approve()
