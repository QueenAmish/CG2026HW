"""Build entrance risers and infill paving from actual stepped aprons to the campus walks.
Only work in the uncovered gap. Each face follows its supporting facet. Supports are display geometry.
"""
from north_road17 import *
from east_entry17 import p,uv,hotel,connectors
from collections import defaultdict
def lower_surfaces(alias,arr,k):
    tri=arr[k]
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]
    return sh.union_all(sh.polygons(tri[normal>1e-6,:,:2])).buffer(.006)
def plan(id,reference):
    if id=='289':
        h=np.load(WORK/'场地与脚点/000289.npz')
        reserved=sh.union_all([lower_surfaces(id,h,k)for k in ['1502','1507']])
        poly=reference.difference(reserved)
        base=p(-11.18,-1.84);aa=p(1.,0.)-p(0.,0.);bb=p(0.,1.)-p(0.,0.)
        dx=.62;dy=.48;nx=23;ny=36
    else:
        h=np.load(WORK/'场地与脚点/000049.npz')
        poly=reference.difference(lower_surfaces(id,h,'227'))
        base,end,aa,bb=hotel()
        dx=.83;dy=np.linalg.norm(end-base)/15;nx=1;ny=15
    sections=[]
    for a in range(nx):
        for b in range(ny):
            offset=0. if id=='049' else -(b%2)*.5
            L=base+aa*dx*(a+offset)+bb*dy*b
            q=Polygon([L,L+aa*dx,L+aa*dx+bb*dy,L+bb*dy])
            part=q.intersection(poly)
            if part.area>1e-4:sections.append(part)
    return poly,sections
def build():
    d=np.load(D/'地表转接.npz')
    recipe=read(D/'地表转接记录.json')
    base_map={};report={}
    contact=[];store={}
    for code,outer in connectors().items():
        sheet='P14'if code=='049'else'P11'
        ref,cut=plan(code,outer)
        base_map[code]=sh.geometry.mapping(ref)
        # Take original *soil* facets only; shoulder cannot trespass on the stone lane.
        v=d[sheet+'w'];f=d[sheet+'g'];t=v[f];m=d[sheet+'mat']
        foot=sh.polygons(t[:,:,:2])
        if code=='289':
            mid=t.mean(1);s,u=uv(mid[:,:2])
            # The very bright jagged fringe in the first readback came from classifying
            # entire supporting triangles by centre. Keep soil right up to this real stone edge.
            m=np.where(np.isin(m,[4,5])&(s<1.63),0,m)
            store[sheet+'mat']=m
        use=np.flatnonzero(sh.intersects(foot,ref)&(sh.area(foot)>1.e-8))
        mat=sh.STRtree(foot[use])
        count=0;area=0.;verts=[];faces=[];slots=[]
        curb=0;degenerate=0
        top_area=0.;pavement_controls=[]
        for i,stone in enumerate(cut):
            pr=stone.buffer(-.00235,join_style='mitre',mitre_limit=2.5)
            if pr.area<.00078:continue
            pieces=use[mat.query(pr,predicate='intersects')]
            if not len(pieces):continue
            a,parents=parts(sh.intersection(pr,foot[pieces]),pieces)
            a,parents=parts(sh.constrained_delaunay_triangles(a),parents)
            if not len(a):continue
            x=sh.get_coordinates(a).reshape(-1,4,2)[:,:3]
            master=t[parents]
            n=np.cross(master[:,1]-master[:,0],master[:,2]-master[:,0])
            z=master[:,:1,2]-np.einsum('ijk,ik->ij',x-master[:,:1,:2],n[:,:2])/n[:,2,None]
            t0=np.dstack([x,z])
            cr=np.cross(t0[:,1]-t0[:,0],t0[:,2]-t0[:,0])[:,2]
            t0[cr<0]=t0[cr<0][:,[0,2,1]]
            flat=t0.reshape(-1,3)
            _,first,indices=np.unique(flat.round(5),axis=0,return_index=True,return_inverse=True)
            pts=flat[first];vg=indices.reshape(-1,3)
            keep=(vg[:,0]!=vg[:,1])&(vg[:,1]!=vg[:,2])&(vg[:,0]!=vg[:,2])
            vg=vg[keep];ll=len(pts)
            if not len(vg):continue
            # Only the slab boundary is closed; no internal coplanar dividing wall.
            edges=np.stack((vg,np.roll(vg,-1,axis=1)),axis=2).reshape(-1,2)
            _,inv,num=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
            boundary=edges[num[inv.ravel()]==1]
            offset=len(verts);reveal=.0067+.0006*((17*i)%7)/6.
            verts.extend((pts+[0.,0.,reveal]).tolist());verts.extend((pts-[0.,0.,.009]).tolist())
            faces.extend((vg+offset).tolist());slots.extend([i%3]*len(vg))
            faces.extend((vg[:,::-1]+offset+ll).tolist());slots.extend([3]*len(vg))
            for u,w in boundary:
                faces.extend([[offset+w,offset+u,offset+u+ll],[offset+w,offset+u+ll,offset+w+ll]])
                slots.extend([3,3])
            tri=pts[vg];ar=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2]*.5
            j=np.argmax(ar)
            pt=tri[j].mean(0)
            pavement_controls.append([float(pt[0]),float(pt[1]),float(pt[2]),float(pt[2]+reveal)])
            count+=1;area+=float(ar.sum());curb+=len(boundary)
        store[code+'v']=np.array(verts);store[code+'f']=np.array(faces,dtype='i');store[code+'m']=np.array(slots,dtype='i')
        report[code]=dict(sheet=sheet,count=count,surface_area_m2=area,target_area_m2=ref.area,side_edges=curb,contact=pavement_controls,shape=base_map[code],
             source='000049 entry-gridded-stone-paving and way/1554389150' if code=='049'else'000289 SITE-west-approach-decks and way/300949482',
             status='inferred_paving_connections')
        assert count>5 and len(pavement_controls)==count
        print('infill',code,'parts',count,'contact',area,ref.area)
    np.savez_compressed(D/'两处门坪接砖.npz',**store)
    write(D/'两处门坪接砖.json',dict(controls=report,source=digest(D/'地表转接.npz'),sha=digest(D/'两处门坪接砖.npz')))
if __name__=='__main__':build()
