"""Derive the stone facing and broken flags from the actual inherited west bridge."""
from phase171 import *
import numpy as np,math,shapely as sh
from shapely.geometry import Polygon,box,MultiPoint
import random
SRC=ROOT/'道路/园西湖桥白模补件.json.gz'
OUT=PLAN/'园西湖石材.json.gz'
REF=V02/'第16批白模验收记录/工作暂存/restaurant218/私有取证'
def basis():
    data=read(SRC)
    v=next(w for w in read(R09/'冻结空间索引.json')['roads']if w['osm_id']==data['source_osm_way'])
    a,b=np.array(v['geometry_local']['coordinates'])
    direction=(b-a)/np.linalg.norm(b-a);t=np.array([-direction[1],direction[0]])
    return a,np.array([direction,t])
def lay():
    obs=read(SRC);p,r=basis();sol=obs['repairs'];length=obs['distance_along_osm_m']
    v=np.array(sol[0]['vertices']);n=len(v)//2
    st=(v[:,:2]-p)@r.T
    assert abs(st[:n,1]+1.).max()<.001 and abs(st[n:,1]-1).max()<.001
    side=np.c_[st[:n,0],v[:n,2]]
    body=Polygon(side)
    gap=side[:,0].argmax()
    path=side[gap+1:][::-1]
    assert np.max(abs(path[[0,-1],0]-[0,length]))<.001 and np.all(np.diff(path[:,0])>-.001)
    purlin=Polygon(np.r_[path,[[length,17.],[0,17.]]])
    ring=sol[2];rv=np.array(ring['vertices']);rs=np.c_[(rv[:,:2]-p)@r[0],rv[:,2]]
    rim=[]
    for face in ring['faces']:
        p3=Polygon(rs[face])
        if p3.area>1.e-8:rim.append(p3)
    arched=sh.union_all(rim,grid_size=.00001).buffer(.0045)
    masonry=body.difference(arched).difference(purlin.buffer(.092)).buffer(-.0015)
    data=[];rng=random.Random(170317)
    for layer,z in enumerate(np.arange(12.14,14.56,.231)):
        x=.31 if layer%2 else .02
        if layer%2:x-=.61
        while x<length-.05:
            width=rng.uniform(.449,.778)
            part=masonry.intersection(box(x+.0041,z+.0034,x+width-.0041,z+.2276)).simplify(.00009)
            for piece in sh.get_parts(part):
                if not isinstance(piece,Polygon)or piece.area<.00165:continue
                assert not piece.interiors
                data.append(dict(outline=np.asarray(sh.orient_polygons(piece).exterior.coords[:-1]),tone=rng.randrange(5),relief=rng.uniform(.011,.022),base_z=float(z)))
            x+=width
    # Stone joints follow the real step stations. At the approaches the photograph resolves polygonal paving.
    rises=path[1:][abs(np.diff(path[:,0]))<.00001,0]
    assert len(rises)==16
    segments=np.r_[.028,rises,length-.028]
    seeds=np.array([(x+rng.uniform(-.162,.162),y+rng.uniform(-.12,.12))for x in np.arange(.02,length+.39,.414)for y in np.arange(-1.17,1.47,.371)])
    cells=sh.voronoi_polygons(MultiPoint(seeds)).geoms
    stones=[]
    for c in cells:
        l,b,x,d=c.bounds
        for i,(a,f)in enumerate(zip(segments,segments[1:])):
            if (i not in [0,8,16]) or x<a or l>f:continue
            piece=c.intersection(box(a+.0028,-.867,f-.0028,.867)).buffer(-.0039,join_style='mitre')
            for chip in sh.get_parts(piece):
                if chip.area<.004 or not isinstance(chip,Polygon):continue
                shape=sh.orient_polygons(chip).simplify(.0002)
                if not shape.is_empty:stones.append(dict(outline=np.asarray(shape.exterior.coords[:-1]),tone=rng.randrange(5)))
    source=[]
    for s in [16,19,22,49,52]:
        f=REF/('westlake26_%03d.jpg'%s)
        source.append(dict(seconds=s,sha256=digest(f),license='仅工作站实物核图，交付不附原帧'))
    info=dict(location='园西湖东南石桥，康乐园餐厅与岸边道路之间',source_osm_way='way/301319408',
        url='https://n.oeeee.com/nvideo/BAAFRD0000202608031637727',images=source,
        controls='按2026年8月南都同址片，沿用桥轴及接岸步面。00:16、00:19、00:22可辨转折的深色石栏压顶、浅色瓶柱和柱帽球、弧形券口与驳岸砌块。00:49、00:52可辨多边形铺石和阶梯。',
        unknowns='桥位、阶面沿用现有场景。原三拱的跨长和拱高、栏柱和石件尺度、雕细与清洗风化程度未实测。',
        correction='此前实墙栏板在本显示层退回。按照片透空，独立模型复查。未改变桥心线、承托、各级起讫点和已有通行层位。',
        source_hash=digest(SRC),length_m=length,estimated_width_m=2.,reference_frame=[p,r],steps=rises,
        course_m=.231,facings_per_side=len(data),upper_irregular_flags=len(stones))
    write(OUT,dict(facings=data,stones=stones,deck=path,origin=p,frame=r,steps=rises,length=length))
    write(TAGS/'西湖桥形制与取证.json',dict(**info,derived=digest(OUT)))
    print(len(data),len(stones),n,rises.tolist(),path[0].tolist(),path[-1].tolist())
if __name__=='__main__':lay()
