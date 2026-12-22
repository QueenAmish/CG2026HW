"""Room-scale furnishings and the three publicly identified research installations."""
import math

from data_551 import PROGRAM, TEM, TEM_PHOTO, SEM, TARGET, VME
from geometry_551 import MeshBuffer


def box(mesh, x,y,z, width,depth,height, mat):
    mesh.box(x-width/2,x+width/2,y-depth/2,y+depth/2,z,z+height,mat)


def table(mesh,x,y,z,w,d,h=.77,lab=False):
    top="stone" if lab else "ivory"
    box(mesh,x,y,z+h-.047,w,d,.047,top)
    for sx in (-1,1):
        for sy in (-1,1):
            box(mesh,x+sx*(w/2-.095),y+sy*(d/2-.088),z,.042,.045,h-.04,"iron")
    for sy in (-1,1):
        box(mesh,x,y+sy*(d/2-.088),z+h-.14,w-.17,.042,.10,"frame")
    if lab:
        for sx in (-1,1):
            box(mesh,x+sx*(w/2-.095),y,z+.17,.045,d-.17,.042,"frame")


def seat(mesh,x,y,z,front=1,stool=False):
    if stool:
        mesh.lathe(x,y,[(z,.115),(z+.035,.121),(z+.13,.025),(z+.55,.025)],"iron",16)
        mesh.lathe(x,y,[(z+.54,.123),(z+.545,.157),(z+.584,.163),(z+.61,.151)],"fabric_shadow",16)
        for k in range(4):
            t=k*math.pi/2
            mesh.tube([(x,y,z+.055),(x+.195*math.cos(t),y+.195*math.sin(t),z+.032)],.020,"iron",n=8)
        return
    for dx in (-.17,.17):
        for dy in (-.17,.17):
            box(mesh,x+dx,y+dy,z,.032,.032,.451,"iron")
    box(mesh,x,y,z+.429,.43,.42,.058,"fabric")
    for dx in (-.165,.165):
        box(mesh,x+dx,y-front*.18,z+.44,.025,.025,.38,"iron")
    box(mesh,x,y-front*.183,z+.66,.422,.053,.168,"fabric_shadow")


def workstation(mesh,x,y,z=.77, double=False):
    w=.48
    for k in range(2 if double else 1):
        a=x+(k-.5)*.51 if double else x
        box(mesh,a,y,z,w*.4,.20,.025,"frame")
        box(mesh,a,y+.025,z+.02,.038,.045,.19,"iron")
        box(mesh,a,y+.025,z+.165,w,.04,.295,"frame")
        box(mesh,a,y+.003,z+.184,w-.028,.009,.253,"glass_mid")
    box(mesh,x,y-.24,z+.004,.392,.135,.019,"frame")
    box(mesh,x+.37,y-.24,z+.003,.085,.065,.021,"iron")


def cabinet(mesh,x,y,z,w,d=.57,h=1.87,face=1):
    box(mesh,x,y,z,w-.08,d-.06,.08,"iron")
    box(mesh,x,y,z+.078,w,d,h-.08,"panelling")
    count=max(1,round(w/.52))
    for j in range(count):
        cx=x-w/2+(j+.5)*w/count
        sy=y+face*(d/2+.009)
        box(mesh,cx,sy,z+.102,w/count-.025,.019,h-.13,"ivory")
        mesh.tube([(cx+.12,sy+.02*face,z+.89),(cx+.12,sy+.02*face,z+1.035)],
                  .013,"iron",n=7)


def wash(mesh,x,y,z):
    cabinet(mesh,x,y,z,1.26,.62,.84)
    box(mesh,x,y,z+.84,1.29,.68,.055,"stone")
    # Four rims enclose the hollow part of the sink. The inset base is visible separately.
    box(mesh,x,y,z+.913,.45,.32,.027,"stone_dark")
    for cx in (-.236,.236):
        box(mesh,x+cx,y,z+.94,.040,.363,.095,"ceramic")
    for cy in (-.161,.161):
        box(mesh,x,y+cy,z+.940,.431,.038,.095,"ceramic")
    mesh.tube([(x+.19,y+.225,z+.9),(x+.19,y+.225,z+1.193),
               (x+.19,y+.10,z+1.193),(x+.19,y+.068,z+1.156)],.021,"iron",n=9)


def cabinet_instrument(mesh,x,y,z):
    box(mesh,x,y,z+.003,.71,.63,.086,"iron")
    box(mesh,x,y,z+.089,.74,.64,1.22,"equipment")
    box(mesh,x,y-.326,z+.69,.59,.018,.53,"frame")
    box(mesh,x,y-.340,z+.84,.46,.012,.27,"glass_mid")
    for j in range(8):
        box(mesh,x,y-.337,z+.31+.025*j,.43,.015,.009,"iron")
    box(mesh,x+.24,y-.343,z+.75,.05,.02,.11,"ivory")


def optical_table(mesh,x,y,z):
    table(mesh,x,y,z,2.75,1.32,.93,True)
    for i in range(2):
        for j in range(4):
            px=x-.99+j*.66
            py=y+(i-.5)*.48
            mesh.circle(px,py,z+.93,z+.956,.092,"frame",12)
            mesh.circle(px,py,z+.95,z+1.17,.025,"iron",12)
            box(mesh,px,py,z+1.145,.24,.075,.21,"equipment")
            mesh.tube([(px,py-.049,z+1.247),(px,py+.085,z+1.247)],.096,"iron",n=13)
    box(mesh,x+.78,y+.38,z+.93,.60,.28,.14,"stone")
    mesh.tube([(x-1.03,y-.542,z+.98),(x+1.01,y-.542,z+.98)],.024,"frame",n=8)


def classroom(rect,z,conference=False,north=False):
    x0,x1,y0,y1=rect
    cx,cy=(x0+x1)/2,(y0+y1)/2
    m=MeshBuffer()
    def station(distance):
        return y1-distance if north else y0+distance
    if conference:
        length=min(3.95,(x1-x0)*.61)
        table(m,cx,cy,z,length,1.34,.776)
        count=max(3,int(length/.67))
        for k in range(count):
            px=cx+(.5+k-count*.5)*length/count
            seat(m,px,cy-.96,z,front=1)
            seat(m,px,cy+.96,z,front=-1)
        board_y=station(.14)
    else:
        rows=3 if y1-y0<9.5 else 4
        cols=max(2,int((x1-x0-1.)/1.22))
        for j in range(rows):
            for i in range(cols):
                x=x0+.72+(i+.5)*(x1-x0-1.44)/cols
                y=station(2.15+j*1.09)
                table(m,x,y,z,.83,.52)
                seat(m,x,y+(-.47 if north else .47),z,1 if north else -1)
        table(m,cx,station(.98),z,min(1.65,x1-x0-.9),.66,.81)
        board_y=station(.13)
    box(m,cx,board_y,z+1.04,min(x1-x0-.58,3.65),.071,1.22,"frame")
    box(m,cx,board_y+(-.041 if north else .041),z+1.105,
        min(x1-x0-.70,3.53),.015,1.086,"stone_light")
    return m


def research_instruments(kind,x,y,z):
    main,rack,console=MeshBuffer(),MeshBuffer(),MeshBuffer()
    if kind=="tem":
        # Panel seams, asymmetrical transmission head and independent auxiliary cabinet.
        box(main,x,y,z+.035,1.56,1.55,2.64,"stone_light")
        box(main,x,y,z+.006,1.55,1.51,.075,"iron")
        for yy in (y-.779,y+.779):
            box(main,x,yy,z+.36,1.29,.016,1.71,"equipment")
            for a in (.40,1.10,1.52,2.36):
                box(main,x,yy,z+a,1.53,.021,.012,"frame")
        for xx in (x-.786,x+.786):
            box(main,xx,y,z+.72,.018,1.27,.73,"frame")
            box(main,xx,y,z+.94,.022,.77,.32,"glass_mid")
            box(main,xx,y-.70,z+.04,.018,.055,2.62,"frame")
        for i in range(3):
            px,py=x+.52,y-1.18-.16*i
            base=.445-.127*i
            box(main,px,py,z+base,.55,.24,.032,"stone")
            for sx in (-1,1):
                main.tube([(px+sx*.225,py+.09,z+base),(px+sx*.285,py-.115,z+.019)],
                          .022,"iron",n=8)
        cabinet_instrument(rack,x+1.49,y+.34,z)
        rack.tube([(x+.80,y+.22,z+.42),(x+1.10,y+.26,z+.33),
                   (x+1.20,y+.24,z+.12)],.025,"frame",n=8)
        setup=MeshBuffer()
        # Second official photo shows the raised side equipment strip and portable terminal.
        px,py=x+3.173,y+.78
        box(setup,px,py,z,1.22,4.13,.433,"stone")
        box(setup,px,py,z+.413,1.26,4.16,.043,"stone_light")
        for i in range(3):
            t=.112*(i+1)
            box(setup,px,py-2.88+i*.267,z,1.10,.279,t,"stone_light")
        box(setup,px,py-1.18,z+.438,.54,.69,.67,"equipment")
        box(setup,px+.182,py+.34,z+.438,.52,.59,.99,"equipment")
        cart_x,cart_y=x+1.26,y-.87
        for i in range(5):
            ang=i*math.tau/5
            ex,ey=cart_x+math.cos(ang)*.27,cart_y+math.sin(ang)*.27
            setup.tube([(cart_x,cart_y,z+.062),(ex,ey,z+.041)],.018,"iron",n=8)
            setup.circle(ex,ey,z+.008,z+.047,.033,"frame",10)
        setup.tube([(cart_x,cart_y,z+.035),(cart_x,cart_y,z+1.46)],.029,"iron",n=11)
        box(setup,cart_x,cart_y-.064,z+1.028,.41,.253,.025,"frame")
        box(setup,cart_x,cart_y,z+1.29,.42,.054,.286,"equipment")
        box(setup,cart_x,cart_y-.027,z+1.307,.39,.012,.248,"glass_mid")
        return [("spectra-ultra-cabinet",main,(TEM,TEM_PHOTO),"photo_estimated"),
                ("spectra-ultra-auxiliary",rack,(TEM,TEM_PHOTO),"photo_estimated"),
                ("spectra-ultra-room-supports",setup,(TEM_PHOTO,),"photo_estimated")]
    if kind=="sem":
        box(main,x,y,z,.94,.76,.092,"iron")
        box(main,x,y,z+.09,1.02,.79,.91,"ivory")
        box(main,x,y-.405,z+.13,.79,.02,.65,"panelling")
        main.lathe(x,y,z_profiles(z,(.998,.28),(1.12,.32),(1.51,.31),(1.57,.19)),
                   "equipment",19)
        box(main,x,y+.057,z+1.46,.52,.55,.75,"ivory")
        main.lathe(x,y+.065,z_profiles(z,(1.44,.235),(1.62,.221),(2.20,.206)),
                   "stone_light",18)
        main.tube([(x-.21,y,z+1.47),(x-.70,y-.02,z+1.83),(x-.82,y-.01,z+1.93)],.067,"equipment",n=12)
        box(main,x-.36,y+.043,z+1.24,.25,.48,.15,"frame")
        table(console,x+1.49,y,z,1.72,.72,.78)
        workstation(console,x+1.49,y,z+.78,True)
        for i in range(2):
            box(console,x+1.23+i*.51,y+.03,z+1.22,.485,.052,.29,"frame")
            box(console,x+1.23+i*.51,y-.000,z+1.238,.454,.011,.253,"glass_mid")
        box(console,x+1.90,y+.24,z+.05,.205,.46,.44,"frame")
        seat(console,x+1.64,y-.75,z)
        return [("gemini-sem460-chamber",main,(SEM,),"photo_estimated"),
                ("gemini-four-screen-control",console,(SEM,),"photo_estimated")]
    table(main,x,y,z,1.62,.96,.91,True)
    for dx in (-.455,.455):
        box(main,x+dx,y,z+.90,.054,.26,1.15,"frame")
    for dz in (.9,1.98):
        box(main,x,y,z+dz,.88,.33,.056,"frame")
    for i in range(7):
        for j in range(10):
            box(main,x+(i-3)*.103,y,z+.98+.098*j,.094,.235,.088,"glass_light")
        main.tube([(x+(i-3)*.103,y+.05,z+2.01),(x+(i-3)*.103,y+.08,z+2.22)],.020,"iron",n=8)
    for sign in (-1,1):
        for i in range(9):
            h=z+1.05+i*.097
            main.tube([(x+.35*sign,y,h),(x+.48*sign,y+.07,h)],.026,"frame",n=9)
            main.tube([(x+.48*sign,y+.07,h),(x+.52*sign,y+.22,h-.086),
                       (x+.53*sign,y+.50,h-.20)],.008,"iron",n=6)
    rx,ry=x+1.28,y+.052
    # Raised cabinet on its steel frame. Leave the actual slot bay open between the card faces.
    for i in (-1,1):
        for j in (-1,1):
            box(rack,rx+i*.271,ry+j*.270,z+.009,.055,.045,1.56,"frame")
            rack.circle(rx+i*.266,ry+j*.274,z+.009,z+.041,.036,"iron",9)
    box(rack,rx,ry,z+.361,.605,.574,.039,"iron")
    box(rack,rx,ry,z+.428,.615,.549,.153,"equipment")
    box(rack,rx,ry+.272,z+.58,.580,.032,.484,"frame")
    box(rack,rx,ry,z+1.042,.627,.556,.035,"iron")
    for k in range(3):
        for j in range(14):
            box(rack,rx-.24+.037*j,ry-.282,z+.457+k*.032,.014,.013,.009,"frame")
    for i in range(21):
        cx=rx-.260+.026*i
        box(rack,cx,ry-.239,z+.576,.017,.170,.455,"frame")
        if i in {0,1,3,5,7,9,11,12,14,16,18,20}:
            box(rack,cx,ry-.320,z+.58,.018,.036,.44,"stone")
            for k in range(5):
                h=z+.665+k*.054
                rack.tube([(cx,ry-.345,h),(cx,ry-.322,h)],.009,"iron",n=7)
            for h in (z+.602,z+.992):
                box(rack,cx,ry-.351,h,.020,.010,.034,"frame")
    for i in (-1,1):
        rack.tube([(rx+i*.31,ry-.332,z+.575),(rx+i*.364,ry-.366,z+.632),
                   (rx+i*.364,ry-.366,z+.925),(rx+i*.31,ry-.332,z+.985)],.017,"iron",n=8)
    box(rack,rx,ry+.057,z+1.078,.557,.402,.263,"ivory")
    box(rack,rx-.107,ry-.148,z+1.115,.253,.017,.167,"glass_mid")
    for i in range(5):
        for j in range(3):
            box(rack,rx+.063+i*.035,ry-.151,z+1.132+j*.049,.021,.012,.021,"iron")
    for i in range(3):
        bx=rx-.14+i*.13
        rack.tube([(bx,ry-.157,z+1.088),(bx,ry-.338,z+.99),
                   (bx+.14,ry-.476,z+.864),(bx+.16,ry-.443,z+.744),
                   (bx+.073,ry-.341,z+.745)],.009,"iron",n=8)
    return [("scintillator-grid-and-support",main,(TARGET,),"photo_estimated"),
            ("vme-acquisition-crate",rack,(VME,),"photo_estimated")]


def z_profiles(z,*rows):
    return [(z+h,r) for h,r in rows]


def furnish(builder,key,kind,rect,z,north,level):
    x0,x1,y0,y1=rect
    cx,cy=(x0+x1)/2,(y0+y1)/2
    label=key+" fixtures"
    obj=MeshBuffer()
    wall_y=y1-.58 if north else y0+.63
    if kind in {"class","meeting"}:
        obj=classroom(rect,z,kind=="meeting",north)
    elif kind in {"tem","sem","target"}:
        for tag,shape,sources,state in research_instruments(kind,cx-.87,cy+(.18 if north else -.48),z):
            builder.emit(key+"-"+tag,label+" / "+tag,shape,"equipment",sources,state,
                         level,"obstacle",key)
        cabinet(obj,cx,wall_y,z,min(2.18,x1-x0-.65),.58,1.83,1 if not north else -1)
        table(obj,cx-.96,cy+1.4,z,1.13,.60,.82,True)
    elif kind in {"lab","optic","prep","teaching_lab","data"}:
        if kind=="optic":
            optical_table(obj,cx,cy,z)
            for x in (cx-.75,cx+.75):
                seat(obj,x,cy-.91,z,stool=True)
        elif kind in {"lab","teaching_lab"}:
            for y in (cy-1.42,cy+1.42):
                table(obj,cx,y,z,min(2.85,x1-x0-.83),.93,.86,True)
                for x in (cx-.69,cx+.69):
                    seat(obj,x,y+.74,z,front=-1,stool=True)
                    box(obj,x,y-.12,z+.86,.42,.29,.19,"equipment")
                    for i in range(3):
                        box(obj,x-.103+.091*i,y-.276,z+.933,.037,.015,.042,"iron")
        elif kind=="data":
            table(obj,cx,cy,z,min(2.45,x1-x0-.71),.85)
            workstation(obj,cx,cy,.77+z,True)
            seat(obj,cx,cy-.67,z)
            cabinet_instrument(obj,cx+.96,wall_y,z)
        else:
            wash(obj,cx-.83,cy-.68,z)
            table(obj,cx+.73,cy-.08,z,1.33,.65,.82,True)
        cabinet(obj,cx,wall_y,z,min(2.85,x1-x0-.55),.54,1.84,-1 if north else 1)
    elif kind in {"office","archive","store"}:
        if kind=="office":
            table(obj,cx,cy,z,min(1.75,x1-x0-.76),.77)
            workstation(obj,cx,cy,z+.77)
            seat(obj,cx,cy-.67,z)
            seat(obj,cx+.57,cy+.82,z,front=-1)
        else:
            for x in (cx-.87,cx+.87):
                cabinet(obj,x,cy-.94,z,1.22,.50,1.72)
        cabinet(obj,cx,wall_y,z,min(2.46,x1-x0-.73),.61,1.97,-1 if north else 1)
    elif kind=="lobby":
        # Wall furnishings leave the source-aligned portal and main circulation axis clear.
        for x in (x0+.38,x1-.38):
            box(obj,x,cy,z+.06,.37,1.74,.40,"fabric")
            table(obj,x,cy+.97,z,.42,.53,.59)
        box(obj,x1-.14,cy-1.34,z+.84,.085,.99,.96,"panelling")
    elif kind=="toilet":
        clear_depth=(y1-y0)*.32
        for x in (cx-.75,cx+.75):
            obj.lathe(x,wall_y,z_profiles(z,(.005,.18),(.13,.15),(.32,.205),(.41,.24),(.44,.24)),
                      "ceramic",19)
            box(obj,x,wall_y+(-.25 if not north else .26),z+.35,.39,.13,.30,"ceramic")
        box(obj,cx,wall_y,z+.04,.036,max(.73,clear_depth*.50),1.88,"panelling")
        wash(obj,cx,y0+1.3 if north else y1-1.38,z)
    if obj.faces:
        builder.emit(key+"-fitout",label,obj,"equipment" if kind in {"lab","optic","prep","teaching_lab","data"} else
                     "furniture",(PROGRAM,),"inferred",level,"obstacle",key)
    lamps=MeshBuffer()
    for i in (-1,1):
        box(lamps,cx+i*(x1-x0)*.22,cy,z+3.26,.57,1.17,.09,"light")
    builder.emit(key+"-lights",key+" suspended light panels",lamps,"light_fixture",
                 (PROGRAM,),"inferred",level)
