from axis24 import *
from shapely.geometry import shape
import shapely as sh
def main():
 ref=HOME.parent/'M2-全校园体量';db=read(ref/'校内空间数据.json')['mass_outlines']
 elev={p['part_id']:p for p in read(ref/'体量来源与接地.json')['parts']}
 ledger=read(HOME.parent/'全校高精度白模/全校建筑推进台账.json')
 parts={p['part_id']:p for p in ledger['parts']}
 review=read(OUT24/'复核/预审.json')
 high=set(review['active_parts']);off={z['part_id'][-6:]for z in review['track_exclusive']['buildings']}
 hulls=[]
 for feature in db:
    code=feature['part_id'];n=code[-6:];meta=elev[code]
    base=min(meta['display_ground_contact_range_m'])-.14;roof=float(meta['display_roof_z_m'])
    g=sh.make_valid(shape(feature['shape']))
    triangles=sh.get_parts(sh.constrained_delaunay_triangles(g))
    v=[];f=[]
    for t in triangles:
        s=len(v);v.extend([[a,b,roof] for a,b in list(t.exterior.coords)[:3]]);f.append([s,s+1,s+2])
    for r in [g.exterior,*g.interiors]:
        for p,q in zip(r.coords,list(r.coords)[1:]):
            s=len(v);v.extend([[*p,base],[*q,base],[*q,roof],[*p,roof]]);f.append([s,s+1,s+2,s+3])
    hulls.append(dict(code=n,name=parts[code]['name'],xy=np.round(np.array(g.centroid.coords[0]),1),area=round(g.area),height=round(roof-base,2),shape=feature['shape'],status=parts[code]['state'],osm=parts[code]['osm_id'],v=v,f=f,kind='H'if n in high else 'D' if n in off else 'M'))
 write(WD24/'hulls.json.gz',hulls)
if __name__=='__main__':main()
