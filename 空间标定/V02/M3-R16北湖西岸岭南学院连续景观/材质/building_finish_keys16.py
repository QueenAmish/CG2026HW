"""Assign the signed source slots by building, component and actual use."""


BASE_576 = {
    "case": "wall_accent", "glass": "interior_glass", "light": "diffuser", "paper": "paper",
    "paving": "paving", "roof": "roof", "sash": "dark_metal", "site": "plinth",
    "stone": "stone_light", "trim": "painted_metal", "wall": "wall_paint",
}

BASE_586 = {
    "book_1": "book_earth", "book_2": "book_muted", "brick": "warm_brick", "brick_light": "warm_brick_pale",
    "bronze": "gold_letter", "equipment": "device", "fabric": "fabric_dark", "fixture_light": "diffuser",
    "floor": "light_floor", "glass_matte": "wz_frost", "glazing": "interior_glass", "grade": "plinth", "grade_edge": "plinth",
    "joinery": "oak", "metal": "grey_metal", "mortar": "warm_mortar", "painted": "wall_paint", "pale_bronze": "gold_letter",
    "paper": "paper", "paving_joint": "plinth", "plaque_id": "paper", "plaster": "wall_paint", "reveal": "wall_accent",
    "road": "paving", "roof_edge": "roof_light", "roof_shell": "roof", "screen": "screen", "sculpture": "wz_bust",
    "sky-glass": "wz_vault_glass", "stone": "stone_light", "stone_light": "stone_light", "stone_soft": "stone_light",
    "wall": "wall_paint", "wood": "oak", "wood_light": "oak_pale",
}

BASE_583 = {
    "book_1": "book_earth", "book_2": "book_muted", "brick": "fs_tile_shadow", "bronze": "gold_letter",
    "equipment": "device_white", "fabric": "fabric_grey", "fixture_light": "diffuser", "floor": "light_floor",
    "glass_matte": "fs_window", "glazing": "interior_glass", "grade": "plinth", "joinery": "oak", "metal": "grey_metal",
    "mortar": "warm_mortar", "paper": "paper", "plaster": "wall_paint", "road": "paving", "roof_edge": "roof_light",
    "roof_shell": "roof", "roof_trim": "stone_light", "screen": "screen", "sky-glass": "fs_skylight", "stone": "stone_light",
    "stone_light": "stone_light", "stone_soft": "plinth", "trim": "painted_metal", "wall": "wall_paint",
    "wood": "oak", "wood_light": "oak_pale",
}

BASE_577 = {
    "curtain_clear": "ln_canopy_glass", "curtain_glass": "ln_curtain", "curtain_soft": "ln_curtain_soft",
    "display": "screen", "floor_tile": "ln_terrazzo", "glass": "interior_glass", "letter": "dark_letter", "light": "diffuser",
    "limestone": "stone_light", "metal": "grey_metal", "mullion": "ln_mullion", "oak": "ln_timber", "paper": "paper",
    "plaster": "wall_paint", "plinth": "plinth", "relief": "ln_lion_base", "roof_band": "roof_light", "roof_deck": "roof",
    "roof_joint": "ln_mullion", "sculpture": "ln_lion", "skylight": "ln_roof_glass", "stone": "stone_light",
    "terrain": "plinth", "terrazzo": "ln_terrazzo", "upholstery": "fabric_sand", "wall_band": "stone_light",
}


def library(component, role, room, source):
    exterior = component.startswith(("east/", "North/", "South/", "West/"))
    if role == "lettering":
        return "dark_letter"
    if component.startswith("east/trim_and_entablature/"):
        return {"case": "wall_accent", "stone": "library_lintel", "trim": "stone_light"}[source]
    if role == "wall" and exterior:
        return "library_tile"
    if role in {"window", "door"} and exterior:
        if source == "glass":
            return "library_entry_glass" if "three_portals" in component else "library_glazing"
        return "library_frame" if source == "sash" else "stone_light"
    if role == "trim" and exterior:
        return "wall_accent" if source == "case" else "stone_light"
    if component.startswith("roof/raised_ridge_skylight/"):
        return "library_glazing" if source == "glass" else "dark_metal"
    if component.startswith("roof/") or role == "roof":
        return {"roof": "roof_light", "stone": "stone_light", "trim": "roof_light", "sash": "aluminum"}.get(source, BASE_576[source])
    if role == "site":
        return "paving" if source == "paving" else "plinth"
    if role == "stair":
        return "step" if source == "stone" else "grey_metal"
    if role == "floor":
        return "library_b1_tile" if component.startswith("B1/") and source == "stone" else "light_floor" if source == "stone" else "ceiling_white"
    if role == "equipment":
        if source == "light":
            return "diffuser"
        return "aluminum" if source == "sash" else "painted_metal" if "supply_air" in component else "ceiling_white"
    if role == "furniture":
        if room in {"B1-W05", "B1-E05", "B1-N01"}:
            return {"sash": "dark_metal", "trim": "rubber", "stone": "device", "case": "rubber"}.get(source, BASE_576[source])
        if source == "stone":
            return "oak_pale"
        if source == "trim":
            return "library_baffle" if component.startswith("L2-") else "fabric_sand"
        if source == "paper":
            return "oak_pale"
    return BASE_576[source]


def administration(component, role, room, source):
    if component in {"front-chinese-letters", "front-english-letters", "lobby-department-lettering"}:
        return "dark_letter"
    if component == "east-lingnan-emblem":
        return "wz_emblem" if source == "bronze" else "dark_metal"
    if component in {"east-colonnade", "east-column-spreading-ledge", "entry-flank-cut-stone"}:
        return "wz_cylinder_stone"
    if component == "east-rain-portico":
        return {"stone": "wz_ashlar", "stone_soft": "wz_soffit", "stone_light": "wz_cylinder_stone"}[source]
    if component == "entry-canopy-downlights":
        return "diffuser" if source == "fixture_light" else "aluminum"
    if component in {"east-portal-frames", "west-portal-frames"}:
        return {"glazing": "library_entry_glass", "glass_matte": "wz_frost", "joinery": "dark_metal",
                "metal": "aluminum", "stone_light": "step"}[source]
    if role == "window":
        return {"metal": "aluminum", "joinery": "grey_metal", "glazing": "wz_front_glass", "glass_matte": "wz_frost",
                "roof_edge": "ln_mullion", "sky-glass": "wz_vault_glass", "stone": "wz_ashlar",
                "stone_light": "stone_light"}.get(source, BASE_586[source])
    if component.startswith(("barrel-", "flat-roof-", "service-roof-")):
        return {"glazing": "wz_vault_glass", "metal": "grey_metal", "joinery": "dark_metal", "stone": "roof_light",
                "sky-glass": "wz_vault_glass", "roof_shell": "roof", "equipment": "device_white"}.get(source, BASE_586[source])
    if role == "wall" and component.startswith(("base-", "upper-")):
        return {"stone_light": "wz_ashlar", "stone_soft": "wz_ashlar", "stone": "wz_ashlar",
                "plaster": "warm_brick_pale", "reveal": "wz_ashlar"}.get(source, BASE_586[source])
    if role == "stair":
        return "step" if source.startswith("stone") else BASE_586[source]
    if role == "ceiling" and source in {"wall", "stone_light", "stone_soft"}:
        return "wz_soffit" if component == "ceiling-L1" else "ceiling_white"
    if room == "L2-214" and source in {"wood", "wood_light", "joinery"}:
        return "wz_room_wood"
    if role == "door" and source == "joinery":
        return "oak"
    if role == "site":
        return "plinth"
    return BASE_586[source]


def teaching(component, role, room, source):
    if component == "main-lettering":
        return "gold_letter"
    if role == "wall" and (component.endswith("-skin") or component.endswith("-round-walls")):
        if source in {"wall", "brick", "plaster", "stone_light"}:
            return "fs_tile" if component.startswith("A") or "round" in component else "fs_tile_shadow"
    if component in {"portico-vault-and-band", "portico-edges", "portico-oculi"}:
        return {"stone_light": "fs_arc", "roof_shell": "roof_light", "plaster": "ceiling_white", "wall": "fs_arc",
                "stone": "stone_light", "mortar": "warm_mortar", "glass_matte": "fs_window", "metal": "aluminum"}[source]
    if component == "portico-columns":
        return "fs_column" if source == "stone" else "warm_mortar"
    if role == "window":
        return {"glass_matte": "fs_window", "glazing": "fs_window", "metal": "aluminum", "joinery": "aluminum",
                "stone_light": "fs_arc", "mortar": "warm_mortar"}.get(source, BASE_583[source])
    if role == "trim" and "-elevational-trim" in component:
        return {"stone_light": "fs_arc", "trim": "fs_tile", "mortar": "warm_mortar", "stone": "stone_light"}.get(source, BASE_583[source])
    if role == "roof":
        return {"sky-glass": "fs_skylight", "metal": "grey_metal", "equipment": "device_white", "plaster": "roof_light",
                "wall": "roof_light"}.get(source, BASE_583[source])
    if role == "site":
        return "plinth"
    if role == "stair" and source in {"stone", "stone_light", "floor"}:
        return "step"
    if room == "A1-101":
        if component == "A1-101-soft-panels":
            return "fs_acoustic" if source == "fabric" else "dark_metal"
        if component == "A101-tiered-floor":
            return "fs_auditorium_floor" if source == "floor" else "fs_stage_wood"
        if role == "wall":
            return "fs_acoustic" if source in {"plaster", "stone"} else "dark_metal"
        if role == "ceiling":
            return "diffuser" if source == "fixture_light" else "ceiling_white"
        return {"fabric": "fs_blue_seat", "wood": "fs_stage_wood", "wood_light": "oak_pale", "joinery": "fs_stage_wood",
                "paper": "projection", "equipment": "screen", "stone_light": "oak_pale"}.get(source, BASE_583[source])
    if room in {"A1-106", "A1-107", "A4-402", "A4-403"} and role == "furniture":
        return {"paper": "projection", "wood": "fs_stage_wood", "joinery": "oak_pale", "fabric": "fabric_grey",
                "wood_light": "oak_pale"}.get(source, BASE_583[source])
    if role == "furniture" and room.startswith(("B", "C")):
        return {"stone_light": "fs_labtop" if room.startswith("B") else "device_white", "equipment": "device_white",
                "metal": "grey_metal", "joinery": "painted_metal"}.get(source, BASE_583[source])
    if role == "ceiling" and source in {"plaster", "wall", "stone_light"}:
        return "ceiling_white"
    return BASE_583[source]


def lingnan(component, role, room, source):
    if component == "R16/ENTRY038/CURVED-LANDING":
        return "step"
    if component == "R16/ENTRY038/GRADED-COURT":
        return "paving"
    if component.startswith("guardian."):
        return "ln_lion_base" if ".pedestal/" in component or ".relief/" in component else "ln_lion"
    if component.startswith("portal.") and source == "limestone":
        return "ln_portal"
    if component.startswith(("site.stair.", "site.hand.")) and source in {"limestone", "plinth"}:
        return "step"
    if role == "foundation":
        return "plinth"
    if component.startswith("atrium.grand_piano/"):
        return "paper" if source == "paper" else "aluminum" if source == "metal" else "ln_piano"
    if component.startswith("lecture.302.suspended_grid/"):
        return {"light": "diffuser", "glass": "interior_glass", "metal": "aluminum", "plaster": "ceiling_white"}[source]
    if component.startswith("lecture.302.visible_fittings/"):
        return {"display": "screen", "metal": "grey_metal", "mullion": "ln_mullion", "oak": "ln_timber",
                "plaster": "wall_paint"}[source]
    if room == "302" and source == "upholstery":
        return "fabric_dark"
    return BASE_577[source]


ASSIGN = {"000010": library, "000011": administration, "000037": teaching, "000038": lingnan}
