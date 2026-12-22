"""Brickwork, gallery, roof, and timber opening geometry for the former Third Dormitory."""

from math import ceil

from metric_geometry import Face, MeshBuffer, Port
from plan_098 import BAY_BOUND,E,EAVE,FLOORS,GALLERY,N,PORT,RIDGE,S,W,label


def emit(b,key,mesh,role,source="LW-RM",floor="",walk=None,room=None,state="inferred"):
    if mesh.faces:
        return b.emit(key,key,mesh,role,(source,),state,floor,walk,room)


def window(face,mesh,p,divisions=3,glaze=.24):
    x0,x1,z0,z1=(p.left+.035,p.right-.035,p.bottom+.036,p.head-.028)
    t=.047
    cols=[x0+(x1-x0)*i/divisions for i in range(divisions+1)]
    levels=[z0,z0+(z1-z0)*.43,z0+(z1-z0)*.71,z1]
    for x in cols:
        face.band(mesh,x-t*.5,x+t*.5,z0,z1,glaze-.045,glaze+.087,"frame")
    for i,z in enumerate(levels):
        for a,c in zip(cols,cols[1:]):
            face.band(mesh,a+t*.5,c-t*.5,z-t*.46,z+t*.46,glaze-.048,glaze+.083,"frame")
    for a,c in zip(cols,cols[1:]):
        for e,f in zip(levels,levels[1:]):
            face.band(mesh,a+t*.55,c-t*.55,e+t*.52,f-t*.54,glaze+.006,glaze+.029,"glass")
    if p.rise:
        for j in range(26):
            a=x0+(x1-x0)*j/26
            c=x0+(x1-x0)*(j+1)/26
            l,h=p.ceiling(a)-.036,p.ceiling(c)-.036
            face.prism(mesh,[(a,z1+.022),(c,z1+.022),(c,h),(a,l)],glaze,glaze+.023,"glass_mid")
        pts=[(x0+(x1-x0)*i/28,p.ceiling(x0+(x1-x0)*i/28)-.024) for i in range(29)]
        face.line(mesh,pts,.027,"frame",d=glaze-.016,n=6)


def brick_arch(face,mesh,p,wide=.11):
    a,c,z=p.left,p.right,p.head
    if p.rise:
        face.fan(mesh,(a+c)*.5,z,(c-a)*.5,p.rise,wide,max(12,round((c-a)*12)),material="brick",depth=-.034)
    else:
        for j in range(max(5,round((c-a)/.103))):
            n=max(5,round((c-a)/.103))
            lo=a-.045+j*(c-a+.09)/n
            hi=a-.045+(j+1)*(c-a+.09)/n-.004
            face.band(mesh,lo,hi,z+.019,z+wide+.011,-.035,-.011,"brick")
    face.band(mesh,a-.068,c+.068,p.bottom-.107,p.bottom-.011,-.14,.057,"stone_light")
    face.band(mesh,a-.067,c+.067,p.bottom-.108,p.bottom-.085,-.155,-.015,"stone")
    for x in (a,c):
        face.band(mesh,x-.018,x+.018,p.bottom+.003,p.head-.004,.0,.033,"mortar")


def upper_slot(level,lo,hi):
    z=FLOORS[level]
    width=hi-lo
    if level==1:
        return Port(lo+.47,hi-.47,z+.71,z+2.263,min(.235,width*.12))
    if level==2:
        return Port(lo+.52,hi-.52,z+.72,z+2.539)
    return Port(lo+.48,hi-.48,z+.71,z+2.266,.144)


def enclosure(b):
    for side,edge in (("south",Face((W,S),(E,S))),("east",Face((E,S),(E,N))),("west",Face((W,N),(W,S)))):
        face=edge
        ports=[]
        if side=="south":
            starts=(.69,4.52,8.72,12.96,17.24,21.72,26.10,30.36,34.63,38.17)
            edges=[(s,min(s+(3.05 if i%2 else 3.19),face.length-.46)) for i,s in enumerate(starts)]
        else:
            edges=[(1.44,4.61),(6.03,9.78)]
            if side=="east":
                edges=[(1.51,4.89),(6.13,9.36)]
        for n in (1,2,3):
            ports.extend(upper_slot(n,a,c) for a,c in edges)
        z0=FLOORS[1]-.04
        shell=face.wall(z0,EAVE,.481,ports,masonry=True)
        relief=MeshBuffer()
        for p in ports:
            window(face,relief,p,3 if p.right-p.left>1.94 else 2,.297)
            brick_arch(face,relief,p,.126)
        face.band(relief,.018,face.length-.017,z0-.053,z0+.069,-.089,.031,"stone_light")
        for z,v in ((EAVE-.26,-.069),(EAVE-.16,-.086)):
            face.band(relief,.026,face.length-.026,z,z+.065,v,-.012,"brick")
        if side=="south":
            # Individually recessed window fields separated by broad, shallow bands of raised brick.
            for (a,c),(aa,cc) in zip(edges,edges[1:]):
                x0=c+.11
                x1=aa-.11
                face.band(relief,x0,x1,FLOORS[1]+.11,EAVE-.19,-.185,-.014,"brick")
                for j in range(135):
                    dz=FLOORS[1]+.15+j*.073
                    if dz>=EAVE-.25:
                        break
                    face.band(relief,x0+.018,x1-.02,dz,dz+.006,-.194,-.185,"joint")
        else:
            for z in (FLOORS[2]-.181,FLOORS[3]-.193):
                face.band(relief,.06,face.length-.075,z,z+.083,-.122,-.033,"stone_dark")
        emit(b,side+"-structural-masonry-with-openings",shell,"wall","LW-YALE",walk="obstacle",state="photo_estimated" if side=="south" else "inferred")
        emit(b,side+"-wood-sashes-and-pressed-brick-crowns",relief,"window","LW-FRONT",walk="obstacle")


def open_north(b):
    face=Face((E,N),(W,N))
    base=MeshBuffer()
    for j,v in enumerate(BAY_BOUND):
        if j==0 or j==len(BAY_BOUND)-1:
            width=.71
        elif j in (4,5):
            width=.69
        else:
            width=.496
        for n in (1,2,3):
            top=FLOORS.get(n+1,EAVE)
            bot=FLOORS[n]
            x0,x1=max(W,v-width*.5),min(E,v+width*.5)
            depth=.47 if j in (4,5) else .39
            base.box(x0-.035,x1+.035,N-depth-.072,N+.087,bot,bot+.16,"stone")
            base.box(x0,x1,N-depth,N+.057,bot+.16,top-.324,"brick")
            for k,ext in enumerate((.037,.081,.115)):
                base.box(x0-ext,x1+ext,N-depth-ext,N+.032+ext,top-.326+k*.081,top-.246+k*.081,"brick")
            for i in range(max(2,int((top-bot-.63)/.069))):
                z=bot+.21+i*.069
                for a,c in ((x0+.008,x1-.008),):
                    base.box(a,c,N+.052,N+.060,z,z+.008,"joint")
    emit(b,"north-gallery-piers-bases-and-stepped-eaves",base,"column","LW-FRONT",walk="obstacle")
    for n in (1,2,3):
        rail=MeshBuffer()
        z=FLOORS[n]
        for j,(a,c) in enumerate(zip(BAY_BOUND,BAY_BOUND[1:])):
            if j==4 and n==1:
                continue
            a+=.36
            c-=.36
            rail.box(a,c,N-.395,N+.019,z-.006,z+.327,"brick")
            rail.box(a,c,N-.242,N-.006,z+.327,z+.650,"brick")
            rail.box(a-.018,c+.019,N-.438,N+.087,z+.647,z+.743,"stone_light")
            for k in range(4):
                h=z+.072+k*.073
                rail.box(a+.009,c-.012,N+.015,N+.022,h,h+.005,"joint")
            for k in range(4):
                h=z+.353+k*.073
                rail.box(a+.009,c-.012,N-.011,N-.003,h,h+.005,"joint")
        rail.box(W-.015,E+.014,N-.55,N+.21,z-.195,z-.115,"stone")
        rail.box(W-.004,E+.005,N-.49,N+.175,z-.118,z-.057,"brick")
        emit(b,label(n)+"-north-independent-brick-parapets",rail,"railing","LW-FRONT",label(n),"obstacle")
    q=MeshBuffer()
    x=PORT
    z=FLOORS[1]
    for a,c in ((x-1.155,x-.898),(x+.898,x+1.155)):
        q.box(a,c,N-.43,N+.121,z+.002,z+2.58,"stone_light")
        q.box(a-.038,c+.039,N-.476,N+.155,z+.003,z+.212,"stone")
    q.box(x-1.155,x+1.155,N-.432,N+.122,z+2.575,z+2.85,"stone_light")
    q.box(x-1.21,x+1.21,N-.28,N+.129,z+2.85,z+2.99,"brick")
    for side in (-1,1):
        a=x+side*.85
        q.box(a-.039,a+.039,N-.93,N-.24,z+.15,z+1.452,"frame")
        for j in range(6):
            y=N-.891+j*.109
            q.box(a-.026,a+.025,y-.016,y+.017,z+.15,z+1.126+(j%3)*.055,"panelling")
    q.box(x-1.015,x+1.015,N-.289,N-.235,z+2.55,z+2.611,"stone")
    emit(b,"north-step-portal-surround-and-open-timber-gates",q,"door","LW-FRONT","L1","obstacle")


def roof_face(q,a,c,d,e):
    q.add((a,c,d,e),[(0,1,2,3)],"roof")
    q.add([(x,y,z-.145) for x,y,z in (a,c,d,e)],[(3,2,1,0)],"tile")
    for (x,y,z),(tx,ty,tz) in zip((a,c,d,e),(c,d,e,a)):
        q.add(((x,y,z),(tx,ty,tz),(tx,ty,tz-.145),(x,y,z-.145)),[(0,1,2,3)],"roof")


def roof(b):
    q,tile,edges=MeshBuffer(),MeshBuffer(),MeshBuffer()
    south,north=-.565,N+.586
    left,right=-.16,E+.563
    l,r=3.35,37.98
    mid=(south+north)*.5
    peak=(l,mid,RIDGE),(r,mid,RIDGE)
    for v in (south,north):
        roof_face(q,(left,v,EAVE),(right,v,EAVE),peak[1],peak[0])
        for row in range(ceil((right-left)/.292)+1):
            a=min(left+row*.292,right)
            at=min(max(a,l),r)
            d=(a-at)
            p=[]
            for j in range(10):
                t=j/9
                p.append((a+(at-a)*t,v+(mid-v)*t,EAVE+t*(RIDGE-EAVE)+.045))
            tile.tube(p,.074,"tile" if row%7 else "ridge",8,False,True)
        edges.tube([(left,v,EAVE-.097),(right,v,EAVE-.097)],.099,"stone_dark",8)
        for j in range(57):
            x=left+.371+j*(right-left-.44)/58
            edges.box(x-.042,x+.042,v-.16,v+.16,EAVE-.247,EAVE-.133,"lining")
    for v in (left,right):
        below=peak[0] if v==left else peak[1]
        roof_face(q,(v,south,EAVE),(v,north,EAVE),below,below)
        for j in range(42):
            t=j/41
            y=south+(north-south)*t
            tile.tube([(v,y,EAVE+.039),((v+below[0])*.5,(y+mid)*.5,(EAVE+RIDGE)*.5+.041),
                       (below[0],mid,RIDGE+.043)],.071,"tile",8,False,True)
        for end in (south,north):
            edges.tube([(v,end,EAVE),(below[0],mid,RIDGE+.13)],.13,"ridge",11)
    edges.tube([(l,mid,RIDGE+.103),(r,mid,RIDGE+.103)],.140,"ridge",18)
    for x in (7.91,32.73):
        q.box(x-.433,x+.432,mid-.365,mid+.365,RIDGE-.601,RIDGE+.562,"brick")
        q.box(x-.594,x+.592,mid-.458,mid+.461,RIDGE+.554,RIDGE+.687,"stone_light")
        for u in (-.456,-.19,.048,.279):
            q.box(x+u,x+u+.132,mid-.418,mid-.365,RIDGE+.71,RIDGE+1.092,"frame")
            q.box(x+u,x+u+.132,mid+.365,mid+.418,RIDGE+.711,RIDGE+1.093,"frame")
        for zz in (.77,.848,.931,1.002,1.081):
            q.box(x-.498,x+.495,mid-.439,mid+.439,RIDGE+zz,RIDGE+zz+.034,"metal")
        roof_face(q,(x-.678,mid-.605,RIDGE+1.152),(x+.681,mid-.605,RIDGE+1.152),
                  (x+.459,mid,RIDGE+1.404),(x-.451,mid,RIDGE+1.404))
        roof_face(q,(x-.678,mid+.605,RIDGE+1.152),(x+.681,mid+.605,RIDGE+1.152),
                  (x+.459,mid,RIDGE+1.404),(x-.451,mid,RIDGE+1.404))
    for x,y in ((2.12,mid-1.02),(37.98,mid+.95)):
        q.box(x-.242,x+.259,y-.213,y+.239,RIDGE-.97,RIDGE+.75,"brick")
        q.box(x-.287,x+.308,y-.270,y+.296,RIDGE+.75,RIDGE+.898,"brick")
        for i in range(18):
            z=RIDGE-.69+i*.083
            q.box(x-.243,x+.260,y-.216,y-.207,z,z+.008,"joint")
    emit(b,"long-hipped-roof-vent-stacks-and-metal-hats",q,"roof","LW-BID",state="photo_estimated")
    emit(b,"actual-imbricated-tile-courses",tile,"roof_tile","LW-TILE",state="photo_estimated")
    emit(b,"ridge-and-corner-tiles-eaves-and-exposed-rafter-ends",edges,"roof_detail","LW-TILE")


def generate(b):
    enclosure(b)
    open_north(b)
    roof(b)

