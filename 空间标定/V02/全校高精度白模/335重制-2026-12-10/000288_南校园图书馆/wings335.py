"""Individually located wall runs, floor returns, four cores, emergency doorways and landings."""
from fabric import *
from portal import leaf
# run origin, upper level and group. Rising flight A heads toward +u, B toward -u.
CORE=[('M',31.2,70.54,1.52,0,5),('E',65.6,58.85,1.31,1,5),('S',16.98,11.52,1.29,1,4),('N',52.1,123.14,1.29,1,5),('NW',28.27,110.19,1.22,1,5)]
HOLE=rect(17.8,24.6,22.4,30.2)
LANDINGS={};STAIRS={};WALK_SEG=[];P5=HIGH
# Eight archive service numbers lie on an independent local stair datum.
KS=['L1','K2','L2','K4','L3','K6','L4','K8','L5']
def risers(n,z0,z1,x,y,w,L,group,level,src='P1 P2 DESIGN',direction=1):
    g=Mesh(group+'-TREADS','stair',src,level=level)
    rail=Mesh(group+'-HANDRAILS','railing',src,level=level)
    ss=Mesh(group+'-WAIST','structure',src,level=level)
    h=(z1-z0)/n;d=L/n;pts=[]
    for i in range(n):
        a=x+direction*i*d;b=a+direction*d;top=z0+(i+1)*h
        g.box(a,y,top-h-.063,b,y+w,top-.032,STONE)
        g.box(a-direction*.009,y,top-.032,b,y+w,top,TRIM)
        pts.append(((a+b)*.5,y+w/2,top))
    sm=x+direction*L
    ss.sheet([(x,y,z0-.048),(sm,y,z1-.048),(sm,y+w,z1-.048),(x,y+w,z0-.048)],.135,STONE)
    for sy in (y+.046,y+w-.046):
        for i in range(0,n,2):
            cx=x+(i+.50)*d*direction
            rail.cyl(cx,sy,z0+h*(i+1),.019,.92-h*.5,METAL,8)
        for zoff in [.23,.92]:rail.rod((x,sy,z0+zoff),(sm,sy,z1+zoff),.029 if zoff>.5 else .016,METAL,10)
    rise.append(dict(id=group,uvz=pts,levels_m=[z0,z1],riser_m=h,going_m=d,flight_width=w))
    return pts
def railing(key,a,b,z,level,h=1.06):
    g=Mesh(key,'railing','P1 DESIGN',level=level)
    pa=np.array(a);pb=np.array(b);d=np.linalg.norm(pb-pa)
    for t in np.linspace(0,1,max(2,ceil(d/.17))):
        x,y=pa+(pb-pa)*t;g.block(x,y,z,.025,.025,h,METAL)
    for dh in [.08,h-.14,h]:g.wall(a,b,z+dh,.04,.055,METAL)
def floors():
    starts=[Z['B1'],*ZP[:-1]]
    for i,z in enumerate(starts):
        key='B1' if not i else 'L'+str(i)
        poly=BBASE if i==0 else BASE
        if i==1:poly=poly.union(rect(0,33.33,8.23,47.56))
        if i==2:
            poly=poly.union(rect(0,33.33,8.23,47.56)).difference(rect(73.98,A-3.615,80,A+3.615)).difference(rect(17.2,.64,25.47,10.1))
        if i in (3,4):
            poly=poly.difference(rect(-1,-1,1.23,33.33)).difference(rect(1.23,W-6.47,1.51,W+6.47))
            # Cantilever follows the single bent central window, back to the two side piers.
            poly=poly.union(Polygon([(1.49,W-6.47),(1.49,W-5.07),(.26,W-4.05),(.26,W+4.05),(1.49,W+5.07),(1.49,W+6.47),(2.1,W+6.47),(2.1,W-6.47)]))
        if i==5:poly=poly.difference(HOLE)
        for name,x,y,w,lo,hi in CORE:
            if lo<i<=hi:
                poly=poly.difference(rect(x,y,x+5.48,y+2*w+.17))
        if i in (2,3,4,5):poly=poly.difference(rect(14.5,60.,18.4,63.45))
        plate=Mesh(key+'-SLAB','floor',('P'+str(i) if i else 'CAT')+' DESIGN',level=key)
        thickness=.27 if not i or i==1 else .235
        plate.plate(poly,z-thickness,thickness,WALL)
        if i in [0,1,4,5]:anchor(plate)
        if i in (2,3,4):
            sill=Mesh(key+'-W-CURB','trim','W21 WEST19',level=key);sill.box(1.14,0,z-.23,1.5,.25,z,BRICK)
    for key in ['K2','K4','K6','K8']:
        z=Z[key];p=Mesh(key+'-WEST-STACK-PLATE','floor','BOOK CAT DESIGN',level=key)
        p.plate(KBOX.difference(rect(14.5,60,18.4,63.45)),z-.139,.139,STONE)
        if key=='K2':anchor(p)
        railing(key+'-N-EDGE',(.39,67.80),(22.60,67.80),z,key)
        railing(key+'-E-EDGE',(22.57,48.03),(22.57,67.8),z,key)
        railing(key+'-S-EDGE',(.39,48.11),(22.57,48.11),z,key)
def cores():
    starts=[Z['B1'],*ZP[:-1]]
    for name,x,y,w,lo,hi in CORE:
        for i in range(lo,hi):
            l='B1' if not i else 'L'+str(i);b='L'+str(i+1);z=starts[i];z1=starts[i+1];mid=(z+z1)/2
            label='CORE-'+name+'-'+l;run=3.95
            f1=risers(14,z,mid,x,y,w,run,label+'-A',l)
            f2=risers(14,mid,z1,x+run,y+w+.17,w,run,label+'-B',l,direction=-1)
            m=Mesh(label+'-LANDING','floor','P1 P2 DESIGN',level=l)
            m.box(x+run,y,mid-.165,x+5.48,y+2*w+.17,mid,STONE)
            for j,(a,c) in enumerate([((x+5.48,y),(x+5.48,y+2*w+.17)),((x+run,y),(x+5.48,y)),((x+run,y+2*w+.17),(x+5.48,y+2*w+.17))]):
                railing(label+'-GUARD-'+str(j),a,c,mid,l)
            for j,yy in enumerate([y-.012,y+2*w+.182]):
                railing(label+'-SHAFT-'+str(j),(x,yy),(x+5.48,yy),z1,b)
            railing(label+'-SHAFT-E',(x+5.48,y),(x+5.48,y+2*w+.17),z1,b)
            seq=[(x-.66,y+.5*w,z),*f1,(x+4.64,y+.5*w,mid),(x+4.64,y+1.5*w+.17,mid),*f2,(x-.66,y+1.5*w+.17,z1)]
            STAIRS[(name,l)]=seq
            path(label,b,seq,.245,connection=[l,b])
    for i,(k,k2) in enumerate(zip(KS,KS[1:])):
        z,z1=Z[k],Z[k2];a=i%2==0;x=14.5 if a else 18.4;y=60.03 if a else 61.87;w=1.54;d=1 if a else -1
        flight=risers(14,z,z1,x,y,w,3.9,'STACK-'+k+'-'+k2,k,'BOOK CAT DESIGN',d)
        seq=[(x-d*.72,y+.5*w,z),*flight,(x+d*4.62,y+.5*w,z1)]
        STAIRS[('K',k)]=seq
        path('WEST-STACK-'+k+'-'+k2,k2,seq,.26,connection=[k,k2])
        for j,yy in enumerate([59.96,63.49]):railing('STACK-'+k2+'-GUARD-'+str(j),(14.47,yy),(18.42,yy),z1,k2)
    for name,u,v,w,lo,hi in CORE:
        top=starts[hi];bot=starts[lo]
        # Dedicated lifting equipment beside the eastern and main cores.
        if name not in ('M','E'):continue
        a,b=(39.3,71.00) if name=='M' else (62.0,59.16)
        if name=='M':a,b=33.05,76.26
        if name=='E':a,b=61.02,58.93
        for i in range(lo,hi+1):
            key='B1' if i==0 else 'L'+str(i);z=starts[i]
            if i==5 and name=='E':continue
            h=ZP[i]-z-.24 if i else F-z-.27
            m=Mesh('LIFT-'+name+'-'+key,'equipment','P1 P2 P3 DESIGN',level=key)
            m.box(a,b,z,a+2.81,b+2.75,z+h,BRICK)
            # Recessed door blades, stone jambs and call controls on the south face.
            for j in range(2):m.box(a+.701+j*.71,b-.052,z+.015,a+1.40+j*.71,b,z+2.20,METAL)
            for j in [.61,2.20]:m.block(a+j,b-.067,z,.12,.15,2.33,STONE)
            m.box(a+.54,b-.143,z+2.20,a+2.27,b,z+2.33,TRIM)
            m.box(a+2.41,b-.036,z+.97,a+2.53,b,z+1.28,IRON)
            for h0 in [1.06,1.18]:m.rod((a+2.47,b-.036,z+h0),(a+2.47,b-.046,z+h0),.028,TRIM,10)
# Each run is located independently, in the measured axis frame. Entries specify end points, number of bays, opening ratio, sill and type.
RUNS=[
('south-west',(0,0),(26.05,0),7,.59,1.04,'recess'),
('south-return',(26.05,0),(26.05,9.46),2,.53,1.02,'recess'),
('south-labs',(26.05,9.46),(70.52,9.46),13,.67,.86,'bench'),
('southeast-end',(70.52,9.46),(70.52,27.02),5,.53,1.00,'office'),
('E-service-south',(70.52,27.02),(75.22,27.02),1,.45,1.10,'short'),
('E-service',(75.22,27.02),(75.22,57.84),9,.57,1.02,'paired'),
('E-portal-return-S',(75.22,57.84),(79.4,57.84),1,.52,.98,'short'),
('E-portal-return-N',(79.40,82.58),(73.4,82.58),2,.55,.99,'paired'),
('E-lecture',(73.4,82.58),(73.4,98.24),5,.415,1.05,'slit'),
('E-lecture-back',(73.4,98.24),(57.5,98.24),5,.51,1.08,'tall'),
('E-neck',(57.5,98.24),(57.5,110.12),4,.53,.97,'tall'),
('NE-south',(57.5,110.12),(62.98,110.12),2,.41,1.03,'slit'),
('NE-block',(62.98,110.12),(62.98,128.22),4,.34,1.20,'slit'),
('NE-stair',(62.98,128.22),(57.56,128.22),2,.49,1.02,'short'),
('NE-fascia',(57.56,128.22),(57.56,130.63),0,.4,.9,'solid'),
('NE-fascia2',(57.56,130.63),(55.69,130.63),0,.4,.9,'solid'),
('NE-tip',(55.69,130.63),(55.69,138.15),2,.55,.93,'corner'),
('North',(55.69,138.15),(10.75,138.15),12,.70,.80,'reading'),
('North-west',(10.75,138.15),(10.75,106.42),8,.63,.87,'reading'),
('N-forecourt',(10.75,106.42),(31.4,106.42),6,.64,.86,'reading'),
('N-reveal',(31.4,106.42),(31.4,109.02),0,.48,1.0,'solid'),
('N-recess',(31.4,109.02),(39.08,109.02),2,.66,.95,'corner'),
('Inner-west',(39.08,109.02),(39.08,81.64),8,.49,1.02,'paired'),
('Tower-link',(39.08,81.64),(26.9,81.64),4,.48,1.1,'paired'),
('Tower-S',(24.42,74.2),(24.4,68.31),1,.48,1.02,'short'),
('Stack-N',(24.4,68.31),(0,68.31),7,.4,1.04,'stackside'),
('Stack-return',(0,47.56),(8.23,47.56),2,.49,.85,'stackside'),
('W-recess',(8.23,47.56),(8.23,33.33),4,.58,.92,'paired'),
('W-splay',(8.23,33.33),(0,33.33),2,.57,.96,'paired')]
COURT_RUN=[('Court-library',(24.33,27.90),(24.33,47.57),6,.748,.48,'court'),
('Court-north-west',(24.33,47.57),(43.79,47.57),5,.70,.65,'court'),
('Court-shoulder',(43.79,47.57),(43.79,53.52),2,.56,.94,'court'),
('Court-north',(43.79,53.52),(61.78,53.52),4,.72,.89,'court'),
('Court-east',(61.78,53.52),(61.78,24.82),8,.72,.76,'court'),
('Court-south',(61.78,24.82),(28.25,24.82),9,.65,.84,'court'),
('Court-south-return',(28.25,24.82),(28.25,27.90),1,.52,1.,'court'),
('Court-SW',(28.25,27.9),(24.33,27.9),1,.49,.86,'court')]
def run(row,k,quick=False):
    name,a,b,n,ratio,sill,kind=row
    if k==0:
        if name=='south-west':a=(3.85,0);b=(9.34,0);n=2
        if name=='Stack-N':b=(3.85,68.31)
        if name=='Stack-return':a=(3.85,47.56);n=1
        if name=='W-splay':b=(3.85,33.33);n=1
        if name=='E-portal-return-S':a=(75.22,57.84);b=(74,57.84);n=0
        if name=='E-portal-return-N':a=(74,82.58);b=(73.4,82.58);n=0
    if k in (1,2,3) and name=='south-west':a=(1.14,0)
    if k in (1,2,3) and name=='W-splay':b=(1.14,33.33)
    z=ZP[k];h=ZP[k+1]-z-.235
    l='L'+str(k+1);tag=l+'-F-'+name
    src='AIR21 AIR '+('COURT ' if kind=='court' else '')+'P'+str(k+1)+' DESIGN'
    w=Mesh(tag,'wall',src,level=l)
    a=np.array(a,dtype=float);b=np.array(b,dtype=float);L=np.linalg.norm(b-a);d=(b-a)/L;t=np.array([d[1],-d[0]])
    def q(v,s=0.):return tuple(a+v*d+s*t)
    def span(g,A,B,s,z0,z1,width,mat):g.wall(q(A,s),q(B,s),z+z0,z1-z0,width,mat)
    if n==0:
        span(w,0,L,0,0,h,.305,BRICK);return
    glass=Mesh(tag+'-LIGHTS','window',src,level=l)
    metal=Mesh(tag+'-FRAME','window',src,level=l)
    cop=Mesh(tag+'-DRIP','trim',src,level=l)
    dx=L/n;cut={'NE-stair':1,'N-recess':0,'Stack-N':0,'E-service':0}.get(name,-1) if k==0 else -1
    if kind=='court' and name=='Court-north' and k==0:cut=1
    if k==4 and a[0]==b[0]==39.08 and L>16 and max(a[1],b[1])<82:cut=2 if n else -1
    for j in range(n):
        center=(j+.5)*dx
        door=j==cut
        width=min(dx*.79,1.48) if door else ratio*dx
        left=center-width*.5;right=center+width*.5
        low=0 if door else sill
        high=2.46 if door else h-(.48 if kind in ('tall','reading','court') else .65)
        if kind in ['stackside'] and k>0:low=.85;high=1.71
        span(w,j*dx,left,0,0,h,.305,BRICK)
        span(w,right,(j+1)*dx,0,0,h,.305,BRICK)
        span(w,left,right,0,0,low,.305,BRICK)
        span(w,left,right,0,high,h,.305,BRICK)
        for x in [left+.041,right-.041]:span(metal,x-.038,x+.038,-.035,low,high,.123,METAL)
        span(metal,left,right,-.035,high-.074,high,.123,METAL)
        if door:
            leaf(metal,*q(left+.08,0),*q(left+.09,-width+.16),z,2.2)
            span(metal,left,right,0,2.17,2.235,.126,METAL)
            span(glass,left+.078,right-.078,-.04,2.24,high-.076,.021,GLASS)
            doors.append(dict(id=tag+'-Door',level=l,kind='terrace' if k==4 else ('emergency' if not name.startswith('Court') else 'garden'),centre_uvz=[*q(center),z],tangent=d.tolist(),width_m=width-.15))
            if not name.startswith('Court') and k==0:
                # Isolated landing at grade, with an individually supported exterior flight.
                sill0=Mesh(tag+'-Escape','stair','P1 EARTH DESIGN',level=l)
                import ground335
                ex0=q(center,2.4);g=ground335.tin(*ex0);count=max(3,int(ceil((z-g)/.165)))
                # Turn the upper portion of the stair away from narrow return walls.
                at=q(center,1.25)
                sill0.wall(q(center,.12),at,z-.22,.22,width+.25,STONE)
                for k0 in range(count):
                    z1=z-(z-g)*(k0+1)/count
                    x1=q(center,1.25+k0*.292);x2=q(center,1.25+(k0+1)*.292)
                    sill0.wall(x1,x2,z1-.235,.235,width+.23,STONE)
                for sign in [-1,1]:
                    v=center+sign*(width+.21)*.5
                    sill0.rod((*q(v,1.25),z+1.0),(*q(v,1.25+count*.292),g+1.0),.035,METAL)
                    for ii in range(0,count,3):
                        x1,y1=q(v,1.25+(ii+.5)*.292);z1=z-(z-g)*(ii+1)/count;sill0.cyl(x1,y1,z1,.025,1.08,METAL,8)
            continue
        span(metal,left,right,-.035,low,low+.075,.119,METAL)
        span(glass,left+.075,right-.075,-.035,low+.07,high-.07,.019,GLASS)
        count=3 if width>2.38 else (2 if width>1.03 else 1)
        for jj in range(1,count):
            u=left+width*jj/count
            span(metal,u-.022,u+.022,-.02,low+.074,high-.074,.082,METAL)
        upper=high-min(.68,.29*(high-low));span(metal,left,right,-.01,upper,upper+.053,.1,METAL)
        if kind in ['reading','tall','court','bench','paired']:
            span(metal,left,right,-.012,low+.43,low+.48,.084,METAL)
            if not quick:
                for u in [left+.107,right-.107]:
                    span(metal,u-.022,u+.022,.029,low+.49,upper,.049,TRIM)
                span(metal,left+.069,right-.069,.039,upper-.08,upper-.045,.048,TRIM)
        span(cop,left-.10,right+.1,.055,low-.105,low,.394,STONE)
        span(cop,left-.13,right+.13,.107,high,high+.121,.323,TRIM)
        span(cop,left-.09,right+.09,.211,low-.133,low-.105,.063,TRIM)
        if kind in ('reading','bench','paired','court','slit','stackside'):
            s0=dx*j+.024
            span(cop,s0,s0+.26,.188,-.10,h+.12,.078,BRICK)
            if kind=='reading':
                for sign in (-1,1):
                    u=left if sign<0 else right
                    metal.beam((*q(u,.031),z+high-.245),(*q(u-sign*.251,.031),z+high-.027),.08,.08,STONE)
    # Edge bands face outwards and join floor rims, without covering the main west masonry.
    if kind in ('court','reading','paired','tall','slit','bench','stackside'):
        span(cop,0,L,.027,h,h+.235,.38,STONE if k in [0,3] else BRICK)
        span(cop,0,L,.22,h+.055,h+.125,.079,TRIM)
    else:span(cop,0,L,.018,h,h+.235,.343,BRICK)
def shell(quick):
    for k in range(4):
        for row in [*RUNS,*COURT_RUN]:run(row,k,quick)
    # The fifth storey steps back on the north, keeps side flats, and leads to the tower.
    pts=list(sp.orient_polygons(HIGH).exterior.coords)
    for j,(a,b) in enumerate(zip(pts,pts[1:])):
        n=round(dist(a,b)/3.64)
        if a[0]==b[0]==79.40:n=7
        if a[0]==b[0]==39.08 and max(a[1],b[1])<82:n=5
        run(('Fifth-'+str(j),a,b,n,.56 if a[1]>=82.5 else .69,.82,'reading' if a[1]>=103 else 'tall'),4,quick)
    # One vertical stack window group in the otherwise closed archive end.
    for k in range(1,4):
        z=ZP[k];h=ZP[k+1]-z;sl='L'+str(k+1)
        w=Mesh(sl+'-STACK-END','wall','AIR21 WEST19',level=sl)
        for a,b in [(47.56,56.41),(59.35,68.31)]:
            w.box(0,a,z-.235,.35,b,z+h-.235,BRICK)
            for v in [a+.52,b-.52]:w.block(-.065,v,z-.235,.13,.41,h,BRICK)
        for a in [56.41,57.86,59.30]:w.block(.114,a,z-.235,.351,.18,h,BRICK)
        q=Mesh(sl+'-STACK-SLOTS','window','AIR21',level=sl)
        for hh in [z,z+h*.5]:
            for v in (57.13,58.58):
                w.block(.147,v,hh-.20,.34,1.34,.84,BRICK)
                q.block(.18,v,hh+.64,.03,1.30,h*.5-.84,GLASS)
                q.block(.062,v,hh+.60,.42,1.43,.081,TRIM)
                for vv in [v-.63,v+.63]:q.block(.08,vv,hh+.64,.106,.052,h*.5-.84,METAL)
                q.block(.072,v,hh+h*.5-.31,.102,1.31,.065,METAL)
    drum()
def drum():
    ps=OUT[25:38];cx=23.90;cy=78.53
    for i in range(4):
        z=ZP[i];h=ZP[i+1]-z
        name='L'+str(i+1);g=Mesh(name+'-TURRET-FACETS','wall','AIR21 AIR',level=name)
        w=Mesh(name+'-TURRET-LIGHTS','window','AIR21 AIR',level=name)
        for j,(a,b) in enumerate(zip(ps,ps[1:])):
            d=np.array(b)-np.array(a)
            if j%2==1 or dist(a,b)<.85:g.wall(a,b,z-.24,h,.32,BRICK)
            else:
                g.wall(a,b,z-.24,.96,.32,BRICK);g.wall(a,b,z+h-.79,.55,.32,BRICK)
                w.wall(a,b,z+.72,h-1.51,.035,GLASS)
                for t in [0,.5,1]:
                    x,y=np.array(a)+t*d;w.block(x,y,z+.72,.084,.084,h-1.51,METAL)
                w.wall(a,b,z+h-1.19,.076,.12,METAL)
            g.wall(a,b,z+h-.43,.12,.4,TRIM)
def make(quick):
    floors();cores();shell(quick)

