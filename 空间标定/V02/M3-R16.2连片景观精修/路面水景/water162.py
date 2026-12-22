"""Independent optical materials and Chao Fountain spray on the surveyed pools."""

from dataclasses import dataclass
from math import cos, pi, radians, sin, sqrt, tau

import bpy
import numpy as np

from material162 import Graph, PREFIX, scene_control, time_value


WIND = "R16.2 · 水面风力"
FOUNTAIN_WATER = "超泉 · 显示静水"
FOUNTAIN_JETS = "超泉 · 水柱演示"
FOUNTAIN_CENTER = np.array((113.63319500670822, 334.66372566198703))


@dataclass(frozen=True)
class Optics:
    label: str
    absorption: tuple
    scattering: tuple
    forward: float
    waves: tuple
    mean_angle: float
    short_relief: float
    roughness: float
    rise: float
    radius: float
    tint: tuple
    closed: bool


WATER = {
    "north": Optics("北湖林冠水影",
                    (.301, .172, .321), (.038, .065, .041), .46,
                    ((1.14, .0017), (.69, .00135), (.39, .00105), (.24, .00066),
                     (.132, .00040), (.076, .00018), (.043, .00010)),
                    .92, .00063, .013, .00061, .29, (.988, .996, .976, 1.), True),
    "song": Optics("松园湖橄榄绿浅滩",
                   (.601, .325, .854), (.158, .258, .070), .37,
                   ((1.02, .00110), (.61, .00079), (.34, .00062), (.25, .00043),
                    (.145, .00028), (.071, .00015), (.048, .00008)),
                   .46, .00043, .017, .00051, .31, (.973, .993, .943, 1.), True),
    "chao": Optics("超泉浅蓝池水",
                   (.171, .071, .054), (.020, .039, .042), .25,
                   ((.65, .00061), (.42, .00049), (.31, .00038), (.20, .00022),
                    (.132, .00017), (.08, .00010), (.052, .00006)),
                   .71, .00031, .015, .00036, .23, (.995, .998, .999, 1.), False),
    "pearl": Optics("珠江前航道的风纹",
                    (.677, .661, .860), (.234, .250, .211), .63,
                    ((4.1, .0162), (2.9, .0113), (1.82, .0084), (.93, .0043),
                     (.46, .0024), (.27, .00124), (.109, .00044)),
                    .21, .00110, .024, .00118, .29, (.991, .992, .975, 1.), False),
}


def volume(g, coefficients, column=9):
    node = g.node("ShaderNodeVolumeCoefficients", "每米吸收、公称散射与相函数", column)
    for key, val in (
        ("Absorption Coefficients", coefficients.absorption),
        ("Scatter Coefficients", coefficients.scattering),
    ):
        socket = node.inputs[key]
        socket.default_value = (*val, 1.) if len(socket.default_value) == 4 else val
    node.inputs["Anisotropy"].default_value = coefficients.forward
    return node.outputs[0]


def oscillations(g, p, time, distance, wind, settings, level_name):
    gust = g.noise(g.vector("MULTIPLY", p, (.42, .71, .53)), .44, 2.1, label="沿风场拉伸的微阵风")
    phase_lag = g.noise(p, .66, 2.6, label="随位置变化的破相")
    depth = {"north": 1.42, "song": 1.11, "chao": .46, "pearl": 2.5}[level_name]
    amplitude = g.range(distance, .035, 2.38, .24, 1., label="近岸风波逐渐收小")
    amplitude = g.math("MULTIPLY", amplitude, g.math("MULTIPLY_ADD", gust, .94, .51), column=7)
    amplitude = g.math("MULTIPLY", amplitude, wind, column=8)
    direct = (0.13, -.47, .36, -.15, .65, -1.22, 1.03)
    phases = (.44, 2.11, 4.7, 1.53, .11, 5.50, 3.8)
    total = None
    for i, (wavelength, height) in enumerate(settings.waves):
        angle = settings.mean_angle + direct[i]
        k = tau / wavelength
        dispersion = sqrt((9.80665 * k + 7.28e-5 * k**3) * np.tanh(k * depth))
        drift = g.vector("DOT_PRODUCT", p, (k * cos(angle), k * sin(angle), 0.), column=3,
                         label=f"{wavelength:g} 米行波")
        elapsed = g.math("MULTIPLY_ADD", time, -dispersion, phases[i], column=3)
        distorted = g.math("MULTIPLY_ADD", phase_lag, 1.11 + .35 * i, elapsed, column=4)
        phase = g.math("ADD", drift, distorted, column=5)
        wave = g.math("MULTIPLY", g.math("SINE", phase, column=6), height, column=6)
        total = wave if total is None else g.math("ADD", total, wave, column=7)
    progress = g.vector("SCALE", (0.14, .07, 0.), time)
    moved = g.vector("ADD", p, progress)
    short = g.noise(g.vector("MULTIPLY", moved, (.72, 1.2, .91)), 14.1, 2.7, label="碎风纹")
    fine = g.math("MULTIPLY_ADD", short, settings.short_relief, total, column=7)
    return g.math("MULTIPLY", fine, amplitude, column=8), gust


def shore_wave(g, distance, facing, time, p, wind, settings):
    strip = g.range(distance, .04, 1.48, .82, 0., label="短波传播止于原登记岸线")
    break_wave = g.noise(p, 1.22, 2.1, label="防止整条岸线同相起伏")
    phase = g.math("MULTIPLY_ADD", distance, tau / settings.radius,
                   g.math("MULTIPLY_ADD", time, -6.4, g.math("MULTIPLY", break_wave, 2.88)), column=6)
    height = g.math("SINE", phase, column=7)
    exposed = g.math("MULTIPLY_ADD", facing, .58, .40, column=6)
    height = g.math("MULTIPLY", height, g.math("MULTIPLY", strip, exposed, column=7), column=8)
    return g.math("MULTIPLY", height, g.math("MULTIPLY", wind, settings.rise, column=7), column=9)


def jet_rings(g, scene, position, time):
    delta = g.vector("SUBTRACT", position, (*FOUNTAIN_CENTER, 0), label="环喷中心")
    flat = g.vector("MULTIPLY", delta, (1., 1., 0.))
    radial = g.vector("LENGTH", flat, column=3)
    cycle = g.math("MULTIPLY", time, -10.1, column=3)
    field = g.noise(flat, 1.85, 2.7, label="77 个喷口并非一个相位")
    broken = g.math("MULTIPLY_ADD", field, 4.61, cycle, column=4)
    ring_phase = g.math("MULTIPLY_ADD", radial, 31.9, broken, column=5)
    bumps = []
    for r, span in ((0., 1.5), (1.29, 1.2), (2.73, 1.4), (4.20, 1.8)):
        d = g.math("ABSOLUTE", g.math("SUBTRACT", radial, r, column=4), column=5)
        bumps.append(g.range(d, .065, span, 1., .0, label="各圈回落水击散开"))
    envelope = g.math("MAXIMUM", g.math("MAXIMUM", bumps[0], bumps[1]),
                      g.math("MAXIMUM", bumps[2], bumps[3]), column=6)
    activity = scene_control(g, scene, FOUNTAIN_JETS, "随超泉水柱演示")
    amplitude = g.math("MULTIPLY", g.math("MULTIPLY", activity, .0026), envelope, column=7)
    ripple = g.math("MULTIPLY", g.math("SINE", ring_phase, column=6), amplitude, column=8)
    return ripple, g.math("MULTIPLY", envelope, activity, column=7)


def water_material(name, scene, controls):
    settings = WATER[name]
    material = bpy.data.materials.new(PREFIX + "WATER/" + name)
    material.use_nodes = True
    material.diffuse_color = {
        "north": (.068, .143, .091, 1.),
        "song": (.125, .188, .072, 1.),
        "chao": (.104, .297, .312, 1.),
        "pearl": (.111, .146, .119, 1.),
    }[name]
    material["r162_profile"] = "water:" + name
    material["surface_label_zh"] = settings.label
    material["registered_water_z_m"] = controls["water_z_m"]
    material["absorption_per_m"] = settings.absorption
    material["scattering_per_m"] = settings.scattering
    material["optical_state"] = "inferred"
    material["wave_wavelengths_m"] = [x for x, y in settings.waves]
    tree = material.node_tree
    tree.nodes.clear()
    g = Graph(tree)
    geometry = g.node("ShaderNodeNewGeometry", "固定原岸线与波动法线", 0)
    world = geometry.outputs["Position"]
    x0, y0, _, _ = controls["bounds_m"]
    p = g.vector("SUBTRACT", world, (x0, y0, controls["water_z_m"]), label="近水面局部原点")
    red, exposure, _, _ = g.field(controls, world, "已保存水面与真实出露岸段距离")
    distance = g.math("MULTIPLY", red, controls["shoreline_limit_m"], column=5)
    clock = time_value(g, scene)
    wind = scene_control(g, scene, WIND, "水面风力基准倍率")
    heights, gust = oscillations(g, p, clock, distance, wind, settings, name)
    mixed_waves = g.math("ADD", heights, shore_wave(g, distance, exposure, clock, p, wind, settings), column=10)
    surface_roughness = g.math("MULTIPLY_ADD", gust, .013, settings.roughness, column=8)
    if name == "chao":
        rings, activity = jet_rings(g, scene, world, clock)
        mixed_waves = g.math("ADD", mixed_waves, rings, column=11)
        surface_roughness = g.math("MULTIPLY_ADD", activity, .053, surface_roughness, column=9)
    normal = g.bump(mixed_waves, .48, 1.0, column=12, label="风纹、逆岸波及真实出光法线")
    glass = g.node("ShaderNodeBsdfPrincipled", "水面菲涅耳 IOR 1.333", 13, {
        "Base Color": settings.tint, "Normal": normal, "Roughness": surface_roughness,
        "IOR": 1.333, "Specular IOR Level": .50, "Transmission Weight": 1.,
    })
    # Direct-light shadow transport approximation, then Beer-Lambert
    # attenuation inside the registered closed water medium.
    paths = g.node("ShaderNodeLightPath", "保持日间入水光照", 12)
    shadow = g.node("ShaderNodeBsdfTransparent", "阴影路径继续穿过水层", 13, {0: (.993, .995, .988, 1.)})
    mix = g.node("ShaderNodeMixShader", "日照传输", 14, {
        0: paths.outputs["Is Shadow Ray"], 1: glass.outputs["BSDF"], 2: shadow.outputs[0],
    })
    output = g.node("ShaderNodeOutputMaterial", "水面与水层输出", 15, {"Surface": mix.outputs[0]})
    if settings.closed:
        g.set(output.inputs["Volume"], volume(g, settings, column=14))
    return material


def make_mesh(collection, suffix, vertices, faces, material, role, source):
    name = PREFIX + suffix
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj["component_id"] = name
    obj["entity_id"] = name.rsplit("/", 1)[0]
    obj["part_id"] = "SYSU-SC-R162-SURFACE-PUBLIC"
    obj["role"] = role
    obj["geometry_revision"] = "R16.2"
    obj["evidence_status"] = "inferred"
    obj["r162_source"] = source
    return obj


def visibility(scene, obj, property_name):
    for field in ("hide_viewport", "hide_render"):
        driver = obj.driver_add(field).driver
        variable = driver.variables.new()
        variable.name = "show"
        variable.type = "SINGLE_PROP"
        target = variable.targets[0]
        target.id_type = "SCENE"
        target.id = scene
        target.data_path = f'["{property_name}"]'
        driver.expression = "1 - show"


def optical_volume(scene, collection, name, row):
    profile = WATER[name]
    mat = bpy.data.materials.new(PREFIX + "MEDIUM/" + name)
    mat.use_nodes = True
    mat["r162_profile"] = "medium:" + name
    mat.node_tree.nodes.clear()
    g = Graph(mat.node_tree)
    shell = g.node("ShaderNodeBsdfTransparent", "介质边界透光", 4, {0: (1., 1., 1., 1.)})
    g.node("ShaderNodeOutputMaterial", "配合上方同坐标原水面", 7,
           {"Surface": shell.outputs[0], "Volume": volume(g, profile, column=5)})
    z = row["water_z_m"]
    top = z - .009
    bottom = z - (.48 if name == "chao" else 1.47)
    ring = np.array(row["ring_xy_m"])
    count = len(ring)
    v = [(*p, h) for h in (top, bottom) for p in ring]
    f = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))]
    f.extend((i, i + count, (i + 1) % count + count, (i + 1) % count) for i in range(count))
    obj = make_mesh(collection, "MEDIUM/" + name, v, f, mat, "water_optical_medium", row["owner"])
    if name == "chao":
        obj["part_id"] = "SYSU-SC-DRAFT-PART-000038"
    obj["r162_top_z_m"] = top
    obj["r162_bottom_z_m"] = bottom
    if name == "chao":
        visibility(scene, obj, FOUNTAIN_WATER)
    else:
        sediment = bpy.data.materials.new(PREFIX + "MEDIUM/pearl-bed")
        sediment.use_nodes = True
        node = sediment.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (.062, .070, .055, 1.)
        node.inputs["Roughness"].default_value = .96
        bed = [(*xy, bottom + .035) for xy in ring]
        make_mesh(collection, "MEDIUM/pearl-bed", bed, [tuple(range(count))], sediment,
                  "optical_bed_display", row["owner"])
    return obj


def nozzle_layout():
    """Read the inferred outlet arrangement already used by R16."""
    from pathlib import Path
    import sys

    source = Path(__file__).resolve().parents[2] / "M3-R16北湖西岸岭南学院连续景观" / "建筑" / "超泉"
    path = str(source)
    if path not in sys.path:
        sys.path.insert(0, path)
    from fountain_16 import nozzle_layout as layout
    return layout()


def jet_skin(scene):
    mat = bpy.data.materials.new(PREFIX + "FOUNTAIN/jet-water")
    mat.use_nodes = True
    mat.diffuse_color = (.58, .72, .77, 1.)
    mat["r162_profile"] = "fountain:jet"
    mat.node_tree.nodes.clear()
    g = Graph(mat.node_tree)
    p = g.node("ShaderNodeNewGeometry", "喷柱外表随水流变化", 0).outputs["Position"]
    moving = g.vector("ADD", p, g.vector("SCALE", (.03, -.016, -5.1), time_value(g, scene)))
    streaks = g.noise(g.vector("MULTIPLY", moving, (1.37, 1.53, .22)), 25.0, 2.5)
    shade = g.color(g.range(streaks, .25, .76, .05, .82),
                    (.718, .794, .811, 1.), (.958, .995, 1., 1.), label="含气透明水柱")
    normal = g.bump(streaks, .53, .00135, label="随流动的碎亮水纹")
    liquid = g.node("ShaderNodeBsdfPrincipled", "薄水柱透射和含气白沫", 9, {
        "Base Color": shade, "Roughness": g.range(streaks, .15, .81, .085, .26),
        "Transmission Weight": .65, "IOR": 1.333, "Normal": normal,
    })
    z = g.node("ShaderNodeSeparateXYZ", "上升后段由水滴进入雾幕", 2, {0: p}).outputs["Z"]
    height = g.range(z, 14.9, 17.45, 0., .90, column=4)
    broken = g.range(streaks, .32, .60, .80, 0., column=5, label="断续的喷柱亮丝")
    opening = g.math("MULTIPLY", height, broken, column=7)
    air = g.node("ShaderNodeBsdfTransparent", "破碎水滴之间的空气", 9, {0: (1., 1., 1., 1.)})
    jet = g.node("ShaderNodeMixShader", "含气剪切与亮丝", 10, {
        0: opening, 1: liquid.outputs[0], 2: air.outputs[0],
    })
    g.node("ShaderNodeOutputMaterial", "", 11, {"Surface": jet.outputs[0]})
    return mat


def add_float(mesh, name, values):
    attribute = mesh.attributes.new(name, "FLOAT", "POINT")
    attribute.data.foreach_set("value", np.asarray(values, dtype=np.float32))


def add_vector(mesh, name, values):
    attribute = mesh.attributes.new(name, "FLOAT_VECTOR", "POINT")
    attribute.data.foreach_set("vector", np.ascontiguousarray(values, dtype=np.float32).ravel())


def droplet_mover(obj):
    group = bpy.data.node_groups.new(PREFIX + "FOUNTAIN/弹道", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        group.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")
    mod = obj.modifiers.new("随帧连续的水滴弹道", "NODES")
    mod.node_group = group
    g = Graph(group)
    inputs = g.node("NodeGroupInput", "", 0)
    time = g.node("GeometryNodeInputSceneTime", "随渲染帧率换算秒", 0).outputs["Seconds"]

    def field(data_type, key):
        node = g.node("GeometryNodeInputNamedAttribute", key, 0)
        node.data_type = data_type
        node.inputs["Name"].default_value = key
        return node.outputs["Attribute"]

    delay = field("FLOAT", "r162_spray_phase_s")
    life = field("FLOAT", "r162_spray_life_s")
    velocity = field("FLOAT_VECTOR", "r162_spray_velocity")
    t = g.math("FLOORED_MODULO", g.math("ADD", time, delay, column=1), life, column=2,
               label="离开喷口至回落的时间")
    dr = g.vector("SCALE", velocity, t, column=3)
    gravity = g.vector("SCALE", (0., 0., -4.903325), g.math("MULTIPLY", t, t, column=2), column=3)
    shifted = g.node("GeometryNodeSetPosition", "对每滴独立积分", 5, {
        "Geometry": inputs.outputs["Geometry"], "Offset": g.vector("ADD", dr, gravity, column=4),
    })
    g.node("NodeGroupOutput", "", 6, {"Geometry": shifted.outputs["Geometry"]})


def splash_material():
    material = bpy.data.materials.new(PREFIX + "FOUNTAIN/droplet")
    material.use_nodes = True
    material.diffuse_color = (.695, .816, .839, 1.)
    n = material.node_tree.nodes.get("Principled BSDF")
    n.inputs["Base Color"].default_value = material.diffuse_color
    n.inputs["Roughness"].default_value = .104
    n.inputs["IOR"].default_value = 1.333
    n.inputs["Transmission Weight"].default_value = .58
    return material


def drop_cloud(scene, collection, level, secondary=False):
    rng = np.random.default_rng(57214 if secondary else 57140)
    points, radii, velocities, lifetimes, phases = [], [], [], [], []
    for label, x, y, radial_angle, tip, height in nozzle_layout():
        count = 31 if label != "center" else 330
        if secondary:
            count = 11 if label != "center" else 56
        for j in range(count):
            if secondary:
                radius = rng.uniform(.07, .39) * (2.3 if label == "center" else 1.)
                angle = rng.uniform(0., tau)
                start = (x + radius * cos(angle), y + radius * sin(angle), level + rng.uniform(.006, .022))
                velocity = (rng.uniform(.22, 1.05) * cos(angle), rng.uniform(.22, 1.05) * sin(angle),
                            rng.uniform(.51, 2.12))
                radius = rng.uniform(.0024, .0106)
            else:
                f = rng.uniform(.13, 1.05) if label == "center" else rng.uniform(.24, .96)
                height_at_birth = max(f * height, .12)
                dispersal = rng.uniform(.019, .17 + .14 * f) * (1.65 if label == "center" else 1.)
                angle = rng.uniform(0., tau)
                start = (
                    x + dispersal * cos(angle) + .08 * f * f * cos(radial_angle),
                    y + dispersal * sin(angle) + .08 * f * f * sin(radial_angle),
                    tip + height_at_birth,
                )
                v0 = sqrt(max(.17, 2 * 9.80665 * (height - height_at_birth)))
                velocity = (rng.uniform(.07, .68) * cos(angle) + .13,
                            rng.uniform(.07, .61) * sin(angle) + .045,
                            v0 * rng.uniform(-1.04, .82))
                radius = rng.uniform(.0023, .0104) * (1.42 if label == "center" else 1.)
            life = (velocity[2] + sqrt(velocity[2] ** 2 + 2 * 9.80665 * (start[2] - level))) / 9.80665
            points.append(start)
            velocities.append(velocity)
            radii.append(radius)
            lifetimes.append(life)
            phases.append(rng.uniform(0., life))
    shape = np.array(((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1.53), (0, 0, -1.20)))
    tf = np.array(((4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0),
                   (5, 1, 0), (5, 2, 1), (5, 3, 2), (5, 0, 3)))
    xyz = np.asarray(points)[:, None, :] + np.asarray(radii)[:, None, None] * shape
    faces = tf + (np.arange(len(points)) * len(shape))[:, None, None]
    material = bpy.data.materials.get(PREFIX + "FOUNTAIN/droplet") or splash_material()
    name = "FOUNTAIN/splash" if secondary else "FOUNTAIN/spray"
    obj = make_mesh(collection, name, xyz.reshape(-1, 3).tolist(), faces.reshape(-1, 3).tolist(),
                    material, "fountain_animated_droplets", "R16/FOUNTAIN/NOZZLES")
    obj["part_id"] = "SYSU-SC-DRAFT-PART-000038"
    obj["r162_particle_count"] = len(points)
    obj["r162_frame_physics"] = "Parametric ballistic droplets, cycles independently by outlet."
    add_float(obj.data, "r162_spray_life_s", np.repeat(lifetimes, len(shape)))
    add_float(obj.data, "r162_spray_phase_s", np.repeat(phases, len(shape)))
    add_vector(obj.data, "r162_spray_velocity", np.repeat(velocities, len(shape), axis=0))
    droplet_mover(obj)
    visibility(scene, obj, FOUNTAIN_JETS)
    return obj


def mist(scene, collection, name, center, half, density):
    material = bpy.data.materials.new(PREFIX + f"FOUNTAIN/mist/{name}")
    material.use_nodes = True
    material.node_tree.nodes.clear()
    g = Graph(material.node_tree)
    local = g.node("ShaderNodeTexCoord", "各组喷雾的局部边界", 0).outputs["Generated"]
    centred = g.vector("SUBTRACT", local, (.5, .5, .50))
    if name == "outer":
        planar = g.vector("MULTIPLY", centred, (1., 1., 0.), column=2)
        radial = g.vector("LENGTH", planar, column=3)
        altitude = g.node("ShaderNodeSeparateXYZ", "低喷裙边高度", 2, {0: local}).outputs["Z"]
        soft_rim = g.math("MULTIPLY_ADD", g.noise(planar, 5.5, 2.9), .055, .372)
        thickness = g.range(altitude, .20, .85, .115, .037)
        rim = g.range(g.math("ABSOLUTE", g.math("SUBTRACT", radial, soft_rim)), .007, thickness, .89, 0.,
                      label="外圈喷嘴厚度随高度和局部风场变化")
        bottom = g.range(altitude, .01, .11, 0., 1.)
        taper = g.range(altitude, .39, .94, .99, 0.)
        layer = g.math("MULTIPLY", bottom, taper, column=5)
        envelope = g.math("MULTIPLY", rim, layer, column=5)
    else:
        distance = g.vector("LENGTH", centred, column=2)
        envelope = g.range(distance, .14, .47, .98, .0, label="边缘渐隐的含气水滴")
    drift = g.vector("ADD", local, g.vector("SCALE", (.048, .025, -.28), time_value(g, scene)))
    cellular = g.noise(drift, 5.8, 2.8, label="蒸散和风送水雾的移动")
    density = g.math("MULTIPLY", envelope, g.range(cellular, .23, .83, 0., density), column=5)
    scatter = g.node("ShaderNodeVolumeScatter", "顺光与逆光的水滴散射", 6, {
        "Color": (.945, .977, .994, 1.), "Density": density, "Anisotropy": .33,
    })
    g.node("ShaderNodeOutputMaterial", "", 7, {"Volume": scatter.outputs[0]})
    vertices = [
        tuple(np.asarray(center) + np.asarray(signs) * half)
        for signs in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                      (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))
    ]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    obj = make_mesh(collection, f"FOUNTAIN/mist/{name}", vertices, faces, material, "fountain_local_mist",
                    "R16/FOUNTAIN/NOZZLES")
    obj["part_id"] = "SYSU-SC-DRAFT-PART-000038"
    visibility(scene, obj, FOUNTAIN_JETS)
    return obj


def fountain_effects(scene, collection, level):
    x, y = FOUNTAIN_CENTER
    return [
        drop_cloud(scene, collection, level),
        drop_cloud(scene, collection, level, secondary=True),
        mist(scene, collection, "core", (x + .13, y, level + 6.55), (1.14, 1.05, 5.45), 2.72),
        mist(scene, collection, "middle", (x + .13, y + .10, level + 2.47), (3.55, 3.53, 2.78), .91),
        mist(scene, collection, "outer", (x, y, level + 1.48), (5.21, 5.21, 1.42), .72),
        mist(scene, collection, "splash", (x, y, level + .26), (4.85, 4.91, .41), .97),
    ]
