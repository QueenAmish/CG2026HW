"""Prepare an R17-only comparison field. No new pavement or terracing.
Uses only the signed reopened surface, replacing overlapping ground within the three wall cores.
"""
from survey import *
from shapely.geometry import shape
def context():
    actual.set_mode(False)
    src=Survey(42)
    region=box(150,169,293,316)
    src.g=actual.Ground(((150,169),(293,316)));src.geom=src.g.geom
    shapes=[];hashes={}
    for number in [42,44,41]:
        f=next(HERE.parent.glob(f'{number:06d}*/地下层墙芯裁地.geojson'))
        shapes.append(shape(read(f)['features'][0]['geometry']))
        hashes[f.parent.name]=digest(f)
    check=region.difference(sh.union_all(shapes))
    tris=[];classes=[]
    palette={}
    for k,t in src.crop(check):
        label=src.index['objects'][src.g.obj[k]]['slots'][src.g.mat[k]]
        code=1 if any(w in label for w in ['路水','铺装','石板','court','asphalt']) else 0
        classes.append(code);tris.append(t)
        palette[label]=code
    target=HERE/'对比图原位场地.npz'
    np.savez_compressed(target,tri=np.array(tris,dtype='f'),k=np.array(classes,dtype='u1'))
    write(HERE/'对比原位记录.json',dict(sha256=digest(target),parent=SIGN,cut=hashes,classes=palette,count=len(tris),
       note='V01 米制。取三栋所在实面窗口，三栋墙芯内用送审地下裁边，其余区域以 R17 公共面为准。仅供白模体量前后对比。'))
    print('triangles',len(tris))
if __name__=='__main__':context()
