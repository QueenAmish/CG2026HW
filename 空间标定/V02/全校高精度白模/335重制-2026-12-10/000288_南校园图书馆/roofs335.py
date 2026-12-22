"""Air21 04:56–05:16 and Air24 03:57/04:01/04:15. Independent hip planes intersect along their true shared contours."""
from fabric import *
from wings335 import HOLE
from shapely.geometry import box,LineString
S='AIR AIR21 ORTHO'
class Sheet:
    def __init__(self,label,pts):
        self.name=label;self.face=Polygon([p[:2] for p in pts]);self.trim=self.face
        self.coef=np.linalg.lstsq(np.array([[x,y,1] for x,y,z in pts]),np.array([z for x,y,z in pts]),rcond=None)[0]
    def z(self,x,y):return float(self.coef[0]*x+self.coef[1]*y+self.coef[2])
def halfplane(a,b,c):
    base=[(-80,-80),(180,-80),(180,240),(-80,240)];out=[]
    for p,q in zip(base,base[1:]+base[:1]):
        u=p[0]*a+p[1]*b+c;v=q[0]*a+q[1]*b+c
        if u>0:out.append(p)
        if (u>0)!=(v>0):
            t=u/(u-v);out.append(((1-t)*p[0]+t*q[0],(1-t)*p[1]+t*q[1]))
    return Polygon(out) if len(out)>=3 else Polygon()
faces=[]
def hip(name,x,y,X,Y,z,h,hip=.86):
    dx=X-x;dy=Y-y
    a,b,c,d=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)]
    if dx>dy:
        e=(x+dy*hip*.5,(Y+y)/2,z+h);f=(X-dy*hip*.5,(Y+y)/2,z+h)
        ps=[[a,b,f,e],[b,c,f],[c,d,e,f],[d,a,e]]
    else:
        e=((x+X)/2,y+dx*hip*.5,z+h);f=((x+X)/2,Y-dx*hip*.5,z+h)
        ps=[[a,b,e],[b,c,f,e],[c,d,f],[d,a,e,f]]
    for j,coords in enumerate(ps):faces.append(Sheet(name+'-'+str(j),coords))
def straight(g):
    if g.is_empty:return
    if g.geom_type=='LineString':
        if g.length>1e-4:yield g
    elif hasattr(g,'geoms'):
        for p in g.geoms:yield from straight(p)
def tile_plane(g,poly,z,t,mat):
    for p in polys(poly):
        for f in sp.constrained_delaunay_triangles(p).geoms:
            if f.area<1e-6:continue
            g.sheet([(x,y,z(x,y)) for x,y in list(f.exterior.coords)[:3]],t,mat)
def make(quick):
    # Southwest is four levels. The western stack end reads higher than the court link.
    hip('S-WEST',-1.37,-1.36,27.14,34.43,42.99,3.12,.80)
    hip('S-DESK',18.97,8.17,71.76,25.97,43.02,2.51,.94)
    hip('S-NARROW',60.65,16.5,71.77,46.14,43.00,1.57,.90)
    hip('S-EAST',60.66,25.94,76.4,56.90,43.01,1.96,.83)
    hip('S-LINK',7.09,24.2,25.58,50.04,43.00,2.38,.70)
    hip('STACK',-1.25,46.42,35.5,69.44,45.38,3.02,.86)
    hip('N-LOW',9.52,120.42,56.84,139.26,43.01,2.0,.89)
    hip('N-LOW-RETURN',9.54,105.26,17.70,134.98,43.02,1.17,.88)
    hip('N-READ',16.52,105.32,58.73,128.78,47.26,2.86,.97)
    hip('CENTRAL-LONG',37.88,62.11,58.70,122.7,47.26,2.72,.86)
    hip('CENTRAL-EAST',37.91,62.20,80.64,83.84,47.26,2.79,.85)
    hip('CENTRAL-SHORT',62.59,55.68,76.39,75.51,47.24,1.77,.88)
    hip('E-HIP',66.91,56.82,80.61,77.31,47.245,1.73,.83)
    covered=sp.union_all([f.face for f in faces])
    seam=set();gcap=Mesh('ROOF-HIPS-RIDGES','roof',S,level='ROOF');fas=Mesh('ROOF-FOLDED-FASCIA','trim',S,level='ROOF')
    curbs=Mesh('ROOF-SKYLIGHT-CURB','roof',S,level='ROOF')
    tg=Mesh('ROOF-SKYLIGHT-GLASS','window',S,level='ROOF')
    sv=Mesh('ROOF-FINE-RIBS','roof',S+' DESIGN',level='ROOF')
    cut=HOLE.buffer(.03,join_style=2)
    for i,f in enumerate(faces):
        for j,q in enumerate(faces):
            if i==j or not f.trim.intersects(q.face):continue
            a,b,c=q.coef-f.coef
            if abs(a)+abs(b)<1e-8:mask=q.face if c>1e-6 or (abs(c)<1e-6 and j<i) else Polygon()
            else:mask=q.face.intersection(halfplane(a,b,c))
            if not mask.is_empty:f.trim=f.trim.difference(mask)
        if f.trim.is_empty or f.trim.area<.003:continue
        sensor=f.trim.intersection(cut)
        if not sensor.is_empty and sensor.area>.001:
            clear=sensor.buffer(-.004)
            tile_plane(tg,clear,lambda x,y:f.z(x,y)+.134,.043,GLASS)
            for s in straight(cut.boundary.intersection(f.trim.buffer(.002))):
                for a,b in zip(s.coords,list(s.coords)[1:]):curbs.beam((*a,f.z(*a)+.055),(*b,f.z(*b)+.055),.128,.243,TRIM)
            for x in np.linspace(17.91,22.31,7):
                for s in straight(LineString([(x,24.5),(x,30.3)]).intersection(sensor)):
                    a,b=s.coords[0],s.coords[-1];curbs.beam((*a,f.z(*a)+.175),(*b,f.z(*b)+.175),.061,.071,STONE)
            for y in np.linspace(24.73,30.07,5):
                for s in straight(LineString([(17.8,y),(22.4,y)]).intersection(sensor)):
                    a,b=s.coords[0],s.coords[-1];curbs.beam((*a,f.z(*a)+.174),(*b,f.z(*b)+.174),.062,.074,STONE)
            f.trim=f.trim.difference(cut)
        g=Mesh('R-'+f.name,'roof',S,level='ROOF')
        tile_plane(g,f.trim,f.z,.194,TILE)
        for pp in polys(f.trim):
            for a,b in zip(pp.exterior.coords,list(pp.exterior.coords)[1:]):
                if dist(a,b)<.033:continue
                z1,z2=f.z(*a),f.z(*b);v=((*a,z1),(*b,z2))
                key=tuple(sorted(tuple(round(u,3) for u in p) for p in v))
                if key in seam:continue
                seam.add(key)
                if abs(z1-z2)<.001 and min(abs(z1-level) for level in [42.99,43.,43.01,43.02,45.38,47.26,47.24,47.245])<.01:
                    fas.beam((*a,z1-.145),(*b,z2-.145),.197,.23,TRIM)
                    fas.beam((*a,z1-.027),(*b,z2-.027),.227,.076,STONE)
                    fas.beam((*a,z1-.236),(*b,z2-.236),.129,.073,METAL)
                elif min(z1,z2)>42.9:
                    gcap.beam((*a,z1+.043),(*b,z2+.043),.155,.119,STONE)
                    gcap.rod((*a,z1+.118),(*b,z2+.118),.051,TILE,8)
        # Raised courses track the slope, with a finer spacing on the visible south sample.
        if not quick or f.name in ['S-WEST-0','N-READ-0','S-DESK-0']:
            x,y,X,Y=f.trim.bounds;along=abs(f.coef[0])>abs(f.coef[1]);pitch=.33 if not quick else .62
            for a in np.arange((y if along else x)+pitch*.4,Y if along else X,pitch):
                seg=LineString([(x,a),(X,a)] if along else [(a,y),(a,Y)])
                for l in straight(seg.intersection(f.trim)):
                    a0,b0=l.coords[0],l.coords[-1]
                    if dist(a0,b0)<.10:continue
                    sv.beam((*a0,f.z(*a0)+.010),(*b0,f.z(*b0)+.010),.051,.024,TILE)
    # Upstand at the western archive roof. Independent terrace by the tower remains uncovered.
    up=Mesh('STACK-ATTIC','wall','AIR21 AIR DESIGN',level='ROOF')
    for a,b in [((0,47.56),(24.36,47.56)),((24.36,47.56),(24.36,48.15)),((24.36,48.15),(34.25,48.15)),((34.25,48.15),(34.25,68.31)),((34.25,68.31),(0,68.31)),((0,68.31),(0,47.56))]:
        up.wall(a,b,42.87,2.39,.3,BRICK);up.wall(a,b,44.8,.136,.39,TRIM)
    boxy=Mesh('NE-MONITOR','roof','AIR AIR21',level='ROOF')
    boxy.box(15.3,127.69,43.37,51.1,128.03,47.11,GLASS)
    for u in np.linspace(15.64,50.86,11):
        boxy.beam((u,128.02,46.83),(u,132.84,44.64),.206,.24,TRIM)
        boxy.block(u,127.93,43.38,.15,.20,3.66,STONE)
        boxy.beam((u,128.04,46.11),(u,131.67,44.89),.123,.107,METAL)
    # Structural roof slabs below upper roofs and flat mechanical roofs.
    deck=Mesh('TOP-FLOOR-COVER','roof',S,level='ROOF')
    deck.plate(HIGH,46.95,.22,TRIM)
    for k,(a,b,c,d) in enumerate([(57.47,82.58,73.4,98.24),(57.51,110.12,62.98,128.22),(35.72,49.03,43.4,55.92)]):
        z=47.17 if k==0 else 42.87
        slab=Mesh('PARAPET-'+str(k),'roof',S,level='ROOF')
        slab.box(a,b,z,c,d,z+.09,STONE)
        for p,q in [((a,b),(c,b)),((c,b),(c,d)),((c,d),(a,d)),((a,d),(a,b))]:
            slab.wall(p,q,z+.09,.56,.2,BRICK);slab.wall(p,q,z+.65,.066,.256,TRIM)
        if k!=0:
            equip=Mesh('HVAC-'+str(k),'equipment','AIR DESIGN',level='ROOF')
            for j in range(4 if k==1 else 6):
                x=a+1.0+(j%3)*1.42;y=b+1.05+(j//3)*1.36
                equip.block(x,y,z+.09,1.19,.86,.16,METAL)
                equip.block(x,y,z+.25,1.14,.815,.79,STONE)
                equip.rod((x,y-.43,z+.65),(x,y-.40,z+.65),.289,DARK,20)
                for r in [.12,.19,.26]:equip.curve([(x+r*cos(t),y-.44,z+.65+r*sin(t)) for t in np.linspace(0,tau,19)],.011,STONE,6)
    # Narrow terrace rails marked by square masonry piers and caps.
    rail=Mesh('TERRACE-PIERS','railing','AIR AIR21',level='ROOF')
    for a,b in [((26.93,81.52),(39.0,81.52)),((24.52,68.5),(24.52,74.1)),((43.93,53.7),(61.61,53.7))]:
        pp=np.array(a);q=np.array(b)
        rail.wall(a,b,42.87,.835,.24,STONE);rail.wall(a,b,43.705,.072,.3,TRIM)
        for t in np.linspace(0,1,ceil(dist(a,b)/3.25)+1):
            u,v=pp+t*(q-pp);rail.block(u,v,42.87,.41,.41,.96,BRICK);rail.block(u,v,43.83,.46,.46,.092,TRIM)
    tower()
    if gcap.v:anchor(gcap)
def tower():
    g=Mesh('DRUM-UPPER','wall','AIR AIR21',level='ROOF')
    l=Mesh('DRUM-CROWN-GLASS','window','AIR AIR21',level='ROOF')
    cap=Mesh('DRUM-GREEN-CAP','roof','AIR AIR21',level='ROOF');x=23.90;y=78.53;r=4.25
    def p(t,d=r):return (x+d*cos(t),y+d*sin(t))
    for i in range(8):
        a=i*tau/8+pi/8;b=a+tau/8
        q1,q2=p(a),p(b)
        if i not in [6,7]:
            g.wall(q1,q2,42.87,2.25,.276,BRICK)
        else:
            g.wall(q1,q2,44.99,.13,.276,BRICK)
            g.block(*q1,42.87,.18,.18,2.12,BRICK)
        g.wall(q1,q2,45.12,.27,.46,TRIM)
        g.wall(q1,q2,45.39,.31,.306,BRICK)
        l.wall(q1,q2,45.70,1.355,.042,GLASS)
        l.wall(q1,q2,46.32,.075,.12,METAL)
        for j in [0,.5]:
            u,v=np.array(q1)+(np.array(q2)-q1)*j;l.block(u,v,45.7,.12,.12,1.36,METAL)
        g.block(*q1,45.7,.30,.30,1.36,BRICK)
        g.wall(q1,q2,47.055,.189,.41,TRIM)
        qa,qb=p(a,4.68),p(b,4.68)
        cap.sheet([(*qa,47.38),(*qb,47.38),(*p(b,.38),49.630),(*p(a,.38),49.630)],.173,TILE)
        cap.rod((*qa,47.41),(*p(a,.33),49.72),.069,STONE,12)
        cap.wall(qa,qb,47.123,.23,.155,TRIM)
    cap.cyl(x,y,49.46,.43,.24,STONE,24);cap.cyl(x,y,49.70,.12,.54,TRIM,16)
    cap.ellipse(x,y,50.255,.185,.185,.18,STONE,16);cap.cyl(x,y,50.42,.044,.28,TRIM,12,.014)
    anchor(cap)

