"""Generic repair bicycle as editable wheel, frame, and drivetrain geometry."""

import math

from white_mesh import Geometry


def axial_ring(mesh, x, y, z, radius, tube, sectors=64):
    sides = 10
    points = []
    for i in range(sectors):
        a = math.tau * i / sectors
        for j in range(sides):
            b = math.tau * j / sides
            r = radius + tube * math.cos(b)
            points.append((x + tube * math.sin(b), y + r * math.cos(a), z + r * math.sin(a)))
    faces = [(i * sides + j, ((i + 1) % sectors) * sides + j,
              ((i + 1) % sectors) * sides + (j + 1) % sides, i * sides + (j + 1) % sides)
             for i in range(sectors) for j in range(sides)]
    mesh.push(points, faces)


def make_bicycle(x, rear, front, floor):
    body, tire = Geometry(), Geometry()
    hub_z = floor + .355
    for axis in (rear, front):
        axial_ring(tire, x, axis, hub_z, .332, .023, 80)
        axial_ring(body, x, axis, hub_z, .313, .010, 80)
        body.tube((x - .077, axis, hub_z), (x + .079, axis, hub_z), .026, 20)
        body.tube((x - .093, axis, hub_z), (x + .091, axis, hub_z), .011, 14)
        for i in range(24):
            a = math.tau * i / 24
            side = -.042 if i % 2 else .042
            b = a + (.23 if (i // 2) % 2 else -.23)
            body.tube((x + side, axis + .022 * math.cos(b), hub_z + .022 * math.sin(b)),
                      (x + side * .17, axis + .311 * math.cos(a), hub_z + .311 * math.sin(a)), .004, 7)
        body.tube((x - .016, axis - .255, hub_z + .171), (x + .016, axis - .255, hub_z + .171), .011, 10)

    crank_y, crank_z = rear + .444, floor + .317
    seat_y, seat_z = rear + .26, floor + .916
    neck_y, neck_z = front - .168, floor + .91
    pivot, seat = (x, crank_y, crank_z), (x, seat_y, seat_z)
    neck = (x, neck_y, neck_z)
    collar = (x, neck_y + .03, neck_z - .157)
    for a, b, r in ((pivot, seat, .025), (seat, neck, .024), (pivot, collar, .032), (neck, collar, .029)):
        body.tube(a, b, r, 18)
    for side in (-1, 1):
        body.tube((x + .068 * side, rear, hub_z), (x + .022 * side, crank_y, crank_z), .0135, 14)
        body.tube((x + .068 * side, rear, hub_z), (x + .018 * side, seat_y, seat_z - .051), .0125, 14)
        body.tube((x + .015 * side, collar[1], collar[2]), (x + .061 * side, front, hub_z + .155), .019, 16)
        body.tube((x + .061 * side, front, hub_z + .155), (x + .064 * side, front, hub_z), .018, 16)
    body.tube(seat, (x, seat_y - .024, floor + 1.035), .020, 16)
    body.chamfer_box(x - .097, x + .097, seat_y - .166, seat_y + .048,
                     floor + 1.027, floor + 1.082, .041)
    body.chamfer_box(x - .054, x + .054, seat_y + .009, seat_y + .162,
                     floor + 1.038, floor + 1.079, .039)

    grips_y, grips_z = neck_y - .105, floor + 1.073
    body.tube(neck, (x, neck_y - .026, floor + 1.039), .019, 16)
    for direction in (-1, 1):
        b = (x + direction * .139, grips_y + .046, grips_z - .019)
        c = (x + direction * .255, grips_y, grips_z)
        d = (x + direction * .311, grips_y - .007, grips_z)
        body.tube((x, neck_y - .026, floor + 1.039), b, .018, 14)
        body.tube(b, c, .016, 14)
        body.tube(c, d, .022, 16)
        body.tube((c[0] - direction * .038, c[1], c[2]),
                  (c[0] - direction * .059, c[1] + .074, c[2] - .026), .009, 10)
        body.tube((c[0] - direction * .059, c[1] + .074, c[2] - .026),
                  (c[0] + direction * .040, c[1] + .062, c[2] - .040), .008, 10)
    body.tube((x + .215, grips_y, grips_z - .01), (x + .037, neck_y + .061, floor + .986), .004, 8)
    body.tube((x + .037, neck_y + .061, floor + .986), (x + .031, front - .117, hub_z + .261), .004, 8)

    chain_x = x + .086
    axial_ring(body, chain_x, crank_y, crank_z, .091, .012, 36)
    axial_ring(body, chain_x, rear, hub_z, .047, .008, 28)
    body.tube((x - .101, crank_y, crank_z), (x + .106, crank_y, crank_z), .026, 16)
    for i in range(5):
        a = math.tau * i / 5
        body.tube((chain_x, crank_y, crank_z), (chain_x, crank_y + .084 * math.cos(a), crank_z + .084 * math.sin(a)),
                  .009, 8)
    chain = []
    for center_y, center_z, radius, start in ((crank_y, crank_z, .101, math.pi/2),
                                             (rear, hub_z, .054, -math.pi/2)):
        for i in range(13):
            a = start - math.pi * i / 12
            chain.append((chain_x + .008, center_y + radius * math.cos(a), center_z + radius * math.sin(a)))
    for a, b in zip(chain, chain[1:] + chain[:1]):
        body.tube(a, b, .008, 8)
    for side in (-1, 1):
        y, z = crank_y + side * .092, crank_z + side * .109
        end = (x + side * .113, y, z)
        body.tube((x + side * .100, crank_y, crank_z), end, .014, 12)
        body.tube(end, (x + side * .202, y, z), .010, 12)
        a, b = sorted((x + side * .126, x + side * .218))
        body.chamfer_box(a, b, y - .052, y + .052, z - .017, z + .016, .011)
        for j in (-1, 1):
            body.box(a + .017, b - .015, y + .029 * j - .004, y + .029 * j + .004, z + .016, z + .022)
    return body, tire
