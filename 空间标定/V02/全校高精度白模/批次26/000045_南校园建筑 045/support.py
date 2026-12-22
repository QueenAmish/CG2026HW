"""Prepare only read-only ground vertices and the contact samples; no platform projection."""
from terrain346 import ground,original,np,label
from position import *
import shapely as sh,gzip
def land(x,y):
    h,j=ground.sample([xy(x,y)])
    assert np.isfinite(h[0])
    return round(float(h[0]-FLOOR),6)
def obtain():
    assert original.probe.INDEXED['parent']==SURFACE
    box=sh.Polygon([xy(x,y)for x,y in [(-12,-14),(42,-14),(42,27),(-12,27)]])
    ids=ground.space.query(box,predicate='intersects')
    mats=[label(i)for i in ids];colors=sorted(set(mats))
    bottom=[];bases=[]
    for a,b in zip(MAIN,MAIN[1:]+MAIN[:1]):
        count=math.ceil(math.dist(a,b)/.113)
        seq=np.linspace(a,b,count+1)
        dir=(np.array(b)-a)/math.dist(a,b);dx,dy=dir[1]*.085,-dir[0]*.085
        vals=[]
        for x,y in seq:
            v=land(x,y);t=land(x+dx,y+dy)
            vals.append([x,y,v,x+dx,y+dy,t])
            bottom.append(v)
        bases.append(vals)
    assert max(bottom)<-.32
    data=dict(ground_tri=ground.xyz[ids].tolist(),materials=colors,materials_idx=[colors.index(m)for m in mats],rim=bases)
    window=HERE/'R171.window.json.gz'
    with gzip.GzipFile(filename=str(window),mode='wb',mtime=0)as f:f.write(json.dumps(data,separators=(',',':')).encode('utf8'))
    write('R17原位测录.json',dict(surface_sha256=SURFACE,window_sha256=sha(window),window_file=window.name,triangles=len(ids),
        base_samples=len(bottom),height_range_m=[min(bottom)+FLOOR,max(bottom)+FLOOR],file='南校园地表与景观.blend',terrain_volume_m3=0,
        single_entry=load('contacts_R172.json')['paths'][0]['threshold_xyz']))
    extent=[(5.21,6.70),(7.52,6.70),(7.52,8.84),(5.21,8.84),(5.21,6.70)]
    write('附墙花境.geojson',dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(code='000045',source_component='bed.NW',soil_z=FLOOR-.17),geometry=dict(type='Polygon',coordinates=[[xy(*p)for p in extent]]))]))
    print('base relative',min(bottom),max(bottom),'step start',land(13,10.95),'bed',land(5.22,8.6))
if __name__=='__main__':obtain()

