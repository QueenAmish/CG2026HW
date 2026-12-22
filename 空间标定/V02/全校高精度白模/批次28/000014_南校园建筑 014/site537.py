"""537, Ten Alumni Hall. A double-step central pavilion seated on signed R17 triangles."""
from land537 import *
X=23.10;M=14.10;S=6.50;Y=S+(676.58-4*X*S)/(4*M)
# Fix the UTM centre once before building. The registered CAD supplied step offsets and yaw.
raw=c.copy()
c[:]=np.asarray(read('campus_input.json')['frozen_plan']['coordinates'][0][:4]).mean(0)
th=.392
D=15.318;F=18.676
def footprint(x,m,s,y):
    return [(-x,-s),(-m,-s),(-m,-y),(m,-y),(m,-s),(x,-s),(x,s),(m,s),(m,y),(-m,y),(-m,s),(-x,s)]
body=footprint(X,M,S,Y);ring=loop(body)
core=loop(footprint(X-th/2,M-th/2,S-th/2,Y-th/2))
north=loop([(-4.525,Y),(4.525,Y),(4.525,10.007),(2.338,10.007),(2.338,12.293),(-2.338,12.293),(-2.338,10.007),(-4.525,10.007)])
east=loop([(X,-.91),(28.26,-.91),(28.26,1.11),(X,1.11)])
def survey():
    for label,pts in [('north',[[-2.338,12.293],[0,12.293],[2.338,12.293],[0,13.126],[0,14.264]]),('east',[[28.26,t]for t in [-.91,.10,1.11]]+[[35.7,.1],[36.23,.1]])]:
        print(label,sample(pts))
    frame=np.array(Polygon(ring).exterior.coords)
    check=np.array([Polygon(ring).exterior.interpolate(k).coords[0]for k in np.arange(.013,Polygon(ring).length,.074)])
    h,k=land.sample(check)
    print('center',c,'area',Polygon(ring).area,'bounds',min(h),max(h),'wall types',np.unique(land.obj[k],return_counts=True))
    print('north entry',xyz(0,12.293),'east entry',xyz(28.26,.1))
    for label,outline in [('shell',ring),('north',north),('east',east)]:
        indices=land.space.query(Polygon(outline),predicate='intersects')
        print(label,[(key,round(sum(Polygon(outline).intersection(land.geom[i]).area for i in indices if land.obj[i]==key),5)) for key in np.unique(land.obj[indices])])
    trees=np.load(R/'全图推进/乔冠与场地过渡/现行实例树位.npz')
    for name,t in zip(trees['id'],trees['plants']):
        x,y=(t[:2]-c)@basis.T
        if abs(x)<24.8 and abs(y)<9.2 or abs(x)<5 and 7<y<16 or 22<x<42 and abs(y)<3:
            print('tree',name,round(x,3),round(y,3))
def fgeom(kind,coords,**props):
    return dict(type='Feature',properties=dict(kind=kind,code='000014',**props),geometry=mapping(orient(Polygon(coords),1)))
def connect():
    # Keep both foot axes outside the signed road; no changes to any public mesh.
    routes=[]
    for label,decor,axis,xs,width,vs,apron,z1 in [
        ('north',north,12.293,0.,4.676,[14.264,13.936,13.274,12.518],10.007,17.684),
        ('east',east,28.26,.10,2.02,[36.23,34.42,32.24,30.04,28.58],25.028,17.653)]:
        n=7 if label=='north' else 8
        def toe(q,u=0,z=None):return xyz(u+xs,q,z) if label=='north' else xyz(q,u+xs,z)
        first=[]
        for u in np.linspace(-width/2,width/2,9):
            foot=toe(axis,u)
            first.append(dict(bottom=foot,top=toe(axis,u,z1),rise_m=z1-foot[2]))
        src=toe(vs[0]);assert land.obj[land.sample([src[:2]])[1][0]]==31
        d=dict(code='000014',number=537,entry=label,ground=labels['parent'],center_xy=c.tolist(),basis_uv=basis.tolist(),
             road=src,turns=[toe(t)for t in vs[1:]],axis=first[4]['bottom'],west=first[0]['bottom'],east=first[-1]['bottom'],
             first_step=first,first_step_z_m=z1,approach_edges=[toe(axis+.065,u)for u in (-width/2,width/2)],
             threshold=toe(Y if label=='north' else X,0,F),outer_landing=toe(apron,0,F),upper_walk=toe(apron-.5,0,F),
             stair_width_m=width,step_run_m=(axis-apron)/(n-1),apron_m=apron-(Y if label=='north'else X),
             risers=n,rounded_risers=0,shell_outline=ring,entry_outline=decor,courtyard=[],
             eaves=loop(footprint(X+1.245,M+1.029,S+1.364,Y+1.408)),note='V01 工程显示。北阶 west/east 为西、东，东阶 west/east 为南、北。外铺装在轴线接回实坡，抬升建议不超过 12 mm。')
        routes.append(d)
        print(label,d['road'],d['threshold'],d['axis'],min(t['rise_m']for t in first),max(t['rise_m']for t in first))
    write('contacts_R172.json',dict(**routes[0],other_entrances=[routes[1]]))
    write('contacts_R172_east.json',routes[1])
    write('建筑与入口外廓.geojson',dict(type='FeatureCollection',features=[
        fgeom('main',ring,use='537 三层主楼，两面中段凸出'),fgeom('flight',north,use='北厅大阶'),fgeom('flight',east,use='东小阶'),
        fgeom('eaves',routes[0]['eaves'],use='三段坡屋檐投影')]))
    write('地下层墙芯裁地.geojson',dict(type='FeatureCollection',features=[
        fgeom('basement',core,source_component='sole.B1',stop_z_m=round(D-.115,3),upper_z_m=17.78,
         reason='校方说明另有地下室和阁楼。按首层近等面积地下室，四角退肩及中段均收至墙芯，避开校路和室外台阶。')]))
def facets(mask):
    for k in land.space.query(mask,predicate='intersects'):
        for piece in sh.get_parts(mask.intersection(land.geom[k])):
            if piece.geom_type!='Polygon' or piece.area<1.e-7:continue
            for T in sh.get_parts(sh.constrained_delaunay_triangles(piece)):
                if T.area<1.e-8:continue
                pt=np.asarray(orient(T,1).exterior.coords[:3]);o=land.xyz[k,0];z=o[2]-(pt-o[:2])@land.n[k,:2]
                yield k,np.c_[pt,z],T.area
def terrain():
    # The initial independent R17.1 surface is retained around the exact basement cut.
    # Preserve the public slot and face references in every extracted triangle.
    window=Polygon(rect(-32.30,39.01,-15.80,25.41))
    base=Polygon(core);bounds=window.difference(base);tris=[];refs=[];total=0.
    for k,tri,area in facets(bounds):
        total+=area;tris.append(tri)
        label=labels['objects'][land.obj[k]]['slots'][land.mat[k]]
        refs.append([int('路水' in label),int(land.obj[k]),int(land.face[k])])
    print('projection',bounds.area,total)
    values=[];cut=0.
    for k,t,area in facets(base):
        assert land.obj[k]==30
        cut+=(t[:,2].mean()-D+.115)*area;values.extend(t[:,2])
    np.savez_compressed(P/'R17场地窗口.npz',tri=np.asarray(tris),ids=np.array(refs,dtype='i'))
    h,j=land.sample(np.array([Polygon(ring).exterior.interpolate(k).coords[0]for k in np.arange(0,Polygon(ring).length,.07)]))
    contacts=[[key,xyz(x,y)]for key,x,y in [('NE',X+.166,S+.123),('NW',-X-.166,S+.121),('SW',-X-.186,-S-.13),
            ('SE',X+.158,-S-.185),('N-left',-8.069,Y+.228),('S',.178,-Y-.196),('E',X+.16,3.632),('W',-X-.16,2.115)]]
    write('R17原位设计.json',dict(code='000014',source=labels['parent'],center=c.tolist(),basis=basis.tolist(),half=[X,Y],
        world_walls=mapping(Polygon(ring)),cut_xy=mapping(base),crs='EPSG:32649 V01 / EGM2008 display metre',
        window_sha=sha('R17场地窗口.npz'),window_m2=total,window_triangles=len(tris),projected_cut_area_m2=base.area,
        approx_cut_m3=cut,max_cut_m=max(values)-D+.115,edge_minmax_m=[min(h),max(h)],edge_check_count=len(h),contacts=contacts,
        source_npz_hash={str(k):labels['objects'][k]['sha']for k in np.unique(land.obj)},cad_registration_center=raw.tolist()))
    print('cut',base.area,cut,'walls',min(h),max(h))
if __name__=='__main__':survey();connect();terrain()
