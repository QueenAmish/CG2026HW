"""Storefronts, load-bearing envelope, upper gallery, and roof of the shopping row."""

from pathlib import Path

import bpy

from basis275 import (
    DEPTH, GROUND_UNITS, L1_LINTEL, L2, LENGTH, ROOF_TOP, ROOF_UNDERSIDE, STAIR_END,
    STAIR_START, UPPER_UNITS, UPPER_WALL, WEST_DECK, WEST_EAVE,
)
from mesh275 import Assembly, along_prism, box_geometry, rounded_path, surface_solid, tube_geometry


PHOTO = {"state": "photo_estimated", "sources": ("GROUND-2019", "GROUND-2023")}
EXTERIOR_INFERRED = {"sources": ("AIR-ESRI", "AIR-OBLIQUE", "DESIGN-275")}
GRADE = {"sources": ("GRADE-R187", "DESIGN-275")}


def deck_and_aprons(model, grade):
    for row in grade["entry_aprons"]:
        model.shape("铺前短接坡及门槛", row["id"] + ".apron", surface_solid(row["surface_local"], .19),
                    "pave", "site", walk="support", layer="SITE", **GRADE)
    for row in grade["drip_aprons"]:
        model.shape("墙脚滴水窄带", "SITE." + row["id"], surface_solid(row["surface_local"], .09),
                    "back_drip", "site", walk="support", layer="SITE", **GRADE)
    for unit in GROUND_UNITS:
        level = grade["unit_floor_z_m"][unit.id]
        interior_stop = unit.recess + .07
        bounds = (unit.start + .027, unit.end - .027, interior_stop, DEPTH - .05, level - .18, level)
        surface = "cream_floor" if unit.use in ("optical", "coffee", "bakery") else "shop_floor"
        ob = model.box(unit.name + "一层地面", unit.id + ".floor", bounds, surface, "floor", walk="support",
                       layer="L1", zone="interior", **GRADE)
        if unit.id in {"L1-01", "L1-10"}:
            v, _ = box_geometry(*bounds)
            model.anchor(ob, 6, v[6])

    gallery_bounds = (0., LENGTH, WEST_DECK, UPPER_WALL, L2 - .23, L2)
    block = model.box("二层连续外廊楼板", "L2.gallery.floor", gallery_bounds, "step", "floor", walk="support",
                      layer="L2-SLAB", **PHOTO)
    v, _ = box_geometry(*gallery_bounds)
    model.anchor(block, 4, v[4])
    for side, lo, hi in (("north", 0, STAIR_START), ("south", STAIR_END, LENGTH)):
        model.box("二层室内楼板 · " + side, "L2.floor." + side,
                  (lo, hi, UPPER_WALL, DEPTH, L2 - .23, L2), "grey_floor", "floor", walk="support",
                  layer="L2-SLAB", zone="interior", **EXTERIOR_INFERRED)
    model.box("梯间后墙楼层圈梁", "L2.stair.back_beam",
              (STAIR_START, STAIR_END, DEPTH - .24, DEPTH, L2 - .23, L2), "plaster_shadow", "beam", **EXTERIOR_INFERRED)


def foundation_and_walls(model, grade):
    units = GROUND_UNITS
    by_id = grade["unit_floor_z_m"]
    lowest_z = min(by_id.values(), default=13.60)
    rear_frozen = grade["below_wall_existing_grade_local"]["east"]
    # Each slab is backed by a rear wall strip and party-wall foundations.
    for unit in units:
        limits = (unit.start, unit.end)
        ground = [z for s, d, z in rear_frozen if limits[0] - .30 <= s <= limits[1] + .30]
        z = by_id[unit.id]
        model.box("后墙条基 · " + unit.name, unit.id + ".rear_footing",
                  (*limits, DEPTH - .25, DEPTH, min(ground) - .22, z + .08), "plinth", "foundation",
                  walk="obstacle", layer="L1", **GRADE)
    stair_ground = [item[2] for item in rear_frozen if STAIR_START - .2 <= item[0] <= STAIR_END + .2]
    model.box("楼梯后墙条基", "STAIR.rear_footing",
              (STAIR_START, STAIR_END, DEPTH - .25, DEPTH, min(stair_ground) - .22, grade["stair_floor_z_m"] + .08),
              "plinth", "foundation", walk="obstacle", layer="L1", **GRADE)

    for name, x0, x1, z_floor in (
        ("north", 0., .22, by_id[units[0].id]), ("south", LENGTH - .22, LENGTH, by_id[units[-1].id])
    ):
        bottom = min(row[2] for row in grade["below_wall_existing_grade_local"][name]) - .19
        model.box("端墙条基", "SITE." + name + ".foundation", (x0, x1, .02, DEPTH, bottom, z_floor + .075),
                  "plinth", "foundation", walk="obstacle", layer="L1", **GRADE)

    ground_bounds = sorted({unit.start for unit in units[1:]} | {STAIR_START, STAIR_END})
    for n, boundary in enumerate(ground_bounds, 1):
        siblings = [unit for unit in units if unit.start == boundary or unit.end == boundary]
        floor_candidates = [by_id[unit.id] for unit in siblings]
        if boundary in (STAIR_START, STAIR_END):
            floor_candidates.append(grade["stair_floor_z_m"])
        floor = min(floor_candidates)
        model.box("铺间条基", f"L1.partition.{n:02d}.base",
                  (boundary - .10, boundary + .10, .24, DEPTH - .15, lowest_z - .44, floor - .042),
                  "plinth", "foundation", zone="interior", layer="L1", **GRADE)
        extent = (boundary - .10, boundary + .10, .17, DEPTH - .15, floor - .042, L1_LINTEL)
        if abs(boundary - 42.59) < .001:
            partition_geometry = Assembly()
            a, b, d0, d1, z0, z1 = extent
            partition_geometry.box((a, b, d0, 4.25, z0, z1), "plaster_shadow")
            partition_geometry.box((a, b, 5.34, d1, z0, z1), "plaster_shadow")
            partition_geometry.box((a, b, 4.25, 5.34, floor + 2.25, z1), "plaster_shadow")
            partition_geometry.finish(model, "烘焙售卖与备料分隔墙", "L1.bakery.partition", "wall",
                                      zone="interior", layer="L1", walk="obstacle", **EXTERIOR_INFERRED)
            finish = Assembly()
            higher = by_id["L1-10"]
            lower = by_id["L1-09"]
            finish.box((a - .34, a - .05, 4.30, 5.29, lower - .015, (lower + higher) / 2), "step")
            finish.box((a - .05, b + .011, 4.30, 5.29, lower - .015, higher), "step")
            finish.finish(model, "烘焙备料间内部门槛", "L1.bakery.internal_steps", "stair",
                          zone="interior", layer="L1", walk="support", **GRADE)
        else:
            model.box("铺间实体隔墙", f"L1.partition.{n:02d}", extent, "plaster", "wall",
                      zone="interior", layer="L1", walk="obstacle", **EXTERIOR_INFERRED)

    for n, boundary in enumerate(sorted({u.end for u in UPPER_UNITS[:-1]} | {STAIR_END}), 1):
        model.box("二层店务隔墙", f"L2.partition.{n:02d}",
                  (boundary - .087, boundary + .087, UPPER_WALL + .05, DEPTH - .15, L2 - .02, ROOF_UNDERSIDE),
                  "plaster", "wall", zone="interior", layer="L2", walk="obstacle", **EXTERIOR_INFERRED)


def frontage_beams(model, grade):
    s_places = sorted({0.12, LENGTH - .12, STAIR_START, STAIR_END, *(u.end for u in GROUND_UNITS[:-1])})
    levels = grade["unit_floor_z_m"]
    for n, s in enumerate(s_places, 1):
        candidates = [levels[u.id] for u in GROUND_UNITS if u.start - .13 <= s <= u.end + .13]
        if STAIR_START - .13 <= s <= STAIR_END + .13:
            candidates.append(grade["stair_floor_z_m"])
        feet = min(candidates)
        lo, hi = max(0, s - .125), min(LENGTH, s + .125)
        model.box("沿街承重砖墩", f"West.peer.{n:02d}", (lo, hi, .0, .57, feet - .20, L1_LINTEL + .08),
                  "cream_tile", "column", layer="L1", walk="obstacle", **PHOTO)
        model.box("砖墩座脚收边", f"West.peer.base.{n:02d}",
                  (lo - .012, hi + .012, -.021, .115, feet - .13, feet + .24), "plinth", "base",
                  layer="L1", walk="obstacle", **PHOTO)
        pier = Assembly()
        tile_high = L1_LINTEL - .04
        tile_low = feet + .25
        rows = int((tile_high - tile_low) / .137)
        for row in range(rows):
            z = tile_low + .137 * row
            pier.box((lo + .014, hi - .014, -.014, .004, z, z + .128), "cream_tile")
        pier.finish(model, "浅色砖墩皮数", f"West.peer.cladding.{n:02d}", "cladding", layer="L1", **PHOTO)
    model.box("一层连续门头结构梁", "West.L1.lintel", (0, LENGTH, -.055, .63, L1_LINTEL - .047, L2 - .10),
              "plaster_shadow", "beam", walk="obstacle", layer="L1", **PHOTO)
    model.box("窗前外廊板底明线", "West.gallery.soffit_edge", (0, LENGTH, -.218, -.065, L2 - .268, L2 - .181),
              "ivory_batten", "trim", layer="L2-SLAB", **PHOTO)


def glyph(model, ident, text, center, plane, z, max_width, max_height, color, font, sources):
    if not text:
        return
    curve = bpy.data.curves.new(ident, "FONT")
    curve.body = text
    curve.font = font
    curve.align_x = "CENTER"
    curve.extrude = .043
    curve.bevel_depth = .004
    curve.bevel_resolution = 1
    curve.resolution_u = 5
    ob = bpy.data.objects.new(ident, curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    fitted = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = fitted.to_mesh()
    v = [tuple(p.co) for p in mesh.vertices]
    faces = [tuple(poly.vertices) for poly in mesh.polygons]
    fitted.to_mesh_clear()
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.curves.remove(curve)
    left, bottom = min(p[0] for p in v), min(p[1] for p in v)
    right, top = max(p[0] for p in v), max(p[1] for p in v)
    scale = min(max_width / (right - left), max_height / (top - bottom))
    x_center, y_center = (left + right) * .5, (bottom + top) * .5
    v = [(center + (x - x_center) * scale, plane - p * scale, z + (y - y_center) * scale) for x, y, p in v]
    model.shape("店招几何字 · " + text, ident, (v, faces), color, "sign_letter", sources=sources,
                more={"sign_text": text, "display_state": "时期候选"})


def framed_storefront(model, unit, floor, upper, frame_key):
    ident = unit.id
    top = 19.57 if upper else min(floor + 2.41, 16.49)
    sill = floor + (.055 if upper else .028)
    door_top = floor + (2.14 if upper else min(2.18, top - floor - .05))
    f = unit.recess
    left, right = unit.start + .153, unit.end - .153
    d0, d1 = unit.entry - unit.entry_width * .5, unit.entry + unit.entry_width * .5
    aff = Assembly()
    pane = Assembly()
    face_state = {"sources": ("GROUND-2023", unit.claim, "DESIGN-275")}

    stub = Assembly()
    for a, b in ((left - .050, left + .018), (right - .018, right + .050)):
        stub.box((a, b, f - .10, f + .19, floor - .004, top + .014), "cream_tile")
    if upper:
        # Solid header above each second-floor opening, seated into the roof.
        stub.box((left - .05, right + .05, f - .012, f + .17, top, ROOF_UNDERSIDE), "plaster")
    else:
        # The display opening is recessed behind the sign and bay pillars.
        stub.box((left - .05, right + .05, f - .01, f + .19, top, L1_LINTEL), "plaster_shadow")
    stub.finish(model, "店面窗洞止口和过梁", ident + ".reveal", "wall", walk="obstacle",
                layer=ident[:2], **face_state)

    rail = .035
    for s in (left, d0 - .024, d1 + .024, right):
        aff.box((s - rail * .5, s + rail * .5, f - .037, f + .038, sill, top), frame_key)
    aff.box((left, right, f - .036, f + .033, top - .042, top), frame_key)
    aff.box((d0, d1, f - .036, f + .034, door_top, door_top + .036), frame_key)
    if door_top < top - .083:
        pane.box((d0 - .006, d1 + .006, f - .006, f + .006, door_top + .029, top - .034), "glass")

    for ix, (a, b) in enumerate(((left + .018, d0 - .006), (d1 + .006, right - .018))):
        wide = b - a
        if wide <= .06:
            continue
        count = 2 if wide > 1.27 else 1
        split = [a + wide * step / count for step in range(count + 1)]
        aff.box((a, b, f - .038, f + .038, sill, sill + .061), frame_key)
        head = top - .046
        if upper or unit.id in {"L1-01", "L1-03", "L1-05", "L1-08", "L1-09"}:
            aff.box((a, b, f - .036, f + .034, door_top - .015, door_top + .019), frame_key)
        for i, (x0, x1) in enumerate(zip(split, split[1:])):
            if i:
                aff.box((x0 - .016, x0 + .016, f - .035, f + .036, sill, top), frame_key)
            foot = sill + (.23 if upper and ix else .058)
            if foot - sill > .1:
                aff.box((x0 + .012, x1 - .012, f - .025, f + .023, sill + .052, foot), "ivory_batten")
            pane.box((x0 + .010, x1 - .010, f - .005, f + .006, foot, head), "glass")
    aff.finish(model, "玻璃门窗框与分格", ident + ".front_frame", "window_frame",
               walk="obstacle", layer=ident[:2], **face_state)
    pane.finish(model, "实厚固定玻璃及亮窗", ident + ".front_glass", "glazing",
                walk="obstacle", layer=ident[:2], **face_state)

    # Place the moving leaves in display position with clear access between jambs.
    leaf = Assembly()
    left_slip = unit.id in {"L1-03", "L1-06", "L1-09", "L2-04", "L2-07"}
    if unit.id != "L1-04":
        side = d0 + .056 if left_slip else d1 - .056
        y0, y1 = f + .029, f + .029 + min(.68, unit.entry_width * .57)
        bottom, head = floor + .052, door_top - .025
        leaf.box((side - .018, side + .018, y0, y1, bottom, bottom + .064), frame_key)
        leaf.box((side - .018, side + .018, y0, y1, head - .048, head), frame_key)
        for d in (y0 + .019, y1 - .022):
            leaf.box((side - .019, side + .019, d - .019, d + .019, bottom, head), frame_key)
        leaf.box((side - .006, side + .005, y0 + .030, y1 - .030, bottom + .056, head - .040), "glass")
        for s in (side - .043, side + .043):
            leaf.tube(((s, y1 - .098, floor + .88), (s, y1 - .098, floor + 1.19)), .012, "stainless", sides=10)
            for z in (floor + .91, floor + 1.16):
                leaf.tube(((min(side, s), y1 - .098, z), (max(side, s), y1 - .098, z)), .009, "stainless", sides=8)
        leaf.finish(model, "开启的实体玻璃门扇", ident + ".door", "door",
                    walk="obstacle", layer=ident[:2], **face_state)
    else:
        for s in (d0 - .015, d1 + .015):
            leaf.box((s - .032, s + .032, f - .094, f -.026, floor + .012, door_top + .131), "roller")
        for step in range(4):
            z = door_top + .025 + step * .048
            leaf.box((d0 - .025, d1 + .025, f - .10, f - .038, z, z + .042), "roller")
        leaf.finish(model, "蓝牌铺卷门导轨与收卷门片", ident + ".door", "door",
                    walk="obstacle", layer=ident[:2], **face_state)
    return top


def sign_and_overhang(model, unit, top, upper, font):
    sources = ("GROUND-2023", unit.claim, "DESIGN-275")
    if upper:
        face = unit.recess - .126
        sign_bottom = 19.64
        sign_top = 20.084
    else:
        face = -.149 if unit.id not in {"L1-08", "L1-09", "L1-10"} else -.193
        sign_bottom = max(16.295, top + .046)
        sign_top = 16.913
    if unit.id in {"L1-09", "L1-10"}:
        a = unit.start + (.049 if unit.id == "L1-10" else .177)
        b = unit.end - (.049 if unit.id == "L1-09" else .178)
    else:
        a, b = unit.start + .157, unit.end - .157
    mat = unit.fascia if unit.sign or not upper else "plaster_shadow"
    tray = Assembly()
    tray.box((a, b, face, face + .155, sign_bottom, sign_top), mat)
    tray.box((a + .012, b - .012, face - .018, face + .004, sign_bottom + .007, sign_bottom + .037),
             "wine" if unit.id == "L1-03" else "silver_frame")
    tray.box((a + .018, b - .018, face + .010, face + .117, sign_top - .027, sign_top + .008), "roof_cap")
    if not upper:
        # These angle cleats carry the fascia to the real concrete lintel above each shop.
        for s in (a + .17, b - .17):
            tray.box((s - .038, s + .038, face + .085, .143, sign_top - .108, L1_LINTEL + .014), "charcoal")
    tray.finish(model, "店面招牌托盘与收边", unit.id + ".fascia", "sign_board", layer=unit.id[:2], sources=sources)
    width = b - a - .20
    available = sign_top - sign_bottom
    center = (a + b) * .5
    if unit.id == "L1-09":
        center += .05
    glyph(model, unit.id + ".letter", unit.sign, center, face - .017,
          sign_bottom + available * (.59 if unit.subline else .51), width, available * (.52 if unit.subline else .61),
          unit.letters, font, sources)
    glyph(model, unit.id + ".subtitle", unit.subline, center, face - .014, sign_bottom + available * .225,
          width * .69, available * .18, unit.letters, font, sources)


def shopfronts(model, grade):
    font = bpy.data.fonts.load(str(Path("C:/Windows/Fonts/Dengb.ttf")), check_existing=True)
    lower_frames = ("bronze_frame", "charcoal", "silver_frame", "roller", "bronze_frame", "charcoal",
                    "silver_frame", "charcoal", "bronze_frame", "bronze_frame")
    for unit, key in zip(GROUND_UNITS, lower_frames):
        height = grade["unit_floor_z_m"][unit.id]
        head = framed_storefront(model, unit, height, False, key)
        sign_and_overhang(model, unit, head, False, font)
    for i, unit in enumerate(UPPER_UNITS):
        head = framed_storefront(model, unit, L2, True, "charcoal" if i in (0, 1, 4) else "silver_frame")
        sign_and_overhang(model, unit, head, True, font)
    bpy.data.fonts.remove(font)


def rear_apertures(model, tag, lo, hi, low_z, high_z, cuts, face="east"):
    # cut is (start, end, sill, lintel), along the chosen rear or end face.
    wall, trim, glass = Assembly(), Assembly(), Assembly()
    material = "cream_tile" if face == "east" else "plaster"
    if face == "east":
        def extent(a, b, c, d, p, q):
            return a, b, c, d, p, q
        outer = DEPTH
        inside = DEPTH - .225
        window_plane = DEPTH - .083
    else:
        def extent(a, b, c, d, p, q):
            return c, d, a, b, p, q
        outer = 0.0 if face == "north" else LENGTH
        inside = .22 if face == "north" else LENGTH - .22
        window_plane = .083 if face == "north" else LENGTH - .083
    y0, y1 = min(outer, inside), max(outer, inside)
    touch = lo
    for i, (a, b, sill, top) in enumerate(cuts):
        if a > touch:
            wall.box(extent(touch, a, y0, y1, low_z, high_z), material)
        wall.box(extent(a, b, y0, y1, low_z, sill), material)
        wall.box(extent(a, b, y0, y1, top, high_z), material)
        out = .065 if outer > inside else -.065
        p0, p1 = min(outer + out, inside), max(outer + out, inside)
        trim.box(extent(a - .062, b + .062, p0, p1, sill - .064, sill + .027), "ivory_batten")
        trim.box(extent(a - .042, b + .042, window_plane - .025, window_plane + .029, top - .042, top + .008), "silver_frame")
        for s in (a + .025, (a + b) * .50, b - .025):
            trim.box(extent(s - .025, s + .025, window_plane - .023, window_plane + .022, sill, top), "silver_frame")
        for x0, x1 in ((a + .038, (a + b) / 2 - .019), ((a + b) / 2 + .019, b - .038)):
            glass.box(extent(x0, x1, window_plane - .006, window_plane + .007, sill + .023, top - .031), "glass")
        if tag.startswith("L1.") and i == 0:
            for j in range(1, 6):
                x = a + (b - a) * j / 6
                bar_d = window_plane + out * .91
                trim.box(extent(x - .006, x + .006, bar_d - .009, bar_d + .009, sill + .021, top - .012), "charcoal")
        touch = b
    if touch < hi:
        wall.box(extent(touch, hi, y0, y1, low_z, high_z), material)
    wall.finish(model, "背墙及端墙 · " + face, tag + ".wall", "wall", layer=tag[:2], walk="obstacle", **EXTERIOR_INFERRED)
    if cuts:
        trim.finish(model, "后窗实体窗台、框及防护条", tag + ".frame", "window_frame", layer=tag[:2], walk="obstacle",
                    **EXTERIOR_INFERRED)
        glass.finish(model, "后窗玻璃", tag + ".glazing", "glazing", layer=tag[:2], walk="obstacle", **EXTERIOR_INFERRED)


def east_and_returns(model, grade):
    lower_profile = ((.90, .98, 1.53, .63), (1.41, 1.28, 1.45, .73), (1.31, 1.16, 1.63, .62),
                     (1.36, .92, 1.69, .54), (1.32, .81, 1.66, .60), (1.18, 1.16, 1.51, .72),
                     (1.64, 1.23, 1.59, .65), (1.68, 1.19, 1.44, .76), (1.71, 1.45, 1.51, .64), (1.28, 1.67, 1.67, .62))
    for unit, (offset, width, rise, aperture) in zip(GROUND_UNITS, lower_profile):
        z = grade["unit_floor_z_m"][unit.id]
        cut = (unit.start + offset, unit.start + offset + width, z + rise, z + rise + aperture)
        rear_apertures(model, unit.id + ".east", unit.start, unit.end, z + .08, L2 - .19, [cut])
    rear_apertures(model, "L1.stair.east", STAIR_START, STAIR_END, grade["stair_floor_z_m"] + .08, L2 - .18,
                   [(STAIR_START + 2.93, STAIR_END - .53, 15.69, 16.73)])
    for i, unit in enumerate(UPPER_UNITS):
        cuts = []
        if i == 1:
            # Locate the daylight openings between the four salon mirrors.
            for left, right in ((6.195, 7.024), (9.847, 10.653)):
                cuts.append((left, right, L2 + 1.06, L2 + 2.30))
        elif i in {4, 5, 6}:
            for offset in (.75, (unit.end - unit.start) / 2 + .28):
                cuts.append((unit.start + offset, unit.start + offset + 1.34, L2 + .89, L2 + 2.19))
        else:
            cuts.append((unit.center - .70, unit.center + .70, L2 + 1.03, L2 + 2.22))
        rear_apertures(model, unit.id + ".east", unit.start, unit.end, L2, ROOF_UNDERSIDE, cuts)
    rear_apertures(model, "L2.stair.east", STAIR_START, STAIR_END, L2, ROOF_UNDERSIDE,
                   [(STAIR_START + .59, STAIR_END - .69, L2 + .68, L2 + 2.47)])
    for side, unit, depth_cut in (("north", GROUND_UNITS[0], (4.32, 5.47)),
                                  ("south", GROUND_UNITS[-1], (3.80, 4.99))):
        z = grade["unit_floor_z_m"][unit.id]
        rear_apertures(model, "L1." + side, .013, DEPTH - .18, z + .075, L2 - .20,
                       [(depth_cut[0], depth_cut[1], z + 1.65, z + 2.27)], face=side)
        rear_apertures(model, "L2." + side, UPPER_WALL, DEPTH - .18, L2, ROOF_UNDERSIDE,
                       [(depth_cut[0] + .12, depth_cut[1] + .11, L2 + 1.01, L2 + 2.15)], face=side)

    model.box("后墙外凸楼板线", "East.level_band", (0, LENGTH, DEPTH - .021, DEPTH + .039, L2 - .235, L2 + .035),
              "ivory_batten", "trim", **EXTERIOR_INFERRED)
    for n, s in enumerate((.10, 8.48, 16.62, 21.00, 28.60, 37.79, LENGTH - .10)):
        model.box("背立面竖缝转角压条", f"East.seam.{n}",
                  (s - .043, s + .043, DEPTH - .013, DEPTH + .023, L2 + .065, ROOF_UNDERSIDE),
                  "plaster_shadow", "trim", **EXTERIOR_INFERRED)


def gallery_and_roof(model):
    stops = (0., 4.31, 8.48, 12.76, STAIR_START, STAIR_END, 24.52, 28.60, 33.23, 37.79, 42.59, LENGTH)
    masonry_top = L2 + .655
    cap_z = masonry_top + .060
    wall_plan = (0, LENGTH, WEST_DECK - .014, .015, L2 - .019, masonry_top)
    model.box("粉棕外廊低墙", "West.gallery.parapet", wall_plan, "terra_tile", "balustrade",
              walk="obstacle", layer="L2", **PHOTO)
    model.box("低墙浅色盖板", "West.gallery.parapet.cap",
              (0, LENGTH, WEST_DECK - .037, .044, masonry_top, cap_z), "ivory_batten", "trim",
              walk="obstacle", layer="L2", **PHOTO)

    col = Assembly()
    eave_joists = Assembly()
    low_battens = Assembly()
    panel_frame = Assembly()
    glass = Assembly()
    head = L2 + 1.105
    for i, (a, b) in enumerate(zip(stops, stops[1:])):
        s = a + .111 if i == 0 else a
        col.box((s - .103, s + .103, -.025, .191, cap_z - .021, ROOF_UNDERSIDE + .044), "plaster")
        col.box((s - .116, s + .116, -.045, .213, cap_z - .013, cap_z + .087), "cream_tile")
        eave_joists.add(along_prism(s - .074, s + .074,
                                  [(-.579, ROOF_UNDERSIDE + .121), (-.575, ROOF_UNDERSIDE - .009),
                                   (.242, ROOF_UNDERSIDE - .235), (1.91, ROOF_UNDERSIDE - .231),
                                   (1.91, ROOF_UNDERSIDE + .121)]), "plaster")
        count = max(2, round((b - a) / 1.10))
        width = (b - a) / count
        for j in range(count):
            s0 = a + .14 + j * width
            gap = .09 if (j + i) % 3 else .076
            low_battens.box((s0, s0 + gap, WEST_DECK - .025, WEST_DECK - .003, L2 + .144, masonry_top - .02),
                            "ivory_batten")
        for k in range(count):
            x0, x1 = a + k * width, a + (k + 1) * width
            frame_key = "charcoal" if i < 4 else "silver_frame"
            panel_frame.box((x0 + .012, x1 - .012, -.119, -.070, head - .031, head), frame_key)
            panel_frame.box((x0 + .012, x1 - .012, -.117, -.074, cap_z + .008, cap_z + .031), frame_key)
            post = x0 + .019
            panel_frame.box((post - .014, post + .019, -.120, -.068, cap_z - .008, head), frame_key)
            glass.box((x0 + .039, x1 - .021, -.1, -.089, cap_z + .027, head - .026),
                      "charcoal" if i in (0, 1, 2, 3, 8) else "mint_glass")

    s = LENGTH - .107
    col.box((s - .102, s + .102, -.026, .192, cap_z - .019, ROOF_UNDERSIDE + .033), "plaster")
    eave_joists.add(along_prism(s - .071, s + .071,
                              [(-.565, ROOF_UNDERSIDE + .12), (-.565, ROOF_UNDERSIDE - .012),
                               (1.82, ROOF_UNDERSIDE - .212), (1.82, ROOF_UNDERSIDE + .12)]), "plaster")
    col.finish(model, "上廊柱列及柱脚", "West.gallery.columns", "column", walk="obstacle", layer="L2", **PHOTO)
    eave_joists.finish(model, "屋檐板底托梁", "West.roof.soffit_joists", "beam", layer="ROOF", **PHOTO)
    low_battens.finish(model, "腰带分仓浅色竖条", "West.gallery.battens", "trim", layer="L2", **PHOTO)
    panel_frame.finish(model, "上廊栏板框和固定脚", "West.gallery.rail_frames", "guardrail",
                       walk="obstacle", layer="L2", **PHOTO)
    glass.finish(model, "上廊深灰及青绿栏板", "West.gallery.rail_panels", "guardrail",
                 walk="obstacle", layer="L2", **PHOTO)

    for face, a, b in (("north", .0, .16), ("south", LENGTH - .16, LENGTH)):
        model.box("外廊端部返栏", "West.gallery.end." + face,
                  (a, b, -.06, UPPER_WALL + .095, L2 - .015, L2 + 1.10), "plaster_shadow", "guardrail",
                  walk="obstacle", layer="L2", **EXTERIOR_INFERRED)
        model.box("返栏浅色收口", "West.gallery.endcap." + face,
                  (a - .011, b + .011, -.067, UPPER_WALL + .109, L2 + 1.101, L2 + 1.15), "ivory_batten", "trim",
                  walk="obstacle", layer="L2", **EXTERIOR_INFERRED)

    roof_profile = [
        (WEST_EAVE, ROOF_UNDERSIDE), (DEPTH + .021, ROOF_UNDERSIDE), (DEPTH + .021, 20.449),
        (3.51, ROOF_TOP), (0.32, 20.491), (WEST_EAVE, 20.441),
    ]
    vertices, roof_faces = along_prism(-.175, LENGTH + .17, roof_profile)
    finishes = ["roof"] * len(roof_faces)
    finishes[2] = "plaster"
    roof = model.create("坡向两侧的建筑顶板", "Roof.slab", vertices, roof_faces, finishes,
                        "roof", layer="ROOF", **EXTERIOR_INFERRED)
    model.anchor(roof, 5, vertices[5])
    roof_rim = Assembly()
    roof_rim.add(along_prism(-.192, LENGTH + .182, [(-.685, 20.218), (-.545, 20.218), (-.545, 20.456),
                                                  (-.656, 20.452), (-.685, 20.440)]), "roof_cap")
    roof_rim.add(along_prism(-.192, LENGTH + .182, [(-.672, 20.201), (-.625, 20.201), (-.625, 20.231),
                                                  (-.672, 20.231)]), "drain")
    roof_rim.box((-.19, LENGTH + .18, DEPTH - .116, DEPTH + .019, 20.425, 20.755), "plaster_shadow")
    roof_rim.box((-.20, LENGTH + .19, DEPTH - .153, DEPTH + .055, 20.755, 20.793), "roof_cap")
    for a, b in ((-.18, -.05), (LENGTH + .04, LENGTH + .17)):
        roof_rim.box((a, b, .145, DEPTH -.10, 20.408, 20.653), "plaster_shadow")
        roof_rim.box((a - .019, b + .019, .112, DEPTH -.096, 20.653, 20.687), "roof_cap")
    roof_rim.finish(model, "滴水边、后女儿墙与山墙压顶", "Roof.parapets_and_flashing", "roof_trim", layer="ROOF",
                    **EXTERIOR_INFERRED)

    seam = Assembly()
    for s in (4.31, 12.76, 21.0, 28.6, 37.79, 42.59):
        seam.add(along_prism(s - .011, s + .011,
                            [(-.52, 20.441), (.32, 20.488), (3.51, 20.525), (6.46, 20.446),
                             (6.46, 20.459), (3.51, 20.541), (.32, 20.503), (-.52, 20.457)]), "roof_seam")
    seam.finish(model, "屋面防水分仓搭接", "Roof.joints", "trim", layer="ROOF", **EXTERIOR_INFERRED)

    light = Assembly()
    for s in (2.22, 6.48, 10.72, 14.82, 18.94, 22.74, 26.95, 30.84, 35.29, 40.12, 44.95):
        light.box((s - .48, s + .48, -.330, -.171, ROOF_UNDERSIDE - .069, ROOF_UNDERSIDE + .013), "silver_frame")
        light.box((s - .418, s + .423, -.322, -.176, ROOF_UNDERSIDE - .082, ROOF_UNDERSIDE - .066), "light_cool")
    light.finish(model, "沿廊灯座与灯罩", "West.eave_lights", "equipment", layer="ROOF", **PHOTO)


def exterior_services(model, grade):
    levels = grade["unit_floor_z_m"]
    for i, unit in enumerate((GROUND_UNITS[0], GROUND_UNITS[2], GROUND_UNITS[5], GROUND_UNITS[-1])):
        x = unit.start + .49
        bottom = levels[unit.id] + .055
        d = DEPTH + .079
        points = [(x, DEPTH - .27, 20.463), (x, DEPTH + .080, 20.463), (x, d + .016, 20.23),
                  (x, d + .016, bottom + .34), (x, d + .23, bottom + .21)]
        model.shape("背墙连续弯头落水管", f"East.drain.pipe.{i}",
                    tube_geometry(rounded_path(points, .081), .034), "drain", "drainpipe",
                    smooth=True, layer="SIDE", **EXTERIOR_INFERRED)
        brackets = Assembly()
        for z in (bottom + .51, bottom + 2.42, bottom + 4.55, 20.18):
            brackets.box((x - .032, x + .032, DEPTH - .010, DEPTH + .024, z - .028, z + .029), "silver_frame")
            brackets.box((x - .014, x + .013, DEPTH + .023, d + .001, z - .014, z + .015), "silver_frame")
            brackets.tube(((x, d + .016, z - .016), (x, d + .016, z + .016)), .041, "silver_frame", 12)
        brackets.finish(model, "落水管墙箍和支座", f"East.drain.bracket.{i}", "equipment", layer="SIDE", **EXTERIOR_INFERRED)

    for i, (s, level) in enumerate(((4.77, 15.00), (11.205, 18.93), (23.57, 15.09), (28.73, 18.60),
                                     (36.77, 15.09), (42.205, 18.86), (45.88, 15.17))):
        cooler = Assembly()
        cooler.box((s - .338, s + .338, DEPTH + .105, DEPTH + .387, level, level + .524), "cream_tile")
        cooler.box((s - .287, s + .285, DEPTH + .388, DEPTH + .402, level + .057, level + .472), "charcoal")
        for j in range(10):
            v = level + .079 + j * .039
            cooler.box((s - .278, s + .276, DEPTH + .399, DEPTH + .414, v, v + .017), "silver_frame")
        for x in (s - .253, s + .242):
            cooler.box((x - .042, x + .042, DEPTH - .017, DEPTH + .014, level - .29, level + .028), "stainless")
            cooler.box((x - .026, x + .026, DEPTH + .012, DEPTH + .395, level - .051, level), "stainless")
            cooler.tube(((x, DEPTH + .018, level - .235), (x, DEPTH + .305, level - .045)), .018, "stainless", 8)
        cooler.finish(model, "空调外机、护网和三角钢托架", f"East.hvac.{i}", "equipment", layer="SIDE", **EXTERIOR_INFERRED)


def build_shell(model, grade):
    deck_and_aprons(model, grade)
    foundation_and_walls(model, grade)
    frontage_beams(model, grade)
    east_and_returns(model, grade)
    shopfronts(model, grade)
    gallery_and_roof(model)
    exterior_services(model, grade)
