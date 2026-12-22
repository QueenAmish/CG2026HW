"""Distinct 628 façades and their connections to the podium and roof."""
import math

from mesh_parts import Batch, distance, angle_point

FRONT_AXES = (17.35,24.30,32.30,39.90,47.60,55.55,57.3,60.8,65.3)
BACK_AXES = (65.3,55.55,47.60,39.90,32.30,24.30,16.30,8.20,0.20)
ARC_END = 22
EAST_FRONT_RETURN=(56.60,11.62)
EAST_REAR_LIMIT=60.55


def subdivisions(a,b,pitch):
    n=max(1,math.ceil((b-a)/pitch))
    return [a+(b-a)*i/n for i in range(n+1)]


def shape_for(project,level):
    outline=project.office_outline
    if level in ("L15","RF"):
        u,v=EAST_FRONT_RETURN
        return [*outline[:-2],(u,outline[-2][1]),(u,v),(EAST_REAR_LIMIT,v),
                (EAST_REAR_LIMIT,outline[-1][1])]
    if level in ("L2","L3"):
        return [(x-.10,y-.88 if y<.15 else y-.60 if y<11.61 else y) for x,y in outline]
    return project.podium_outline if level in ("B1","L1") else outline


def window(frame,glass,origin,tan,a,b,z0,z1,mullions,transom,depth=.20):
    for j in (a,b-.052):
        frame.along(origin,tan,j,j+.052,depth-.08,depth+.046,z0,z1,"iron")
    frame.along(origin,tan,a,b,depth-.09,depth+.055,z0,z0+.061,"trim")
    frame.along(origin,tan,a,b,depth-.063,depth+.042,z1-.052,z1,"trim")
    step=(b-a)/(mullions+1)
    for k in range(1,mullions+1):
        x=a+step*k
        frame.along(origin,tan,x-.022,x+.022,depth-.063,depth+.047,z0+.055,z1-.05,"iron")
    if transom:
        tz=z1-.365
        frame.along(origin,tan,a+.052,b-.052,depth-.057,depth+.048,tz,tz+.045,"iron")
        z_spans=((z0+.061,tz),(tz+.045,z1-.052))
    else:
        z_spans=((z0+.061,z1-.052),)
    for j in range(mullions+1):
        u1=a+step*j+(.052 if j==0 else .022)
        u2=a+step*(j+1)-(.052 if j==mullions else .022)
        for bottom,top in z_spans:
            if top-bottom>.07 and u2-u1>.035:
                glass.along(origin,tan,u1,u2,depth+.008,depth+.034,bottom,top,"glass")


def portal(frame,doors,origin,tan,a,b,z,height):
    for j in (a,b-.08):
        frame.along(origin,tan,j,j+.08,.035,.215,z,z+height,"iron")
    frame.along(origin,tan,a,b,.04,.23,z+height-.10,z+height,"iron")
    for s in (a+.1,b-.1):
        x=origin[0]+s*tan[0]-tan[1]*.365
        y=origin[1]+s*tan[1]+tan[0]*.365
        theta=math.atan2(tan[0],-tan[1])
        upper=z+min(2.12,height-.14)
        doors.center(x,y,z+.042,.73,.06,upper-z-.042,"glass",theta)
        for h in (z+.037,upper):
            doors.center(x,y,h,.73,.095,.056,"iron",theta)
        doors.center(x,y,z+1.015,.46,.109,.039,"iron",theta)


def condenser(equipment,origin,tan,x,z):
    a,b=x-.46,x+.46
    put=lambda x1,x2,y1,y2,z1,z2,mat: equipment.along(origin,tan,x1,x2,y1,y2,z1,z2,mat)
    put(a,b,-.44,-.087,z,z+.56,"mechanical")
    put(a+.04,b-.04,-.455,-.441,z+.045,z+.494,"iron")
    for k in range(6):
        h=z+.086+k*.061
        put(a+.08,b-.075,-.467,-.448,h,h+.022,"mechanical")
    for p in (a+.085,b-.165):
        put(p,p+.083,-.565,.008,z-.108,z-.053,"iron")
        put(p,p+.064,-.18,.006,z-.167,z+.005,"iron")
    put(b-.04,b+.25,-.112,-.064,z+.08,z+.133,"trim")


def bands(assemblies,origin,tan,length,z,top,sill,head,spans,style,index,panel):
    wall,frame,glass,trim,fixtures,doors=assemblies
    depth=.4 if index<=1 else .30
    pos=0
    for a,b,kind in spans:
        if a>pos+.0001:
            wall.along(origin,tan,pos,a,0,depth,z,top,panel)
        if b-a<=.025:
            continue
        h=z+head
        wall.along(origin,tan,a,b,0,depth,h,top,panel)
        if kind=="door":
            portal(frame,doors,origin,tan,a,b,z,head)
        elif kind=="garage":
            frame.along(origin,tan,a,b,-.085,.31,h-.24,h+.12,"iron")
            for j in (a,b-.085):
                frame.along(origin,tan,j,j+.085,-.05,.25,z-.28,h,"iron")
            for j in range(5):
                f=h-.13-j*.057
                frame.along(origin,tan,a+.09,b-.09,.19,.232,f,f+.051,"trim")
        elif kind=="metro":
            for j in (a,b-.18):
                frame.along(origin,tan,j,j+.18,-.02,.35,z,h,"tile")
            frame.along(origin,tan,a,b,-.081,.31,h-.18,h,"iron")
            trim.along(origin,tan,a-.11,b+.11,-.38,-.02,h+.17,h+.54,"trim")
        else:
            bottom=z+sill
            wall.along(origin,tan,a,b,0,depth,z,bottom,panel)
            trim.along(origin,tan,a,b,-.083,.266,bottom-.076,bottom,"trim")
            trim.along(origin,tan,a,b,0,.283,h,h+.045,"trim")
            m=0 if style=="round" else max(0,round((b-a)/(.86 if b-a>3.2 else .98))-1)
            window(frame,glass,origin,tan,a,b,bottom,h,m,style in ("round","south-line","shop"),
                   depth=.267 if style=="east-end" else .182)
        pos=b
    if pos<length-.0001:
        wall.along(origin,tan,pos,length,0,depth,z,top,panel)

    if index:
        edge=-.30 if style=="round" else -.25 if style=="south-line" else -.134
        height=.28 if style=="round" else .21
        if index!=1 and style!="round":
            trim.along(origin,tan,0,length,edge,0,z+.015,z+height,"trim")
            trim.along(origin,tan,0,length,edge+.037,.0,z+height,z+height+.043,"tile")
            trim.along(origin,tan,0,length,edge+.036,0,z+.062,z+.092,"iron")
        if index>=2 and style in ("north-line","east-flat","west-flat") and length>.7:
            trim.along(origin,tan,.022,.117,-.056,0,z+.245,top-.081,"tile")
        if index<=3 and style!="round" and length>.72:
            for off in subdivisions(.13,length-.13,1.36)[1:-1]:
                if not any(a-.05<=off<=b+.05 for a,b,_ in spans):
                    trim.along(origin,tan,off-.013,off+.013,-.025,-.004,z+.39,top-.06,"tile")
    if style in ("south-line","east-end") and index>=4 and length>2.8:
        for j,dist in enumerate((1.22,) if length<3.5 else (1.27,length-1.18)):
            if (int(origin[0]*2)+index+j*3)%7 not in (0,4,6):
                condenser(fixtures,origin,tan,dist,z+(.37 if index%4 else .305))


def break_points(style,length):
    if style=="north-line":
        if length<63.0:
            return [0,*[EAST_REAR_LIMIT-v for v in BACK_AXES[1:]]]
        return [length*(65.30-v)/(65.30-.20) for v in BACK_AXES]
    if style=="south-line":
        if length<43.0:
            return [0,*[v-17.35 for v in FRONT_AXES[1:6]],length]
        return [length*(v-17.35)/(65.30-17.35) for v in FRONT_AXES]
    if style=="east-flat":
        return subdivisions(0,length,4.65)
    if style=="west-flat":
        return [0,length*.24,length*.57,length]
    if style=="north-low":
        return subdivisions(0,length,5.2)
    if style=="south-low":
        return [0,4.0,7.42,13.95,22.8,30.65,38.35,45.7,53.75,length]
    return [0,length]


def apertures(style,index,side,j,k,p,tangent,length,height):
    l=length
    front=.95
    head=min(height-.31,2.38)
    spans=[]
    if index==0:
        return front,head,spans,style
    if index==1:
        front,head=1.09,3.43
        if j==6:
            spans=[(p[1]-14.96,p[1]-11.13,"door"),(p[1]-8.08,p[1]-3.74,"garage")]
            head=3.02
        elif j==3:
            spans=[((11.31-p[1])/tangent[1],(14.77-p[1])/tangent[1],"door")]
            head=3.08
        elif style=="south-low":
            style="shop"
            if k==2:
                spans=[(.19,l-.22,"metro")]
                head=2.93
            elif k in (0,1,7,8):
                spans=[(.34,l-.45,"glass")]
            else:
                front=.47
                spans=[(.35,l-.35,"glass")]
        elif style=="north-low" and k in (1,3,4,6,7,9):
            spans=[(.45,l-.58,"glass")]
        elif style=="short-low" and l>2:
            spans=[(.43,l-.35,"glass")]
    elif style=="round":
        front=.91 if index>=4 else .83
        head=min(height-.40,2.66 if index>=4 else 2.98)
        spans=[(.024,l-.024,"glass")]
    elif style=="fold" and l>2.2:
        front,head=1.16,min(height-.38,2.47)
        spans=[(.33,l-.30,"glass")]
    elif style=="south-line":
        if k>=5:
            style="east-end"
            front,head=.94,min(height-.41,2.43)
            if k>5 or index<13:
                spans=[(.57,l-.49,"glass")]
        else:
            front=.78 if index==15 else .86
            head=min(height-.39,2.56 if index>=4 else 3.00)
            spans=[(.15,l-.15,"glass")]
    elif style=="north-line" and index==4 and k==4:
        center=p[0]-25.20
        front,head=1.05,2.32
        spans=[(.34,center-.69,"glass"),(center-.51,center+.51,"door")]
    elif style=="north-line":
        head=min(height-.48,2.44 if index>=4 else 2.93)
        if k in (1,2,7):
            n=2 if k!=2 else 1
            front=1.37
            spans=[(.48+s*l/n,min(l-.38,2.15+s*l/n),"glass") for s in range(n)]
        else:
            front=1.01
            spans=[(.33,l*.50-.13,"glass"),(l*.50+.14,l-.40,"glass")]
    elif style=="west-flat" and k in (0,2):
        front=1.07 if k==0 else 1.45
        head=min(height-.43,2.54)
        left=.20 if k==0 else .76
        spans=[(left,min(l-.24,left+2.16),"glass")]
    elif style=="east-return" and l>3.7:
        front=1.28
        head=min(height-.46,2.43)
        spans=[(1.42,l-1.34,"glass")]
    elif style=="east-flat" and k in (0,1,3,4):
        front=1.07 if k<2 else 1.36
        head=min(height-.41,2.52)
        spans=[(.54,l-.54,"glass")]
    return front,head,spans,style


def wall_outline(project,level,z,top,dest):
    outline=shape_for(project,level)
    idx=int(level[1:]) if level.startswith("L") else 0
    groups={}
    for j,(p,q) in enumerate(zip(outline,outline[1:]+outline[:1])):
        length=distance(p,q)
        tangent=((q[0]-p[0])/length,(q[1]-p[1])/length)
        if idx<=1:
            side,style=(("south","short-low"),("south","south-low"),("south","short-low"),
                        ("east","east-low"),("north","short-low"),("north","north-low"),
                        ("west","west-low"))[j]
        elif j==0:
            side,style="west","west-flat"
        elif j<=ARC_END:
            side,style="south","round"
        else:
            sides=[("south","fold"),("south","south-line")]
            if level=="L15":
                sides.extend((("east","east-return"),("south","setback-return")))
            sides.extend((("east","east-flat"),("north","north-line")))
            side,style=sides[j-ARC_END-1]
        if side not in groups:
            source={"south":("A-PHASE1","A-CURRENT","A-METRO"),
                    "west":("A-PHASE1","A-REPAIR","A-2024-LEASE"),
                    "east":("A-CURRENT","A-REPAIR","A-2024-LEASE"),
                    "north":("A-2024-LEASE","A-ESRI","A-GOOGLE")}[side]+("A-LAYOUT-INFER",)
            state="photo_estimated" if side=="south" and idx else "inferred"
            groups[side]=tuple(Batch(f"{level}-{side}-{name}",role,dest,source,state,walk=walk)
                for name,role,walk in (("wall","wall","obstacle"),("frames","window","obstacle"),
                                       ("glazing","window",None),("bands","trim",None),
                                       ("condensers","equipment",None),("open-leaves","door","obstacle")))
        group=groups[side]
        edges=break_points(style,length)
        for k,(a,b) in enumerate(zip(edges,edges[1:])):
            l=b-a
            if l<=.055:
                continue
            st=(p[0]+a*tangent[0],p[1]+a*tangent[1])
            sill,head,spans,kind=apertures(style,idx,side,j,k,st,tangent,l,top-z)
            if kind=="round" and (idx,j) in ((7,8),(8,15),(9,14),(10,6),(11,13),(13,13),(14,8)):
                condenser(group[4],st,tangent,l*.51,z+.35)
            material="concrete" if idx==0 else "pavilion" if idx<4 else "porcelain"
            bands(group,st,tangent,l,z,top,sill,head,spans,kind,idx,material)
    if idx>=2:
        curving=groups["south"][3]
        arc=outline[1:ARC_END+2]
        def offset_curve(d):
            edge=[]
            for j,p in enumerate(arc):
                bef=arc[max(j-1,0)]
                aft=arc[min(j+1,len(arc)-1)]
                h=distance(bef,aft)
                edge.append((p[0]+d*(aft[1]-bef[1])/h,p[1]-d*(aft[0]-bef[0])/h))
            return edge
        for width,low,high,m in ((.31,.015,.24,"trim"),(.283,.24,.285,"tile"),
                                 (.25,.285,.30,"porcelain")):
            curving.prism(offset_curve(width)+offset_curve(-.017)[::-1],z+low,z+high,m)
    for group in groups.values():
        for batch in group:
            batch.finish()


def aprons(project):
    dest=project.exterior
    z=project.z0
    canopy=Batch("L1-three-entry-soffits","roof",dest,("A-REPAIR","A-METRO","A-CURRENT"),"photo_estimated")
    for x0,x1,y0,y1,bottom,top in (
        (-2.90,.49,9.2,16.46,3.08,3.40),(65.44,67.12,10.26,16.03,3.32,3.63),
        (6.12,19.45,-2.85,-.94,3.12,3.49)):
        canopy.box((x0,y0,z+bottom),(x1,y1,z+top),"pavilion")
        canopy.box((x0-.028,y0-.053,z+bottom+.023),(x1+.028,y0+.096,z+bottom+.15),"trim")
        canopy.box((x0-.018,y0-.081,z+bottom-.047),(x1+.020,y0+.041,z+bottom+.007),"iron")
        for x in subdivisions(x0+.09,x1-.09,1.10):
            canopy.box((x,y0+.07,z+bottom-.019),(x+.022,y1-.053,z+bottom+.003),"iron")
            canopy.center(x+.14,(y0+y1)/2,z+bottom-.032,.152,.151,.046,"trim")
    canopy.finish()
    support=Batch("L1-wall-feet-and-canopy-piers","wall",dest,("A-PHASE1","A-METRO","A-REPAIR"),"photo_estimated",walk="obstacle")
    for x,y,top,d in ((-1.83,9.63,3.08,.49),(-1.83,15.96,3.08,.49),(66.73,10.72,3.33,.39),
                      (66.73,15.70,3.33,.39),(6.57,-1.10,3.32,.66),(18.95,-1.10,3.32,.60)):
        bot=project.site_grade(x,y)
        support.center(x,y,bot,d+.16,d+.16,.19,"tile")
        support.center(x,y,bot+.19,d,d,z+top-bot-.33,"pavilion")
        support.center(x,y,z+top-.14,d+.07,d+.07,.14,"trim")
    support.finish()


def crowns(project):
    z=project.z0
    dest=project.roof
    deck=z+52.8
    parapet=Batch("RF-terrace-boundary-caps","roof",dest,("A-ESRI","A-GOOGLE","A-CURRENT"),"photo_estimated",walk="obstacle")
    outline=shape_for(project,"RF")
    for a,b in zip(outline,outline[1:]+outline[:1]):
        length=distance(a,b)
        t=((b[0]-a[0])/length,(b[1]-a[1])/length)
        parapet.along(a,t,0,length,-.04,.28,deck,deck+.96,"concrete")
        parapet.along(a,t,0,length,-.087,.35,deck+.96,deck+1.043,"trim")
        parapet.along(a,t,0,length,-.05,.045,deck+.91,deck+.943,"iron")
    parapet.finish()
    canopy=Batch("RF-long-cast-canopy-soffit","roof",dest,("A-CURRENT","A-PHASE1","A-GOOGLE"),"photo_estimated")
    terminal=EAST_FRONT_RETURN[0]+.14
    canopy.box((12.45,.41,z+55.56),(terminal,12.74,z+56.20),"porcelain")
    canopy.box((12.38,.26,z+55.48),(terminal,.53,z+56.24),"pavilion")
    canopy.box((12.38,.18,z+55.49),(terminal,.313,z+55.62),"trim")
    canopy.box((12.37,.20,z+56.20),(terminal+.025,.40,z+56.35),"iron")
    canopy.box((12.48,.54,z+55.455),(terminal-.025,5.49,z+55.56),"soffit")
    for x in (14.11,21.4,29.18,37.04,44.92,52.83,55.91):
        canopy.center(x,2.69,deck,.52,.61,z+55.455-deck,"concrete")
        canopy.center(x,2.69,z+55.36,.72,.77,.095,"trim")
        canopy.center(x,2.69,deck,.66,.72,.11,"trim")
    for k in range(14):
        x=13.1+k*3.17
        canopy.box((x,.57,z+55.443),(x+.028,5.42,z+55.455),"iron")
    canopy.finish()
    recess=Batch("RF-main-roof-recess-back-and-fascia","wall",dest,
                 ("A-CURRENT","A-PHASE1"),"photo_estimated",walk="obstacle")
    recess.box((12.54,5.49,deck),(terminal-.041,5.73,z+55.58),"soffit")
    recess.box((12.54,5.42,deck),(terminal-.048,5.50,z+52.934),"pavilion")
    recess.box((terminal-.231,.94,deck),(terminal-.050,5.49,z+55.455),"pavilion")
    recess.finish()
    higher=Batch("RF-back-step-and-vent-ledges","roof",dest,("A-GOOGLE","A-ESRI","A-LAYOUT-INFER"),"photo_estimated",walk="obstacle")
    higher.box((24.04,16.90,deck),(44.63,25.47,z+53.56),"paving")
    higher.box((24.04,16.90,deck),(44.73,17.17,z+53.58),"trim")
    higher.box((55.1,16.90,deck),(60.29,25.4,z+53.56),"paving")
    higher.finish()
    for key in ("west",):
        crown=project.design["roofs"][key+"_ring"]
        x,y=crown["center_local"]
        r=crown["radius_m"]
        cap=z+crown["top_relative_z_m"]-.47
        tilt=.12 if key=="west" else .185
        barrel=r*(.45 if key=="west" else .57)
        stand=z+(55.44 if key=="west" else 55.0)
        n=34 if key=="west" else 28
        drum=Batch("RF-"+key+"-drum-base-and-parapet","roof",dest,("A-PHASE1","A-CURRENT","A-ESRI"),"photo_estimated")
        drum.annular(x,y,barrel-.29,barrel+.04,stand-.18,.39,"pavilion",n)
        drum.annular(x,y,barrel-.36,barrel+.05,stand+1.79,.24,"trim",n)
        drum.annular(x,y,barrel-.40,barrel+.09,stand+1.99,.10,"pavilion",n)
        drum.annular(x,y,barrel-.22,barrel+.07,stand+.26,1.53,"glass",n)
        drum.prism([angle_point(x,y,barrel,i*math.tau/n) for i in range(n)],stand-.31,stand-.18,"concrete")
        drum.prism([angle_point(x,y,barrel,i*math.tau/n) for i in range(n)],stand+1.84,stand+2.08,"concrete")
        if key=="west":
            drum.annular(x,y,r*.90,r+.08,z+54.93,.32,"pavilion",n)
            drum.annular(x,y,r*.89,r+.12,z+54.84,.105,"trim",n)
            drum.annular(x,y,r*.92,r+.04,z+55.25,.11,"iron",n)
            drum.prism([angle_point(x,y,r*.92,i*math.tau/n) for i in range(n)],z+54.63,z+54.93,"concrete")
            for i in range(8):
                a=(i+.21)*math.tau/8
                xx,yy=angle_point(x,y,r*.72,a)
                drum.tube((xx,yy,deck),(xx,yy,z+54.65),.159,"concrete")
        drum.finish()
        steel=Batch("RF-"+key+"-halo-and-spokes","roof",dest,("A-PHASE1","A-CURRENT","A-ESRI"),"photo_estimated")
        steel.annular(x,y,r-.356,r,cap,.33,"iron",64,slope=tilt)
        steel.annular(x,y,r-.351,r-.068,cap+.33,.074,"trim",64,slope=tilt)
        count=8 if key=="west" else 6
        for i in range(count):
            a=(i+.21)*math.tau/count
            ax,ay=angle_point(x,y,barrel-.13,a)
            bx,by=angle_point(x,y,r-.18,a)
            ix,iy=angle_point(x,y,r*.678,a+.037)
            end=(bx,by,cap+tilt*(by-y)+.139)
            steel.tube((ax,ay,stand+.06),end,.12 if key=="west" else .104,"iron",count=8)
            steel.tube((ax,ay,stand+1.92),end,.16 if key=="west" else .136,"trim",count=8)
            steel.tube((ax,ay,stand+.12),(ix,iy,cap+tilt*(iy-y)-.13),.088,"trim",count=8)
            steel.center(ax,ay,stand+.025,.41,.40,.12,"iron")
            steel.tube(end,(bx,by,end[2]+.232),.182,"iron",count=8)
        for i in range(n//2):
            a=math.tau*i/(n//2)
            u,v=angle_point(x,y,barrel+.037,a)
            steel.tube((u,v,stand+.12),(u,v,stand+1.89),.035,"iron",count=8)
        for k in (.57,1.03,1.45):
            steel.annular(x,y,barrel+.022,barrel+.062,stand+k,.029,"iron",n)
        steel.tube((x,y,stand+2.04),(x,y,cap+3.70),.053,"iron",count=12,radius_top=.026)
        steel.center(x,y,stand+2.068,.45,.45,.16,"concrete")
        steel.finish()
    short_wing_end(project)

def short_wing_end(project):
    """Model the photographed stepped wing and the taller independent curved east crown."""
    dest=project.roof
    level=project.level_z["L15"]
    z=project.z0
    west,vjoint=EAST_FRONT_RETURN
    east=project.office_outline[-2][0]
    north=project.office_outline[-1][1]
    front=project.office_outline[-2][1]
    cites=("A-CURRENT","A-PHASE1","A-ESRI")
    deck=Batch("L15-east-short-wing-roof-deck","floor",project.level_collections["L15"],
               cites,"photo_estimated",walk="support")
    contour=[(west,front),(east,front),(east,north),(EAST_REAR_LIMIT,north),
             (EAST_REAR_LIMIT,vjoint),(west,vjoint)]
    deck.prism(contour,level-.27,level,"paving")
    deck.finish()
    cap=Batch("L15-east-short-wing-wall-and-coping","wall",project.level_collections["L15"],
              cites,"photo_estimated",walk="obstacle")
    edge=[(west,front),(east,front),(east,north),(EAST_REAR_LIMIT,north)]
    for a,b in zip(edge,edge[1:]):
        length=distance(a,b)
        tan=((b[0]-a[0])/length,(b[1]-a[1])/length)
        cap.along(a,tan,0,length,-.04,.29,level,level+.77,"pavilion")
        cap.along(a,tan,0,length,-.085,.32,level+.77,level+.87,"trim")
    cap.finish()

    size=project.design["roofs"]["east_ring"]
    x,y=size["center_local"]
    r=size["radius_m"]
    barrel=2.81
    glass_top=z+58.68
    ring_ref=z+size["top_relative_z_m"]

    segments=28
    d=math.tau/segments
    drum=Batch("RF-east-drum-base-and-parapet","roof",dest,cites,"photo_estimated",walk="obstacle")
    panes=Batch("RF-east-curved-glass-panels","window",dest,cites,"photo_estimated",walk="obstacle")
    frames=Batch("RF-east-curved-glass-mullions","window",dest,cites,"photo_estimated",walk="obstacle")
    base_poly=[angle_point(x,y,barrel-.062,i*d) for i in range(segments)]
    drum.prism(base_poly,level,level+.25,"concrete")
    drum.annular(x,y,barrel-.24,barrel+.061,level+.10,.31,"pavilion",segments)
    drum.prism(base_poly,glass_top-.16,glass_top+.02,"concrete")
    drum.annular(x,y,barrel-.26,barrel+.043,glass_top-.16,.23,"trim",segments)
    courses=6
    height=(glass_top-(level+.39))/courses
    for k in range(courses):
        bottom=level+.39+k*height
        drum.annular(x,y,barrel-.16,barrel+.004,bottom,.063,"iron",segments)
        for i in range(segments):
            panes.annular(x,y,barrel-.099,barrel-.046,bottom+.063,height-.065,
                          "glass",step=1,angle0=i*d+.006,span=d-.012)
    for i in range(segments):
        a=i*d
        u,v=angle_point(x,y,barrel-.041,a)
        frames.center(u,v,level+.39,.085,.081,glass_top-level-.46,"iron",a)
    # An upper neck follows the smaller glazed drum visible under the ring.
    neck=1.61
    for i in range(segments):
        a=i*d
        panes.annular(x-.31,y,neck-.097,neck-.044,glass_top+.06,2.12,
                      "glass",step=1,angle0=a+.008,span=d-.016)
        u,v=angle_point(x-.31,y,neck-.042,a)
        frames.center(u,v,glass_top+.01,.068,.064,2.26,"iron",a)
    drum.annular(x-.31,y,neck-.16,neck+.075,glass_top+.015,.152,"pavilion",segments)
    neck_poly=[angle_point(x-.31,y,neck-.071,i*d) for i in range(segments)]
    drum.prism(neck_poly,glass_top+2.14,glass_top+2.37,"concrete")
    drum.finish()
    panes.finish()
    frames.finish()

    steel=Batch("RF-east-halo-and-spokes","roof",dest,cites,"photo_estimated")
    tu,tv=.235,.102
    steel.annular(x-.21,y,r-.302,r,ring_ref,.298,"iron",72,slope=tv,slope_u=tu)
    steel.annular(x-.21,y,r-.278,r-.028,ring_ref+.299,.074,"trim",72,slope=tv,slope_u=tu)
    for i in range(6):
        a=(i+.212)*math.tau/6
        ax,ay=angle_point(x-.31,y,neck-.16,a)
        bx,by=angle_point(x-.21,y,r-.15,a)
        h=ring_ref+tu*(bx-x+.21)+tv*(by-y)+.14
        shaft=(ax,ay,glass_top+1.01)
        steel.tube(shaft,(ax,ay,glass_top+2.285),.105,"iron",10)
        steel.tube((ax,ay,glass_top+1.81),(bx,by,h),.127,"iron",10)
        steel.tube((bx,by,h-.095),(bx,by,h+.22),.175,"iron",10)
    steel.center(x-.31,y,glass_top+2.363,.32,.32,.15,"trim")
    steel.tube((x-.31,y,glass_top+2.452),(x-.31,y,ring_ref+3.33),.055,
               "iron",10,radius_top=.027)
    steel.finish()


