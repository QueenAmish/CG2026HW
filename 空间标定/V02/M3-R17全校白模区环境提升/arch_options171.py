"""Only evaluate gate canopy placement within observed planting and outside public passage."""
from phase171 import *
import shapely as sh,numpy as np
from shapely.geometry import Point,shape
from scipy.spatial import cKDTree
def options():
    d=read(ROOT/'园林/北门校外林团/广场林团保存网格根位.json')
    p=read(ROOT/'园林/北门校外林团/广场林团原位候选.json')
    shrubs=shape(p['plant_plan']);roads=shape(p['pedestrian_plan'])
    base=d['trees'];target=next(row for row in base if row['id'].endswith('/145'))
    fixed=[q['x_y_z_m'][:2]for q in base if q['id']!=target['id']]
    fixed+=[q[:2]for q in d['preserved_city_trees'].values()]
    T=cKDTree(fixed)
    block=read(VER/'北门石柱与树冠初复核.json')
    posts=np.array([v[1:] for v in block['footprints']]);minxy=posts[:,:,:2].min((0,1));maxxy=posts[:,:,:2].max((0,1))
    group=sh.convex_hull(sh.multipoints(posts[:,:,:2].reshape(-1,2)))
    edge=shrubs.buffer(-.61).difference(roads.buffer(.74)).difference(group.buffer(6.7))
    x,y=np.meshgrid(np.arange(198.,217.,.154),np.arange(696.,719.1,.154))
    P=np.c_[x.ravel(),y.ravel()];P=P[sh.contains_xy(edge,P[:,0],P[:,1])]
    v=T.query(P)[0]
    candidates=[]
    for t in P[np.argsort(np.linalg.norm(P-np.array(target['x_y_z_m'][:2]),axis=1)-np.minimum(v,5.1)*.46)]:
        if T.query(t)[0]<4.8 or any(np.linalg.norm(t-p['xy'])<.68 for p in candidates):continue
        candidates.append(dict(xy=t,prior_separation_m=T.query(t)[0],stone_clear_m=Point(t).distance(group),walk_m=Point(t).distance(roads)))
        if len(candidates)>=38:break
    print('options',len(candidates),str(candidates[:2])[:320])
    write(PLAN/'北门六柱树位避让候选.json',dict(prior=target,candidates=candidates))
if __name__=='__main__':options()
