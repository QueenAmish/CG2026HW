"""Photo-constrained north elevation of the 1916 fourth dormitory."""

from math import asin, ceil, cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector

from envelope_501 import BAYS, Opening, running_bond
from geometry_501 import (
    CENTRE, EAVE, L, THICK, X0, X1, Y1, Z, Mesh, Side, anchor,
    opening_checks, world,
)


NORTH = Side("N", Y1)
PHOTO = ["E081-R196-NORTH"]
LIMITS = ["E081-R196-TERMINALS"]
GATE_HALF = 1.07
MAIN_WINDOW_WIDTH = 2.67
OBSERVED_BAYS = {3,4,5,6,7}
NORTH_BANDS = {
    "L1":{"window_bottom":Z[0]+.91,"window_top":Z[0]+2.51,"rise":.268},
    "L2":{"lower_bottom":Z[1]+.102,"lower_top":Z[1]+.673,"window_bottom":Z[1]+.852,
          "window_top":Z[1]+2.444},
    "L3":{"lower_bottom":Z[2]+.101,"lower_top":Z[2]+.677,"window_bottom":Z[2]+.866,
          "window_top":Z[2]+2.485},
}
_font_cache = {}


def rail_path(mesh, points, radius, mat, axis=(0,1,0), closed=False, facets=8):
    """A continuous, joined section for bent metalwork and drainage."""
    nodes = list(map(Vector, points))
    rings = []
    for i in range(len(nodes)):
        before = nodes[(i-1) % len(nodes)] if closed else nodes[max(i-1,0)]
        after = nodes[(i+1) % len(nodes)] if closed else nodes[min(i+1,len(nodes)-1)]
        tangent = (after-before).normalized()
        across = tangent.cross(Vector(axis)).normalized()
        side = tangent.cross(across)
        section = [radius*(cos(2*pi*j/facets)*across+sin(2*pi*j/facets)*side)
                   for j in range(facets)]
        rings.append(section)
    mesh.cyclic_sweep(nodes,rings,mat,closed=closed)


def facade_wall_band(mesh, a0, a1, z0, z1, cuts, d0, d1, material):
    cursor = a0
    for cut in cuts:
        lo, hi = cut.ends
        NORTH.box(mesh,cursor,lo,d0,d1,z0,z1,material)
        NORTH.box(mesh,lo,hi,d0,d1,z0,cut.sill,material)
        if cut.rise:
            NORTH.panel(mesh,cut.top_curve()+[(hi,z1),(lo,z1)],d0,d1,material)
        else:
            NORTH.box(mesh,lo,hi,d0,d1,cut.head,z1,material)
        cursor = hi
    NORTH.box(mesh,cursor,a1,d0,d1,z0,z1,material)


def voussoirs(mesh, side, cut, depth, height, count=27, flare=1.0):
    """Build the individual arch bricks with radial joints and a joint bed."""
    if cut.rise <= 0:
        return
    radius = (cut.width**2/(8*cut.rise)) + cut.rise/2
    arc = asin(cut.width/(2*radius))
    span = 2*arc/count
    center_z=cut.head-radius
    for i in range(count):
        a=-arc+i*span+.038*span
        b=-arc+(i+1)*span-.038*span
        points=[]
        for angle, r, factor in ((a,radius,1),(b,radius,1),
                                (b,radius+height,flare),(a,radius+height,flare)):
            points.append((cut.center+factor*r*sin(angle),center_z+r*cos(angle)))
        side.panel(mesh,points,-.013,depth,"brick_trim")


def frame_window(cut, panes, mode, source, state):
    left,right=cut.ends
    height=cut.head-cut.sill
    depth_in, depth_out=-.263,-.156
    frame=Mesh()
    spring=cut.head-cut.rise
    NIGHT="aluminum"
    NORTH.box(frame,left,right,depth_in,depth_out,cut.sill,cut.sill+.056,NIGHT)
    NORTH.box(frame,left,left+.046,depth_in,depth_out,cut.sill+.045,spring+.004,NIGHT)
    NORTH.box(frame,right-.046,right,depth_in,depth_out,cut.sill+.045,spring+.004,NIGHT)
    if cut.rise:
        top=cut.top_curve(22)
        ring=top+[(u,z-.048) for u,z in reversed(top)]
        NORTH.panel(frame,ring,depth_in,depth_out,NIGHT)
        NORTH.box(frame,left+.043,right-.043,depth_in,depth_out,spring-.054,spring+.012,NIGHT)
    else:
        NORTH.box(frame,left,right,depth_in,depth_out,cut.head-.052,cut.head,NIGHT)
    for i in range(1,panes):
        x=left+cut.width*i/panes
        w=.035 if i==panes/2 else .023
        NORTH.box(frame,x-w,x+w,depth_in,depth_out,cut.sill+.047,
                  min(cut.head_at(x-w),cut.head_at(x+w))-.041,NIGHT)
        if mode=="main" and i==panes/2:
            NORTH.box(frame,x-.031,x-.004,depth_out,depth_out+.021,cut.sill+.057,cut.head-.055,NIGHT)
    if mode in {"ground","small"}:
        sill = "brick_trim" if mode=="ground" else "concrete_band"
    else:
        sill="stone"
    NORTH.box(frame,left-.084,right+.084,-.45,.113,cut.sill-.101,cut.sill,sill)
    NORTH.box(frame,left-.068,right+.068,-.48,.076,cut.sill-.137,cut.sill-.101,sill)
    if mode=="ground":
        voussoirs(frame,NORTH,cut,.042,.237,32)
        # The photograph shows a soldier-course sill over a recessed brick apron.
        for i in range(ceil(cut.width/.070)):
            a=left+i*.070
            b=min(a+.060,right)
            NORTH.box(frame,a,b,-.021,.105,cut.sill-.075,cut.sill-.011,"brick_trim")
    elif mode=="main":
        for i in range(ceil(cut.width/.077)):
            a=left+i*.077
            b=min(a+.065,right)
            NORTH.box(frame,a,b,-.020,.06,cut.sill-.18,cut.sill-.079,"brick_trim")
        NORTH.box(frame,left-.035,right+.035,-.27,.057,cut.head,cut.head+.074,"concrete_band")
    frame.object(cut.key+"-joinery","北面窗框、窗台与窗券 · "+cut.key,"window","shell",source,state)

    glass=Mesh()
    for i in range(panes):
        a=left+cut.width*i/panes+.035
        b=left+cut.width*(i+1)/panes-.035
        top=[(a+(b-a)*j/8,cut.head_at(a+(b-a)*j/8)-.024) for j in range(9)]
        poly=[(a,cut.sill+.037),(b,cut.sill+.037),*reversed(top)]
        NORTH.panel(glass,poly,-.2025,-.1835,"window_glass")
    glass.object(cut.key+"-glass","北面实厚分扇玻璃 · "+cut.key,"glazing","shell",source,state)

    if mode != "main":
        iron=Mesh()
        d=-.068 if mode=="ground" else -.076
        thickness=.018 if mode=="ground" else .013
        lead_x = left+.065
        last_x = right-.065
        low = cut.sill+.029
        for x in (lead_x,last_x):
            iron.tube(NORTH.point(x,d,low),NORTH.point(x,d,cut.head_at(x)-.032),
                      thickness,"iron_grille",8)
        count = ceil((last_x-lead_x)/(.171 if mode=="ground" else .152))
        for j in range(1,count):
            x=lead_x+(last_x-lead_x)*j/count
            iron.tube(NORTH.point(x,d,low),NORTH.point(x,d,cut.head_at(x)-.041),
                      .0085 if mode=="ground" else .0065,"iron_grille",8)
        for z in (low, low+(height*.49 if mode=="ground" else height*.5)):
            iron.tube(NORTH.point(lead_x-.014,d,z),NORTH.point(last_x+.014,d,z),thickness,"iron_grille",8)
        lead,dia_count=(.152,3) if mode=="ground" else (.094,2)
        for j in range(dia_count):
            w=(last_x-lead_x-2*lead)/dia_count
            x=lead_x+lead+(j+.5)*w
            z=low+height*(.256 if mode=="ground" else .491)
            h=height*(.154 if mode=="ground" else .30)
            poly=[NORTH.point(x-w*.49,d+.008,z),NORTH.point(x,d+.008,z+h),
                  NORTH.point(x+w*.49,d+.008,z),NORTH.point(x,d+.008,z-h)]
            rail_path(iron,poly,.0077,"iron_grille",closed=True)
        iron.object(cut.key+"-ironwork","北面窗护铁花 · "+cut.key,"grille","shell",source,state)

    center=left+cut.width*.45
    z=cut.sill+(spring-cut.sill)*.51
    opening_checks.append({
        "id":cut.key,"axis":"N","level":cut.key.split("-")[1],
        "outside":world(NORTH.point(center,.245,z)),
        "inside":world(NORTH.point(center,-.63,z)),
    })


def add_piers():
    axes = [X0+.233]+[(a+b)/2 for a,b in zip(BAYS,BAYS[1:])]+[X1-.233]
    axes[5],axes[6] = CENTRE-1.525, CENTRE+1.525
    for i,axis in enumerate(axes):
        enabled = i not in (0,len(axes)-1)
        width=.633 if i in (5,6) else (.485 if enabled else .423)
        left=max(X0,axis-width/2)
        right=min(X1,axis+width/2)
        core=Mesh()
        top=EAVE-1.225
        NORTH.box(core,left,right,-.010,.088,Z[0],top,"brick_mortar")
        outer=Side("N",Y1+.0875)
        running_bond(core,outer,left,right,Z[0],top,[])
        for j,(z,h) in enumerate(((top-.415,.075),(top-.340,.079),(top-.261,.082),
                                  (top-.179,.078),(top-.101,.074),(top-.027,.051))):
            step=.065+.018*j
            NORTH.box(core,left-.004*j,right+.004*j,.087,step+.074,z,z+h,"brick_trim")
        for z in (Z[0]+.507,Z[0]+2.95,Z[1]+2.97):
            NORTH.box(core,left+.019,right-.019,.082,.145,z,z+.064,"brick_trim")
        inferred=i not in (3,4,5,6,7,8)
        core.object(f"pier-N-{i+1:02}",f"北面整高实砖墩 {i+1:02}","column","shell",
                    PHOTO+LIMITS if inferred else PHOTO,"inferred" if inferred else "photo_estimated",
                    walk="obstacle")
        if enabled:
            inset=Mesh()
            z=Z[2]+1.755
            NORTH.box(inset,axis-.145,axis+.145,.094,.122,z-.24,z+.214,"brick_mortar")
            if i in (5,6):
                for dx,dz in ((-.10,.03),(0,.03),(.10,.03),(0,-.113),(0,.153)):
                    for ordinal in range(3):
                        a=axis+dx-.045+ordinal*.031
                        NORTH.box(inset,a,a+.025,.119,.18,z+dz-.073,z+dz+.073,"brick_trim")
            else:
                p=[(axis-.146,z),(axis,z+.163),(axis+.146,z),(axis,z-.167)]
                bases=[NORTH.point(a,.119,h) for a,h in p]
                apex=NORTH.point(axis,.151,z)
                inset.add(bases+[apex],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],"brick_trim")
                for j in (-1,0,1):
                    a=axis+j*.064
                    NORTH.box(inset,a-.027,a+.027,.120,.169,z-.315,z-.172,"brick_trim")
            inset.object(f"north-pier-brick-pattern-{i+1:02}",f"北墩的凹框、菱砖和竖砖 {i+1:02}",
                         "ornament","shell",PHOTO+LIMITS if inferred else PHOTO,
                         "inferred" if inferred else "photo_estimated")


def build_north():
    edges=[X0]+[(a+b)/2 for a,b in zip(BAYS,BAYS[1:])]+[X1]
    for floor,z in enumerate(Z):
        level=f"L{floor+1}"
        dims=NORTH_BANDS[level]
        top=(Z[1],Z[2],EAVE+.017)[floor]
        solid, inside, outer = Mesh(), Mesh(), Mesh()
        for k,center in enumerate(BAYS):
            section=f"N-{level}-{k+1:02}"
            a0,a1=edges[k:k+2]
            src=PHOTO if k in OBSERVED_BAYS else PHOTO+LIMITS
            state="photo_estimated" if k in OBSERVED_BAYS else "inferred"
            central=k==5
            if floor==0:
                if central:
                    cut=Opening(section+"-door",center,2*GATE_HALF,z,z+2.426,.051)
                    opening_checks.append({"id":cut.key,"axis":"N","level":"L1",
                                           "outside":world(NORTH.point(center,.216,z+1.49)),
                                           "inside":world(NORTH.point(center,-.64,z+1.49))})
                else:
                    w=MAIN_WINDOW_WIDTH if k not in (0,10) else 2.42
                    cut=Opening(section,center,w,dims["window_bottom"],dims["window_top"],dims["rise"])
                    frame_window(cut,4,"ground",src,state)
                bands=[(z,top,[cut])]
            else:
                width=1.956 if central else (2.59 if k not in (0,10) else 2.39)
                cut=Opening(section+"-main",center,width,dims["window_bottom"],dims["window_top"])
                middle=dims["window_bottom"]-.147
                little=[]
                if not central:
                    low_width=(width-.205)/2
                    for name, sign in (("a",-1),("b",1)):
                        slot=Opening(section+"-small-"+name,center+sign*((width+.205)/4),
                                     low_width,dims["lower_bottom"],dims["lower_top"])
                        little.append(slot)
                        frame_window(slot,2,"small",src,state)
                if central and floor==2:
                    display_panel=Mesh()
                    NORTH.box(display_panel,center-.982,center+.982,-.065,.062,z+.117,z+.67,"brick_trim")
                    for course in range(14):
                        x=center-.921+course*.141
                        NORTH.box(display_panel,x,x+.118,.06,.075,z+.18,z+.38,"brick")
                        NORTH.box(display_panel,x+.015,x+.121,.06,.073,z+.403,z+.609,"brick")
                    display_panel.object("north-centre-L3-brick-spandrel","中央三层窗下凹砖板","trim",
                                         "shell",PHOTO,"photo_estimated")
                frame_window(cut,4,"main",src,state)
                bands=[(z,middle,little),(middle,top,[cut])]

            for lo,hi,cuts in bands:
                facade_wall_band(solid,a0,a1,lo,hi,cuts,-THICK,0,"brick_mortar")
                facade_wall_band(inside,a0,a1,lo,hi,cuts,-THICK-.032,-THICK+.002,"plaster")
                running_bond(outer,NORTH,a0,a1,lo,hi,cuts)
        obj=solid.object("wall-N-"+level,"北面有实际窗洞的砖承重墙 · "+level,"wall","shell",
                         PHOTO+LIMITS,"photo_estimated",walk="obstacle")
        outer.object("brick-N-"+level,"北面分砌砖皮 · "+level,"trim","shell",
                     PHOTO+LIMITS,"photo_estimated")
        inside.object("north-corridor-lining-"+level,"有实体窗收口的内窗廊墙 · "+level,"wall",
                      "shell",PHOTO+LIMITS,"inferred",walk="obstacle")
        if floor==2:
            anchor(obj,5)

    beams=Mesh()
    # Align the masonry seat, stone slab and timber fascia to the measured openings.
    for z0,z1,projection,mat in (
        (EAVE-1.211,EAVE-.633,.070,"concrete_band"),
        (EAVE-.634,EAVE-.592,.101,"concrete_band"),
        (EAVE-.147,EAVE-.045,.207,"wood_red"),
    ):
        NORTH.box(beams,X0-.025,X1+.025,-.014,projection,z0,z1,mat)
    for z in (Z[1]-.039,Z[2]-.047):
        for j in range(len(BAYS)):
            if j==5:
                continue
            width=MAIN_WINDOW_WIDTH+.094
            NORTH.box(beams,BAYS[j]-width/2,BAYS[j]+width/2,-.022,.092,z,z+.078,
                      "concrete_band")
    beams.object("cornice-N","北面通梁、窗组下缘石带和红檐底","trim","shell",PHOTO,"photo_estimated")
    add_piers()


def local_gate_fixture(mesh, width, height):
    material="door_dark"
    for a in (0,width-.041):
        mesh.box(a,a+.041,-.028,.028,.018,height,material)
    for z in (.035,.158,.676,1.426,2.050):
        mesh.box(.035,width-.035,-.022,.023,z,z+.038,material)
    for section in range(4):
        low=[.204,.70,1.464,2.092][section]
        high=[.66,1.407,2.034,height-.012][section]
        if high-low<.04:
            continue
        cols=4 if section==1 else 2
        for i in range(cols):
            cx=width*(i+.5)/cols
            if section==1:
                cell=width/(cols+.9)
                for j in range(5):
                    cz=low+(high-low)*(j+.5)/5
                    h=(high-low)/10
                    rail_path(mesh,[(cx-cell*.47,-.032,cz),(cx,-.032,cz+h),
                                    (cx+cell*.47,-.032,cz),(cx,-.032,cz-h)],
                              .0085,"iron_grille",closed=True)
            else:
                cz=(high+low)/2
                h=(high-low)*.43
                r=min(.127,h)
                for sign in (-1,1):
                    pts=[]
                    for j in range(20):
                        t=j/19
                        a=sign*(.5+t*1.63)*pi
                        rr=r*(1-.86*t)
                        x=cx+sign*.04+rr*cos(a)
                        dz=rr*sin(a)+sign*h*.39
                        pts.append((x,-.032,cz+dz))
                    rail_path(mesh,pts,.009,"iron_grille")
        if section!=1:
            for i in range(3):
                x=width*(i+1)/4
                mesh.tube((x,-.024,low),(x,-.024,high),.008,"iron_grille",8)
    grip_x=width-.103
    rail_path(mesh,[(grip_x,.032,.947),(grip_x,.067,.979),(grip_x,.067,1.115),
                    (grip_x,.028,1.137)],.014,"door_dark")
    for at in (.22,1.75):
        mesh.tube((.028,0,at),(.028,0,at+.108),.023,"door_dark",12)


def build_gate():
    cx,z=CENTRE,Z[0]
    gem=Opening("north-main-portal",cx,2*GATE_HALF,z,z+2.426,.051)
    jamb=Mesh()
    for x in (cx-GATE_HALF,cx+GATE_HALF):
        NORTH.box(jamb,x-.021,x+.061,-.323,-.132,z+.02,z+2.369,"door_dark")
        NORTH.box(jamb,x-.083,x+.083,-.421,.057,z,z+.061,"stone")
    NORTH.box(jamb,cx-GATE_HALF,cx+GATE_HALF,-.328,-.132,z+2.347,z+2.393,"door_dark")
    voussoirs(jamb,NORTH,gem,.048,.319,24,1.15)
    jamb.object("north-entry-arch-jamb","501北门浅砖券、铁框和门槛收口","door","entry",
                PHOTO,"photo_estimated",walk="obstacle")
    height=2.353
    leaf=Mesh()
    local_gate_fixture(leaf,1.008,height)
    for j,(sign,angle) in enumerate(((1,63),(-1,90)),1):
        sweep=angle*pi/180
        pivot=cx+sign*(GATE_HALF-.034)
        position_y=Y1-.168
        def place(v):
            u,a,h=v
            return (pivot-sign*u*cos(sweep)+a*sin(sweep),
                    position_y-u*sin(sweep)-sign*a*cos(sweep),z+h)
        result=Mesh()
        result.add_from(leaf,place)
        obj=result.object(f"north-entry-leaf-{j}",f"北门实铰黑铁花格门扇 {j}","door","entry",
                          PHOTO,"photo_estimated",walk="obstacle")
        obj["pose_state"]="inferred"
        obj["clearance_open_degrees"]=angle


def letters(mesh, text, font_file, cx, depth, z, width, size, material):
    font_path=Path("C:/Windows/Fonts")/font_file
    if font_file not in _font_cache:
        _font_cache[font_file]=bpy.data.fonts.load(str(font_path))
    curve=bpy.data.curves.new("letter-outline",type="FONT")
    curve.body=text
    curve.font=_font_cache[font_file]
    curve.extrude=.025
    curve.resolution_u=6
    obj=bpy.data.objects.new(curve.name,curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    baked=evaluated.to_mesh()
    vectors=[v.co.copy() for v in baked.vertices]
    if not vectors:
        raise ValueError(f"Missing plaque text {text!r}")
    xmin,xmax=min(v.x for v in vectors),max(v.x for v in vectors)
    ymin,ymax=min(v.y for v in vectors),max(v.y for v in vectors)
    xmid=(xmin+xmax)/2
    f=min(width/(xmax-xmin),size/(ymax-ymin))
    vertices=[(cx-(v.x-xmid)*f,Y1+depth+.022*v.z,z+(v.y-ymin)*f) for v in vectors]
    mesh.add(vertices,[tuple(f.vertices) for f in baked.polygons],material)
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.curves.remove(curve)


def board(key, cx, width, z, height, depth, material, label_rows):
    plate=Mesh()
    NORTH.box(plate,cx-width/2,cx+width/2,depth-.033,depth,z,z+height,material)
    if material in {"stone","sign_brushed_metal"}:
        for side in (-1,1):
            for y in (z+.052,z+height-.052):
                a=cx+side*(width/2-.043)
                plate.tube(NORTH.point(a,depth-.004,y),NORTH.point(a,depth+.009,y),
                           .012,"aluminum",10)
    for xx in (cx-width*.33,cx+width*.33):
        for zz in (z+.051,z+height-.051):
            plate.tube(NORTH.point(xx,.011,zz),NORTH.point(xx,depth-.020,zz),.012,
                       "aluminum",10)
    plate.object(key+"-plate",f"北门实体牌座 · {key}","sign","entry",PHOTO,"photo_estimated")
    ink=Mesh()
    for text, font, hh, fit, mat in label_rows:
        letters(ink,text,font,cx,depth+.004,z+hh,width*.92,fit,mat)
    out=ink.object(key+"-ink",f"北门立体刻字 · {key}","sign","entry",PHOTO,"photo_estimated")
    out["transcription"] = " / ".join(row[0] for row in label_rows)


def signs_and_pipe(terrain):
    c,z=CENTRE,Z[0]
    board("north-department-sign",c,2.032,Z[1]-.124,.851,.111,"stone",[
         ("社会学与社会工作系","simkai.ttf",.376,.227,"ink"),
         ("Department of Sociology and Social Work","segoescb.ttf",.164,.115,"ink"),
    ])
    rails=Mesh()
    for zz in (Z[1]-.143,Z[1]+.704):
        NORTH.box(rails,c-1.049,c+1.049,-.013,.128,zz,zz+.074,"stone")
    rails.object("north-department-sign-surround","系牌上下石边","sign","entry",PHOTO,"photo_estimated")
    board("north-number-501",c,.349,z+2.459,.239,.116,"sign_blue",[
        ("中山大学","simhei.ttf",.154,.044,"sign_white"),
        ("501","arialbd.ttf",.035,.11,"sign_white"),
    ])
    plaques=[
        (1,2.121,["社会发展研究所","人口研究所","南方人口编辑部"]),
        (-1,1.785,["人工社会研究中心","消费与发展研究中心","社会工作实验室"]),
    ]
    for side,top,names in plaques:
        for i,name in enumerate(names):
            board(f"north-institute-{'east' if side==1 else 'west'}-{i+1:02}",
                  c+side*1.60,.724,z+top-i*.413,.417,.124,"sign_brushed_metal",[
                       ("中山大学","simkai.ttf",.284,.055,"ink"),
                       (name,"simhei.ttf",.112,.083,"ink"),
                  ])
    main=Mesh()
    x=c+2.103
    y=Y1+.242
    base=terrain.z(x,y)
    bend=[(x,y,zv) for zv in (EAVE-.531,EAVE-1.005,23.18,21.05,18.05,base+.559)]
    for i in range(1,11):
        theta=pi/2*i/10
        bend.append((x,y+.17*(1-cos(theta)),base+.559-.17*sin(theta)))
    bend.append((x,y+.29,base+.389))
    rail_path(main,bend,.049,"pipe_light",axis=(1,0,0),facets=18)
    for at in (base+.77,17.94,19.07,20.55,22.65,24.28,25.51):
        main.tube((x,y,at-.024),(x,y,at+.024),.060,"pipe_light",18)
        anchor_x=x-.172
        main.tube((anchor_x,Y1-.033,at),(x,y-.031,at),.021,"iron_grille",10)
        main.box(anchor_x-.043,anchor_x+.043,Y1-.017,Y1+.035,at-.034,at+.034,"iron_grille")
    main.object("north-light-downpipe","北墙浅色外管、弯头与抱箍","pipe","shell",
                PHOTO+LIMITS,"photo_estimated")
    g=Mesh()
    x=c-1.988
    y=Y1+.249
    base=terrain.z(x,y)
    p=[(x,y,base-.063),(x,y,base+.528)]
    for i in range(1,10):
        a=i*pi/18
        p.append((x,y-.113*(1-cos(a)),base+.528+.113*sin(a)))
    p.append((x,y-.196,base+.641))
    rail_path(g,p,.039,"pipe_red",axis=(1,0,0),facets=14)
    g.tube((x,y,base+.248),(x-.235,y,base+.248),.033,"pipe_red",14)
    g.tube((x-.235,y,base+.248),(x-.296,y,base+.248),.046,"pipe_red",14)
    g.object("north-short-red-pipe","门西短红管和墙脚弯头","pipe","shell",PHOTO,"photo_estimated")
