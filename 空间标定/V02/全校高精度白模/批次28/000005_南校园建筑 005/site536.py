"""Original signed R17.1 region and toe registers for the three doors of Straight Hall."""
import sys,os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='1'
sys.dont_write_bytecode=True
from align536 import *
import numpy as np
import shapely as sh
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
R=HERE.parents[2]/'M3-R17全校白模区环境提升'
sys.path.insert(0,str(R));sys.argv.append('current')
import floor_after171 as rr
rr.set_mode(False)
g=rr.Ground([[-56,15],[62,86]])
assert rr.probe.INDEXED['parent']==SURFACE
def ground(x,y):
    z,idx=g.sample([xy(x,y)]);return float(z[0])
def road(key,dim):
    u=dim['width']/2;edge=dim['axis']
    def p(v,t=0,z=None):
        a,b=loc(key,t,v)
        return xyz(a,b,ground(a,b)if z is None else z)
    foot=[]
    for t in np.linspace(-u,u,9):
        z=p(edge,t)
        foot.append(dict(bottom=z,top=p(edge,t,dim['first']),rise_m=dim['first']-z[2]))
    near=[p(v)for v in dim['road']]
    h,i=g.sample([near[0][:2]])
    assert int(g.obj[i[0]])in [31,41,135]
    h0=dim['z'];land=dim['apron']
    print(key,'road',near[0],'base',foot[4]['bottom'],'gate',p(dim['wall'],0,h0),'first',min(s['rise_m'] for s in foot),max(s['rise_m']for s in foot))
    return dict(code='000005',number=536,entry=key,ground=SURFACE,center_xy=[OX,OY],basis_uv=control['axes'],
        road=near[0],turns=near[1:],axis=foot[4]['bottom'],west=foot[0]['bottom'],east=foot[-1]['bottom'],first_step=foot,
        first_step_z_m=dim['first'],approach_edges=[p(edge+.065,t)for t in (-u,u)],threshold=p(dim['wall'],0,h0),
        outer_landing=p(land,0,h0),upper_walk=p(land-.5,0,h0),stair_width_m=2*u,step_run_m=(edge-land)/(dim['n']-1),
        apron_m=land-dim['wall'],risers=dim['n'],rounded_risers=0,shell_outline=BODY,entry_outline=outline(key),
        courtyard=[],eaves=ROOF,road_object_index=int(g.obj[i[0]]),
        note='北阶的 west/east 是西东，东西两侧阶为南北。落位按 V01，北门内有上行侧梯和下行中梯。未确认的西侧 B 与 D 小附部未并入。')
def feature(tag,arr,**info):return dict(type='Feature',properties=dict(kind=tag,code='000005',**info),geometry=dict(type='Polygon',coordinates=[arr]))
def triangles(mask):
    for ix in g.space.query(mask,predicate='intersects'):
        layer=g.geom[ix]
        for geo in sh.get_parts(mask.intersection(layer)):
            if geo.geom_type!='Polygon'or geo.area<1.e-8:continue
            for face in sh.get_parts(sh.constrained_delaunay_triangles(geo)):
                if face.area<1.e-9:continue
                coords=np.array(orient(face,1).exterior.coords[:3]);base=g.xyz[ix,0]
                h=base[2]-(coords-base[:2])@g.n[ix,:2]
                yield ix,np.c_[coords,h],face.area
def main():
    raw=[road(k,d)for k,d in ENTRIES.items()]
    write('contacts_R172.json',dict(**raw[0],other_entrances=raw[1:]))
    for row in raw[1:]:write('contacts_R172_'+row['entry']+'.json',row)
    write('建筑与入口外廓.geojson',dict(type='FeatureCollection',features=[feature('main',BODY,source_component='base.walls'),
        *[feature('flight',outline(k),source_component='steps.'+k,entry=k)for k in ENTRIES],feature('eaves',ROOF,source_component='roof.hips')]))
    write('地下层墙芯裁地.geojson',dict(type='FeatureCollection',features=[feature('basement',CUT,source_component='floor.B1',stop_z_m=B1-.211,upper_z_m=18.1,
        reason='施工勘测明确半地下室。仅切墙芯内的公共表层，保留全部外侧道路和门阶，地板高程为工程推定。')]))
    hole=Polygon(CUT);body=Polygon(BODY)
    region=Polygon(ring(-46,43,-27,30))
    clean=[];indices=[];before=[];cutvolume=0.;objects={}
    for ix,tri,a in triangles(region.difference(hole)):
        obj=int(g.obj[ix]);mat=int(g.mat[ix]);clean.append(tri)
        kind='路水'in rr.probe.INDEXED['objects'][obj]['slots'][mat]
        indices.append([int(kind),obj,int(g.face[ix])])
    for ix,tri,a in triangles(hole):
        obj=int(g.obj[ix]);objects[obj]=objects.get(obj,0)+a
        assert obj in (30,40)
        before.append(tri);cutvolume+=(tri[:,2].mean()-B1+.211)*a
    f=HERE/'R17实地截片.npz'
    np.savez_compressed(f,public=np.array(clean),original_under=np.array(before),labels=np.array(indices,'i'))
    samples=[];toes=[];steps={}
    for p,q in zip([(-X,-Y),(X,-Y),(X,Y),(-X,Y)],[ (X,-Y),(X,Y),(-X,Y),(-X,-Y)]):
        v=np.subtract(q,p);out=.094*np.array([v[1],-v[0]])/np.linalg.norm(v)
        vals=[]
        for c in np.linspace(p,q,1+math.ceil(math.dist(p,q)/.15)):
            a,b=c;x,y=c+out;h=ground(a,b)
            samples.append(h);vals.append([a,b,h,x,y,ground(x,y)])
        toes.append(vals)
    for key,dim in ENTRIES.items():
        full=[];width=dim['width'];n=dim['n']
        limit=[dim['wall'],*np.linspace(dim['apron'],dim['axis'],n)]
        for j,(v1,v2)in enumerate(zip(limit,limit[1:])):
            cols=[]
            for u in np.linspace(-width/2,width/2,1+math.ceil(width/.12)):
                row=[]
                for v in np.linspace(v1,v2,1+math.ceil(abs(v1-v2)/.089)):
                    a,b=loc(key,u,v);row.append([a,b,ground(a,b)-.01])
                cols.append(row)
            full.append(dict(bottom=cols,top=dim['z']+(dim['first']-dim['z'])*j/(n-1)))
        steps[key]=full
    data=dict(surface= SURFACE,snapshot=sha(f),local_origin=[OX,OY],axes=control['axes'],ordinary_triangles=len(clean),removed_triangles=len(before),
        removed_plan_area=hole.area,object_areas=objects,grade_delta_volume_m3=cutvolume,wall_sample_minmax=[min(samples),max(samples)],wall_count=len(samples))
    print(data);write('R17场地基准.json',data)
    import gzip
    with gzip.GzipFile(filename=str(HERE/'贴脚与阶底.json.gz'),mode='wb',mtime=0)as z:z.write(json.dumps(dict(toes=toes,steps=steps),separators=(',',':')).encode())
if __name__=='__main__':main()
