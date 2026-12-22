"""The west reader portico and the east double-height portal, measured independently in the images."""
from fabric import *
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
class Curves(BasePen):
    def __init__(self,g):super().__init__(g);self.rings=[]
    def _moveTo(self,p):self.rings.append([p])
    def _lineTo(self,p):self.rings[-1].append(p)
    def _qCurveToOne(self,b,c):
        a=self.rings[-1][-1]
        for i in range(1,5):
            t=i/4;self._lineTo(tuple((1-t)**2*a[j]+2*t*(1-t)*b[j]+t*t*c[j] for j in range(2)))
    def _curveToOne(self,b,c,d):
        a=self.rings[-1][-1]
        for i in range(1,6):
            t=i/5;self._lineTo(tuple((1-t)**3*a[j]+3*t*(1-t)**2*b[j]+3*t*t*(1-t)*c[j]+t**3*d[j] for j in range(2)))
    def _closePath(self):pass
def text3(g,text,x,y,z,h,pitch,sgn=-1):
    path=next((Path('C:/Windows/Fonts')/n for n in ['simkai.ttf','msyhbd.ttc','simhei.ttf'] if (Path('C:/Windows/Fonts')/n).exists()))
    font=TTFont(path,fontNumber=0);glyphs=font.getGlyphSet()
    for idx,c1 in enumerate(text):
        glyph=font.getBestCmap()[ord(c1)];pen=Curves(glyphs);glyphs[glyph].draw(pen);shape=Polygon()
        for ring in pen.rings:
            if len(ring)<3:continue
            shape=shape.symmetric_difference(Polygon(ring).buffer(0))
        a,b,c,d=shape.bounds;scale=h/max(c-a,d-b);old=len(g.v);g.plate(shape,0,.069,METAL)
        center=y+sgn*(idx-(len(text)-1)*.5)*pitch
        g.v[old:]=[(x+sgn*w,center+sgn*(u-(a+c)*.5)*scale,z+(v-(d+b)*.5)*scale) for u,v,w in g.v[old:]]
    font.close()
def panel(g,x,a,b,z,h,m=GLASS,t=.026):
    g.box(x-t/2,a,z,x+t/2,b,z+h,m)
def reveal(g,x,a,b,z,h,mat=METAL,th=.075,dep=.115):
    for v in (a,b):g.block(x,v,z,dep,th,h,mat)
    for H in (z,z+h-th):g.box(x-dep/2,a,H,x+dep/2,b,H+th,mat)
def leaf(g,x,y,xx,yy,z,h=2.17):
    a=(x,y);b=(xx,yy)
    g.wall(a,b,z+.055,h-.11,.018,GLASS)
    for u,v in (a,b):g.block(u,v,z,.053,.053,h,METAL)
    for dz,t in [(0,.09),(.88,.067),(h-.062,.062)]:g.wall(a,b,z+dz,t,.063,METAL)
    vec=unit(np.array([xx-x,yy-y]))
    px,py=np.array([xx,yy])-.14*vec
    for sign in (-1,1):
        ax,ay=np.array([px,py])+sign*np.array([-vec[1],vec[0]])*.067
        g.cyl(ax,ay,z+.70,.014,.67,TRIM,10)
        for dz in [.75,1.32]:g.rod((px,py,z+dz),(ax,ay,z+dz),.012,TRIM,8)
def courses(g,x,lo,hi,base,top,out=1,dy=.28,dz=.085):
    # Front brick skin with recessed bed and staggered head joints.
    n=max(1,int((top-base)/dz));dz=(top-base)/n
    for j in range(n):
        z=base+j*dz
        g.box(x,lo,z,x+out*.012,hi,z+.007,EDGE)
        for v in np.arange(lo+(.15 if j%2 else .275),hi-.014,dy):
            g.box(x,v,z+.007,x+out*.011,v+.008,z+dz,EDGE)
def soffit(g,xa,xb,ya,yb,z,rows,bays,light=True):
    g.box(xa,ya,z+.012,xb,yb,z+.055,DARK)
    dx=(xb-xa)/rows;dy=(yb-ya)/bays
    for i in range(rows):
        for j in range(bays):
            x=xa+i*dx;y=ya+j*dy
            g.box(x+.008,y+.008,z, x+dx-.008,y+dy-.008,z+.012,TRIM)
    if light:
        for i in range(1,rows,3):
            for j in range(2,bays,5):
                if i>=rows:continue
                xx=xa+(i+.5)*dx;yy=ya+(j+.5)*dy
                g.cyl(xx,yy,z-.031,.148,.031,METAL,16)
                g.cyl(xx,yy,z-.04,.121,.01,PAPER,16)
def west():
    src='W21 W26a W26b WEST19 REG'
    def m(s,role='wall',walk='obstacle',lvl='WEST'):return Mesh('W-'+s,role,src,walk=walk,level=lvl)
    p=m('PILASTERS','column');g=m('BOND','masonry');h=m('PLINTH-CAPS','trim')
    cols=[W-16.60,W-12.16,W-7.72,W-3.28,W+3.28,W+7.72,W+12.16,W+16.6,W+21.04,W+25.48,W+29.92,W+34.36,W+38.80,W+43.24,W+47.68]
    for j,v in enumerate(cols):
        x=.55;t=.90 if j in [3,4] else .812
        p.block(x,v,F+.56,t,t,3.26,BRICK)
        h.block(x,v,F,t+.047,t+.046,.56,STONE)
        h.block(x,v,F+3.82,t+.072,t+.08,.076,TRIM)
        h.block(x,v,F+3.896,t+.034,t+.035,.204,STONE)
        if j in range(0,9):courses(g,x-t/2,v-t/2,v+t/2,F+.56,F+3.82,-1)
        support_records.append(dict(id='W-post-'+str(j),component_id=h.id,uv=[x,v],z=F))
    anchor(h)
    c=m('CIRCULAR-SHAFTS','column')
    for s in [-1,1]:
        x=3.15;v=W+s*2.915
        c.cyl(x,v,F,.343,3.99,STONE,40)
        for i in range(3):c.cyl(x,v,F+3.44+i*.162,.369,.072,IRON,40)
        c.cyl(x,v,F+3.99,.37,.11,TRIM,40)
    r=m('PORTICO-BEAM','canopy');t=m('COFFERED-SOFFIT','ceiling')
    r.box(-1.12,.06,F+4.155,3.95,68.26,F+4.295,STONE)
    r.box(-1.225,-.12,F+4.10,-.91,68.45,F+4.365,TRIM)
    r.box(-1.25,-.19,F+4.365,-.91,68.48,F+4.423,EDGE)
    r.box(-1.31,-.21,F+4.423,-.91,68.52,F+4.575,TRIM)
    r.box(-1.337,-.23,F+4.575,-.9,68.54,F+4.637,STONE)
    r.box(-1.14,-.03,F+4.295,0,68.31,F+4.55,WALL)
    for v in [.08,68.16]:r.box(-.92,v,F+4.10,3.88,v+.2,F+4.58,TRIM)
    soffit(t,-.94,3.845,.20,68.08,F+4.1,7,98)
    t2=m('RECESS-SOFFIT','ceiling');soffit(t2,3.845,8.238,33.33,47.56,F+4.1,6,20)
    r.box(3.845,33.33,F+4.155,8.238,47.56,F+4.305,STONE)
    s=m('SCREEN-FRAME','door');glass=m('SCREEN-LITES','window');leafs=m('OPEN-LEAVES','door')
    bezel=m('ENTRY-LINTEL','trim');x=3.85
    for a,b in [(0,33.33),(47.56,68.31)]:
        bezel.box(x-.15,a,F+3.82,x+.15,b,F+4.31,BRICK)
        for v in np.arange(a,b-.08,.118):bezel.box(x-.164,v,F+3.824,x-.15,v+.008,F+4.086,EDGE)
    for off in (-7.15,7.15):
        bezel.block(x,W+off,F,.67,.48,3.82,BRICK)
    yy=[W+j*.89 for j in range(-7,8,2)]
    # The central field is three equal upper lights; the two surrounding pairs end at brick returns.
    runs=[(.17,W-7.39,5),(W-6.9,W-2.67,2),(W-2.67,W+2.67,3),(W+2.67,W+6.9,2),(W+7.39,33.33,4),(47.56,68.19,11)]
    for i,(a,b,n) in enumerate(runs):
        vs=np.linspace(a,b,n+1)
        if i!=2: reveal(s,x,a,b,F,3.82)
        else:
            for ve in [a,b]:s.block(x,ve,F,.115,.075,3.82,METAL)
            s.box(x-.0575,a,F+3.745,x+.0575,b,F+3.82,METAL)
        for v in vs[1:-1]:s.block(x,v,F+.02,.122,.078,3.77,METAL)
        s.box(x-.081,a,F+2.13,x+.083,b,F+2.221,METAL)
        for j,(v,tv) in enumerate(zip(vs,vs[1:])):
            panel(glass,x,v+.035,tv-.035,F+2.22,1.535)
            if i==2 and j==1:continue
            lo=v+.04;hi=tv-.04
            if i in [1,2,3]:
                mid=(lo+hi)*.5
                s.block(x,mid,F,.116,.062,2.13,METAL)
                for k,(start,end) in enumerate([(lo,mid-.031),(mid+.031,hi)]):
                    if i==3 and j==1 and k==0:leaf(leafs,x,start,x-.96,start+.156,F,2.117)
                    else:
                        panel(glass,x,start,end,F+.085,2.045)
                        s.box(x-.05,start,F+.47,x+.05,end,F+.537,METAL)
                        s.box(x-.05,start,F+.073,x+.05,end,F+.15,METAL)
                        if i==2:s.rod((x-.05,(start+end)*.5,F+1.38),(x-.079,(start+end)*.5,F+1.38),.095,STONE,20)
            else:
                s.box(x-.12,lo,F,x+.12,hi,F+.45,BRICK)
                panel(glass,x,lo,hi,F+.45,1.675)
                s.box(x-.105,lo,F+.45,x+.105,hi,F+.51,TRIM)
    # No sill across the walkable central opening.
    # U-shaped cover plate behind each side jamb.
    for sign in [-1,1]:
        s.block(3.956,W+sign*.89,F,.055,.05,2.127,METAL)
        leaf(leafs,3.96,W+sign*.905,3.96,W+sign*1.74,F,2.12)
    for lo,hi in [(W-6.9,W-6.23),(W+6.23,W+6.9)]:s.box(3.59,lo,F,3.77,hi,F+3.82,BRICK)
    # Separate independent panels in the upper entry window. One folded bay only.
    main=m('UPPER-BRICK-WINGS');piers=m('UPPER-BRICK-RETURNS','trim')
    for a,b in [(0,W-6.47),(W+6.47,33.33)]:
        main.box(1.14,a,F+4.58,1.5,b,F+13.20,BRICK)
        for v in [a+.40,b-.42,(a+b)*.5+.15]:
            piers.box(.957,v-.395,F+4.58,1.14,v+.395,F+13.20,BRICK)
            piers.box(.914,v-.405,F+13.0,1.14,v+.405,F+13.21,TRIM)
        piers.box(.827,a,F+13.2,1.5,b,F+13.44,TRIM)
        main.box(1.14,a,F+15.38,1.5,b,F+17.22,BRICK)
        for v in np.linspace(a+.06,b-.06,5):piers.block(1.19,v,F+13.44,.40,.135,1.94,BRICK)
    l=m('CLERESTORY-BLADES','louver')
    for a,b in [(0,W-6.47),(W+6.47,33.33)]:
        for i in range(6):l.box(.74,a,F+13.50+i*.303,1.09,b,F+13.609+i*.303,STONE)
        panel(glass,1.346,a,b,F+13.44,1.94)
    fw=m('BENT-MULLIONS','window'); fg=m('BENT-GLAZING','window');spn=m('BENT-OPAQUE-BANDS','spandrel')
    xs=[(1.32,-6.47),(1.32,-5.12),(.14,-4.08),(.14,-2.64),(.14,-1.055),(.14,1.055),(.14,2.64),(.14,4.08),(1.32,5.12),(1.32,6.47)]
    xs=[(x,W+y) for x,y in xs];rows=[4.58,5.82,6.55,7.43,8.51,9.36,10.91,11.7,12.68,13.55]
    for i,j in enumerate(xs):
        size=.208 if i in [4,5] else .104
        fw.block(*j,F+4.58,.174,size,8.97,METAL)
    for k,(a,b) in enumerate(zip(xs,xs[1:])):
        for j,(h0,h1) in enumerate(zip(rows,rows[1:])):
            op=j in (1,4,7,8);q=spn if op else fg
            q.wall(a,b,F+h0+.025,h1-h0-.05,.043 if op else .025,GLAZE if op else GLASS)
            fw.wall(a,b,F+h0-.026,.062,.126,METAL)
        fw.wall(a,b,F+13.51,.13,.214,TRIM)
        if k in (2,3,5,6):
            for z in [6.65,9.42]:fw.wall(a,b,F+z,.045,.135,TRIM)
    panel(fg,1.48,W-6.47,W+6.47,F+13.62,2.15)
    for offset in np.linspace(-6.47,6.47,9):fw.block(1.48,W+offset,F+13.62,.115,.092,2.15,METAL)
    main.box(1.138,W-6.47,F+15.77,1.54,W+6.47,F+17.22,BRICK)
    h=m('LIBRARY-LETTERS','inscription');text3(h,'圖書館',-.138,W,F+5.235,1.07,3.12)
    for off in [-3.12,0,3.12]:
        for hz in [4.855,5.52]:h.box(-.143,W+off-.39,F+hz,.14,W+off+.39,F+hz+.052,IRON)
    badge=m('HOUSE-NUMBER','inscription');badge.block(.066,W+3.28,F+2.48,.056,.53,.232,METAL)
    text3(badge,'335',.035,W+3.28,F+2.59,.126,.143)
    portal_tests.append(dict(id='west',screen=3.85,axis=W,inner_posts=[W-3.28,W+3.28],clear=[W-.81,W+.81],stairs=[15,16],source=['W26a','W26b','WEST19']))
def east():
    src='E21 P1 REG'
    def m(s,role='wall',lvl='EAST'):return Mesh('E-'+s,role,src,level=lvl)
    p=m('COLONNADE','column');g=m('BOND','masonry');h=m('COLUMN-STONE','trim');pipe=m('DOWNSPOUT','drainage')
    for sign in (-1,1):
        y=A+sign*4.17;x=78.68
        p.block(x,y,F+.69,1.16,1.106,3.48,BRICK);p.block(x,y,F+4.37,1.16,1.106,.54,BRICK)
        h.block(x,y,F,1.218,1.16,.69,STONE);h.block(x,y,F+4.17,1.205,1.144,.20,TRIM)
        h.block(x,y,F+4.91,1.34,1.20,.48,TRIM)
        # Both principal piers keep a stepped rectangular shaft, a central front face and a narrow edge return.
        for j in [-1,1]:
            p.block(79.28,y+j*.485,F+.69,.085,.108,3.475,BRICK)
            p.block(79.28,y+j*.485,F+4.37,.085,.108,.54,BRICK)
        courses(g,79.265,y-.456,y+.456,F+.69,F+4.17)
        p.block(78.745,y,F+5.39,1.12,1.015,11.84,BRICK)
        p.box(74,y-.504,F+5.39,78.25,y+.504,F+8.53,BRICK)
        courses(g,79.308,y-.49,y+.49,F+5.39,F+10.63)
        tube=y+sign*.63
        pipe.rod((79.504,tube,F+5.68),(79.504,tube,F+16.69),.074,TRIM,12)
        pipe.rod((79.50,tube,F+5.68),(79.50,tube-sign*.54,F+5.68),.074,TRIM,12)
        pipe.rod((79.50,tube-sign*.54,F+5.68),(79.50,tube-sign*.54,F+5.39),.074,TRIM,12)
        for dz in [6.12,8.7,11.4,14.15,16.33]:pipe.rod((79.28,tube,F+dz),(79.5,tube,F+dz),.034,METAL,10)
        support_records.append(dict(id='E-post-'+str(sign),component_id=h.id,uv=[x,y],z=F))
    s=m('RECESSED-FRAME','door');glass=m('EIGHT-LIGHTS','window');doors0=m('SWING-DOORS','door');f=m('FASCIA','spandrel')
    x=74.;vs=[A-3.60+.90*j for j in range(9)]
    for i,v in enumerate(vs):
        if i not in [2,4]:
            s.block(x,v,F,.136,.071,2.23,METAL)
        s.block(x,v,F+2.23,.147,.068,6.29,METAL)
    for n,hz in enumerate([2.23,3.74,4.10,5.36,6.46,8.47]):s.box(73.914,vs[0],F+hz-.036,74.079,vs[-1],F+hz+.037,METAL)
    for j,(a,b) in enumerate(zip(vs,vs[1:])):
        if j in [0,5,6,7]:
            panel(glass,x,a+.036,b-.036,F+.075,2.12)
            s.box(x-.045,a,F+.03,x+.048,b,F+.105,METAL)
            s.box(x-.044,a,F+1.04,x+.045,b,F+1.091,GLAZE)
            s.rod((74.025,(a+b)/2,F+1.515),(74.04,(a+b)/2,F+1.515),.094,TRIM,16)
        for h0,h1 in [(2.26,3.708),(5.395,6.424),(6.497,8.434)]:panel(glass,x,a+.034,b-.034,F+h0,h1-h0)
        for h0,h1 in [(3.775,4.065),(4.136,5.322)]:panel(f,x-.011,a+.038,b-.038,F+h0,h1-h0,GLAZE,.08)
    for j,side in [(1,1),(3,-1),(3,1),(5,-1)]:
        y=vs[j]+side*.053
        leaf(doors0,74.02,y,74.87,y+side*.074,F,2.17)
    # Open leaf pairs and their narrow centre pivot, offset from the symmetry of the arch.
    r=m('SEGMENTAL-ARCH','arch');b=m('RADIAL-VOUSSOIRS','masonry')
    half=3.67;rise0=.96;radius=(half*half+rise0*rise0)/(rise0*2);alpha=asin(half/radius);center=F+6.28-radius
    def pt(a,rad,u):return (u,A+rad*sin(a),center+rad*cos(a))
    for j in range(68):
        a=-alpha+2*alpha*j/68;aa=a+2*alpha/68
        for gg,u0,u1,dr,rr,col,off in [(r,78.53,79.21,0,.73,EDGE,0),(b,79.21,79.242,.008,.722,BRICK,.00087)]:
            pp=[(a+off,radius+dr),(aa-off,radius+dr),(aa-off,radius+rr),(a+off,radius+rr)]
            gg.prism([pt(a1,r1,u0) for a1,r1 in pp],[pt(a1,r1,u1) for a1,r1 in pp],col)
    for sgn in [-1,1]:
        for z0 in [5.32,5.65]:r.block(79.36,A+sgn*3.58,F+z0,.085,.086,.24,METAL)
    roof=m('GRID-UNDERCROFT','ceiling');soffit(roof,74.08,79.405,A-3.665,A+3.665,F+8.52,9,13)
    roof.box(74.08,A-3.665,F+8.575,79.405,A+3.665,F+8.60,STONE)
    # A column-supported upper screen, not a hole in the full-height exterior.
    ub=m('UPPER-CURTAIN','window');upper=m('UPPER-LITES','window')
    for v in vs:ub.block(79.36,v,F+8.61,.154,.078,8.62,METAL)
    for h0 in [8.59,9.4,10.43,11.31,12.14,12.9,13.98,14.84,15.65,16.48,17.18]:
        ub.box(79.275,vs[0],F+h0,79.452,vs[-1],F+h0+.052,METAL)
    for j,(a,b) in enumerate(zip(vs,vs[1:])):
        for st,en,mat in [(8.64,9.4,GLAZE),(9.45,12.13,GLASS),(12.2,13.96,GLAZE),(14.03,16.43,GLASS),(16.53,17.18,GLAZE)]:
            panel(upper,79.36,a+.035,b-.035,F+st,en-st,mat)
    wing=m('WING-RIBS');windows=m('FLANK-WINDOWS','window');fascia=m('SIDE-BEAMS','canopy')
    for side,lo,hi,n in [('S',57.84,A-4.68,3),('N',A+4.68,82.58,5)]:
        soffit(roof,74.08,79.40,lo,hi,F+4.27,8,max(n*3,6))
        fascia.box(74.0,lo,F+4.325,79.4,hi,F+4.52,TRIM)
        fascia.box(79.28,lo,F+4.91,79.50,hi,F+5.39,TRIM)
        fascia.box(74.01,lo,F+4.58,79.4,hi,F+4.91,BRICK)
        for zz in [8.5,12.85,17.1]:fascia.box(79.11,lo,F+zz,79.47,hi,F+zz+.136,STONE)
        for j in range(n):
            l=lo+j*(hi-lo)/n;r1=lo+(j+1)*(hi-lo)/n
            wing.box(79.1,l,F+5.39,79.40,l+.29,F+17.1,BRICK);wing.box(79.1,r1-.29,F+5.39,79.40,r1,F+17.1,BRICK)
            for bottom,top in [(5.39,8.50),(8.63,12.85),(12.99,17.10)]:
                t=bottom if bottom<6 else bottom+.57
                wing.box(79.1,l+.29,F+bottom,79.32,r1-.29,F+t,BRICK)
                wing.box(79.1,l+.29,F+top-.397,79.38,r1-.29,F+top,STONE)
                reveal(windows,79.17,l+.29,r1-.29,F+t,top-.397-t,th=.055,dep=.122)
                windows.block(79.17,(l+r1)/2,F+t,.1,.055,top-.397-t,METAL)
                windows.box(79.108,l+.29,F+top-.98,79.233,r1-.29,F+top-.925,METAL)
                panel(glass,79.148,l+.32,r1-.32,F+t+.05,top-.49-t)
        # At ground level the reading gallery is recessed.
        for l,r1 in zip(np.linspace(lo,hi,n+2)[:-1],np.linspace(lo,hi,n+2)[1:]):
            reveal(windows,74,l,r1,F,4.27)
            panel(glass,74,l+.043,r1-.043,F+.11,4.04)
            for z in [1.15,3.49]:windows.box(73.94,l,F+z,74.06,r1,F+z+.065,METAL)
        for v in [lo+.035,hi-.035]:fascia.box(74,v-.035,F+4.27,79.39,v+.035,F+4.94,BRICK)
    for lo,hi in [(57.84,A-4.70),(A+4.7,82.58)]:
        k=m('SIDE-RAIL-'+str(round(lo)),'railing')
        for v in np.arange(lo,hi,.165):k.block(79.235,v,F,.032,.032,1.02,METAL)
        for h0 in [.10,.88,1.022]:k.box(79.20,lo,F+h0,79.28,hi,F+h0+.045,METAL)
    for sgn in (-1,1):
        v=A+sgn*3.60
        s.box(73.86,min(v,A+sgn*4.71),F,74.15,max(v,A+sgn*4.71),F+8.52,BRICK)
        fascia.box(73.98,min(A+sgn*3.60,A+sgn*4.68),F+4.245,78.66,max(A+sgn*3.60,A+sgn*4.68),F+4.575,STONE)
        fascia.box(73.98,min(A+sgn*3.64,A+sgn*4.68),F+4.58,78.66,max(A+sgn*3.64,A+sgn*4.68),F+5.11,BRICK)
    l=m('GALLERY-IRONWORK','railing')
    for j in range(17):l.block(73.2,A-3.56+j*.445,F+4.58,.034,.034,1.09,IRON)
    for zz in [.04,.87,1.08]:l.box(73.165,A-3.58,F+4.58+zz,73.235,A+3.58,F+4.63+zz,IRON)
    for j in range(16):
        for k in [-1,1]:
            v=A-3.56+(j+.5)*.445
            l.curve([(73.2,v+k*(.115+.075*cos(t)),F+5.105+.245*sin(t)) for t in np.linspace(0,tau,13)],.012,METAL,6)
    portal_tests.append(dict(id='east',screen=74,axis=A,glass_bays=8,frame_positions=vs,clear=[[vs[1]+.18,vs[3]-.18],[vs[3]+.18,vs[5]-.18]],stairs=[4],ramp_side='south',source=['E21','P1']))

