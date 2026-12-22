"""Measure shrub, sedge and scattered grass growth against the *current* assembly.
Window and road exclusion is done per cluster including the blade reach. No lawn cards."""
from grow172 import *
from contact_exact172 import pieces
from shapely.geometry import mapping,Polygon
from court172 import OVER,DIR
from apron340_172 import SIGN as grade
from collections import Counter,defaultdict
from scipy.spatial import cKDTree
import itertools
ROWPLAN=PLAN/'低木与地表交织172.json.gz'
NOTES=VER/'步路低植与庭前花池.json'
def sample(xy):
    out,record=field(np.asarray(xy))
    for f in [grade,PLAN/'329坡脚连续过渡.npz']:
        if not f.is_file():continue
        with np.load(f)as q:
            field2=au.TriangleField(q['new'])
            h,ix=field2.hit(np.asarray(xy))
            flag=np.isfinite(h)
            out[flag,0]=h[flag]
            out[flag,2]=np.linalg.norm(field2.slopes[ix[flag]],axis=1)
    return out,record
def site():
    ledger=read(CONTACT);rng=np.random.default_rng(36671209)
    paths={k:shape(v['geometry'])for k,v in ledger['paths'].items()}
    walk=sh.union_all(list(paths.values()),grid_size=.00005)
    d=read(PLAN/'楼前铺地实图约束.json')
    full=shape(ledger['protection']['shape']);roots=read(PLAN/'实楼树冠避让172.json')
    omit=set(roots['old_exclusions'])|set(z['tree']for z in roots['blocked'])
    cd=read(SETTLED);resident=np.load(ALPHA/'现行实例树位.npz')
    current=np.array([p[:2]for t,p in zip(resident['id'],resident['plants'])if t not in omit]+[r['xy_z_m'][:2]for r in cd['rows']])
    stem=cKDTree(current)
    walls=read(DEV/'实际建筑与母地形.json')['buildings']
    registry={k:shape(v['shape'])for k,v in walls.items()}
    for k,geo in d['actual_mask'].items():registry[k]=shape(geo)
    occupied=sh.union_all([p for p in registry.values()if p.distance(walk)<16.],grid_size=.00004)
    # Keep both grass blades and large leaves out of the registered through-sight.
    protected=sh.union_all([walk,occupied],grid_size=.0001)
    g=cf.Grid()
    pins=[];sole=[];codes=[];plugs=[]
    def put(xy,style,width,height,code='soft',face=0.):
        pins.append(np.asarray(xy)[:2]);sole.append(float(width));codes.append(code)
        plugs.append([style,round(float(height),4),float(face)])
    # Scattered low sod in the band the large-clump cull cannot reach.
    for k,pg in paths.items():
        for outer in pieces(pg):
            for line in [outer.exterior]:
                num=int(line.length*17.3)
                if num<4:continue
                t=rng.uniform(0.,line.length,num);q=sh.get_coordinates(sh.line_interpolate_point(line,t))
                angle=rng.uniform(-math.pi,math.pi,num)
                radius=rng.uniform(.029,.365,num)
                pts=q+np.c_[np.cos(angle),np.sin(angle)]*radius[:,None]
                for j,p in enumerate(pts):
                    pulse=.55+.45*math.sin(p[0]*1.56+math.cos(p[1]*.81))**2
                    r=rng.uniform(.024,.064)*pulse
                    put(p,'edgegrass',r,rng.uniform(.021,.067)*pulse*min(1.,.62+radius[j]*2.4),k,angle[j])
    # Small-scale drifts with real clearings, primarily beneath mature crowns. No contour rows.
    treemask=(current[:,0]>98)&(current[:,0]<457)&(current[:,1]>110)&(current[:,1]<310)
    for j,(x,y)in enumerate(current[treemask]):
        if rng.random()<.25:continue
        for n in range(1+int(rng.random()<.47)):
            q=Point(x,y)
            if walk.distance(q)>12.8:continue
            a0=rng.uniform(-math.pi,math.pi);r0=rng.uniform(.63,2.18)
            origin=np.array([x,y])+np.array([math.cos(a0),math.sin(a0)])*r0
            family=rng.choice(['mottle','rush','broad','fern','lowleaf'],p=[.22,.25,.17,.21,.15])
            for pen in range(int(rng.integers(5,15))):
                location=origin+np.array([rng.normal(0,.83),rng.normal(0,.47)])
                size=rng.uniform(.25,.68)
                width,height={'mottle':(.62,.82),'rush':(.43,.52),'broad':(.79,1.08),'fern':(.76,.70),'lowleaf':(.41,.36)}[family]
                put(location,family,width*size,height*size,'under',a0+rng.uniform(-1.10,1.10))
    # Foundation plantings based on the group canopy, not another generic hedge around every wall.
    for k in ['000041','000042','000044','000050','000053','000054','000055','000056','000057','000058','SCX339','000082','000087','000100','000112','000046']:
        if k not in registry or k not in ledger['contact_sha']:continue
        pg=registry[k]
        for r in pieces(pg.buffer(.93,join_style='round')):
            line=r.exterior;num=max(1,int(line.length/3.55))
            for l in rng.uniform(.01,line.length-.005,num):
                anchor=np.array(line.interpolate(l).coords[0])
                tangent=np.array(line.interpolate(min(l+.17,line.length)).coords[0])-anchor
                a0=math.atan2(tangent[1],tangent[0])
                family=rng.choice(['rush','fern','broad','mottle','lowleaf'],p=[.28,.23,.13,.17,.19])
                for _ in range(int(rng.integers(3,8))):
                    offset=np.array([math.cos(a0),math.sin(a0)])*rng.uniform(-.77,.77)+rng.normal(0.,.16,2)
                    height=(.52 if family in ['broad','mottle']else .32)*rng.uniform(.58,1.35)
                    width=min(.50,height*rng.uniform(.74,1.29))
                    put(anchor+offset,family,width,height,'plinth',rng.uniform(-math.pi,math.pi))
    # The 2010 north-facing photo shows an upright palm clump beside a shaded walk,
    # not rows of identical canopy. The front step and door remain clear.
    tel=read(DIR['000045']/'contacts_R172.json')
    tel_path=np.asarray(tel['paths'][0]['polyline_xyz'])
    main=LineString(tel_path[:5,:2])
    for station in np.arange(2.8,14.8,1.):
        pt=np.asarray(main.interpolate(station).coords[0])
        thickness=.9+math.sin(.83*station)*.34
        is_palm=any(abs(station-t)<.05 for t in (2.8,5.8,9.8))
        for j in range(5):
            p=pt+[rng.uniform(-.44,.42),rng.uniform(1.64,2.72)]
            if j==0 and is_palm:put(pt+[.0,2.73],'areca',1.01,2.15+thickness*.59,'tel',station);continue
            put(p,'mottle' if j%3 else 'broad',rng.uniform(.29,.48),rng.uniform(.36,.86)*thickness,'tel',station+j)
    # Recessed sidewalk ecology: discontinuous litter, not a line of decorative pebbles.
    for k,p in paths.items():
        for poly in pieces(p):
            ln=poly.exterior
            for t in rng.uniform(.001,ln.length,max(1,int(ln.length*.49))):
                base=np.array(ln.interpolate(t).coords[0]);angle=rng.uniform(0.,math.tau)
                for j in range(int(rng.integers(2,7))):put(base+rng.normal(0,.26,2),'litter',rng.uniform(.038,.094),.009,'mulch',angle+j*.73)
    import garden_places172 as dated
    dated.study(put)
    xy=np.array(pins)
    q=sh.points(xy)
    w=sh.distance(walk,q);p=sh.distance(occupied,q);nearest=stem.query(xy,k=1)[0]
    valid=(w>np.array(sole)+.012)&(p>np.array(sole)+.045)&(nearest>np.minimum(.59,.16+np.array(sole)*.51))
    with np.load(GROOT)as data:
        rr,cc=g.indices(xy)
        barrier=data['hard_distance'][rr,cc];leaves=data['chm'][rr,cc]
        valid&=(barrier>np.asarray(sole)+.25)&(data['water'][rr,cc]==0)
    valid&=~dated.school_mask(xy)
    selected=np.where(valid)[0];loc=xy[selected]
    surface,records=sample(loc)
    made=[];danger=[];points_by_type=Counter()
    for j,id in enumerate(selected):
        kind,high,angle=plugs[id];h,role,slope,owner,face=surface[j]
        if not np.isfinite(h)or slope>.47 or role!=1:continue
        if kind=='litter'and slope>.19:continue
        if kind=='edgegrass'and w[id]>.342:continue
        r=sole[id]
        made.append(dict(key=len(made),form=kind,base=[*xy[id],float(h)],width=r,height=high,angle=angle,tile=int(owner),
                 face=int(face),light=float(leaves[id]),context=codes[id],to_path=float(w[id]),to_wall=float(p[id]),slope=float(slope)))
    # Photos 340 and 346 constrain positions of *some* beds. Locations remain inferred.
    raised=read(DIR['000045']/'附墙花境.geojson')['features'][0];r=shape(raised['geometry']);c0=np.array(r.centroid.coords[0])
    for j in range(35):
        if j==0:pt=c0+[.18,.12];kind='cloudtree';width=.80;height=2.04
        else:
            pt=c0+rng.uniform(-.855,.854,2)
            if r.exterior.distance(Point(pt))<.115 or not r.contains(Point(pt))or np.linalg.norm(pt-c0)<.30:continue
            kind='rush'if j%3 else'lowleaf';width=rng.uniform(.115,.23);height=rng.uniform(.074,.30)
        made.append(dict(key=len(made),form=kind,base=[*pt,raised['properties']['soil_z']],width=width,height=height,
           angle=rng.uniform(0,math.tau),tile=-1,face='bed.NW',light=6.,context='raised_tel',to_path=float(walk.distance(Point(pt))),to_wall=0.,slope=0.))
    # Exact curb soil for the three large, preserved roots and a small sidewalk opening.
    soil=[];coord=[]
    for well in d['courts']['000039']['holes']:
        pg=shape(well['geometry']).buffer(-.018)
        centre=np.array(pg.centroid.coords[0]);ring=np.asarray(pg.exterior.segmentize(.092).coords[:-1])
        count=len(ring);pivot=len(coord)
        for f in [.0,.28,.52,.75,1.]:
            coord.extend([centre]if f==0. else centre+(ring-centre)*f)
        soil.append(dict(key=well['tree'],first=pivot,count=count,centre=centre))
    levels,_=sample(coord);assert np.isfinite(levels[:,0]).all()
    for well in soil:
        start=well['first'];end=start+1+well['count']*4
        well['points']=np.c_[np.asarray(coord)[start:end],levels[start:end,0]+.0053]
    write(ROWPLAN,dict(parent=LOCK,profile=digest(CONTACT),spots=made,soil=soil,evidence=dated.criteria()))
    counts=Counter(r['form']for r in made)
    write(NOTES,dict(source=digest(ROWPLAN),styles=counts,road_tie=digest(CONTACT),seated=len(made),soil_wells=len(soil),
        placement='乔木、灌草根点取自合校三角面与 340 号局部整坡。通讯楼附墙花境另按保存种植土标高。树池原树保留。树种细分、门口盆栽和苔痕为试显。'))
    print('seated',len(made),counts,'wells',len(soil),flush=True)
if __name__=='__main__':site()
