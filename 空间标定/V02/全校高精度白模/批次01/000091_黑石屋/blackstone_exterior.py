"""Observed exterior forms: two wings, west portal, paired towers, and north porch."""

import math

from blackstone_geometry import Face, MeshBuffer, Port


F1 = 21.868036571
F2 = 24.918036571
F3 = 27.668036571
B1 = 19.268036571
E1 = 27.62
E3 = 30.12
NORTH_X = -5.88
NORTH_Z = 21.344
OCT_CENTER = (-8.0,-5.35)
OCT_RADIUS = 1.86
OCT_HIP = 28.065


def octagon(radius=OCT_RADIUS):
    return [(OCT_CENTER[0]+radius*math.cos(math.pi/8+j*math.pi/4),
             OCT_CENTER[1]+radius*math.sin(math.pi/8+j*math.pi/4)) for j in range(8)]


def opening(cx, width, floor, height, sill=0., rise=0.):
    return Port(cx-width/2,cx+width/2,floor+sill,floor+sill+height,rise)


def window(face, mesh, opening, guard=False, complexity=1):
    s0,s1,b,h=opening.left,opening.right,opening.bottom,opening.head
    grain=.039 if complexity==1 else .058
    depth=.119
    face.band(mesh,s0-.075,s1+.075,b-.065,b+.009,-.137,.255,"stone")
    face.band(mesh,s0-.04,s1+.04,b-.081,b-.059,-.093,.154,"stone_dark")
    for lo,hi in ((s0+.009,s0+grain),(s1-grain,s1-.009)):
        face.band(mesh,lo,hi,b,h,depth-.047,depth+.037,"frame")
    face.band(mesh,s0+.012,s1-.012,b,b+grain,depth-.047,depth+.037,"frame")
    face.band(mesh,s0+.012,s1-.012,h-grain,h+.002,depth-.047,depth+.037,"frame")
    face.band(mesh,s0+grain*.8,s1-grain*.8,b+grain*.8,h-grain*.8,depth,depth+.026,"glass")
    center=(s0+s1)/2
    face.band(mesh,center-.022,center+.022,b,h,depth-.054,depth-.007,"frame")
    for row in (.33,.65):
        z=b+(h-b)*row
        face.band(mesh,s0+grain,s1-grain,z-.017,z+.017,depth-.066,depth-.005,"frame")
    if opening.rise:
        rx=(s1-s0)/2
        curve=[(center+rx*math.cos(math.pi*j/30),h+opening.rise*math.sin(math.pi*j/30)) for j in range(31)]
        face.prism(mesh, curve, depth,depth+.025,"glass_light")
        face.line(mesh,curve,.041,"frame",d=depth-.037,n=9)
        for f in (.23,.50,.77):
            s=s0+f*(s1-s0)
            face.band(mesh,s-.017,s+.017,h,opening.ceiling(s),depth-.036,depth,"frame")
        face.fan(mesh,center,h,rx,opening.rise,.10,23,"brick",depth=-.027,offset=.009)
    if guard:
        g=s0+.09
        while g<s1-.06:
            face.line(mesh,[(g,b+.075),(g,h-.13)],.0103,"iron",d=-.037,n=8)
            for row in (.17,.72):
                gz=b+(h-b)*row
                for side in (-1,1):
                    face.line(mesh,[(g+side*(.045+.022*j/12)*math.sin(math.pi*2.25*j/12),
                                      gz+ (.06+.018*j/12)*math.cos(math.pi*2.25*j/12)) for j in range(13)],
                              .0088,"iron",d=-.047,n=7)
            g+=.154
        for z in (b+.075,h-.13):
            face.line(mesh,[(s0+.05,z),(s1-.05,z)],.016,"iron",d=-.040,n=8)
    if complexity>=2:
        face.band(mesh,s0-.064,s1+.064,h+.012,h+.092,-.067,.013,"stone_light")


def door_leaf(width,height):
    b=MeshBuffer()
    b.box(.01,width-.015,0,.075,0,.66,"frame")
    b.box(.011,width-.017,.077,.10,.12,.54,"panelling")
    b.box(.073,width-.075,.04,.079,.74,height-.08,"glass_light")
    for a,d in ((.003,.081),(width-.088,width-.006)):
        b.box(a,d,0,.104,.59,height,"frame")
    for z in (.61,1.23,1.76,height-.052):
        b.box(.07,width-.071,0,.105,z,z+.036,"frame")
    for x in (width*.34,width*.66):
        b.box(x-.015,x+.015,.01,.12,.67,height,"frame")
    b.tube([(width-.115,.145,.84),(width-.115,.150,1.081)],.024,"stone_light",10)
    for z in (.16,1.87):
        b.tube([(.026,.123,z),(.026,.123,z+.11)],.018,"iron",10)
    return b


def doors(face, out, center, level, clear_width, height, depth=.24):
    hingeL=center-clear_width/2
    hingeR=center+clear_width/2
    for hinge,s in ((hingeL,1),(hingeR,-1)):
        yaw=.5*math.pi
        leaf=door_leaf(clear_width/2-.009,height)
        out.merge(leaf,lambda x,y,z:face.p(hinge+s*(x*math.cos(yaw)-y*math.sin(yaw)),level+z,
                                               depth+x*math.sin(yaw)+y*math.cos(yaw)))


def lantern(face, mesh,s,z):
    for i in range(6):
        t=math.tau*i/6
        u=math.tau*(i+1)/6
        q=[]
        for level,r in ((z-.14,.067),(z+.105,.105)):
            q.extend(face.p(s+r*math.cos(k),level,-.193+r*math.sin(k)) for k in (t,u))
        mesh.add(q,[(0,1,3,2)],"glass_light")
        mesh.tube([q[0],q[2]],.009,"iron",8)
    x,y,_=face.p(s,z,-.193)
    mesh.lathe(x,y,[(z+.095,.111),(z+.126,.126),(z+.166,.086),(z+.213,.046),(z+.247,.008)],"iron",16)
    mesh.lathe(x,y,[(z-.209,.013),(z-.186,.042),(z-.141,.081)],"iron",16)
    mesh.tube([face.p(s,z-.18,-.193),face.p(s,z-.223,-.10),face.p(s,z-.16,-.066)],.018,"iron",9)


def west_portal(m,face,portal):
    x=(portal.left+portal.right)/2
    w=(portal.right-portal.left)/2
    spring=portal.head
    for off,tone in ((.026,"brick"),(.147,"alt"),(.266,"brick")):
        face.fan(m,x,spring,w,portal.rise,.103,37,tone,depth=-.106+off*.08,offset=off)
    for s in (portal.left,portal.right):
        for a,b in ((.018,.124),(.149,.247),(.267,.366)):
            sign= -1 if s<x else 1
            aa,bb=sorted((s+sign*a,s+sign*b))
            face.band(m,aa,bb,F1+.002,spring+.018,-.074,.02,"brick")
            for n in range(1,31):
                z=F1+.072*n
                if z<spring-.023:
                    face.band(m,aa+.004,bb-.006,z,z+.002,-.081,-.076,"stone_dark")
    face.band(m,portal.left+.013,portal.right-.013,spring-.139,spring+.022,.001,.38,"stone_light")
    face.band(m,portal.left+.016,portal.right-.016,spring-.182,spring-.133,-.045,.414,"stone")
    for i in range(9):
        s0=portal.left+.008+i*(2*w-.016)/9
        s1=s0+(2*w-.016)/9
        h0=portal.ceiling(s0)-.066
        h1=portal.ceiling(s1)-.066
        hm=portal.ceiling((s0+s1)/2)-.066
        if min(h0,h1)<=spring:
            continue
        upper=[(s0,spring+.029),(s1,spring+.029),(s1,h1),
               ((s0+s1)/2,hm),(s0,h0)]
        face.prism(m,upper,.118,.137,["glass","glass_mid","glass_light"][i%3])
        m.tube([face.p(s1,spring+.011,.106),face.p(s1,h1,.106)],.018,"frame",8)
        poly=[(s0+.027,spring+.054),(s1-.032,spring+.054),(s1-.015,h1-.09),
              ((s0+s1)/2,hm-.022),(s0+.017,h0-.088),(s0+.027,spring+.054)]
        if min(p[1] for p in poly[2:5])>spring+.054:
            face.line(m,poly,.018,"frame",d=.09,n=8)
    ss=[(x+w*math.cos(i*math.pi/40),spring+portal.rise*math.sin(i*math.pi/40)) for i in range(41)]
    face.line(m,ss,.046,"frame",.079,n=10)
    face.band(m,portal.left+.03,portal.right-.03,F1+.0,F1+.025,-.018,.456,"stone")
    door_w=1.52
    pl=portal.left+.045
    pr=portal.right-.045
    for a,b in ((pl,x-door_w/2),(x+door_w/2,pr)):
        mid=(a+b)/2
        face.band(m,a,b,F1+.025,F1+.53,.086,.154,"frame")
        face.band(m,a+.067,b-.068,F1+.126,F1+.441,.072,.083,"panelling")
        face.band(m,a+.034,b-.034,F1+.53,spring-.231,.134,.153,"glass")
        for aa,bb in ((a,a+.046),(b-.046,b)):
            face.band(m,aa,bb,F1+.5,spring-.184,.066,.184,"frame")
        for dz in (.532,1.046,1.605,1.823):
            face.band(m,a,b,F1+dz,F1+dz+.035,.07,.153,"frame")
        # Geometric diamond in the fixed top sidelight, read from the photographs.
        z=F1+1.879
        line=[(mid,z+.199),(b-.071,z),(mid,z-.199),(a+.071,z),(mid,z+.199)]
        face.line(m,line,.015,"frame",d=.047,n=8)
    doors(face,m,x,F1+.012,door_w,1.984)
    face.band(m,x-w+.012,x+w-.012,F1+2.006,spring-.16,.071,.206,"frame")
    for v in (-1,1):
        lantern(face,m,x+v*(w+.431),F1+1.342)
        face.rhombus(m,x+v*(w+.638),spring+.358,.389,.487)
    face.band(m,x-door_w*.5-.059,x+door_w*.5+.059,F1+1.988,F1+2.079,.034,.227,"frame")


def north_portal(m,face,p):
    x=(p.left+p.right)*.5
    w=(p.right-p.left)*.5
    face.fan(m,x,p.head,w,p.rise,.132,28,"brick",depth=-.06,offset=.018)
    for u in (-1,1):
        a=x+u*(w+.18)
        face.band(m,a-.117,a+.117,NORTH_Z-.01,p.head+.072,-.223,.087,"brick")
        face.band(m,a-.167,a+.167,NORTH_Z-.074,NORTH_Z+.24,-.287,.121,"stone")
        lantern(face,m,x+u*(w+.277),NORTH_Z+1.417)
    face.band(m,p.left,p.right,p.head-.021,p.head+.039,.014,.32,"frame")
    arch=[(x+w*math.cos(i*math.pi/40),p.head+p.rise*math.sin(i*math.pi/40)) for i in range(41)]
    face.prism(m,arch,.139,.172,"glass_light")
    face.line(m,arch,.033,"frame",.098,n=9)
    for f in (-.55,0,.55):
        u=x+f*w
        face.band(m,u-.019,u+.019,p.head,p.ceiling(u),.094,.139,"frame")
    doors(face,m,x,NORTH_Z+.009,1.44,2.037)


def plinth(builder,site):
    ring=[tuple(a) for a in site["building_outer_ring"][:-1]]
    from blackstone_geometry import orientation
    if orientation(ring)<0:
        ring.reverse()
    z0=19.63
    z1=21.64
    for j,(start,end) in enumerate(zip(ring,ring[1:]+ring[:1])):
        face=Face(start,end)
        if face.length<.04:
            continue
        step_cut=[]
        if all(abs(v[0]+8.6)<.01 for v in (start,end)):
            cross=(start[1]-(-1.))
            if 1.45 < cross < face.length-1.45:
                step_cut.append(opening(cross,2.55,20.46,1.205))
        if all(abs(v[1]-10)<.01 for v in (start,end)):
            cross=start[0]-NORTH_X
            if 1.12<cross<face.length-1.12:
                step_cut.append(opening(cross,2.25,20.45,1.207))
        vents=[]
        for q in range(1,math.floor((face.length+2.8)/2.85)):
            u=q*2.85
            if u+.32>face.length:
                continue
            if not any(c.left-.39<u<c.right+.39 for c in step_cut):
                vents.append(opening(u,.41,21.25,.16))
        mesh=face.wall(z0,z1,.29,vents+step_cut)
        # Full-height lower face is independent from the small stone setts on
        # the visible top courses. Positive spacing reads in orthographic views.
        for row in range(6):
            low=20.14+row*.253
            high=min(low+.243,z1-.018)
            v0=-(row%2)*.26
            while v0<face.length:
                a=max(.004,v0+.006)
                b=min(face.length-.006,v0+.533)
                if b-a>.027 and high-low>.014 and not any(
                    a<h.right+.013 and b>h.left-.013 and low<h.head and high>h.bottom
                    for h in vents+step_cut
                ):
                    hue=("stone","stone_light","stone","stone_dark","stone_light")[(row*5+int(v0*39))%5]
                    cap=min(.032,(b-a)*.16)
                    face.prism(mesh,[(a+cap,low),(b-cap,low),(b,low+.032),(b,high-.035),(b-cap,high),
                                     (a+cap,high),(a,high-.028),(a,low+.030)],-.032,-.004,hue)
                v0+=.547
        for h in vents:
            face.band(mesh,h.left,h.right,h.bottom-.028,h.bottom+.007,-.052,.14,"stone_dark")
            for x in (h.left+.053,h.left+.132,h.left+.219,h.right-.078):
                face.line(mesh,[(x,h.bottom),(x,h.head)],.0081,"iron",.032,n=8)
        gid=f"BS-P-{j:02d}"
        builder.emit(gid,"随坡石勒脚 "+str(j+1),mesh,"foundation",("BS-COMMONS-W","BS-WGB-N","V01/校园显示地形"),
                     "photo_estimated",group="Site")


def facade(builder, key, name,start,end,z1,pg,style,port=None,south_grille=False,
           trip=False,z0=21.64,lower_mask=""):
    face=Face(start,end)
    panes=[]
    for row in pg:
        s,w,z,h,sl,r = row
        panes.append(opening(s,w,z,h,sl,r))
    apertures=list(panes)
    if port:
        apertures.append(port)
    base=face.wall(z0,z1,.394,apertures,masonry=True)
    g="Exterior"
    ids=style[0]
    source_state=style[1]
    builder.emit(key+"-wall",name+"实体砖墙",base,"wall",ids,source_state,walk="obstacle",group=g)

    detail=MeshBuffer()
    for i,h in enumerate(panes):
        window(face,detail,h,guard=south_grille,complexity=2 if trip or key in {"BS-E-W3","BS-E-N3"} else 1)
        if trip or key in {"BS-E-W3","BS-E-N3"}:
            if h.left-.2>.08:
                face.rhombus(detail,h.left-.158,h.head-.114,.116,.144)
    for z in [v for v in (21.646,F2-.23,F3-.242,z1-.105) if z0<v+.001<z1+.008]:
        cuts=sorted((h.left-.015,h.right+.015) for h in apertures if h.bottom-.04<=z<=h.head+h.rise+.048)
        previous=0.
        for low,high in [*cuts,(face.length,face.length)]:
            if low>previous+.009:
                face.band(detail,max(.002,previous),min(face.length-.002,low),z-.04,z+.029,-.059,.015,"stone")
            previous=max(previous,high)
    if port and lower_mask=="west":
        west_portal(detail,face,port)
    if port and lower_mask=="north":
        north_portal(detail,face,port)
    if lower_mask=="west":
        for i,s in enumerate((.44,face.length-.41)):
            if s>.16 and s<face.length-.16:
                face.rhombus(detail,s,F2+.402,.24,.307)
    if detail.faces:
        builder.emit(key+"-trim",name+"窗格、窗台和门墙拼砌",detail,"window",ids,source_state,group=g)


def exterior(builder,site):
    p=octagon()
    y0=min(q[1] for q in p)
    y1=max(q[1] for q in p)
    wids=("BS-COMMONS-W","BS-WGB-W","BS-SYS25-W")
    nids=("BS-WGB-N","BS-ROADS21","BS-FUND")
    sids=("BS-RED26-S","BS-WGB-ROOF","BS-FUND")
    after=2.82-y1
    west_door=opening(3.82,2.59,F1-.002,2.52,0.,1.285)
    facade(builder,"BS-E-W","西面中央居中退进处",(-8.6,2.82),(-8.6,y1),E1,
           [(1.06,.76,F1,1.82,.306,0),(after-.64,.69,F1,1.891,.305,0)],
           (wids,"photo_estimated"),west_door,lower_mask="west",trip=True)
    l=y0+10.
    facade(builder,"BS-E-WS","西南侧低翼",(-8.6,y0),(-8.6,-10),E1,
           [(.60,.76,F1,1.50,.67,0),(.60,.78,F2,1.46,.434,0),
            (l-.54,.72,F1,1.4,.65,0),(l-.54,.72,F2,1.36,.43,0)],
           (wids,"photo_estimated"))
    pW=[(v,w,z,h,off,0) for z,off,h in ((F2,.48,1.454),(F3,.47,1.48))
        for v,w in ((2.35,1.10),(4.02,1.10))]
    pW.extend(((1.62,.75,F1,1.61,.65,0),(3.38,1.15,F1,1.85,.43,.22),(5.07,.79,F1,1.57,.65,0)))
    facade(builder,"BS-E-W3","西北方塔西立面",(-8.6,10),(-8.6,2.82),E3,pW,(wids,"photo_estimated"),trip=True)
    # The north wall runs east to west. Its doorway sits on the lower entrance offset.
    nd=opening((-1.56)-NORTH_X,1.75,NORTH_Z-.002,2.098,0.,.434)
    pN=[(v,1.02,z,1.38,.5,0) for z in (F2,F3) for v in (2.62,5.41)]
    pN.extend(((1.89,.73,F1,1.47,.61,.18),(6.18,.73,F1,1.45,.62,0)))
    facade(builder,"BS-E-N3","西北方塔北立面及北侧门",(-1.56,10),(-8.6,10),E3,pN,
           (nids,"photo_estimated"),nd,lower_mask="north",trip=True)
    lowN=[(s,w,z,h,sl,r) for z,sl,h,r in ((F1,.58,1.64,.18),(F2,.47,1.45,0))
          for s,w in ((1.22,.76),(3.31,1.71),(6.27,.77),(8.74,.87))]
    facade(builder,"BS-E-N","北翼低层北立面",(8.6,10),(-1.56,10),E1,lowN,
           (nids,"inferred"),south_grille=True)
    facade(builder,"BS-E-S","西翼南向露出侧",(-8.6,-10),(-.4,-10),E1,
           [(1.44,.94,F1,1.52,.59,.13),(4.42,1.56,F1,1.62,.52,.17),(6.79,.94,F1,1.52,.59,0),
            (1.45,.86,F2,1.49,.48,0),(4.19,2.48,F2,1.41,.48,.21),(6.86,.88,F2,1.40,.48,0)],
           (sids,"photo_estimated"),south_grille=True)
    facade(builder,"BS-E-ES","北翼偏东外端",(8.6,2.6),(8.6,10),E1,
           [(s,w,z,h,off,r) for z,h,off,r in ((F1,1.68,.53,.21),(F2,1.45,.486,0))
            for s,w in ((1.66,.80),(4.99,1.31))],(sids,"inferred"),south_grille=True)
    facade(builder,"BS-E-IS","北翼向内院一边",(-.4,2.6),(8.6,2.6),E1,
           [(s,w,z,h,off,r) for z,h,off,r in ((F1,1.61,.60,.28),(F2,1.48,.449,0))
            for s,w in ((1.39,.92),(3.87,.76),(6.10,1.53),(7.96,.71))],
           (sids,"inferred"))
    facade(builder,"BS-E-EW","西翼向东的内院外墙",(-.4,-10),(-.4,2.6),E1,
           [(s,w,z,h,off,r) for z,h,off,r in ((F1,1.52,.51,.14),(F2,1.43,.475,0))
            for s,w in ((1.34,.85),(4.77,1.38),(8.54,.88),(11.29,.72))],(sids,"inferred"))
    facade(builder,"BS-E-S3","方塔上部南面",(-8.6,2.82),(-1.56,2.82),E3,
           [(1.79,1.03,F3,1.442,.508,0),(4.51,1.1,F3,1.46,.495,0)],
           (nids,"photo_estimated"),z0=27.58)
    facade(builder,"BS-E-E3","方塔上部东面",(-1.56,2.82),(-1.56,10),E3,
           [(2.85,1.04,F3,1.35,.66,0),(5.24,1.06,F3,1.35,.66,0)],
           (nids,"inferred"),z0=27.58)
    plinth(builder,site)
    build_octagonal_wall(builder)


def build_octagonal_wall(builder):
    axes=octagon()
    sources=("BS-WGB-ROOF","BS-RED26-S","BS-ROOM18")
    for i,(a,b) in enumerate(zip(axes,axes[1:]+axes[:1])):
        path=Face(a,b)
        mx=path.length/2
        bits=MeshBuffer()
        holes=[]
        if i==7:
            # Return into the west low wing at each landing.
            holes=[opening(mx,1.23,z,2.143,0,.10) for z in (F1,F2)]
        elif i in (1,2,3,4,5,6):
            holes=[opening(mx,.584,F2,1.22,.49,.0)]
            if i in (1,3,5,6):
                holes.append(opening(mx,.442,F1,1.06,.79,0))
            for p in holes:
                window(path,bits,p,guard=i in (2,4),complexity=1)
        wall=path.wall(21.64,OCT_HIP-.025,.192,holes,masonry=True)
        path.bricks(bits,F1+.012,OCT_HIP-.159,holes,.072,.224,depth_low=.1912,depth_high=.205)
        for z in (F2-.112, F2+.166, OCT_HIP-.174):
            path.band(bits,.002,path.length-.003,z,z+.068,-.071,.135,"stone")
        path.rhombus(bits,mx,OCT_HIP-.64,.385,.418)
        if i==7:
            for p in holes:
                for s in (p.left,p.right):
                    path.band(bits,s-.038,s+.038,p.bottom,p.head+.017,-.02,.21,"stone")
                path.fan(bits,mx,p.head,(p.right-p.left)/2,.10,.089,22,"brick",depth=-.052,offset=.003)
        builder.emit(f"BS-O-W{i}",f"多边角塔实体窗墙 {i+1}",wall,"wall",sources,"photo_estimated",
                     walk="obstacle",group="Exterior")
        builder.emit(f"BS-O-D{i}",f"多边角塔窗台、菱花和隔层石带 {i+1}",bits,"ornament",sources,
                     "photo_estimated",group="Exterior")
