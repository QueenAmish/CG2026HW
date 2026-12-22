"""Calculate scene-registered floor polygons from their actual upward faces.
No template plans or OSM geometry are used for the soil relief.
"""
from room_probe171 import *
from shapely.geometry import Polygon,mapping,shape
from shapely.ops import unary_union
from shapely.validation import make_valid
from shapely.geometry.polygon import orient
from scipy.spatial import cKDTree
from functools import lru_cache
import warnings
GUARDED={'000272','000278','000282'}
DATA=SPACE/'楼板净空候选.json'
# Each level was reviewed separately alongside the signed face schema.
# Public stairs, gangways, lift car sills and seating finish plates cannot authorize ground excavation.
CHOICE={
'000002':[12.13],'000003':[22.81],'000004':[18.52,20.95],'000010':[8.96,12.08],'000012':[14.53],
'000013':[13.97],'000037':[7.85,8.96],'000040':[15.93],'000049':[.62,4.14],'000051':[10.43],
'000052':[17.09],'000068':[16.42],'000070':[18.02],'000071':[16.05],'000074':[14.92],
'000091':[19.27],'000098':[14.31],'000102':[10.40],'000106':[13.46],'000113':[7.32,10.72],
'000114':[15.43],'000129':[16.35],'000130':[8.21],'000136':[12.30,15.80],'000139':[20.01,22.18],
'000141':[14.8],'000269':[16.78],'000274':[9.5,9.58],'000277':[4.30],'000287':[10.30],
'000288':[21.55,25.26],'000291':[14.45],'000292':[17.84],'000294':[18.10]}
def pieces(g):
    if g.is_empty:return
    if g.geom_type=='Polygon':
        yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from pieces(p)
def valid(g):
    if not g.is_valid:g=sh.make_valid(g)
    return sh.union_all([a for a in pieces(g)if a.area>.0000001],grid_size=.00001)
def repaired_plate(coords):
    new=sh.polygons(coords[:,:,:2])
    ok=(sh.area(new)>1.e-7)
    if not np.any(ok):return Polygon()
    p=sh.union_all(new[ok],grid_size=.0002)
    if not p.is_valid:p=valid(p)
    # Small open paired edges arise from dressing sheets and joins between independent room modules.
    s=p.buffer(.004,quad_segs=2,join_style='mitre',mitre_limit=2.).buffer(-.004,quad_segs=2,join_style='mitre',mitre_limit=2.)
    return valid(s.simplify(.0011,preserve_topology=True))
def choose(b):
    desc,v,ids,fixtures,cases,n,z,hz,levels=components(b)
    face=hz&(cases=='slab')&(n[:,2]>.00002)
    stairs=(cases=='step')&(n[:,2]>.007)
    previous=Polygon();records=[]
    for j,h in enumerate(CHOICE[b]):
        select=face&(abs(z-h)<.042)
        original=select.sum()
        names=set()
        for val in np.unique(ids[select]):
            kind=desc['parts'][val]['id']
            skip=any(x in kind.lower()for x in ['cabin','lift-sill','lift_sill','washroom-tile','bath-tile','movement_joint'])
            if b=='000288' and j==1:skip=not kind.startswith('E-APRON')
            if b=='000074':skip=kind!='L1-DECK'
            if b=='000004' and h>20:skip='volume_slab' not in kind
            if b=='000274' and j==0:skip='porch-slab'not in kind
            if skip:select&=ids!=val
            else:names.add(kind)
        if not np.any(select):continue
        ring=repaired_plate(v[select])
        if ring.is_empty:continue
        zreal=float(np.percentile(z[select],15))
        upper_level=min([float(y1)for y1,q in levels.items()if y1>h+1.48 and q>70]or[h+5.1])
        # Only fill stair cutouts when the signed stair geometry actually passes through the hole.
        lift=stairs&(z>h-.12)&(z<upper_level+.07)
        tt=v[lift].mean(1)[:,:2]
        holes=[];pl=[]
        for p in pieces(ring):
            if p.area<.02:continue
            keep=[]
            for void in p.interiors:
                g=Polygon(void)
                k=int(np.sum(sh.contains_xy(g,tt[:,0],tt[:,1])))if len(tt)else 0
                close=bool(g.area<.009 or (g.area<57 and k>=2))
                holes.append([g.area,k,close])
                if not close:keep.append(void)
            pl.append(Polygon(p.exterior,keep))
        profile=sh.union_all(pl,grid_size=.0001)
        # Candidate shape stays within actual bearing edges. Deliberate small setbacks are buried inside walls.
        margin=.031 if b not in ('000291','000274','000037','000287')else .023
        core=valid(profile.buffer(-margin,quad_segs=3,join_style='mitre',mitre_limit=2.4))
        use=core.difference(previous)
        previous=previous.union(core)
        body=valid(use.simplify(.0012,preserve_topology=True))
        if not body.area:continue
        above=face&(z>h+1.43)&(z<upper_level+.17)
        cover=repaired_plate(v[above]) if np.any(above)else Polygon()
        enclosed=body.intersection(cover)
        # A small annular difference at the foundation perimeter is left backed by the existing display wall.
        rec=dict(b=b,z=h,segment=j,source_ids=sorted(names),floor_z=zreal,display_stop_z=zreal-.061,
             upper_z=upper_level,selected_triangles=int(select.sum()),face_area_m2=ring.area,covered_by_plate_m2=float(enclosed.area),coverage_ratio=enclosed.area/body.area,
             hole_review=holes,base=mapping(body),projected_area=body.area,native=mapping(profile),above=mapping(cover))
        records.append(rec)
    return records
def summary():
    out=[];found=[]
    for b in CHOICE:
        planes=choose(b)
        candidates=np.load(SPACE/(b+'原穿入筛点.npz'))['samples']
        union=valid(sh.union_all([shape(r['base'])for r in planes]))
        ok=sh.contains_xy(union,*candidates[:,:2].T)
        found.append([b,len(ok),int(ok.sum()),int(len(ok)-ok.sum()),round(union.area,2)])
        print(b[3:],' '.join('%s:%s/%s'%(round(r['z'],2),round(r['projected_area']),int(round(100*r['coverage_ratio'])))for r in planes),int(len(ok)-ok.sum()),flush=True)
        out+=planes
    overlap=[]
    for i,r in enumerate(out):
        a=shape(r['base'])
        for row in out[:i]:
            common=a.intersection(shape(row['base'])).area
            if common>.0001:overlap.append([r['b'],row['b'],common])
    write(DATA,dict(surfaces=out,summary=found,cross=overlap))
    print('cross',overlap[:15],len(overlap),flush=True)
if __name__=='__main__':summary()
