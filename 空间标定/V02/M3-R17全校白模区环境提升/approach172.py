"""Native edge grading, paving joints and basement withdrawals for the current building batch.
Clip every slab to signed triangles. The pedestrian apron is not an independent local datum."""
from rim172 import *
from contact_exact172 import pieces,pred
from shapely.geometry.polygon import orient
from shapely.geometry import LineString,MultiLineString,mapping
from shapely.ops import nearest_points
from collections import defaultdict,Counter
from scipy.spatial import cKDTree
import time
ALPHA=DEV/'乔冠与场地过渡'
BASE_SHA172='c4b94579b9784eac37472f2b892675225e6c5847e12c434da4463656b55af8cd'
CONTACT=PLAN/'入户全图接合172.json'
PACK=PLAN/'入户全图接合172.npz'
GATES=PLAN/'入户地被退出172.npz'
CAVITY=PLAN/'入户地下室让位172.json'
MATERIALS=['座浆','边石','浅花岗石','暖色花岗石','旧麻石','灰麻石','亚光透水红砖','灰褐砖','素水泥','水磨面','石缝']
def number(k):return 900339 if k=='SCX339' else int(k)
def identity(k):return ('SYSU-SC-CANDIDATE-PART-' if k=='SCX339'else 'SYSU-SC-DRAFT-PART-')+k
def unit(d):return d/max(np.linalg.norm(d),1e-10)
def trace(seed):
    k=seed['code'];p=seed['points'];c=seed['widths']
    rope=[];n=[]
    for idx,(a,b)in enumerate(zip(p,p[1:])):
        u=unit(b-a)
        if np.linalg.norm(b-a)<.03:continue
        v=np.array([-u[1],u[0]])
        e=idx==len(p)-2
        s=a-u*(.003 if idx else 0.)
        last=b+u*(.023 if e else .003)
        start=c[idx]/2;end=c[idx+1]/2
        left=last+v*end;right=last-v*end
        if e and seed.get('edges')is not None:
            sides=np.asarray(seed['edges'])[:,:2]
            if np.dot(sides[0]-b,v)<0:sides=sides[::-1]
            assert np.linalg.norm(sides.mean(0)-b)<.094,(k,sides,b)
            left,right=[q+u*.024 for q in sides]
        f=Polygon([s+v*start,s-v*start,right,left])
        assert f.is_valid,(k,idx)
        rope.append(f)
        if not e:rope.append(Point(b).buffer(end,quad_segs=18))
    # Continuous fillet in plan for internal bends. Keep the original cut line of the treads.
    shape=sh.union_all(rope,grid_size=.00004)
    bend=shape.buffer(.255,quad_segs=9).buffer(-.255,quad_segs=9)
    return bend.simplify(.002)
def public_alignment(k,label,pts,widths,edges):
    """Preserve both anchors. The apron tangent at a compound stair is normal to its real nosing."""
    pts=np.asarray(pts,float);widths=list(widths)
    if k=='000087':
        v=unit(np.asarray(edges[1])[:2]-np.asarray(edges[0])[:2])
        to=np.array([v[1],-v[0]])
        if np.dot(to,pts[-1,:2]-pts[-2,:2])<0:to=-to
        near=1.57 if label=='N' else 1.89
        mid=pts[-1].copy();mid[:2]-=near*to
        mid[2]=pts[-1,2]+(pts[-2,2]-pts[-1,2])*min(.92,near/np.linalg.norm(pts[-1,:2]-pts[-2,:2]))
        pts=np.insert(pts,len(pts)-1,mid,axis=0)
        widths.insert(len(widths)-1,widths[-1])
    if k=='000045'and label=='N':
        # The west end of the historic long granite flight protrudes beyond the path chord.
        # Swing the outer strip north of the corner, then meet the existing riser head-on.
        ids=np.asarray([[123.478,191.048],[125.602,191.424],[127.151,191.365],[130.478,190.718]])
        ref=np.column_stack((ids,np.interp(ids[:,0],pts[1:-1,0],pts[1:-1,2])))
        pts=np.vstack((pts[:2],ref,pts[-2:]))
        widths=[widths[0]]*len(pts)
    return pts,widths
def fetch(batch='25',only=None):
    result=[];cuts={};sign={}
    official={r['part_id'][-6:]:(HIGH/r['directory']).resolve() for r in read(LEDGER)['parts']if r.get('batch')==batch}
    pool=sorted((HIGH/('批次'+batch)).glob('*/contacts_R172.json'))
    if batch=='SC':
        pool=[HIGH/'补录01/SCX339_一九一五原附小/contacts_R172.json']
        official={'SCX339':pool[0].parent.resolve()}
    for f in pool:
        k=f.parent.name[:6]
        if f.parent.resolve()!=official.get(k):continue
        if only and k not in only:continue
        d=read(f)
        assert (d.get('source_sha')or d.get('ground_sha256')or d.get('ground')or d.get('current_public_sha256'))==BASE_SHA172,k
        sign[k]=digest(f)
        def record(id,pts,ws,edges=None):
            pts,ws=public_alignment(k,id,pts,ws,edges)
            row=dict(code=k,label=k+'-'+id,points=pts[:,:2],coords=pts,widths=ws,edges=edges,contact_sha=digest(f))
            row['shape']=trace(row)
            result.append(row)
        if 'existing_ground_only_xyz'in d:
            for each in d.get('paths')or[d]:
                p=each['existing_ground_only_xyz']
                width=each['apron_width_m']
                w=[1.54 if int(k)!=57 else 1.73]*(len(p)-1)
                if int(k)in [56,57]:w[:3]=[1.8,1.8,1.8]
                if int(k)in [87,112]and len(p)>5:w[:6]=[1.75,1.75,1.82,1.8,1.69,1.62]
                record(each.get('id','N'),p,w+[width],np.asarray(each['toe_left_center_right_xyz'])[[0,-1]])
        elif d.get('paths'):
            for path in d['paths']:
                a=path['start_xyz'];b=path['end_xyz']
                if path.get('polyline_xyz'):
                    pts=path['polyline_xyz']
                    first=float(path['start_width_m']);end=float(path['end_width_m'])
                    widths=np.maximum(min(1.53,first),np.interp(np.linspace(0,1,len(pts)),[0.,.31,.71,1.],[first,first if first<2.3 else 2.23,max(1.53,end),end])).tolist()
                    widths[-1]=end
                    if path['id'] in ['W','S-W']:widths[:4]=[2.62,2.42,2.19,1.94]
                    record(path['id'],pts,widths,[path['left_edge_xyz'],path['right_edge_xyz']])
                elif k=='000050'and path['id']=='W':
                    # The inferred palm root just south of the axis is handled by an in-situ detour.
                    # The tree is not surveyed. Keep the full plaza entry and recover the road-side neck.
                    half=np.array(b)-np.array(a);side=unit(np.array(path['left_vector_xy']))
                    pts=[a,np.asarray(a)+half*.26+np.r_[side*.34,0.],np.asarray(a)+half*.54+np.r_[side*.985,0.],np.asarray(a)+half*.78+np.r_[side*.49,0.],b]
                    record(path['id'],pts,[3.0,2.90,2.83,3.33,4.4],[path['left_edge_xyz'],path['right_edge_xyz']])
                else:record(path['id'],[a,b],[path['start_width_m'],path['end_width_m']],[path['left_edge_xyz'],path['right_edge_xyz']])
        elif 'axis'in d:
            pts=[d['road'],*d['turns'],d['axis']]
            widths=[1.78 if k=='000042'else 1.6]*(len(pts)-1)+[d['stair_width_m']]
            record('E'if not 'west_entry'in d else 'S',pts,widths,[d['west'],d['east']])
            if 'west_entry'in d:
                second=d['west_entry']
                pts=[second['road'],*second['turns'],second['axis']]
                record('W',pts,[1.45]*(len(pts)-1)+[second['stair_width_m']],[second['west'],second['east']])
        else:raise ValueError(k)
        cut=f.parent/'地下层墙芯裁地.geojson'
        if cut.is_file():
            for el in read(cut)['features']:
                assert el['properties']['code']==k and k not in cuts
                cuts[k]=(shape(el['geometry']),el['properties'],digest(cut))
    return result,cuts,sign
def triangulate(pg):
    for one in pieces(sh.make_valid(pg)):
        seq=np.array(orient(one,1.).exterior.coords[:-1])
        if len(seq)==3:
            yield seq
        else:
            for v in sh.get_parts(sh.constrained_delaunay_triangles(one)):
                if v.area>1.e-8:yield np.asarray(orient(v,1.).exterior.coords[:-1])
def arrays(pieces_iter):
    return np.asarray(list(pieces_iter),'d').reshape(-1,3,2)
def closer(p):
    u=np.diff(np.asarray(p),axis=0);return np.linalg.norm(u,axis=1)
def tile_mask(field,shape,kind):
    possible=field.index.query(shape,predicate='intersects')
    use=possible[np.isin(field.values[possible,-1],kind)]
    return use
def holes(system,cuts):
    edits={};polys={};upper={}
    for k,(outline,info,signature)in cuts.items():
        assert outline.is_valid
        land=system.near(outline.buffer(.2).bounds)
        tiles=tile_mask(land,outline,[au.SOFT,au.HARD,au.SITE])
        hit=0.;blocks=Counter()
        for vi in tiles:
            tri=land.tri[vi];pg=land.polygons[vi]
            inside=pg.intersection(outline)
            if inside.area<1.e-7:continue
            assert land.values[vi,-1]==au.SOFT,(k,land.values[vi])
            assert tri[:,2].max()<info['upper_z_m']+2.35
            index,slot,code,face,kind=map(int,land.values[vi]);key=system.objects[index]['key']
            item=edits.setdefault(key,dict(field_index=index,selected={},seated_area=0.))
            slotidx=tuple(np.rint(tri.reshape(-1)*1.e5).astype('i8'))
            if slotidx not in item['selected']:
                item['selected'][slotidx]=dict(tri=tri,face=face,material=slot,regions=[],slope=land.slopes[vi])
            item['selected'][slotidx]['regions'].append(k)
            item['seated_area']+=inside.area
            blocks[key]+=1;hit+=inside.area
        assert abs(hit-outline.area)<.00045,(k,hit,outline.area)
        polys[k]=dict(source_sha=signature,outline=mapping(outline),ground_area=hit,count=dict(blocks),info=info)
    instructions={}
    for key,r in edits.items():
        news=[];olds=[];parents=[];faces=[];removed=0.;follow=[]
        segments=[];sidegroups=[]
        for vi,v in enumerate(r['selected'].values()):
            t=v['tri'];pg=Polygon(t[:,:2])
            mask=sh.union_all([cuts[k][0]for k in v['regions']])
            outside=pg.difference(mask);inside=pg.intersection(mask);removed+=inside.area
            v0=t[0]
            def lift(x):return np.concatenate([x,(v0[2]+(x-v0[:2])@v['slope'])[...,None]],axis=-1)
            olds.append(t);faces.append(v['face'])
            for xy in triangulate(outside):
                news.append(lift(xy));parents.append(vi);follow.append(0)
            for k in v['regions']:
                bottom=float(cuts[k][1]['stop_z_m'])-.105
                cavity=pg.intersection(cuts[k][0])
                for xy in triangulate(cavity):
                    news.append(np.c_[xy,np.full(3,bottom)]);parents.append(vi);follow.append(number(k))
                for line in sh.get_parts(pg.intersection(cuts[k][0].boundary)):
                    if line.geom_type!='LineString'or line.length<.0005:continue
                    xy=np.asarray(line.coords);high=lift(xy)
                    for a,b in zip(high,high[1:]):
                        if np.linalg.norm(b[:2]-a[:2])<.0008:continue
                        segments.append([a,b,[b[0],b[1],bottom],[a[0],a[1],bottom]])
                        sidegroups.append(number(k))
        loc=PLAN/('B25墙芯'+str(r['field_index'])+'.npz')
        np.savez_compressed(loc,raw=olds,new=news,source_triangle=parents,owners=follow,original_faces=faces,
                walls=segments,wall_owners=sidegroups)
        instructions[key]=dict(slab_codes=sorted(set(sidegroups)),file=loc.name,area=removed,
          digest=digest(loc),old=len(olds),new=len(news),returns=len(segments),field_index=r['field_index'])
    write(CAVITY,dict(base=BASE_SHA172,parts=polys,changes=instructions))
    print('basement',[(x,v['old'],v['new'],round(v['area'],3))for x,v in instructions.items()],flush=True)
def measured(pg,world):
    # Count joints across all branches once, using one continuous parent surface.
    ids=tile_mask(world,pg,[au.SOFT])
    dry=sh.union_all(world.polygons[ids])
    hard_ids=tile_mask(world,pg,[au.HARD])
    hard=sh.union_all(world.polygons[hard_ids])
    # Share the surveyed edge exactly. Do not open a bare seam by buffering the through road.
    dry=sh.intersection(pg,dry).difference(hard)
    return dry,ids,hard
def bases(s,grid):
    points=[];faces=[];tags=[];parents=[]
    def cap(pts,idx):
        count=len(pts);j=len(points)
        points.extend(pts);faces.append([j,j+1,j+2,-1]);tags.append(idx)
    def panel(piece,slot,raiseby,lower,rowsign):
        hits=grid.index.query(piece,predicate='intersects')
        hits=hits[grid.values[hits,-1]==au.SOFT]
        for iii in hits:
            fg=grid.polygons[iii]
            zpiece=piece.intersection(fg)
            if zpiece.area<.000003:continue
            for tri in triangulate(zpiece):
                ap=np.asarray(pred(grid,iii,tri))
                cap(np.c_[tri,ap+raiseby],slot)
                parents.append([int(grid.values[iii,0]),int(grid.values[iii,3]),rowsign])
            if raiseby<.011:continue
            # Only outer edges of each plate get a physical shoulder return.
            for line in sh.get_parts(fg.intersection(piece.boundary)):
                if line.geom_type!='LineString' or line.length<.002:continue
                xy=np.asarray(line.coords);z=pred(grid,iii,xy)
                for j in range(1,len(xy)):
                    if np.linalg.norm(xy[j]-xy[j-1])<.002:continue
                    i0=len(points)
                    points.extend([[*xy[j-1],z[j-1]+lower],[*xy[j],z[j]+lower],
                                   [*xy[j],z[j]+raiseby],[*xy[j-1],z[j-1]+raiseby]])
                    faces.append([i0,i0+1,i0+2,i0+3]);tags.append(slot)
                    parents.append([int(grid.values[iii,0]),int(grid.values[iii,3]),rowsign])
    panel(s,0,.0043,0.,0)
    return points,faces,tags,parents,panel
def pavers(pg,paths,grid,kind,seed):
    rng=np.random.default_rng(seed);core=pg.buffer(-.129,quad_segs=9)
    hem=pg.difference(core.buffer(.006,quad_segs=9))
    panel_space=core
    pts,faces,tags,parents,make=bases(pg,grid)
    assigned=0;kept=0;edged=0
    available=pg
    for path in sorted(paths,key=lambda q:-LineString(q['points']).length):
        route=LineString(path['points']);own=sh.intersection(available,path['shape'].buffer(.002),grid_size=.00002)
        if own.is_empty:continue
        available=available.difference(path['shape'].buffer(.002))
        last=own
        edges=list(zip(path['points'],path['points'][1:]))
        for i,(a,b)in enumerate(edges):
            d=b-a;span=np.linalg.norm(d);ax=unit(d);left=np.array([-ax[1],ax[0]])
            # Round off the alternating diagonal of a merge by a single coordinated joint plane.
            if i==len(edges)-1:
                take=last
            else:
                after=unit(np.array(edges[i+1][1])-b)
                bisec=unit(ax+after);v=np.array([-bisec[1],bisec[0]])
                upper=b+v*200;lower=b-v*200
                half=Polygon([upper,lower,lower-bisec*300,upper-bisec*300])
                take=last.intersection(half);last=last.difference(half)
            if take.area<.0004:continue
            cen=take.intersection(core);edge=take.intersection(hem)
            X,Y=(sh.get_coordinates(take)-a)@np.array([ax,left]).T[:,0],(sh.get_coordinates(take)-a)@np.array([ax,left]).T[:,1]
            lo,hi=X.min(),X.max();low,high=Y.min(),Y.max()
            def local(x,y):return a+ax*x+left*y
            def cut(x1,y1,x2,y2):
                return Polygon([local(x1,y1),local(x2,y1),local(x2,y2),local(x1,y2)])
            # Longer coping, finer inlaid blocks around older entrances. No duplicate paving at 056/057.
            runs=np.arange(np.floor(lo/.745)*.745,hi,.745)
            for x in runs:
                tile=edge.intersection(cut(x+.0034,low-.04,x+.7416,high+.04))
                if tile.area>.001:
                    for pg1 in pieces(tile):
                        assigned+=1;edged+=1;make(pg1,1,.0172,-.018,assigned)
            length,wid,choices,stagger={'school':(.54,.295,[4,5,5,5,2,2],.5),'home':(.38,.216,[6,6,7,6,7,6,8],.5),
                   'hall':(.66,.43,[2,2,2,3,4,2],.50)}[kind]
            if path['label'].endswith('-N') and kind=='hall':length=.41;wid=.248;choices=[8,8,5,5,9]
            if path['code']=='000045':length=.229;wid=.212;choices=[8,3,3,9,3,9];stagger=0.
            if path['code']=='000039':length=1.051;wid=.69;choices=[5,8,5,9,5];stagger=.5
            nmax=max(abs(low),abs(high))
            for j in range(1+math.floor(2*nmax/wid+1.)):
                st=j-math.ceil(nmax/wid)
                t0=wid*st;row=cen.intersection(cut(lo-.2,t0+.0026,hi+.2,t0+wid-.0026))
                if row.area<.0002:continue
                start=math.floor((lo-.5)/length)*length+length*stagger*(j%2)
                for x in np.arange(start,hi,length):
                    q=row.intersection(cut(x+.0026,t0-.001,x+length-.0026,t0+wid+.001))
                    if q.area<.00008:continue
                    for tile in pieces(q):
                        if tile.area<.00004:continue
                        num=int(rng.choice(choices));assigned+=1;kept+=1
                        if path['code']=='000045' and st in (-4,3):num=11
                        make(tile,num,.0138+rng.uniform(-.0007,.0007),.0036,assigned)
    p=np.asarray(pts,'f');f=np.asarray(faces,'i');m=np.asarray(tags,'i');par=np.asarray(parents,'i')
    assert len(m)==len(f)==len(par)
    return dict(v=p,f=f,m=m,parents=par),dict(plates=kept,curb_segments=edged,area_m2=pg.area,faces=len(f),joints=.0052,
            residual_m2=available.area,depth=(.0043,.0172))
def deploy(routes,system,open_courts=None):
    open_courts=open_courts or {}
    # Union shared approaches before generating the actual mesh.
    groups=[[routes[j]for j in range(len(routes))if routes[j]['code']in sel]for sel in
            [['000041'],['000042'],['000044'],['000050'],['000053'],['000054','000056','000057'],['000055'],['000058'],['000039'],['000045']]]
    groups.append([r for r in routes if r['code'] in ['000087','000112']])
    other={}
    for r in routes:
        if not any(r is q for group in groups for q in group):groups.append([q for q in routes if q['code']==r['code']])
    notes={};cache={};seen=[];cuts=[];report={};seat=[]
    for batch in groups:
        if not batch:continue
        k=batch[0]['code'];kind='hall'if k=='000050'else 'home'if 53<=number(k)<=58 or k in ('000087','000100','000112')else 'school'
        raw=sh.union_all([q['shape']for q in batch],grid_size=.00002)
        grid=system.near(raw.buffer(.52).bounds);dry,ids,hard=measured(raw,grid)
        check=dry.simplify(.000012)
        footprint=open_courts.get(k)
        if footprint is not None:
            heading=footprint['axis']
            # Read the two landings and the courtyard in a single joint grid.
            draw=[dict(points=np.array(heading),shape=raw.buffer(.021),label=k+'-COURT',code=k)]
        else:draw=batch
        foot,meta=pavers(check,draw,grid,kind,number(k))
        assert all(np.isfinite(x).all()for x in foot.values())
        coverage=[]
        for q in batch:
            path=LineString(q['points']);samp=np.linspace(0,path.length,math.ceil(path.length/.2)+1)
            xy=sh.get_coordinates(sh.line_interpolate_point(path,samp))
            h,i=grid.hit(xy);own=grid.values[i,-1]
            assert np.isfinite(h).all()
            rate=(np.diff(h)/np.diff(samp))
            dist=sh.distance(dry,sh.points(xy))
            miss=(own!=au.HARD)&(dist>.024)
            runs=[x['code']for x in batch]
            assert np.count_nonzero(miss)<2,(k,xy[miss][:3])
            near=np.array([-.015,-.001])*unit(q['points'][-1]-q['points'][-2])[:2]
            coverage.append(dict(label=q['label'],part_id=identity(q['code']),contact=q['contact_sha'],
                junction=xy[0],foot=xy[-1],length_m=path.length,z=[h[0],h[-1]],max_slope=float(np.max(abs(rate))),min_width=min(q['widths']),
                surveyed_width=False,profile=np.c_[samp,h],samples=len(xy),off_ribbon=int(miss.sum()),on_hard=int(np.sum(own==au.HARD))))
            print(q['label'],round(path.length,2),round(abs(rate).max(),3),int(miss.sum()),round(dry.area,2),flush=True)
        assert sum(dry.intersection(t).area for t in seen)<.0001
        seen.append(dry);cuts.extend(o['shape']for o in batch)
        for suffix,data in foot.items():cache[k+suffix]=data
        report[k]=dict(geometry=mapping(dry),raw_mask=mapping(raw),program=kind,material=MATERIALS,paths=coverage,
           role='inferred_path_to_native_step',metrics=meta,triangle_partition='实面逐三角裁接，灰缝下连续座浆层')
    return report,cache,cuts
def masks(routes,cuts,reservations=None):
    mass_map=read(DEV/'实际建筑与母地形.json')['buildings']
    approved=[]
    for r in routes:
        p=r['points'];v=unit(p[-1]-p[-2])
        if reservations and r['code']in reservations:
            approved.append(reservations[r['code']].buffer(.03))
        else:
            approved.append(LineString([p[-1],p[-1]+v*4.5]).buffer(r['widths'][-1]*.5+.088))
            approved.append(shape(mass_map[r['code']]['shape']).buffer(.11))
    whole=sh.union_all(cuts+approved,grid_size=.00005)
    tr=arrays(triangulate(whole.simplify(.001)))
    np.savez_compressed(GATES,tri=tr.astype('f'))
    note=dict(shape=mapping(whole),signature=digest(GATES),pieces=len(tr))
    roots=np.load(ALPHA/'现行实例树位.npz');xy=roots['plants'][:,:2]
    dist=sh.distance(whole,sh.points(xy))
    risk=[dict(tree=roots['id'][j].item(),form=roots['form'][j].item(),distance=dist[j],point=roots['plants'][j].tolist())for j in np.flatnonzero(dist<.6)]
    note['roots']=risk;print('guard',len(tr),len(risk),[(r['tree'],round(r['distance'],3))for r in risk[:12]],flush=True)
    return note
def run():
    from shapely.geometry import mapping
    routes,cuts,sigs=fetch()
    system=au.PublicField()
    holes(system,cuts)
    report,cache,polys=deploy(routes,system)
    domain=masks(routes,polys)
    np.savez_compressed(PACK,**cache)
    write(CONTACT,dict(batch=25,base=BASE_SHA172,contact_sha=sigs,chambers=digest(CAVITY),panels=digest(PACK),paths=report,
          protection=domain,noted='入口通路位置、宽度和铺路材料属于全图环境显示推定。以现行实网格和保存门阶为端点。并非实测道路，不认定通行权限。'))
    print('done',len(report),len(sigs),round(PACK.stat().st_size/1.e6,3),flush=True)
if __name__=='__main__':run()
