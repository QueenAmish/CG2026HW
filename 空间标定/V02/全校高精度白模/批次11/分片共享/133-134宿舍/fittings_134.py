"""134 fitted bedrooms and the service uses listed in campus notices."""

import sys

from north_plan import HERE
from bicycle_134 import make_bicycle
from white_mesh import Geometry, frame_opening
from yard_fittings import open_bowl

sys.path.insert(0, str(HERE.parent / "既验独卫参考"))
from south_fittings import toilet_ceramic


def six_beds(templates, builder, room, left, right, z):
    keys = []
    for side, x in ((1, left + .184), (-1, right - .184)):
        for i, y in enumerate((1.493, 3.548, 5.603), 1):
            slot = i if side > 0 else i + 3
            for source, kind, color in templates:
                geom = Geometry()
                geom.add_mirrored(source, lambda p: (x + side * p[0], y + p[1], z + p[2]), side < 0)
                key = f"{room}-{kind}-{slot}"
                builder.create(key, geom, "furniture", color, room=room, fixture=kind, bed_slot=slot,
                               walk="obstacle", src=["D134-FIT", "D134-DESIGN"])
                keys.append(key)
    return keys


def suite_bath(builder, key, left, right, near, far, z, cap, walls, frames):
    # The side door opens off the room vestibule, beside the end of the bed bank.
    station = near + .641
    door = (station - .418, station + .418, z, z + 2.126)
    builder.wall_bands(walls, near, far, right - .049, right + .056, z, cap, [door], axis="y")
    walls.box(left, left + .089, near, far, z, cap)
    walls.box(left + .089, right - .049, near, near + .093, z, cap)
    frame_opening(frames, door, right + .009, .113, axis="y", open_floor=True, width=.029)
    frames.box(right - .624, right - .051, door[1] - .052, door[1] - .015, z + .015, z + 2.101)
    frames.tube((right - .568, door[1] - .052, z + .998),
                (right - .448, door[1] - .052, z + .998), .013)

    wash, toilet, shower = Geometry(), Geometry(), Geometry()
    x, y = left + .332, near + .344
    wash.chamfer_box(x - .11, x + .13, y - .128, y + .129, z, z + .777, .025)
    open_bowl(wash, (x, y), (.195, .213), (.148, .168), (z + .884, z + .774), "rectangle")
    wash.tube((x - .127, y + .101, z + .883), (x - .127, y + .101, z + 1.033), .014, 14)
    wash.tube((x - .127, y + .101, z + 1.027), (x + .018, y + .101, z + 1.027), .014, 14)
    wash.chamfer_box(left + .089, left + .114, y - .212, y + .209, z + 1.046, z + 1.601, .011)
    x, y = left + .352, far - .426
    toilet_ceramic(toilet, x, y, z)
    toilet.chamfer_box(x - .148, x + .149, y + .137, y + .299, z + .386, z + .728, .019)
    toilet.tube((x + .066, y + .239, z + .727), (x + .066, y + .239, z + .754), .020, 18)
    x, y = right - .352, far - .34
    shower.tube((x + .146, y, z + .21), (x + .146, y, z + 2.192), .015, 16)
    shower.tube((x + .146, y, z + 2.192), (x - .061, y, z + 2.192), .015, 16)
    shower.tube((x - .061, y, z + 2.155), (x - .061, y, z + 2.192), .056, 20)
    shower.tube((x + .146, y - .117, z + 1.076), (x + .146, y + .128, z + 1.076), .028, 16)
    shower.chamfer_box(x - .137, x - .029, y - .113, y - .016, z + .002, z + .007, .007)

    result = []
    for geometry, name, material in ((wash, "wash-basin-and-mirror", "ceramic"),
                                      (toilet, "toilet-and-cistern", "ceramic"),
                                      (shower, "shower-and-drain", "metal")):
        component = key + "-" + name
        builder.create(component, geometry, "equipment", material, room=key, fixture=name,
                       walk="obstacle", src=["D134-FIT", "D134-DESIGN"])
        result.append(component)
    return result, station


def service_fittings(builder, room, use, left, right, near, far, z, basis):
    if use == "cycle_repair":
        return cycle_fittings(builder, room, left, right, near, z, basis)
    assembly, contents = Geometry(), Geometry()
    if use == "laundry":
        for j in range(6):
            y = near + .54 + j * .96
            assembly.chamfer_box(left + .26, left + 1.08, y, y + .73, z, z + .91, .038)
            contents.tube((left + 1.08, y + .365, z + .485), (left + 1.127, y + .365, z + .485), .25, 24)
            contents.tube((left + 1.128, y + .365, z + .485), (left + 1.133, y + .365, z + .485), .19, 24)
            contents.chamfer_box(left + 1.08, left + 1.103, y + .41, y + .67, z + .78, z + .86, .010)
            for off in (.22, .44):
                assembly.box(left + .29, left + .412, y + off, y + off + .054, z + .914, z + 1.044)
        workbench(assembly, right - 1.19, right - .25, near + .73, near + 3.58, z, .90)
        kind = "laundry_washers_and_folding_counter"
    elif use == "print":
        for j in range(3):
            y = near + .62 + j * 1.23
            assembly.chamfer_box(left + .23, left + 1.035, y, y + .74, z, z + .99, .028)
            contents.chamfer_box(left + .20, left + 1.08, y - .018, y + .77, z + .995, z + 1.22, .021)
            contents.box(left + .28, left + .88, y + .073, y + .648, z + 1.22, z + 1.265)
            contents.box(left + 1.074, left + 1.128, y + .40, y + .633, z + 1.059, z + 1.153)
            contents.box(left + .363, left + .72, y + .18, y + .413, z + 1.264, z + 1.276)
        workbench(assembly, right - .88, right - .22, near + .93, near + 2.79, z, .76)
        kind = "copiers_and_document_counter"
    else:
        is_short = use == "shoe_repair"
        depth = min(2.33, (far - near) - .94)
        workbench(assembly, left + .24, left + .992, near + .36, near + .36 + depth, z, .83)
        for y in (near + .66, near + 1.40):
            if use == "sewing":
                contents.chamfer_box(left + .37, left + .858, y - .17, y + .198, z + .833, z + .872, .022)
                contents.chamfer_box(left + .425, left + .78, y + .012, y + .173, z + .871, z + 1.192, .027)
                contents.chamfer_box(left + .422, left + .722, y - .132, y + .141, z + 1.127, z + 1.205, .021)
                contents.tube((left + .57, y - .114, z + .885), (left + .57, y - .114, z + 1.132), .006)
            elif use == "shoe_repair":
                contents.chamfer_box(left + .446, left + .899, y - .13, y + .178, z + .833, z + .978, .040)
                contents.chamfer_box(left + .414, left + .691, y - .117, y + .158, z + .972, z + 1.031, .037)
            else:
                contents.chamfer_box(left + .37, left + .84, y - .193, y + .188, z + .836, z + .874, .013)
                contents.chamfer_box(left + .40, left + .48, y - .218, y + .214, z + .872, z + 1.203, .013)
                contents.box(left + .482, left + .495, y - .185, y + .18, z + .901, z + 1.184)
        shelf_a, shelf_b = near + .43, far - (.83 if is_short else 1.05)
        for k in range(4):
            level = z + .15 + .435 * k
            assembly.box(right - .637, right - .22, shelf_a, shelf_b, level, level + .034)
        for y in (shelf_a, shelf_b - .032):
            assembly.box(right - .637, right - .604, y, y + .032, z, z + 1.715)
            assembly.box(right - .253, right - .22, y, y + .032, z, z + 1.715)
        kind = {"electronics": "electronics_bench_and_tools", "sewing": "sewing_machines_and_material_rack",
                "shoe_repair": "shoe_last_and_workbench", "duty": "duty_counter_and_monitor"}[use]
    assembly.add_mirrored(contents, lambda p: p)
    name = room + "-" + kind
    builder.create(name, assembly, "equipment", "furniture", room=room, fixture=kind,
                   walk="obstacle", src=[basis, "D134-DESIGN"])
    return [name]


def workbench(mesh, x0, x1, y0, y1, z, height):
    for x in (x0 + .045, x1 - .046):
        for y in (y0 + .048, y1 - .048):
            mesh.box(x - .027, x + .027, y - .027, y + .027, z, z + height - .039)
    mesh.chamfer_box(x0, x1, y0, y1, z + height - .041, z + height, .025)


def cycle_fittings(builder, room, left, right, near, z, basis):
    x, rear, front = left + .70, near + 1.143, near + 2.357
    frame, tires = make_bicycle(x, rear, front, z)
    frame_end = len(frame.faces)
    frame.add_mirrored(tires, lambda p: p)
    stand, bench, pump = Geometry(), Geometry(), Geometry()
    for side in (-1, 1):
        u = x + side * .113
        stand.chamfer_box(u - .043, u + .043, rear - .172, rear + .195, z, z + .040, .014)
        stand.tube((u, rear - .115, z + .028), (x + side * .031, rear - .057, z + .156), .018, 14)
        stand.tube((u, rear + .126, z + .027), (x + side * .030, rear + .092, z + .135), .017, 14)
        stand.tube((x + side * .031, rear - .057, z + .156), (x + side * .030, rear + .092, z + .135), .016, 14)
    workbench(bench, right - .89, right - .22, near + .81, near + 3.51, z, .91)
    x_tool = right - .62
    bench.chamfer_box(x_tool - .178, x_tool + .201, near + 1.12, near + 1.54, z + .91, z + 1.034, .020)
    bench.chamfer_box(x_tool - .184, x_tool + .207, near + 1.115, near + 1.543, z + 1.034, z + 1.085, .020)
    bench.tube((x_tool - .065, near + 1.328, z + 1.084), (x_tool + .096, near + 1.328, z + 1.084), .018)
    for i in range(4):
        y = near + 2.28 + i * .117
        bench.tube((x_tool - .107, y, z + .924), (x_tool + .144 - .014 * i, y, z + .924), .014 - .001 * i, 10)
        bench.tube((x_tool - .108, y, z + .911), (x_tool - .108, y, z + .931), .023 - .002 * i, 12)
    bench.tube((x_tool + .085, near + 2.91, z + .934), (x_tool + .085, near + 3.095, z + .934), .019, 12)
    bench.tube((x_tool + .085, near + 3.075, z + .932), (x_tool + .085, near + 3.268, z + .932), .008, 12)
    bench.chamfer_box(x_tool - .137, x_tool + .067, near + 3.11, near + 3.284, z + .91, z + .946, .012)
    p, q = right - .51, near + 3.862
    pump.chamfer_box(p - .158, p + .165, q - .119, q + .107, z, z + .048, .024)
    pump.tube((p, q, z + .037), (p, q, z + .613), .032, 17)
    pump.tube((p, q, z + .581), (p, q, z + .760), .011, 14)
    pump.tube((p - .132, q, z + .761), (p + .132, q, z + .761), .024, 16)
    hose = [(p + .058, q, z + .067), (p + .144, q - .04, z + .137),
            (p + .189, q - .07, z + .38), (p + .12, q - .04, z + .537), (p + .067, q, z + .551)]
    for a, b in zip(hose, hose[1:]):
        pump.tube(a, b, .010, 12)
    result = []
    for geo, kind, finish in ((bench, "workbench_and_repair_tools", "furniture"),
                              (frame, "repair_bicycle", "metal"),
                              (stand, "bicycle_repair_stand", "structure"),
                              (pump, "bicycle_floor_pump", "metal")):
        name = room + "-" + kind
        item = builder.create(name, geo, "equipment", finish, room=room, fixture=kind,
                              walk="obstacle", src=[basis, "D134-DESIGN"])
        if kind == "repair_bicycle":
            item.data.materials.append(builder.materials["darker"])
            for face in item.data.polygons:
                if face.index >= frame_end:
                    face.material_index = 1
                    face.use_smooth = True
        result.append(name)
    return result
