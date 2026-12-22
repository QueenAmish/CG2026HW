"""Editable interior accessories for the documented 2026 elevators in 168."""
from math import hypot

from geom import Assembly

SOURCE = "D168-LIFT-CABIN-2026"
WORK_NOTICE = "D168-LIFT-WORK-925"
LCD_DIAGONAL_M = 5.5 * .0254
STEEL_FACE_M = .0015
STONE_FINISH_M = .015
CABIN_FLOOR_TOP = .006


def cabin_fitout(project, group, name, bounds, floor_z):
    """Use the scheduled minima on the inherited display cabin and mounts."""
    lo, front, hi, rear = bounds
    center = (lo + hi) / 2
    x0, x1 = lo + .215, hi - .214
    y0, y1 = front + .225, rear - .203
    z_top = floor_z + CABIN_FLOOR_TOP
    z_bottom = z_top - STONE_FINISH_M
    src = (SOURCE, WORK_NOTICE)

    finish = Assembly()
    trim = .125
    inner_left, inner_right = x0 + trim, x1 - trim
    inner_front, inner_rear = y0 + trim, y1 - trim
    # Different stone pieces share supported, closed joints.
    for l, f, r, b, material in (
        (x0, y0, x1, inner_front, "granite"),
        (x0, inner_rear, x1, y1, "granite"),
        (x0, inner_front, inner_left, inner_rear, "granite"),
        (inner_right, inner_front, x1, inner_rear, "granite"),
        (inner_left, inner_front, inner_right, inner_rear, "floor"),
    ):
        finish.box((l, f, z_bottom, r, b, z_top), material)
    stone = project.emit(name + "_cabin_artificial_marble_finish", group, finish, "floor", source=src)
    stone["documented_minimum_thickness_m"] = STONE_FINISH_M

    wall = hi - .271
    face = wall - .018
    skin = Assembly()
    control_y = front + .73
    panel_bounds = (control_y - .204, control_y + .204, floor_z + .79, floor_z + 1.64)
    yl, yr, zl, zr = panel_bounds
    cabinet = Assembly()
    cabinet.box((face, yl, zl, wall + .002, yr, zr), "aluminum")
    project.emit(name + "_cabin_control_housing", group, cabinet, "equipment", source=src)
    skin.box((face - STEEL_FACE_M, yl, zl, face, yr, zr), "lift_s304_brushed")
    plate = project.emit(name + "_cabin_control_s304_skin", group, skin, "equipment", source=src)
    plate["documented_minimum_thickness_m"] = STEEL_FACE_M

    control_face = face - STEEL_FACE_M
    screen_y = control_y
    screen_z = floor_z + 1.509
    lcd_width = LCD_DIAGONAL_M * 16 / hypot(16, 9)
    lcd_height = LCD_DIAGONAL_M * 9 / hypot(16, 9)
    lcd_left, lcd_right = screen_y - lcd_width / 2, screen_y + lcd_width / 2
    lcd_bottom, lcd_top = screen_z - lcd_height / 2, screen_z + lcd_height / 2
    bezel = Assembly()
    surround = .011
    for l, b, r, t in (
        (lcd_left - surround, lcd_bottom - surround, lcd_right + surround, lcd_bottom),
        (lcd_left - surround, lcd_top, lcd_right + surround, lcd_top + surround),
        (lcd_left - surround, lcd_bottom, lcd_left, lcd_top),
        (lcd_right, lcd_bottom, lcd_right + surround, lcd_top),
    ):
        bezel.box((control_face - .004, l, b, control_face, r, t), "metal")
    project.emit(name + "_cabin_lcd_bezel", group, bezel, "equipment", source=src)
    screen = Assembly()
    screen.box((control_face - .002, lcd_left, lcd_bottom, control_face, lcd_right, lcd_top), "board")
    display = project.emit(name + "_cabin_lcd_active_area", group, screen, "equipment", source=src)
    display["documented_minimum_diagonal_m"] = LCD_DIAGONAL_M
    display["display_aspect_ratio_assumed"] = "16:9"

    buttons = Assembly()
    def control(y, z, radius):
        buttons.pipe(((control_face, y, z), (control_face - .0035, y, z)), radius, "aluminum", 16)
        buttons.pipe(((control_face - .0035, y, z), (control_face - .0065, y, z)),
                     radius - .004, "white", 16)
    horizontal_offset = (-.104, 0., .104)
    for elev in (1.04, 1.125, 1.21, .927):
        for offset in horizontal_offset:
            control(control_y + offset, floor_z + elev, .023 if elev > 1. else .026)
    equipment = project.emit(name + "_cabin_floor_and_accessible_buttons", group, buttons,
                             "equipment", source=src)
    equipment["form_and_layout_assumed"] = "nine floor controls and three low auxiliary controls"

    # The rear mirror sits on the existing cladding. End supports reach the cladding.
    rear_fitout = Assembly()
    rear_wall = rear - .269
    rear_fitout.box((center - .409, rear_wall - .004, floor_z + .822,
                     center + .410, rear_wall, floor_z + 1.951), "lift_s304_mirror")
    mirror = project.emit(name + "_cabin_rear_s304_mirror", group, rear_fitout, "equipment", source=src)

    rail = Assembly()
    left, right = lo + .304, hi - .303
    rail_y = rear - .386
    rail_z = floor_z + 1.03
    rail.pipe(((left, rear_wall + .001, rail_z), (left, rail_y + .03, rail_z),
               (left + .03, rail_y, rail_z), (right - .03, rail_y, rail_z),
               (right, rail_y + .03, rail_z), (right, rear_wall + .001, rail_z)),
              .024, "lift_s304_brushed", 16)
    for x in (left, right):
        rail.pipe(((x, rear_wall + .0005, rail_z), (x, rear_wall - .007, rail_z)),
                  .038, "lift_s304_brushed", 20)
    handrail = project.emit(name + "_cabin_rear_mounted_handrail", group, rail, "equipment", source=src)
    for obj in (stone, plate, display, mirror, handrail):
        obj["installation_visual_state"] = "unverified"


