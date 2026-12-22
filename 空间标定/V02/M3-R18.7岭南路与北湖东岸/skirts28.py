from pylon28 import *
from shapely.geometry.polygon import orient

def mass(geom,z0,z1):
 vv=[];ff=[]
 def vertex(v):
    key=(round(float(v[0]),7),round(float(v[1]),7))
    if key not in table:table[key]=len(table)
    return table[key]
 for shape0 in sh.get_parts(geom):
    if shape0.is_empty or shape0.area<.00012:continue
    table={};a=orient(shape0.simplify(.00016),sign=1)
    parts=[]
    for t in sh.get_parts(sh.constrained_delaunay_triangles(a)):
        p=orient(t,sign=1)
        parts.append([vertex(pt)for pt in list(p.exterior.coords)[:-1]])
    n=len(table);off=len(vv)
    for z in (z0,z1):vv.extend([(*xy,z)for xy in table])
    for p in parts:
        ff.append([off+i for i in p[::-1]]);ff.append([off+i+n for i in p])
    for r in [a.exterior,*a.interiors]:
        js=[vertex(pt)for pt in list(r.coords)[:-1]]
        assert len(table)==n
        for i,j in zip(js,js[1:]+js[:1]):
            ff.extend([[off+i,off+j,off+j+n],[off+j+n,off+i+n,off+i]])
 return np.array(vv),np.array(ff)
def main():
 slab=edge(13.18)
 origin=edge(12.11)
 span=edge(12.77)
 pieces=[edge(v) for v in [12.77,12.92,13.07,13.2]]
 full=sh.union_all(pieces).buffer(.00024).buffer(-.00024).simplify(.0015)
 full=Polygon(full.exterior)
 shapes=[('bow',origin.buffer(-.010,join_style='mitre'),10.984,12.132,0),
 ('stair',full.buffer(-.021,join_style='mitre'),11.198,12.79,0)]
 for i,(section,z0,z1)in enumerate(zip(pieces[1:],[12.766,12.766,12.766],[12.95,13.081,13.216])):
    shapes.append(('step'+str(i),section.buffer(-.015,join_style='mitre'),z0,z1,0))
 # A thin line of harder stone at the top of the exposed toe. It follows the actual lower tread, not a chord.
 shapes.append(('band',full.buffer(-.006,join_style='mitre').difference(full.buffer(-.057,join_style='mitre')),12.699,12.775,1))
 V=[];F=[];M=[];ranges=[]
 for name,g,z0,z1,index in shapes:
    v,f=mass(g,z0,z1)
    ranges.append([name,len(V),len(v),len(f),g.area,z0,z1])
    print(name,g.area,z0,z1,len(v),len(f),flush=True)
    F.extend((f+len(V)).tolist());V.extend(v.tolist());M.extend([index]*len(f))
 xyz=np.array(V,'f');f=np.array(F,'i');q=xyz[f];area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
 print('tiny',sum(area<1.e-9),area.min())
 assert not (area<1.e-9).any()
 left=origin.buffer(-.082,join_style='mitre').intersection(box(419.3,300.,442.,326.))
 test=[]
 for k,poly,z in [('wall',left,12.11),('step',span.buffer(-.085,join_style='mitre'),12.77)]:
    for y in sh.get_parts(poly):
        if y.area<.01:continue
        actual=np.asarray(sh.get_coordinates(sh.line_interpolate_point(y.exterior,np.arange(.04,y.exterior.length-.01,.095))))
        za=trun(triindex(source(73)),actual)
        for pt,h in zip(actual,za):
            if h>0:test.append([k,*pt,float(h),z])
 np.savez_compressed(SR/'toe28.npz',v=xyz,f=f,mi=np.asarray(M,'i'))
 write(TALK/'松涛园弧面支承.json',dict(samples=test,ranges=ranges,candidate='同栋保存版南外墙底和既有三级台阶反量。台阶向内收21毫米，下部是随弧形的石砌侧墙，基脚范围按最低地面推定；不改原入口标高。'))
if __name__=='__main__':main()
