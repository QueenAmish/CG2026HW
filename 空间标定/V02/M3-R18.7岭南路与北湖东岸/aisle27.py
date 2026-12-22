from pave275 import *
# On the ground sequence (07:40.50), three trunks stand beyond the open stair on the side of the next bays.
def alignment():
 sites=[(20.954,-2.23,.399,.417,14.85,4.41,5.87,'rounded_broadleaf',.82,-.113),
        (24.492,-2.258,.371,.341,15.91,3.95,6.82,'tall_broadleaf',1.25,.53),
        (28.608,-2.288,.378,.368,14.16,4.10,5.76,'upright_row',.76,.218)]
 out=[];holes=[]
 index=triindex(dirt)
 for i,(a,b,r,dbh,H,R,h,kind,lean,drift)in enumerate(sites):
    c=loc(a,b);z=float(trun(index,c[None])[0]);assert z>8
    well=boxuv(a-.545,a+.545,b-r,b+r).buffer(-.071).buffer(.071,quad_segs=5)
    assert support.covers(well)and road_surface.distance(well)>.014,road_surface.distance(well)
    offset=well.buffer(.043,join_style='mitre')
    safe=sh.from_wkt(sh.to_wkt(well,rounding_precision=6))
    assert all(abs(x['entry_along']-a)>1.3 for x in rsite['entry_aprons'])
    clearance=max(.0,(-.82-b-r))
    holes.append(well)
    samples=loc(a,b)+np.array([np.cos(np.arange(16)*np.pi/8),np.sin(np.arange(16)*np.pi/8)]).T*.28
    assert np.max(abs(trun(index,samples)-z))<.024
    out.append(dict(id=i,along=a,offset=b,p=[*c,z],dbh=dbh,H=H,R=R,h=h,kind=kind,lean=list(-lean*wall+drift*bank),
             free=clearance,road_setback=road_surface.distance(well),poly=sh.to_wkt(safe,rounding_precision=6),
             scope='2023 BV1eh4y1F72y 同向商街走拍 07:40 至 07:42 见楼梯旁连续三株；地径、种属、具体树位及冠形为推定。'))
 return out,sh.union_all(holes)
if __name__=='__main__':
 for q in alignment()[0]:print(q['id'],q['p'],q['free'],q['road_setback'])
