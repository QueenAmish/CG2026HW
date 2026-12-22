from plan194 import *
import shapely as sh
from shapely.wkt import loads
def exclusion():
 shapes=[Polygon(r)for r in read(job/'avoid.json')['low']]
 for rec0 in rec('场地分区.json'):
    if rec0['zone']!='11':shapes.append(loads(rec0['coverage']))
 for a,b,w in [([130.11,-134.61],[135.85,-148.57],1.39),([63.21,-83.38],[83.16,-86.4],1.43),([-106.34,-89.51],[-107.51,-95.59],1.59),([155.05,-186.7],[150.48,-187.18],1.39),([199.18,-81.498],[204,-82.61],1.21),([159.72,-86.9],[158.06,-97.2],1.384),([143.7,67.56],[153.57,65.40],3.96),([153.59,65.4],[169.22,61.97],6.38)]:
    shapes.append(LineString([a,b]).buffer(w,cap_style=2))
 return sh.union_all(shapes).buffer(.077,quad_segs=3)
def prep():
 mask=exclusion();sh.prepare(mask)
 for obj in read(job/'field.json'):
    j=obj['index'];f=np.load(job/f'field{j}.npz');v=f['v'];tri=v[f['f']];poly=sh.polygons(tri[:,:,:2]);parents=f['p']
    ix=np.flatnonzero(sh.intersects(mask,poly))
    kill=np.unique(parents[ix]);fp=[];samples=[]
    for k in np.flatnonzero(np.isin(parents,kill)):
        a=poly[k]
        if a.area<1.e-9:continue
        x0=tri[k]
        eq=np.linalg.solve(np.c_[x0[:,:2],np.ones(3)],x0[:,2])
        for p in sh.get_parts(a.difference(mask)):
            if p.area<1.e-8:continue
            for u in sh.get_parts(sh.constrained_delaunay_triangles(p)):
                if u.area<1.e-8:continue
                pts=np.array(sh.orient_polygons(u).exterior.coords)[:3];r=np.c_[pts,np.c_[pts,np.ones(3)]@eq]
                fp.append(r);samples.append(int(parents[k]))
    np.savez_compressed(job/f'grass{j}.npz',remove=kill,add=np.array(fp),source=np.array(samples))
    print(j,len(kill),len(fp))
 (job/'exclusion.wkt').write_text(mask.wkt,'ascii')
def check():
 mask=loads((job/'exclusion.wkt').read_text('ascii')).buffer(-.00025);sh.prepare(mask)
 result=[]
 for obj in read(job/'field.json'):
    j=obj['index'];f=np.load(job/f'closed{j}.npz');v=f['v'];tri=v[f['f']]
    poly=sh.polygons(tri[:,:,:2]);ix=sh.intersects(mask,poly);area=sh.area(sh.intersection(poly[ix],mask))
    result.append(dict(mesh=obj['name'],triangles=len(tri),intersections=int(ix.sum()),inside_m2=float(area.sum())))
 print(result);auditlog('草层与铺装复验',result)
if __name__=='__main__':
 if 'test'in sys.argv:check()
 else:prep()
