"""Shop-by-shop fit-out. All quantities and furniture positions are proposal values."""

from dataclasses import dataclass
import math
import random

from basis275 import DEPTH, GROUND_UNITS, L1_LINTEL, L2, ROOF_UNDERSIDE, UPPER_UNITS
from mesh275 import Assembly, along_prism, rounded_path


def table(mesh, a, b, c, d, z, height, top="light_wood", legs="charcoal"):
    q = z + height
    mesh.box((a, b, c, d, q - .049, q), top)
    for s in (a + .077, b - .077):
        for y in (c + .076, d - .076):
            mesh.box((s - .022, s + .022, y - .022, y + .022, z, q - .044), legs)
    for s in (a + .076, b - .076):
        mesh.box((s - .016, s + .016, c + .078, d - .077, q - .121, q - .048), legs)


def worktop(mesh, a, b, c, d, z, height, top="laminate", side="light_wood"):
    q = z + height
    mesh.box((a, b, c, d, q - .041, q), top)
    mesh.box((a + .028, b - .024, c + .039, d - .027, z + .083, q - .041), side)
    mesh.box((a + .043, b - .036, c + .082, d - .045, z, z + .086), "charcoal")
    if d - c > 1.23:
        count = max(2, round((d - c) / .48))
        for i in range(count):
            y = c + (d - c) * (i + .5) / count
            mesh.box((b - .011, b + .021, y - .188, y + .188, z + .14, q - .049), side)
            mesh.tube(((b + .023, y - .074, q - .144), (b + .023, y + .074, q - .144)), .007, "stainless", 8)


def rack(mesh, a, b, c, d, z, levels, mat="laminate"):
    height = max(levels) + .19
    for x in (a + .019, b - .019):
        for y in (c + .020, d - .020):
            mesh.box((x - .019, x + .019, y - .020, y + .020, z, z + height), "charcoal")
    for level in levels:
        mesh.box((a + .014, b - .013, c + .015, d - .014, z + level - .024, z + level), mat)
        mesh.box((a + .004, b + .005, c + .023, d - .022, z + level -.014, z + level + .018), "silver_frame")


def chair(mesh, s, d, z, direction=1, padded=False):
    for x in (s - .166, s + .166):
        for y in (d - .155, d + .158):
            mesh.tube(((x, y, z), (x, y, z + .431)), .014, "charcoal", 8)
    seat = "leather" if padded else "light_wood"
    mesh.box((s - .208, s + .207, d - .193, d + .207, z + .427, z + .477), seat)
    y = d + direction * .190
    for x in (s - .161, s + .160):
        mesh.tube(((x, y, z + .448), (x, y + direction * .052, z + .820)), .012, "charcoal", 8)
    mesh.box((s - .184, s + .185, y + direction * .027 - .021, y + direction * .027 + .020,
              z + .629, z + .846), seat)


def monitor(mesh, s, d, z, side=1):
    mesh.box((s - .143, s + .143, d - .092, d + .100, z, z + .025), "charcoal")
    mesh.box((s - .033, s + .032, d - .028, d + .027, z + .022, z + .202), "silver_frame")
    mesh.box((s - .264, s + .262, d - .034, d + .033, z + .145, z + .484), "charcoal")
    y = d + side * .035
    mesh.box((s - .242, s + .240, y - .004, y + .004, z + .165, z + .466), "screen")
    ay = d + .221 * side
    mesh.box((s - .171, s + .172, ay - .068, ay + .067, z, z + .019), "charcoal")
    for i in range(3):
        key = ay - .045 + i * .038
        mesh.box((s - .152, s + .149, key - .008, key + .008, z + .017, z + .023), "stainless")


def bins(mesh, a, b, c, d, z, h, color):
    mesh.box((a, b, c, d, z, z + .025), color)
    for x in ((a, a + .017), (b - .017, b)):
        mesh.box((*x, c + .016, d - .016, z + .022, z + h), color)
    for y in ((c, c + .018), (d - .018, d)):
        mesh.box((a, b, *y, z + .022, z + h), color)


def cup(mesh, x, y, z, height, radius, color):
    profile = [(radius * .78, 0), (radius, height), (radius - .004, height),
               (radius * .78 - .003, .013)]
    sides = 16
    vertices = [
        (x + r * math.cos(math.tau * i / sides), y + r * math.sin(math.tau * i / sides), z + h)
        for r, h in profile for i in range(sides)
    ]
    faces = [tuple(range(sides - 1, -1, -1))]
    for j in range(len(profile) - 1):
        row0, row1 = sides * j, sides * (j + 1)
        faces.extend((row0 + i, row0 + (i + 1) % sides, row1 + (i + 1) % sides, row1 + i) for i in range(sides))
    faces.append(tuple(range(len(vertices) - sides, len(vertices))))
    mesh.add((vertices, faces), color)


def boxes_on(mesh, a, b, c, d, z, seed, mode="boxes"):
    rng = random.Random(seed)
    palette = ("product_coral", "product_blue", "product_gold", "product_green", "paper_panel")
    for i in range(max(2, int((d - c) / .16))):
        x = rng.uniform(a + .085, b - .085)
        y = c + .08 + .16 * i
        pick = palette[(i + seed) % len(palette)]
        h = rng.uniform(.115, .244)
        if mode == "bottles":
            r = rng.uniform(.032, .051)
            mesh.tube(((x, y, z), (x, y, z + h)), r, pick, 10)
            mesh.tube(((x, y, z + h - .016), (x, y, z + h + .023)), r * .57, "cream_tile", 10)
        else:
            if mode == "books":
                size = (.122, rng.uniform(.042, .059))
            else:
                size = (rng.uniform(.089, .136), rng.uniform(.062, .105))
            mesh.box((x - size[0] * .5, x + size[0] * .5, y - size[1] * .5, y + size[1] * .5, z, z + h), pick)
            mesh.box((x - size[0] * .5 - .004, x - size[0] * .5 + .003, y - size[1] * .32,
                      y + size[1] * .32, z + h * .30, z + h * .60), "paper_panel")


@dataclass
class Store:
    unit: object
    z: float
    model: object

    @property
    def left(self):
        return self.unit.start + .18

    @property
    def right(self):
        return self.unit.end - .19

    @property
    def middle(self):
        return self.unit.center

    def add(self, item, name, mesh, role="furniture"):
        return mesh.finish(self.model, name, self.unit.id + "." + item, role,
                           zone="interior", layer=self.unit.id[:2], room=self.unit.id, walk="obstacle",
                           sources=(self.unit.claim, "DESIGN-275"))

    def lights(self):
        lower = self.unit.id.startswith("L1-")
        plane = L2 - .234 if lower else ROOF_UNDERSIDE
        d0 = self.unit.recess + .39
        a, b, s = self.left, self.right, self.middle
        lights = Assembly()
        for d in (d0 + .67, 3.74, 5.34):
            lights.box((s - .503, s + .516, d - .106, d + .106, plane - .108, plane + .009), "silver_frame")
            lights.box((s - .467, s + .474, d - .087, d + .087, plane - .122, plane - .104), "light_opal")
        self.add("ceiling_lights", "室内实体灯盘", lights, "equipment")
        if lower:
            self.model.box("店内平顶收口", self.unit.id + ".ceiling", (a - .078, b + .090, d0 - .30, DEPTH - .170,
                                                                     L1_LINTEL - .012, L2 - .229),
                           "plaster", "ceiling", zone="interior", layer="L1-CEILING", sources=("DESIGN-275",))


def produce(s):
    a, b, z = s.left, s.right, s.z
    crates = Assembly()
    for x0, x1, y0, y1, h, pattern in (
        (a + .10, a + .97, 1.13, 3.46, .767, "product_coral"),
        (a + .10, a + .97, 3.60, 5.47, .835, "product_gold"),
        (b - .83, b - .095, 3.05, 4.59, .820, "product_green"),
    ):
        table(crates, x0, x1, y0, y1, z, h, "veneer")
        for bay in range(max(2, round((y1 - y0) / .46))):
            d = y0 + .081 + bay * .37
            bins(crates, x0 + .051, x1 - .051, d + .020, d + .371, z + h, .084, "light_wood")
            for i in range(4):
                for j in range(3):
                    x = x0 + .142 + i * (x1 - x0 - .29) / 3
                    depth = d + .073 + j * .106
                    f = .078 if (i + j + bay) % 3 else .094
                    crates.oval((x, depth, z + h + .024 + f * .5), (f, f * .97, f * .89), pattern, 10, 5)
                    if pattern == "product_coral":
                        crates.tube(((x, depth, z + h + .022 + f * .94), (x + .005, depth, z + h + .037 + f * .94)),
                                    .004, "product_green", 6)
    s.add("produce", "鲜果陈列架、实箱与果品", crates)

    till = Assembly()
    worktop(till, b - 1.42, b - .14, 5.09, 5.79, z, .924, "laminate", "veneer")
    monitor(till, b - .63, 5.42, z + .924, -1)
    till.box((b - 1.24, b - .96, 5.17, 5.43, z + .924, z + .970), "stainless")
    till.box((b - 1.18, b - 1.02, 5.21, 5.39, z + .968, z + 1.017), "charcoal")
    s.add("scale_and_till", "收款台与台秤", till, "equipment")


def spectacles(mesh, x, d, z):
    # Two curved eye rims and a nose bridge. A shallow sample tray carries the rims.
    for y in (d - .032, d + .032):
        lens = [(x, y + .026 * math.cos(2 * math.pi * j / 16), z + .018 * math.sin(2 * math.pi * j / 16)) for j in range(17)]
        lens[-1] = (x - .0007, lens[-1][1], lens[-1][2])
        mesh.tube(lens, .0018, "charcoal", 6)
    mesh.tube(((x, d - .009, z + .003), (x, d, z + .010), (x, d + .009, z + .003)), .002, "charcoal", 6)


def optical(s):
    a, b, z = s.left, s.right, s.z
    displays = Assembly()
    rack(displays, a + .081, a + .493, 1.25, 5.13, z, (.17, .69, 1.08, 1.45, 1.80))
    for level in (.69, 1.08, 1.45, 1.80):
        for i in range(18):
            d = 1.36 + .203 * i
            displays.box((a + .360, a + .467, d - .077, d + .074, z + level, z + level + .016), "paper_panel")
            spectacles(displays, a + .442, d, z + level + .036)
    worktop(displays, b - .809, b - .095, 2.52, 4.62, z, .89, "laminate", "light_wood")
    displays.box((b - .770, b - .129, 2.56, 4.58, z + .893, z + .907), "glass")
    for i in range(6):
        spectacles(displays, b - .666, 2.70 + .305 * i, z + .928)
    s.add("eyewear_display", "成排镜架与实心展柜", displays)

    exam = Assembly()
    table(exam, a + 1.17, b - 1.22, 5.24, 5.86, z, .740, "laminate")
    x = s.middle
    exam.box((x - .163, x + .159, 5.40, 5.72, z + .74, z + .802), "cream_tile")
    exam.box((x - .105, x + .102, 5.46, 5.69, z + .801, z + 1.095), "cream_tile")
    exam.tube(((x, 5.49, z + 1.025), (x, 5.378, z + 1.025)), .050, "charcoal", 16)
    exam.tube(((x - .082, 5.369, z + .873), (x - .082, 5.37, z + 1.114)), .016, "stainless", 10)
    chair(exam, x, 4.78, z, -1, True)
    s.add("optometry", "验光台、镜筒、托架与受检座", exam, "equipment")


def stationery(s):
    a, b, z = s.left, s.right, s.z
    shelves = Assembly()
    rack(shelves, a + .119, a + .679, 1.32, 5.32, z, (.22, .57, .92, 1.29, 1.66, 1.98))
    rack(shelves, b - .690, b - .113, 1.14, 4.42, z, (.20, .61, 1.01, 1.45, 1.89))
    for i, h in enumerate((.22, .57, .92, 1.29, 1.66, 1.98)):
        boxes_on(shelves, a + .132, a + .648, 1.38, 5.27, z + h, 30 + i, "books")
    for i, h in enumerate((.20, .61, 1.01, 1.45, 1.89)):
        boxes_on(shelves, b - .675, b - .128, 1.25, 4.33, z + h, 40 + i)
    s.add("stationery_racks", "文具壁架、笔盒与本册", shelves)
    checkout = Assembly()
    worktop(checkout, b - 1.47, b - .12, 4.81, 5.52, z, .89, "laminate", "wine")
    monitor(checkout, b - .62, 5.05, z + .89, -1)
    chair(checkout, b - .58, 5.92, z, 1, True)
    s.add("register", "文具收款柜台", checkout, "equipment")


def repair(s):
    a, b, z = s.left, s.right, s.z
    bench = Assembly()
    worktop(bench, a + .19, b - .13, 5.21, 5.95, z, .924, "grey_floor", "veneer")
    for i in range(3):
        x = a + .51 + i * .71
        bins(bench, x - .225, x + .221, 5.78, 5.94, z + .924, .116, "product_blue")
    x = s.middle + .14
    bench.box((x - .276, x + .241, 5.24, 5.63, z + .924, z + .937), "plume")
    bench.box((x - .191, x + .119, 5.292, 5.470, z + .938, z + .950), "charcoal")
    bench.box((x + .291, x + .466, 5.419, 5.610, z + .924, z + 1.049), "product_blue")
    bench.box((x + .302, x + .447, 5.409, 5.426, z + .955, z + 1.018), "screen")
    bench.tube(rounded_path(((x + .367, 5.429, z + .972), (x + .363, 5.334, z + .944),
                             (x + .187, 5.311, z + .943), (x + .077, 5.322, z + .945)), .057), .009, "charcoal", 10)
    chair(bench, x, 4.70, z, -1)
    s.add("diagnostic_bench", "维修台、表头和工具托盘", bench, "equipment")
    stock = Assembly()
    rack(stock, b - .813, b - .136, 1.64, 4.32, z, (.20, .61, .98, 1.38, 1.81))
    for i, h in enumerate((.20, .61, .98, 1.38, 1.81)):
        boxes_on(stock, b - .788, b - .158, 1.72, 4.22, z + h, 76 + i)
    s.add("parts_shelves", "维修配件柜架", stock)


def photo(s):
    a, b, z = s.left, s.right, s.z
    studio = Assembly()
    x = s.middle + .075
    cloth = [(5.063, z + .009), (5.69, z + .009), (5.82, z + .066), (5.922, z + .213),
             (5.946, z + .452), (5.946, z + 2.315), (5.975, z + 2.315), (5.975, z + .453),
             (5.949, z + .203), (5.848, z + .052), (5.697, z + .001), (5.063, z + .001)]
    studio.add(along_prism(a + .19, b - .21, cloth), "product_blue")
    studio.tube(((a + .177, 5.951, z + 2.306), (b - .197, 5.951, z + 2.306)), .030, "charcoal", 14)
    for pos in (a + .195, b - .213):
        studio.tube(((pos, 5.951, z + .007), (pos, 5.951, z + 2.318)), .015, "charcoal", 10)
        studio.box((pos - .086, pos + .085, 5.859, 6.032, z, z + .017), "charcoal")
    chair(studio, x, 5.40, z + .012, 1)
    for u, v in ((x - .259, 4.393), (x + .235, 4.399), (x, 3.920)):
        studio.tube(((u, v, z), (x, 4.241, z + 1.296)), .017, "charcoal", 8)
    studio.box((x - .126, x + .131, 4.166, 4.394, z + 1.289, z + 1.430), "charcoal")
    studio.tube(((x, 4.382, z + 1.357), (x, 4.504, z + 1.357)), .059, "rubber", 16)
    studio.tube(((x, 4.500, z + 1.357), (x, 4.529, z + 1.357)), .046, "glass", 16)
    for u in (a + .377, b - .401):
        for foot in (u - .138, u + .142):
            studio.tube(((foot, 4.635, z), (u, 4.609, z + .466)), .013, "charcoal", 8)
        studio.tube(((u, 4.632, z), (u, 4.609, z + 1.435)), .014, "charcoal", 8)
        studio.box((u - .173, u + .173, 4.564, 4.665, z + 1.369, z + 1.755), "charcoal")
        studio.box((u - .150, u + .151, 4.661, 4.674, z + 1.394, z + 1.724), "light_opal")
    s.add("camera_studio", "弧底布景、相机镜头、灯架与坐椅", studio, "equipment")
    desk = Assembly()
    worktop(desk, a + .085, a + .836, 1.63, 2.976, z, .906, "laminate", "veneer")
    monitor(desk, a + .437, 2.47, z + .906, -1)
    s.add("photo_counter", "照相馆接待柜台与终端", desk)


def supplies(s):
    a, b, z = s.left, s.right, s.z
    display = Assembly()
    rack(display, a + .108, a + .639, 1.16, 5.71, z, (.19, .52, .90, 1.31, 1.71))
    rack(display, b - .697, b - .11, 1.42, 4.44, z, (.20, .61, .97, 1.42, 1.78))
    for i, h in enumerate((.19, .52, .90, 1.31, 1.71)):
        boxes_on(display, a + .124, a + .614, 1.23, 5.62, z + h, i + 24, "bottles" if i < 2 else "boxes")
    for i, h in enumerate((.20, .61, .97, 1.42, 1.78)):
        boxes_on(display, b - .675, b - .127, 1.48, 4.35, z + h, i + 37, "bottles" if i % 2 else "boxes")
    s.add("supplies_shelves", "分类陈列架和标准日用品", display)
    checkout = Assembly()
    worktop(checkout, b - 1.46, b - .147, 4.81, 5.49, z, .914, "laminate", "plume")
    monitor(checkout, b - .66, 5.20, z + .914, -1)
    s.add("service_counter", "生活用品服务柜台", checkout, "equipment")


def gifts(s):
    a, b, z = s.left, s.right, s.z
    show = Assembly()
    rack(show, a + .11, a + .663, 1.45, 5.68, z, (.20, .62, 1.04, 1.48, 1.94), "light_wood")
    worktop(show, b - .930, b - .139, 2.12, 5.59, z, .897, "laminate", "light_wood")
    for i, h in enumerate((.20, .62, 1.04, 1.48, 1.94)):
        boxes_on(show, a + .138, a + .631, 1.54, 5.57, z + h, i + 52, "books" if i > 1 else "boxes")
    for i in range(11):
        d = 2.25 + .27 * i
        x = b - .405
        cup(show, x, d, z + .898, .104, .042, "cream_tile")
        show.tube(rounded_path(((x + .034, d, z + .980), (x + .071, d, z + .982),
                                 (x + .073, d, z + .929), (x + .034, d, z + .927)), .018), .006, "cream_tile", 9)
    s.add("gifts_display", "文创柜架、包装与纪念杯", show)
    central = Assembly()
    table(central, s.middle - .55, s.middle + .50, 4.1, 5.00, z, .75, "light_wood")
    for i in range(5):
        x = s.middle - .43 + .185 * i
        central.box((x, x + .142, 4.48, 4.71, z + .75, z + .79 + i * .018), "wine" if i % 2 else "product_blue")
    s.add("gift_island", "岛式礼品陈列桌", central)


def coffee(s):
    a, b, z = s.left, s.right, s.z
    counter = Assembly()
    worktop(counter, a + .124, a + 1.075, 2.18, 5.89, z, .943, "laminate", "navy_fascia")
    gear_x, gear_y, gear_z = a + .582, 4.88, z + .945
    counter.box((gear_x - .278, gear_x + .276, gear_y - .333, gear_y + .324, gear_z, gear_z + .404), "stainless")
    counter.box((gear_x + .273, gear_x + .321, gear_y - .308, gear_y + .305, gear_z + .31, gear_z + .419), "charcoal")
    counter.box((gear_x + .267, gear_x + .350, gear_y - .309, gear_y + .306, gear_z + .006, gear_z + .041), "stainless")
    for d in (gear_y - .168, gear_y + .174):
        counter.tube(((gear_x + .33, d, gear_z + .218), (gear_x + .33, d, gear_z + .33)), .041, "stainless", 14)
        counter.tube(((gear_x + .33, d, gear_z + .244), (gear_x + .455, d, gear_z + .235)), .015, "charcoal", 10)
        cup(counter, gear_x + .323, d, gear_z + .041, .076, .034, "cream_tile")
    counter.box((a + .307, a + .648, 5.45, 5.75, gear_z, gear_z + .212), "charcoal")
    counter.tube(((a + .472, 5.610, gear_z + .201), (a + .472, 5.610, gear_z + .341)), .096, "stainless", 16)
    counter.tube(((a + .472, 5.610, gear_z + .338), (a + .472, 5.610, gear_z + .509)), .073, "mint_glass", 16)
    monitor(counter, a + .561, 2.58, z + .943, -1)
    for i in range(5):
        d = 3.04 + .19 * i
        cup(counter, a + .618, d, z + .944, .102 + .012 * i, .039, "paper_panel")
    s.add("bar_equipment", "咖啡吧台、双头机、磨豆机、杯具和收银", counter, "equipment")
    bench = Assembly()
    worktop(bench, b - .494, b - .073, 1.50, 3.52, z, .473, "veneer", "light_wood")
    table(bench, b - 1.417, b - .806, 4.11, 4.79, z, .752, "veneer")
    chair(bench, b - 1.13, 5.10, z, 1)
    s.add("coffee_wait", "咖啡等候长凳与双人桌", bench)


def bakery(s):
    a, b, z = s.left, s.right, s.z
    show = Assembly()
    case_left, case_right = a + .151, a + 1.08
    worktop(show, case_left, case_right, 1.20, 4.08, z, .822, "veneer", "bakery_panel")
    for d in (1.256, 2.135, 3.081, 4.036):
        show.box((case_left + .027, case_right - .028, d - .017, d + .022, z + .82, z + 1.423), "bronze_frame")
    show.box((case_right - .024, case_right - .008, 1.24, 4.042, z + .828, z + 1.412), "glass")
    show.box((case_left + .009, case_right - .013, 1.24, 4.042, z + 1.413, z + 1.435), "glass")
    for h in (.874, 1.117, 1.356):
        show.box((case_left + .045, case_right - .045, 1.267, 4.009, z + h - .015, z + h), "silver_frame")
        for i in range(11):
            y = 1.37 + i * .236
            for x in (case_left + .205, case_left + .580):
                f = .021 if i % 2 else .043
                show.oval((x, y, z + h + .041 + f * .16), (.147, .093 + f, .085),
                          "bread" if i % 3 else "bread_dark", 12, 6)
    s.add("bread_display", "三层玻璃烘焙展柜及面包盘", show)
    pay = Assembly()
    worktop(pay, a + .12, a + 1.49, 5.03, 5.77, z, .91, "laminate", "bakery_panel")
    monitor(pay, a + .885, 5.42, z + .91, -1)
    s.add("bakery_checkout", "烘焙包装及结账台", pay, "equipment")


def bakery_prep(s):
    a, b, z = s.left, s.right, s.z
    metals = Assembly()
    table(metals, a + .305, a + 1.69, 5.26, 5.83, z, .912, "stainless", "stainless")
    table(metals, b - .841, b - .114, 2.26, 4.21, z, .920, "stainless", "stainless")
    x = b - .479
    metals.box((x - .286, x + .288, 4.86, 5.48, z + .324, z + 1.725), "stainless")
    for i in range(3):
        h = z + .454 + .38 * i
        metals.box((x - .253, x + .251, 4.829, 4.863, h, h + .29), "charcoal")
        metals.box((x - .201, x + .206, 4.822, 4.835, h + .061, h + .222), "glass")
        metals.tube(((x - .196, 4.805, h + .265), (x + .195, 4.805, h + .265)), .012, "stainless", 10)
    for u in (x - .222, x + .224):
        metals.box((u - .049, u + .048, 4.923, 5.403, z, z + .324), "charcoal")
    metals.tube(((x - .205, 3.649, z + .920), (x - .205, 3.837, z + .920)), .077, "silver_frame", 12)
    metals.tube(rounded_path(((x + .224, 3.89, z + .920), (x + .224, 3.89, z + 1.206),
                              (x + .028, 3.89, z + 1.206), (x + .028, 3.89, z + 1.139)), .049), .015, "stainless", 11)
    s.add("oven_and_worktops", "后场烤炉、钢台和水嘴", metals, "equipment")
    trays = Assembly()
    rack(trays, a + .137, a + .732, 1.72, 3.58, z, (.19, .46, .73, 1.01, 1.30, 1.58), "stainless")
    for i, h in enumerate((.19, .46, .73, 1.01, 1.30, 1.58)):
        bins(trays, a + .22, a + .68, 1.87 + (i % 2) * .41, 2.37 + (i % 2) * .41, z + h, .054, "stainless")
    s.add("cooling_trays", "冷却层架和实厚烤盘", trays)


def salon_reception(s):
    a, b, z = s.left, s.right, s.z
    waiting = Assembly()
    worktop(waiting, b - .69, b - .108, 2.62, 4.74, z, .468, "leather", "light_wood")
    waiting.box((b - .214, b - .085, 2.63, 4.73, z + .468, z + .846), "leather")
    table(waiting, b - 1.453, b - .812, 4.07, 4.70, z, .453, "light_wood")
    waiting.box((b - 1.241, b - 1.025, 4.235, 4.488, z + .453, z + .480), "product_green")
    s.add("waiting", "理发等候长凳和边桌", waiting)
    desk = Assembly()
    worktop(desk, a + .12, a + 1.19, 4.69, 5.432, z, .92, "laminate", "navy_fascia")
    monitor(desk, a + .614, 5.05, z + .92, -1)
    s.add("salon_register", "接待台与排队终端", desk, "equipment")


def salon(s):
    a, b, z = s.left, s.right, s.z
    for i, x in enumerate((a + 1.17, a + 2.99, a + 4.83, a + 6.66)):
        station = Assembly()
        table(station, x - .64, x + .642, 5.72, 6.305, z, .806, "light_wood")
        station.box((x - .444, x + .442, 6.281, 6.402, z + .978, z + 2.016), "veneer")
        station.box((x - .401, x + .397, 6.267, 6.289, z + 1.025, z + 1.963), "mirror")
        station.box((x - .039, x + .042, 6.390, DEPTH - .198, z + 1.923, z + 1.974), "stainless")
        station.tube(((x, 5.082, z), (x, 5.082, z + .047)), .244, "charcoal", 18)
        station.tube(((x, 5.082, z + .042), (x, 5.082, z + .506)), .074, "stainless", 14)
        station.box((x - .25, x + .247, 4.874, 5.308, z + .487, z + .619), "leather")
        station.box((x - .241, x + .238, 4.857, 4.952, z + .558, z + 1.061), "leather")
        for p in (x - .28, x + .278):
            station.tube(((p, 5.145, z + .539), (p, 5.145, z + .769)), .019, "stainless", 10)
            station.box((p - .04, p + .041, 4.973, 5.304, z + .745, z + .801), "leather")
        station.tube(rounded_path(((x, 5.235, z + .516), (x, 5.577, z + .272),
                                   (x + .19, 5.577, z + .272)), .067), .023, "stainless", 12)
        s.add(f"salon_station_{i + 1}", "理发镜台、液压转椅、扶手和脚托", station, "equipment")

    wet = Assembly()
    worktop(wet, a + .074, a + .664, 2.35, 4.22, z, .732, "laminate", "charcoal")
    for d in (2.74, 3.801):
        # Basin consists of a rim, back and bottom, with the well left open.
        wet.box((a + .105, a + .635, d - .211, d + .209, z + .731, z + .792), "cream_tile")
        for x0, x1 in ((a + .104, a + .158), (a + .582, a + .632)):
            wet.box((x0, x1, d - .192, d + .190, z + .788, z + .933), "cream_tile")
        for y0, y1 in ((d - .236, d - .182), (d + .178, d + .231)):
            wet.box((a + .107, a + .634, y0, y1, z + .789, z + .916), "cream_tile")
        wet.tube(((a + .421, d, z + .791), (a + .421, d, z + .801)), .031, "stainless", 12)
        chair(wet, a + .908, d, z, 1, True)
    s.add("wash_stations", "洗头盆、实腔与座位", wet, "equipment")


def tailor(s):
    a, b, z = s.left, s.right, s.z
    station = Assembly()
    table(station, a + .207, b - .227, 4.936, 5.652, z, .775, "light_wood")
    x, d, h = s.middle + .18, 5.306, z + .775
    station.box((x - .236, x + .228, d - .178, d + .172, h, h + .069), "cream_tile")
    station.box((x + .106, x + .209, d - .113, d + .111, h + .049, h + .346), "cream_tile")
    station.box((x - .178, x + .211, d - .114, d + .110, h + .247, h + .368), "cream_tile")
    station.box((x - .180, x - .114, d - .063, d + .061, h + .169, h + .256), "cream_tile")
    station.tube(((x - .152, d, h + .073), (x - .152, d, h + .190)), .0034, "stainless", 8)
    station.tube(((x + .088, d + .04, h + .365), (x + .088, d + .04, h + .422)), .021, "wine", 10)
    station.box((x - .126, x + .140, d - .201, d + .115, z + .112, z + .153), "charcoal")
    chair(station, x, 4.48, z, -1, True)
    s.add("sewing_machine", "缝纫机架、踏板、线卷与工作桌", station, "equipment")
    rackunit = Assembly()
    rack(rackunit, b - .665, b - .099, 2.52, 4.08, z, (.234, .644, 1.024, 1.422))
    for i in range(10):
        d = 2.622 + .131 * i
        rackunit.tube(((b - .426, d, z + .644), (b - .426, d, z + .920 + i * .014)), .048,
                     "product_blue" if i % 3 else "product_coral", 10)
    s.add("cloth_stock", "布卷与缝补物料架", rackunit)


def office_reception(s):
    a, b, z = s.left, s.right, s.z
    desk = Assembly()
    worktop(desk, a + .302, b - .331, 4.587, 5.295, z, 1.020, "laminate", "light_wood")
    monitor(desk, s.middle + .621, 4.923, z + 1.020, 1)
    chair(desk, s.middle + .64, 5.74, z, 1)
    s.add("reception_desk", "店务接待长台和终端", desk)
    seats = Assembly()
    for d in (2.618, 3.196, 3.77):
        chair(seats, a + .54, d, z, 1, True)
    s.add("reception_seats", "访客等候椅列", seats)


def office(s):
    a, b, z = s.left, s.right, s.z
    desks = Assembly()
    for x in (a + .83, b - .91):
        table(desks, x - .567, x + .570, 4.54, 5.294, z, .754, "light_wood")
        monitor(desks, x, 4.82, z + .754, 1)
        chair(desks, x, 5.74, z, 1, True)
    s.add("office_workstations", "店务办公桌、电脑和转座", desks, "equipment")
    stock = Assembly()
    rack(stock, a + .124, a + .655, 2.14, 3.69, z, (.18, .58, .98, 1.38, 1.78))
    for i, h in enumerate((.18, .58, .98, 1.38, 1.78)):
        boxes_on(stock, a + .146, a + .633, 2.25, 3.60, z + h, i + 11, "books")
    s.add("office_files", "文件存放架", stock)


def records(s):
    a, b, z = s.left, s.right, s.z
    shelves = Assembly()
    for i, (x0, x1, y0, y1) in enumerate(((a + .113, a + .667, 2.17, 5.57), (b - .722, b - .158, 2.82, 5.47))):
        rack(shelves, x0, x1, y0, y1, z, (.19, .58, .98, 1.389, 1.78))
        for j, h in enumerate((.19, .58, .98, 1.389, 1.78)):
            boxes_on(shelves, x0 + .015, x1 - .017, y0 + .12, y1 - .08, z + h, 52 + i * 5 + j, "books")
    s.add("archive_racks", "资料架与文件盒", shelves)
    desk = Assembly()
    table(desk, s.middle - .662, s.middle + .654, 4.972, 5.705, z, .753)
    chair(desk, s.middle + .19, 4.60, z, -1, True)
    desk.box((s.middle + .265, s.middle + .481, 5.156, 5.469, z + .754, z + .787), "product_blue")
    s.add("archive_desk", "档案整理桌和阅件椅", desk)


def meeting(s):
    z = s.z
    s0, s1 = s.middle - 1.205, s.middle + 1.205
    desk = Assembly()
    table(desk, s0, s1, 4.012, 5.089, z, .759, "light_wood")
    for x in (s0 + .386, s.middle, s1 - .377):
        chair(desk, x, 3.672, z, -1, True)
        chair(desk, x, 5.475, z, 1, True)
    for i in range(4):
        x = s0 + .416 + i * .44
        desk.box((x - .082, x + .081, 4.349, 4.596, z + .759, z + .771), "paper_panel")
    s.add("meeting_table", "会商桌和六座椅", desk)


def staff(s):
    a, b, z = s.left, s.right, s.z
    stock = Assembly()
    rack(stock, b - .743, b - .129, 2.14, 5.695, z, (.21, .64, 1.05, 1.46, 1.87))
    for i, h in enumerate((.21, .64, 1.05, 1.46, 1.87)):
        for j in range(6):
            d = 2.29 + .506 * j
            bins(stock, b - .657, b - .157, d, d + .382, z + h, .197, "cream_tile" if (j + i) % 2 else "plume")
    s.add("stock_rack", "备品架和实心收纳箱", stock)
    work = Assembly()
    table(work, a + .177, a + 1.187, 4.93, 5.684, z, .756)
    chair(work, a + .63, 4.56, z, -1)
    s.add("staff_table", "后勤整理台和工作椅", work)


FITOUT = {
    "produce": produce, "optical": optical, "stationery": stationery, "repair": repair,
    "photo": photo, "supplies": supplies, "gifts": gifts, "coffee": coffee,
    "bakery": bakery, "bakery_prep": bakery_prep, "salon_reception": salon_reception,
    "salon": salon, "tailor": tailor, "office_reception": office_reception,
    "office": office, "records": records, "meeting": meeting, "staff": staff,
}


def furnish(model, grade):
    for unit in (*GROUND_UNITS, *UPPER_UNITS):
        level = grade["unit_floor_z_m"].get(unit.id, L2)
        store = Store(unit, level, model)
        FITOUT[unit.use](store)
        store.lights()
