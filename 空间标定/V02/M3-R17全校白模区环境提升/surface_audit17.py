"""R17. Check tops regardless of reversed winding. Reuse signed R08 planar analysis, not the old whitelist."""
from project17 import *
import numpy as np,shapely as sh
sys.path.insert(0,str(R08/'场地叠层'))
from audit_site_overlays import Terrain,Comparison,Footprints,Planes,orient
def inputs():
    return read(WORK/'外观构件索引.json.gz')
def tri_for(code):
    return np.load(WORK/'场地与脚点'/(code+'.npz'))
def check():
    geo=inputs()
    terra=Terrain(TIN)
    buildings=Footprints(read(R09/'冻结空间索引.json')['mass_outlines'])
    results={}
    for code,lst in sorted(geo.items()):
        records=[];box=[]
        with tri_for(code) as a:
            for item in a.files:
                r=lst[int(item)]
                if r['hidden']:continue
                if r["role"] not in ['site','foundation','foundation_facing','site_detail','floor','stair','floor_finish','stair_structure','foundation_wall','approach','paving','ground','stairs','stair_landing','pavement','plinth','apron','entrance','walkway','platform'] and not any(v in r['id'].lower() for v in ['apron','paving','grade','ground','terrain','road','walk','site','landing']):continue
                tr=a[item].astype(float)
                if not len(tr):continue
                xy=tr[:,:,:2]
                n=orient(xy)
                choose= n>1.e-9 if np.any(n>1.e-9) else n< -1.e-9
                if np.abs(n[choose]).sum()<.18:continue
                ranked=tr[choose]
                if np.any(n>1.e-9) and np.any(n< -1.e-9):
                    pos=np.average(tr[n>1.e-9,:,2].mean(1),weights=n[n>1.e-9])
                    neg=np.average(tr[n< -1.e-9,:,2].mean(1),weights=-n[n< -1.e-9])
                    if neg>pos and abs(n.sum())<.00002:ranked=tr[n< -1.e-9]
                records.append((item,r,ranked))
                box.append(xy.reshape(-1,2))
        results[code]=[]
        if not records:continue
        xy=np.concatenate(box)
        bb=(*xy.min(0),*xy.max(0))
        mesh,tree=terra.window(bb)
        mask=buildings.at(bb)
        for idx,r,tr in records:
            site=Planes(tr,np.zeros(len(tr),int))
            entry={'index':idx,'id':r['id'],'role':r['role'],'faces':len(tr)}
            cmp=Comparison(site,mesh,tree,mask)
            mx=sh.area(cmp.xy).sum()
            fixed=cmp.exterior_area>1.e-9
            entry['outside_m2']=float(cmp.extent.sum())
            if not fixed.any():
                results[code].append(entry);continue
            # Whole planar intersections within a narrow distance, and an exact clipped 2 mm total.
            la,ha=cmp.extrema(cmp.exterior)
            almost=(la>=-.0004)&(ha<=.0004)
            entry['coincident_m2']=float(cmp.exterior_area[almost].sum())
            entry['fringe_m2_max']=float(cmp.exterior_area[(la<=.002)&(ha>=-.002)].sum())
            entry['height_limits']=[float(la[fixed].min()),float(ha[fixed].max())]
            entry['outside_compared_m2']=float(cmp.exterior_area.sum())
            entry['uncovered_m2']=float(np.maximum(0.,cmp.extent-np.bincount(cmp.si,weights=cmp.exterior_area,minlength=len(site.tri))).sum())
            if entry['fringe_m2_max']>.02:
                below,_,_=cmp.at_most(True,(-.002,.002))
                entry['near_m2']=float((below[1]-below[0]).sum())
            results[code].append(entry)
        if len(results)%10==0:print('checked',len(results),flush=True)
    tab=sorted([(r.get('near_m2',0),c,r) for c,items in results.items() for r in items if r.get('near_m2',0)>.12],key=lambda v:-v[0])
    write(PRE/'场地叠面R09再查.json',dict(method='对脚点及室外地坪候选的朝上面、反向单片和反向闭体，用逐面交集按2毫米高差裁切。轮廓内、竖直面与隐藏件不参与排序。支承实体和缝线接触不可直接删除。',tin=digest(TIN),scene=BASE_SHA,parts=results,near=[(c,r['index'],r['id'],v)for v,c,r in tab]))
    print('components',sum(map(len,results.values())), 'prominent',len(tab))
if __name__=='__main__': check()
