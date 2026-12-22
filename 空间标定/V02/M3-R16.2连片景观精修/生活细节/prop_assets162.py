"""Campus furniture, bicycles and indoor items built as editable shells."""

from math import cos, radians, sin, tau
from random import Random

from mathutils import Matrix, Vector

from prop_mesh162 import Mesh


UPRIGHT = Matrix.Rotation(radians(90), 3, 'X')
WHEEL = Matrix.Rotation(radians(90), 3, 'X')


def yaw(degrees):
    return Matrix.Rotation(radians(degrees), 3, 'Z')


def pin(mesh, x, y, z, radius=.010, thickness=.003, vertical=True):
    rot = None if vertical else UPRIGHT
    mesh.lathe([(0., radius*.90), (.001, radius), (thickness, radius*.86)],
               "screw", (x,y,z), 12, .42, rotation=rot)
    r = radius * .44
    if vertical:
        mesh.box((x,y,z+thickness+.00016), (.0018,2*r,.0004), "black", .00010)
    else:
        mesh.box((x,y-thickness-.00016,z), (2*r,.0004,.00165), "black", .00010)


def bench(g, p):
    for sign in (-1, 1):
        x = sign*.575
        g.box((x, .0, .045), (.269,.544,.096), "stone_edge", .026, .18)
        g.box((x, .009, .201), (.238,.478,.261), "granite", .025)
        g.box((x, .012, .334), (.253,.497,.044), "granite", .011)
        g.box((x, .026, .365), (.127,.483,.025), "black", .006)
        g.tube([(x, .176, .339), (x, .240, .434), (x, .272, .591), (x, .299, .765)],
               [.028,.026,.025,.020], "black", 14, .09)
    g.box((0., .099, .346), (1.27,.035,.075), "black", .006)
    woods = ("wood_c", "wood_a", "wood_b", "wood_a", "wood_c")
    for j, code in enumerate(woods):
        v = -.206 + .104*j
        g.box((0., v, .404-.002*j), (1.718,.093,.061), code, .010, .19 + .039*min(j, 4-j), corners=5)
        for x in (-.575,.575):
            pin(g,x,v,.4346-.002*j,.009,.002)
    lean = Matrix.Rotation(radians(-10), 3, 'X')
    for j, code in enumerate(("wood_a", "wood_c", "wood_b")):
        z = .566+.104*j
        v = .247+(z-.566)*.178
        g.box((0., v, z), (1.718,.039,.090), code, .009, .102, lean, 5)
        for x in (-.575,.575):
            pin(g,x,v-.021,z,.0075,.002,False)


def bin_double(g, p):
    # Separately flanged cupboards and a rain cap over two actual drop holes.
    g.box((0.,0.,.039),(.775,.451,.084),"black",.013,.13)
    cover = p.get("color", "green")
    for j, x in enumerate((-.198,.198)):
        face = cover if j==0 else "black"
        g.box((x, .195, .474), (.381,.026,.828), face,.006)
        for side in (-1, 1):
            g.box((x+side*.175, .009, .476), (.026,.392,.843), face,.006)
        g.box((x, .087, .110), (.327,.322,.046), "black",.008,.17)
        g.box((x,-.190,.407),(.344,.025,.671),face,.006)
        g.box((x,-.194,.704),(.338,.018,.013),"black",.004,.11)
        for side in (-1,1):
            g.box((x+side*.143,-.194,.815),(.075,.023,.168),face,.006,.13)
        g.box((x,-.190,.890),(.371,.028,.031),face,.005,.24)
        g.box((x,-.160,.759),(.254,.071,.017),"black",.005,.66)
        for side in (-1,1):
            g.box((x+side*.108,-.139,.808),(.012,.110,.104),"black",.005,.32)
        g.box((x,-.070,.746),(.243,.029,.023),"zinc",.003,.52)
        # The liner remains visible behind the mouth. No face spans the opening.
        g.box((x,.116,.548),(.287,.018,.333),"bag",.004,.08)
        for n in range(9):
            g.tube([(x-.127+n*.031,.105,.401), (x-.124+n*.031,.102,.547),
                    (x-.132+n*.031,.096,.719)], [.002,.0025,.003], "bag",5)
        for z in (.181,.589):
            g.box((x+.147,-.212,z),(.031,.020,.037), "black",.003)
            pin(g,x+.147,-.222,z,.004,.0013,False)
        g.box((x-.119,-.213,.625),(.068,.025,.024),"black",.003,.65)
        g.text(("可回收物","其他垃圾")[j],(x,-.204,.527),.027,.165,"label",UPRIGHT)
        g.text(("RECYCLABLES","RESIDUAL WASTE")[j],(x,-.204,.478),.014,.161,"label",UPRIGHT)
        for xx in (x-.108,x+.108):
            pin(g,xx,-.204,.097,.005,.0014,False)
    g.box((0., .012, .926), (.801,.467,.047), cover,.019,.16,corners=5)
    g.box((0., -.216, .910), (.788,.016,.018), "black",.006,.07)


def campus_marker(g, p):
    w = .55
    # Detachable two-leg sign with rounded face and rear screw sockets.
    for x in (-.191,.191):
        g.box((x,.016,.015),(.116,.158,.030),"brown",.008,.24)
        g.box((x,.029,.516),(.040,.041,1.027),"brown",.005,.13)
        for v in (-.031,.063):
            pin(g,x,v,.031,.008,.003)
    g.box((0.,.012,.893),(w,.045,.368),"brown",.014,.09,corners=5)
    g.box((0.,-.012,.893),(w-.026,.006,.342),"green",.009,.08,corners=5)
    g.box((0.,-.016,1.048),(w-.034,.003,.014),"zinc",.001,.18)
    g.text(p.get("title","同舟轩"),(0.,-.016,.952),.100,.370,"label",UPRIGHT)
    g.text(p.get("subtitle","校友之家"),(0.,-.016,.850),.036,.300,"label",UPRIGHT)
    g.text(p.get("caption","371"),(0.,-.016,.780),.025,.276,"label",UPRIGHT)
    for x in (-.228,.228):
        pin(g,x,-.016,.751,.0049,.0017,False)


def compact_rack(g, p):
    for x in (-.54,.54):
        g.box((x,0.,.034),(.062,.729,.068),"zinc",.008,.29)
        for y in (-.302,.302):
            g.box((x,y,.010),(.120,.091,.021),"black",.003,.12)
            pin(g,x-.041,y,.022,.010,.003)
            pin(g,x+.041,y,.022,.010,.003)
    for y in (-.24,.24):
        g.box((0.,y,.121),(1.252,.046,.045),"zinc",.004,.25)
        for x in (-.54,.54):
            g.box((x,y,.075),(.058,.047,.068),"zinc",.004,.25)
            pin(g,x,y,.141)
    for x in (-.40,.0,.40):
        for side in (-1,1):
            v = x + side*.046
            g.tube([(v,-.24,.134), (v,-.229,.262), (v,-.143,.370),(v,.008,.398),
                    (v,.145,.354),(v,.203,.269),(v,.240,.132)],.016,"zinc",11,.34)


def bicycle(g, p):
    lightweight = p.get("variant", "diamond") == "diamond"
    color = "blue_paint" if lightweight else "cream_paint"
    back, front = -.54,.54
    radius = .320 if lightweight else .308
    tire = .020 if lightweight else .026
    hub = radius + tire
    # A wheel is rim, bead, tyre, hub, axle, two spoke flanges and spoke nipples.
    for x in (back,front):
        count = 72
        rim_line = [(x+radius*cos(tau*j/count),0.,hub+radius*sin(tau*j/count)) for j in range(count)]
        g.tube(rim_line,tire,"rubber",12,.09,True)
        inset = radius - tire*.82
        for side in (-1,1):
            line = [(x+inset*cos(tau*j/count),.012*side,hub+inset*sin(tau*j/count)) for j in range(count)]
            g.tube(line,.009,"zinc",8,.38,True)
        g.tube([(x,-.059,hub),(x,.059,hub)],.020,"black",14,.15)
        for side in (-1,1):
            g.tube([(x,side*.038,hub),(x,side*.063,hub)],.024,"zinc",14,.17)
            for j in range(14):
                a = tau*(j+.28*side)/14.
                t = a + .21*side*(-1)**j
                shoulder = (x+.019*cos(t), side*.042, hub+.019*sin(t))
                spoke = (x+(inset-.006)*cos(a),side*.012,hub+(inset-.006)*sin(a))
                nipple = (x+(inset-.015)*cos(a),side*.012,hub+(inset-.015)*sin(a))
                g.tube([shoulder,spoke],.00125,"zinc",5,.10)
                g.tube([nipple,spoke],.0021,"screw",6,.08)
            g.tube([(x,side*.059,hub),(x,side*.073,hub)],.012,"screw",8,.53)
    crank = (-.115,0.,.285)
    seat_joint = (-.248,0.,.752 if lightweight else .711)
    neck_bot, neck_top = (.331,0.,.685),(.292,0.,.825 if lightweight else .847)
    g.tube([crank,seat_joint], [.022,.019],color,15,.13)
    g.tube([crank,(.091,0.,.440),neck_bot], [.020,.025,.022],color,16,.12)
    top_tube = ([seat_joint, neck_top] if lightweight else
                [(-.158,0.,.435),(.021,0.,.495),(.168,0.,.551),(.288,0.,.703)])
    g.tube(top_tube,[.019]*len(top_tube),color,14,.10)
    g.tube([neck_bot,neck_top],[.029,.026],color,16,.07)
    for side in (-1.,1.):
        g.tube([(back,side*.062,hub),(-.303,side*.053,.324),(-.119,side*.026,.289)],
               [.014,.013,.016],color,11,.12)
        g.tube([(back,side*.062,hub),(-.339,side*.054,.552),seat_joint],
               [.011,.013,.013],color,11,.10)
        g.tube([(front,side*.061,hub),(.485,side*.061,.443),(.358,side*.039,.648),neck_bot],
               [.013,.013,.017,.021],color,13,.11)
    g.tube([seat_joint,(-.277,0.,.860 if lightweight else .840)], .015,"zinc",14,.38)
    g.box((-.273,0.,.874 if lightweight else .854),(.193,.128,.032),"rubber",.020,.43,yaw(-1.3),5)
    g.box((-.220,0.,.879 if lightweight else .859),(.147,.080,.026),"rubber",.013,.38,yaw(-1.3),5)
    g.tube([neck_top,(.252,0.,.916 if lightweight else .972),(.315,0.,.924 if lightweight else .987)],
           [.017,.016,.012],"zinc",12,.46)
    for side in (-1.,1.):
        bar_z = (.924 if lightweight else .987)
        bar_x = .315
        g.tube([(bar_x,0.,bar_z),(bar_x+.007,side*.142,bar_z+.019),
                (bar_x-.029,side*.219,bar_z+.017),(bar_x-.062,side*.272,bar_z+.006)],
               .012,"zinc",12,.46)
        g.tube([(bar_x-.028,side*.202,bar_z+.017),(bar_x-.074,side*.306,bar_z+.006)],
               [.020,.018],"rubber",13,.49)
        for j in range(7):
            q = j/7.
            px,py,pz=bar_x-.031-q*.038,side*(.212+q*.088),bar_z+.017-q*.010
            g.tube([(px-.001,py,pz),(px-.004,py+side*.005,pz)],.0195,"pad",10,.43)
        g.tube([(bar_x-.006,side*.194,bar_z+.013),(bar_x+.033,side*.225,bar_z+.006),
                (bar_x+.018,side*.281,bar_z-.009)], .005,"black",8,.61)
        g.tube([(bar_x-.007,side*.212,bar_z+.015),(bar_x-.066,side*.114,bar_z-.067),
                (.286,side*.026,.792),(.379,side*.018,.678),(.411,side*.039,.624)],
               .0024,"black",7)
    # Crank, toothed chainring and tensioned chain are modelled on the drive side.
    g.tube([(-.118,-.092,.285),(-.118,.098,.285)],.020,"zinc",15,.46)
    g.lathe([(-.006,.068), (.006,.068)],"zinc",(-.118,.073,.285),48,.22,rotation=WHEEL)
    g.lathe([(-.005,.028),(.005,.028)],"black",(back,.073,hub),28,.22,rotation=WHEEL)
    for j in range(40):
        a = tau*j/40
        g.box((-.118+.070*cos(a),.073,.285+.070*sin(a)),(.008,.009,.005),"zinc",.0012,.42)
    chain = [(back-.017,.076,hub+.018),(-.127,.076,.353),(-.077,.076,.343),
             (-.050,.076,.306),(-.060,.076,.243),(-.111,.076,.214),(-.167,.076,.241),
             (back-.027,.076,hub-.025)]
    g.tube(chain,.0035,"black",8,.28,True)
    phase = .51 if lightweight else -1.07
    for side in (-1.,1.):
        foot = (-.118+side*.127*cos(phase),side*.117,.285+side*.127*sin(phase))
        g.tube([(-.118,side*.083,.285),foot],.013,"zinc",9,.42)
        g.box((foot[0],side*.156,foot[2]),(.102,.082,.021),"rubber",.006,.44)
        g.box((foot[0]-.046,side*.156,foot[2]),(.009,.062,.013),"ochre",.001,.07)
    if not lightweight:
        for x in (back,front):
            curve=[(x+(hub+.024)*cos(j*.104),0.,hub+(hub+.024)*sin(j*.104))
                   for j in range(31)]
            g.tube(curve,.024,color,12,.10)
            g.tube([(x,.064,hub),(x-.237,.028,hub+.238)],.0034,"zinc",7,.22)
        for n in (-.042,0.,.042):
            g.tube([(-.786,n,.717),(-.297,n,.717)],.007,"black",8,.27)
        for side in (-1.,1.):
            g.tube([(back,side*.061,hub),(-.690,side*.060,.705),(-.312,side*.057,.714)],
                   .008,"black",8,.19)
    g.box((-.800,0.,.628 if lightweight else .708),(.039,.064,.040),"reflector",.008,.11)
    g.box((.352,0.,.839 if lightweight else .962),(.055,.064,.040),"black",.007,.13)
    g.box((.381,0.,.839 if lightweight else .962),(.008,.048,.025),"label",.005,.18)
    # Folding stand also has a rubber tip contact, independent of both tyres.
    support = p.get("stand_side", -1.)
    g.tube([(-.295,support*.043,.304),(-.306,support*.111,.244),(-.362,support*.23,.011)],
           [.011,.009,.008],"black",10,.37)
    g.box((-.362,support*.23,.012),(.041,.025,.025),"pad",.004,.19)


def keyboard(g, z, scale):
    for row, n in enumerate((12,12,11,9)):
        for col in range(n):
            x = ((col-(n-1)*.5)*.0222 + .0045*(row%2))*scale
            g.box((x,(-.018+.0229*row)*scale,z),(.017*scale,.017*scale,.0033),"black",.0012,.20)
    g.box((0.,-.047*scale,z),(.114*scale,.015*scale,.0033),"black",.0016,.14)


def laptop(g, p):
    g.box((0.,0.,.013),(.342,.239,.025),"black",.009,.18,corners=6)
    g.box((0.,.001,.026),(.333,.228,.009),"zinc",.005,.19)
    g.box((0.,.020,.0308),(.293,.098,.0018),"black",.003,.15)
    keyboard(g,.032,1.)
    g.box((0.,-.074,.0305),(.100,.044,.0019),"black",.003,.36)
    for x in (-.117,.117):
        g.tube([(x-.033,.101,.027),(x+.033,.101,.027)],.008,"black",10,.24)
    angle = Matrix.Rotation(radians(-103),3,'X')
    hinge = Vector((0.,.101,.028))
    # Local display is normal to the camera side. Screen is visibly recessed in the lid.
    center = hinge + angle @ Vector((0.,-.105,0.))
    g.box(center,(.344,.218,.012),"black",.007,.11,angle)
    g.box(center + angle @ Vector((0.,.004,-.0067)),(.317,.188,.0020),"screen",.003,.02,angle)
    g.box(center + angle @ Vector((0.,-.103,-.0069)),(.025,.0027,.0017),"zinc",.0005,.06,angle)
    for x in (-.116,.116):
        g.box((x,-.095,.0015),(.053,.011,.004),"pad",.001,.19)


def closed_book(g, size, cover, with_title=None):
    w, d, h = size
    g.box((0.,0.,.0018),(w,d,.0037), cover,.0014,.21)
    g.box((.003,0.,h*.48),(w-.010,d-.008,h-.006),"paper_edge",.0013,.05)
    g.box((0.,0.,h-.003),(w,d,.006),cover,.0012,.21)
    g.box((-w/2.+.0022,0.,h*.50),(.012,d,h),cover,.0041,.31)
    g.box((-w/2.+.012,0.,h-.0002),(.002,d-.005,.0011), "black",.0003,.44)
    for y in (-d*.29,d*.31):
        g.box((-w/2.-.004,y,h*.52),(.0018,.013,h*.81),"zinc",.0007,.09)
    if with_title:
        g.text(with_title,(.008,.040,h+.0008),.017,w-.035,"label")


def books(g, p):
    stack = p.get("variant", "campus")
    if stack == "folio":
        a = Mesh()
        closed_book(a,(.228,.300,.029),"linen","MEETING")
        g.join(a,(.001,-.019,0.),yaw(-3.8))
        for j in range(7):
            g.box((.017-.0015*j,.020-.003*j,.0301+j*.0007),(.180,.249,.00055),
                  "paper" if j%2 else "paper_edge",.0002,rotation=yaw(6-j*1.3))
        g.text(p.get("title", "AGENDA"),(.015,.099,.0368),.017,.161,"ink",yaw(-2.0))
        for j in range(8):
            w = (.136,.112,.143,.121,.143,.085,.144,.070)[j]
            g.box((.010+w*.15,.061-.012*j,.0355),(w,.0008,.00022),"rule",.00006,rotation=yaw(-2.0))
    else:
        rng = Random(p.get("seed",63))
        items = [("blue",.174,.240,.026,"ECONOMICS"),("red",.155,.215,.025,"NOTES"),
                 ("book_green",.143,.198,.014,""),("ochre",.157,.221,.011,"READINGS")]
        if stack == "program":
            items = [("book_green",.151,.230,.012,"PROGRAM"),("linen",.145,.217,.009,""),
                     ("red",.146,.192,.014,"PROGRAM")]
        if stack == "return":
            items = [("book_green",.153,.224,.033,"READINGS"),("blue",.167,.220,.016,"NOTES"),
                     ("ochre",.135,.190,.023,"")]
        h = 0.
        for i,(cover,w,d,z,title) in enumerate(items):
            sub = Mesh()
            closed_book(sub,(w,d,z),cover,title if i==len(items)-1 else None)
            g.join(sub,(rng.uniform(-.016,.02),rng.uniform(-.015,.016),h),yaw(rng.uniform(-10,8)))
            h += z + .00025


def notebook(g, p):
    # A curved, thickness-bearing book block. Inset pages bend towards the sewn binding.
    w, d = .148,.218
    g.box((0.,0.,.0017),(w*2+.014,d+.010,.0036),p.get("cover","blue"),.002,.21)
    g.tube([(0.,-d*.51,.002),(0.,d*.51,.002)], .0043, "black",12,.40)

    def page_z(x, y):
        u = abs(x)/w
        return .006+.022*(1.-u)**3 + .003*u + .009*u**7 + .005*(y/d+.5)**3*u**4

    for sign in (-1.,1.):
        count = 14
        xs = [sign * w*j/count for j in range(count+1)]
        front = [(x,-d*.5+.0045*abs(x/w)**7) for x in xs]
        back = [(x,d*.5-.0030*abs(x/w)**4) for x in xs]
        points = front + back
        verts = [(x,y,z) for top in (False,True) for x,y in points
                 for z in (page_z(x,y) if top else .0034,)]
        n=count+1
        faces = [(j, j+n, j+n+1, j+1) for j in range(count)]
        faces += [(j+2*n,j+2*n+1,j+3*n+1,j+3*n) for j in range(count)]
        faces += [(j,j+1,j+2*n+1,j+2*n) for j in range(count)]
        faces += [(j+1+n,j+n,j+3*n,j+3*n+1) for j in range(count)]
        faces += [(n,0,2*n,3*n),(count,count+n,count+3*n,count+2*n)]
        if sign<0:
            faces = [f[::-1] for f in faces]
        g.add(verts,faces,"paper_edge",.14,True)
        for j in range(count):
            outline = [points[i] for i in (j,j+1,j+n+1,j+n)]
            if sign<0:
                outline.reverse()
            g.add([(x,y,page_z(x,y)+.00035) for x,y in outline],[(0,1,2,3)],"paper",.07,True)
        for j in range(13):
            y = -.087+j*.0121
            x = [sign*(.028 + (.102 if sign<0 or j%3 else .083)*i/10.) for i in range(11)]
            part=[(q,y,page_z(q,y)+.00055) for q in x]
            g.tube(part,.00038,"rule",5)
        for j in range(8):
            z=.0049+j*.00037
            g.tube([(sign*(w+.00013),-d*.49,z),(sign*(w+.00013),d*.49,z)],.00013,"paper",5,.18)
    g.tube([(-.005,-.110,.0035),(-.005,-.129,.0041),(.018,-.139,.0024)],
           .0019,"red",8,.18)
    # A pen placed clear of the curled page, with nib and a metal clip.
    pen_x = .178
    g.tube([(pen_x,-.058,.006),(pen_x-.016,.063,.006)],.0054,"ink",12,.34)
    g.tube([(pen_x-.016,.063,.006),(pen_x-.0174,.073,.006)], [.0048,.0010],"zinc",12,.31)
    g.tube([(pen_x,-.053,.011),(pen_x-.004,-.020,.011)],.0013,"zinc",7,.36)


def lectern_papers(g, p):
    for j in range(9):
        shift = .0011*j
        g.box((shift,-shift,.00055+j*.00068),(.205,.288,.00062),
              "paper_edge" if j%3==1 else "paper",.00018,rotation=yaw(-.5*j))
    rotation = yaw(-4.)
    g.text(p.get("title", "LECTURE NOTES"),(.012,.099,.0078),.016,.163,"ink",rotation)
    for j, w in enumerate((.142,.115,.145,.144,.125,.094,.103,.144,.080)):
        g.box((-.009-(.143-w)*.5,.065-j*.013,.0068),(w,.0007,.00018),
              "rule",.00007,rotation=rotation)
    g.tube([(.087,-.063,.011),(.095,.046,.011)],.0037,"black",10,.34)
    g.tube([(.095,.046,.011),(.0955,.058,.011)],[.0037,.00085],"screw",9,.32)


def agenda_clip(g, p):
    # Cover and inset label, as a closed portfolio rather than another set of glasses and pads.
    g.box((0.,.0,.006),(.237,.311,.013),p.get("cover","book_green"),.005,.24)
    g.box((-.103,0.,.008),(.009,.295,.009),"black",.003,.31)
    g.box((.013,.029,.0125),(.127,.093,.002),"paper",.001,.09)
    g.text(p.get("title","会议资料"),(.013,.031,.0140),.031,.117,"ink")
    g.box((.0,-.100,.0128),(.148,.022,.005),"black",.004,.42)


def brochure(g, p):
    w, d = .249,.156
    for x in (-.102,.102):
        g.box((x,-.005,.006),(.040,.145,.012),"pad",.003,.18)
    g.box((0.,0.,.013),(w,d,.016),"oak",.006,.20)
    g.box((0.,-.067,.026),(w,.013,.023),"oak",.004,.37)
    g.box((0.,.063,.074),(w,.012,.120),"oak",.004,.20)
    for x in (-.118,.118):
        g.tube([(x,-.067,.027),(x,.059,.123)],.005,"zinc",10,.33)
    tilted = Matrix.Rotation(radians(38),3,'X')
    for j in range(7):
        z = .086-.0028*j
        g.box((.0018*j,.016-.0034*j,z),(.199,.125,.0016),
              "paper" if j%2 else "paper_edge",.0006,rotation=tilted)
    heading = Vector((0., .016, .086)) + tilted @ Vector((.0,.024,.0015))
    g.text(p.get("title","伍沾德堂"),heading,.059,.162,"ink",tilted)
    sub = Vector((0., .016, .086)) + tilted @ Vector((.0,-.023,.0015))
    g.text(p.get("caption","VISITOR INFORMATION"),sub,.014,.168,"ink",tilted)


def info_stand(g, p):
    compact = p.get("variant", "lobby") == "lobby"
    span = .44 if compact else .57
    depth = .303 if compact else .323
    z = 1.088 if compact else 1.158
    height = .323 if compact else .413
    g.box((0.,0.,.025),(span,depth,.052),"black",.013,.23)
    for x in (-span*.31,span*.31):
        g.box((x,.043,.469),(.035,.039,.913),"zinc",.004,.25)
        g.box((x,.04,.043),(.081,.067,.017),"black",.004,.25)
        pin(g,x,.063,.053,.007,.002)
    g.box((0.,.033,z),(span,.038,height),"black",.011,.09)
    g.box((0.,.011,z),(span-.023,.006,height-.024),"label",.002,.08)
    g.box((0.,.007,z+height*.37),(span-.065,.0030,height*.068),"red",.001,.07)
    g.text(p.get("title","活动导览"),(0.,.007,z+.035),.083,span-.056,"ink",UPRIGHT)
    g.text(p.get("caption","PROGRAMME"),(0.,.007,z-.085),.026,span-.046,"ink",UPRIGHT)
    for x in (-span*.43,span*.43):
        pin(g,x,.007,z+height*.415,.004,.0013,False)
        pin(g,x,.007,z-height*.415,.004,.0013,False)


def book_cart(g, p):
    for x in (-.302,.302):
        for y in (-.150,.150):
            g.lathe([(-.015,.044),(.015,.044)],"rubber", (x,y,.044),21,.22,
                   rotation=Matrix.Rotation(radians(90),3,'Y'))
            g.tube([(x-.023,y,.034),(x-.023,y,.073),(x,y,.106),(x+.023,y,.073),
                    (x+.023,y,.034)],.008,"zinc",9,.3)
            g.box((x,y,.102),(.097,.052,.024),"black",.005,.19)
            pin(g,x,y,.115,.010,.0026)
            g.tube([(x,y,.108),(x,y,.855)],.016,"green",13,.13)
    for j, z in enumerate((.292,.650)):
        g.box((0.,0.,z),(.673,.345,.034),"oak",.007,.19)
        g.box((0.,.153,z+.061),(.674,.021,.122),"green",.006,.14)
        g.box((0.,-.167,z+.031),(.674,.016,.059),"green",.004,.22)
        for x in (-.31,.31):
            g.box((x,0.,z+.071),(.027,.330,.140),"green",.009,.12)
        if j==0:
            b = Mesh()
            books(b,{"variant":"return", "seed":131})
            g.join(b,(-.120,-.018,z+.018),yaw(-5.))
        else:
            for n in range(5):
                b = Mesh()
                cover = ("ochre","blue","book_green","red","linen")[n]
                closed_book(b,(.104+n*.008,.137+n*.004,.011+n%3*.007),cover)
                turn = Matrix.Rotation(radians(85),3,'Y') @ yaw(2*n)
                low = min((turn @ Vector(corner)).z for corner in b.vertices)
                g.join(b,(-.212+.064*n,.021,z+.017-low),turn)
    g.tube([(-.302,-.150,.802),(-.350,-.183,.873),(-.356,-.161,.886),
            (-.356,.156,.886),(-.350,.183,.874),(-.302,.150,.808)],.015,"black",13,.43)
    g.box((0.,-.176,.678),(.217,.005,.041),"label",.003,.08)
    g.text("图书周转",(0.,-.180,.678),.034,.164,"ink",UPRIGHT)


BUILDERS = {
    "bench": bench, "bin": bin_double, "marker": campus_marker, "rack": compact_rack,
    "bicycle": bicycle, "laptop": laptop, "books": books, "notebook": notebook,
    "papers": lectern_papers, "portfolio": agenda_clip, "brochure": brochure,
    "stand": info_stand, "cart": book_cart,
}


CONTACTS = {
    "bench": ((-.575,-.153),(-.575,.153),(.575,-.153),(.575,.153)),
    "bin": ((-.306,-.145),(-.306,.145),(.306,-.145),(.306,.145),(0.,0.)),
    "marker": ((-.191,-.025),(-.191,.055),(.191,-.025),(.191,.055)),
    "rack": ((-.54,-.302),(-.54,.302),(.54,-.302),(.54,.302)),
    "bicycle": ((-.54,0.),(.54,0.),(-.362,-.23)),
    "laptop": ((-.116,-.095),(.116,-.095),(-.120,.082),(.120,.082)),
    "books": ((-.038,-.056),(-.038,.056),(.038,-.056),(.038,.056)),
    "notebook": ((-.11,-.067),(.11,-.067),(-.11,.067),(.11,.067),(.0,.0)),
    "papers": ((-.070,-.10),(.070,-.10),(-.070,.10),(.070,.10)),
    "portfolio": ((-.079,-.118),(.079,-.118),(-.079,.118),(.079,.118)),
    "brochure": ((-.102,-.035),(-.102,.032),(.102,-.035),(.102,.032)),
    "stand": ((-.14,-.085),(-.14,.085),(.14,-.085),(.14,.085)),
    "cart": ((-.302,-.150),(-.302,.150),(.302,-.150),(.302,.150)),
}


def contact_points(p):
    samples = CONTACTS[p["kind"]]
    if p["kind"] == "bicycle" and p.get("stand_side", -1.) > 0:
        return (*samples[:2],(samples[2][0],-samples[2][1]))
    return samples


def make(p):
    shape = Mesh()
    BUILDERS[p["kind"]](shape,p)
    return shape
