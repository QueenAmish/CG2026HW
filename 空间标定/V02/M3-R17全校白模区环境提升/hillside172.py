"""Grade two more locations inside the same projected TIN. The user-facing terrain, paving,
plant anchors and diagnostic samples share these micro-triangles."""
from apron340_172 import *
from shapely.geometry import Polygon,mapping
from shapely.affinity import affine_transform
SIDES=PLAN/'329坡脚连续过渡.npz'
SLOPES=VER/'338庭院与329转角复验.json'
SOUTH=read(DIR['000046']/'院台外廓与南坡控制.json')
NORTH=read(DIR['000100']/'contacts_R172.json')
base=np.asarray(SOUTH['edge_samples'][30]['edge_xyz'])[:2];normal=np.array(SOUTH['join_normal'])[:2]
axis=np.array([[-normal[1],normal[0]],normal])
PIVOT=np.array(NORTH['toe_left_center_right_xyz'])
END=PIVOT[1,:2];TAN=unit(PIVOT[2,:2]-PIVOT[0,:2])
OUT=unit(np.asarray(NORTH['existing_ground_only_xyz'][-2])[:2]-END)
RY=np.asarray([TAN,OUT])
def patch(case):
    if case=='338':
        # The south terrace is at 24.573. Preserve more masonry exposure near the falling west side.
        # Keep a return at the back under the paved front, below the topping and clear of floor 1.
        frame=axis;zero=base;rect=[[-17.8,-2.1],[16.75,-2.1],[16.75,17.3],[-17.8,17.3]]
        primary=np.asarray([z['edge_xyz'][:2]for z in SOUTH['edge_samples']])
        lines=[LineString(primary)]
        def corr(v):
            x,y=((v[:,:2]-base)@axis.T).T
            incline=np.clip((-x-2.7)/6.15,0,1)
            target=SOUTH['court_z']-.064-.0135*np.maximum(0,y)-1.01*incline**1.72-.16*smooth((x-6.)/4.1)
            weight=smooth((x+17.5)/9.1)*smooth((16.48-x)/7.55)
            f=np.clip(y/16.78,0.,1.)
            rr=.12
            blend=np.where(f<rr,f*f/(2*rr),np.where(f>1.-rr,1.-rr-(1.-f)**2/(2*rr),f-rr*.5))/(1-rr)
            weight*=smooth((y+1.97)/1.89)*(1.-blend)
            return (target-v[:,2])*weight
    else:
        frame=RY;zero=END;rect=[[-3.14,-.6],[5.95,-.6],[5.95,4.55],[-3.14,4.55]]
        lines=[LineString(PIVOT[:,:2]).segmentize(.033)]
        pitch=float((PIVOT[2,2]-PIVOT[0,2])/np.linalg.norm(PIVOT[2,:2]-PIVOT[0,:2]))
        def corr(v):
            x,y=((v[:,:2]-zero)@frame.T).T
            # Follow the last turn, retaining the transverse fall of the real stair toe.
            target=PIVOT[1,2]+pitch*x+.074*np.maximum(0,y)+.084*np.maximum(-x-.32,0.)*smooth(y/.84)
            weight=smooth((x+3.)/2.)*smooth((5.8-x)/3.34)*smooth((4.35-y)/3.02)
            return np.where(y<.00008,0.,np.clip(target-v[:,2],-.22,.10)*weight)
    return Polygon(np.asarray(rect)@frame+zero),lines,corr
def xy_area(p):
    return float(np.linalg.norm(np.cross(p[1]-p[0],p[2]-p[0]))*.5)
def create(case,source):
    bound,lines,bend=patch(case)
    tile=source.near(bound.buffer(1.25).bounds)
    ids=tile.index.query(bound,predicate='intersects')
    self_ids=ids[tile.values[ids,-1]==au.SOFT]
    blockids=ids[tile.values[ids,-1]!=au.SOFT]
    exclude=[*list(tile.polygons[blockids])]
    for f in OVER.glob('*.geojson'):
        for g in read(f)['features']:
            if g['properties']['use']=='exclusion'and g['properties']['code']not in ('000046','000100'):
                if shape(g['geometry']).distance(bound)<2.2:exclude.append(shape(g['geometry']))
    guard=sh.union_all(exclude,grid_size=.00002)
    locked=read(CAVITY)['changes']
    no_touch={}
    for k,n in locked.items():
        with np.load(PLAN/n['file'])as z:no_touch[n['field_index']]=set(z['original_faces'].tolist())
    table=[];prev=[];ix=[];moved=[];oldrow=[];log=[]
    for i in self_ids:
        face=tile.tri[i];poly=tile.polygons[i]
        if poly.area<.000005:continue
        space=.406 if case=='338'else .137
        l,b,h,t=poly.intersection(bound).bounds
        grid=np.array(np.meshgrid(np.arange(l+space*.43,h,space),np.arange(b+space*.42,t,space))).reshape(2,-1).T
        grid=grid[sh.contains_xy(poly,grid[:,0],grid[:,1])]
        edges=[]
        for p,q in zip(face,np.roll(face,-1,axis=0)):
            n=max(1,int(math.ceil(np.linalg.norm(p[:2]-q[:2])/space)))
            edges.extend([p[:2]+(q[:2]-p[:2])*j/n for j in range(n)])
        extra=[sh.get_coordinates(line.intersection(poly))for line in lines if line.intersects(poly)]
        xy=np.unique(np.round(np.vstack([grid,edges,*extra]),9),axis=0)
        z=pred(tile,i,xy)
        p=np.c_[xy,z];dz=bend(p)
        if not guard.is_empty:dz*=smooth((inward(guard,xy)-.03)/1.62)
        if np.max(abs(dz))<.00005:continue
        idx,slot,code,face_id,label=tile.values[i]
        if face_id in no_touch.get(idx,set()):
            log.append((int(idx),int(face_id),float(np.max(abs(dz)))))
        topo=Delaunay(xy,qhull_options='Qbb Qc Qz Q12').simplices if len(xy)>3 else np.array([[0,1,2]])
        t1=p[topo]
        up=area(t1)
        topo=topo[abs(up)>6.e-8];invert=area(p[topo])<0
        topo[invert]=topo[invert,::-1]
        if not len(topo):continue
        shape0=p[topo];slab=p.copy();slab[:,2]+=dz
        assert abs(area(shape0).sum()-poly.area)<.00021
        table.extend(slab[topo]);moved.extend(dz[topo]);ix.extend([len(prev)]*len(topo));oldrow.extend([tile.values[i]]*len(topo))
        prev.append(face)
    print('area',case,len(prev),len(table),'locked',len(log),sorted(log,key=lambda t:-t[-1])[:4],flush=True)
    # bake_join partitions common triangles by the actual chamber walls, retaining all basement pieces.
    arr=np.asarray(table)
    original=np.asarray(prev);delta=np.asarray(moved);orig_index=np.asarray(ix,'i');raw_values=np.asarray(oldrow,'i')
    totals=area(arr)
    grad=au.TriangleField(arr,raw_values);controls=[]
    if case=='338':
        for offset in [-8.756,-5.,.0,5.,8.756]:
            s=np.arange(0.,17.51,.1)
            axisline=base+axis[0]*offset+axis[1]*s[:,None]
            h0,_=tile.hit(axisline);h1,_=grad.hit(axisline);h1=np.where(np.isfinite(h1),h1,h0)
            controls.append(dict(section=offset,before_m=h0[0],after_m=h1[0],exposed_m=SOUTH['court_z']-h1[0],
                  maximum_longitudinal_slope=float(np.max(abs(np.gradient(h1,s)))),paired=np.c_[s,h0,h1]))
        print('abut',[(r['section'],round(r['exposed_m'],3),round(r['maximum_longitudinal_slope'],3))for r in controls],flush=True)
        assert all(0.022<r['exposed_m']<1.44 for r in controls)
    else:
        way=LineString(np.array(NORTH['existing_ground_only_xyz'])[:,:2])
        st=np.linspace(max(0.,way.length-5.5),way.length,152);xy=sh.get_coordinates(sh.line_interpolate_point(way,st))
        z0,_=tile.hit(xy);z1,_=grad.hit(xy);z1=np.where(np.isfinite(z1),z1,z0)
        toe,_=grad.hit(PIVOT[:,:2]);toe=np.where(np.isfinite(toe),toe,PIVOT[:,2])
        controls.append(dict(section='last_bend',from_peak=float(np.max(abs(np.diff(z0)/np.diff(st)))),
                   to_peak=float(np.max(abs(np.diff(z1)/np.diff(st)))),toe_discrepancy=float(np.max(abs(toe-PIVOT[:,2]))),
                   paired=np.c_[st,z0,z1]))
        print('toe',controls[0]['from_peak'],controls[0]['to_peak'],controls[0]['toe_discrepancy'])
        assert controls[0]['toe_discrepancy']<.001
    result=dict(key=case,original=len(original),new=len(arr),cut_m3=float(np.sum(totals*np.maximum(0,-delta).mean(1))),
         fill_m3=float(np.sum(totals*np.maximum(0,delta).mean(1))),correction_m=[delta.min(),delta.max()],
         domain=mapping(bound),sections=controls,protected_faces=log,
         explanation='模型原位显示挖填，非实测、非工程量预测。保留院台、墙芯和既有路。')
    return original,arr,raw_values,orig_index,result
def add():
    source=au.PublicField()
    data=[create(case,source)for case in ('338','329')]
    raw=np.concatenate([d[0]for d in data]);new=np.concatenate([d[1]for d in data]);vals=np.concatenate([d[2]for d in data])
    links=np.r_[data[0][3],data[1][3]+len(data[0][0])]
    np.savez_compressed(SIDES,raw=raw,new=new,source_triangle=links,values=vals)
    old=np.load(ALPHA/'现行实例树位.npz')
    xy=old['plants'][:,:3]
    top,ids=au.TriangleField(new).hit(xy[:,:2])
    moves=[dict(id=old['id'][i].item(),xyz=xy[i],proposed=float(top[i]),dz=float(top[i]-xy[i,2]))for i in np.where(np.isfinite(top)&(abs(top-xy[:,2])>.0005))[0]]
    meta=dict(notes=[v[-1]for v in data],plan_sha=digest(SIDES),changes=moves)
    write(SLOPES,meta)
    print('quantity',[(round(s['cut_m3'],2),round(s['fill_m3'],2))for s in meta['notes']],'roots',len(moves),flush=True)
class AllGround(Graded):
    @lru_cache(maxsize=8)
    def tile(self,index):
        original=super().tile(index)
        old,labels,lo,hi=original
        with np.load(SIDES)as f:
            vals=f['values'];ix=vals[:,0]==index
            if not ix.any():return original
            vals=vals[ix];new=f['new'][ix]
        unique=np.unique(vals[:,3]);remove=np.isin(labels[:,3],unique)
        assert np.sum(remove)==len(unique)
        return np.concatenate([old[~remove],new]),np.vstack((labels[~remove],vals)),np.vstack((lo[~remove],new[:,:,:2].min(1))),np.vstack((hi[~remove],new[:,:,:2].max(1)))
def bake_join():
    edits=read(CAVITY);aud=au.PublicField();applied={}
    with np.load(SIDES)as f:
        origins=f['source_triangle'];row=f['values'];source=f['raw'];tri=f['new']
        for index in np.unique(row[:,0]):
            k=aud.objects[index]['key']
            sel=(row[:,0]==index)
            identifiers,first,link=np.unique(origins[sel],return_index=True,return_inverse=True)
            q=edits['changes'].setdefault(k,dict(field_index=int(index),file='B25墙芯'+str(index)+'.npz',area=0,slab_codes=[],returns=0))
            loc=PLAN/q['file']
            if q.get('hillside')==digest(SIDES):continue
            if 'digest'in q:
                assert digest(loc)==q['digest']
                with np.load(loc)as old:data={nm:old[nm].copy()for nm in old.files}
            else:
                data=dict(raw=np.empty((0,3,3)),new=np.empty((0,3,3)),source_triangle=np.empty(0,'i'),owners=np.empty(0,'i'),
                         original_faces=np.empty(0,'i'),walls=np.empty((0,4,3)),wall_owners=[])
            ids=row[sel][first,3];common=np.intersect1d(ids,data['original_faces'])
            fresh=~np.isin(ids,common);names=ids[link]
            start=len(data['raw']);which={int(v):i for i,v in enumerate(data['original_faces'])}
            for j,v in enumerate(ids[fresh]):which[int(v)]=j+start
            newrows=tri[sel];ref=np.asarray([which[int(v)]for v in names],'i')
            if len(common):
                kept=~(np.isin(data['original_faces'][data['source_triangle']],common)&(data['owners']==0))
                for item in ('new','source_triangle','owners'):data[item]=data[item][kept]
                cutting=sh.union_all([shape(v['outline'])for v in edits['parts'].values()])
                ex=np.isin(names,common)
                replacements=[];nr=[]
                for verts,idx in zip(newrows[ex],ref[ex]):
                    poly=Polygon(verts[:,:2])
                    if not poly.intersects(cutting):
                        replacements.append(verts);nr.append(idx)
                    else:
                        x=verts[1:]-verts[0]
                        slope=np.linalg.solve(x[:,:2],x[:,2])
                        for piece in triangulate(poly.difference(cutting)):
                            replacements.append(np.c_[piece,verts[0,2]+(piece-verts[0,:2])@slope]);nr.append(idx)
                newrows=np.concatenate([newrows[~ex],np.asarray(replacements)])
                ref=np.r_[ref[~ex],np.asarray(nr,'i')]
            data['source_triangle']=np.r_[data['source_triangle'],ref]
            data['raw']=np.concatenate([data['raw'],source[identifiers[fresh]]])
            data['new']=np.concatenate([data['new'],newrows])
            data['owners']=np.r_[data['owners'],np.zeros(len(ref),'i')]
            data['original_faces']=np.r_[data['original_faces'],ids[fresh]]
            np.savez_compressed(loc,**data)
            q.update(hillside=digest(SIDES),digest=digest(loc),old=len(data['raw']),new=len(data['new']))
    write(CAVITY,edits)
if __name__=='__main__':add()
