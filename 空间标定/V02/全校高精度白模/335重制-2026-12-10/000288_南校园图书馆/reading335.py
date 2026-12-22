"""First-floor details visible in the reading-room panorama and courtyard visit."""

from objects335 import *
from wings335 import CORE


def upholstered_seat(mesh, u, v, z, face):
    wood = WOOD
    upholstery = BOOK
    for side in (-1, 1):
        x = u + side * .19
        mesh.beam((x, v + .185 * face, z), (x, v + .166 * face, z + .644), .041, .050, wood)
        mesh.beam((x, v - .208 * face, z), (x, v - .231 * face, z + .907), .048, .051, wood)
        mesh.beam((x, v - .242 * face, z + .656), (x, v + .199 * face, z + .641), .058, .046, wood)
        mesh.beam((x, v - .188 * face, z + .415), (x, v + .183 * face, z + .415), .044, .053, wood)
    mesh.block(u, v, z + .423, .454, .425, .055, wood)
    mesh.ellipse(u, v + .011 * face, z + .454, .219, .197, .039, upholstery, 20, 8)
    mesh.block(u, v - .21 * face, z + .547, .387, .070, .339, upholstery)
    mesh.ellipse(u, v - .181 * face, z + .728, .196, .035, .165, upholstery, 20, 8)
    seats[mesh.meta["room_id"]] += 1


def reader_table(mesh, u, v, z, width, depth):
    mesh.block(u, v, z + .714, width, depth, .054, WOOD)
    mesh.block(u, v, z + .701, width - .026, depth - .027, .020, BOOK)
    for side in (-1, 1):
        x = u + side * (width * .5 - .11)
        for end in (-1, 1):
            y = v + end * (depth * .5 - .10)
            mesh.beam((x + side * .012, y + end * .015, z), (x, y, z + .70), .065, .070, WOOD)
        mesh.block(x, v, z + .626, .061, depth - .19, .073, WOOD)
        mesh.block(u, v + side * (depth * .5 - .10), z + .630, width - .20, .055, .070, WOOD)


def tables(mesh, u, v, z, positions, computers):
    width = positions * .84 + .29
    depth = 1.32 if computers else 1.14
    reader_table(mesh, u, v, z, width, depth)
    for col in range(positions):
        x = u + (.5 + col - positions * .5) * .84
        for side in (-1, 1):
            upholstered_seat(mesh, x, v + side * (depth * .5 + .37), z, -side)
            if computers:
                terminal(mesh, x, v + side * .131, z + .768, -side)
            elif (col + side) % 3:
                folio(mesh, x - .15, v + side * .31, z + .768, col)
    if not computers:
        mesh.block(u, v + .12, z + .768, .20, .08, .104, PAPER)


def suspended_grid(component, bounds, floor_z, source):
    ceiling = Mesh(component + "-LAYIN", "ceiling", source, level="L1")
    light = Mesh(component + "-LIGHT-VENT", "ceiling", source, level="L1")
    u0, v0, u1, v1 = bounds
    z = floor_z + 3.46
    mod = .60
    wells = [(x - .24, y - .24, x + 5.72, y + 2 * width + .41)
             for _, x, y, width, first, _ in CORE if first <= 1]
    for col, u in enumerate(np.arange(u0, u1, mod)):
        for row, v in enumerate(np.arange(v0, v1, mod)):
            if u + mod > u1 + .002 or v + mod > v1 + .002:
                continue
            if any(x0 < u + mod and u < x1 and y0 < v + mod and v < y1 for x0,y0,x1,y1 in wells):
                continue
            ux, vy = u + mod * .5, v + mod * .5
            troffer = col % 7 == 2 and row % 9 == 4
            vent = col % 12 == 7 and row % 10 == 5
            if troffer:
                light.block(ux, vy, z + .003, .566, .566, .065, TRIM)
                light.block(ux, vy, z - .009, .523, .523, .026, PAPER)
                for off in np.linspace(-.218, .218, 8):
                    light.block(ux + off, vy, z - .018, .018, .517, .023, WALL)
                for off in (-.175, 0.0, .175):
                    light.block(ux, vy + off, z - .022, .53, .017, .024, WALL)
            elif vent:
                light.block(ux, vy, z + .003, .57, .57, .071, TRIM)
                for width in (.45, .357, .263, .167):
                    for sign in (-1, 1):
                        light.block(ux, vy + sign * width / 2, z - .010, width, .021, .018, METAL)
                        light.block(ux + sign * width / 2, vy, z - .009, .021, width, .017, METAL)
            else:
                ceiling.block(ux, vy, z + .013, mod - .028, mod - .028, .044, WALL)
                if col % 8 == 1 and row % 8 == 2:
                    light.cyl(ux, vy, z - .013, .085, .040, STONE, 24)
                    light.cyl(ux, vy, z - .015, .067, .017, PAPER, 20)
            ceiling.block(u + .008, vy, z + .006, .015, mod - .001, .019, STONE)
            ceiling.block(ux, v + .008, z + .006, mod - .001, .015, .019, STONE)
            if col % 4 == 0 and row % 5 == 0:
                ceiling.cyl(ux, vy, z + .05, .008, .87, METAL, 8)


def details():
    suspended_grid("L1-ELECTRONIC-CEILING", (39.38, 54.21, 64.58, 81.81), F, "PANORAMA P1 DESIGN")
    suspended_grid("L1-REFERENCE-CEILING", (11.80, 108.27, 56.20, 137.07), F, "PANORAMA P1 DESIGN")
    # A lightweight directional sign, above the clear walking line between the reading halls.
    board = Mesh("L1-READERS-DIRECTION-SIGN", "inscription", "PANORAMA P1 DESIGN", level="L1")
    u, v = 44.69, 70.53
    for offset in (-1.16, 1.16):
        board.cyl(u, v + offset, F + 2.68, .015, .84, METAL, 10)
    board.block(u, v, F + 2.68, .054, 3.48, .273, BOOK)
    for side in (-1, 1):
        p = u + side * .028
        for origin, end in ((v - 1.38, v - 1.57), (v + 1.38, v + 1.57)):
            board.rod((p, origin, F + 2.814), (p, end, F + 2.814), .017, TRIM, 10)
            stick = origin + (end - origin) * .60
            for tip in (F + 2.742, F + 2.884):
                board.rod((p, stick, tip), (p, end, F + 2.814), .015, TRIM, 8)
