"""309 的可通行主体、外墙、双廊、屋面和楼梯。"""

from dataclasses import dataclass
import math

from metric_geometry import Face, MeshBuffer, Port, basic_rails
from residence_dimensions import (BASE, CELLAR, CELLAR_STAIR, CELLAR_TREADS, DOOR_X, EAST, EAVE, ENTRY_STEPS,
                                  L0, L1, L2, MAIN_STAIR, NORTH, OUTLINE, PORCH_FOOT, PORCH_L, PORCH_N,
                                  PORCH_R, PORCH_UPPER_Y, RIDGE, SOUTH, SPIRAL, SPIRAL_STAIR, VERANDA_Y,
                                  WEST_ANNEX, WEST_MAIN, plan)


@dataclass(frozen=True)
class Opening:
    key: str
    center: float
    width: float
    low: float
    spring: float
    rise: float
    kind: str
    swing: int = 0

    def port(self):
        return Port(self.center - self.width / 2, self.center + self.width / 2, self.low, self.spring, self.rise)


def shaped_opening(key, face, x, z, width, height, base=.56, rise=.19, kind="window", swing=0):
    p = x if isinstance(x, (int, float)) else s_at(face, *x)
    return Opening(key, p, width, z + base, z + base + height - rise, rise, kind, swing)


def s_at(face, x, y):
    return (x - face.center[0]) * face.u[0] + (y - face.center[1]) * face.u[1]


def door(key, face, xy, z, width=1.47, height=2.52, swing=1, rise=.0):
    return shaped_opening(key, face, xy, z, width, height, -.012, rise, "door", swing)


def tool_mesh(mesh, face, item, depth, arches):
    port = item.port()
    if item.kind in {"arcade", "gallery_arc"}:
        if arches:
            face.fan(mesh, item.center, item.spring, item.width / 2, item.rise, .19, 26, "brick", -.052)
            for s in (port.left, port.right):
                face.band(mesh, s - .037, s + .037, item.low - .03, item.spring + .012, -.026, .010, "alt")
        return
    if item.kind == "vent":
        for i in range(5):
            x = port.left + .048 + (port.right - port.left - .096) * i / 4
            face.band(mesh, x - .010, x + .010, item.low + .021, item.spring - .023, .06, .09, "iron")
        face.band(mesh, port.left + .006, port.right - .006, item.low + .018, item.spring - .021, depth - .078, depth - .060, "frame")
        return
    margin = .032
    face.band(mesh, port.left - .035, port.left + .045, item.low, item.spring + .037, .045, .158, "frame")
    face.band(mesh, port.right - .045, port.right + .035, item.low, item.spring + .037, .045, .158, "frame")
    if item.rise:
        face.fan(mesh, item.center, item.spring, item.width / 2 - .042, max(.03, item.rise - .028), .045, 26, "frame", .052)
        if arches:
            face.fan(mesh, item.center, item.spring, item.width / 2, item.rise, .17, 22, "brick", -.035)
    else:
        face.band(mesh, port.left -.043, port.right + .043, item.spring - .048, item.spring + .041, .045, .160, "frame")
    frame_plane = .114
    sill = item.low + .025
    top = item.spring - .048
    if item.kind != "door":
        face.band(mesh, port.left -.092, port.right + .092, item.low - .081, item.low + .024, -.139, .24, "stone_light")
    if item.kind in {"window", "open_window", "grid_window"}:
        face.band(mesh, port.left + margin, port.right - margin, top - .083, top - .032, .060, .153, "frame")
        opening_h = top - sill
        transom = top - min(.30, opening_h * .16)
        for s in (port.left + .041, item.center, port.right - .041):
            face.band(mesh, s - .022, s + .022, sill, top, .063, .164, "frame")
        face.band(mesh, port.left + margin, port.right - margin, transom - .027, transom + .027, .062, .151, "frame")
        for sign in (-1, 1):
            lo, hi = sorted((item.center + sign * .028, item.center + sign * (item.width / 2 - .051)))
            if item.kind == "grid_window":
                face.band(mesh, lo, hi, sill + .027, top - .032, .181, .201, "glass_mid")
                for f in (.22, .45, .72):
                    z = sill + f * (transom - sill)
                    face.band(mesh, lo, hi, z - .016, z + .016, .153, .217, "frame")
            else:
                build_shutter(mesh, face, lo, hi, sill, transom, sign, item.kind == "open_window")
                face.band(mesh, lo, hi, transom + .028, top - .074, .132, .150, "glass")
        if item.rise:
            crown = [(port.left + .072, item.spring - .05), (port.right - .072, item.spring - .05)]
            crown += [(x, port.ceiling(x) - .021) for x in reversed([
                port.left + .072 + (item.width - .144) * j / 20 for j in range(21)])]
            face.prism(mesh, crown, .128, .169, "glass")
        return
    # Paneled glazed wood doors. Opening leaves swing outside the walk clearance.
    transom_z = top - .27
    face.band(mesh, port.left + .042, port.right - .042, transom_z - .030, transom_z + .031, .061, .162, "frame")
    if item.rise:
        crown = [(port.left + .052, top - .013), (port.right - .052, top - .013)]
        crown += [(x, port.ceiling(x) - .046) for x in reversed([
            port.left + .052 + (item.width - .104) * j / 20 for j in range(21)])]
        face.prism(mesh, crown, .112, .146, "frame")
    for j in range(5):
        a = port.left + .047 + j * (item.width - .094) / 5
        b = port.left + .047 + (j + 1) * (item.width - .094) / 5
        face.band(mesh, a + .012, b - .014, transom_z + .037, top - .046, .132, .150, "glass_light")
        face.band(mesh, a, a + .017, transom_z + .02, top - .038, .063, .165, "frame")
    for direction in (1., -1.):
        hinge = port.left + .051 if direction > 0 else port.right - .051
        leaf_w = item.width / 2 - .066
        theta = math.radians(92 * item.swing)

        def leaf(a, z, q):
            return face.p(hinge + direction * a * math.cos(theta) - q * math.sin(theta), z,
                          frame_plane + a * math.sin(theta) + direction * q * math.cos(theta))

        lower = item.low + .047
        upper = transom_z - .033
        for a, b in ((0, .068), (leaf_w - .070, leaf_w)):
            mesh.prism([(a, lower), (b, lower), (b, upper), (a, upper)], -.034, .034, "frame", matrix=leaf,
                       flip=direction > 0)
        for za, zb in ((lower, lower + .151), (lower + .57, lower + .636), (upper - .079, upper)):
            mesh.prism([(.046, za), (leaf_w - .056, za), (leaf_w - .056, zb), (.046, zb)], -.031, .031,
                       "post", matrix=leaf, flip=direction > 0)
        mesh.prism([(.059, lower + .14), (leaf_w - .059, lower + .14), (leaf_w - .059, lower + .58),
                    (.059, lower + .58)], -.024, .024, "frame", matrix=leaf, flip=direction > 0)
        for panel in range(3):
            a = .072 + (leaf_w - .144) * panel / 3
            b = .072 + (leaf_w - .144) * (panel + 1) / 3
            if b - a < .040:
                continue
            for row in range(3):
                za = lower + .644 + (upper - lower - .720) * row / 3
                zb = lower + .644 + (upper - lower - .720) * (row + 1) / 3
                mesh.prism([(a + .015, za + .020), (b - .014, za + .020), (b - .014, zb - .021),
                            (a + .015, zb - .021)], -.008, .008, "glass_mid", matrix=leaf, flip=direction > 0)
                mesh.prism([(a+.008,za), (b,za),(b,za+.021),(a+.008,za+.021)], -.026,.027,"frame",matrix=leaf,
                           flip=direction > 0)
            mesh.prism([(a, lower + .631),(a+.021,lower+.631),(a+.021,upper-.059),(a,upper-.059)],
                       -.026,.026,"frame",matrix=leaf,flip=direction > 0)
        mesh.tube([leaf(leaf_w - .117, lower + .99, .024), leaf(leaf_w - .117, lower + .99, .061),
                   leaf(leaf_w - .19, lower + .99, .061)], .014, "iron", n=9)


def build_shutter(mesh, face, lo, hi, low, high, sign, is_open):
    start = hi - .016 if sign > 0 else lo + .016
    width = hi - lo - .032
    direction = -1.0 if sign > 0 else 1.0
    theta = math.radians(-73.0 if is_open else 0.)

    def tr(x, z, d):
        return face.p(start + direction * x * math.cos(theta) - d * math.sin(theta), z,
                      .086 + x * math.sin(theta) + direction * d * math.cos(theta))

    for a, b in ((0., .043), (width - .044, width)):
        mesh.prism([(a, low),(b,low),(b,high),(a,high)], -.019, .019, "frame", matrix=tr,
                   flip=direction > 0)
    for f in (0., .47, 1.):
        z = min(high - .025, low + f * (high - low))
        mesh.prism([(.025,z),(width-.025,z),(width-.025,z+.036),(.025,z+.036)], -.019,.019,"frame",matrix=tr,
                   flip=direction > 0)
    count = max(4, math.ceil((high - low) / .083))
    for i in range(count):
        z = low + .027 + (i + .5) * (high-low-.065)/count
        verts = [tr(a, z+zz, d) for a in (.031,width-.026) for zz,d in ((-.019,-.021), (.018,.020),(.025,.018),(-.011,-.024))]
        mesh.add(verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)], "post")


def emit_wall(builder, key, label, face, bottom, top, thickness, holes, source, level, masonry=False, plinth=False):
    p = [o.port() for o in holes]
    structural = face.wall(bottom, top, thickness, p, masonry=masonry)
    if not masonry:
        structural.colors[:] = ["plaster"] * len(structural.faces)
        opening_list = [(max(0, h.left), min(face.length, h.right)) for h in p if h.bottom < bottom + .225]
        limits = sorted(d for pair in opening_list for d in pair if 0 < d < face.length)
        for left, right in zip([0., *limits], [*limits, face.length]):
            middle = (left+right)/2
            if not any(x <= middle <= y for x,y in opening_list):
                for d0,d1 in ((-.025,.003),(thickness-.003,thickness+.021)):
                    face.band(structural, left, right, bottom, bottom+.124, d0,d1,"frame")
        for d0,d1 in ((-.027,.001),(thickness-.001,thickness+.026)):
            for height, width in ((top-.141,.048),(top-.075,.043),(top-.033,.039)):
                face.band(structural, 0., face.length, height, height+width, d0,d1,"ivory")
    if plinth:
        face.band(structural, 0., face.length, BASE-.11, bottom+.013, -.037, thickness+.012, "stone")
        face.band(structural, 0., face.length, bottom+.020, bottom+.084, -.052, .004, "stone_light")
    name = "外壳" if masonry else ("一层隔墙" if level == "L1" else "二层隔墙")
    builder.emit(key, label, structural, "wall", source, "documented", level, walk="obstacle", group=name)
    trim = MeshBuffer()
    for o in holes:
        if o.kind != "moon":
            tool_mesh(trim, face, o, thickness, masonry)
    if trim.faces:
        role = "window" if all(o.kind != "door" for o in holes) else "door"
        builder.emit(key+"-OPENINGS", label + "·洞口构件", trim, role, source, "photo_estimated", level,
                     walk="obstacle", group=name)


def outer_walls(builder):
    edge_nw = OUTLINE[-2][0]
    north = Face((EAST - .002, NORTH), (edge_nw, NORTH))
    south = Face((WEST_MAIN, SOUTH), (EAST, SOUTH))
    east = Face((EAST, SOUTH), (EAST, NORTH))
    west = Face((WEST_MAIN, OUTLINE[2][1]), (WEST_MAIN, SOUTH))
    west_annex = Face((WEST_ANNEX, OUTLINE[4][1]), (WEST_ANNEX, OUTLINE[3][1]))
    base_sources = ("CY-01", "CY-02", "CY-03")
    north_sources = ("CY-01", "CY-02", "CY-03", "CY-14")
    north_1 = [door("north-door", north, (DOOR_X,NORTH), L1, 2.22, 2.76, 1, .24)]
    for x in (9.77, 7.09, -3.38, -6.10):
        north_1.append(shaped_opening("n-w1", north, (x,NORTH), L1, 1.18, 1.98, .48, .20))
    north_1.append(shaped_opening("n-w1-slim", north, (-.29,NORTH),L1,.62,1.17,.76,.145))
    north_2 = [door("n-balcony",north,(2.48,NORTH),L2,1.24,2.65,1,.0)]
    for x in (9.76, 7.08, 5.015, -.35, -3.38, -6.10):
        north_2.append(shaped_opening("n-w2",north,(x,NORTH),L2,1.06,2.16,.60,.0))
    emit_wall(builder,"NORTH-1","北立面·首层门和窄拱窗",north,L1,L2,.47,north_1,north_sources,"L1",True,True)
    emit_wall(builder,"NORTH-2","北立面·二层百叶窗与阳台门",north,L2,EAVE,.43,north_2,north_sources,"L2",True)
    embellish = MeshBuffer()
    for x in (9.76,7.08,-3.38,-6.10):
        s = s_at(north,x,NORTH)
        north.rhombus(embellish,s,L2-.247,.37,.37)
        north.fan(embellish,s,L2-.247,.223,.223,.042,4,"brick",-.056)
    north.band(embellish, 0., north.length, EAVE-.175, EAVE-.093, -.029, .020, "alt")
    builder.emit("NORTH-DETAIL","北立面·菱纹、檐下腰线",embellish,"masonry_detail",north_sources,
                 "photo_estimated","L2",group="外壳")

    south_ports = []
    upper_ports = []
    bay = south.length / 5
    for i in range(5):
        s = (i + .5) * bay
        width = bay - .78
        south_ports.append(shaped_opening(f"south-arch-{i+1}",south,s,L1,width,2.75,.64,1.19,"arcade"))
        upper_ports.append(shaped_opening(f"south-pillars-{i+1}",south,s,L2,width,2.57,.83,0.,"gallery_arc"))
    emit_wall(builder,"SOUTH-ARCHES","南立面·五开间砖拱",south,L1,L2,.49,south_ports,
              ("CY-02","CY-03","CY-04"),"L1",True,True)
    emit_wall(builder,"SOUTH-LOGGIA","南立面·矩形柱廊",south,L2,EAVE,.43,upper_ports,base_sources,"L2",True)
    grille = MeshBuffer()
    for i in range(5):
        s = (i + .5) * bay
        lo, hi = s - (bay-.78)/2, s + (bay-.78)/2
        south.band(grille,lo-.036,hi+.037,L1+.612,L1+.667,-.075,.54,"stone_light")
        south.band(grille,lo-.014,hi+.014,L2+.804,L2+.867,-.053,.50,"stone_light")
        ceramic_lattice(grille,south,lo+.032,hi-.031,L2+.875, .339, -.064)
        for f in (.24,.5,.76):
            x=lo+f*(hi-lo)
            south.rhombus(grille,x,L2-.242,.22,.23,depth=-.032)
    builder.emit("SOUTH-SCREENS","南廊·石压顶和镂空通花",grille,"masonry_detail",base_sources,"photo_estimated",group="外壳")

    east_1 = [shaped_opening("E-turn",east, (EAST,-4.41),L1,2.40,2.66,.59,1.00,"arcade"),
              shaped_opening("east-narrow",east,(EAST,-.55),L1,1.19,1.97,.50,.19)]
    east_2 = [shaped_opening("east-end-screen",east,(EAST,-4.41),L2,2.40,2.35,.84,.0,"open_window"),
              shaped_opening("east-narrow",east,(EAST,-.55),L2,1.12,2.09,.61,.0)]
    emit_wall(builder,"EAST-1","东端·回拱、窗台、勒脚",east,L1,L2,.48,east_1,base_sources,"L1",True,True)
    emit_wall(builder,"EAST-2","东端·长百叶和二层转角",east,L2,EAVE,.44,east_2,base_sources,"L2",True)
    embellish = MeshBuffer()
    s = s_at(east,EAST,-4.41)
    ceramic_lattice(embellish,east,s-.93,s+.93,L2+.66,.19,-.061)
    east.band(embellish,s-1.2,s+1.20,L1+.54,L1+.602,-.065,.48,"stone")
    east.rhombus(embellish,s_at(east,EAST,-.55),L2-.28,.29,.29)
    east.band(embellish,s-.65,s+.65,BASE+.019,BASE+.143,-.049,.044,"frame")
    builder.emit("EAST-DETAIL","东端通花、回拱压顶与通气孔面",embellish,"masonry_detail",base_sources,
                 "photo_estimated",group="外壳")

    west_specs = [(west,"WEST-RETURN","偏南西端回拱",
                   [shaped_opening("w-a",west,(WEST_MAIN,-4.55),L1,2.45,2.53,.50,1.05,"arcade")],
                   [shaped_opening("w-open",west,(WEST_MAIN,-4.51),L2,2.34,2.26,.78,.0,"open_window")]),
                  (west_annex,"WEST-ANNEX","西侧附跨",
                   [door("west-entry",west_annex,(WEST_ANNEX,1.85),L1,1.23,2.27,0,.18)],
                   [shaped_opening("west-annex-window",west_annex,(WEST_ANNEX,1.85),L2,1.30,1.49,1.05,.17,"grid_window")])]
    for i in (2,4,5):
        a,b = OUTLINE[i+1], OUTLINE[i]
        f = Face(a,b)
        options1 = []
        options2 = []
        if f.length > 1.55:
            options1 = [shaped_opening("west-return-slit",f,f.length*.5,L1,.80,1.62,.65,.15)]
            options2 = [shaped_opening("west-return-slit",f,f.length*.5,L2,.79,1.50,.83,.13,"grid_window")]
        west_specs.append((f,f"WEST-RETURN-{i}",f"西附跨折边 {i}",options1,options2))
    for f,key,desc,holes1,holes2 in west_specs:
        ids = ("CY-03","CY-05","CY-15")
        emit_wall(builder,key+"-1",desc+"·一层",f,L1,L2,.445,holes1,ids,"L1",True,True)
        emit_wall(builder,key+"-2",desc+"·二层",f,L2,EAVE,.402,holes2,ids,"L2",True)


def ceramic_lattice(mesh, face, s0, s1, z, h, d):
    count = max(2, round((s1-s0) / .205))
    spacing = (s1-s0)/count
    face.band(mesh,s0,s1,z-.035,z,d-.026,d+.021,"roof")
    face.band(mesh,s0,s1,z+h,z+h+.034,d-.026,d+.021,"roof")
    for i in range(count):
        s = s0+(i+.5)*spacing
        for t in (.26,.75):
            mid = z+h*t
            width = spacing * .49
            height = h*.235
            profile = [(s,mid+height),(s+width,mid),(s,mid-height),(s-width,mid),(s,mid+height)]
            face.line(mesh,profile,.012,"roof",d=d,n=7)
            face.line(mesh,[(s-width*.63,mid),(s,mid+height*.63),(s+width*.63,mid),(s,mid-height*.63),
                            (s-width*.63,mid)],.0075,"tile",d=d-.001,n=6)


def slab_from_triangles(mesh, tiles, z, depth, material):
    for tri in tiles:
        mesh.prism(tri, z-depth, z, material)


def slabs(builder, site):
    for name,key,level,z,material in (("首层完成面", "ground", "L1",L1,"ivory"),
                                      ("二层木结构楼板", "second", "L2",L2,"floor"),
                                      ("局部半地下室砖地", "cellar", "B1",L0,"stone")):
        obj = MeshBuffer()
        slab_from_triangles(obj,site["floors"][key],z,.22 if level!="B1" else .18,material)
        builder.emit(f"FLOOR-{level}",name,obj,"floor",("CY-02","CY-03"),"documented" if level!="B1" else "inferred",level,
                     walk="support",group=f"{level} 楼板")
    finish=MeshBuffer()
    for tone,polygons in site["floors"]["upper_finish_boards"].items():
        slab_from_triangles(finish,polygons,L2+.009,.012,tone)
    builder.emit("L2-TIMBER-BOARDS","二层木地板木条、错缝和真实边线",finish,"floor_detail",("CY-02","CY-03"),
                 "photo_estimated","L2",walk="support",group="L2 楼板")
    for route,level,z in (("ground","L1",L2-.25),("second","L2",EAVE-.137)):
        m=MeshBuffer()
        roof_tiles = site["floors"]["second"] if level=="L1" else site["floors"]["ground"]
        slab_from_triangles(m,roof_tiles,z+.027,.025,"plaster")
        builder.emit(f"CEILING-{level}",level+"室内吊顶及南廊天花",m,"ceiling",("CY-02","CY-03"),"inferred",level,
                     walk="obstacle",group=f"{level} 顶棚")
    trim = MeshBuffer()
    for level,z in (("L1",L1),("L2",L2)):
        for x0,y0,x1,y1 in ((WEST_MAIN+.51,SOUTH+.508,EAST-.515,VERANDA_Y-.27),):
            for yy in (y0+.118,y1-.102):
                trim.box(x0,x1,yy-.025,yy+.023,(L2-.253 if level=="L1" else EAVE-.153),
                         (L2-.217 if level=="L1" else EAVE-.101),"ivory")
            for xx in (x0+.097,x1-.101):
                trim.box(xx-.021,xx+.024,y0,y1,(L2-.253 if level=="L1" else EAVE-.153),
                         (L2-.217 if level=="L1" else EAVE-.101),"ivory")
    builder.emit("VERANDA-CEILING-TRIM","南廊回纹檐底压线",trim,"ceiling",("CY-03",),"photo_estimated",group="屋面")


def measured_partitions(builder):
    source=("CY-03", "CY-05")
    for floor,z,top,ratio_y in (("1F",L1,L2-.234,523),("2F",L2,EAVE-.118,452)):
        back = Face(plan(floor,280,ratio_y),plan(floor,1858 if floor=="1F" else 1994,ratio_y))
        keys = ((388,114),(575,119),(1260,133),(1487,125)) if floor=="1F" else (
                (397,124),(606,125),(837,115),(1065,117),(1352,149),(1603,140))
        holes=[]
        for j,(i,ww) in enumerate(keys):
            holes.append(door(f"{floor}-veranda-{j+1}",back,plan(floor,i,ratio_y),z,ww*(.01249 if floor=="1F" else .01160),
                              2.64 if floor=="1F" else 2.77,swing=1,rise=.15 if floor=="1F" else 0.))
        if floor == "1F":
            for i in (808, 977):
                holes.append(shaped_opening("hall-paired-window",back,plan(floor,i,ratio_y),z,1.38,2.29,.508,.23,"grid_window"))
        emit_wall(builder,"INNER-VERANDA-"+floor,"南廊门列 "+floor,back,z,top,.263,holes,source,
                  "L1" if floor=="1F" else "L2")
    params = [
        ("L1-E-HALL","1F",(688,524),(688,1144),[680,1040]),
        ("L1-HALL-DOCENT","1F",(1094,523),(1094,923),[684]),
        ("L1-DOCENT-WEST","1F",(1618,523),(1618,932),[612,852]),
        ("L1-DOCENT-NORTH","1F",(1095,941),(1579,941),[1494]),
        ("L1-WEST-FRONT","1F",(1618,945),(1866,945),[1745]),
        ("L1-WEST-FAR","1F",(1875,650),(1875,1066),[848]),
        ("L1-WEST-SUPPLY","1F",(1628,676),(1862,676),[1744]),
        ("L1-STAIR-SIDE","1F",(1410,948),(1410,1153),[]),
        ("L2-BED-LIVING","2F",(728,460),(728,1139),[852,1062]),
        ("L2-LIVING-EXHIBIT","2F",(1188,459),(1188,911),[837]),
        ("L2-EXHIBIT-WEST","2F",(1748,447),(1748,911),[771]),
        ("L2-WEST-WC","2F",(1748,648),(1989,648),[1878]),
        ("L2-LIVING-NORTH","2F",(733,920),(1188,920),[810,1091]),
        ("L2-EXHIBIT-NORTH","2F",(1205,925),(1734,925),[1593]),
        ("L2-SERVICE","2F",(1735,929),(1995,929),[1848]),
        ("L2-WEST-FAR","2F",(2018,657),(2018,1027),[852]),
    ]
    for key,floor,a,b,positions in params:
        wall = Face(plan(floor,*a),plan(floor,*b))
        z_low,z_high,level = (L1,L2-.234,"L1") if floor=="1F" else (L2,EAVE-.115,"L2")
        vec = (b[0]-a[0], b[1]-a[1])
        holes = []
        for station in positions:
            xy = plan(floor,a[0],station) if abs(vec[1])>abs(vec[0]) else plan(floor,station,a[1])
            width = min(1.20, wall.length*.66)
            holes.append(door(key,wall,xy,z_low,width,2.45,1))
        emit_wall(builder,key,key.replace("-"," · "),wall,z_low,z_high,.18,holes,source,level)
    # The east exhibition zone retains the wide round opening photographed from both sides.
    a,b=plan("1F",285,856),plan("1F",688,856)
    wall=Face(a,b)
    s=wall.length*.55
    rad=1.175
    n=34
    start,end=s-rad,s+rad
    mb=MeshBuffer()
    for left,right in ((0,start),(end,wall.length)):
        wall.band(mb,left,right,L1,L2-.226,0.,.22,"plaster")
    for i in range(n):
        x0=start+(end-start)*i/n
        x1=start+(end-start)*(i+1)/n
        h0=math.sqrt(max(0.,rad**2-(x0-s)**2))
        h1=math.sqrt(max(0.,rad**2-(x1-s)**2))
        center=L1+1.25
        wall.prism(mb,[(x0,center+h0),(x1,center+h1),(x1,L2-.231),(x0,L2-.231)],0.,.22,"plaster")
        wall.prism(mb,[(x0,L1),(x1,L1),(x1,max(L1+.01,center-h1-.11)),(x0,max(L1+.01,center-h0-.11))],0.,.22,"plaster")
    builder.emit("L1-MOON-OPENING","东展区圆形连洞",mb,"wall",source,"documented","L1",walk="obstacle",group="一层隔墙")


def portal(builder):
    frame=MeshBuffer()
    mx=(PORCH_L+PORCH_R)/2
    for p in (PORCH_L+.235,mx,PORCH_R-.235):
        frame.box(p-.27,p+.27,PORCH_UPPER_Y-.292,PORCH_UPPER_Y+.246,PORCH_FOOT-.019,L2-.317,"mortar")
        for k in range(4):
            a,b=((p-.272,PORCH_UPPER_Y-.294),(p+.272,PORCH_UPPER_Y-.294),
                (p+.272,PORCH_UPPER_Y+.248),(p-.272,PORCH_UPPER_Y+.248))[k:k+2] if k<3 else (
                    (p-.272,PORCH_UPPER_Y+.248),(p-.272,PORCH_UPPER_Y-.294))
            f=Face(a,b)
            f.bricks(frame,PORCH_FOOT+.012,L2-.354,[],brick_w=.245)
        frame.box(p-.306,p+.305,PORCH_UPPER_Y-.323,PORCH_UPPER_Y+.279,L2-.367,L2-.255,"stone_dark")
    frame.box(PORCH_L-.035,PORCH_R+.035,PORCH_UPPER_Y-.21,PORCH_UPPER_Y+.24,L2-.318,L2-.147,"stone_dark")
    for i in range(17):
        x=PORCH_L+.11+(PORCH_R-PORCH_L-.22)*i/16
        frame.box(x-.104,x+.104,NORTH-.028,PORCH_N-.016,L2-.262,L2-.071,"stone_light")
        frame.box(x-.134,x+.137,PORCH_N-.293,PORCH_N-.014,L2-.181,L2-.058,"stone")
    builder.emit("NORTH-PORCH-SUPPORT","北门廊·三支砖方柱和穿梁",frame,"porch",("CY-01","CY-02","CY-03"),"documented",
                 walk="obstacle",group="外壳")
    deck=MeshBuffer()
    deck.box(PORCH_L+.036,PORCH_R-.035,NORTH-.032,PORCH_UPPER_Y+.020,L2-.153,L2,"stone")
    builder.emit("NORTH-PORCH-DECK","二层阳台正梁和走面",deck,"balcony",("CY-01","CY-03"),"documented","L2",
                 walk="support",group="外壳")
    ra=MeshBuffer()
    n=PORCH_UPPER_Y-.045
    for a,b in (((PORCH_L+.077,NORTH),(PORCH_L+.077,n)),((PORCH_R-.073,NORTH),(PORCH_R-.073,n)),
                ((PORCH_L+.077,n),(PORCH_R-.073,n))):
        basic_rails(ra,a,b,L2,.867,.139)
    builder.emit("NORTH-BALUSTRADE","北阳台·竖杆回折栏杆",ra,"rail",("CY-01","CY-03"),"documented","L2",
                 walk="obstacle",group="外壳")
    stairs=MeshBuffer()
    riser=(L1-PORCH_FOOT)/ENTRY_STEPS
    for j in range(ENTRY_STEPS):
        s=NORTH+.30+(.286*(ENTRY_STEPS-j-1))
        widen=.048*(ENTRY_STEPS-j)
        stairs.box(DOOR_X-1.15-widen,DOOR_X+1.15+widen,NORTH-.10,s,PORCH_FOOT-.024,PORCH_FOOT+(j+1)*riser,"stone_light")
    builder.emit("ENTRY-STAIRS","正门三道踏步与连续门槛",stairs,"stair",("CY-01","CY-02","CY-03"),"photo_estimated","L1",
                 walk="support",group="外壳")
    entrance_ground=[(DOOR_X, PORCH_N+.15, PORCH_FOOT),(DOOR_X,NORTH+1.16,PORCH_FOOT)]
    for j in range(ENTRY_STEPS):
        y=NORTH+.30+(.286*(ENTRY_STEPS-j-1))-.13
        entrance_ground.append((DOOR_X,y,PORCH_FOOT+(j+1)*riser))
    entrance_ground.extend([(DOOR_X, NORTH-.11, L1),(DOOR_X,NORTH-.75,L1)])
    builder.path("north-entry-on-steps","L1",entrance_ground,.23)

    surround=Face((2.024,5.74),(2.024,2.94))
    d=Port(.105,2.670,L1-.005,L1+2.51,.590)
    stair_arch=surround.wall(L1,L2-.222,.139,[d])
    stair_arch.colors[:]=["plaster"]*len(stair_arch.faces)
    surround.fan(stair_arch,1.3875,L1+2.51,1.277,.585,.065,28,"ivory",depth=-.045)
    surround.prism(stair_arch,[(1.334,L1+3.1),(1.46,L1+3.1),(1.478,L1+3.235),(1.313,L1+3.235)],-.039,.018,"ivory")
    builder.emit("STAIR-ENTRY-PLASTER-ARCH","正厅木梯洞口的浅拱和拱楔",stair_arch,"wall",("CY-03","CY-13"),
                 "photo_estimated","L1",walk="obstacle",group="一层隔墙")
