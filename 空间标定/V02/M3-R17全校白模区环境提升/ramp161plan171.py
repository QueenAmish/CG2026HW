"""Split the 161 approach into actual bearing triangles. The steep side area is not a road."""
from phase171 import *
import shapely as sh,numpy as np,math
from shapely.geometry import box,Polygon,mapping
from collections import defaultdict
PLANFILE=PLAN/'161南廊复核.npz'
OUTPUT=PLAN/'161门前路面实铺.npz'
INFO=VER/'161坡面方案.json'
def dimensions():
    q=read(VER/'161门廊承托预审.json')
    return np.array(q['origin']),np.array(q['axes']),q['entry']['glazed_door_center_x']
def tiles():
    # Keep a continuous vehicular crossing below and an unobstructed approach in the middle.
    rng=np.random.default_rng(161348)
    for j in range(16):
        v=-9.197+5.170*j/16.
        x=-3.346-.286*(j%2)
        while x<3.335:
            x1=max(-3.346,x);x2=min(x+.6084,3.346)
            if x2-x1>.07:
                yield box(x1+.00186,v+.00182,x2-.00186,v+5.170/16-.00182),int(rng.integers(0,5)),.0082
            x+=.6084
    for side in (-1.,1.):
        for j in range(8):
            v=-9.197+5.170*j/8.
            x,y=sorted([side*3.351,side*3.546])
            yield box(x,v+.0022,y,v+5.170/8-.0022),5,.0145
        # Small open joints at the very lowest and highest point release the wash.
        for j in range(6):
            v=-9.035+4.81*j/6.
            x,y=sorted([side*3.557,side*3.676])
            yield box(x,v+.0018,y,v+4.81/6-.0018),6,.082
def run():
    origin,r,xc=dimensions();a=np.load(PLANFILE)
    base=a['xyz'];use=base[a['mat']==6].copy();use[:,:,0]-=xc
    geom=sh.polygons(use[:,:,:2])
    tree=sh.STRtree(geom)
    grad=np.cross(use[:,1]-use[:,0],use[:,2]-use[:,0]);grad/=grad[:,2:]
    large=[];chips=[];under=[];checks=[];counts=[];tag=[];where=[]
    total=0
    for i,(shape,slot,delta)in enumerate(tiles()):
        body={};tri=[]
        for m in tree.query(shape,predicate='intersects'):
            part=shape.intersection(geom[m])
            if part.area<1.e-7:continue
            v=np.asarray(part.exterior.coords[:-1]);f0=use[m,0];h=f0[2]-(v-f0[:2])@grad[m,:2]
            seq=[]
            for q,z in zip(v,h):
                token=(round(float(q[0]),6),round(float(q[1]),6))
                if token not in body:body[token]=(len(body),z)
                seq.append(body[token][0])
            poly=list(dict.fromkeys(seq))
            for j in range(1,len(poly)-1):
                ids=[poly[0],poly[j],poly[j+1]]
                tri.append(ids)
        if not tri:continue
        v=np.array([[x,y,z]for (x,y),(k,z) in body.items()])
        f=np.asarray(tri,'i')
        n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        f[n[:,2]<0]=f[n[:,2]<0][:,::-1];f=f[abs(n[:,2])>1.e-9]
        edge=defaultdict(list)
        for t in f:
            for aa,bb in zip(t,np.roll(t,-1)):edge[tuple(sorted([aa,bb]))].append((aa,bb))
        assert max(map(len,edge.values()))<=2
        return_edges=[data[0]for data in edge.values() if len(data)==1]
        upper=v.copy()
        fade=np.clip(np.minimum((upper[:,1]+9.2)/.422,(-4.025-upper[:,1])/.35),0.,1.)
        upper[:,2]+=.0035+(delta-.0035)*fade
        lower=v.copy();lower[:,2]-=.018
        if slot==6:lower[:,2]-=.035
        pts=np.r_[upper,lower];pts[:,0]+=xc
        pts=pts@r+origin
        st=len(large);nv=len(v)
        large.extend(pts)
        chips.extend(f+st);tag.extend([slot]*len(f));under.extend(f[:,::-1]+st+nv)
        sides=[[aa+nv+st,bb+nv+st,bb+st,aa+st]for aa,bb in return_edges]
        under.extend([[x,y,z]for x,y,z,w in sides]);under.extend([[x,z,w]for x,y,z,w in sides])
        counts.append([i,slot,len(f),len(pts)])
        for j,tc in enumerate(f):
            where.append([int(i),int(slot)])
            checks.append([*(pts[tc].mean(0)),float(v[tc,2].mean())])
        total+=float(shape.area)
    outer=use[abs(use[:,:,0].mean(1))>3.55]
    strip=outer.copy();strip[:,:,0]+=xc;strip=strip@r+origin
    xyz=np.asarray(large)
    np.savez_compressed(OUTPUT,v=xyz,f=chips,skirts=under,t=tag,weights=checks,shoulder=strip,component=where)
    info=dict(plan_sha=digest(OUTPUT),support=digest(PLANFILE),element_count=len(counts),surface_m2=total,control_faces=len(chips),
              entrance_clear_width_m=6.692,portico_reference_z_m=10.62,shoulder_faces=len(outer),tile_details=counts,
              basis='用上轮实际灰坡逐三角拟合。保留中线及门槛高度，陡侧带按邻接土坡收口。路面材料、压边和分缝为推定。')
    write(INFO,info)
    # Terrain samples stay forbidden on the hard surface, including the prior 125 mm gap.
    shape=Polygon((np.array([[-3.69,-9.2],[3.69,-9.2],[3.69,-3.88],[-3.69,-3.88]])+[xc,0.])@r[:2,:2]+origin[:2])
    write(VER/'161南门坡道排让.geojson',dict(type='FeatureCollection',features=[dict(type='Feature',geometry=mapping(shape),properties={'kind':'paving'})]))
    print('dorm approach',len(counts),total,len(large),len(chips),len(under))
if __name__=='__main__':run()
