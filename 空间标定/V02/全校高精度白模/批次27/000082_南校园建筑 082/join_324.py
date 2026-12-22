"""Register the masonry, independent roof overhangs, two routes and the existing public ground for the master review."""
from ground324 import G,reference,np,mat
from position import *
def foot(u,v):
    p=xy(u,v);h,j=G.sample([p]);return [*p,float(h[0])]
def build():
    features=[]
    for kind,boxes,ids in [('main',LIMITS,['main.plinth','west.plinth','service.plinth','link.plinth']),('flight',DECK,['south.flight','north.flight']),('eaves',ROOFS,['main.gable','wing.gable','service.cap','service.link'])]:
        for (a,b,c,d),uid in zip(boxes,ids):
            features.append(dict(type='Feature',properties=dict(code='000082',kind=kind,source_component=uid,coordinates='V01 local metres EPSG:32649, EGM2008 display'),
                geometry=dict(type='Polygon',coordinates=[[xy(x,y)for x,y in [(a,c),(b,c),(b,d),(a,d),(a,c)]]])))
    out='建筑台阶与檐线.geojson';write(out,dict(type='FeatureCollection',features=features))
    paths=[]
    for key,poly,w0,w1,yin,z0,fr,cid in [
      ('S',[(-16.6,5.38),(-15.75,3.84),(-15.36,-2.42),(-14.00,-4.76),(-11.29,-7.64),(-8.45,-8.25),(-4.20,-7.85),(-.55,-7.02),(.0,-6.78),(0.,-5.635)],1.52,1.7,V,0.,-.147,'south.flight'),
      ('N',[(-11.86,7.94),(-11.74,6.544),(SERVICE,5.6)],1.2,1.23,WB,UP,UP-.151,'north.flight')]:
        pts=[foot(*q)for q in poly];x,y=poly[-1];p=[]
        for a,b in zip(poly,poly[1:]):
            for c in np.linspace(a,b,math.ceil(math.dist(a,b)/.22)+1)[:-1]:p.append(foot(*c))
        p.append(pts[-1])
        side=1. if key=='N'else -1.
        row=dict(id=key,code='000082',start_xyz=pts[0],end_xyz=pts[-1],polyline_xyz=pts,start_width_m=w0,end_width_m=w1,
           left_width_m=[w0/2,w1/2],right_width_m=[w0/2,w1/2],left_vector_xy=[CS*side,SN*side],
           threshold_xyz=xyz(x,yin,z0),outer_top_xyz=xyz(x,y,fr),first_rise_m=FLOOR+fr-pts[-1][2],centreline_ground_xyz=p,
           left_edge_xyz=foot(x+side*w1*.5,y),right_edge_xyz=foot(x-side*w1*.5,y),source_component=cid)
        assert '支路'in mat(G.sample([pts[0][:2]])[1][0])
        paths.append(row)
        print(key,pts[0],pts[-1],row['threshold_xyz'],row['first_rise_m'])
    doc=dict(**ID,display_revision=REV,code='000082',assembly_file='scene.blend',geometry_file=out,origin=xyz(0.,0.),local_east_ccw_deg=math.degrees(ALPHA),
        current_public_sha256=SURFACE,paths=paths,cut_geojson=None,design='西翼按原坡高出主屋 0.631 m，室内四级相接，无旧地形切除。')
    doc['placement_sha256']=hashlib.sha256(json.dumps(doc,sort_keys=True,ensure_ascii=False).encode('utf8')).hexdigest()
    write('contacts_R172.json',doc)
if __name__=='__main__':build()

