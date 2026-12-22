"""Read the actual cut edges where four existing terrain owners stop at different bounds."""
import numpy as np
from scipy.spatial import cKDTree,Delaunay
from shapely.geometry import box,LineString,Point
import shapely as sh
from project_r16 import *

def run():
    edges=[]
    with np.load(WORK/"衔接支承.npz") as d:
        for k in ("a00","a01","a03","a05","a12"):
            t=d[k]
            ok=(t[:,:,0].min(1)<163.16)&(t[:,:,0].max(1)>157.86)&(t[:,:,1].min(1)<429.4)&(t[:,:,1].max(1)>390.58)
            edges.append(t[ok])
    prior=np.vstack(edges)
    prior_tin=sh.union_all(sh.polygons(prior[:,:,:2]),grid_size=.00001)
    missing=max(sh.get_parts(box(157.97,390.68,163.03,429.12).difference(prior_tin)),key=lambda x:x.area)
    missing=missing.intersection(box(158.,390.79999,163.,429.08271))
    corners=np.array(missing.exterior.coords)[:-1]
    text=prior.reshape(-1,3)
    tree=cKDTree(text[:,:2])
    ds,idx=tree.query(corners)
    heights=text[idx,2]
    for i in np.flatnonzero(ds>.002):
        x,y=corners[i]
        # A cut at another owner's corner may fall inside a longer terrain edge.
        best=(1000,0.)
        for side in np.stack([prior,prior[:,[1,2,0]]],axis=-2).reshape(-1,2,3):
            a,b=side;v=b-a
            u=np.clip((np.array([x,y])-a[:2])@v[:2]/max(1e-10,v[:2]@v[:2]),0.,1.)
            p=a+u*v
            best=min(best,(np.linalg.norm(p[:2]-[x,y]),p[2]))
        heights[i]=best[1]
    boundaries=np.column_stack((corners,heights))
    def along(x):
        p=boundaries[abs(boundaries[:,0]-x)<.0001]
        p=p[np.argsort(p[:,1])]
        return lambda y:np.interp(y,p[:,1],p[:,2])
    l=along(158.);r=along(163.)
    # Station the infill in 0.27m strips for editable, continuously graded surfaces.
    x,y=np.meshgrid(np.linspace(158.255,162.745,18),np.arange(391.005,428.88,.25))
    u=(x-158.)/5
    z=(1.-u)*l(y)+u*r(y)
    for yy,sel,d in ((390.8,boundaries[:,1]<390.85,y-390.8),(429.064,boundaries[:,1]>428.9,429.064-y)):
        p=boundaries[sel];p=p[np.argsort(p[:,0])]
        linear=(1.-u)*l(yy)+u*r(yy)
        z+=np.clip(1.-d/1.45,0.,1.)**2*(np.interp(x,p[:,0],p[:,2])-linear)
    grid=np.vstack([boundaries,np.column_stack([a.ravel() for a in (x,y,z)])])
    _,keep=np.unique(np.round(grid[:,:2],5),axis=0,return_index=True)
    grid=grid[keep]
    tri=grid[Delaunay(grid[:,:2]).simplices]
    cen=tri.mean(1)
    tri=tri[sh.contains_xy(missing,cen[:,0],cen[:,1])]
    all_area=sh.union_all(sh.polygons(tri[:,:,:2]))
    diff=missing.symmetric_difference(all_area).area
    assert diff<.003,diff
    # Join the east branch and the continuation of the paired path along the original alignment.
    streets=read(R09/"冻结空间索引.json")["roads"]
    def segment(osm):
        return sh.geometry.shape(next(r["geometry_local"] for r in streets if r["osm_id"]==osm)).intersection(box(153,404,166,443))
    axis=segment("way/300949482")
    branch=segment("way/301016490")
    stone=axis.buffer(1.93);service=branch.buffer(1.15).difference(stone)
    paving=sh.union_all([stone,service])
    strip=paving.buffer(.14).difference(paving)
    parts={}
    regions=[]
    for k,g in [("stone",stone),("service",service),("edge",strip)]:
        q=g.intersection(missing)
        regions.append(q)
        parts[k]=q
    parts["bank"]=missing.difference(paving.buffer(.14))
    out={"terrain":tri}
    for k,region in parts.items():
        d=[];units=[]
        if k!="bank":
            line=branch if k=="service" else axis
            start,end=np.asarray(line.coords)[[0,-1]]
            vec=(end-start)/np.linalg.norm(end-start);perp=np.array([-vec[1],vec[0]])
            v0=np.array([157.886027,424.325994])
            a=(corners-v0)@vec;b=(corners-v0)@perp
            if k=="stone":
                q=[]
                for i in range(int(np.floor(a.min()/.60)),int(np.ceil(a.max()/.60))):
                    for j in range(-3,3):
                        v=v0+i*vec*.60+j*perp*.64333
                        cell=sh.Polygon([v+vec*dx+perp*dy for dx,dy in ((.002,.002),(.598,.002),(.598,.64133),(.002,.64133))])
                        unit=cell.intersection(region)
                        if unit.area>.00001:q.append(unit)
            else:q=[region]
        else:q=[region]
        terrain=sh.polygons(tri[:,:,:2]);index=sh.STRtree(terrain)
        for no,geom in enumerate(q):
            for t in index.query(geom,predicate="intersects"):
                p=terrain[t].intersection(geom)
                if p.area<.0000001:continue
                plane=np.linalg.solve(np.column_stack((tri[t,:,:2],np.ones(3))),tri[t,:,2])
                for piece in sh.get_parts(sh.constrained_delaunay_triangles(p)):
                    if piece.area<.0000001:continue
                    xy=np.array(piece.exterior.coords[:3])
                    if not piece.exterior.is_ccw:xy=xy[::-1]
                    d.append(np.column_stack([xy,xy@plane[:2]+plane[2]]));units.append(no)
        out[k]=np.array(d);out[k+"_panel"]=np.array(units,np.int32)
    np.savez_compressed(REVIEW/"东支路交接面.npz",**out)
    write(REVIEW/"东支路交接计算.json",{"status":"inferred","source":digest(WORK/"衔接支承.npz"),
        "infill_m2":missing.area,"terrain_difference_m2":diff,"hole_bounds":missing.bounds,
        "paths":["way/300949482","way/301016490"],"surface_areas_m2":{k:g.area for k,g in parts.items()},
        "boundary_nodes":len(corners),"top_triangles":len(tri)})
    print("infilled",missing.area,"difference",diff,len(tri))
if __name__=="__main__":run()
