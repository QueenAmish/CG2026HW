from center194 import *
import hashlib,os,numpy as np
from plan194 import folder,parts,local
from pathlib import Path
B=D.parent/'全校高精度白模'
sys.path.insert(0,str(B/'共享'))
from update_review import current_fingerprints,update
names={80:'马应彪夫人护养院 279',81:'原第四寄宿舍 501',89:'美臣屋二号 304',91:'希伦高屋 305',115:'黑石屋 306',124:'校医院 277'}
outline={
80:'以护养院北门和柱廊斜向实拍核对三层轮廓，门前绿瓦雨篷收至两根立柱。北向入口和楼梯复核通过。楼内医护和教学空间为推定。',
81:'以校方道路图与西侧 502 分开。北廊侧门铰轴曾侵入通道，修订后沿原净宽重验。窗列、屋脊高度和部分办公位置仍为推定。',
89:'原单层体量改为两层砖屋、地下室和阁楼。主门石券、格窗、转角立管、双烟囱与托檐根据门前和转角实景处理。楼梯上下口、设备和文档空间已核对。锚定西向主门和所有房间细分为推定。',
91:'以校图和校方第 222 号文章校正原址。独立显示的希伦高屋以北门双柱、南面两层券柱廊、返廊和山花为控制特征。楼梯平台已让出南廊墙体。开间、分隔、教学家具及办公分配为推定。批次 01 原始模型和编号保持不变。',
115:'归位已制作的同一座黑石屋，保留原有房间、会见厅及楼梯，按西门八级和北门六级重新接坡。主栋在 115 参考中心以南约 0.95 米，踏步、精确偏移与室内分配属推定。',
124:'据同址北门、三层挑廊、保护资料和俯视图复核部件。雨篷石脚、两组楼梯、门窗和东侧转翼分别核查。诊室及功能用房按用途分配，未获得竣工平面。'}
def plan_compare(n):
 # Coordinate comparison drawn only from the project polygons.
 f=folder(n)
 old=np.array(ids[n]['shape']['coordinates'][0])
 new=local(n,[(-6.28,-5.98),(6.28,-5.98),(6.28,5.98),(-6.28,5.98)])if n==89 else local(n,[(-11.353,-4.927),(11.353,-4.927),(11.353,4.90),(2.20,4.90),(2.20,6.71),(-2.20,6.71),(-2.20,4.90),(-11.353,4.90)])
 O=old[:-1].mean(0);scale=29
 def coords(xy):return ' '.join(f'{460+scale*(x-O[0]):.1f},{350-scale*(y-O[1]):.1f}' for x,y in xy)
 t=parts(n);p=t['paths'][0]['points']
 path=np.array(p)[:,:2]
 svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="940" height="680" viewBox="0 0 940 680">
 <rect width="940" height="680" fill="#f5f3eb"/><g font-family="Microsoft YaHei, sans-serif" fill="#193f35">
 <text x="36" y="44" font-size="25">{names[n]}　·　同坐标底面核对</text><text x="36" y="76" font-size="16">绿底为修订投影，砖红虚线为冻结轮廓，深色折线为入口路径。</text>
 <polygon points="{coords(new)}" fill="#ccddcb" stroke="#204d42" stroke-width="3"/>
 <polygon points="{coords(old)}" fill="none" stroke="#b0522d" stroke-width="3" stroke-dasharray="9,6"/>
 <polyline points="{coords(path)}" fill="none" stroke="#152c43" stroke-width="5"/>
 <path d="M865 175 V116 L857 130 M865 116 L873 130 M44 609 H189" fill="none" stroke="#143e33" stroke-width="3"/>
 <text x="858" y="109" font-size="17">N</text><text x="98" y="598" font-size="16">5 m</text><text x="43" y="652" font-size="16">V01 米制坐标　中心 ({O[0]:.3f}, {O[1]:.3f})　·　参照轮廓不能代替实测外墙。</text></g></svg>'''
 (f/'底面复验.svg').write_text(svg,'utf8')
def record():
    r=read(report/'总图独立回读.json')
    assert r['sha']==sha(job/'grounded.blend') and not r['crossings'] and not r['tree_routes']
    assert all(k['inside_m2']==0. for k in read(report/'草层与铺装复验.json'))
    recs=read(report/'接入过程.json')['assets'];summary=[];receipts={}
    for entry in recs:
        n=entry['id'];folder0=folder(n);m=parts(n);rw=r['bodies'][str(n)]
        orig=read(folder0/'主审回读.json')
        assert sha(folder0/'model.blend')==entry['hash']==orig.get('primary_mesh',entry['hash'])
        assert orig['passed'] and orig['required_views_verified']and orig['max_support_difference_m']<=.03
        assert all(not rw[k]for k in ['absent_feet','blockers','terrain_through_walk','missing_paths','missing_fixtures','indoor_ground_high'])
        assert rw['error_m']<.01
        if 'basement'in rw:assert rw['basement'][1]==0
        if n in [89,91]:plan_compare(n)
        counts=rw['controls'],rw['layers'],rw['rooms'],rw['fixtures']
        receipts[n]=dict(file=entry['hash'],post=rw,views=len(list((folder0/'visual').glob('*.png'))))
        summary.append(f"| {n:03} | {names[n]} | {rw['layers']} | {rw['rooms']} | {rw['fixtures']} | {rw['paths']} | {rw['samples']} |")
        out=f"""# {names[n]} · 片区主审

{outline[n]}

本次重开检查了存盘版的四向、入口、屋面、楼层、内部陈设和剖面。单体与总图控制点依据同一组米制坐标，最大位移 {rw['error_m']:.7f} m。单体支承站最大高度偏差 {orig['max_support_difference_m']:.6f} m。

共 {rw['layers']} 个层位，{rw['rooms']} 个登记空间，{rw['fixtures']} 组陈设。总图回读覆盖 {rw['paths']} 条记录路线，{rw['samples']} 个站位、{rw['clearance_rays']} 条净空射线，地形高于首层的室内采样点为 {rw['indoor_ground_high']}。结果仅针对选定网格及检查路线，外部照片与室内推定未按施工图验收。

[资料与建模依据](资料与建模依据.md)　[网格回读](主审回读.json)　[全貌](visual/exterior.png)　[墙脚](visual/wall_site.png)　[室内](visual/interior.png)　[剖面](visual/section.png)

本次文件的 SHA-256 为 `{entry['hash']}`。
"""
        if n in (89,91):out+='\n[同坐标底面与入口](底面复验.svg)\n\n用本机 Blender 后台执行本目录的 '+('mason304.py'if n==89 else 'xilun305.py')+'。通用的单件几何工具在上级目录 detail31.py，平面和开间由各楼脚本独立给出。上级的 view31.py 接收本目录完整路径，重开交付白模后输出验收图。\n'
        (folder0/'片区主审.md').write_text(out,'utf8')
        # The shared extractor compares the raw validator response byte for byte.
        dump(folder0/'主审回读.json',{k:v for k,v in orig.items()if k not in ('primary_mesh','view_count')})
    auditlog('六栋复核汇总',receipts)
    snap=current_fingerprints(B);auditlog('冻结输入',snap)
    for e in recs:
        n=e['id'];f=folder(n);m=parts(n)
        if n!=91:update(m['part_id'],'accepted_white_model',f/'片区主审.md')
    ledger=B/'全校建筑推进台账.json';q=read(ledger)
    for row in q['parts']:
        n=int(row['part_id'][-6:])
        if n not in names:continue
        if n==91:
            variants=row.setdefault('regional_variants',[])
            assert not any(x.get('batch')=='31'for x in variants)
            folder0=folder(n);variants.append(dict(part_id=row['part_id'],name=names[n],batch='31',state='accepted_white_model',owner='east089',directory=folder0.relative_to(B).as_posix(),review_file=(folder0/'片区主审.md').relative_to(B).as_posix(),display='R19.4',note='校资料指向希伦高屋。批次01的同物黑石屋原件及其历史注册均保留，R19.4 另置于115。'))
        else:row['identified_name']=names[n]
    tmp=ledger.with_suffix('.r194.tmp');dump(tmp,q);tmp.replace(ledger)
    (B/'批次31/中轴六栋白模验收与交接.md').write_text('# 中轴六栋 · 片区版 R19.4\n\n五处原体量逐栋补全，另有一处位置修订。将每栋 Campus_Model 原坐标追加即可合看。091 使用独立显示方案，勿与旧批次 01 的同一编号同时载入。115 已包含黑石屋。学校未公开完整室内图纸，房间用途和布置部分为推定。\n\n| 部件 | 本次识别 | 层位 | 空间 | 陈设组 | 路线 | 站位 |\n|---|---|---:|---:|---:|---:|---:|\n'+'\n'.join(summary)+'\n','utf8')
    print('ready',len(summary),len(snap))
if __name__=='__main__':record()
