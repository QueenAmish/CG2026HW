"""R17 separate display proposal for a grass bank constrained by the actual bottom step and through lane."""
from project17 import *
from contact_grid17 import axes, get_mesh, Mesh, A, p
import numpy as np
import shapely as sh
def ease(a):
    a=np.clip(a,0,1)
    return a*a*(3-2*a)
def calc():
    m,v,f,idx=get_mesh()
    n,t=axes()
    zroad=lambda s,u:m.sample(p(s,u))[0]
    face_idx=idx[f[idx,3]==159]
    grassy=np.unique(f[face_idx,:3])
    others=idx[f[idx,3]!=159]
    hard=np.unique(f[others,:3])
    # Match duplicated sliver boundary vertices. Never change the primary road or the upper stone pavement.
    step=v[grassy,:2]-A
    s,u=step@n,step@t
    from scipy.spatial import cKDTree
    tree=cKDTree(v[hard,:2])
    pin=tree.query(v[grassy,:2])[0]<.0025
    live=(~pin)&(s>1.451)&(s<3.48)&(u>-.78)&(u<10.19)
    ids=grassy[live];s=s[live];u=u[live]
    west=np.arange(2.62,3.758,.004)
    along=np.arange(-.89,10.42,.058)
    runs=np.broadcast_to(west,(len(along),len(west)))
    pts=p(runs,along[:,None])
    sub,ii=m.sample(pts.reshape(-1,2))
    present=(f[idx[ii],3]==144).reshape(runs.shape)
    rim=np.where(present.any(1),west[present.argmax(1)],3.38)
    def safe(u):return np.interp(u,along,rim)
    road=safe(u)
    upper=zroad(1.45,u)
    lower=zroad(road,u)
    # Short, low retaining return beside existing paved landing.
    # Wall carries the residual step, leaving a bank with a shallow crown and gentle toe.
    span=np.clip(road-1.905,.65,2.15)
    q=np.clip((s-1.905)/span,0,1)
    shoulder=lower+np.minimum((upper-lower)*.86,span*.263)
    drainage=lower+(shoulder-lower)*(1-.70*q-.30*ease(q))
    weight=ease((s-1.45)/.37)*ease((u+.7)/1.32)*ease((10.12-u)/1.52)
    target=weight*drainage+(1-weight)*v[ids,2]
    # Keep bank below all unchanged walking surfaces. No outward toe step.
    change=target-v[ids,2]
    active=(abs(change)>.000025)
    ids=ids[active];target=target[active]
    modified=v.copy();modified[ids,2]=target
    active_faces=face_idx[np.isin(f[face_idx,:3],ids).any(axis=1)]
    assert np.all(f[np.isin(f[:,:3],ids).any(axis=1),3]==159)
    tri=v[f[active_faces,:3]]
    area=np.abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2])*.5
    shifted=modified[f[active_faces,:3]]
    slopes=(shifted[:,:,2]-tri[:,:,2]).mean(1)
    patch=Mesh(modified[f[idx,:3]])
    def zz(s,u):return patch.sample(p(s,u).reshape(-1,2))[0]
    # Rounded sparingly projecting cap, real bedding and separate end faces.
    # Front is on s=1.945; each joint ends in solid mortar, not a through slit.
    def cap(u):
        return zroad(1.453,np.array(u))+.083-.032*ease((np.array(u)-7.73)/1.95)
    ranges=np.array([-.62,-.08,.57,1.30,2.01,2.70,3.4,4.14,4.84,5.54,6.25,6.94,7.58,7.94,8.27,8.55,8.875,9.17,9.46,9.74,9.99])
    span=np.unique(np.concatenate([np.linspace(a,b,9)for a,b in zip(ranges,ranges[1:])]))
    section=np.linspace(1.447,1.97,16)
    foots=np.min(zz(section[None,:],span[:,None]).reshape(-1,len(section)),axis=1)-.095
    safe_cap=cap(span)
    # Cross section top meets the original stone, outer fascia sits slightly in front of the ground.
    verts=[];faces=[];mat=[];controls=[];sheets=[]
    def tube(ss,stand,slot,reverse=False):
        off=len(verts);count=len(ss)
        for a in stand:
            ys=np.array([x[0] for x in ss]);xy=p(ys,a)
            h=float(np.interp(a,span,safe_cap));foundation=float(np.interp(a,span,foots))
            verts.extend([[*xy[i],h+dk if dk is not None else foundation]for i,(sx,dk)in enumerate(ss)])
        for a in range(len(stand)-1):
            start=off+a*count
            for j in range(count):
                j1=(j+1)%count
                faces.append([start+j,start+j1,start+count+j1,start+count+j]);mat.append(slot)
        faces.extend([list(range(off,off+count))[::-1],list(range(off+(len(stand)-1)*count,off+len(stand)*count))]);mat.extend([slot,slot])
    # (s,z) section CCW maps to +u when crossing s then z.
    tube([(1.457,None),(1.926,None),(1.926,-.061),(1.457,-.061)],span,0)
    tube([(1.456,-.064),(1.945,-.064),(1.945,-.009),(1.456,-.009)],span,0)
    for j,(a,b) in enumerate(zip(ranges[:-1],ranges[1:])):
        uu=np.linspace(a+.002,b-.002,9)
        tube([(1.447,-.063),(1.962,-.063),(1.968,-.055),(1.968,-.013),(1.957,-.003),(1.457,.000),(1.447,-.009)],uu,1+j%3)
        # Face blocks with closed, staggered joints. Their lower hem intersects the embedding.
        tube([(1.918,None),(1.941,None),(1.941,-.074),(1.936,-.067),(1.918,-.067)],uu,4+(j%2))
    test=np.linspace(-.61,9.97,151)
    base=zz(1.934,test)
    for a,l,h,b in zip(test,base,np.interp(test,span,safe_cap),np.interp(test,span,foots)):
        controls.append({'xy':p(1.934,a),'station':float(a),'old':float(zroad(1.934,np.array([a]))[0]),'soil':float(l),'bed':float(b),'cap_at_xy':float(h-.00286)})
    assert min(row['soil']-row['bed'] for row in controls)>.03
    assert min(row['cap_at_xy']-row['soil'] for row in controls)>.007
    # Audit exposed soil outside the facing at profile stations using the exact supporting triangles.
    for u in [-.55,.45,1.5,3.2,4.6,6.,7.,7.6,8.25,8.95,9.45]:
        st=np.linspace(-.02,4.80,243)
        pt=p(st,u)
        before,j=m.sample(pt);after,_=patch.sample(pt)
        band=(st[:-1]>1.979)&(st[1:]<safe(u)-.005)
        slope=np.abs(np.diff(np.stack([before,after]),axis=1)/np.diff(st))
        sheets.append({'u':u,'s':st,'before':before,'after':after,'upper':float(cap(np.array([u]))[0]),'road_s':float(safe(u)),
                        'max_grade_exposed':slope[:,band].max(1),'mean_grade_exposed':slope[:,band].mean(1)})
    footprint=sh.Polygon(p([1.441,1.975,1.975,1.441],[-.627,-.627,10.,10.]))
    out={'key':'R17/BANK/000291/WEST/LANDING','revision':'R17','type':'inferred','display_only':True,
        'source_tin':digest(TIN),'axis':{'toe':A,'s':n,'u':t},'unchanged':['R09 first landing control','perimeter and stone pavement','all through-road vertices','all building meshes'],
        'dirty_vertices':len(ids),'area':float(area.sum()),'cut_m3':float(-np.minimum(0,slopes*area).sum()),'fill_m3':float(np.maximum(0,slopes*area).sum()),
        'delta_m':[float(min(target-v[ids,2])),float(max(target-v[ids,2]))],'wall_supports':controls,'profiles':sheets,'footprint':sh.geometry.mapping(footprint),
        'vertices':verts,'faces':faces,'mats':mat,'edits':[[int(i),*v[i],float(z)] for i,z in zip(ids,target)]}
    write(PRE/'一教坡面与压边.json.gz',out)
    write(PRE/'一教压边避让.geojson',{'type':'Feature','properties':{'scope':'V01 local display','status':'inferred','component':out['key']},'geometry':out['footprint']})
    print('west margin',len(ids),round(out['area'],2),round(out['cut_m3'],2),round(out['fill_m3'],2),out['delta_m'])
    print('exposed profiles',[(q['u'],np.round(q['mean_grade_exposed'],3).tolist(),np.round(q['max_grade_exposed'],2).tolist())for q in sheets])
if __name__=='__main__':calc()
