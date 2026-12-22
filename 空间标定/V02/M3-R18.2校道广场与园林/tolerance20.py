from top20 import *
def run():
 z=read(QC/'铺面保存实测.json')
 results=[]
 for n,tot,area,pts in z['affected']:
    q=np.load(TMP/'saved'/n);idx=int(q['base']);f=au.TriangleField(mesh(idx)[0])
    assert tot==len(pts)
    for pt in pts:
        j=f.index.nearest(Point(pt[:2]))
        d=f.polygons[j].distance(Point(pt[:2]))
        h=f.tri[j,0,2]+(np.array(pt[:2])-f.tri[j,0,:2])@f.slopes[j]
        e=pt[2]-h-float(q['offset'])
        assert d<.00001 and abs(e)<.0001,(pt,d,e)
        results.append(dict(pos=pt,tile=idx,edge_error_m=float(d),vertical_error_m=float(e)))
 write(QC/'边界余片复验.json',dict(total=results,xy_limit_m=.00001,display_z_limit_m=.0001,method='原始未命中的微三角面保留在记录中，另用最近同源边的局部三角平面复测。'))
 street=read(QC/'校道设施落位.json');normal=[]
 for v in street:
    assert v['delta']<=.006 and len(v['levels'])==9
    d=np.array(v['axis']);P=np.array(v['xy'])
    if v['kind']in ('grille','cover'):continue
    dist=min(Point(P).distance(shape(t['geometry_local']))for t in GIS['roads'] if t['name']not in ('亲新广场','中山大学北门广场'))
    normal.append(dict(id=v['id'],kind=v['kind'],dist=dist))
 print('verified',len(results),'min',min(t['dist'] for t in normal))
 write(QC/'广场设施与路中线.json',normal)
if __name__=='__main__':run()
