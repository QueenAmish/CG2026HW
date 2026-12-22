from eastgrade27 import *
from pave275 import loc,togrid
def sample351():
 # These points are all on the public side of the wall core. No test in a void is silently waived.
 p=[]
 for tag,z in zones.items():
    if tag=='building_wall_core_cut':continue
    for x,y,u,v in sample(z,.126):
        t=np.array([x,y]);r=np.array([u,v])
        if floor.distance(Point(t))<.15:continue
        if not z.covers(Point(t+.013*r)):r*=-1.
        if not z.covers(Point(t+.013*r))or z.covers(Point(t-.013*r)):continue
        a,b=t+.013*r,t-.013*r
        p.append([tag,a.tolist(),b.tolist()])
 return p
def crossings():
 p=[]
 for q in read(retail/'site_handoff.geojson')['features']:
    r=q['properties']
    if r['role']!='building_to_public_walk_edge':continue
    pts=np.array(q['geometry']['coordinates'])
    for v in pts[1:-1:2]:
        d=np.array(r['outward_xy'])
        p.append(dict(id=r['entry_id'],start=v[:2]-.025*d,stop=v[:2]+(r['clear_to_asphalt_m']-.035)*d,origin=v))
 return p
def test_grid():
 b=read(east/'model.json')
 street=read(retail/'model.json')
 sys.path.insert(0,str(east));import basis351 as v
 raw=np.array([v.world(x,y)[:2]for x in np.arange(-.23,.37,.046) for y in np.arange(37.84,44.516,.097)])
 # Include clearance samples directly inside the station ramp, and all door surfaces.
 ground=sh.get_coordinates(sh.get_parts(sh.constrained_delaunay_triangles(floor))).reshape(-1,4,2)[:,:3]
 test=sh.get_coordinates(sh.points(np.array([[x,y]for x in np.arange(496,559,.54)for y in np.arange(169.,233.,.54)])))
 stencil=test[sh.contains_xy(floor.buffer(-.04),*test.T)]
 trees=read(TRACE/'园东路三株.json')
 # Follow the actual sidewalk at the tree wells. Include all the former transverse joins as independent samples.
 def lane(i):
    pinch=max(np.clip((1.5-abs(i-t['along']))/.8,0,1)for t in trees)
    return np.linspace(-.855,-2.31+.57*pinch,4)
 locs=np.array([loc(i,d)for i in np.arange(.22,47.23,.217)for d in lane(i)])
 tracks=crossings()
 d=dict(edges=sample351(),floor=stencil,mail=raw,crossings=tracks,centers=locs)
 write(TRACE/'公共面测试点.json',d)
 print([(k,len(v))for k,v in d.items()])
if __name__=='__main__':test_grid()
