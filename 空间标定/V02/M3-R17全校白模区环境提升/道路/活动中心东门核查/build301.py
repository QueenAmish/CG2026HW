"""Author the four clipped, editable support pieces from the saved public grade."""

import json
from pathlib import Path
import sys

import bmesh
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import entry301 as entry

WORK = HERE / "工作"
S_MIN, S_MAX = 14.65, 20.60
U_START, U_END = 43.0, 57.53
U_TIE = 58.165
VERTEX_ATTRIBUTE = "r171_301_distance_from_grade"


def linspace(start, end, count):
    return [start + (end - start) * index / (count - 1) for index in range(count)]


def lerp(a, b, fraction):
    return a + (b - a) * fraction


def grade(ground, u, s):
    z, surface_code = entry.ground_at(ground, u, s)
    if surface_code != 40:
        raise ValueError(f"Support extends beyond the saved 301 forecourt at ({u:.4f}, {s:.4f}), code {surface_code}")
    return z


def catch_grade(ground, u, s_low, s_high, z_target):
    if grade(ground, u, s_high) <= z_target:
        return s_high
    for _ in range(15):
        center = (s_high + s_low) * .5
        if grade(ground, u, center) <= z_target:
            s_low = center
        else:
            s_high = center
    return (s_high + s_low) * .5


def volume(collection, rows, kind, title, material, source):
    """Close paired above/below sections, sharing every intermediate edge."""
    nr, nc = len(rows), len(rows[0])
    points, elevations = [], []
    for bottom in (False, True):
        for row in rows:
            for u, s, top, foot, level in row:
                z = foot if bottom else top
                points.append(entry.world(u, s, z))
                elevations.append(z - level)
    layer = nr * nc
    faces = []
    for i in range(nr - 1):
        for j in range(nc - 1):
            a = i * nc + j
            face = (a, a + 1, a + nc + 1, a + nc)
            faces.append(face)
            faces.append(tuple(v + layer for v in reversed(face)))
    perimeter = (list(range(nc)) + [i * nc + nc - 1 for i in range(1, nr)]
                 + [(nr - 1) * nc + j for j in range(nc - 2, -1, -1)]
                 + [i * nc for i in range(nr - 2, 0, -1)])
    for a, b in zip(perimeter, perimeter[1:] + perimeter[:1]):
        faces.append((b, a, a + layer, b + layer))
    mesh = bpy.data.meshes.new(title)
    mesh.from_pydata(points, [], faces)
    mask = mesh.attributes.new(VERTEX_ATTRIBUTE, "FLOAT", "POINT")
    mask.data.foreach_set("value", elevations)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(title, mesh)
    collection.objects.link(obj)
    obj["component_id"] = entry.PREFIX + kind
    obj["geometry_revision"] = entry.REVISION
    obj["part_id"] = entry.PART
    obj["entity_id"] = entry.ENTITY
    obj["r171_evidence_state"] = "inferred"
    obj["r171_source_components"] = source
    obj["r171_evidence_ids"] = "E301-2015; E301-2025; E301-PACKED; E301-GRADE"
    return obj


def wings(collection, ground, material):
    for kind, (outside, mouth, inside) in entry.WING_LIMITS.items():
        rows = [[(entry.rim(s) - .030, s), (entry.rim(s) - .295, s)] for s in linspace(outside, mouth, 24)[:-1]]
        rows.append([(entry.rim(mouth) - .030, mouth), (entry.rim(inside) - .295, inside)])
        for ratio in linspace(.2, 1., 5):
            rows.append([(lerp(entry.rim(s) - depth, 41.307, ratio), s)
                         for s, depth in ((mouth, .030), (inside, .295))])
        sections = []
        for row in rows:
            section = []
            for u, s in row:
                z = grade(ground, u, s)
                section.append((u, s, 15.444, z - .032, z))
            sections.append(section)
        side = "北" if kind == "NORTH-BEARING" else "南"
        volume(collection, sections, kind, f"301 东门{side}翼低承台", material,
               ["L1.floor.00", "site.east.landing.00", entry.TILE])


def approach_bed(collection, ground, material):
    rows = []
    stations = linspace(41.327, U_START - .012, 14) + linspace(U_START + .012, U_END - .013, 74)
    for u in stations:
        top = 15.202 if u < U_START else entry.slab_bottom(u) + .011
        s0 = S_MIN + .014
        s1 = catch_grade(ground, u, s0, S_MAX - .014, top + .004)
        row = []
        for s in linspace(s0, s1, 12):
            z = grade(ground, u, s)
            row.append((u, s, top, min(z - .031, top - .015), z))
        rows.append(row)
    return volume(collection, rows, "APPROACH-BED", "301 东门原引坡局部实底", material,
                  ["site.east.entry-step.1", "site.east.entry-step.2", "site.east.road-approach", entry.TILE])


def approach_tie(collection, ground, material):
    rows = []
    start_u = U_END - .0012
    start_z = entry.slab_top(start_u)
    low = S_MIN + .0015
    high = catch_grade(ground, start_u, low, S_MAX - .003, start_z + .001)
    for u in linspace(start_u, U_TIE, 10):
        fraction = (u - start_u) / (U_TIE - start_u)
        row = []
        for s in linspace(low, high, 22):
            start_grade = grade(ground, start_u, s)
            public_z = grade(ground, u, s)
            rise = max(0., start_z - start_grade) * (1. - fraction)
            z = public_z + rise - lerp(.0013, .0032, fraction)
            row.append((u, s, z, public_z - .028, public_z))
        rows.append(row)
    return volume(collection, rows, "APPROACH-TIE", "301 东门原引坡末端齐平接料", material,
                  ["site.east.road-approach", entry.TILE])


def neutral():
    material = bpy.data.materials.new("301 · 承托白模核对")
    material.diffuse_color = (.47, .47, .46, 1.)
    return material


def finish(title, weather, dry):
    """Two physically scaled mineral finishes with contact darkening in the toe."""
    material = bpy.data.materials.new(title)
    material.diffuse_color = (*dry, 1.)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    positions = nodes.new("ShaderNodeNewGeometry")
    broad = nodes.new("ShaderNodeTexNoise")
    broad.label = "浅砂浆和旧面颗粒色差"
    broad.inputs["Scale"].default_value = 13.
    broad.inputs["Detail"].default_value = 2.3
    links.new(positions.outputs["Position"], broad.inputs["Vector"])
    color = nodes.new("ShaderNodeMixRGB")
    color.inputs[1].default_value = (*(x * .8 for x in dry), 1.)
    color.inputs[2].default_value = (*(x * 1.13 for x in dry), 1.)
    links.new(broad.outputs["Fac"], color.inputs[0])
    attr = nodes.new("ShaderNodeAttribute")
    attr.attribute_name = VERTEX_ATTRIBUTE
    wet = nodes.new("ShaderNodeMapRange")
    wet.label = "只在接地面上方逐渐减弱"
    wet.inputs["From Min"].default_value = .003
    wet.inputs["From Max"].default_value = .125 if weather == "toe" else .065
    wet.inputs["To Min"].default_value = .64 if weather == "toe" else .13
    wet.inputs["To Max"].default_value = 0.
    links.new(attr.outputs["Fac"], wet.inputs["Value"])
    grade_tone = nodes.new("ShaderNodeMixRGB")
    grade_tone.blend_type = "MULTIPLY"
    grade_tone.inputs[2].default_value = (.67, .69, .69, 1.)
    links.new(wet.outputs["Result"], grade_tone.inputs[0])
    links.new(color.outputs["Color"], grade_tone.inputs[1])
    links.new(grade_tone.outputs["Color"], bsdf.inputs["Base Color"])
    rough = nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = .73
    rough.inputs["To Max"].default_value = .92
    links.new(broad.outputs["Fac"], rough.inputs["Value"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    grains = nodes.new("ShaderNodeTexNoise")
    grains.label = "细矿物骨料"
    grains.inputs["Scale"].default_value = 508. if weather == "toe" else 363.
    grains.inputs["Detail"].default_value = 2.5
    links.new(positions.outputs["Position"], grains.inputs["Vector"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .26
    bump.inputs["Distance"].default_value = .0024
    links.new(grains.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return material


def separate_library(collection, path):
    bpy.data.libraries.write(str(path), {collection}, fake_user=True, compress=True)


def main():
    scene = bpy.context.scene
    ground, trees = entry.base_inputs(scene)
    defects, path = entry.input_checks(ground, trees)
    if defects:
        raise ValueError(f"Review the read-only sources: {defects}")
    collection = bpy.data.collections.new(entry.GROUP)
    collection["r171_entry301"] = entry.REVISION
    scene.collection.children.link(collection)
    white = neutral()
    wings(collection, ground, white)
    approach_bed(collection, ground, white)
    tie = approach_tie(collection, ground, white)
    report = entry.review(scene)
    (WORK / "301东门白模构造复核.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    if not report["passed"]:
        raise ValueError(f"White module did not pass: {report['defects']}")
    separate_library(collection, WORK / "301东门接地白模.blend")
    footing = finish("301 东门 · 低承托浅灰矿物", "toe", (.278, .282, .271))
    apron = finish("301 东门 · 引坡收口旧灰硬铺", "paving", (.205, .215, .208))
    for obj in collection.objects:
        obj.data.materials[0] = apron if obj == tie else footing
    separate_library(collection, entry.ASSET)
    print("301_FLANK_ASSET", sum(len(obj.data.polygons) for obj in collection.objects), path, flush=True)


if __name__ == "__main__":
    main()
