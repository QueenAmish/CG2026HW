"""以 309 号现场坐像和室内像为约束的网格雕塑。"""

from mathutils import Vector
from mathutils.bvhtree import BVHTree
import math
import bpy

from metric_geometry import MeshBuffer
from residence_dimensions import DOOR_X, L1, STATUE, STATUE_FACING
from residence_furnishings import place


HEAD_PROFILE = (
    (-.157,.043,.018,-.060),(-.08,.047,.022,-.067),(-.022,.040,.041,-.067),
    (.015,.047,.054,-.068),(.091,.062,.063,-.071),
    (.170,.066,.057,-.079),(.246,.071,.055,-.087),(.335,.077,.052,-.092),
    (.422,.082,.052,-.093),(.505,.083,.053,-.090),(.595,.079,.06,-.084),
    (.690,.079,.061,-.082),(.790,.070,.050,-.074),(.889,.060,.037,-.062),
    (.954,.042,.023,-.046),(.988,.021,.009,-.028),(1.,.002,-.006,-.013),
)
FACE_MAT = "stone"
CLOTH_MAT = "stone"


def sample(rows, t):
    if t < rows[0][0]:
        return rows[0][1:]
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        if a[0] <= t <= b[0]:
            p=rows[max(0,i-1)]
            q=rows[min(len(rows)-1,i+2)]
            dt=b[0]-a[0]
            s=(t-a[0])/dt
            m0=tuple((y-x)/(b[0]-p[0])*dt for x,y in zip(p[1:],b[1:]))
            m1=tuple((y-x)/(q[0]-a[0])*dt for x,y in zip(a[1:],q[1:]))
            return tuple((2*s**3-3*s**2+1)*v+(s**3-2*s**2+s)*d0+(-2*s**3+3*s**2)*w+
                         (s**3-s**2)*d1 for v,w,d0,d1 in zip(a[1:],b[1:],m0,m1))
    return rows[-1][1:]


def gauss(x, z, x0, z0, sx, sz):
    return math.exp(-((x-x0)/sx)**2-((z-z0)/sz)**2)


def surface(x, z, front=True):
    width, fore, back = sample(HEAD_PROFILE,z)
    span = math.sqrt(max(0.,1.-(x/max(width,.001))**2))
    mid = (fore+back)/2
    if not front:
        return mid-(fore-back)/2*span
    influence = min(1.,span*2.52)
    base = mid+(fore-back)/2*span
    value = .022*gauss(x,z,.001,.496,.015,.156)                  # nasal bridge
    value += .028*gauss(x,z,.001,.343,.016,.058)                 # tip and columella
    value += .0065*gauss(x,z,.003,.278,.008,.043)
    value += .0058*gauss(x,z,0.,.073,.045,.049)                  # firm chin plane
    value -= .0035*gauss(x,z,-.001,.136,.039,.025)                # mental fold
    value += .005*gauss(x,z,.000,.244,.043,.063)                  # muzzle
    value += .0034*gauss(x,z,-.003,.226,.043,.014)                # upper lip
    value += .0045*gauss(x,z,.001,.188,.035,.012)                 # rolled lower lip
    lip = .211 + .009*math.exp(-(x/.014)**2) - .019*(x/.043)**2
    value -= .0051*gauss(x,z,.001,lip,.0355,.0068)                # closed mouth
    value -= .004*gauss(x,z,.001,.249,.006,.025)
    for side in (-1, 1):
        xi=.039*side+.0014
        # Long brow ridge, deep eyes, high cheek and the small changes in the two sides.
        value += .012*gauss(x,z,xi-side*.006,.622+.43*(x-xi)*side,.029,.039)
        value -= .0087*gauss(x,z,xi,.536+.27*side*(x-xi),.024,.045)
        value -= .006*gauss(x,z,xi,.495,.027,.029)
        value += .012*gauss(x,z,side*.054,.427,.021,.065)
        value -= .006*gauss(x,z,side*.059,.307,.023,.068)
        value += .011*gauss(x,z,side*.0164,.299,.012,.035)
        value -= .0068*gauss(x,z,side*.0159,.277,.0074,.013)
        n_fold=side*(.024+(.313-z)*.31)
        value -= .0042*gauss(x,z,n_fold,.264,.0062,.071)
        value -= .0035*gauss(x,z,side*.034,.201,.009,.024)
        value -= .0015*gauss(x,z,xi+side*.007,.457+(x-xi)**2*8,.033,.012)
        lateral=(x-xi)/.0190
        if abs(lateral) < 1.08:
            fade=math.sqrt(max(0.,1.-(lateral/1.08)**2))
            eye_line=.549+side*.006+side*lateral*.012
            up=eye_line+.0315*fade
            down=eye_line-.020*fade
            value += fade*(.0041*math.exp(-((z-up)/.014)**2) + .0023*math.exp(-((z-down)/.010)**2))
            value -= fade*.0016*math.exp(-((z-(up+.019))/.009)**2)
            if down < z < up:
                aperture=(z-down)/(up-down)
                value += .0033*fade*math.sin(aperture*math.pi)
    for i,h in enumerate((.676,.732,.772)):
        t=h+.014*(abs(x)/.06)**2 + math.sin((x+.01)*62+i*.18)*.006
        value-=.0007*gauss(x,z,(-1)**i*.013,t,.043,.0068)
    return base+value*influence


def rings(mesh, positions, mat, caps=True, clockwise=True):
    n=len(positions[0])
    m=len(positions)
    vertices=[p for row in positions for p in row]
    faces=[(r*n+j,r*n+(j+1)%n,(r+1)*n+(j+1)%n,(r+1)*n+j) for r in range(m-1) for j in range(n)]
    if caps:
        faces.extend((tuple(range(n-1,-1,-1)),tuple(range((m-1)*n,m*n))))
    mesh.add(vertices,[tuple(reversed(face)) for face in faces] if clockwise else faces,mat,True)


def hairline(phi):
    a=abs(((phi+math.pi)%(2*math.pi))-math.pi)
    return sample(((0.,.851),(.52,.862),(.94,.852),(1.17,.733),(1.42,.645),
                   (1.77,.576),(2.45,.421),(math.pi,.432)),a)[0] + .028*math.sin(phi*1.92) + .009*math.sin(phi*5)


def head(relief=False):
    mesh=MeshBuffer()
    head_height=.246
    n=184

    def xyz(a,z,offset=0.):
        width,*_=sample(HEAD_PROFILE,z)
        x=width*math.sin(a)
        y=surface(x,z,math.cos(a)>=0)
        return (x+offset*math.sin(a)+.006*(z-.23), y+offset*math.cos(a)+.021*(z-.2), z*head_height)

    geom=[[xyz(j*math.tau/n,-.157+1.157*k/163) for j in range(n)] for k in range(164)]
    rings(mesh,geom,FACE_MAT)
    # Subtle sculpted irides and a low-contrast eye aperture share the head topology.
    for i,face in enumerate(mesh.faces[:-2]):
        x,y,z=(sum(mesh.vertices[k][d] for k in face)/4 for d in range(3))
        t=z/head_height
        if y < .019 or not .510<t<.585:
            continue
        x-=.006*(t-.23)
        sign=1 if x>0 else -1
        cx=.039*sign+.0014
        lateral=(x-cx)/.0190
        if abs(lateral)>=1.:
            continue
        fade=math.sqrt(1.-lateral*lateral)
        mid=.549+sign*.006+sign*lateral*.012
        if mid-.015*fade<t<mid+.025*fade:
            if math.hypot(x-cx+.0015,(t-mid)*head_height)<.0044:
                mesh.colors[i]="stone_dark"
            else:
                mesh.colors[i]="stone_light"
    # Face-fitting hair separated by a true, receding hair line and scalloped comb marks.
    hair=[]
    for i in range(29):
        t=i/28
        row=[]
        for j in range(n):
            a=math.tau*j/n
            h=hairline(a)
            z=h+(1-h)*t
            wave=max(0.,math.cos(39*a-15*z+.85*math.sin(a*2.11)))**2
            thickness=.001+.00185*math.sin(math.pi*t)**.64 + .00053*wave*math.sin(math.pi*t)
            row.append(xyz(a,z,thickness))
        hair.append(row)
    rings(mesh,hair,"stone",False)

    for sign in (-1,1):
        # Modelled ear bowl with lobule, rolled helix, and antihelix in profile.
        x=sign*.073
        yy=-.024
        zz=.113
        ear_border=[(x+sign*dx,yy+dy,zz+dz) for dx,dy,dz in (
                    (.001,.013,.032),(.009,.000,.039),(.015,-.014,.032),(.017,-.022,.015),
                    (.016,-.020,-.004),(.013,-.012,-.019),(.006,-.001,-.030),(.001,.010,-.024),
                    (.001,.017,-.005),(.004,.016,.017))]
        contour=[(i/len(ear_border),*p) for i,p in enumerate(ear_border+[ear_border[0]])]
        ear_border=[sample(contour,i/54) for i in range(54)]
        face=Vector((x+sign*.006,yy+.001,zz+.001))
        loops=[]
        for t,puff in ((.012,-.001),(.25,-.001),(.53,.0025),(.73,.0023),(.84,.0046),(.93,.0044),
                       (.995,.0028),(1.,-.0005),(.976,-.0043),(.88,-.0067),(.633,-.0088),(.22,-.011),(.01,-.012)):
            loops.append([face.lerp(Vector(v),t) + Vector((sign*(puff+.0016*(1-t)*math.sin(j*math.tau/54)),0,0))
                          for j,v in enumerate(ear_border)])
        rings(mesh,loops,FACE_MAT,True,clockwise=sign>0)
    return mesh


def mantle(relief=False):
    # Shoulders, arms and lounging stillness read as one long garment silhouette.
    m=MeshBuffer()
    if relief:
        profile=((.028,.207,.109,-.15),(.095,.228,.116,-.148),(.24,.222,.122,-.13),
                 (.394,.248,.144,-.119),(.535,.236,.131,-.102),(.589,.180,.096,-.084),
                 (.647,.092,.076,-.056),(.681,.058,.050,-.042))
    else:
        profile=((.098,.274,.251,-.167),(.181,.298,.275,-.235),(.315,.326,.296,-.257),
                 (.447,.331,.326,-.254),(.560,.299,.269,-.244),(.689,.246,.148,-.243),
                 (.805,.239,.101,-.248),(.918,.228,.086,-.228),(.986,.245,.083,-.232),
                 (1.041,.208,.056,-.182),(1.087,.112,.025,-.122),(1.125,.066,-.004,-.112),
                 (1.151,.047,-.005,-.101))
    verts=[]
    low,high=profile[0][0],profile[-1][0]
    for i in range(68):
        z=low+(high-low)*i/67
        width,a,b=sample(profile,z)
        row=[]
        for j in range(96):
            t=math.tau*j/96
            c,s=math.cos(t),math.sin(t)
            y=(a+b)/2+(a-b)*.5*c
            grain=(.0085*math.sin(t*12+2.5*z)+.0095*math.sin(t*7+7*z)+.0036*math.cos(t*19-11.2*z))
            depth=grain*(.85 if z<.43 else .23)
            if c>0:
                crease=abs(s-.11*math.sin(z*9))
                depth+=.032*math.exp(-((z-(.50-.137*crease**.65))/.080)**2)*min(1.,c*3)
                depth-=.024*math.exp(-((z-(.57-.109*abs(s+.11)))/.023)**2)*c
                depth+=.024*math.exp(-((z-(.671+.077*s))/.041)**2)*c
                depth-=.012*math.exp(-((z-(.699+.087*s))/.023)**2)*c
                depth+=.009*math.exp(-((z-(.815+.101*s))/.045)**2)*c
                depth-=.008*math.exp(-((z-(.795+.107*s))/.031)**2)*c
            fall=min(1.,(high-z)*7.5)
            x=width*s+depth*s*fall
            y+=depth*c*fall
            if i<6 and not relief:
                z_pos=z+.013*math.cos(t*3)*max(0,1-i/7)
            else:
                z_pos=z
            row.append((x,y,z_pos))
        verts.append(row)
    rings(m,verts,CLOTH_MAT)
    return m


def sleeve(mesh, control, widths, material=CLOTH_MAT):
    lines=[]
    trajectory=[(j/(len(control)-1),*p) for j,p in enumerate(control)]
    axes=[(j/(len(widths)-1),*p) for j,p in enumerate(widths)]
    for i in range(39):
        t=i/38
        p=Vector(sample(trajectory,t))
        before=Vector(sample(trajectory,max(0,t-.025)))
        after=Vector(sample(trajectory,min(1.,t+.025)))
        axis=(after-before).normalized()
        u=axis.cross(Vector((0,1,0))).normalized()
        v=axis.cross(u).normalized()
        sx,sy=sample(axes,t)
        section=[]
        for k in range(42):
            th=math.tau*k/42
            d=.0045*math.sin(th*6+t*12)*(.46+t*.54)+.0030*math.sin(th*3-17*t)
            section.append(p+(sx+d)*math.cos(th)*u+(sy+d)*math.sin(th)*v)
        lines.append(section)
    rings(mesh,lines,material,clockwise=False)
    sleeve_end=lines[-1]
    mesh.tube([*sleeve_end,sleeve_end[0]],.0043,CLOTH_MAT,n=10)


def unify(mesh, size, material=CLOTH_MAT):
    """Merge the supporting parts of clothing and hands into a continuous sculpted cast."""
    base=bpy.data.meshes.new("casting surface")
    base.from_pydata(mesh.vertices,[],mesh.faces)
    base.update()
    obj=bpy.data.objects.new("casting temporary",base)
    bpy.context.scene.collection.objects.link(obj)
    modifier=obj.modifiers.new("casting union","REMESH")
    modifier.mode="VOXEL"
    modifier.voxel_size=size
    modifier.use_smooth_shade=True
    deps=bpy.context.evaluated_depsgraph_get()
    processed=obj.evaluated_get(deps)
    converted=processed.to_mesh()
    result=MeshBuffer()
    result.add([tuple(v.co) for v in converted.vertices],[tuple(p.vertices) for p in converted.polygons],material,True)
    processed.to_mesh_clear()
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(base)
    return result


def hands(figure, relief=False):
    if relief:
        for sign,z in ((1,.224),(-1,.296)):
            x=.018*sign
            figure.cushion(x,.150,z-.060,z+.029,.116,.047,.025,FACE_MAT)
            for j in range(4):
                bx=x-.043+j*.022
                figure.tube([(bx,.156,z+.004),(bx+.012*sign,.184,z-.027),(bx+.013*sign,.194,z-.056),
                             (bx+.002*sign,.175,z-.067)],[.012,.012,.010,.006],FACE_MAT,n=13)
        return
    figure.cushion(.354,.207,.825,.938,.087,.101,.030,FACE_MAT)
    for j in range(4):
        z=.923-j*.021
        figure.tube([(.381,.219,z),(.397,.245,z+.006),(.391,.297,z-.004),(.369,.326,z-.009),
                     (.346,.311,z-.014)],[.0134,.014,.0134,.010,.006],FACE_MAT,n=13)
    figure.tube([(.316,.227,.878),(.316,.270,.912),(.334,.290,.929),(.355,.296,.916)],
                [.015,.016,.013,.008],FACE_MAT,n=15)
    figure.cushion(-.357,.189,.668,.741,.087,.121,.037,FACE_MAT)
    for j in range(4):
        x=-.391+j*.021
        figure.tube([(x,.202,.704),(x-.003,.252,.704),(x,.275,.677),(x+.003,.25,.663)],
                    [.013,.014,.012,.0065],FACE_MAT,n=13)
    figure.tube([(-.318,.158,.704),(-.309,.181,.687),(-.322,.229,.673),(-.342,.241,.670)],.0124,FACE_MAT,n=12)


def seated_man():
    geometry=mantle()
    sleeve(geometry,[(.139,-.107,.984),(.222,-.071,.945),(.286,-.052,.835),(.318,.018,.748),(.341,.117,.766),(.352,.215,.845)],
           [(.068,.069),(.091,.075),(.084,.078),(.061,.060)])
    sleeve(geometry,[(-.139,-.121,.983),(-.223,-.086,.947),(-.288,-.034,.851),(-.337,.059,.723),(-.356,.184,.705)],
           [(.071,.063),(.092,.076),(.077,.068),(.061,.054)])
    neck=(.013,-.053,1.161)
    geometry.lathe(neck[0],neck[1],[(1.091,.060),(1.123,.064),(1.141,.047),(1.174,.043),(1.215,.048)],FACE_MAT,42)
    geometry=unify(geometry,.0045)
    gloves=MeshBuffer()
    hands(gloves)
    geometry.merge(unify(gloves,.0029),lambda x,y,z:(x,y,z))
    cloth_surface=BVHTree.FromPolygons(geometry.vertices,geometry.faces)

    def on_cloth(x,z):
        p=cloth_surface.ray_cast(Vector((x,.46,z)),Vector((0,-1,0)),.84)[0]
        if p is None:
            raise ValueError((x,z))
        return (p.x,p.y+.0011,p.z)

    def attached_line(points,radius):
        path=[]
        for a,b in zip(points,points[1:]):
            for j in range(7):
                t=j/7
                path.append(on_cloth(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
        path.append(on_cloth(*points[-1]))
        geometry.tube(path,radius,CLOTH_MAT,n=10)

    attached_line([(-.027,1.128),(-.011,1.142),(.033,1.142),(.053,1.132)],.0038)
    attached_line([(.028,1.141),(.016,1.105),(-.043,1.065),(-.118,1.022),(-.164,.964),(-.165,.862)],.0035)
    for x,z in ((.011,1.105),(-.108,1.029),(-.162,.973)):
        attached_line([(x-.009,z),(x+.01,z)],.0041)
    a=math.radians(7)
    geometry.merge(head(),lambda x,y,z:(neck[0]+x+.012*z,neck[1]+math.cos(a)*y-math.sin(a)*z,
                                        neck[2]+math.sin(a)*y+math.cos(a)*z))
    for sign in (-1,1):
        x=sign*.223
        shoes=[(.008,.1,.2,.054),(.015,.072,.406,.079),(.035,.082,.407,.077),(.058,.09,.384,.070),
               (.075,.092,.335,.063),(.101,.10,.243,.062),(.141,.117,.234,.054),(.179,.127,.214,.048)]
        rings(geometry,[[(x+w*math.sin(t)*(1.-.18*(1-math.cos(t))/2), (lo+hi)/2+(hi-lo)*.5*math.cos(t), z)
                         for t in (math.tau*i/48 for i in range(48))] for z,lo,hi,w in shoes],FACE_MAT)
        geometry.tube([(x-.060,.295,.061),(x,.347,.070),(x+.06,.292,.064)],.0025,CLOTH_MAT,n=10)
    return geometry


def bronze_chair():
    m=MeshBuffer()
    for sign in (-1,1):
        x=sign*.355
        m.tube([(x,.248,.006),(x,.232,.28),(x,.223,.46),(x,.215,.605),
                (x,.176,.655),(x,.042,.664),(x,-.18,.69)], .034,"stone_dark",n=16)
        m.tube([(x*1.02,-.310,.006),(x,-.268,.275),(x,-.222,.463),
                (x*.92,-.272,.692),(x*.98,-.344,.936)],.031,"stone_dark",n=16)
        m.tube([(x,.205,.153),(x,-.266,.317)],.023,"stone",n=13)
        m.tube([(x,-.272,.144),(x,.213,.365)],.019,"stone",n=12)
        for i in range(30):
            z=.043+i*.018
            y=.245-(z-.043)*.032
            m.tube([(x+.035*math.cos(j*math.tau/13),y+.035*math.sin(j*math.tau/13),z+j*.00071)
                    for j in range(14)],.0033,"stone",n=6,caps=False)
    m.cushion(0,-.050,.397,.486,.755,.522,.082,"stone_dark")
    for z1,z2 in ((.420,.462),(.454,.496)):
        m.tube([(-.36,.249,z1),(-.33,-.254,z2),(.33,-.254,z2),(.36,.249,z1),(-.36,.249,z1)],
               .028,"stone",n=12)
    frame=[(-.318,-.220,.423),(-.354,-.261,.604),(-.425,-.322,.826),(-.435,-.369,.949),
           (-.361,-.391,1.025),(-.25,-.408,1.057),(0,-.429,1.072),(.246,-.410,1.057),
           (.368,-.391,1.025),(.434,-.372,.947),(.423,-.318,.817),(.357,-.260,.601),(.318,-.216,.424)]
    m.tube(frame,.029,"stone_dark",n=16)
    for i in range(43):
        t=(i+.5)/43*2-1
        width=.396
        z_end=1.060-.13*abs(t)**3
        m.tube([(t*.31,-.217,.431),(t*.359,-.270,.657),(t*width,-.332,.813),
                (t*width*.976,-.423+.057*abs(t),z_end)],.0079,"stone",n=8)
    for j in range(29):
        h=.434+j*.021
        edge=.318+.113*math.exp(-((h-.926)/.283)**2)
        depth=-.215-(h-.43)*.322
        m.tube([(edge*(i/42*2-1),depth+.024*(i/42*2-1)**2+.0041*math.sin(i*math.pi+j*math.pi),h)
                for i in range(43)],.0058,"stone_light" if j%3 else "stone",n=7,caps=False)
    return m


def outdoor(builder, surface):
    # A thin flush plate plus truly separate support and artefact meshes allow ray readback.
    z=surface+.011
    origin=(*STATUE,z)
    obs=("CY-01","CY-03","CY-09","CY-10","CY-11","CY-12")
    angle=STATUE_FACING
    a,b=math.cos(angle),math.sin(angle)

    def emit(key,label,m,role,offset=0,walk="obstacle"):
        o=MeshBuffer()
        o.merge(m,lambda x,y,v:(origin[0]+a*x-b*y,origin[1]+b*x+a*y,origin[2]+offset+v))
        return builder.emit(key,label,o,role,obs,"photo_estimated",walk=walk,group="北草坪纪念像")

    pedestal=MeshBuffer()
    pedestal.cushion(0,.020,-.009,.036,1.218,1.104,.036,"stone_dark")
    emit("OUTDOOR-STATUE-BASE","铜像下贴地薄底板",pedestal,"pedestal",walk="support")
    emit("OUTDOOR-STATUE-FIGURE","陈寅恪北草坪全身坐像",seated_man(),"exhibit",.029)
    emit("OUTDOOR-STATUE-FURNITURE","坐像所用藤椅的腿、斜撑与编织座背",bronze_chair(),"furniture",.029)
    staff=MeshBuffer()
    points=[(.360,.303,.008),(.359,.301,.50),(.358,.302,.841)]
    for i in range(28):
        ang=i*math.pi/27
        points.append((.318+.041*math.cos(ang),.302-.014*math.sin(ang),.914+.074*math.sin(ang)))
    staff.tube(points,.0145,"stone_dark",n=16)
    staff.tube([(.360,.303,.007),(.36,.303,.034)],.016,"stone_dark",n=17)
    emit("OUTDOOR-STATUE-CANE","右手持实弯柄手杖",staff,"equipment",.029)
    plate=MeshBuffer()
    for x in (-.906,-.632):
        plate.tube([(x,.093,-.022),(x,.169,.272)],.021,"post",n=10)
    plate.box(-1.007,-.555,-.009,.30,.249,.282,"frame",matrix=lambda x,y,z:(x,y,z-.244*y))
    plate.box(-.973,-.592,.017,.264,.277,.285,"ivory",matrix=lambda x,y,z:(x,y,z-.244*y))
    emit("OUTDOOR-STATUE-LABEL","铜像旁低斜说明牌",plate,"equipment")


def indoor(builder):
    foot=MeshBuffer()
    foot.cushion(0,0,-.006,.129,.621,.519,.036,"stone_dark")
    foot.box(-.266,.266,-.206,.206,.111,.950,"stone_dark")
    foot.cushion(0,0,.92,.99,.582,.467,.038,"stone")
    x,y=3.82,-1.566
    rec=("CY-02","CY-03","CY-09","CY-13","CY-14")
    place(builder,"L1-HALL","INDOOR-BUST-BASE","室内半身像方座柱",foot,x,y,evidence=rec,role="pedestal",walk="both")
    figure=mantle(relief=True)
    sleeve(figure,[(-.191,-.004,.552),(-.218,.015,.424),(-.176,.067,.301),(-.112,.142,.231),(-.022,.152,.236)],
           [(.081,.068),(.075,.064),(.054,.055),(.051,.048)])
    sleeve(figure,[(.195,-.013,.552),(.220,.014,.430),(.185,.064,.306),(.105,.148,.266),(.005,.169,.272)],
           [(.078,.071),(.067,.065),(.054,.052),(.051,.044)])
    hands(figure,True)
    figure.lathe(.006,.022,[(.632,.052),(.673,.056),(.700,.038),(.743,.047)],FACE_MAT,38)
    figure=unify(figure,.0039)
    figure.merge(head(True),lambda a,b,c:(.006+a*.88,.027+b*.88,.715+c*.884))
    figure.cushion(0,.010,.008,.103,.476,.354,.058,"stone")
    place(builder,"L1-HALL","INDOOR-BUST-FIGURE","正厅半身像·合手长袍",figure,x,y,z=L1+.984,
          evidence=rec,role="exhibit")
    for j,cx in enumerate((x-.74,x+.74)):
        deco=MeshBuffer()
        deco.lathe(0,0,[(0,.108),(.084,.131),(.19,.178),(.211,.169),(.219,.131),(.194,.103)],"stone",22)
        for i in range(12):
            a=math.tau*i/12
            t=.09+.014*(i%5)
            deco.tube([(0.,0.,.178),(t*.57*math.cos(a),t*.57*math.sin(a),.327),
                       (t*math.cos(a),t*math.sin(a),.445+.024*(i%5))],.0055,"post",n=7)
            deco.cushion(t*math.cos(a),t*math.sin(a),.424+.024*(i%5),.464+.024*(i%5),.053,.049,.017,"ivory")
        place(builder,"L1-HALL",f"INDOOR-BUST-FLOWERS-{j}","像前供陈盆栽与展陈花器",deco,cx,y+.08,
              evidence=rec,role="exhibit")
