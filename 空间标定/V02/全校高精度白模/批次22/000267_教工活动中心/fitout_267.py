"""Editable room equipment for SYSU South Campus Building 610.

Dimensions are in metres in the main building's local axes. The centre and
orientation of every placement are specific to the usable furniture rectangle.
"""

from math import cos, floor, isfinite, pi, sin, tau

from metric_geometry import MeshBuffer


class RoomFitout:
    def __init__(self, builder, level, room, source, rect, rotate=False):
        self.builder = builder
        self.level = f"L{level}"
        self.room = room
        self.source = (source,)
        self.rect = rect
        self.rotate = rotate
        xmin, xmax, ymin, ymax, _ = rect
        self.width, self.depth = xmax - xmin, ymax - ymin
        if rotate:
            self.width, self.depth = self.depth, self.width

    def emit(self, suffix, name, mesh, x, y, angle=0.0):
        xmin, xmax, ymin, ymax, floor_z = self.rect
        cosine, sine = cos(angle), sin(angle)
        points = []
        for u, v, z in mesh.vertices:
            a = x + u * cosine - v * sine
            b = y + u * sine + v * cosine
            px, py = (xmax - b, ymin + a) if self.rotate else (xmin + a, ymin + b)
            if not (xmin - 1e-7 <= px <= xmax + 1e-7 and
                    ymin - 1e-7 <= py <= ymax + 1e-7 and z >= -1e-7):
                raise ValueError(f"{self.room}/{suffix} is outside its fixture rectangle")
            points.append((px, py, floor_z + z))
        mesh.vertices = points
        self.builder.emit(
            f"fit-{self.room}-{suffix}", f"{self.room} · {name}", mesh,
            "fixture", self.source, status="inferred", level=self.level, walk="obstacle", room=self.room,
        )


def _columns(width, span, maximum, aisle=0):
    """Centred positions with an optional wider gap between two groups."""
    count = min(maximum, max(0, floor((width - .16) / span)))
    if aisle and count > 1:
        count = min(count, max(1, floor((width - .16 - aisle) / span)))
    gap = aisle if count > 1 else 0
    left = (width - count * span - gap) / 2
    return [
        left + (index + .5) * span + (gap if index >= count // 2 else 0)
        for index in range(count)
    ]


def _loft(mesh, rows, material, wrap=False):
    size = len(rows[0])
    vertices = [vertex for row in rows for vertex in row]
    face_rows = len(rows) if wrap else len(rows) - 1
    faces = []
    for row in range(face_rows):
        a, b = row * size, ((row + 1) % len(rows)) * size
        for i in range(size):
            j = (i + 1) % size
            faces.append((a + i, a + j, b + j, b + i))
    if not wrap:
        faces.extend((tuple(range(size - 1, -1, -1)),
                      tuple(range(len(vertices) - size, len(vertices)))))
    mesh.add(vertices, faces, material, smooth=True)
    if not wrap:
        mesh.smooths[-2:] = [False, False]


def _vessel(mesh, x, y, rx, ry, profile, material, segments=32, neck=0, ring=False):
    """Revolved profile from outer base over the rim to the inner base."""
    rows = []
    for z, scale, rim in profile:
        row = []
        for i in range(segments):
            angle = i * tau / segments
            notch = neck * rim * max(0.0, -sin(angle)) ** 12
            row.append((x + rx * scale * cos(angle), y + ry * scale * sin(angle), z - notch))
        rows.append(row)
    _loft(mesh, rows, material, wrap=ring)


def _table(width, depth, height=.77, folding=False):
    mesh = MeshBuffer()
    mesh.cushion(0, 0, height - .043, height, width, depth, .025, "panelling")
    lx, ly = width / 2 - .105, depth / 2 - .086
    for x in (-lx, lx):
        for y in (-ly, ly):
            mesh.circle(x, y, 0, .015, .029, "frame", 12)
            if not folding:
                mesh.tube([(x, y, .013), (x, y, height - .032)], [.022, .031], "panelling", 4)
        if folding:
            mesh.tube([(x, -ly, .014), (x, -ly + .04, height - .07),
                       (x, ly - .04, height - .07), (x, ly, .014)], .018, "iron", 10)
            mesh.tube([(x, 0, height - .34), (x * .49, 0, height - .072)], .012, "metal", 8)
            mesh.box(x - .036, x + .036, -.067, .067, height - .083, height - .038, "metal")
    for y in (-ly, ly):
        mesh.box(-lx, lx, y - .018, y + .018, height - .116, height - .041, "lining")
    for x in (-lx, lx):
        mesh.box(x - .018, x + .018, -ly, ly, height - .11, height - .043, "lining")
    return mesh


def _seat():
    """An upholstered stacking chair with a curved, padded back."""
    mesh = MeshBuffer()
    for x in (-1, 1):
        for y in (-1, 1):
            foot = (x * .196, y * .183)
            mesh.circle(*foot, 0, .019, .020, "frame", 10)
            upper = (x * .162, y * .143, .442)
            mesh.tube([(*foot, .017), upper], .014, "iron", 10)
            if y < 0:
                mesh.tube([upper, (x * .168, -.171, .62), (x * .178, -.205, .82)],
                          .013, "iron", 10)
        mesh.tube([(x * .162, -.139, .429), (x * .162, .139, .429)], .012, "iron", 8)
    mesh.cushion(0, 0, .425, .485, .443, .417, .067, "fabric")
    rows = []
    for i in range(13):
        position = (i - 6) / 6
        x = position * .218
        scale = 1 - .38 * abs(position) ** 12
        y = -.209 + .061 * position ** 2
        z = .747 + .011 * position ** 2
        rows.append([(x, y + .030 * scale * cos(j * tau / 16),
                      z + .121 * scale * sin(j * tau / 16)) for j in range(16)])
    _loft(mesh, rows, "fabric")
    piping = [(x, y + .007, z) for x, y, z in (row[4] for row in rows)]
    mesh.tube(piping, .003, "lining", 8)
    return mesh


def _paper(mesh, x, y, z, width, depth, material="linen"):
    """Sheet with thickness and a lightly raised edge."""
    u, v = width / 2, depth / 2
    edge = min(.032, depth / 6)
    points = [(x - u, y - v, z), (x + u, y - v, z),
              (x + u, y + v - edge, z), (x - u, y + v - edge, z),
              (x + u, y + v, z + .009), (x - u, y + v, z + .009)]
    top = [(a, b, c + .0014) for a, b, c in points]
    mesh.add(points + top, [(3, 2, 1, 0), (5, 4, 2, 3), (6, 7, 8, 9), (9, 8, 10, 11),
                            (0, 1, 7, 6), (1, 2, 8, 7), (2, 4, 10, 8),
                            (4, 5, 11, 10), (5, 3, 9, 11), (3, 0, 6, 9)], material)


def _brush(mesh, x, y, z, facing=1, scale=1):
    def line(points, radii, material):
        mesh.tube([(x, y + facing * p * scale, z + h * scale) for p, h in points],
                  [r * scale for r in radii], material, 10)
    line([(-.133, 0), (.068, 0), (.102, 0)], [.004, .006, .0075], "panelling")
    line([(.093, 0), (.111, 0)], [.008, .009], "metal")
    line([(.109, 0), (.124, 0), (.146, -.005), (.161, -.009)],
         [.008, .011, .006, .0008], "post")


def _ink_arrangement(work_positions):
    mesh = MeshBuffer()
    z = .77
    for x in work_positions:
        mesh.cushion(x - .045, -.025, z, z + .009, .446, .559, .019, "fabric_shadow")
        _paper(mesh, x - .055, -.018, z + .009, .332, .453)
        for side in (-1, 1):
            a = x - .055 + side * .153
            mesh.box(a - .010, a + .010, -.205, .195, z + .010, z + .022, "panelling")
        ink_x, ink_y = x + .244, .055
        _vessel(mesh, ink_x, ink_y, .077, .104,
                [(z, .79, 0), (z + .013, 1, 0), (z + .036, 1, 0),
                 (z + .040, .93, 0), (z + .034, .71, 0), (z + .014, .53, 0),
                 (z + .012, .17, 0)], "stone_dark", segments=24)
        mesh.cushion(ink_x, -.121, z, z + .012, .102, .043, .005, "ceramic")
        for tab_x in (ink_x - .045, ink_x - .015, ink_x + .015, ink_x + .045):
            mesh.tube([(tab_x, -.121, z + .010), (tab_x, -.121, z + .029)], .009, "ceramic", 10)
        _brush(mesh, ink_x - .031, -.156, z + .027)
        _brush(mesh, ink_x + .029, -.158, z + .027, facing=-1, scale=.81)
        water_x, water_y = x - .29, .205
        _vessel(mesh, water_x, water_y, .049, .049,
                [(z, .69, 0), (z + .015, 1, 0), (z + .044, .98, 0),
                 (z + .046, .84, 0), (z + .034, .76, 0), (z + .010, .35, 0)], "ceramic", 20)
    return mesh


def _scroll_display():
    mesh = MeshBuffer()
    for x in (-.64, .64):
        mesh.box(x - .035, x + .035, -.25, .25, 0, .04, "iron")
        mesh.box(x - .018, x + .018, -.04, .006, .039, 1.93, "panelling")
    mesh.box(-.67, .67, -.038, .010, 1.885, 1.936, "panelling")
    mesh.box(-.66, .66, -.031, .008, .365, .414, "panelling")
    for x in (-.39, 0, .39):
        mesh.box(x - .154, x + .154, .018, .027, .64, 1.70, "fabric")
        mesh.box(x - .115, x + .115, .026, .029, .80, 1.54, "linen")
        for z in (.65, 1.69):
            mesh.tube([(x - .165, .024, z), (x + .165, .024, z)], .015, "panelling", 12)
        mesh.tube([(x - .126, .024, 1.70), (x, -.010, 1.905), (x + .126, .024, 1.70)],
                  .004, "fabric_shadow", 8)
    return mesh


def _calligraphy(room):
    columns = _columns(room.width, 1.98, 3, .62)
    if not columns or room.depth < 1.42:
        return _compact(room, "书画用品柜", "ink")
    demonstration = room.depth >= 3.65
    rows = min(5, 1 + floor((room.depth - (3.12 if demonstration else 1.42)) / 1.65))
    for row in range(rows):
        y = .96 + 1.65 * row
        for column, x in enumerate(columns, 1):
            key = f"{row + 1:02d}-{column:02d}"
            room.emit(f"brush-table-{key}", f"书写实木桌 {key}", _table(1.76, .84), x, y)
            room.emit(f"ink-set-{key}", f"宣纸、砚台、笔搁与毛笔 {key}",
                      _ink_arrangement((-.388, .398)), x, y)
            for suffix, delta in (("a", -.40), ("b", .40)):
                room.emit(f"brush-chair-{key}-{suffix}", f"软座书写椅 {key}-{suffix}",
                          _seat(), x + delta, y - .68)
    if demonstration:
        x, y = room.width / 2, room.depth - 1.13
        room.emit("brush-demo-table", "教师示范桌", _table(1.92, .80), x, y)
        room.emit("brush-demo-ink", "示范用双砚与毛笔", _ink_arrangement((-.40, .40)), x, y)
        display_x = room.width / 2 if room.width < 4 else room.width - .84
        room.emit("scroll-display", "挂轴与上下轴杆、挂绳", _scroll_display(),
                  display_x, room.depth - .34, pi)


def _piano(teacher=False):
    mesh = MeshBuffer()
    mesh.cushion(0, .032, .702, .764, 1.284, .485, .018, "equipment")
    mesh.box(-.619, .619, -.201, -.165, .741, .754, "frame")
    mesh.cushion(0, .134, .740, .833, 1.275, .273, .023, "equipment")
    for x in (-.611, .611):
        mesh.cushion(x, -.086, .745, .794, .055, .237, .006, "equipment")
    white = {0, 2, 4, 5, 7, 9, 11}
    pitch, left = .0224, -.5824
    column = 0
    for note in range(21, 109):
        if note % 12 not in white:
            x = left + column * pitch
            bottom = [(x - .0065, -.112, .754), (x + .0065, -.112, .754),
                      (x + .0065, -.007, .754), (x - .0065, -.007, .754)]
            top = [(x - .0055, -.104, .795), (x + .0055, -.104, .795),
                   (x + .0055, -.011, .795), (x - .0055, -.011, .795)]
            mesh.add(bottom + top, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "frame")
            continue
        x0, x1 = left + column * pitch + .00045, left + (column + 1) * pitch - .00045
        back_left = x0 + (.00625 if note > 21 and (note - 1) % 12 not in white else 0)
        back_right = x1 - (.00625 if note < 108 and (note + 1) % 12 not in white else 0)
        mesh.prism([(x0, -.205), (x1, -.205), (x1, -.117), (back_right, -.117),
                    (back_right, -.005), (back_left, -.005), (back_left, -.117), (x0, -.117)],
                   .749, .773, "ivory")
        column += 1
    for x in (-.498, .498):
        mesh.box(x - .085, x + .085, .057, .159, .831, .835, "post")
        for i in range(7):
            y = .064 + .013 * i
            mesh.box(x - .076, x + .076, y, y + .0023, .835, .837, "metal")
    mesh.box(-.102, .047, .064, .117, .833, .839, "frame")
    mesh.box(-.092, .037, .070, .111, .839, .8405, "glass_mid")
    for i in range(7):
        x = .079 + .033 * i
        mesh.circle(x, .100, .833, .841, .007, "metal", 10)
    for y in (-.122, .122):
        for x in (-1, 1):
            mesh.tube([(x * .473, y, .045), (-x * .422, y, .697)], .019, "iron", 10)
        mesh.tube([(0, y - .024, .388), (0, y + .024, .388)], .038, "metal", 12)
    for x in (-.471, .471):
        mesh.tube([(x, -.219, .036), (x, .232, .036)], .025, "iron", 10)
        mesh.tube([(x * .895, -.183, .690), (x * .895, .189, .690)], .020, "iron", 10)
        for y in (-.181, .190):
            mesh.box(x - .042, x + .042, y - .052, y + .052, 0, .032, "frame")
    for x in (-.192, .192):
        mesh.tube([(x, .170, .826), (x, .216, .955)], .009, "iron", 10)
    mesh.box(-.315, .315, 0, .016, .862, 1.055,
             "frame", matrix=lambda x, y, z: (x, y + .164 + (z - .862) * .37, z))
    mesh.box(-.315, .315, .123, .202, .852, .865, "iron")
    if teacher:
        mesh.box(-.290, -.006, 0, .007, .865, 1.036, "linen",
                 matrix=lambda x, y, z: (x, y + .149 + (z - .865) * .37 + abs(x) * .035, z))
        mesh.box(.006, .290, 0, .007, .865, 1.036, "linen",
                 matrix=lambda x, y, z: (x, y + .149 + (z - .865) * .37 + abs(x) * .035, z))
    mesh.tube([(.378, .249, .749), (.418, .262, .673), (.481, .213, .307),
               (.455, .183, .065), (.376, .121, .018), (.247, .032, .018),
               (.137, -.061, .026)], .006, "frame", 8)
    mesh.cushion(.117, -.116, 0, .035, .075, .141, .009, "equipment")
    mesh.box(.094, .140, -.173, -.066, .027, .051, "metal",
             matrix=lambda x, y, z: (x, y, z + (y + .173) * .09))
    return mesh


def _piano_bench():
    mesh = MeshBuffer()
    for x in (-.18, .18):
        for y in (-.111, .111):
            mesh.circle(x, y, 0, .018, .021, "frame", 10)
            mesh.tube([(x, y, .016), (x * .98, y * .89, .43)], .017, "iron", 10)
        mesh.tube([(x, -.112, .192), (x, .112, .192)], .013, "iron", 8)
        mesh.box(x - .024, x + .024, -.133, .133, .417, .442, "metal")
    mesh.tube([(-.18, .08, .369), (.18, .08, .369)], .016, "iron", 10)
    mesh.cushion(0, 0, .43, .49, .49, .335, .054, "fabric")
    return mesh


def _keyboard(room):
    columns = _columns(room.width, 1.38, 5, .76)
    if not columns or room.depth < 1.06:
        return _compact(room, "琴谱与踏板用品柜", "scores")
    teaching = room.depth >= 3.10
    pitch = 1.26 if room.depth >= 6.40 else 1.14
    rows = min(20 // len(columns), 1 + floor((room.depth - (2.19 if teaching else 1.06)) / pitch))
    for row in range(rows):
        y = .77 + pitch * row
        for column, x in enumerate(columns, 1):
            key = f"{row + 1:02d}-{column:02d}"
            room.emit(f"piano-{key}", f"学员电钢琴 88 键、双支架与踏板 {key}", _piano(), x, y)
            room.emit(f"piano-bench-{key}", f"四脚琴凳 {key}", _piano_bench(), x, y - .51)
    if teaching:
        x, y = room.width / 2, room.depth - .79
        room.emit("piano-teacher", "教师电钢琴、谱架与双页谱", _piano(teacher=True), x, y, pi)
        room.emit("piano-teacher-bench", "教师琴凳", _piano_bench(), x, y + .51, pi)
        if room.width >= 3.40:
            room.emit("piano-lectern", "授课讲台与独立谱托", _lectern(), max(.55, x - 1.28), y, pi)



def _portrait_slab(mesh, width, low, high, front, back, material, corner=.046):
    w = width / 2
    c = min(corner, w * .95, (high - low) * .26)
    mesh.prism([(-w + c, low), (w - c, low), (w, low + c), (w, high - c),
                (w - c, high), (-w + c, high), (-w, high - c), (-w, low + c)],
               -back, -front, material, matrix=lambda x, z, d: (x, -d, z))


def _cabinet(width, depth, height, doors=True):
    mesh = MeshBuffer()
    x, y = width / 2, depth / 2
    t = min(.025, width / 11, depth / 9)
    mesh.box(-x + t, x - t, -y + t, y - t, 0, .056, "post")
    for a in (-x, x - t):
        mesh.box(a, a + t, -y, y, .052, height, "panelling")
    mesh.box(-x + t, x - t, y - t, y, .052, height - .016, "lining")
    mesh.box(-x + t, x - t, -y, y, height - .026, height, "panelling")
    for z in (.065, height * .37, height * .67):
        mesh.box(-x + t, x - t, -y + .008, y - t, z, z + .017, "lining")
    if doors:
        for x0, x1 in ((-x + t, -.003), (.003, x - t)):
            mesh.box(x0, x1, -y - .006, -y + t / 2, .081, height - .047, "alt")
            handle_x = x1 - .025 if x0 < 0 else x0 + .025
            for z in (height * .56, height * .64):
                mesh.tube([(handle_x, -y, z), (handle_x, -y - .029, z)], .005, "metal", 8)
            mesh.tube([(handle_x, -y - .029, height * .554),
                       (handle_x, -y - .029, height * .646)], .006, "metal", 8)
    return mesh


def _salon_console():
    mesh = _table(1.12, .55, .85)
    mesh.box(-.458, .458, -.231, .196, .645, .803, "lining")
    mesh.box(-.445, .445, -.258, -.230, .664, .795, "alt")
    mesh.tube([(-.13, -.249, .735), (-.13, -.281, .735),
               (.13, -.281, .735), (.13, -.249, .735)], .008, "metal", 10)
    for x in (-.42, .42):
        mesh.box(x - .029, x + .029, .102, .171, .805, 1.925, "iron")
    _portrait_slab(mesh, .958, .94, 1.974, .068, .147, "iron", .082)
    _portrait_slab(mesh, .874, .984, 1.931, .062, .080, "glass_light", .053)
    for x in (-.403, .419):
        mesh.cushion(x, -.086, .85, .865, .126, .169, .021, "ceramic")
    for x, y, height in ((-.429, -.124, .139), (-.367, -.087, .112), (.407, -.115, .167)):
        mesh.lathe(x, y, [(.865, .026), (.874, .028), (.865 + height * .75, .025),
                          (.865 + height * .81, .015), (.865 + height, .014)], "ceramic", 20)
    mesh.tube([(.323, -.138, .866), (.397, -.141, .876), (.479, -.126, .867)],
              [.007, .011, .008], "post", 9)
    return mesh


def _recline_back(mesh, y, low, high, tilt, material, width=.53):
    back = MeshBuffer()
    back.cushion(0, 0, low, high, width, .143, .063, material)
    mesh.merge(back, lambda x, v, z: (x, y + v + tilt * (z - low), z))


def _salon_chair():
    mesh = MeshBuffer()
    mesh.lathe(0, 0, [(0, .228), (.012, .274), (.027, .287), (.045, .254),
                       (.069, .121), (.078, .082)], "metal", 32)
    mesh.lathe(0, 0, [(.070, .081), (.215, .081), (.231, .060),
                       (.496, .054), (.516, .113)], "metal", 24)
    mesh.cushion(0, -.009, .478, .592, .626, .542, .075, "equipment")
    mesh.cushion(0, .002, .559, .636, .595, .522, .079, "fabric")
    _recline_back(mesh, -.218, .568, 1.122, -.23, "fabric", .565)
    mesh.cushion(0, -.299, 1.082, 1.169, .302, .126, .050, "fabric")
    for x in (-.31, .31):
        mesh.tube([(x, -.170, .541), (x, -.165, .734), (x, .166, .734),
                   (x, .174, .555)], .021, "metal", 12)
        mesh.cushion(x, .004, .728, .774, .085, .385, .024, "equipment")
        mesh.tube([(x * .70, .189, .514), (x * .75, .400, .253),
                   (x * .75, .482, .239)], .020, "metal", 10)
    mesh.cushion(0, .448, .209, .251, .501, .173, .021, "equipment")
    for x in (-.165, -.082, 0, .082, .165):
        mesh.box(x - .011, x + .011, .398, .495, .247, .255, "metal")
    mesh.tube([(.052, -.022, .412), (.261, -.038, .372), (.383, -.041, .374)],
              .013, "metal", 12)
    mesh.tube([(.356, -.041, .374), (.406, -.041, .374)], .020, "frame", 12)
    return mesh


def _wash_unit():
    mesh = MeshBuffer()
    mesh.cushion(0, .031, 0, .057, .560, .471, .045, "equipment")
    mesh.cushion(0, .071, .050, .807, .429, .360, .072, "equipment")
    _vessel(mesh, 0, 0, .327, .316,
            [(.755, .53, 0), (.800, .70, 0), (.897, .93, 0),
             (1.005, 1, .38), (1.039, .99, 1), (1.044, .94, 1),
             (1.031, .865, 1), (.965, .79, .31), (.877, .57, 0),
             (.844, .14, 0)], "ceramic", 40, .096)
    mesh.circle(0, 0, .843, .850, .032, "metal", 20)
    for i in (-1, 0, 1):
        mesh.box(i * .013 - .002, i * .013 + .002, -.016, .016, .850, .853, "post")
    mesh.tube([(0, .275, 1.018), (0, .275, 1.103), (0, .247, 1.139),
               (0, .196, 1.144), (0, .161, 1.122), (0, .154, 1.100)], .015, "metal", 12)
    mesh.tube([(.184, .132, .926), (.227, .148, .880), (.230, .068, .838),
               (.218, -.010, .864), (.208, -.060, .943)], .008, "frame", 10)
    mesh.tube([(.207, -.057, .934), (.194, -.080, .979)], .017, "metal", 12)
    mesh.cushion(0, -.686, 0, .065, .509, .509, .061, "equipment")
    mesh.cushion(0, -.686, .062, .481, .303, .336, .053, "equipment")
    mesh.cushion(0, -.695, .46, .548, .589, .546, .083, "fabric")
    _recline_back(mesh, -.551, .485, .965, .65, "fabric", .590)
    for x in (-.287, .287):
        mesh.tube([(x, -.833, .485), (x, -.835, .624), (x, -.523, .685),
                   (x, -.464, .588)], .019, "metal", 12)
        mesh.cushion(x, -.693, .622, .677, .078, .309, .024, "equipment")
    mesh.tube([(-.176, -.885, .465), (-.176, -1.003, .257), (.176, -1.003, .257),
               (.176, -.885, .465)], .018, "iron", 10)
    return mesh


def _cart():
    mesh = MeshBuffer()
    for x in (-.222, .222):
        for y in (-.157, .157):
            mesh.tube([(x - .019, y, .032), (x + .019, y, .032)], .032, "frame", 12)
            mesh.tube([(x, y, .038), (x, y, .811)], .015, "metal", 8)
    for z in (.148, .399, .746):
        mesh.cushion(0, 0, z, z + .033, .492, .364, .033, "equipment")
        for x in (-.229, .229):
            mesh.box(x - .010, x + .010, -.163, .163, z + .029, z + .064, "iron")
        for y in (-.163, .163):
            mesh.box(-.219, .219, y - .010, y + .010, z + .029, z + .064, "iron")
    mesh.tube([(-.226, .154, .763), (-.226, .186, .847), (.226, .186, .847),
               (.226, .154, .763)], .014, "metal", 10)
    mesh.lathe(-.118, .014, [(.779, .036), (.801, .041), (.892, .041),
                           (.919, .021), (.946, .019)], "linen", 16)
    mesh.cushion(.101, -.015, .779, .819, .195, .175, .025, "lining")
    return mesh


def _salon(room):
    columns = _columns(room.width, 1.60, 4, .35)
    if not columns or room.depth < 1.99:
        return _compact(room, "理发工具及毛巾柜", "towels")
    y = room.depth - .345
    for i, x in enumerate(columns, 1):
        room.emit(f"salon-console-{i:02d}", f"理发镜台、抽屉与摆件 {i:02d}", _salon_console(), x, y)
        room.emit(f"salon-chair-{i:02d}", f"液压理发椅、靠背、扶手和脚踏 {i:02d}",
                  _salon_chair(), x, y - 1.17)
    if room.depth >= 4.05:
        wash_columns = _columns(room.width * .65, 1.37, 2)
        for i, local_x in enumerate(wash_columns or [room.width * .325], 1):
            room.emit(f"salon-wash-{i:02d}", f"开口洗头盆、龙头与后倾洗头椅 {i:02d}",
                      _wash_unit(), room.width * .08 + local_x, 1.30)
        if room.width >= 4.55:
            room.emit("salon-cart", "三层移动推车、实轮与分装耗材", _cart(),
                      room.width - .97, 1.47)
            room.emit("salon-cabinet", "清洁毛巾与耗材柜", _cabinet(.89, .46, 1.59),
                      room.width - .65, .35, pi)


def _lectern():
    mesh = MeshBuffer()
    mesh.cushion(0, 0, 0, .052, .548, .443, .037, "iron")
    mesh.box(-.145, .145, -.126, .125, .043, 1.087, "panelling")
    mesh.cushion(0, -.124, .24, .909, .291, .074, .027, "lining")
    for x in (-.27, .22):
        mesh.box(x, x + .05, -.173, .185, 1.00, 1.057, "panelling",
                 matrix=lambda a, b, c: (a, b, c + (b + .12) * .32))
    mesh.box(-.274, .274, -.175, .187, 1.038, 1.065, "panelling",
             matrix=lambda a, b, c: (a, b, c + (b + .12) * .32))
    mesh.box(-.264, .264, -.170, -.146, 1.039, 1.076, "iron")
    mesh.tube([(.177, .038, 1.097), (.177, .051, 1.204), (.157, -.002, 1.242),
               (.147, -.062, 1.236)], .008, "frame", 9)
    mesh.tube([(.147, -.054, 1.237), (.143, -.081, 1.236)], .012, "frame", 12)
    return mesh


def _presentation_screen():
    mesh = MeshBuffer()
    for x in (-.618, .618):
        mesh.cushion(x, 0, 0, .039, .111, .593, .021, "iron")
        mesh.tube([(x, .018, .032), (x, .018, 1.98)], .024, "iron", 12)
    mesh.box(-.810, .810, -.024, .042, .871, 2.022, "iron")
    mesh.box(-.770, .770, -.029, -.020, .901, 1.984, "linen")
    mesh.box(-.682, .682, -.088, -.024, .865, .896, "metal")
    mesh.tube([(-.465, -.061, .900), (-.292, -.061, .900)], .006, "post", 10)
    return mesh


def _notebooks(z):
    mesh = MeshBuffer()
    for x in (-.39, .37):
        mesh.cushion(x, -.027, z, z + .014, .239, .309, .011, "fabric_shadow")
        _paper(mesh, x + .011, -.016, z + .014, .207, .283)
        mesh.tube([(x + .109, -.134, z + .021), (x + .109, -.008, z + .021)],
                  [.004, .006], "post", 8)
        mesh.lathe(x + .19, .132, [(z, .027), (z + .014, .032), (z + .121, .032),
                                   (z + .151, .022), (z + .175, .021)], "ceramic", 12)
    return mesh


def _flower_demo():
    mesh = MeshBuffer()
    z = .77
    for x, y, size in ((-.46, .06, 1), (.036, -.04, .77), (.387, .085, .86)):
        _vessel(mesh, x, y, .124 * size, .124 * size, [(z, .66, 0), (z + .040, .91, 0),
                (z + .105 * size, 1, 0), (z + .224 * size, .73, 0),
                (z + .237 * size, .76, 0), (z + .238 * size, .66, 0),
                (z + .196 * size, .64, 0), (z + .030, .28, 0)], "ceramic", 24)
        for i in range(5):
            angle = i * tau / 5 + x
            dx = cos(angle) * .11 * size
            dy = sin(angle) * .092 * size
            top = z + .44 * size + .046 * (i % 3)
            mesh.tube([(x, y, z + .03), (x + dx * .39, y + dy * .33, z + .238 * size),
                       (x + dx, y + dy, top)], .0032, "post", 7)
            for j in range(5):
                a = j * tau / 5 + angle
                mesh.cushion(x + dx + .018 * cos(a), y + dy + .018 * sin(a),
                             top - .003, top + .013, .025, .025, .009, "linen")
            mesh.circle(x + dx, y + dy, top - .004, top + .014, .010, "fabric_shadow", 10)
    return mesh


def _training(room):
    columns = _columns(room.width, 1.94, 3, .78)
    if not columns or room.depth < 1.27:
        return _compact(room, "活动培训器材柜", "scores")
    front = room.depth >= 3.55
    rows = min(4, 1 + floor((room.depth - (3.03 if front else 1.27)) / 1.54))
    for row in range(rows):
        y = .88 + row * 1.54
        for column, x in enumerate(columns, 1):
            key = f"{row + 1:02d}-{column:02d}"
            room.emit(f"training-table-{key}", f"可重排折叠活动桌 {key}", _table(1.69, .70, folding=True), x, y)
            room.emit(f"training-supplies-{key}", f"培训桌发放材料与水杯 {key}", _notebooks(.77), x, y)
            for suffix, delta in (("a", -.39), ("b", .39)):
                room.emit(f"training-chair-{key}-{suffix}", f"多功能厅软座椅 {key}-{suffix}",
                          _seat(), x + delta, y - .61)
    if front:
        x = room.width * .32 if room.width > 4.1 else room.width / 2
        y = room.depth - 1.21
        room.emit("training-demo", "插花培训演示活动桌", _table(1.72, .71, folding=True), x, y)
        room.emit("training-floral", "演示用陶瓶与花材", _flower_demo(), x, y)
        x = room.width - .94 if room.width > 3.25 else room.width / 2
        room.emit("training-screen", "落地白板与托盘", _presentation_screen(), x, room.depth - .35, pi)



def _game_board(go):
    mesh = MeshBuffer()
    z = .76
    mesh.cushion(0, 0, z, z + .028, .546, .531, .012, "panelling")
    tick = .025 if go else .052
    cols, rows = (19, 19) if go else (9, 10)
    left, bottom = -(cols - 1) * tick / 2, -(rows - 1) * tick / 2
    top = z + .028
    for row in range(rows):
        y = bottom + row * tick
        mesh.box(left, -left, y - .0006, y + .0006, top, top + .001, "post")
    for i in range(cols):
        x = left + i * tick
        if go or i in (0, cols - 1):
            mesh.box(x - .0006, x + .0006, bottom, -bottom, top, top + .001, "post")
        else:
            for y0, y1 in ((bottom, -tick / 2), (tick / 2, -bottom)):
                mesh.box(x - .0006, x + .0006, y0, y1, top, top + .001, "post")
    if go:
        for x in (-.15, 0, .15):
            for y in (-.15, 0, .15):
                mesh.circle(x, y, top, top + .0013, .0021, "post", 10)
        entries = [
            ((3, 3), (3, 15), (15, 14), (5, 12), (8, 15), (10, 4), (14, 9), (13, 6)),
            ((4, 3), (3, 14), (15, 15), (6, 12), (9, 14), (9, 5), (15, 9), (12, 7)),
        ]
        for side, positions in enumerate(entries):
            for column, row in positions:
                x, y = left + column * tick, bottom + row * tick
                mesh.lathe(x, y, [(top + .001, .007), (top + .003, .0108),
                                  (top + .006, .011), (top + .009, .0088),
                                  (top + .010, .003)], ("frame", "ivory")[side], 12)
    else:
        for y in (bottom + tick, -bottom - tick):
            for side in (-1, 1):
                mesh.tube([(-tick, y - tick * side, top + .001), (tick, y + tick * side, top + .001)],
                          .0008, "post", 6)
        for sign, material in ((-1, "lining"), (1, "stone")):
            for column, row in ((0, 0), (2, 0), (4, 0), (5, 0), (6, 0),
                                (1, 2), (7, 2), (0, 3), (2, 3), (4, 3), (6, 3), (8, 3)):
                x, y = left + column * tick, sign * (bottom + row * tick)
                mesh.lathe(x, y, [(top + .001, .018), (top + .004, .020), (top + .012, .020),
                                  (top + .015, .018), (top + .015, .015),
                                  (top + .013, .014), (top + .013, .006)], material, 16)
    return mesh


def _chess(room):
    columns = _columns(room.width, 1.31, 5)
    if not columns or room.depth < 2.04:
        return _compact(room, "棋具陈列及收纳柜", "chess")
    y = room.depth / 2
    for i, x in enumerate(columns, 1):
        room.emit(f"chess-table-{i:02d}", f"棋赛桌 {i:02d}", _table(.96, .86, .76), x, y)
        go = bool(i % 2)
        board_name = "十九路围棋盘与棋子" if go else "象棋盘、河界、九宫与圆棋子"
        room.emit(f"chess-board-{i:02d}", f"{board_name} {i:02d}", _game_board(go), x, y)
        for key, side in (("a", -1), ("b", 1)):
            room.emit(f"chess-chair-{i:02d}-{key}", f"对弈椅 {i:02d}-{key}",
                      _seat(), x, y + side * .740, pi if side > 0 else 0)


def _paddle(mesh, x, y, z, direction=1):
    mesh.cushion(x, y, z, z + .014, .152, .173, .055, "equipment")
    mesh.cushion(x, y, z + .013, z + .017, .145, .167, .052, "post")
    mesh.cushion(x, y + .117 * direction, z + .003, z + .024,
                 .034, .127, .012, "panelling")


def _ping_table():
    mesh = MeshBuffer()
    surface = .76
    for sign in (-1, 1):
        y = sign * .688
        mesh.cushion(0, y, .724, surface, 1.525, 1.364, .010, "equipment")
        for x in (-.716, .716):
            mesh.box(x - .026, x + .026, y - .607, y + .607, .656, .725, "iron")
        for dy in (-.613, .613):
            mesh.box(-.728, .728, y + dy - .018, y + dy + .018, .657, .725, "iron")
        for x in (-.752, 0, .752):
            line = .0016 if x == 0 else .008
            mesh.box(x - line, x + line, y - .674, y + .674, surface, surface + .0013, "linen")
        end = sign * 1.352
        mesh.box(-.744, .744, end - .009, end + .009, surface, surface + .0013, "linen")
        for x in (-.62, .62):
            f = sign * .96
            g = sign * .412
            mesh.tube([(x, f, .055), (x, f, .646), (x, g, .666), (x, g, .069)],
                      .021, "iron", 12)
            mesh.tube([(x, f, .31), (x, g, .621)], .014, "metal", 10)
            mesh.tube([(x - .018, f, .036), (x + .018, f, .036)], .036, "frame", 12)
            mesh.lathe(x, g, [(0, .029), (.012, .029), (.016, .017), (.076, .012)], "metal", 12)
        mesh.tube([(-.62, sign * .95, .295), (.62, sign * .95, .295)], .016, "iron", 10)
    for x in (-.791, .791):
        mesh.box(x - .039, x + .039, -.047, .047, .715, .742, "metal")
        mesh.tube([(x, 0, .731), (x, 0, .917)], .013, "iron", 12)
        mesh.circle(x, 0, .910, .928, .018, "iron", 12)
    for i in range(49):
        x = -.781 + 1.562 * i / 48
        mesh.tube([(x, 0, .774), (x, 0, .905)], .0015, "post", 6)
    for i in range(7):
        z = .774 + .131 * i / 6
        mesh.tube([(-.788, 0, z), (.788, 0, z)], .0018, "post", 6)
    mesh.tube([(-.794, 0, .907), (.794, 0, .907)], .005, "linen", 8)
    return mesh


def _ping_equipment():
    mesh = MeshBuffer()
    _paddle(mesh, .270, -.883, .76)
    _paddle(mesh, -.272, .754, .76, -1)
    for x, y in ((.427, -.854), (.379, -.931), (-.173, .917)):
        mesh.lathe(x, y, [(.76, .0012), (.764, .012), (.773, .019),
                          (.781, .020), (.792, .016), (.799, .005), (.800, .0011)],
                   "ceramic", 18)
    return mesh


def _pingpong(room):
    if room.width < 1.75 or room.depth < 2.89:
        return _compact(room, "乒乓球拍与球收纳柜", "paddles")
    columns = _columns(room.width, 2.10, 2) if room.depth >= 4.15 else []
    for i, x in enumerate(columns or [room.width / 2], 1):
        room.emit(f"ping-table-{i:02d}", f"对半折叠球桌、脚轮与球网 {i:02d}",
                  _ping_table(), x, room.depth / 2)
        room.emit(f"ping-rackets-{i:02d}", f"乒乓球拍与乒乓球 {i:02d}",
                  _ping_equipment(), x, room.depth / 2)


def _meeting_table(width, depth):
    mesh = MeshBuffer()
    x, y = width / 2, depth / 2
    mesh.prism([(-x, -y * .66), (-x * .80, -y * .96), (x * .80, -y * .96), (x, -y * .66),
                (x, y * .66), (x * .80, y * .96), (-x * .80, y * .96), (-x, y * .66)],
               .722, .766, "panelling")
    for s in (-1, 1):
        cx = s * x * .69
        mesh.cushion(cx, 0, 0, .043, min(.30, width * .21), depth * .78, .045, "iron")
        mesh.cushion(cx, 0, .040, .724, min(.22, width * .16), depth * .60, .050, "panelling")
    mesh.box(-x * .71, x * .71, -.044, .044, .638, .726, "lining")
    return mesh


def _meeting_equipment():
    mesh = MeshBuffer()
    z = .766
    _paper(mesh, -.247, -.055, z, .285, .206)
    mesh.cushion(.274, .028, z, z + .021, .302, .208, .019, "equipment")
    mesh.box(.128, .42, -.004, .010, z + .009, z + .20, "iron",
             matrix=lambda x, y, h: (x, y + .125 + (h - z) * .22, h))
    mesh.box(.145, .403, -.010, -.002, z + .032, z + .188, "glass_mid",
             matrix=lambda x, y, h: (x, y + .125 + (h - z) * .22, h))
    mesh.cushion(-.113, .125, z, z + .037, .128, .088, .015, "post")
    mesh.tube([(-.115, .133, z + .031), (-.115, .136, z + .147),
               (-.10, .099, z + .199), (-.10, .049, z + .204)], .007, "iron", 9)
    mesh.tube([(-.10, .055, z + .204), (-.10, .023, z + .206)], .012, "frame", 10)
    return mesh


def _meeting(room):
    if room.width < 1.04 or room.depth < 1.18:
        return _compact(room, "会客材料及茶具边柜", "scores")
    width, depth = min(2.85, room.width - .15), min(.96, room.depth * .48)
    both_sides = room.depth >= 2.11
    cx = room.width / 2
    cy = room.depth / 2 if both_sides else room.depth - depth / 2 - .08
    room.emit("meeting-table", "倒角会议桌及双支座", _meeting_table(width, depth), cx, cy)
    if depth >= .48:
        room.emit("meeting-equipment", "会议资料、笔记本终端与话筒", _meeting_equipment(), cx, cy)
    count = 3 if width > 2.48 else 2 if width > 1.65 else 1
    for i in range(count):
        x = cx + (i - (count - 1) / 2) * .67
        room.emit(f"meeting-chair-a{i + 1}", f"会议软座椅 A{i + 1}", _seat(), x, cy - depth / 2 - .247)
        if both_sides:
            room.emit(f"meeting-chair-b{i + 1}", f"会议软座椅 B{i + 1}",
                      _seat(), x, cy + depth / 2 + .247, pi)


def _storage_rack():
    mesh = MeshBuffer()
    for x in (-.425, .425):
        for y in (-.196, .196):
            mesh.circle(x, y, 0, .022, .034, "iron", 12)
            mesh.box(x - .024, x + .024, y - .024, y + .024, .018, 1.779, "iron")
            for i in range(8):
                z = .228 + .196 * i
                mesh.circle(x, y, z, z + .014, .029, "metal", 12)
    for index, z in enumerate((.193, .545, .955, 1.362)):
        mesh.box(-.442, .442, -.212, .212, z, z + .028, "lining")
        mesh.box(-.441, .441, -.220, -.193, z - .031, z + .013, "metal")
        for x in (-.210, .211):
            b = z + .028
            if index % 2:
                mesh.cushion(x, .026, b, b + .189, .323, .291, .032, "equipment")
                mesh.cushion(x, .026, b + .185, b + .208, .342, .302, .025, "lining")
                mesh.tube([(x - .054, -.123, b + .142), (x - .054, -.151, b + .142),
                           (x + .054, -.151, b + .142), (x + .054, -.123, b + .142)],
                          .009, "metal", 10)
            else:
                for h in (0, .043, .086):
                    mesh.cushion(x, 0, b + h, b + h + .044, .304, .284, .026, "fabric")
    mesh.tube([(-.420, .201, .217), (.420, .201, 1.710)], .012, "iron", 9)
    mesh.tube([(-.420, .209, 1.710), (.420, .209, .217)], .010, "metal", 9)
    return mesh


def _storage(room):
    if min(room.width, room.depth) < .58 or max(room.width, room.depth) < 1.01:
        return _compact(room, "备件收纳柜", "towels")
    if room.depth >= room.width * 1.30 and room.depth >= 1.07:
        for i, y in enumerate(_columns(room.depth, 1.01, 4) or [room.depth / 2], 1):
            room.emit(f"storage-rack-{i:02d}", f"备品层架、布草及带把整理箱 {i:02d}",
                      _storage_rack(), .30, y, pi / 2)
    else:
        for i, x in enumerate(_columns(room.width, 1.01, 4) or [room.width / 2], 1):
            room.emit(f"storage-rack-{i:02d}", f"备品层架、布草及带把整理箱 {i:02d}",
                      _storage_rack(), x, room.depth - .29)



def _toilet():
    mesh = MeshBuffer()
    mesh.cushion(0, -.082, 0, .041, .321, .491, .055, "ceramic")
    mesh.cushion(0, -.025, .038, .249, .262, .399, .069, "ceramic")
    _vessel(mesh, 0, -.105, .209, .283, [(.216, .64, 0), (.254, .83, 0),
            (.368, 1, 0), (.410, 1, 0), (.418, .92, 0), (.409, .82, 0),
            (.371, .75, 0), (.282, .48, 0), (.252, .21, 0)], "ceramic", 32)
    _vessel(mesh, 0, -.108, .206, .279, [(.418, .97, 0), (.432, 1, 0),
            (.450, .98, 0), (.453, .91, 0), (.447, .83, 0),
            (.429, .81, 0), (.418, .84, 0)], "linen", ring=True)
    mesh.cushion(0, .216, .320, .764, .398, .211, .045, "ceramic")
    mesh.cushion(0, .211, .759, .790, .411, .221, .036, "ceramic")
    mesh.circle(.067, .214, .788, .803, .021, "metal", 16)
    for x in (-.106, .106):
        mesh.tube([(x - .034, .148, .434), (x + .034, .148, .434)], .018, "metal", 12)
    return mesh


def _partition():
    mesh = MeshBuffer()
    for x in (-.523, .523):
        for y in (-.560, .360):
            mesh.circle(x, y, 0, .044, .027, "metal", 12)
            mesh.box(x - .016, x + .016, y - .016, y + .016, .032, 1.837, "iron")
        mesh.box(x - .012, x + .012, -.553, .366, .148, 1.803, "lining")
    c, s = cos(.46), sin(.46)

    def door_matrix(x, y, z):
        return -.523 + x * c + y * s, -.560 - x * s + y * c, z

    mesh.box(.029, .716, -.015, .015, .158, 1.771, "panelling", matrix=door_matrix)
    for z in (.394, 1.632):
        mesh.tube([(-.520, -.560, z - .038), (-.520, -.560, z + .038)], .022, "metal", 10)
        mesh.box(.006, .077, -.021, .019, z - .023, z + .023, "metal", matrix=door_matrix)
    for side in (-1, 1):
        mesh.tube([door_matrix(.641, side * y, z) for y, z in
                   ((.013, .993), (.045, .993), (.045, 1.078), (.013, 1.078))],
                  .008, "metal", 10)
    return mesh


def _basin():
    mesh = MeshBuffer()
    mesh.cushion(0, .070, 0, .058, .365, .383, .052, "ceramic")
    mesh.cushion(0, .103, .050, .731, .271, .295, .051, "ceramic")
    _vessel(mesh, 0, 0, .303, .235,
            [(.696, .52, 0), (.732, .78, 0), (.814, .98, 0), (.845, 1, 0),
             (.853, .96, 0), (.848, .83, 0), (.814, .74, 0), (.751, .49, 0),
             (.733, .126, 0)], "ceramic")
    mesh.circle(0, 0, .733, .737, .023, "metal", 18)
    mesh.box(-.173, .173, .141, .220, .822, .854, "ceramic")
    mesh.tube([(0, .184, .849), (0, .184, .941), (0, .156, .988),
               (0, .085, .998), (0, .028, .978), (0, .010, .946)], .016, "metal", 14)
    mesh.tube([(.108, .176, .847), (.108, .176, .905), (.146, .156, .915)], .010, "metal", 9)
    for x in (-.277, .277):
        mesh.box(x - .026, x + .026, .205, .296, 0, .048, "iron")
        mesh.box(x - .014, x + .014, .253, .286, .039, 1.838, "metal")
    _portrait_slab(mesh, .607, 1.155, 1.849, .220, .268, "iron")
    _portrait_slab(mesh, .557, 1.188, 1.817, .211, .225, "glass_light")
    return mesh


def _washroom(room):
    if room.width < .72 or room.depth < .88:
        return _compact(room, "盥洗洁具与耗材柜", "towels")
    stalls = min(4, max(1, floor((room.width - 1.70) / 1.22)))
    x0 = .62 if room.width >= 1.88 else room.width / 2
    for i in range(stalls):
        x, y = x0 + i * 1.23, room.depth - .43
        room.emit(f"toilet-{i+1:02d}", f"落地坐便器、开口水封与冲水箱 {i+1:02d}", _toilet(), x, y)
        if room.width >= 2.84 and room.depth >= 1.67:
            room.emit(f"toilet-partition-{i+1:02d}", f"厕间隔板、斜开门与五金 {i+1:02d}",
                      _partition(), x, y)
    if room.width >= 1.88:
        sink_count = 2 if room.width - (x0 + (stalls - 1) * 1.23) >= 2.35 else 1
        for i in range(sink_count):
            room.emit(f"washbasin-{i+1:02d}", f"立柱盆、水龙头与镜框 {i+1:02d}",
                      _basin(), room.width - .43 - i * .85, room.depth - .355)


def _reception_desk():
    mesh = _table(1.50, .653, .91)
    mesh.box(-.665, .671, -.292, -.247, .107, .812, "lining")
    mesh.cushion(0, -.282, .345, .717, 1.347, .062, .047, "panelling")
    mesh.box(.322, .661, -.053, .288, .612, .869, "panelling")
    for h in (.630, .746):
        mesh.box(.333, .650, .266, .291, h, h + .103, "alt")
        mesh.tube([(.439, .288, h + .068), (.439, .310, h + .068),
                   (.553, .310, h + .068), (.553, .288, h + .068)], .006, "metal", 8)
    mesh.cushion(-.228, -.029, .91, .931, .338, .190, .022, "equipment")
    mesh.box(-.243, -.210, -.050, -.017, .931, 1.108, "iron")
    mesh.box(-.467, .010, -.060, -.021, 1.015, 1.309, "equipment")
    mesh.box(-.443, -.016, -.028, -.015, 1.039, 1.284, "glass_mid")
    mesh.cushion(-.230, .157, .910, .930, .353, .141, .015, "equipment")
    for row in range(4):
        for i in range(12):
            x, y = -.377 + i * .026, .108 + row * .027
            mesh.box(x, x + .019, y, y + .016, .928, .935, "ivory")
    mesh.cushion(.045, .165, .911, .948, .057, .092, .025, "equipment")
    _paper(mesh, .374, .020, .910, .245, .171)
    return mesh


def _wait_bench():
    mesh = MeshBuffer()
    for x in (-.658, .658):
        for y in (-.222, .222):
            mesh.circle(x, y, 0, .021, .026, "frame", 12)
            mesh.tube([(x, y, .017), (x, y * .91, .464)], .019, "iron", 10)
        mesh.tube([(x, -.219, .411), (x, -.167, .640), (x, .169, .640),
                   (x, .208, .415)], .017, "iron", 10)
    mesh.tube([(-.674, -.09, .406), (.674, -.09, .406)], .023, "iron", 12)
    mesh.tube([(-.674, .09, .406), (.674, .09, .406)], .023, "iron", 12)
    for x in (-.452, 0, .452):
        mesh.cushion(x, .010, .415, .494, .436, .509, .047, "fabric")
        mesh.tube([(x, -.195, .411), (x, -.233, .716)], .023, "iron", 10)
        back = MeshBuffer()
        _recline_back(back, -.202, .544, .821, -.22, "fabric", .425)
        mesh.merge(back, lambda a, b, z: (x + a, b, z))
    return mesh


def _tea_cabinet():
    mesh = _cabinet(.94, .46, .82)
    mesh.cushion(0, 0, .82, .846, .688, .283, .027, "ceramic")
    _vessel(mesh, -.185, .026, .089, .089, [(.846, .65, 0), (.874, .95, 0),
            (.935, 1, 0), (.997, .74, 0), (1.013, .56, 0), (1.020, .31, 0)],
            "ceramic", 24)
    mesh.tube([(-.245, .030, .891), (-.298, .030, .939), (-.281, .030, .981),
               (-.238, .030, .990)], .010, "ceramic", 10)
    mesh.tube([(-.113, .018, .920), (-.076, .014, .947), (-.054, .008, .980)],
              [.019, .015, .011], "ceramic", 10)
    for x in (.020, .119, .221):
        _vessel(mesh, x, .025, .031, .031, [(.846, .70, 0), (.865, .85, 0),
                (.892, 1, 0), (.892, .86, 0), (.870, .66, 0), (.854, .41, 0)],
                "ceramic", 16)
    return mesh


def _reception(room):
    if room.width < 1.70 or room.depth < 1.53:
        return _compact(room, "值班文件与来访资料边柜", "scores")
    x, y = room.width * .40 if room.width >= 4.20 else room.width / 2, room.depth / 2 - .28
    room.emit("reception-desk", "值班台、屏幕与键盘", _reception_desk(), x, y)
    room.emit("reception-chair", "值班软座椅", _seat(), x, y + .66, pi)
    if room.width >= 4.20:
        bench_x = min(room.width - .83, x + 1.84)
        room.emit("reception-bench", "三位候场软座与钢架", _wait_bench(), bench_x, y, pi)
    if room.width >= 5.40:
        room.emit("reception-tea", "茶水柜、壶及杯具", _tea_cabinet(),
                  room.width - .75, room.depth - .36)


def _compact(room, name, content):
    width, depth = min(.78, room.width * .78), min(.39, room.depth * .72)
    height = .78
    mesh = _cabinet(width, depth, height, doors=width >= .45 and depth >= .24)
    if width >= .45 and depth >= .24:
        if content == "ink":
            _brush(mesh, -.15, 0, height + .009, scale=.72)
            _vessel(mesh, .095, 0, .051, .068, [(height, .72, 0), (height + .019, 1, 0),
                    (height + .026, .89, 0), (height + .014, .63, 0),
                    (height + .011, .27, 0)], "stone_dark", 16)
        elif content == "scores":
            _paper(mesh, .02, -.01, height, .316, .208)
        elif content == "chess":
            mesh.cushion(0, 0, height, height + .09, .36, .196, .022, "panelling")
            for x in (-.052, .052, .111):
                mesh.circle(x, 0, height + .09, height + .105, .018, "stone", 16)
        elif content == "paddles" and depth >= .28:
            _paddle(mesh, .044, -.046, height)
        else:
            mesh.cushion(0, 0, height, height + .050, .325, .198, .021, "fabric")
    room.emit("compact-supplies", name, mesh, room.width / 2, room.depth / 2)


FITOUTS = {
    "calligraphy": (_calligraphy, "610-301"),
    "keyboard": (_keyboard, "610-303"),
    "salon": (_salon, "610-HIST-LEASE"),
    "training": (_training, "610-L2-TRAINING"),
    "chess": (_chess, "610-CHESS"),
    "pingpong": (_pingpong, "610-PROGRAM"),
    "meeting": (_meeting, "610-PROGRAM"),
    "storage": (_storage, "610-PROGRAM"),
    "toilet": (_washroom, "610-PROGRAM"),
    "washroom": (_washroom, "610-PROGRAM"),
    "reception": (_reception, "610-PROGRAM"),
}


def fitout(b, n, roomkey, use, rect):
    """Populate a registered room within (xmin, xmax, ymin, ymax, floor_z)."""
    xmin, xmax, ymin, ymax, _ = rect
    if not all(isfinite(value) for value in rect) or xmax <= xmin or ymax <= ymin:
        raise ValueError(f"{roomkey}: invalid fixture rectangle {rect}")
    layout, source = FITOUTS[use]
    width, depth = xmax - xmin, ymax - ymin
    rotate = (use == "keyboard" and depth > width) or (use == "pingpong" and width > depth)
    layout(RoomFitout(b, n, roomkey, source, rect, rotate))
