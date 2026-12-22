"""Preserve the live exterior grade. Restrict relief to the actual saved slab footprints.
Cut original triangles and insert a contained return below the walking plate.
"""
from slab_volumes171 import *
from shapely.geometry import box,Polygon,Point,shape,mapping
import time,collections
SPACE_OUT=SPACE/'下部让位'
SPACE_OUT.mkdir(parents=True,exist_ok=True)
VOLUME=SPACE_OUT/'有效范围.json'
EDITS=SPACE_OUT/'逐面改动.json'
SUMMARY=VER/'楼板下方地形切分计划.json'
EDGE=.005
BACK=.033
TOL=.000000001
def floors():
    if VOLUME.exists()and 'renew' not in sys.argv:return read(VOLUME)
    source=read(DATA)['surfaces'];scopes=[]
    for b in CHOICE:
        recipes=[x for x in source if x['b']==b]
        if b in ['000274','000074','000010','000004','000049','000113']:
            meta,tri,ids,fixtures,kinds,n,z,hz,levels=components(b)
            # Parallel plates of the current frame may lie directly over the B1 structure.
            # Keep each physical plate and reserve the minimum supported floor where they overlap.
            for h in CHOICE[b]:
                select=hz&(kinds=='slab')&(n[:,2]>.00002)&(abs(z-h)<.042)
                if b=='000004'and h>20.:
                    select&=np.array(['volume_slab'in meta['parts'][k]['id'] for k in ids])
                selected=[meta['parts'][i]['id']for i in np.unique(ids[select])]
                if not len(selected):continue
                poly=repaired_plate(tri[select])
                if b=='000274'and h==9.5:
                    # Real gaps between porch boards are not holes in the floor assembly.
                    poly=poly.buffer(.0095,join_style='mitre').buffer(-.0095,join_style='mitre')
                matches=[r for r in recipes if abs(r['z']-h)<.01]
                if matches:
                    cv=matches[0]
                    cv['native']=mapping(poly);cv['source_ids']=selected
                else:
                    recipes.append(dict(b=b,z=h,segment=1,source_ids=selected,display_stop_z=h-.061,native=mapping(poly)))
        for row in recipes:
            native=valid(shape(row['native']))
            # A narrow taper on the building side of a real slab boundary prevents a vertical tear at the rim.
            out=valid(native.buffer(-EDGE,quad_segs=2,join_style='mitre',mitre_limit=1.8))
            inner=valid(native.buffer(-BACK,quad_segs=2,join_style='mitre',mitre_limit=1.8))
            if not inner.area:continue
            assert out.difference(native).area<.001
            scopes.append(dict(code=b,z=row['z'],stop=row['display_stop_z'],plate=mapping(native),outer=mapping(out),inner=mapping(inner),
                sources=row['source_ids'],tier=row['segment']))
    result=dict(floors=scopes,protected=list(sorted(GUARDED)),edge_m=EDGE,core_m=BACK,gesture='令显示地面返回已建楼板以内。所有裁接顶点局限在保存楼板实体投影内，低层分级处理。')
    write(VOLUME,result)
    return result
class CutPlan:
    def __init__(self,source):
        self.src=source
        self.zone=shape(source['outer']);self.inner=shape(source['inner']);self.limits=np.asarray(self.zone.bounds)
        self.z=source['z'];self.stop=source['stop']
        self.code=source['code'];self.idx=source['tier']
        self.bound=self.zone.boundary
        self.journal={'code':self.code,'z':self.z,'tier':self.idx}
        sh.prepare(self.zone);sh.prepare(self.inner)
def tile_edits(bidx,views):
    meta=INDEXED['objects'][bidx]
    low=np.array(meta['minimum']);high=np.array(meta['maximum'])
    # Keep every bridge, pavement assembly, floor, stair, lake and mural outside of this editing code.
    if not meta['key'].startswith('CAMPUS/TERRAIN/'):return
    polys=[];assign=defaultdict(list)
    xyz,face,ma,code=land(bidx)
    v=xyz.astype('d')
    a=v.min(1);b=v.max(1)
    area0=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])[:,2]*.5
    qualified=area0>5.e-8
    for zone in views:
        lx,ly,hx,hy=zone.limits
        if low[0]>hx or low[1]>hy or high[0]<lx or high[1]<ly or high[2]<zone.stop:continue
        select=qualified&(b[:,0]>lx)&(b[:,1]>ly)&(a[:,0]<hx)&(a[:,1]<hy)&(b[:,2]>zone.stop+.001)
        pick=np.flatnonzero(select)
        if not len(pick):continue
        tris=sh.polygons(v[pick,:,:2])
        hit=sh.intersects(zone.zone,tris)
        for j in pick[hit]:
            if int(code[j])in [140,141,142,143,144,145,146,147] and any(t in meta['slots'][ma[j]]for t in ['水面','松园湖','园东湖','园西湖','北湖','水体']):continue
            assign[int(j)].append(zone)
    if not assign:return
    # Each face in the original public surface remains anchored by its original integer index.
    pairs=sorted(assign)
    flat=np.array(pairs,dtype='i')
    # Different loop triangles can have the same polygon. Rewrite a changed polygon once.
    split_hosts=int(len(flat)-len(np.unique(face[flat])))
    grouping=defaultdict(list)
    for i,x in assign.items():grouping[tuple(x)].append(i)
    first=[];result=[];ref=[];labels=[];counts=Counter();totals=defaultdict(lambda:np.zeros(5));cuts=0;bad=[]
    def add(tris,parents,zones):
        nonlocal cuts
        if not len(tris):return
        origin=v[parents]
        orig_norm=np.cross(origin[:,1]-origin[:,0],origin[:,2]-origin[:,0])
        def at(points):
            return origin[:,0,2:3]-((points-origin[:,0:1,:2])*(orig_norm[:,:2]/orig_norm[:,2:3])[:,None,:]).sum(axis=2)
        old_height=at(tris)
        new_height=old_height.copy()
        by=np.zeros(len(tris),dtype='i')
        for part in sorted(zones,key=lambda z:z.stop,reverse=True):
            x=tris[...,0];y=tris[...,1]
            which=sh.contains_xy(part.zone,x,y)|sh.intersects_xy(part.zone,x,y)
            closed=sh.contains_xy(part.inner,x,y)|sh.intersects_xy(part.inner,x,y)
            wt=closed*1.
            rim=which&~closed
            if rim.any():wt[rim]=np.clip(sh.distance(part.bound,sh.points(tris[rim]))/(BACK-EDGE),0.,1.)
            # Snap only within the submillimetre arithmetic tolerance of the join, including the wall return.
            if not closed.all():
                outside=~which
                if outside.any():
                    on=sh.distance(part.inner,sh.points(tris[outside]))<.000002
                    wt[outside]=on.astype('d')
            target=old_height+np.minimum(0.,part.stop-old_height)*wt
            by[np.any(target<new_height-.00004,axis=1)]=int(part.code)
            new_height=np.minimum(new_height,target)
        packet=np.concatenate((tris,new_height[...,None]),axis=2)
        areas=np.cross(packet[:,1]-packet[:,0],packet[:,2]-packet[:,0])[:,2]/2
        down=areas<0
        packet[down]=packet[down,::-1]
        exposed=old_height-new_height
        aa=np.abs(areas)
        for code_id in np.unique(by):
            if code_id==0:continue
            mask=by==code_id
            r=totals[int(code_id)];r[0]+=mask.sum();r[1]+=aa[mask].sum()
            r[2]+=(aa[mask]*exposed[mask].mean(1)).sum();r[3]=max(r[3],exposed[mask].max())
            r[4]+=np.sum(np.ptp(exposed[mask],axis=1)>.045)
        result.append(packet);ref.append(parents);labels.append(by)
    for signature,group in grouping.items():
        group=np.asarray(group,dtype='i');inset=v[group,:,:2];polygons=sh.polygons(inset)
        inside=np.ones(len(group),bool)
        for q in signature:
            tmp=sh.covers(q.inner,polygons)
            inside &= tmp
        if any(inside):add(inset[inside],group[inside],signature)
        sliced=[];pv=[]
        for j in np.flatnonzero(~inside):
            tri=polygons[j];source_idx=group[j]
            if not tri.is_valid or tri.area<TOL:continue
            available=[tri]
            significant=False
            for control in signature:
                if not control.zone.intersects(tri):continue
                for boundary in (control.zone,control.inner):
                    pieces2=[]
                    for g in available:
                        if boundary.covers(g)or not boundary.intersects(g):
                            pieces2.append(g);continue
                        for op in [g.intersection(boundary),g.difference(boundary)]:
                            for h in pieces(op):
                                if h.area>TOL:pieces2.append(h)
                    available=pieces2
                significant=True
            if not significant:continue
            group_out=[]
            for piece in available:
                if piece.area<TOL:continue
                if len(piece.exterior.coords)==4 and not piece.interiors:
                    group_out.append(np.array(piece.exterior.coords[:3]))
                else:
                    sub=sh.constrained_delaunay_triangles(piece)
                    group_out+=[np.asarray(poly.exterior.coords[:3])for poly in sub.geoms if poly.area>TOL]
            if not group_out:continue
            a0=np.asarray(group_out)
            # Small boundary slivers below Blender float precision should never change the host.
            area_sum=abs(((a0[:,1,0]-a0[:,0,0])*(a0[:,2,1]-a0[:,0,1])-(a0[:,1,1]-a0[:,0,1])*(a0[:,2,0]-a0[:,0,0]))*.5).sum()
            err=abs(area_sum-area0[source_idx])
            if err>3e-6:raise ValueError(('XY conservation',meta['key'],int(face[source_idx]),err))
            sliced+=group_out;pv.extend([source_idx]*len(group_out))
            cuts+=1
        if len(sliced):add(np.asarray(sliced),np.asarray(pv,'i'),signature)
    if not result:return
    p=np.concatenate(result);ref=np.concatenate(ref);labels=np.concatenate(labels)
    # Retain only changed faces and every piece of a split original. Omit wholly untouched triangles.
    touched=np.unique(ref[labels>0]);keep=np.isin(ref,touched)
    p=p[keep];ref=ref[keep];labels=labels[keep]
    if not len(ref):return
    # Shared edges quantised to the original source lattice never move in plan. Screen float collapse.
    n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    narrow=np.linalg.norm(n,axis=1)<1.e-10
    assert not np.any(narrow)
    unique=np.unique(ref)
    area1=np.bincount(ref,weights=n[:,2]*.5,minlength=len(v))[unique]
    change=float(np.max(abs(area1-area0[unique])))
    assert change<3e-6
    dst=SPACE_OUT/(meta['file']+'.npz')
    np.savez_compressed(dst,raw=v[unique],ids=face[unique],new=p,indices=face[ref],owners=labels,source_triangle=np.searchsorted(unique,ref).astype('i'))
    report=dict(tile=bidx,key=meta['key'],name=meta['name'],file=dst.name,digest=digest(dst),source_digest=meta['sha'],
       incoming=len(unique),outgoing=len(p),split=cuts,polygons_with_additional_triangles=split_hosts,peak_xy_area_error=change,owners={str(c).zfill(6):u.tolist()for c,u in totals.items()},
       old_counts={str(v):int(n)for v,n in Counter(code[unique]).items()})
    print('tile',meta['key'],len(unique),len(p),'affected',len(totals),flush=True)
    return report
def main():
    q=floors();views=[CutPlan(a)for a in q['floors']]
    reports=[]
    for j,m in enumerate(INDEXED['objects']):
        r=tile_edits(j,views)
        if r:reports.append(r)
    totals=defaultdict(lambda:np.zeros(5))
    for row in reports:
        for k,u in row['owners'].items():
            x=totals[k]
            x[:3]+=u[:3];x[3]=max(x[3],u[3]);x[4]+=u[4]
    summary=dict(source=INDEXED['parent'],volumes=digest(VOLUME),tiles=reports,affected=len(totals),case_summary=totals,
        fields=['display triangles','projected triangle support m²','hidden surface displacement integral m³','maximum downward display correction m','inner return triangles'],
        special=sorted(GUARDED),unresolved=sorted(set(CHOICE)-set(totals)),
        method='先检查实际承托和楼板范围，再在板下分割原三角。独立显示接合，不等于施工土方、现场基底或测量变更。')
    write(EDITS,summary);write(SUMMARY,summary)
    print('total',len(totals),'separate',summary['unresolved'])
if __name__=='__main__':main()
