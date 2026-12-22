"""Directional crown clearances and actual-geometry keep-outs. A biased separation
model for display, never an assertion about the species or physical location of a specimen."""
from grow172 import *
from approach172 import unit
from shapely.geometry import Polygon,mapping
from shapely.ops import nearest_points
TARGETS=PLAN/'实楼树冠避让172.json'
OVER=DEV/'庭院环境候选'
OVER.mkdir(exist_ok=True)
def main():
    index=read(DEV/'实际建筑与母地形.json')['buildings']
    lots={i:shape(r['shape']).buffer(.10)for i,r in index.items()}
    for f in OVER.glob('*.geojson'):
        d=read(f)
        for feat in d['features']:
            code=feat['properties']['code']
            if feat['properties']['use']=='building':lots[code]=shape(feat['geometry'])
    contact=read(CONTACT)
    free=shape(contact['protection']['shape'])
    ground=sh.union_all([shape(x['geometry'])for x in contact['paths'].values()])
    ids=list(lots);polys=np.asarray(list(lots.values()),object)
    bank=sh.STRtree(polys)
    tr=np.load(ALPHA/'现行实例树位.npz')
    raw={i['tree']for i in read(DEV/'树脚与实楼交叠.json')['offending']}
    plants=tr['plants'];names=tr['id'].tolist();forms=tr['form'].tolist()
    shifts={};candidates=[];hits=[];exclude=[]
    protected={r['id']for r in read(HIGH/'补录01/SCX339_一九一五原附小/五处近树复核与备选.json')['trees']}
    protected.update(['R17_CHM_FILL_0540_1131','R17_CHM_20031'])
    from garden_places172 import dated_positions
    protected.update(dated_positions())
    coords=sh.points(plants[:,:2]);close,distances=bank.query_nearest(coords,return_distance=True,all_matches=False)
    for j0,ix,d in zip(close[0],close[1],distances):
        j=int(j0);key=names[j];form=forms[j];k=ids[ix]
        p=plants[j];x,y,z,r,h,dx,dy=p
        if key in raw or 'palm'in form:continue
        if not key.startswith('R17_CHM_'):continue
        pt=coords[j];g=polys[ix]
        road=ground.distance(pt);gate=free.distance(pt)
        if d<.37 or road<max(.52,.064*r+.26) or key in protected:
            hits.append(dict(tree=key,code=k,form=form,point=p,standoff=float(d),to_road=float(road),
                        reason='rechecked_entry_or_frontage',cause='inferred_tree_review'if key in protected else 'trunk'if d<.37 else'path'))
            continue
        # Taper only the normal direction toward masonry. Tangential reach remains generous.
        close_core=(97.<x<459. and 116<y<330)
        hard=1.43 if close_core else 1.18
        if d>hard*r+.69:continue
        local=nearest_points(pt,g)[1];away=unit(np.array([x,y])-np.array(local.coords[0]))
        desired=hard*r+.42
        overshoot=max(0.,desired-d)
        if overshoot<.32:continue
        tilt=min(.195 if close_core else .14,overshoot/max(3.,h*.8)*.56)
        reach=d+math.sin(tilt)*h*.52-.49
        alpha=np.clip(reach/max(1.,hard*r),.295,.992)
        if alpha<.44 and d<=.68:exclude.append(key)
        yaw=math.atan2(away[1],away[0])+math.sin(j*181.1)*.042
        tangential=1. if alpha>.72 else np.clip(alpha+.34,.65,.96)
        shifts[key]=dict(point=p,from_code=k,turn=yaw,tilt=tilt,weight=float(alpha),side=float(tangential),
                           height=.90+min(1.,alpha+.16)*.1,may_overhang=bool(d<r),d=float(d),fixed_origin=True)
    print('affected',len(shifts),'close',len(exclude),'new removals',len(hits),Counter(r['cause']for r in hits))
    print('ten',[(i,k['from_code'],round(k['d'],1),round(k['weight'],2))for i,k in shifts.items()if i in ['R17_CHM_FILL_0417_1284','R17_CHM_FILL_0501_1248','R17_CHM_FILL_0453_1278','R17_CHM_19619','R17_CHM_FILL_0453_1446','R17_CHM_FILL_0459_1455','R17_CHM_22056','R17_CHM_21453','R17_CHM_FILL_0486_1500','R17_CHM_FILL_0498_1506']])
    write(TARGETS,dict(parent=LOCK,old_exclusions=sorted(raw),adjust=shifts,blocked=hits,needs_check=exclude,
          check_scope='合成树群参数按最近墙线、透光和人行余量调整。保持原树脚和竖向基准，非逐枝测绘。'))
if __name__=='__main__':main()
