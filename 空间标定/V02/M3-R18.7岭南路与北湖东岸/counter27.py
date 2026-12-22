from pave275 import *
# Polycentric campus data use world metres. Each joint follows its own measured road triangle.
class Paving:
 def __init__(self,source):
    self.t=source;self.ps=sh.polygons(source[:,:,:2]);self.index=sh.STRtree(self.ps)
    self.mi=[];self.results=[]
 def sub(self,outline,kind,raiseby):
    if outline.is_empty:return
    for j in self.index.query(outline,predicate='intersects'):
        polygon=self.ps[j].intersection(outline)
        if polygon.area<.000001:continue
        tris=triangles(polygon,self.t[j]);self.mi.extend([kind]*len(tris))
        for t in tris:
            t=t.copy()
            if callable(raiseby):t[:,2]+=raiseby(t[:,:2])
            else:t[:,2]+=raiseby
            self.results.append(t)
 def write(self,tag):
    t=np.array(self.results)
    area2=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2];ok=area2>2e-7
    v,f=np.unique(t[ok].reshape(-1,3).astype('f'),axis=0,return_inverse=True);f=f.reshape(-1,3)
    cells=v[f].astype(float)
    planarea=np.cross(cells[:,1]-cells[:,0],cells[:,2]-cells[:,0])[:,2]
    live=planarea>2.e-8
    assert np.abs(planarea[~live]).sum()<.00005
    keep=np.flatnonzero(ok)[live]
    f=f[live]
    stat=dict(rounded_slivers=int((~live).sum()),name=tag,vertices=len(v),faces=len(f),area=float(planarea[live].sum()*.5),min_z=float(v[:,2].min()),max_z=float(v[:,2].max()))
    np.savez_compressed(TEMP/(tag+'.npz'),v=v,f=f.astype('i'),mi=np.array(self.mi,'i')[keep])
    print(stat,flush=True)
    return stat
def tiled(t,x,d,offset,ab,cd,spacing,zone=None,walkway=False):
 finish=Paving(t)
 L,B=spacing;rs=np.random.default_rng(261228)
 def rect(a,b,c,e):
    return Polygon([offset+i*x+j*d for i,j in [(a,c),(b,c),(b,e),(a,e)]])
 for j,u in enumerate(np.arange(cd[0],cd[1],B)):
    z=min(cd[1],u+B)
    for h in np.arange(ab[0]-L*(j%2)/2,ab[1],L):
        a=max(h,ab[0]);b=min(h+L,ab[1])
        if b-a<.06 or z-u<.06:continue
        shape0=rect(a+.0027,b-.0027,u+.0027,z-.0027)
        if zone is not None:
            shape0=shape0.intersection(zone)
            if shape0.area<.001:continue
        index=2 if walkway and j==0 else int(rs.choice([1,1,1,1,3,3,4,4,5]))
        # Main course, 1.2 mm bevel and grey-brown mortar face between independent flags.
        z0=rs.uniform(.00365,.00427)
        finish.sub(shape0,index,z0)
 return finish
def pads():
 sys.path.insert(0,str(east));import basis351 as b
 results=[]
 for k,grid in [('shop',(.69,.43)),('post_approach',(.595,.39)),('dorm',(.59,.39))]:
    t=np.load(TEMP/f'contour351_{k}.npz')['v'][np.load(TEMP/f's351_{k}.npz')['f']].astype(float)
    v=t.reshape(-1,3);q=np.array([b.local(*x[:2])for x in v])
    mn=q.min(0)-.062;mx=q.max(0)+.069
    ab=[mn[0],mx[0]];cd=[mn[1],mx[1]]
    finish=tiled(t,np.array(b.AXIS),np.array(b.NORTH),np.array(b.ORIGIN),ab,cd,grid)
    results.append(finish.write('STONE351_'+k))
 write(TRACE/'351面层.json',results)
def marketplace():
 # Do not extend the active building's own apron. The active service strip and ten bays keep free width.
 outer=boxuv(-1.25,66.19,-4.11,-.82)
 # Retain the two edge trees at Songyuan. Leave the root flares open on the landscape side.
 wells=[Point(loc(64.82987,-.66038)).buffer(.602,quad_segs=14),Point(loc(59.80430,-.72357)).buffer(.497,quad_segs=14)]
 outer=outer.difference(sh.union_all(wells))
 from aisle27 import alignment
 points,beds=alignment()
 write(TRACE/'园东路三株.json',points)
 strip=support.intersection(outer).buffer(0)
 strip=max(sh.get_parts(strip),key=lambda p:p.area).simplify(.00004)
 print('public pad',strip.area,strip.bounds,'distance',land.distance(strip),'cross',road_surface.intersection(strip).area,flush=True)
 assert strip.area>110 and land.distance(strip)>2 and road_surface.intersection(strip).area<.001
 zone=boxuv(-.12,47.55,-.82,.17).union(strip)
 # Include the interior in exclusion masks but keep grade under the supported building itself.
 full=sh.union_all([zone,shape(bodies['000275']['shape']).buffer(.2)])
 avoidance(full,'275')
 clipped(strip,[61],'275')
 foundation=Paving(dirt)
 foundation.sub(strip.difference(beds),0,0.)
 foundation.sub(beds,8,0.)
 results=[foundation.write('STONE275_base')]
 finish=tiled(dirt,bank,wall,origin,[-1.25,66.19],[-3.095,-.82],(.618,.379),strip.difference(beds.buffer(.064)),True)
 finish.sub(beds.buffer(.061).difference(beds),2,.007)
 results.append(finish.write('STONE275_sidewalk'))
 # The retained yellow centreline breaks at the existing crossings. The optical white bars are
 # taken from the night street direction, they are not a synthetic zebra crossing over every side path.
 print('road uid',np.unique(acol),flush=True)
 y=asphalt[acol==3];mark=Paving(y)
 def center(s):return -5.058-s*.00568
 def band(a,b,u,v):return Polygon([loc(a,u+center(a)),loc(b,u+center(b)),loc(b,v+center(b)),loc(a,v+center(a))])
 for a,b in [(-8.5,-1.0),(2.8,29.1),(31.4,62.5)]:
    mark.sub(band(a,b,-.046,.046),6,.0025)
 for a in np.linspace(-.57,2.49,8):
    mark.sub(band(a,a+.166,-2.07,2.07),7,.0028)
 for d in [28.9,29.38,29.86,30.34,30.82]:
    mark.sub(band(d,d+.142,-2.12,2.12),7,.0028)
 results.append(mark.write('STONE275_line'))
 report=dict(objects=results,n=11,sidewalk=sh.to_wkt(strip,rounding_precision=6),
             alignment='vlog-walk-23 07:38–42，商铺外连续硬面、路侧树位空隙、黄线和浅色横向标识可辨。横线数量、路砖分格和颜色为推定；北侧终点为现铺校道，南通松园路。')
 write(TRACE/'园东路商铺步道.json',report)
if __name__=='__main__':pads();marketplace()
