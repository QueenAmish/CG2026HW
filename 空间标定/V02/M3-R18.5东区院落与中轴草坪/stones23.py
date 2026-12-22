from stage23 import *
from interface22 import Sheet
from shapely.ops import substring
from shapely.geometry import Point
def quad(a,b,c,d):return Polygon([a,b,c,d]).buffer(0)
def plate23():
 pav=geo('plaza');pieces=[];doc={}
 atlas=raw(126)[0];t,m=raw(127)
 ground=np.vstack([atlas,t[m==5]])
 def patch(p,tri,sink=.02):
    c=p.bounds
    good=(tri[:,:,:2].min(1)<np.array(c[2:])+.01).all(1)&(tri[:,:,:2].max(1)>np.array(c[:2])-.01).all(1)
    sheet=Sheet(solid(tri[good]),pieces);sheet.put(p,.0014,sink,6)
    return sheet
 sheet=patch(pav,ground)
 # Edging split along measured and curved runs. All slab corners are solved on each original supporting triangle.
 localp=tolocal(pav)
 # Patterned double border following a clipped signed distance from the lawn boundary.
 # Adjacent straight segments are mitred by Voronoi partitions. Avoid duplicate masonry at concave elbows.
 wall=localp.difference(localp.buffer(-.253,quad_segs=8))
 q=localp.exterior;n=round(q.length/.68)
 stations=np.array([q.interpolate(q.length*(k+.5)/n).coords[0] for k in range(n)])
 cells=sh.get_parts(sh.voronoi_polygons(sh.multipoints(stations),extend_to=box(-29,-5,30,32)))
 for j,c in enumerate(cells):
    a=c.intersection(wall).buffer(-.0028,quad_segs=2,join_style=2)
    if not a.is_empty:sheet.put(toworld(a),.009,.010,4+j%2)
 base=localp.buffer(-.255,quad_segs=8)
 rng=np.random.default_rng(185)
 # Broad coursed slabs, darker double band at the transition to the lowered porch.
 for y in np.arange(1.68,25,.535):
    row=int(round((y-1.68)/.535))
    for x in np.arange(-24.35+.405*(row%2),25,.81):
        r=box(x+.0026,y+.0026,x+.8074,y+.5324)
        p=base.intersection(r)
        if p.area<.000008:continue
        j=int(rng.choice([0,0,0,1,1,1,1,2,2,3]))
        if row in (3,4)and abs(x)<12.:j=4 if row==3 else 2
        sheet.put(toworld(p),.0076,.008,j)
 doc['plaza']=dict(n=len(pieces),source=[126,127],m2=pav.area)
 write(WORK/'apron.json.gz',pieces)
 print(doc,flush=True)
 pieces=[];paths=[]
 for key in ['472','485','495']:
    layer=geo('path'+key);axis=geo('line'+key)
    triangle=field(299 if key=='495'else 296)
    sheet=patch(layer,triangle,.022);n=round(axis.length/.49)
    def cross(t):
        p=np.array(axis.interpolate(np.clip(t,0.,axis.length)).coords[0])
        m=np.array(axis.interpolate(np.clip(t-.09,0.,axis.length)).coords[0]);r=np.array(axis.interpolate(np.clip(t+.09,0.,axis.length)).coords[0])
        u=r-m
        if np.linalg.norm(u)<.001:
            if t<0:u=np.array(axis.interpolate(.15).coords[0])-p
            else:u=p-np.array(axis.interpolate(axis.length-.15).coords[0])
        u=u/np.linalg.norm(u)
        p+=u*(t-np.clip(t,0.,axis.length));return p,np.array([-u[1],u[0]])
    # Project station lines onto the original TIN, trimming the road junction at the exact service edge.
    left=layer
    for j in range(n):
        q0,q1=axis.length*j/n,axis.length*(j+1)/n
        a,u=cross(q0+.002 if j else -.3);b,v=cross(q1-.002 if j<n-1 else q1+.55)
        basis=[-1.2,-.756,-.252,.252,.756,1.2]
        for z,(y0,y1)in enumerate(zip(basis,basis[1:])):
            y0+=.002;y1-=.002
            cut=quad(a+u*y0,b+v*y0,b+v*y1,a+u*y1).intersection(left)
            if cut.area>1e-6:
                sheet.put(cut,.0082 if z in (0,4)else .007,.009,4 if z in (0,4)else int(rng.integers(0,4)))
                left=left.difference(cut)
    paths.append(dict(id=key,n=n,plan_m2=layer.area,filled_ratio=1.-left.area/layer.area))
 write(WORK/'joins.json.gz',pieces)
 doc['new_paths']=paths;print(doc,flush=True)
 write(QA/'实铺参数.json',doc)
if __name__=='__main__':plate23()
