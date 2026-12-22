"""Read the real top surface of every eligible door/stair control from the reopened reference."""
import bpy,sys,time,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project17 import *
from seat17 import grid_for,ground
from metrics17 import mem
def gather(src,title,rec):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    s=bpy.context.scene;grid=grid_for(s);dg=bpy.context.evaluated_depsgraph_get()
    heights=np.full(len(rec),np.nan)
    idx=np.zeros((len(rec),2),dtype='i');keys={};start=time.monotonic()
    for i,point in enumerate(rec):
        if i%35000==0:print(i,len(rec),round(time.monotonic()-start,1),mem(),flush=True)
        r=ground(point[:2],grid,dg)
        if r is None:continue
        heights[i]=r['z_m']
        k=(r['feature_id'],r['material'])
        if k not in keys:keys[k]=len(keys)
        idx[i]=(keys[k],r['triangle_or_face'])
    np.savez_compressed(WORK/(title+'.npz'),z=heights,hits=idx)
    write(WORK/(title+'.json'),dict(scene_sha=digest(src),keys=list(keys),probe_sha=digest(WORK/'门阶筛查位置.npz')))
    return heights,idx,list(keys)
def report(title,values,owners,keys):
    defs=read(WORK/'门阶筛查对象.json');t=np.load(WORK/'门阶筛查位置.npz')
    ids=t['owner'];a=t['area'];inside=t['inside'];xyz=t['xyz']
    gap=xyz[:,2]-values
    result=[];start=0
    for i,item in enumerate(defs):
        end=start+item['controls'];sel=np.arange(start,end);start=end
        if len(sel)==0:continue
        assert np.all(ids[sel]==i)
        row=dict(**item,z_holes=int(np.sum(~np.isfinite(gap[sel]))))
        for name,w in [('inside',inside[sel]),('outside',~inside[sel])]:
            group=sel[w&np.isfinite(gap[sel])]
            if not len(group):continue
            bad=group[gap[group]<-.036]
            r=dict(area_m2=float(a[group].sum()),range_m=np.quantile(gap[group],[0,.1,.5,.9,1]),tested=len(group),
              covered=int(len(bad)),covered_m2=float(a[bad].sum()),covered_ratio=float(a[bad].sum()/a[group].sum()))
            if len(bad):
                j=bad[int(np.argmin(gap[bad]))]
                r.update(peak=xyz[j],surface=keys[owners[j,0]],face=int(owners[j,1]),centroid=xyz[bad].mean(0))
            row[name]=r
        result.append(row)
    affected=sorted([r for r in result if r.get('outside',{}).get('covered_m2',0)>.03],key=lambda a:-a['outside']['covered_m2'])
    inner=sorted([r for r in result if r.get('inside',{}).get('covered_m2',0)>.25],key=lambda a:-a['inside']['covered_m2'])
    write(QA/(title+'汇总.json'),dict(input=digest(WORK/'门阶筛查位置.npz'),scene=read(WORK/(title+'.json'))['scene_sha'],
      candidate_parts=len(set(x['b']for x in result)),objects=len(result),test=len(values),miss=int(sum(~np.isfinite(values))),
      narrow_outside=affected,interior_review=inner,tests=result,method='每个构件取自身上表面，每个三角形按重心、边中、近角七点检查。按登记主面范围分开，室外投影若低于环境表面 36mm 且累计样本加权面积大于0.03m²，列为观察。未自动删改闭合结构。'))
    print('control summary',len(affected),len(inner),len(values),sum(~np.isfinite(values)),flush=True)
if __name__=='__main__':
    title='门阶公共地表首轮'
    p=ROOT/'装配/校园连续地表.blend'
    if 'after' in sys.argv:
        p=ROOT/'装配/校园连续地表复验.blend';title='门阶公共地表修订'
    h,j,k=gather(p,title,np.load(WORK/'门阶筛查位置.npz')['xyz'])
    report(title,h,j,k)
