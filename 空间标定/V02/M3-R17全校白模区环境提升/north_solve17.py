"""Graft the photograph-checked R15.2 shoreline onto the *actual* R17 campus.
Field fitting and all heights are reversible display proposals. Never rewrite input terrain.
"""
from project17 import *
from contact_grid17 import Mesh
import numpy as np,shapely as sh
from scipy import sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.ndimage import map_coordinates, distance_transform_edt
from scipy.spatial import cKDTree
from shapely.geometry import shape,Polygon
from math import pi
H=WORK/'北湖';D=PRE/'北湖'
P152=V02/'M3-R15.2北湖岸线与草地精修'
PLAN=P152/'场地数据/湖岸显示装配.npz'
MAX_D=36.8
X0,Y0=72.,423.
RES=.5
Z0=2.5348899364471436
def fade(a):
    a=np.clip(a,0,1);return a*a*(3.-2*a)
def setup():
    geo=read(R09/'冻结空间索引.json')
    summary=read(H/'源面.json')
    assert summary['signature']==digest(H/'源面.npz')
    rec={x['id']:{**x,'cid':k}for k,x in summary['objects'].items()}
    n=np.load(H/'源面.npz');data={k:n[k]for k in n.files}
    plan=np.load(PLAN)
    shoreline=Polygon(plan['rim_center']+.315*plan['rim_normal'])
    banktop=Polygon(plan['rim_center']-.195*plan['rim_normal'])
    locked=list()
    for item in geo['mass_outlines']:
        g=shape(item['shape'])
        if g.distance(shoreline)<45:locked.append(g.buffer(1.85))
    # Keep validated N01 plus world-space pavement/entrance witnesses.
    for name in ('P08','P09','P10'):
        xyz=data[name+'v'];locked.append(sh.convex_hull(sh.multipoints(xyz[:,:2])).buffer(1.25))
    for b in ('000049','000011','000289'):
        doc=read(R09/'装配记录'/(b+'.json'))
        for row in doc['site_contacts']:
            if row.get('xyz'):locked.append(sh.Point(row['xyz'][:2]).buffer(.74))
    # Actual stand-alone approach mesh extends well beyond both the plan footprint
    # and the point controls. Pin its entire projected support, including plate joints.
    anchors=[]
    for b,slots in [('000049',['227']),('000289',['1','1502','1505','1507'])]:
        with np.load(WORK/'场地与脚点'/(b+'.npz')) as source:
            for slot in slots:
                tr=source[slot].astype(float)
                polys=sh.polygons(tr[:,:,:2])
                patch=sh.union_all(polys[sh.area(polys)>1.e-8]).buffer(.32,quad_segs=2,join_style='mitre').simplify(.012)
                locked.append(patch)
                anchors.append(dict(part=b,original_slot=slot,area=patch.area,geometry=sh.geometry.mapping(patch)))
    write(D/'原门坪与平台实面约束.json',anchors)
    boundary=shape(geo['terrain_clip_local_xy'])
    locked.append(boundary.boundary.buffer(3.1))
    locked=sh.union_all(locked)
    return geo,rec,data,shoreline,banktop,locked
def gathers(data,rec):
    triangles=[];isroad=[]
    for k,r in rec.items():
        if not r['top']:continue
        tri=data[k+'v'][data[k+'f']]
        m=(tri[:,:,0].max(1)>69)&(tri[:,:,0].min(1)<241)&(tri[:,:,1].max(1)>420)
        triangles.append(tri[m]);isroad.extend([r['cid'].endswith('/1')]*int(m.sum()))
    return Mesh(np.concatenate(triangles)),np.array(isroad)
def near_surface(data,key):
    v=data[key+'v'];f=data[key+'f']
    active=(v[:,0]>69)&(v[:,0]<242)&(v[:,1]>420)&(v[:,1]<661)
    return v,f,np.flatnonzero(active[f].any(axis=1))
def grade_system(geo,xy,a0,occ):
    step=RES;nr,nc=occ.shape
    # Sample every 0.45m to orient smoothness *across* the shoulders, keeping real intersections.
    samples=[];normals=[];widths=[]
    for w in geo['roads']:
        r=shape(w['geometry_local'])
        if not r.intersects(sh.box(75,424,232,646)):continue
        if w['osm_id'] in ['way/1554492324']: continue
        width=5.05 if w['osm_id']in['way/300949482','way/1554389150','way/300917758'] else 3.6
        for i in np.arange(0,r.length,.45):
            p=np.array(r.interpolate(i).coords[0])
            t=np.array(r.interpolate(min(r.length,i+1.65)).coords[0])-np.array(r.interpolate(max(0,i-1.65)).coords[0])
            n=np.linalg.norm(t)
            if n<.1:continue
            samples.append(p);normals.append([-t[1]/n,t[0]/n]);widths.append(width*.5)
    d,j=cKDTree(np.asarray(samples)).query(xy)
    cross=np.asarray(normals)[j]
    factor=fade((np.asarray(widths)[j]+1.25-d)/1.7)
    extend=fade((np.asarray(widths)[j]+2.5-d)/2.0)
    mask=np.zeros(occ.shape,bool);mask[1:-1,1:-1]=True
    c=np.flatnonzero(mask.ravel() & (extend>.0001))
    rr=np.arange(len(c)).repeat(4)
    cc=(c[:,None]+np.asarray([-1,1,-nc,nc])).ravel()
    wt=cross[c][:,[0,0,1,1]]*np.array([-1.,1.,-1.,1.])[None,:]/(2*step)
    across=sp.csr_matrix((wt.ravel(),(rr,cc)),shape=(len(c),len(xy)))
    tangent=cross[c][:,[1,1,0,0]]*np.array([1.,-1.,-1.,1.])[None,:]/(2*step)
    along=sp.csr_matrix((tangent.ravel(),(rr,cc)),shape=across.shape)
    return c,across,along,extend[c],factor
def solve(geo,rec,data,shore,wet,locks,old,road,mode='blend'):
    yy,xx=np.mgrid[423:660.1:RES,72:238.1:RES]
    xy=np.stack([xx.ravel(),yy.ravel()],axis=1);total=len(xy)
    pos=sh.points(xy)
    d=sh.distance(pos,shore)
    ca=sh.distance(pos,locks)
    y=xy[:,1]
    # Retain 4m along the stitch to R15 and sufficient room around built landings.
    side=fade((516.-y)/27.)
    step=14.8+37.1*side*fade((xy[:,0]-105.)/30.)*fade((493.-y)/20.)+17.5*side*(1.-fade((xy[:,0]-105.)/30.)*fade((493.-y)/20.))
    width=np.minimum(step,d+ca)
    z,fi=old.sample(xy)
    holes=(fi<0).reshape(xx.shape)
    near=distance_transform_edt(holes,return_distances=False,return_indices=True)
    z=z.reshape(xx.shape)[tuple(near)].ravel()
    hit=(d<step)&(ca>.01)&~holes.ravel()
    boundary=2.759+.046*np.minimum(d,6)+.012*np.minimum(d,1.)*np.sin(.385*y)
    fadebank=fade(d/np.maximum(width,.08))
    basic=z+(boundary-z)*(1-fadebank)
    basic=np.where(hit,basic,z)
    # Use the accepted shoreline but fit the terrain to both R09 and reusable R15.2/S numerical evidence.
    plan=np.load(PLAN)
    prev=Mesh(np.concatenate([plan[token+'_v'][plan[token+'_f']]for token in ('context','hall','road')]))
    prevz,idx=prev.sample(xy)
    compatible=(idx>=0)&(abs(prevz-basic)<.65)&(prevz>2.39)
    target=np.where(compatible,basic*.65+prevz*.35,basic)
    border=hit & (d<.65)
    target[border]=boundary[border]
    free=hit & (d>.35)
    locked=~free
    coords=np.arange(total).reshape(xx.shape)
    pp=np.r_[coords[1:,:].ravel(),coords[:,1:].ravel()]
    bb=np.r_[coords[:-1,:].ravel(),coords[:,:-1].ravel()]
    e=free[pp]|free[bb];pp=pp[e];bb=bb[e]
    edge=sp.csr_matrix((np.tile([1.,-1.],len(pp))/RES,(np.arange(len(pp)).repeat(2),np.column_stack((pp,bb)).ravel())),shape=(len(pp),total))
    lap=(edge.T@edge).tocsr()[free]
    c,X,A,ext,factor=grade_system(geo,xy,z,free.reshape(xx.shape))
    active=(ext>.001)&free[c]
    X=X[active];A=A[active];c=c[active];ext=ext[active]
    wc=.12+.09*fade(d/3.8)+.14*(1.-side)
    wx=ext*(106.+15.*side[c]) if len(c) else ext
    # Along the short stretch between the checked N01 forecourt and the south-west
    # junction, penalize a late grade break where the constraint boundary meets the road.
    t=np.clip((y-462.36)/(487.15-462.36),0,1)
    guide=7.843*(1.-fade(t))+4.303*fade(t)-24.79*(.059*t*(t-1)**2+.088*t*t*(t-1))
    off=np.abs(xy[:,0]-120.66-.184*(y-487.15))
    extra=7.5*fade((4.95-off)/2.15)*fade((y-461.85)/2.5)*fade((493.2-y)/6.5)*fade(ca/1.35)
    guide+=.012*(xy[:,0]-120.66-.184*(y-487.15))
    target[free]=((wc*target+guide*extra)/(wc+extra))[free]
    wc+=extra
    # Shape the documented south crosswalk as a shallow sag, not two abrupt bowl margins.
    # Control positions are the actual ends of way/301319409. Unknown heights stay inferred.
    u=(xy[:,0]-121.35)/46.25
    offset=y-(487.30-8.54*u)
    w=51.*fade((2.35-np.abs(offset))/1.4)*fade((u+.055)/.10)*fade((1.058-u)/.10)*fade(d/1.17)
    reference=3.035+1.18*(2*u-1)**2-.07*u-.035*offset
    target[free]=((wc*target+reference*w)/(wc+w))[free]
    wc+=w
    # Favour a wider slope on the south and keep the west entrance datum at N01.
    base=(sp.diags(wc)+.44*edge.T@edge+2.00*lap.T@lap+X.T@sp.diags(wx*1.16)@X+A.T@sp.diags(19.*ext)@A).tocsr()
    cur=target.copy()
    quality=[]
    for rep in range(4):
        mat=base
        if rep:
            ex=np.maximum(0.,1.-.36/np.maximum(.0001,np.abs(edge@cur)))
            exc=ext*np.maximum(0.,1.-.095/np.maximum(.0001,np.abs(A@cur)))
            mat=base+edge.T@sp.diags(ex*.52)@edge+A.T@sp.diags(exc*25.)@A
        b=wc[free]*target[free]-(mat[free][:,locked]@target[locked])
        cur[free]=spsolve(mat[free][:,free].tocsc(),b,permc_spec='MMD_AT_PLUS_A')
        quality.append({'n':int(len(c)),'longitudinal_abs':[float(h)for h in np.quantile(np.abs(A@cur),[.5,.95,.99,1.])],'lateral_abs':[float(h)for h in np.quantile(np.abs(X@cur),[.5,.95,.99,1.])]})
    check={'methods':['独立显示层样条拟合，岸缘、建筑落脚和外边界为约束。','以 R15.2 长岸为准。加权限制步带方向弯折、横坡和相邻旧路落差，原始高程只读。'],'unknowns':['近期水位、真实岸石断面与基底未经实测。','核对对象为模型表面，非道路设计或无障碍结论。'],
        'field_resolution':RES,'free':int(free.sum()),'route_iteration':quality,'tested_side':{'unchanged_original':np.quantile(abs(X@z),[.5,.95,.99]),'bank_only':np.quantile(abs(X@basic),[.5,.95,.99]),'blended':np.quantile(abs(X@cur),[.5,.95,.99])}}
    print('field',check['free'],quality[-1],check['tested_side'],flush=True)
    np.savez_compressed(H/'微地形场.npz',h=cur.reshape(xx.shape),raw=z.reshape(xx.shape),p=target.reshape(xx.shape))
    write(D/'形态约束.json',check)
    return cur.reshape(xx.shape)
class Field:
    def __init__(self,shore,lock,field):self.shore=shore;self.lock=lock;self.field=field
    def __call__(self,xy,z):
        # Across independently clipped edge vertices use the same continuous correction
        # and the exact prior ground height outside its compact support.
        p=sh.points(xy);dd=sh.distance(p,self.shore);ca=sh.distance(p,self.lock)
        width=14.8+fade((516.-xy[:,1])/27.)*(17.5+19.6*fade((xy[:,0]-105.)/30.)*fade((493.-xy[:,1])/20.))
        role=fade((width-dd)/2.4)*fade(ca/(2.25-1.32*fade((6.8-np.abs(xy[:,0]-117.))/3.)*fade((11.8-np.abs(xy[:,1]-465.))/5.)))
        center=map_coordinates(self.field,[(xy[:,1]-Y0)/RES,(xy[:,0]-X0)/RES],order=3,mode='nearest')
        rim=2.759+.046*dd+.012*np.minimum(dd,1.)*np.sin(.385*xy[:,1])
        center+=(rim-center)*fade((.76-dd)/.63)
        from east_entry17 import shape_grade
        return shape_grade(xy,z+(center-z)*role)
def parts(geos,idx,eps=1.e-10):
    t,pos=sh.get_parts(geos,return_index=True)
    m=(sh.get_type_id(t)==3)&(sh.area(t)>eps)
    return t[m],idx[pos[m]]
def generate(rec,data,shore,wet,field):
    out={};metrics={};expanded=[];controls=[]
    # Independent world grid for the affected zone only. Retain every original boundary point.
    yy,xx=np.mgrid[408.:660.:.60,46.:259.:.60];dx=.60
    grid=sh.box(xx.ravel(),yy.ravel(),xx.ravel()+dx,yy.ravel()+dx)
    tree=sh.STRtree(grid)
    for name,r in rec.items():
        if not r['top']:continue
        v,f,ids=near_surface(data,name)
        tri=v[f[ids]];pol=sh.polygons(tri[:,:,:2])
        dist=sh.distance(pol,shore)
        valid=(sh.area(pol)>1.e-10)&(dist<68.5)
        # Do not modify a building-contact tile based only on its bounding box.
        adj=field(tri[valid].reshape(-1,3)[:,:2],tri[valid].reshape(-1,3)[:,2])
        selected=(np.abs(adj.reshape(-1,3)-tri[valid,:,2]).max(1)>1.e-7)|(dist[valid]<.16)
        selected |= ((dist[valid]<32.55)&(np.min(tri[valid,:,1],axis=1)<495.))|(dist[valid]<14.83)&(np.min(tri[valid,:,1],axis=1)<639.0)
        # Keep all land at the portal and outer blend intact, including uncut contacts.
        selected &= (tri[valid,:,1].max(1)>422.)&(tri[valid,:,1].min(1)<644.)
        subset=np.flatnonzero(valid)[selected]
        covered=ids[subset]
        kept=np.ones(len(f),bool);kept[covered]=False
        out[name+'keep']=kept
        # Clip to the optical limit of the wall; overlap by 12 mm behind the facing.
        inside=sh.difference(pol[subset],shore.buffer(-.012,quad_segs=2,join_style='mitre'))
        fragments,parent=parts(inside,covered)
        left,right=tree.query(fragments,predicate='intersects')
        clipped=sh.intersection(fragments[left],grid[right])
        pieces,origin=parts(clipped,parent[left])
        triangles,owner=parts(sh.constrained_delaunay_triangles(pieces),origin)
        if len(triangles):
            coords=sh.get_coordinates(triangles).reshape(-1,4,2)[:,:3]
            pt=v[f[owner]]
            n=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0])
            z=pt[:,:1,2]-np.einsum('ijk,ik->ij',coords-pt[:,:1,:2],n[:,:2])/n[:,2,None]
            heights=field(coords.reshape(-1,2),z.ravel()).reshape(-1,3)
            area=sh.area(triangles)
            newtri=np.dstack([coords,heights])
            reverse=np.cross(newtri[:,1]-newtri[:,0],newtri[:,2]-newtri[:,0])[:,2]<0
            newtri[reverse]=newtri[reverse][:,[0,2,1]]
            delta=(heights-z).mean(1)
            flat=newtri.reshape(-1,3)
            # One vertex for every shared edge location, recovered with local precision.
            _,use,inverse=np.unique(np.rint(flat*1e6),axis=0,return_index=True,return_inverse=True)
            iv=flat[use];ff=inverse.reshape(-1,3)
            centered=iv.copy();centered-=np.array([154.,545.,0.]);centered=centered.astype('f').astype(float)+np.array([154.,545.,0.])
            live=centered[ff]
            a2=np.cross(live[:,1]-live[:,0],live[:,2]-live[:,0])[:,2]/2
            okay=a2>1.e-9
            ff=ff[okay]
            used,ordered=np.unique(ff.ravel(),return_inverse=True)
            iv=centered[used];ff=ordered.reshape(-1,3)
            out[name+'w']=iv;out[name+'g']=ff;out[name+'mat']=data[name+'mi'][owner[okay]]
            out[name+'parent']=owner[okay]
            expanded.append(iv[ff])
            # Per-source land area is the independent clipping check for the opposite layer.
            aa=float(sh.area(fragments).sum())
            drop=aa-float(a2[okay].sum())
            measures=dict(filled=float(area@np.maximum(0.,delta)),cut=float(area@np.maximum(0.,-delta)),new=int(len(ff)),
                          area_m2=aa,area_loss_m2=drop,correction_range=[float(delta.min()),float(delta.max())],
                          dropped_slivers=int((~okay).sum()),max_extent_xy=[iv[:,:2].min(0),iv[:,:2].max(0)])
            if abs(drop)>.025:print('review area divergence',name,drop)
            # Numerical elevations at actual land triangles, including the complete perimeter.
            for idf in np.linspace(0,len(ff)-1, min(len(ff),177),dtype=int):
                ctl=iv[ff[idf]].mean(0)
                controls.append(dict(kind='land',k=name,ix=int(idf),xyz=ctl))
        else:
            measures=dict(filled=0.,cut=0.,area_m2=0.,new=0,area_loss_m2=float(sh.area(fragments).sum()))
        carry=v[f[ids[kept[ids]]]]
        if len(carry):expanded.append(carry)
        metrics[name]={'retired_faces':len(covered),'retained_faces':int(kept.sum()),**measures}
        print(name,len(covered),metrics[name]['new'],round(measures['area_loss_m2'],6),flush=True)
    return out,metrics,Mesh(np.concatenate(expanded)),controls
def transpose(rec,data,old,updated,shore,field,out,summary,probes):
    for name,r in rec.items():
        if not r['cid'].startswith(('CAMPUS/PAVE/','CAMPUS/R05/')):continue
        xyz=data[name+'v'];f=data[name+'f']
        sel=np.flatnonzero((xyz[:,1]>425)&(xyz[:,1]<645)&(xyz[:,0]>74)&(xyz[:,0]<239))
        xy=xyz[sel,:2]
        h,_=old.sample(xy);g,_=updated.sample(xy)
        interior=np.isfinite(h)&np.isfinite(g)
        corr=field(xy,xyz[sel,2])-xyz[sel,2]
        # For microscopic boundary holes use the nearest supported correction in the same paving set.
        delta=np.zeros(len(xyz));delta[sel[interior]]=g[interior]-h[interior]
        holes=~interior
        if holes.any():
            dist,nearest=cKDTree(xy[interior]).query(xy[holes])
            delta[sel[holes]]=delta[sel[interior][nearest]]
            if (dist>.027).any():
                ik=sel[holes][dist>.027];delta[ik]=field(xyz[ik,:2],xyz[ik,2])-xyz[ik,2]
        fix=xyz.copy();fix[:,2]+=delta
        out[name+'relevel']=fix
        # Sample above-grade slabs. Their border and their drainage reveal remain real geometry.
        tri=xyz[f];up=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
        ids=np.flatnonzero((up>.0004)&(abs(delta[f]).max(1)>.0002))
        q=tri[ids].mean(1);target=fix[f[ids]].mean(1)
        hb,_=old.sample(q[:,:2]);ha,_=updated.sample(q[:,:2])
        interior=np.isfinite(hb)&np.isfinite(ha)
        before=q[:,2]-hb;after=target[:,2]-ha
        flagged=interior&(before>0.)&(after<-.002)
        exposure_gap=interior&(before>0.)&(after>.024)
        diff=np.abs(before[interior]-after[interior])
        m=np.flatnonzero(interior&(before>.0002)&(after>.0001))
        if len(m):
            for j in np.linspace(0,len(m)-1,min(44,len(m)),dtype=int):
                ii=m[j];probes.append(dict(kind='paving',k=name,ix=int(ids[ii]),xyz=target[ii]))
        summary[name]=dict(vertices=len(xyz),shifted=int((abs(delta)>1.e-6).sum()),max_shift=float(np.max(abs(delta))),unmatched_vertex_count=int(holes.sum()),tested_top=len(ids),buried=int(flagged.sum()),floating=int(exposure_gap.sum()),
                 change_percentiles=np.quantile(diff,[.5,.95,.99,1])if len(diff)else [],clipped_area=float(sh.area(sh.intersection(sh.multipoints(xy),shore))))
        print(name,'paving',len(ids),flagged.sum(),exposure_gap.sum(),[round(x,5)for x in summary[name]['change_percentiles']],flush=True)
def main():
    geo,rec,data,shore,wet,locks=setup();reg,roads=gathers(data,rec)
    if '--reuse' in sys.argv:vals=np.load(H/'微地形场.npz')['h']
    else:vals=solve(geo,rec,data,shore,wet,locks,reg,roads)
    field=Field(shore,locks,vals)
    out,s,line,checks=generate(rec,data,shore,wet,field)
    transpose(rec,data,reg,line,shore,field,out,s,checks)
    q=np.load(PLAN);center=q['rim_center'];normal=q['rim_normal']
    h,j=line.sample(center+normal*.355)
    assert np.all(j>=0)
    print('land touches',h.min(),h.max(),len(h),flush=True)
    assert abs(h.mean()-2.76)<.015 and np.isfinite(h).all()
    breaks=[]
    for u in [510,540,570,600]:
        cut=sh.LineString([(92,u),(230,u)])
        orig=next(r for r in geo['water'] if r['osm_id']=='way/291549766')
        breaks.append([u,cut.intersection(shape(orig['geometry_local'])).length,cut.intersection(wet).length])
    asset=D/'地表转接.npz'
    np.savez_compressed(asset,**out)
    write(D/'地表转接记录.json',dict(registry=rec,input_sha=digest(PLAN),site_sha=digest(H/'源面.npz'),asset_sha=digest(asset),changes=s,checks=checks,
        old_area=2527.0,new_area=wet.area,shore_xy_control_samples=len(center),source_display_m=Z0,passages=breaks,limits=[float(h.min()),float(h.max())],spts=h))
if __name__=='__main__':main()
