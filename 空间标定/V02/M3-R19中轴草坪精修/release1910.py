"""Build an offline visual review and verify both archives before upload."""
from context1910 import *
from package1910 import review,dist,site
from atlas1910 import assemble,launch
import tempfile,zipfile,shutil
def certify():
 sig=sha(M10)
 assert sig==get10('公开路径整理')['output']
 for k in ['异址开包','保存版新增构件','林下独立复验','总图独立回读','启动脚本切换','细部实面复核','室内漫游核验','窗洞内外及接校道复测','最终相机核验']:
    assert get10(k)['sha']==sig,k
 a=get10('异址开包');assert a['extracted']and a['libraries']==0 and a['images']==a['packed']
 n=get10('保存版新增构件');assert not n['palms']and n['lamp']['clearance']>.6
 assert max(t['peak']for t in n['shoots'])<.01
 assert all(not t['miss']and t['max_offset']<.03 and t['min_clearance']>.4 for t in n['herb']),n['herb']
 times=get10('灯光分时');assert all(not x for i in (0,3)for x in times[i][2:])and all(times[1][i]>times[2][i]>0 for i in (2,3))
 p=get10('林下独立复验')['plants'];q=get10('细部实面复核');s=get10('总图独立回读');w=get10('启动脚本切换')
 assert not any(s[k]for k in ['missing','unpacked','crossings','tree_routes','library','legacy_footprints_in_access','no_nodes','retained_old'])
 assert not any(r[2]for r in s['walk']+q['roads']+q['paving'])
 assert all(not r['miss']for r in s['apron'])and not any(r['high']for r in get10('窗洞内外及接校道复测')['windows'])
 assert not any(row['bad']for row in get10('坡道实面抽查'))and not any(row['fail']for row in get10('室内漫游核验')['trips'])
 assert len(w['routes'])==len(q['roads'])==29 and w['restore']and w['walk_unchanged']and w['panel_script']==sha(R10/'全区取景.py')
 assert not p['failed'] and p['foot_over']==0 and not q['intersections'] and all(r['best']and r['best'][0]<.03 for r in q['contacts'])
 for b in s['bodies'].values():
    assert b['error_m']<.01 and all(not b[k]for k in ['blockers','missing_paths','missing_fixtures','absent_feet','indoor_ground_high','terrain_through_walk'])
 assert get10('离线页面')['passes'] and all(r['sha']==sig and r['max_delta']<1e-6 for r in get10('同机位前后'))
 res=dict(sha=sig,base=s199,regions=14,cameras=n['cameras'],images=a['packed'],routes=len(w['routes']),paths=sum(b['paths']for b in s['bodies'].values()),structures=len(s['bodies']),controls=sum(b['controls']for b in s['bodies'].values()),max_control_mm=max(b['error_m']for b in s['bodies'].values())*1000,low_plants=sum(e['count']for e in n['herb']),shoots=sum(e['count']for e in n['shoots']),peak_mm=max(e['peak']for e in n['shoots'])*1000,clear_m=min(e['min_clearance']for e in n['herb']),views=len(get10('同机位前后')),old_intersections=len(get10('棕榈与檐口')['before']),new_intersections=len(get10('棕榈与檐口')['after']),lantern=times,geometry='R19.9 + updates to four meshes in the pair of fan palms, new plants and street fixture')
 keep10('交付汇总',res);print(res,flush=True)
 return res
def publish():
 r=certify()
 (R10/'审阅指南.md').write_text(f"""# R19.10 近景对照

离线打开「中轴对照.html」。向左右拖动分隔线查看 R19.9 与 R19.10，点击“实景”查看原始参照，光线较暗处可同步提亮。建议依次看 P06、P01、P02 和 P03。P 系列为独立检查视角，L 系列也可在 Blender 面板的保存机位中查看。原工程临时裁减部分视野外的细节后渲染对照图，前后使用相同机位、曝光设置、画幅及采样。

两个棕榈的上段及叶冠与 305 号原建筑存在 {r['old_intersections']} 对相交网格。以修订后保存的网格复查，检出 {r['new_intersections']} 对。新增庭院低叶和小木 {r['low_plants']:,} 个落点，附生叶和新梢 {r['shoots']:,} 个落点。按实际支承面复验，附生点最大回读偏差 {r['peak_mm']:.4f} 毫米。人工校核有限，单株叶尖或细枝可能相互搭接。门、窗、路线和其他既有模型仍有照片未覆盖的细节。

校道走查沿 29 条保存路线，另检查了 6 栋的 {r['paths']} 条单栋路径。三角网格回读数值用于项目内部一致性判断。树种、物件位置、砖块尺寸、照明和各年代的判断均含推定。详见「资料与建模依据.md」。

这是独立审阅包。工程另见 [R19.10 下载页](https://github.com/QueenAmish/CG2026HW/releases/tag/campus-axis-r19.10)。
""",'utf8')
 files={p.relative_to(R10).as_posix():sha(p)for p in sorted(R10.rglob('*'))if p.is_file()and p.name!='SHA256SUMS.txt'}
 (R10/'SHA256SUMS.txt').write_text(''.join(v+'  '+k+'\n'for k,v in files.items()),'utf8')
 public={k:v for k,v in files.items()if k.endswith(('.json','.md','.html','.jpg','.png','.csv'))}
 f=dist/'SYSU-Axis-R19.10-review.zip'
 with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED)as z:
    for k,v in public.items():
        if not k.endswith(('.png','.jpg')):
            raw=(R10/k).read_text('utf8');assert 'UserData' not in raw and 'Users/'not in raw and 'Users\\'not in raw and '私有取证/' not in raw,k
        z.write(R10/k,k,zipfile.ZIP_STORED if k.endswith(('.jpg','.png'))else zipfile.ZIP_DEFLATED)
    z.writestr('SHA256SUMS.txt',''.join(v+'  '+k+'\n'for k,v in public.items()))
 with zipfile.ZipFile(f)as z,tempfile.TemporaryDirectory(dir=T10)as where:
    assert z.testzip()is None and not any('..'in k or k.startswith('/')for k in z.namelist())
    z.extractall(where);where=Path(where)
    for k,v in public.items():assert sha(where/k)==v
    page=where/'中轴对照.html'
    payload=json.JSONDecoder().raw_decode(page.read_text('utf8').split('const d=',1)[1])[0]
    launch(page,payload['shots'],payload['refs'],archive=True)
 print(f.name,f.stat().st_size,sha(f),flush=True)
if __name__=='__main__':publish()
