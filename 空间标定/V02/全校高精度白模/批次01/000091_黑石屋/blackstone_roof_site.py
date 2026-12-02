"""Feature roofs, separate appendages and shallow site work."""

import math

from blackstone_exterior import B1, E1, E3, F1, NORTH_X, NORTH_Z, OCT_CENTER, OCT_HIP, octagon
from blackstone_geometry import MeshBuffer


def mix(a,b,t):
    return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)


def side(point,a,b):
    return (b[0]-a[0])*(point[1]-a[1])-(b[1]-a[1])*(point[0]-a[0])


def clip(poly,a,b,positive):
    ans=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        x=side(p,a,b)*positive
        y=side(q,a,b)*positive
        if x>=-1e-8:
            ans.append(p)
        if (x>1e-8 and y<-1e-8) or (x<-1e-8 and y>1e-8):
            ans.append(mix(p,q,x/(x-y)))
    return ans


def carve(poly, polygon):
    """Subtract a convex CCW cutout and keep the remaining convex fragments."""
    if not polygon:
        return [poly]
    remainder=poly
    emitted=[]
    for a,b in zip(polygon,polygon[1:]+polygon[:1]):
        if len(remainder)<3:
            break
        stopped=clip(remainder,a,b,-1)
        if len(stopped)>=3:
            emitted.append(stopped)
        remainder=clip(remainder,a,b,1)
    return emitted


def footprint_clear(xy,cut,margin=.0):
    if not cut:
        return True
    return not all(side(xy,a,b)>margin for a,b in zip(cut,cut[1:]+cut[:1]))


def solid_sheet(b, points, thickness):
    if len(points)<3:
        return
    n=len(points)
    b.add([*points,*[(x,y,z-thickness) for x,y,z in points]],
          [tuple(range(n)), tuple(range(2*n-1,n-1,-1)),
           *((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))],"roof")


def hip_planes(box,ridge_range,direction):
    x0,x1,y0,y1=box
    l,h=ridge_range
    e=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    if direction=="x":
        a,b=(l,(y0+y1)*.5),(h,(y0+y1)*.5)
        r=[a,b,b,a]
    else:
        a,b=((x0+x1)*.5,l),((x0+x1)*.5,h)
        r=[a,a,b,b]
    return [(e[i],e[(i+1)%4],r[i],r[(i+1)%4]) for i in range(4)],(a,b)


def hip_builder(builder,key, title, box, lower,upper,ridge_range,direction,cut=None):
    skin,tiles,ending=MeshBuffer(),MeshBuffer(),MeshBuffer()
    fields,ridge=hip_planes(box,ridge_range,direction)
    for p,q,r,s in fields:
        axis=0 if abs(p[0]-q[0])<1e-8 else 1
        orth=1-axis
        width=math.dist(p,q)
        slope=r[axis]-p[axis]
        tspan=abs(slope)
        nrows=11

        def t_alt(t,u):
            return lower+(upper-lower)*(.78*t+.22*t*t)+.183*abs(2*u-1)**6*(1-t)**3

        def point(u,t):
            x,y=mix(mix(p,q,u),mix(r,s,u),t)
            return (x,y,t_alt(t,u))

        def from_xy(a):
            t=max(0.,min(1.,(a[axis]-p[axis])/slope))
            aa=mix(p,r,t)[orth]
            bb=mix(q,s,t)[orth]
            u=max(0.,min(1.,(a[orth]-aa)/(bb-aa))) if abs(bb-aa)>1e-6 else .5
            return (*a,t_alt(t,u))

        for k in range(nrows):
            tt=k/nrows
            j=(k+1)/nrows
            for it in range(8):
                lo,hi=it/8,(it+1)/8
                track=[point(lo,tt)[:2],point(hi,tt)[:2],point(hi,j)[:2],point(lo,j)[:2]]
                compact=[]
                for a in track:
                    if not any(math.dist(a,b)<1e-8 for b in compact):
                        compact.append(a)
                for fragment in carve(compact,cut):
                    solid_sheet(skin,[from_xy(a) for a in fragment],.132)
        tile_count=max(3,round(width/.223))
        tile_steps=max(5,round(tspan/.37))
        for i in range(tile_count+1):
            u=i/tile_count
            seq=[]
            for k in range(tile_steps+1):
                t=.001+.97*k/tile_steps
                xyz=point(u,t)
                seq.append(xyz)
            for a,b in zip(seq,seq[1:]):
                xy=((a[0]+b[0])/2,(a[1]+b[1])/2)
                if not (footprint_clear(xy,cut) and footprint_clear(a[:2],cut) and footprint_clear(b[:2],cut)):
                    continue
                # Overlapped tube halves bring out the recurrent joints even
                # in the compressed elevation previews.
                qq=((a[0]*.56+b[0]*.44),(a[1]*.56+b[1]*.44),(a[2]*.56+b[2]*.44)+.018)
                scale=max(.034,.071*(1-.20*abs((a[2]-lower)/(upper-lower))))
                tiles.tube([(a[0],a[1],a[2]+.023),qq,(b[0],b[1],b[2]+.021)],
                           [scale*1.08,scale,scale*.972],"tile",8,caps=False)
            aa=seq[0]
            bb=point(u,.022)
            cc=point(u,.00)
            if footprint_clear(aa[:2],cut):
                ending.tube([(cc[0],cc[1],cc[2]+.023),(bb[0],bb[1],bb[2]+.024)],
                            [.092,.068],"ridge",16)
                pp=point(u,.150)
                ending.tube([(aa[0],aa[1],aa[2]-.167),(pp[0],pp[1],pp[2]-.154)],.025,"post",8)
        line=[point(i/22,0) for i in range(23)]
        for zoff,radius in ((-.095,.044),(-.177,.034)):
            ending.tube([(x,y,z+zoff) for x,y,z in line],radius,"post",9)
        for u in (0,1):
            track=[point(u,k/22) for k in range(23)]
            after=[(x,y,z+.042) for x,y,z in track if footprint_clear((x,y),cut)]
            if len(after)>1:
                ending.tube(after,.086,"ridge",12)
    a,b=ridge
    ridge_path=[(*mix(a,b,i/14),upper+.032+.092*abs(2*i/14-1)**4) for i in range(15)]
    for k,(r,s) in enumerate(zip(ridge_path,ridge_path[1:])):
        if footprint_clear(r[:2],cut) and footprint_clear(s[:2],cut):
            ending.tube([r,s],[.101,.089],"ridge",14)
    for sign,endpoint in ((-1,a),(1,b)):
        line=[]
        for i in range(11):
            t=i/10
            offset=sign*(.08+.34*t)
            line.append((endpoint[0]+(offset if direction=="x" else 0),
                         endpoint[1]+(offset if direction=="y" else 0),upper+.116+.206*t*t))
        ending.tube(line,[.073-.043*i/10 for i in range(11)],"ridge",11)
    refs=("BS-WGB-ROOF","BS-RED26-S","BS-WGB-N")
    builder.emit(key+"-skin",title+"坡面实体与滴檐",skin,"roof",refs,"photo_estimated",group="Roof")
    builder.emit(key+"-tiles",title+"筒瓦",tiles,"roof_tile",refs,"photo_estimated",group="Roof")
    builder.emit(key+"-ridges",title+"脊、瓦当和檐椽",ending,"roof_detail",refs,"photo_estimated",group="Roof")


def oct_roof(builder):
    main, tiles, bands=MeshBuffer(),MeshBuffer(),MeshBuffer()
    cx,cy=OCT_CENTER
    base=octagon(2.40)
    eave=OCT_HIP

    def position(p,q,u,t):
        x,y=mix(p,q,u)
        scale=1-.995*t
        return (cx+(x-cx)*scale,cy+(y-cy)*scale,
                eave+1.174*(.53*t+.47*t*t)+.094*abs(u*2-1)**5*(1-t)**4)

    for p,q in zip(base,base[1:]+base[:1]):
        for a in range(9):
            t0=a/9
            t1=(a+1)/9
            for i in range(6):
                u0=i/6
                u1=(i+1)/6
                solid_sheet(main,[position(p,q,u0,t0),position(p,q,u1,t0),
                                  position(p,q,u1,t1),position(p,q,u0,t1)],.137)
        for i in range(11):
            u=i/10
            knots=[position(p,q,u,j/8*.918) for j in range(9)]
            knots=[(x,y,z+.028) for x,y,z in knots]
            tiles.tube(knots,[.075-.030*j/8 for j in range(9)],"tile",8,caps=False)
            bands.tube([knots[0],knots[1]],[.090,.061],"ridge",14)
            bands.tube([(x,y,z-.160) for x,y,z in knots[:2]],.027,"post",8)
        cur=[position(p,q,0,t/21) for t in range(22)]
        bands.tube([(x,y,z+.057) for x,y,z in cur],.076,"ridge",12)
        bands.tube([(x,y,z-.112) for x,y,z in [position(p,q,j/12,0) for j in range(13)]],.048,"post",10)
    bands.lathe(cx,cy,[(eave+1.133,.284),(eave+1.291,.248),(eave+1.324,.213)],"ridge",32)
    z=eave+1.32
    for i,radius in enumerate((.218,.182,.149,.113,.094,.058)):
        height=.162-i*.017
        bands.lathe(cx,cy,[(z,.58*radius),(z+height*.24,.93*radius),
                           (z+height*.50,radius),(z+height*.78,.92*radius),
                           (z+height,.58*radius)],"ridge",24)
        z+=height*.84
    bands.lathe(cx,cy,[(z,.072),(z+.052,.048),(z+.131,.017),(z+.160,.005)],"ridge",20)
    refs=("BS-WGB-ROOF","BS-RED26-S")
    for ident,label,buf,role in (("skin","多边小塔攒尖实体屋面",main,"roof"),
                                ("tiles","多边小塔曲坡瓦",tiles,"roof_tile"),
                                ("finial","叠节宝顶与曲脊",bands,"roof_detail")):
        builder.emit("BS-O-R-"+ident,label,buf,role,refs,"photo_estimated",group="Roof")


def chimney(builder,key,x,y,base,height):
    m=MeshBuffer()
    w=.58
    d=.426
    m.box(x-w,x+w,y-d,y+d,base,base+height-.288,"mortar")
    row=0
    while base+row*.078<base+height-.284:
        lo=base+row*.078
        for sign in (-1,1):
            yy=y+sign*d
            for j in range(4):
                xx=x-w+.265*j
                m.box(xx+.006,xx+.254,yy-.015,yy+.015,lo,lo+.067,"brick")
        row+=1
    for xr in (-w+.135,0,w-.126):
        for u in (-1,1):
            yy=y+d*u
            m.box(x+xr-.123,x+xr+.117,yy-.135,yy+.137,base+height-.309,base+height,"brick")
    m.box(x-w-.078,x+w+.078,y-d-.067,y+d+.067,base+height-.039,base+height+.057,"stone")
    m.box(x-w-.111,x+w+.111,y-d-.086,y+d+.086,base+height+.048,base+height+.108,"roof")
    builder.emit("BS-C-"+key,"空隙帽口砖烟囱 "+key,m,"chimney",("BS-WGB-ROOF","BS-RED26-S"),
                 "photo_estimated",group="Roof")


def roofs(builder):
    hip_builder(builder,"BS-R-W","西低翼",(-9.225,.19,-10.64,2.817),E1,29.125,
                (-7.67,.82),"y",octagon(1.91))
    hip_builder(builder,"BS-R-N","北低翼",(-1.56,9.18,2.13,10.582),E1,29.189,
                (-.78,7.42),"x")
    hip_builder(builder,"BS-R-Q","西北方塔",(-9.276,-.911,2.12,10.658),E3,31.485,
                (-7.18,-2.99),"x")
    oct_roof(builder)
    chimney(builder,"N",2.69,6.23,28.838,1.229)
    chimney(builder,"Q",-7.465,6.595,30.803,1.305)
    # Skirts at the branch junctions carry the two rain lines against the
    # square tower walls and the round-tower opening.
    sew=MeshBuffer()
    sew.box(-1.575,-1.49,2.82,10,27.54,27.722,"ridge")
    sew.box(-8.6,-.404,2.746,2.84,27.53,27.726,"ridge")
    builder.emit("BS-R-junction","低翼入方塔处独立压边",sew,"flashing",("BS-WGB-N","BS-WGB-ROOF"),
                 "inferred",group="Roof")


def site_height(site,x,y):
    mesh=site["mesh"]
    for indices in mesh["faces"]:
        a,b,c=[mesh["vertices"][i] for i in indices]
        den=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
        if abs(den)<1e-10:
            continue
        u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/den
        v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/den
        if u>=-1.0e-7 and v>=-1.0e-7 and u+v<=1.0000001:
            return a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
    raise ValueError(f"Outside site sample {x}, {y}")


def renderable_walkway(m,mesh, axis,rails, extent, foot_z, offset=.021):
    """Thin paved approach with individually graded top vertices."""
    a,b=extent
    x0,x1=rails
    path=[]
    for i in range(12):
        start=a+(b-a)*i/12
        end=a+(b-a)*(i+1)/12
        across=10
        for j in range(across):
            left=x0+(x1-x0)*j/across
            right=x0+(x1-x0)*(j+1)/across
            corners=[(start,left),(end,left),(end,right),(start,right)] if axis=="x" else [(left,start),(right,start),(right,end),(left,end)]
            zrow=[]
            for x,y in corners:
                deck=site_height(mesh,x,y)+offset
                station=x if axis=="x" else y
                endpath=b if axis=="x" else a
                t=max(0,1-abs(endpath-station)/max(.40,.2*abs(b-a)))
                zrow.append((x,y,deck*(1-t)+t*(foot_z+.005)))
            if (i%2+j)%7==0:
                tone="stone_light"
            else:
                tone="walk"
            m.add([*zrow,*[(x,y,z-.037) for x,y,z in zrow]],
                  [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],tone)


def site_and_entries(builder,site):
    terrain=MeshBuffer()
    terrain.add(site["mesh"]["vertices"],site["mesh"]["faces"],"site")
    builder.emit("BS-site","冻显示地势局部切片",terrain,"site",("V01/校园显示地形",),"documented",
                 walk="support",group="Site")
    zt=site["west_stair_foot_z"]
    zn=site["north_stair_foot_z"]
    wf=MeshBuffer()
    step_count=8
    west_start,west_end=-12.00,-9.31
    run=(west_end-west_start)/step_count
    rise=(F1-zt)/step_count
    w_path=[(west_start-.43,-1,site_height(site,west_start-.43,-1)+.021)]
    for j in range(step_count):
        a=west_start+j*run
        z=zt+(j+1)*rise
        wf.box(a,a+run,-2.296,.296,zt-.274,z-.071,"stone")
        wf.box(a-.014,a+run,-2.325,.325,z-.073,z,"stone_light")
        for y in (-1.62,-.24):
            wf.box(a,a+run,y-.003,y+.003,z-.004,z+.001,"stone_dark")
        w_path.append((a+.5*run,-1.,z))
    wf.box(west_end,-8.03,-2.31,.31,zt-.268,F1,"stone_light")
    w_path.append((-8.79,-1,F1))
    builder.emit("BS-W-entry-stairs","西主门八级深石踏步",wf,"stair",("BS-WEST-STEPS","BS-WGB-W"),
                 "photo_estimated",walk="support",group="Site")

    wp=MeshBuffer()
    renderable_walkway(wp,site,"x",(-2.52,.52),(-16.12,-12),zt)
    builder.emit("BS-W-path","西侧沿场地渐接的石铺道",wp,"site",("BS-COMMONS-W","V01/校园显示地形"),
                 "photo_estimated",walk="support",group="Site")
    guard=MeshBuffer()
    for y in (-2.60,.60):
        guard.box(-11.94,west_end-.094,y-.23,y+.23,zt-.27,zt+.407,"stone")
        guard.box(west_end-.125,-8.60,y-.23,y+.23,zt-.27,F1+.428,"brick")
        guard.box(west_end-.169,-8.57,y-.265,y+.265,F1+.405,F1+.507,"stone")
        for k in range(4):
            heel=F1-.39+k*.128
            guard.box(west_end-.11,-8.59,y-.24,y+.24,heel,heel+.025,"alt")
        guard.box(-11.957,-11.61,y-.246,y+.246,zt-.1,zt+.422,"stone_light")
    builder.emit("BS-W-entry-parapets","石质侧护墙与竖砖收顶",guard,"parapet",
                 ("BS-WEST-STEPS","BS-WGB-W"),"photo_estimated",walk="obstacle",group="Site")

    nf=MeshBuffer()
    ncount=4
    foot,upper=12.35,11.194
    step=(foot-upper)/ncount
    rise=(NORTH_Z-zn)/ncount
    n_path=[(NORTH_X,12.844,site_height(site,NORTH_X,12.844)+.021)]
    for j in range(ncount):
        a=foot-j*step
        z=zn+(j+1)*rise
        nf.box(NORTH_X-1.19,NORTH_X+1.19,a-step,a,zn-.252,z-.058,"stone")
        nf.box(NORTH_X-1.22,NORTH_X+1.22,a-step,a+.012,z-.060,z,"stone_light")
        n_path.append((NORTH_X,a-.5*step,z))
    nf.box(NORTH_X-1.20,NORTH_X+1.20,9.84,upper,zn-.26,NORTH_Z,"stone_light")
    n_path.append((NORTH_X,10.41,NORTH_Z))
    builder.emit("BS-N-entry-stairs","北门短阶和落台",nf,"stair",("BS-WGB-N","V01/校园显示地形"),
                 "photo_estimated",walk="support",group="Site")
    np=MeshBuffer()
    renderable_walkway(np,site,"y",(NORTH_X-1.35,NORTH_X+1.35),(12.35,16.69),zn)
    builder.emit("BS-N-path","北门随坡铺路",np,"site",("BS-ROADS21","V01/校园显示地形"),
                 "inferred",walk="support",group="Site")
    build_entrance_hood(builder)
    # Some locations are on the new paved surface, which carries 21 mm of
    # display finish height above the divided reference mesh.
    points=[]
    for rec in site["site_targets"]:
        x,y,z=rec["xyz"]
        if rec["id"]=="west_entry":
            x=-12.211
            fade=max(0.,1-abs(x+12)/(.2*(16.12-12)))
            z=(site_height(site,x,y)+.021)*(1-fade)+(zt+.005)*fade
        if rec["id"]=="north_entry":
            frac=max(0.,1-abs(12.35-y)/max(.4,.2*(16.69-12.35)))
            z=(z+.021)*(1-frac)+frac*(zn+.005)
        points.append({"id":rec["id"],"xyz":builder.xyz((x,y,z))})
    return w_path,n_path,points


def build_entrance_hood(builder):
    head, roof=MeshBuffer(),MeshBuffer()
    xy=(NORTH_X-1.092,NORTH_X+1.092)
    for x in xy:
        head.box(x-.257,x+.256,10.44,10.972,NORTH_Z, NORTH_Z+.241,"stone_dark")
        head.box(x-.209,x+.209,10.49,10.923,NORTH_Z+.21,NORTH_Z+2.146,"brick")
        for k in range(28):
            z=NORTH_Z+.228+k*.0685
            head.box(x-.210,x+.210,10.919,10.951,z,z+.004,"alt")
        head.box(x-.256,x+.258,10.444,10.984,NORTH_Z+2.123,NORTH_Z+2.209,"stone_light")
        head.box(x-.291,x+.291,10.392,11.027,NORTH_Z+2.194,NORTH_Z+2.283,"stone")
    def surf(x,t):
        xx=(x-NORTH_X)/1.552
        return (x,9.955+1.367*t,NORTH_Z+2.44+.23*(1-xx*xx)+.083*abs(xx)**5+.188*(1-t)**1.7)
    for x in xy:
        # A load-bearing cap closes the carved canopy onto each brick pier.
        span=(x-.241,x+.241)
        b=[surf(a,(y-9.955)/1.367)[2]-.144 for a in span for y in (10.49,10.925)]
        z1=min(b)+.012
        head.box(span[0],span[1],10.484,10.943,NORTH_Z+2.258,z1,"lining")
    for i in range(38):
        x0=NORTH_X-1.55+3.1*i/38
        x1=NORTH_X-1.55+3.1*(i+1)/38
        for j in range(7):
            t=j/7
            u=(j+1)/7
            solid_sheet(roof,[surf(x0,t),surf(x1,t),surf(x1,u),surf(x0,u)],.148)
    for k in range(17):
        x=NORTH_X-1.529+3.058*k/16
        knots=[surf(x,j/8) for j in range(9)]
        roof.tube([(a,b,c+.021) for a,b,c in knots],.059,"tile",10,caps=False)
        p,q=knots[-2:]
        roof.tube([(p[0],p[1],p[2]+.026),(q[0],q[1]+.025,q[2]+.026)],[.058,.075],"ridge",14)
    for t in (0,1):
        points=[surf(NORTH_X-1.55+3.10*i/32,t) for i in range(33)]
        head.tube([(x,y,z-.135) for x,y,z in points],.057,"lining",11)
    builder.emit("BS-N-piers","北门砖墩石肩及曲形雨罩侧额",head,"column",("BS-WGB-N",),
                 "photo_estimated",group="Exterior")
    builder.emit("BS-N-hood","北门曲形瓦雨罩",roof,"roof",("BS-WGB-N",),
                 "photo_estimated",group="Roof")
