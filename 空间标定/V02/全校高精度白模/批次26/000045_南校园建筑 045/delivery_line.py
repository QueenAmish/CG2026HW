"""In-situ interface surfaces and approach. Standard Python."""
from terrain346 import ground,label,original,np
from position import *
def foot(a,b):
    h,i=ground.sample([xy(a,b)])
    return [*xy(a,b),float(h[0])]
def footprint():
    paths=[('outer_contour',MAIN,'fabric.perimeter'),('north_stoop',[(7.68,8.25),(18.65,8.25),(18.65,10.95),(7.68,10.95)],'entry.platform')]
    obj=[]
    for name,poly,cid in paths:
        coords=[xy(*v)for v in poly+[poly[0]]]
        obj.append({'type':'Feature','properties':dict(code='000045',part_id=ID['part_id'],name=name,source_component=cid,kind=name,
            purpose='建筑及外阶实际占地，供公共通路与植被避让。无地下裁地。',coordinates='V01 local metres EPSG:32649 + project EGM2008'),
            'geometry':dict(type='Polygon',coordinates=[coords])})
    write('建筑与北阶外廓.geojson',dict(type='FeatureCollection',features=obj))
    poly=[(-4.42,10.23),(1.56,10.23),(6.65,10.41),(9.03,11.94),(11.43,12.17),(PORTAL,12.09),(PORTAL,10.95)]
    p=[foot(*v)for v in poly]
    width=2.12
    chain=[]
    for a,b in zip(poly,poly[1:]):
        for u in np.linspace(a,b,2+math.ceil(math.dist(a,b)/.23))[:-1]:chain.append(foot(*u))
    chain.append(p[-1])
    g0,k0=ground.sample([p[0][:2]])
    print('start',p[0],label(k0[0]),'end',p[-1],'door',xyz(PORTAL,8.25))
    print('plinth area',xyz(*MAIN[0]),xyz(*MAIN[4]))
    path=dict(id='N',code='000045',start_xyz=p[0],end_xyz=p[-1],polyline_xyz=p,start_width_m=width,end_width_m=width,
         left_width_m=[width*.5,width*.5],right_width_m=[width*.5,width*.5],left_vector_xy=[CS,SN],
         left_edge_xyz=foot(PORTAL+width*.5,10.95),right_edge_xyz=foot(PORTAL-width*.5,10.95),
         threshold_xyz=xyz(PORTAL,8.25),source_component='entry.riser.1',outer_top_xyz=coord(PORTAL,10.95,FLOOR-.302),
         first_rise_m=FLOOR-.302-p[-1][2],centreline_ground_xyz=chain,public_paving='由逸仙路向东行，在两开间北翼前转向北侧台阶，接回原位实面。')
    data=dict(**ID,code='000045',scene='scene.blend',display_revision=REV,crs='V01 / EPSG:32649 / EGM2008 display metre',origin_local_xyz=xyz(0,0),
        azimuth_ccw_from_east_deg=math.degrees(ALPHA),ground_sha256=SURFACE,outline_file='建筑与北阶外廓.geojson',paths=[path],cut_geojson=None)
    data['placement_sha256']=hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode('utf8')).hexdigest()
    write('contacts_R172.json',data)
    print('SHA',data['placement_sha256'])
if __name__=='__main__':footprint()

