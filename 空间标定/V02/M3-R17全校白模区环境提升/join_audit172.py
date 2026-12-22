"""Independent occupied-space and junction audit of real mesh exports.
All heights are scene elevations. No ray is a surveyed height or occupancy claim."""
from phase171 import *
import numpy as np,hashlib,sys,time,math,os,csv
from collections import Counter,defaultdict
from functools import lru_cache
from scipy.spatial import cKDTree
import shapely as sh
from shapely.geometry import shape,Polygon,LineString,Point,box,mapping
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
sys.path.insert(0,str(ROOT/'全图推进/体量与公共面接合'))
import audit_massing as au
from approach172 import fetch,CONTACT,identity,unit
D=TEMP/'总图签名复读'
MASTER=REV/'南校园_核心连续总图R17.2.blend'
SRC=D/'受检场景.json'
OUT=VER/'总图接地实测'
OUT.mkdir(exist_ok=True,parents=True)
def detail(k):return read(EXPORT/'新增构件'/(k+'.json.gz'))
def wide_table(path,rows):
    assert rows and len(rows[0])
    with path.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def runseq(pts,pitch=.12):
    points=np.asarray(pts)
    n=np.diff(points[:,:2],axis=0);dist=np.linalg.norm(n,axis=1)
    keep=dist>1.e-6
    xy=points[:-1][keep,:2];n=n[keep];dist=dist[keep]
    chain=[];spacing=[];normal=[];index=[];shift=0.
    for i,(a,vec,L)in enumerate(zip(xy,n,dist)):
        t=np.linspace(0.,1.,1+max(1,int(np.ceil(L/pitch))))
        if i!=len(xy)-1:t=t[:-1]
        chain.extend(a+vec*t[:,None]);spacing.extend(shift+L*t)
        normal.extend([[vec[1]/L,-vec[0]/L]]*len(t));index.extend([i]*len(t))
        shift+=L
    return np.array(chain),np.array(normal),np.array(spacing),np.array(index)
class Site:
    def __init__(self):
        self.receipt=read(SRC)
        self.surfaces=self.receipt['fields'];self.checked=set()
        self.blend=self.receipt['scene']
        self.bounds=np.asarray([[r['lo'][:2],r['hi'][:2]]for r in self.surfaces],float)
        self.works=read(CONTACT)
        self.plants=read(D/'植物实位.json.gz')
        self.bodies=read(D/'各栋接点.json.gz')
        self.ids=list(self.plants['roots'])
        self.xyz=np.array([self.plants['roots'][k]['point']for k in self.ids])
        self.tree=cKDTree(self.xyz[:,:2])
        self.input={v['key']:i for i,v in enumerate(self.surfaces)}
        self.labels={r['label']:r for q in self.works['paths'].values()for r in q['paths']}
        self.plans={}
        for stage in ['25','26','27','SC']:
            a,_,_=fetch(stage,only=set(self.bodies))
            self.plans.update({x['label']:x for x in a})
        assert set(self.plans)==set(self.labels),(set(self.plans)^set(self.labels))
        assert self.blend==digest(MASTER) and digest(D/'各栋接点.json.gz')==self.receipt['buildings'] and digest(D/'植物实位.json.gz')==self.receipt['plants']
    @lru_cache(maxsize=9)
    def tile(self,i):
        r=self.surfaces[i]
        key=r['key'];path=D/r['file']
        if i not in self.checked:
            assert digest(path)==r['sha']
            self.checked.add(i)
        with np.load(path)as a:
            tri=a['tri'];face=a['face'];mat=a['mat']
            classes=np.array([au.semantic(key,t)for t in r['slots']]or[au.SITE],'i')
            cat=classes[np.clip(mat,0,len(classes)-1)]
            if key.startswith('R172/APPROACH/'):cat[:]=9
            if key.startswith('R172/ROOT/SOIL/'):cat[:]=8
            fine=a['r172_paver_id'] if 'r172_paver_id' in a.files else np.zeros(len(tri),'i')
            descr=np.c_[np.full(len(face),i,'i'),face,mat,cat,fine]
        return tri,descr,tri[:,:,:2].min(1),tri[:,:,:2].max(1)
    def local(self,bounds,category='all'):
        lo,hi=np.asarray(bounds).reshape(2,2)
        sel=np.nonzero((self.bounds[:,1]>=lo).all(1)&(self.bounds[:,0]<=hi).all(1))[0]
        selected=[];refs=[]
        for i in sel:
            key=self.surfaces[i]['key']
            if category=='paved'and not key.startswith('R172/APPROACH/'):continue
            if category=='before'and key.startswith('R172/'):continue
            if category=='ground'and key.startswith('R172/APPROACH/'):continue
            tri,desc,mn,mx=self.tile(int(i))
            idx=np.flatnonzero((mx>=lo).all(1)&(mn<=hi).all(1))
            if len(idx):selected.append(tri[idx]);refs.append(desc[idx])
        return au.TriangleField(np.concatenate(selected)if selected else np.empty((0,3,3)),np.concatenate(refs)if refs else np.empty((0,5),'i'))
    def fields(self,allpts,pad=.25,mode='all'):
        xy=np.asarray(allpts).reshape(-1,2)
        return self.local([xy.min(0)-pad,xy.max(0)+pad],mode)
def resolved(site,path):
    i=site.input['R172/APPROACH/'+path]
    tr,ds,_,_=site.tile(i)
    # The solid bedding and the wearing surface are checked separately, over their full real cut shape.
    surface=au.TriangleField(tr,ds)
    base=site.local(site.surfaces[i]['lo'][:2]+site.surfaces[i]['hi'][:2],'before')
    p=surface.tri;avg=p.mean(1)
    height,n=base.hit(avg[:,:2])
    real=avg[:,2]-height
    edges=surface.values[:,4]==0
    is_block=~edges
    soil_ok=np.isfinite(real)
    off=soil_ok&((real<.0027)|(real>.0195))
    t=surface.tri[:,:,:2]
    areas=np.abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,2,0]-t[:,0,0])*(t[:,1,1]-t[:,0,1]))*.5
    h_blind=~soil_ok
    original=shape(site.works['paths'][path]['geometry'])
    min_map=np.nanmin(real)if np.any(soil_ok)else None
    return dict(code=path,centre_count=int(len(avg)),body_samples=int(edges.sum()),blocks=int(len(np.unique(ds[ds[:,4]>0,4]))),
        base_xy=float(areas[edges].sum()),course_xy=float(areas[is_block].sum()),design=original.area,effective=round(float(areas[edges].sum()/original.area),6),
        bedding_min_m=min_map,wear_peak_m=float(np.nanmax(real)),cover_unknown=int(h_blind.sum()),unknown_m2=float(areas[h_blind].sum()),off_range=int(off.sum()),off_m2=float(areas[off].sum()),
        examples=[dict(xyz=avg[i],tile=int(n[i]),delta=float(real[i])if soil_ok[i]else None) for i in np.flatnonzero(off|h_blind)[:6]])
def approach(site,p):
    k=p['code'];label=p['label'];base=site.labels[label];lab=p['points']
    xy,normal,station,seg=runseq(lab,.116)
    beams=np.asarray([-.41,-.25,0.,.25,.41])
    # Keep the sample fan inside each actual throat (the narrowest is about 1.18 m).
    grid=xy[:,None]+beams[None,:,None]*normal[:,None]
    land=site.fields(grid);before=site.fields(grid,mode='before')
    walk,face=land.hit(grid.reshape(-1,2));walk=walk.reshape(len(xy),-1);face=face.reshape(walk.shape)
    z0,ori=before.hit(grid.reshape(-1,2));z0=z0.reshape(walk.shape)
    cats=land.values[face,3];cats[face<0]=-1
    drop=np.nan_to_num(abs(np.diff(walk,axis=0)),nan=2)
    gap=walk-z0
    hidden=~np.isfinite(walk);service=(cats==au.HARD)|(cats==9)
    missing=~service
    gaps=~np.isfinite(z0)
    tree_distance,tree_idx=site.tree.query(xy,k=1)
    closest=int(np.argmin(tree_distance))
    comp=np.column_stack([station,xy,z0[:,2],walk[:,2],np.round(cats[:,2]),tree_distance])
    flagged=[]
    for i,j in np.argwhere(missing|hidden)[:12]:
        flagged.append(dict(m=float(station[i]),beam=float(beams[j]),xyz=[*grid[i,j],None if hidden[i,j]else float(walk[i,j])],
            key=site.surfaces[land.values[face[i,j],0]]['key']if face[i,j]>=0 else 'NO_SUPPORT',cat=int(cats[i,j])))
    # Annotate the last 10 cm by its actual cross-section, preserve the authored rise.
    centre_delta=walk[-1,2]-base['z'][-1]
    src=detail(k)['contact']
    target=src
    if k=='000039'or k=='SCX339':
        target=src['west_entry']if label.endswith('-W')else src
    elif src.get('paths'):
        target=next((x for x in src['paths']if label==k+'-'+x['id']),src)
    toe=target.get('first_step')or[]
    rise=None
    if toe and isinstance(toe,list)and isinstance(toe[0],dict)and 'top'in toe[0]and 'bottom'in toe[0]:
        pts=np.array([x0['bottom']for x0 in toe]);z,fi=land.hit(pts[:,:2]);diff=np.array([x0['top'][2]for x0 in toe])-z
        if np.isfinite(diff).any():rise=[float(np.nanmin(diff)),float(np.nanmax(diff))]
    return dict(label=label,code=k,length=float(station[-1]),nodes=len(xy),samples=walk.size,
        unsupported=int(np.count_nonzero(hidden)),bare_center=int(missing[:,2].sum()),bare_side=int(missing[:,[0,1,3,4]].sum()),before_missing=int(gaps.sum()),
        most_z_jump_m=float(np.max(drop[:,2])),peak_side_step_m=float(np.max(drop)),nearest_trunk=site.ids[int(tree_idx[closest])],trunk_m=round(float(tree_distance[closest]),4),
        last_joint_m=None if not np.isfinite(centre_delta)else round(float(centre_delta),6),first_rise_m=rise,first_source=int(cats[0,2]),max_base_slope=base['max_slope'],flags=flagged,
        log=[[round(float(y),5) if np.isfinite(y)else None for y in v]for v in comp])
def body(site,k,pitch=.235):
    data=site.bodies[k];f=D/data['file'];assert digest(f)==data['sha']
    with np.load(f)as a:t=a['tri'];own=a['owner']
    item=data['item'];roles=np.asarray([r['role']for r in item])
    hz=np.ptp(t[:,:,2],axis=1)<.006
    slab=hz&np.isin(roles[own],['slab','floor','floor_finish','sport_floor','level_floor','ground_floor'])
    plinth=np.isin(roles[own],['plinth','foundation','stair','landing','step','column','wall','site','load_bearing_wall'])
    desc=detail(k)['model'];levels=[]
    mark=np.mean(t[:,:,2],axis=1)
    # Filter out rails and moulding fragments by projected area. Use either winding of a genuine floor skin.
    for rec in desc['levels']:
        z=rec['floor_z_m']
        if z>data['level']+.36:continue
        include=slab&(abs(mark-z)<=.045)
        if not include.any():continue
        p=sh.polygons(t[include,:,:2].astype('d'))
        p=p[sh.area(p)>.0002];pg=sh.union_all(p,grid_size=.00025)
        if pg.area<.05:continue
        interior=pg.buffer(-.18)
        if interior.is_empty:interior=pg.buffer(-.035)
        l,b,h,d=pg.bounds
        coords=np.array(np.meshgrid(np.arange(l+.125,h,pitch),np.arange(b+.125,d,pitch))).reshape(2,-1).T
        inside=sh.contains_xy(interior,coords[:,0],coords[:,1])
        pt=coords[inside];surface=site.local(pg.buffer(.22).bounds)
        elevation,idx=surface.hit(pt)
        good=np.isfinite(elevation)
        warn=good&(elevation>z+.03)
        if good.any():peak=float(np.nanmax(elevation)-z)
        else:peak=None
        levels.append(dict(level=rec['id'],floor=float(z),projected=float(pg.area),area=interior.area,n=len(pt),
            above=int(warn.sum()),registered_support=int(good.sum()),peak=peak,
            samples=[[round(float(c),5)for c in [*pt[i],elevation[i],z]]for i in np.where(warn)[0][:8]]))
    # Check the geometry of the approach after linking. Heights may include steps.
    pts=np.asarray([t['xyz']for t in desc['site_contacts']],float)
    lower=site.fields(pts[:,:2])
    h,u=lower.hit(pts[:,:2])
    diff=pts[:,2]-h
    examples=[]
    for j in np.argsort(abs(diff)*-1.)[:4]:
        examples.append(dict(name=desc['site_contacts'][j]['id'],anchor=pts[j],ground=float(h[j])if np.isfinite(h[j])else None))
    return dict(code=k,rooms=len(desc['rooms']),items=len(item),native_triangles=len(t),slab_faces=int(slab.sum()),lower=levels,
         contact_deltas_max=float(np.nanmax(abs(diff)))if np.isfinite(diff).any()else None,examples=examples,
         route_data=len(desc['paths']),primary_elevation=data['level'])
def green(site):
    controls=read(EXPORT/'构件定位/林缘实体树与根脚.json.gz');names=site.ids;rows=controls['rows']
    shifts=controls.get('environment_growth',{}).get('shift_with_grade',[])
    previous=controls['edits']['provenance'];alloff=set(previous['old_exclusions'])|{i['tree']for i in previous['blocked']}
    points=site.plants['roots'];active_shifts=[r for r in shifts if r['id']in points]
    pt=np.array([points[x['id']]['point']for x in active_shifts])
    field=site.fields(pt[:,:2],mode='before');h,own=field.hit(pt[:,:2])
    err=np.abs(h-pt[:,2]);miss=[]
    for i,e in enumerate(err):
        if not np.isfinite(e)or e>.03:miss.append(dict(id=active_shifts[i]['id'],point=pt[i],gap=float(e)if np.isfinite(e)else None))
    wlk=sh.union_all([shape(v['geometry'])for v in site.works['paths'].values()],grid_size=.0001)
    xy=site.xyz[:,:2];hit=np.flatnonzero(sh.contains_xy(wlk,xy[:,0],xy[:,1]))
    codes=read(PLAN/'楼前铺地实图约束.json')['actual_mask']
    collide={}
    for k,g in codes.items():
        local=np.flatnonzero(sh.contains_xy(shape(g),xy[:,0],xy[:,1]))
        if len(local):collide[k]=[names[j]for j in local]
    proposals=[p['id']for p in rows]
    ghosts=sorted(alloff.intersection(names))
    low=[];total=0
    for rec in site.plants['low_growth']:
        xy=np.array(rec['verts'])[:,:2];total+=len(xy)
        inside=np.flatnonzero(sh.contains_xy(wlk,xy[:,0],xy[:,1]))
        if len(inside):low.extend([dict(type=rec['control'],location=l)for l in xy[inside][:6]])
    return dict(available=len(points),duplicate=site.plants['duplicate'][:8],held_active=ghosts,added=len(proposals),
        absent_new=sorted(set(proposals)-set(names)),shifted=len(active_shifts),grade_missing=miss,raw_shift_errors=err[np.isfinite(err)].tolist(),
        trunk_over_entrance=[names[j]for j in hit],wall=collide,low=total,low_conflicts=low)
def run():
    site=Site();t=time.monotonic()
    stairs=[];seats=[];prisms=[]
    for k in site.bodies:
        data=body(site,k)
        seats.append(data)
        print('body',k,[(r['level'],r['n'],r['above'],round(r['peak'],3)if r['peak']!=None else '-')for r in data['lower']],flush=True)
    for k in site.works['paths']:
        record=resolved(site,k);prisms.append(record)
        print('wearing',k,record['effective'],record['off_range'],round(record['off_m2'],4),flush=True)
    for k,p in site.plans.items():
        a=approach(site,p);stairs.append(a)
        print('gate',k,a['unsupported'],a['bare_center'],a['bare_side'],round(a['most_z_jump_m'],3),a['last_joint_m'],a['trunk_m'],flush=True)
    grove=green(site)
    keys=['label','length','nodes','samples','unsupported','bare_center','bare_side','max_base_slope','most_z_jump_m','peak_side_step_m','trunk_m','last_joint_m']
    wide_table(OUT/'进门和两侧步带.csv',[{q:r[q]for q in keys}for r in stairs])
    write(OUT/'入口纵断五条采样线.json.gz',dict(terrain=site.blend,source=digest(CONTACT),
        units='m',columns=['里程','X','Y','原位公共面','步行面','表面类别','最近树干距离'],positions='纵距至多 0.116 m，横向中心及两侧±0.25、±0.41 m。',paths=stairs))
    write(OUT/'实际楼板与道路表面逐项.json',dict(source=site.blend,lower_floors=seats,slabs=prisms,green=grove))
    summary=dict(stage=site.blend,parts=len(seats),route_count=len(stairs),unique_ribbons=len(prisms),low_points=sum(r['n']for b in seats for r in b['lower']),upper_hits=sum(r['above']for b in seats for r in b['lower']),
                paths_points=sum(r['samples']for r in stairs),no_face=sum(r['unsupported']for r in stairs),
                missing_surface_centre=sum(r['bare_center']for r in stairs),missing_sides=sum(r['bare_side']for r in stairs),missing_slabs=[r['code']for r in seats if not r['lower']],
                largest_step=max(r['most_z_jump_m'] for r in stairs),min_clearance=min(r['trunk_m']for r in stairs),
                controls=sum(h['centre_count']for h in prisms),off_bedding=sum(h['off_range']for h in prisms),
                height_unknown=sum(h['cover_unknown']for h in prisms),new_ribbon_projection=sum(h['base_xy']for h in prisms),roof_and_plan='按保存楼面内缩 0.18 米后等距取样，未将露台或未知地坪冒充室内。',green=grove)
    summary['passed']=not any([summary[k]for k in ['upper_hits','no_face','missing_surface_centre','missing_slabs','missing_sides','off_bedding','height_unknown']]+[grove[k]for k in ['grade_missing','trunk_over_entrance','wall','held_active','absent_new','low_conflicts']])
    write(OUT/'接地实测摘要.json',summary)
    print('status',summary['passed'],str({k:v for k,v in summary.items()if k!='green'})[:640],flush=True)
    print('green',str({k:v for k,v in grove.items()if k!='raw_shift_errors'})[:550],round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':run()
