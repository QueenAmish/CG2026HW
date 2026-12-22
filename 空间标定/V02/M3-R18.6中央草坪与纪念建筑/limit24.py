from routes24 import *
rr=read(WD24/'retry.json');data=np.load(WD24/'trace.npz');a=data['a'];ids=data['ids'];z=data['z'];r=read(WD24/'routes.json.gz')
if __name__=='__main__':
 print('bounds')
 for i,row in zip(rr['indices'],rr['hit']):
    if row:continue
    pt=Point(a[i,:2])
    print(int(ids[i,0]),round(BOUND.boundary.distance(pt),3),BOUND.contains(pt),round(BLOCKS.distance(pt),2),round(WATER.distance(pt),2))
 print('osm',[(t['id'],t['name'],t['mode'],t['source_tags'])for t in IX['roads']if '301016508'in t['id']])
 print('areas',[(q['osm_id'],q['kind'])for q in GIS['open_areas']if shape(q['geometry_local']).distance(Point(-39.,406.))<20])
 print('close',[(i,q['key'])for i,q in enumerate(F)if all(np.array(q['lo'][:2])<[-35,418])and all(np.array(q['hi'][:2])>[-42,389])][:12])
