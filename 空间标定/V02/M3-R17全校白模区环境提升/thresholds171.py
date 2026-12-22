"""Detailed, metre-based correction to the existing 139 west well and 012 south porch.
Coordinates are read from the distributed assets. The two constructions have different sections.
"""
from route_real171 import *
import numpy as np
from shapely.geometry import GeometryCollection,Point,Polygon,box
from shapely.ops import unary_union
SITE_INPUT='216fc46985abd9df67610d972bf0582e9b3191a76bd317d99af87100ffe0e218'
PARENT=SPACE/'合并后回读'
TARGET=SPACE/'台阶及阳台修订'
TARGET.mkdir(exist_ok=True,parents=True)
def baseline():
    set_mode(False)
    assert probe.INDEXED['parent']==SITE_INPUT
def interval(code,name):
    desc,t,ids,fx,kinds,ns,z,flat,levels=components(code)
    index=[ix for ix,part in enumerate(desc['parts'])if part['id']==name]
    assert len(index)==1
    pick=(ids==index[0])&flat
    return t[pick],ns[pick],z[pick]
def ease(t):t=np.clip(t,0.,1.);return 3*t**2-2*t**3
class HistoricHouse:
    key='000139';tile='CAMPUS/TERRAIN/0/-1/0';grade={0,63}
    label='西面半地下储物间实梯及入户平台'
    def __init__(self):
        state=itinerary(self.key)
        p=np.array(next(x[2]for x in state[3]if x[0]=='cellar-steps-to-store'))
        e=p[4,:2]-p[3,:2];e/=np.linalg.norm(e)
        self.basis=np.stack([e,[-e[1],e[0]]]);self.org=p[1,:2]
        v,n,z=interval(self.key,'B1-OUTSIDE-STAIR')
        self.geom=v
        loca=(v[:,:,:2]-self.org)@self.basis.T
        self.extent=float(loca[:,:,1].max())
        self.dz=float((p[1,2]-p[-1,2])/14.)
        self.tread=float((p[5,:2]-p[4,:2])@e)
        self.level=float(p[1,2])
        assert len(v)==64 and abs(self.tread-.235714)<.0001 and abs(self.extent-.945)<.0001
        self.x=[-.011,.006,.100,.124,.138,.36,.83,1.30,1.78,2.28,2.82,3.183,3.396,3.80,4.015,4.050,4.115]
        self.y=[-.943,-.927,-.906,-.881,-.69,0.,.69,.881,.906,.927,.943]
    def how(self,x,y,z):
        # A continuous bearing column below each existing nosing stays inside the stone tread.
        # Returns only in the previously modelled paired retaining walls.
        line=max(19.9449,22.073-(x-.124)*self.dz/self.tread)
        bearing=np.interp(x,[-.011,.006,.100,.124],[self.level,self.level-.025,self.level-.072,22.073]) if x<.124 else line
        ax=ease((x+.011)/.015)*ease((4.115-x)/.064)
        span=.933 if x<.108 else .943
        ay=ease((span-abs(y))/(span-.906))
        if abs(y)>=.943-1.e-7 or x<=-.011+1.e-7 or x>=4.115-1.e-7:return z
        if x<=.0351:return min(z,self.level-.006*ax*ay)
        return z-ax*ay*max(0.,z-bearing)
    @property
    def sight(self):
        points=[];slots=[]
        # Between each pair of physical nosings, five stations along the tread over 1.74 m of travel width.
        for j in range(14):
            for x in (.114+(np.array([.13,.26,.51,.71,.92])+j)*self.tread):
                for y in np.linspace(-.865,.865,19):
                    points.append([x,y]);slots.append(self.level-(j+1)*self.dz)
        for x in np.linspace(3.435,4.215,25):
            for y in np.linspace(-.519,.519,15):
                points.append([x,y]);slots.append(self.level-14*self.dz)
        return np.array(points),np.array(slots)
class SouthStone:
    key='000012';tile='CAMPUS/TERRAIN/0/1/0';grade={-1}
    label='南面原后勤门宽石台'
    def __init__(self):
        t,n,z=interval(self.key,'south-service-landing')
        self.geom=t
        self.org=t[:,:,:2].mean((0,1))
        e=t[0,2,:2]-t[0,1,:2];e/=np.linalg.norm(e)
        self.basis=np.stack([[-e[1],e[0]],-e])
        assert self.basis[0,0]>.98 and np.allclose(np.ptp((t[:,:,:2]-self.org)@self.basis.T,axis=(0,1)),[2.36,1.065],atol=.0001)
        self.level=float(z.max())
        self.x=[-2.06,-1.85,-1.57,-1.34,-1.196,-1.15,-.57,0.,.57,1.15,1.196,1.34,1.57,1.85,2.06]
        self.y=[-1.92,-1.667,-1.40,-1.19,-.954,-.758,-.611,-.537,-.35,0.,.35,.54,.623,.68,.76,.90]
    def how(self,x,y,z):
        ax=ease((2.06-abs(x))/.864)
        ay=ease((y+1.92)/1.383)*ease((.90-y)/.273)
        return z-ax*ay*max(z-(self.level-.014),0.)
    @property
    def sight(self):
        x,y=np.meshgrid(np.linspace(-1.179,1.179,65),np.linspace(-.531,.531,30))
        return np.c_[x.ravel(),y.ravel()],np.full(x.size,self.level)
def cells(source):
    x=source.x;y=source.y
    return [box(a,c,b,d)for a,b in zip(x,x[1:])for c,d in zip(y,y[1:])]
def emit(source):
    meta=probe.INDEXED['objects']
    tile=next(i for i,q in enumerate(meta)if q['key']==source.tile)
    info=meta[tile]
    raw,ids,mat,kind=probe.land(tile)
    v=raw.astype('d')
    x,y=source.x,source.y
    local=(v[:,:,:2]-source.org)@source.basis.T
    outline=box(x[0],y[0],x[-1],y[-1])
    eligible=np.flatnonzero((local[:,:,0].max(1)>x[0])&(local[:,:,0].min(1)<x[-1])&(local[:,:,1].max(1)>y[0])&(local[:,:,1].min(1)<y[-1]))
    rect=cells(source)
    tree=sh.STRtree(rect)
    payload=[];edits=[];idx=[];owners=[];cell_retained=[];w=0.
    for j in eligible:
        p=local[j];face=Polygon(p)
        if face.area<1.e-8 or not outline.intersects(face):continue
        normal=np.cross(v[j,1]-v[j,0],v[j,2]-v[j,0])
        group=[face.difference(outline)]+[face.intersection(rect[k])for k in tree.query(face,predicate='intersects')]
        if kind[j] not in source.grade:raise AssertionError((source.key,'unauthorised class',kind[j]))
        if source.key=='000139' and kind[j]==63:
            assert face.intersection(outline).bounds[2]<.0351 and np.max(abs(v[j,:,2]-source.level))<.0001
        single=[];variant=[];amount=0.
        for part in group:
            for geom in pieces(part):
                if geom.area<1.e-9:continue
                src=[geom] if len(geom.exterior.coords)==4 and not geom.interiors else sh.constrained_delaunay_triangles(geom).geoms
                for triangle in src:
                    if triangle.area<1.e-9:continue
                    pp=np.array(triangle.exterior.coords[:3])
                    xy=pp@source.basis+source.org
                    ht=v[j,0,2]-(xy-v[j,0,:2])@normal[:2]/normal[2]
                    new=np.array([source.how(a,b,z)for (a,b),z in zip(pp,ht)])
                    volume=triangle.area*(ht-new).mean()
                    assert volume>=-1.e-8
                    amount+=volume
                    tri=np.c_[xy,new]
                    if np.cross(tri[1]-tri[0],tri[2]-tri[0])[2]<0:tri=tri[::-1]
                    single.append(tri);variant.append(int(source.key)if np.max(ht-new)>.000005 else 0)
        if not any(variant):continue
        seg=np.asarray(single)
        ar=np.cross(seg[:,1]-seg[:,0],seg[:,2]-seg[:,0])[:,2]/2
        assert np.all(ar>0)and abs(ar.sum()-face.area)<.000002
        payload.extend(single);owners.extend(variant);idx.extend([len(edits)]*len(single));edits.append(j);w+=amount
    selection=np.array(edits,'i');reps=np.asarray(idx,'i')
    path=TARGET/(source.key+'-候选.npz')
    np.savez_compressed(path,raw=v[selection],ids=ids[selection],new=np.asarray(payload),
        indices=ids[selection[reps]],source_triangle=reps,owners=np.array(owners,'i'))
    return dict(code=source.key,label=source.label,source=info['key'],tile_index=tile,src_file=info['sha'],datum=probe.INDEXED['parent'],
          world_extent=mapping(Polygon(np.array(outline.exterior.coords)@source.basis+source.org)),origin_xy_m=source.org,basis=source.basis,
          local_x_m=source.x,local_y_m=source.y,ceiling_cut_integral_display_m3=w,original_triangles=len(selection),descendants=len(idx),
          file=path.name,sha256=digest(path),estimated='只在既有实体范围或短接坡面修订显示层，原踏步、台面及校道原样保留。')
def check(source,changed=False,actual_path=None):
    controls,zs=source.sight
    actual=controls@source.basis+source.org
    g=Ground((actual.min(0)-3.,actual.max(0)+3.))
    if changed and actual_path is None:
        pack=np.load(TARGET/(source.key+'-候选.npz'))
        j=match(g.xyz,pack['raw'])
        use=np.ones(len(g.xyz),bool);use[j]=False
        g.xyz=np.concatenate([g.xyz[use],pack['new'].astype('f').astype('d')])
        g.xyz=g.xyz[np.cross(g.xyz[:,1]-g.xyz[:,0],g.xyz[:,2]-g.xyz[:,0])[:,2]>1.e-8]
        g.prepare()
    if actual_path is not None and source.key=='000012':
        f=actual_path/'哲生堂南侧极小原面.npz'
        assert digest(f)==read(VER/'哲生堂南口小三角回读.json')['sha']
        g.xyz=np.vstack([g.xyz,np.load(f)['tri']]);g.prepare()
    readback,top=g.sample(actual)
    assert np.isfinite(readback).all()
    real=object.__new__(Walk);real.xyz=source.geom;real.prepare()
    floor,fid=real.sample(actual)
    above=readback-floor
    assert np.max(abs(floor-zs))<.0001
    return dict(profile=source.label,samples=len(actual),terrain_above=int(sum(above>.0001)),highest_relative_m=float(np.max(above)),lowest_relative_m=float(np.min(above)),
        maximum_tread_error=float(np.max(abs(floor-zs))),physical_platform=float(zs.max()),bottom=float(zs.min()),worst_sample=[*actual[np.argmax(above)],max(above)])
def main():
    baseline()
    receipts={}
    for f in [HistoricHouse,SouthStone]:
        t=f();memo=emit(t)
        memo['before']=check(t)
        memo['after']=check(t,True)
        print(t.key,memo['original_triangles'],memo['descendants'],memo['before'],memo['after'],flush=True)
        assert memo['after']['terrain_above']==0
        receipts[t.key]=memo
    write(TARGET/'两处入口收口控制.json',receipts)
if __name__=='__main__':main()
