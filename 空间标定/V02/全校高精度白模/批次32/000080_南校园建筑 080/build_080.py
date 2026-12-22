"""Build the 279 Infirmary at its V01 coordinates. Run in Blender background mode."""

import json
from math import cos, pi, sin, sqrt
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
CAMPUS = json.loads((ROOT / 'campus_input.json').read_text(encoding='utf-8'))
SOUTH_WEST, SOUTH_EAST, NORTH_EAST, NORTH_WEST = np.array(CAMPUS['frozen_plan']['coordinates'][0][-2::-1])
ORIGIN = SOUTH_WEST
LENGTH = float(np.linalg.norm(SOUTH_EAST - ORIGIN))
U = (SOUTH_EAST - ORIGIN) / LENGTH
V = np.array([-U[1], U[0]])
WIDTH = float((NORTH_WEST - ORIGIN) @ V)
T = .34
CENTER = LENGTH / 2
FLOORS = {'L1': 21.12, 'L2': 24.42, 'L3': 27.68}
BASEMENT_Z = 18.18
LEVELS = {'B1': BASEMENT_Z, **FLOORS}
GRADE = 20.2524422
EAVE = 30.53
HALL_Y = 5.12
NORTH_HALL = 6.22
SOUTH_HALL = 4.02
WELL = (10.41, 14.30, .54, 3.53)
STAIR_X = 14.92
APPROACH_Y = WIDTH + 3.03
TREAD_COUNT = 7
WEST_EVIDENCE = ('080-W26', '080-HIST', '080-DESIGN')
BASEMENT_EVIDENCE = ('080-B1-OFFICIAL', '080-W26', '080-DESIGN')
WEST_B1_OPENINGS = ((3.61, .36, 19.44, 20.68), (4.38, .38, 19.45, 20.68))
BASEMENT_WEST = 9.55
BASEMENT_EAST = 15.70
BASEMENT_ARM_Y = 6.37
BASEMENT_CORRIDOR_Y = 5.43
WEST_CUT_M = 1.0524422

PALETTE = {
    'brick': (.54, .52, .495), 'stone': (.71, .695, .66), 'roof': (.365, .38, .38),
    'roof_trim': (.445, .449, .442), 'mortar': (.66, .65, .63), 'plaster': (.78, .765, .73),
    'cream_facing': (.71, .705, .675), 'window_frame': (.365, .348, .335), 'glass': (.23, .25, .26),
    'door_wood': (.37, .347, .326), 'metal': (.45, .457, .457), 'floor': (.69, .675, .64),
    'casework': (.555, .537, .50), 'fabric': (.75, .738, .708), 'equipment': (.71, .725, .72),
    'site_soil': (.62, .606, .568), 'site_path': (.70, .686, .65), 'dark_recess': (.23, .224, .216),
    'granite_plinth': (.59, .585, .559), 'terracotta_relief': (.581, .53, .487),
}


def world(point):
    x, y, z = point
    a, b = ORIGIN + U * x + V * y
    return float(a), float(b), float(z)


class Ground:
    def __init__(self, filename):
        data = np.load(filename)
        tri = np.asarray(data['tri'], dtype=float)
        self.a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        self.b = b - self.a
        self.c = c - self.a
        self.det = self.b[:, 0] * self.c[:, 1] - self.b[:, 1] * self.c[:, 0]
        self.area = np.abs(self.det) > 1e-9
        self.safe_det = np.where(self.area, self.det, 1.0)
        self.kind = data['kind']

    def height(self, x, y):
        q = np.array(world((x, y, 0)))[:2]
        dx, dy = (q - self.a[:, :2]).T
        s = (dx * self.c[:, 1] - dy * self.c[:, 0]) / self.safe_det
        t = (self.b[:, 0] * dy - self.b[:, 1] * dx) / self.safe_det
        match = self.area & (s >= -1e-6) & (t >= -1e-6) & (s + t < 1.000001)
        if not np.any(match):
            raise ValueError(f'No R19.3 display surface at {q}')
        z = self.a[match, 2] + s[match] * self.b[match, 2] + t[match] * self.c[match, 2]
        return float(z.max())


def smoothstep(value):
    t=min(1.,max(0.,value))
    return t*t*(3-2*t)


def west_grade(x,s,z):
    transverse=1-smoothstep((-x-.60)/3.25)
    south=smoothstep((s+1.10)/2.55)
    north=1-smoothstep((s-5.45)/2.25)
    return z-WEST_CUT_M*transverse*south*north


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.materials = []

    def add(self, vertices, faces, material):
        base = len(self.vertices)
        self.vertices.extend(tuple(map(float, p)) for p in vertices)
        self.faces.extend(tuple(base + i for i in f) for f in faces)
        self.materials.extend([material] * len(faces))
        return base

    def prism(self, cross, other, material):
        n = len(cross)
        if n != len(other) or n < 3:
            raise ValueError('Invalid solid profile')
        return self.add([*cross, *other], [tuple(range(n - 1, -1, -1)), tuple(range(n, n * 2)),
                        *((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))], material)

    def box(self, x0, x1, y0, y1, z0, z1, material):
        if min(x1 - x0, y1 - y0, z1 - z0) < .0005:
            return None
        p = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return self.prism([(x, y, z0) for x, y in p], [(x, y, z1) for x, y in p], material)

    def tube(self, points, radius, material, sides=10):
        points = [Vector(p) for p in points]
        vertices = []
        for i, point in enumerate(points):
            before = (point - points[i - 1]).normalized() if i else (points[1] - point).normalized()
            after = (points[i + 1] - point).normalized() if i + 1 < len(points) else before
            tangent = (before + after).normalized()
            guide = Vector((0, 0, 1)) if abs(tangent.z) < .93 else Vector((1, 0, 0))
            right = tangent.cross(guide).normalized()
            up = right.cross(tangent).normalized()
            vertices.extend(tuple(point + radius * (cos(j * 2 * pi / sides) * right + sin(j * 2 * pi / sides) * up)) for j in range(sides))
        faces = [tuple(range(sides - 1, -1, -1))]
        for i in range(len(points) - 1):
            a = i * sides
            faces.extend((a+j, a+(j+1)%sides, a+sides+(j+1)%sides, a+sides+j) for j in range(sides))
        faces.append(tuple(range(len(vertices) - sides, len(vertices))))
        return self.add(vertices, faces, material)


class Building:
    def __init__(self):
        self.scene = bpy.context.scene
        self.root = bpy.data.collections.new('Campus_Model')
        self.scene.collection.children.link(self.root)
        self.objects = {}
        self.groups = {}
        self.rooms = []
        self.paths = []
        self.contacts = []
        self.control_points = []
        self.ground = Ground(ROOT / 'site080.npz')
        self.materials = {}
        for name, color in PALETTE.items():
            material = bpy.data.materials.new(name)
            material.diffuse_color = (*color, 1.)
            material.use_nodes = True
            shader = next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            shader.inputs['Base Color'].default_value = (*color, 1.)
            shader.inputs['Roughness'].default_value = .3 if name == 'glass' else .78
            if name == 'glass':
                shader.inputs['Transmission Weight'].default_value = .52
                shader.inputs['IOR'].default_value = 1.46
            self.materials[name] = material

    def add(self, code, title, buffer, role, group, evidence=('080-DESIGN',), state='inferred', walk='', room=None):
        if code in self.objects:
            raise ValueError(f'Duplicate component identifier: {code}')
        if not buffer.faces:
            raise ValueError(f'Empty component: {code}')
        if group not in self.groups:
            collection = bpy.data.collections.new(group)
            self.root.children.link(collection)
            self.groups[group] = collection
        data = bpy.data.meshes.new(title)
        data.from_pydata([world(v) for v in buffer.vertices], [], buffer.faces)
        mat_names = list(dict.fromkeys(buffer.materials))
        for name in mat_names:
            data.materials.append(self.materials[name])
        slots = {name: index for index, name in enumerate(mat_names)}
        for face, name in zip(data.polygons, buffer.materials):
            face.material_index = slots[name]
        edit = bmesh.new()
        edit.from_mesh(data)
        bmesh.ops.recalc_face_normals(edit, faces=list(edit.faces))
        edit.to_mesh(data)
        edit.free()
        data.update()
        obj = bpy.data.objects.new(title, data)
        self.groups[group].objects.link(obj)
        for key in ('part_id', 'entity_id', 'geometry_revision'):
            obj[key] = CAMPUS[key]
        obj['component_id'] = code
        obj['role'] = role
        obj['evidence_state'] = state
        obj['source_ids_json'] = json.dumps(evidence)
        obj['model_level'] = group if group in LEVELS else ''
        obj['component_group'] = group
        if walk:
            obj['walk_role'] = walk
        if room:
            obj['room_id'] = room['id']
            room['fixture_ids'].append(code)
        self.objects[code] = obj
        return obj

    def control(self, code, index=0):
        obj = self.objects[code]
        self.control_points.append({'component_id': code, 'vertex_index': index,
                                    'expected_xyz': list(obj.matrix_world @ obj.data.vertices[index].co)})

    def path(self, name, level, points, clearance=.25):
        self.paths.append({'id': name, 'level': level, 'points': [world(p) for p in points], 'clearance_m': clearance})


def face_map(side, s, d, z):
    return {'N': (s, WIDTH - d, z), 'S': (s, d, z), 'E': (LENGTH - d, s, z), 'W': (d, s, z)}[side]


def profile(buffer, side, points, d0, d1, material):
    return buffer.prism([face_map(side, s, d0, z) for s, z in points],
                        [face_map(side, s, d1, z) for s, z in points], material)


def face_rect(buffer, side, s0, s1, d0, d1, z0, z1, material):
    if min(s1 - s0, d1 - d0, z1 - z0) < .0005:
        return
    profile(buffer, side, [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], d0, d1, material)


def opening(center, width, sill, head, shape='square'):
    return center - width/2, center + width/2, sill, head, shape


def arc(x0, x1, spring, height, segments=16):
    return [((x0+x1)/2 - (x1-x0)/2*cos(pi*j/segments), spring + height*sin(pi*j/segments)) for j in range(segments+1)]


def solid_wall(buffer, side, extent, z0, z1, holes, material='brick', outer=0):
    """Contour each jamb, sill and lintel in load-bearing wall thickness."""
    previous, end = extent
    for a, b, sill, head, shape in sorted(holes):
        if a < previous or b > end or sill < z0 or head > z1:
            raise ValueError(f'Invalid {side} opening {(a, b, sill, head)} in {extent, z0, z1}')
        face_rect(buffer, side, previous, a, outer, T, z0, z1, material)
        face_rect(buffer, side, a, b, outer, T, z0, sill, material)
        if shape == 'square':
            face_rect(buffer, side, a, b, outer, T, head, z1, material)
        else:
            rise = .46 * (b-a)
            rim = arc(a, b, head-rise, rise)
            for p, q in zip(rim, rim[1:]):
                profile(buffer, side, [p,q,(q[0],z1),(p[0],z1)], outer, T, material)
        previous = b
    face_rect(buffer, side, previous, end, outer, T, z0, z1, material)


def arch_voussoirs(buffer, side, center, span, spring, rise, depth, ring, material, count=15, d0=-.046):
    a = span / 2
    def vertex(theta, thickness):
        return center - (a+thickness)*cos(theta), spring + (rise+thickness)*sin(theta)
    for k in range(count):
        start, end = pi*k/count + .004, pi*(k+1)/count - .004
        path = [vertex(start, 0), vertex(end, 0), vertex(end, ring), vertex(start, ring)]
        profile(buffer, side, path, d0, depth, material)


def place_window(mesh, side, hole):
    a, b, sill, head, shape = hole
    w = b-a
    spring = head-.46*w if shape == 'arch' else head
    f = .058
    d0, d1 = .122, .191
    for s in (a, b-f):
        face_rect(mesh, side, s, s+f, d0, d1, sill, spring, 'window_frame')
    face_rect(mesh, side, a+f, b-f, d0, d1, sill, sill+f, 'window_frame')
    face_rect(mesh, side, a+f, b-f, d0, d1, spring-f, spring, 'window_frame')
    mid = (a+b)*.5
    face_rect(mesh, side, mid-.036, mid+.036, d0, d1, sill+f, spring-f, 'window_frame')
    cross = sill + (spring-sill)*.73
    face_rect(mesh, side, a+f, b-f, d0, d1, cross-.026, cross+.026, 'window_frame')
    face_rect(mesh, side, a+f, b-f, .155, .171, sill+f, spring-f, 'glass')
    if shape == 'arch':
        outer = arc(a,b,spring,.46*w)
        inside = arc(a+f,b-f,spring,.46*w-f)
        for p,q,r,s in zip(outer,outer[1:],inside[1:],inside):
            profile(mesh, side, [p,q,r,s], d0, d1, 'window_frame')
        profile(mesh, side, inside, .156, .170, 'glass')
        for s in (mid-.20,mid,mid+.20):
            top = spring + (.46*w-f)*sqrt(max(0,1-((s-mid)/(w/2-f))**2))
            face_rect(mesh, side, s-.02,s+.02,d0,d1,spring,top, 'window_frame')
        arch_voussoirs(mesh, side, mid, w, spring, .46*w, .015, .112, 'brick', 11)
    else:
        face_rect(mesh, side, a-.07,b+.07,-.04,.009,head,head+.086,'brick')
        for s in (a-.032,b+.032):
            face_rect(mesh, side,s-.03,s+.03,-.031,.007,sill,head,'brick')
    face_rect(mesh, side, a-.118,b+.118,-.102,.224,sill-.071,sill,'stone')


def front_door(mesh, hole):
    a, b, z, head, _ = hole
    center = (a+b)/2
    rise = .46*(b-a)
    spring = head-rise
    for s in (a,b-.08):
        face_rect(mesh,'N',s,s+.08,.11,.21,z,spring,'door_wood')
    face_rect(mesh,'N',a+.08,b-.08,.11,.21,spring-.09,spring,'door_wood')
    face_rect(mesh,'N',a-.026,b+.026,-.05,.35,z-.035,z,'stone')
    frame_out = arc(a,b,spring,rise)
    frame_in = arc(a+.078,b-.078,spring,rise-.078)
    for p,q,r,s in zip(frame_out,frame_out[1:],frame_in[1:],frame_in):
        profile(mesh,'N',[p,q,r,s],.11,.20,'door_wood')
    profile(mesh,'N',frame_in,.16,.18,'glass')
    for s in (center-.51,center,center+.51):
        top=spring + (rise-.078)*sqrt(max(0,1-((s-center)/((b-a)/2-.078))**2))
        face_rect(mesh,'N',s-.021,s+.021,.13,.198,spring,top,'door_wood')
    arch_voussoirs(mesh,'N',center,b-a,spring,rise,.018,.172,'brick',21,d0=-.061)
    arch_voussoirs(mesh,'N',center,b-a+.39,spring,rise+.195,.009,.091,'stone',23,d0=-.032)
    for x in (a+.146,b-.146):
        interior_face = (WIDTH-.16, WIDTH-1.11)
        mesh.box(x-.037,x+.037,interior_face[1],interior_face[0],z+.017,spring-.115,'door_wood')
        edge = x + (.040 if x<center else -.040)
        for yy in (WIDTH-.52,WIDTH-.91):
            mesh.box(min(x,edge),max(x,edge),yy-.11,yy+.11,z+.27,z+1.46,'casework')
        mesh.tube([(edge,WIDTH-.98,z+1.03),(edge+(.032 if x<center else -.032),WIDTH-.98,z+1.03)],.024,'metal',10)


def west_sash(mesh, hole):
    a,b,sill,head,shape=hole
    width=b-a
    rise=.46*width if shape=='arch' else 0.
    spring=head-rise
    upper=spring if shape=='arch' else sill+(head-sill)*.775
    middle=(a+b)/2
    d0,d1=.132,.208
    f=.055
    for s in (a,b-f):
        face_rect(mesh,'W',s,s+f,d0,d1,sill,spring,'window_frame')
    for z in (sill,upper-.028):
        face_rect(mesh,'W',a+f,b-f,d0,d1,z,z+f,'window_frame')
    face_rect(mesh,'W',middle-.026,middle+.026,d0,d1,sill+f,upper-.028,'window_frame')
    for left,right in ((a+f,middle-.026),(middle+.026,b-f)):
        face_rect(mesh,'W',left,right,.153,.175,sill+f,upper-.028,'glass')
        for x in (left+.012,right-.016):
            face_rect(mesh,'W',x,x+.012,.105,.135,sill+.073,upper-.047,'window_frame')
    if shape=='arch':
        outer=arc(a,b,spring,rise,20)
        inner=arc(a+f,b-f,spring,rise-f,20)
        for p,q,r,s in zip(outer,outer[1:],inner[1:],inner):
            profile(mesh,'W',[p,q,r,s],d0,d1,'window_frame')
        profile(mesh,'W',inner,.158,.175,'glass')
        for theta in (.275*pi,.5*pi,.725*pi):
            endpoint=(middle-(width/2-f)*cos(theta),spring+(rise-f)*sin(theta))
            mesh.tube([face_map('W',middle,.147,spring+.005),face_map('W',endpoint[0],.147,endpoint[1])],.015,'window_frame',8)
        arch_voussoirs(mesh,'W',middle,width,spring,rise,.016,.074,'brick',15,d0=-.052)
    else:
        face_rect(mesh,'W',a+f,b-f,d0,d1,head-f,head,'window_frame')
        face_rect(mesh,'W',a+f,b-f,.153,.174,upper+.026,head-f,'glass')
        for u in (.31,.5,.69):
            s=a+width*u
            face_rect(mesh,'W',s-.014,s+.014,d0,d1,upper+.026,head-f,'window_frame')
        face_rect(mesh,'W',a-.029,b+.029,-.041,.035,head,head+.074,'brick')
    face_rect(mesh,'W',a-.063,b+.063,-.112,.205,sill-.065,sill,'stone')


def west_base_and_details(building):
    floor=FLOORS['L1']
    slab=Mesh()
    holes=[opening(s,w,z,h) for s,w,z,h in WEST_B1_OPENINGS]
    solid_wall(slab,'W',(T,WIDTH-T),BASEMENT_Z-.18,floor,holes,'granite_plinth',outer=-.114)
    face_rect(slab,'W',.00,WIDTH,-.162,-.106,floor-.062,floor+.008,'stone')
    face_rect(slab,'W',.00,WIDTH,-.169,-.108,floor-.11,floor-.071,'granite_plinth')
    face_rect(slab,'W',.00,WIDTH,-.133,-.107,19.32,19.344,'granite_plinth')
    # A south corner return seats the west facing directly on the older foundation.
    slab.box(-.114,T,0.,T,BASEMENT_Z-.18,floor-.015,'granite_plinth')
    building.add('080-Plinth-W','West / deep granite base and masonry openings',slab,'foundation','Foundation',
                 BASEMENT_EVIDENCE,'photo_estimated','obstacle')

    for index,(s,w,z,h) in enumerate(WEST_B1_OPENINGS,1):
        frame=Mesh()
        a,b=s-w/2,s+w/2
        for u in (a,b-.042):
            face_rect(frame,'W',u,u+.042,.136,.226,z,h,'window_frame')
        for ii in range(7):
            zz=z+(h-z)*ii/6
            face_rect(frame,'W',a+.039,b-.039,.143,.221,max(z,zz-.017),min(h,zz+.017),'window_frame')
        face_rect(frame,'W',a+.042,b-.042,.188,.205,z+.016,h-.016,'glass')
        face_rect(frame,'W',a-.032,b+.032,-.139,.228,z-.055,z,'granite_plinth')
        building.add(f'080-Opening-W-B1-{index:02d}','West / recessed basement sash',frame,'window','B1',
                     BASEMENT_EVIDENCE,'photo_estimated','obstacle')

    pier=Mesh()
    face_rect(pier,'W',.018,1.19,-.166,.015,floor,EAVE-.055,'cream_facing')
    face_rect(pier,'S',.000,.25,-.074,.011,floor,EAVE-.056,'cream_facing')
    for k in range(30):
        lower=floor+.053+k*.305
        face_rect(pier,'W',.022,1.181,-.171,-.164,lower,lower+.010,'mortar')
        for xx in (.42,.94) if k%2 else (.60,):
            face_rect(pier,'W',xx-.004,xx+.004,-.17,-.164,lower+.010,lower+.305,'mortar')
    face_rect(pier,'W',.002,1.23,-.180,.020,floor-.11,floor+.013,'granite_plinth')
    building.add('080-W-corner-facing','West / southwest ashlar strip and return',pier,'trim','Exterior trim',
                 WEST_EVIDENCE,'photo_estimated')

    relief=Mesh()
    # The host wall is solid between the true heads. Radial veneer is independent of the sashes.
    center=3.755
    def band(span,spring,rise,ring,offset,depth,n):
        arch_voussoirs(relief,'W',center,span,spring,rise,depth,ring,'brick',n,d0=offset)
    band(2.54,floor+2.06,.94,.155,-.065,.012,21)
    band(2.864,floor+2.06,1.108,.077,-.047,.006,27)
    circle_z=floor+2.671
    points=[]
    for j in range(36):
        angle=j*2*pi/36
        points.append((center+.23*cos(angle),circle_z+.23*sin(angle)))
    profile(relief,'W',points,-.040,.010,'terracotta_relief')
    for j in range(23):
        a,b=(2*pi*(j+k)/23 for k in (.025,.975))
        def p(theta,rad):
            return center+rad*cos(theta),circle_z+rad*sin(theta)
        profile(relief,'W',[p(a,.224),p(b,.224),p(b,.318),p(a,.318)],-.068,.010,'brick')
    for mid in (3.20,4.31):
        face_rect(relief,'W',mid-.465,mid+.465,-.049,.011,floor+.128,floor+.731,'terracotta_relief')
        face_rect(relief,'W',mid-.344,mid+.344,-.082,-.045,floor+.211,floor+.662,'terracotta_relief')
        face_rect(relief,'W',mid-.26,mid+.26,-.106,-.076,floor+.276,floor+.598,'terracotta_relief')
        for s in (mid-.343,mid+.291):
            face_rect(relief,'W',s,s+.053,-.096,-.079,floor+.251,floor+.621,'terracotta_relief')
    building.add('080-W-south-relief','West / connected paired arches, medallion and recessed aprons',relief,'trim',
                 'Exterior trim',WEST_EVIDENCE,'photo_estimated')


def envelope(building):
    z1,z2,z3=FLOORS.values()
    wall_ranges=((z1,z2),(z2,z3),(z3,EAVE))
    faces = {
        'N': [[opening(CENTER,2.20,z1,z1+3.03,'arch'), *[opening(x,1.04,z1+.81,z1+2.58,'arch') for x in (2.55,3.79,7.7,15.25,19.12,20.36)]],
              [opening(x,.90,z2+.70,z2+2.54) for x in (1.86,3.15,4.44,7.75,11.47,15.25,18.51,19.80,21.09)],
              [opening(x,.89,z3+.73,z3+2.31) for x in (2.48,3.83,7.8,11.47,15.13,19.12,20.48)]],
        'S': [[opening(x,1.38,z1+.86,z1+2.41) for x in (2.69,6.85,11.77,16.91,20.61)],
              [opening(x,1.48,z2+.73,z2+2.48) for x in (2.69,6.85,11.77,16.91,20.61)],
              [opening(x,1.48,z3+.72,z3+2.27) for x in (2.69,6.85,11.77,16.91,20.61)]],
        'E': [[opening(x,1.09,z1+.81,z1+2.58,'arch') for x in (2.12,3.48,6.74,8.10)],
              [opening(x,.96,z2+.73,z2+2.48) for x in (1.73,3.12,4.51,6.02,7.44,8.86)],
              [opening(x,1.05,z3+.72,z3+2.27) for x in (2.12,3.48,6.74,8.10)]],
        'W': [[opening(x,w,z1+.79,z1+2.57,'arch') for x,w in ((3.20,.95),(4.31,.98),(6.75,1.08),(8.02,1.08))],
              [opening(x,w,z2+.73,z2+2.48) for x,w in ((3.14,1.03),(4.36,1.06),(5.87,.96),(7.28,.96),(8.69,.96))],
              [opening(x,w,z3+.72,z3+2.29) for x,w in ((3.15,1.02),(4.30,1.02),(6.75,1.01),(8.02,1.01))]],
    }
    corners = {'N': (0,LENGTH), 'S': (0,LENGTH), 'E': (T,WIDTH-T), 'W': (T,WIDTH-T)}
    for side, rows in faces.items():
        evidence = ('080-N26','080-HIST') if side=='N' else (WEST_EVIDENCE if side=='W' else ('080-DESIGN',))
        state = 'photo_estimated' if side in 'NW' else 'inferred'
        if side!='W':
            foundation=Mesh()
            face_rect(foundation,side,*corners[side],0,T,GRADE-.24,z1,'stone')
            face_rect(foundation,side,*corners[side],-.034,0,z1-.16,z1-.021,'stone')
            building.add(f'080-Plinth-{side}',f'{side} / stone foundation',foundation,'foundation','Foundation',('080-GROUND','080-N26'),state,'obstacle')
        for row, (lower,upper), level in zip(rows,wall_ranges,FLOORS):
            wall_mesh=Mesh()
            solid_wall(wall_mesh,side,corners[side],lower,upper,row)
            building.add(f'080-Wall-{side}-{level}',f'{side} / {level} / bonded brickwork',wall_mesh,'wall',level,evidence,state,'obstacle')
            first_index=2 if side=='W' and level=='L2' else 1
            for index, hole in enumerate(sorted(row),first_index):
                mesh=Mesh()
                confirmed=side=='W' and index in ((2,3) if level=='L2' else (1,2))
                door = side=='N' and level=='L1' and hole[4]=='arch' and hole[2]==z1
                if door:
                    front_door(mesh,hole)
                elif confirmed:
                    west_sash(mesh,hole)
                else:
                    place_window(mesh,side,hole)
                window_source=evidence if side!='W' or confirmed else ('080-HIST','080-DESIGN')
                suffix = 'MainDoor' if door else f'{side}-{level}-{index:02d}'
                building.add(f'080-Opening-{suffix}',f'{side} / {level} / {"entrance" if door else "rebated window"} {index}',mesh,
                             'door' if door else 'window',level,window_source,state,'both' if door else 'obstacle')

        trim=Mesh()
        for z in (z2-.15,z2+.02,z3-.14,z3+.02,EAVE-.28):
            corner_a,corner_b=corners[side]
            face_rect(trim,side,5.72 if side=='W' and z<EAVE-.30 else corner_a,corner_b,-.072,0,z,z+.077,'brick')
        if side=='W':
            for z in (z2-.13,z3-.14):
                face_rect(trim,side,1.19,5.72,-.035,.008,z,z+.205,'brick')
                for s in np.arange(1.20,5.64,.089):
                    face_rect(trim,side,s,s+.08,-.057,-.032,z+.024,z+.184,'brick')
        twin_axes={'N': (3.17,19.74), 'W':(7.385,), 'E':(2.8,7.42), 'S':()}[side]
        for axis in twin_axes:
            arch_voussoirs(trim,side,axis,2.48,z1+1.97,.88,.012,.11,'brick',17,d0=-.049)
            face_rect(trim,side,axis-1.4,axis+1.4,-.035,.013,z1+.24,z1+.32,'brick')
        building.add(f'080-Masonry-{side}',f'{side} / stringcourses and relieving arches',trim,'trim','Exterior trim',evidence,state)
    west_base_and_details(building)

    primary=Mesh()
    for x in (.64,5.79,17.14,LENGTH-.68):
        face_rect(primary,'N',x-.38,x+.38,-.147,.025,z1-.36,EAVE-.03,'cream_facing')
        n=int((EAVE-z1+.31)/.305)
        for j in range(n):
            base=z1-.30+j*.305
            face_rect(primary,'N',x-.374,x+.374,-.156,-.145,base,base+.009,'mortar')
            s=x+(-.17 if j%2 else .17)
            face_rect(primary,'N',s-.004,s+.004,-.154,-.145,base+.009,base+.305,'mortar')
        face_rect(primary,'N',x-.46,x+.46,-.195,.032,z1-.41,z1+.20,'stone')
        face_rect(primary,'N',x-.435,x+.435,-.162,.011,EAVE-.30,EAVE-.045,'stone')
    for x in (CENTER-1.64,CENTER+1.64):
        frame=arc(x-.35,x+.35,z1+2.47,.22,12)
        profile(primary,'N',[(x-.35,z1+.54),(x+.35,z1+.54),*frame[::-1]],-.022,.006,'dark_recess')
        face_rect(primary,'N',x-.32,x+.32,-.063,.007,z1+.70,z1+1.48,'stone')
        arch_voussoirs(primary,'N',x,.70,z1+2.47,.22,.008,.076,'brick',11,d0=-.069)
    building.add('080-N-Piers', 'North / four ashlar piers and stone entrance plaques', primary,'trim','Exterior trim',('080-N26','080-ARCHIVE'),'photo_estimated')

    service=Mesh()
    for x in (1.1,6.23,16.68,LENGTH-1.1):
        service.tube([(x,WIDTH+.19,EAVE-.12),(x,WIDTH+.19,z1+.42),(x,WIDTH+.21,z1+.26),(x,WIDTH+.34,z1+.18)],.038,'metal',10)
        for z in (z1+.85,z2,z3,EAVE-.48):
            service.tube([(x,WIDTH+.17,z),(x,WIDTH+.02,z)],.036,'metal',10)
    for x,z in [(2.37,z1-.11),(4.03,z1-.11),(20.66,z1-.11),(19.37,z3+.37),(21.07,z3+.37)]:
        face_rect(service,'N',x-.38,x+.38,-.43,-.107,z,z+.44,'equipment')
        for j in range(6):
            face_rect(service,'N',x-.27,x+.27,-.444,-.428,z+.071+j*.051,z+.089+j*.051,'metal')
        for s in (x-.27,x+.27):
            face_rect(service,'N',s-.035,s+.035,-.44,.008,z-.05,z,'metal')
    building.add('080-Front-Fittings','North / rainwater goods and fan units',service,'equipment','Exterior trim',('080-N26','080-DESIGN'),'photo_estimated')


def hipped_roof(building, code, x0,x1,y0,y1, edge, apex, hip, group, source):
    skin=Mesh()
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    ridge=[(x0+hip,(y0+y1)/2),(x1-hip,(y0+y1)/2),(x1-hip,(y0+y1)/2),(x0+hip,(y0+y1)/2)]
    def surface(side,u,t):
        i,j=side,(side+1)%4
        p,q,r,s=corners[i],corners[j],ridge[i],ridge[j]
        x=(p[0]*(1-u)+q[0]*u)*(1-t)+(r[0]*(1-u)+s[0]*u)*t
        y=(p[1]*(1-u)+q[1]*u)*(1-t)+(r[1]*(1-u)+s[1]*u)*t
        z=edge+(apex-edge)*(.70*t+.30*t*t)+.128*abs(2*u-1)**5*(1-t)**3
        return x,y,z
    def cross_at(side,axis,u,t):
        return surface(side,u,t)[axis]

    def surface_at_xy(x,y):
        distances=[(y-y0)/((y1-y0)/2),(x1-x)/hip,(y1-y)/((y1-y0)/2),(x-x0)/hip]
        side=min(range(4),key=distances.__getitem__)
        axis=side%2
        station=(x,y)[axis]
        t=max(0.,min(.9999,distances[side]))
        left,right=(cross_at(side,axis,u,t) for u in (0.,1.))
        return surface(side,(station-left)/(right-left),t)[2]
    top=[]
    faces=[]
    steps=10
    for i in range(steps):
        for side in range(4):
            for j in range(10):
                top.append(surface(side,j*.10,i/steps))
    for i in range(steps-1):
        for j in range(40):
            k=(j+1)%40
            faces.append((i*40+j,i*40+k,(i+1)*40+k,(i+1)*40+j))
    ridge_start=len(top)
    top.extend(surface(0,j*.1,1) for j in range(11))
    for j in range(40):
        upper = j if j<10 else 10 if j<20 else 30-j if j<30 else 0
        nxt = (j+1)%40
        nxt_upper = nxt if nxt<10 else 10 if nxt<20 else 30-nxt if nxt<30 else 0
        row=[(steps-1)*40+j,(steps-1)*40+nxt,ridge_start+nxt_upper]
        if upper!=nxt_upper:
            row.append(ridge_start+upper)
        faces.append(tuple(row))
    count=len(top)
    skin.add([*top,*[(x,y,z-.14) for x,y,z in top]],
             [*faces,*[tuple(index+count for index in reversed(face)) for face in faces],
              *((j,(j+1)%40,(j+1)%40+count,j+count) for j in range(40))],'roof')
    building.add(f'080-Roof-{code}-skin',f'{code} / closed hipped roof deck',skin,'roof',group,source,'photo_estimated')

    tiles=Mesh()
    for side in range(4):
        axis=side%2
        start,stop=(cross_at(side,axis,u,0.) for u in (0.,1.))
        half_eave=abs(stop-start)/2
        half_ridge=abs(cross_at(side,axis,1.,1.)-cross_at(side,axis,0.,1.))/2
        n=max(12,round(2*half_eave/.224))
        for j in range(n):
            station=start+(stop-start)*(j+.5)/n
            upper=min(.986,(half_eave-abs(station-(start+stop)/2)-.081)/(half_eave-half_ridge))
            stations=[]
            for i in range(9):
                t=upper*i/8
                left,right=(cross_at(side,axis,u,t) for u in (0.,1.))
                x,y,z=surface(side,(station-left)/(right-left),t)
                stations.append((x,y,z+.023))
            tiles.tube(stations,.050 if code=='main' else .043,'roof_trim',6)
    ridge_cap=Mesh()
    ridge_cap.tube([(x0+hip,(y0+y1)/2,apex+.021),(x1-hip,(y0+y1)/2,apex+.021)],.103,'roof_trim',12)
    for side in range(4):
        ridge_cap.tube([(x,y,z+.023) for x,y,z in (surface(side,0,i/8) for i in range(9))],.093,'roof_trim',10)
    for x in (x0+hip,x1-hip):
        ridge_cap.tube([(x,(y0+y1)/2,apex+.025),(x,(y0+y1)/2,apex+.184)],.072,'roof_trim',12)
    building.add(f'080-Roof-{code}-tiles',f'{code} / separate convex tile courses',tiles,'roof',group,source,'photo_estimated')
    building.add(f'080-Roof-{code}-ridges',f'{code} / four hips and ridge caps',ridge_cap,'roof',group,source,'photo_estimated')

    bearing=Mesh()
    if code=='main':
        seat=[(.019,.019),(LENGTH-.019,.019),(LENGTH-.019,WIDTH-.019),(.019,WIDTH-.019)]
        footing=edge-.028
    else:
        seat=[(x0+.24,y0+.09),(x1-.24,y0+.09),(x1-.24,y1-.26),(x0+.24,y1-.26)]
        footing=FLOORS['L1']+3.23
    for (ax,ay),(bx,by) in zip(seat,seat[1:]+seat[:1]):
        length=sqrt((bx-ax)**2+(by-ay)**2)
        n=max(2,round(length/.48))
        ix,iy=(-(by-ay)/length*.18,(bx-ax)/length*.18)
        for a,b in zip(np.linspace((ax,ay),(bx,by),n)[:-1],np.linspace((ax,ay),(bx,by),n)[1:]):
            shape=[tuple(a),tuple(b),(b[0]+ix,b[1]+iy),(a[0]+ix,a[1]+iy)]
            hi=[(x,y,max(footing+.014,surface_at_xy(x,y)-.128)) for x,y in shape]
            bearing.prism([(x,y,footing) for x,y in shape],hi,'roof_trim')
    building.add(f'080-Roof-{code}-bearing',f'{code} / closed roof bearing and fascia',bearing,'eave',group,
                 (*source,'080-DESIGN') if '080-DESIGN' not in source else source,'inferred')


def build_roof(building):
    source=('080-N26','080-HIST','080-DESIGN')
    eave=Mesh()
    for side, span in {'N':LENGTH,'S':LENGTH,'E':WIDTH,'W':WIDTH}.items():
        face_rect(eave,side,-.24,span+.24,-.60,.18,EAVE-.204,EAVE-.124,'plaster')
        for i in range(round(span/.55)):
            x=.31+i*.55
            if side=='W' and x<5.72:
                continue
            face_rect(eave,side,x-.033,x+.033,-.63,.06,EAVE-.245,EAVE-.137,'roof_trim')
        face_rect(eave,side,-.60,span+.60,-.69,-.59,EAVE-.194,EAVE-.055,'roof_trim')
    building.add('080-Eaves','Main roof / closed soffit and rafter ends',eave,'eave','Roof',source,'photo_estimated')
    hipped_roof(building,'main',-.76,LENGTH+.76,-.76,WIDTH+.76,EAVE,32.55,4.06,'Roof',source)

    rafters=Mesh()
    for s in np.arange(.17,5.65,.352):
        rafters.prism([(-.68,s-.028,EAVE-.219),(.07,s-.028,EAVE-.274),(.07,s-.028,EAVE-.162),(-.68,s-.028,EAVE-.151)],
                      [(-.68,s+.028,EAVE-.219),(.07,s+.028,EAVE-.274),(.07,s+.028,EAVE-.162),(-.68,s+.028,EAVE-.151)],'roof_trim')
    building.add('080-W-eave-rafter-run','West / closely spaced exposed rafters',rafters,'eave','Roof',WEST_EVIDENCE,'photo_estimated')


def step_solid(mesh, x0,x1, points, material):
    mesh.prism([(x0,y,z) for y,z in points],[(x1,y,z) for y,z in points],material)


def site_and_entry(building):
    g=building.ground.height
    z=FLOORS['L1']
    step0=APPROACH_Y+TREAD_COUNT*.291
    start_z=g(CENTER,step0+.04)+.006
    dz=(z-start_z)/TREAD_COUNT
    slab=Mesh()
    slab.box(CENTER-2.19,CENTER+2.19,WIDTH-.02,APPROACH_Y,z-.24,z,'stone')
    foundation=Mesh()
    foundation.box(CENTER-2.19,CENTER+2.19,WIDTH,APPROACH_Y,z-.97,z-.24,'stone')
    building.add('080-Entry-Podium','North entry / solid podium', foundation,'foundation','Entrance',('080-N26','080-GROUND'),'photo_estimated','obstacle')
    profile_stair=[(step0,start_z-.145),(step0,start_z+dz)]
    step_points=[]
    for i in range(TREAD_COUNT):
        outer=step0-i*.291
        inner=outer-.291
        high=start_z+(i+1)*dz
        if i:
            profile_stair.append((outer,high))
        profile_stair.append((inner,high))
        step_points.append((CENTER,(outer+inner)/2,high))
    profile_stair.append((APPROACH_Y,start_z-.145))
    step_solid(slab,CENTER-1.96,CENTER+1.96,profile_stair,'stone')
    for i,(_,yy,high) in enumerate(step_points):
        face_y=step0-i*.291
        slab.box(CENTER-1.96,CENTER+1.96,face_y-.050,face_y+.008,high-.032,high-.007,'stone')
    building.add('080-Entry-Foot','North entry / seven stone treads and porch floor',slab,'stair','Entrance',('080-N26','080-GROUND'),'photo_estimated','support')

    porch=Mesh()
    for side in (-1,1):
        center=CENTER+side*1.89
        cy=WIDTH+2.39
        porch.box(center-.315,center+.315,cy-.321,cy+.31,z,z+.19,'stone')
        porch.box(center-.239,center+.239,cy-.238,cy+.238,z+.19,z+3.00,'brick')
        porch.box(center-.287,center+.287,cy-.285,cy+.286,z+2.96,z+3.21,'stone')
        for k in range(34):
            zz=z+.20+k*.080
            for xx in (-1,1):
                pvc=center+xx*.240
                porch.box(pvc-.001,pvc+.001,cy-.237,cy+.237,zz,zz+.005,'mortar')
            porch.box(center-.24,center+.24,cy+.236,cy+.242,zz,zz+.005,'mortar')
        porch.box(center-.205,center+.205,cy+.24,cy+.266,z+.93,z+2.19,'stone')
        xx=CENTER+side*2.065
        step_solid(porch,xx-.13,xx+.13,[(step0+.04,start_z-.10),(step0+.04,start_z+.34),(APPROACH_Y,z+.33),(APPROACH_Y,z-.54)],'stone')
        porch.box(xx-.148,xx+.148,WIDTH+.12,APPROACH_Y,z+.32,z+.41,'stone')
        porch.box(xx-.116,xx+.116,WIDTH+.12,APPROACH_Y,z,z+.32,'brick')
    porch.box(CENTER-2.255,CENTER+2.255,WIDTH-.08,WIDTH+2.76,z+3.01,z+3.235,'plaster')
    building.add('080-Portico','North entry / masonry piers, cheeks and portico soffit',porch,'porch','Entrance',('080-N26',),'photo_estimated','obstacle')
    hipped_roof(building,'porch',CENTER-2.55,CENTER+2.55,WIDTH-.12,WIDTH+2.94,z+3.25,z+3.91,1.18,'Entrance',('080-N26',))

    # Independent verification strip samples the R19.3 surface along the exterior wall, without a site plate under the building.
    strip=Mesh()
    for side,span in [('N',LENGTH),('S',LENGTH),('E',WIDTH),('W',WIDTH)]:
        candidates=np.linspace(.1,span-.1,round(span/.65)+1)
        if side=='W':
            candidates=np.sort(np.append(candidates,7.70))
        for a,b in zip(candidates,candidates[1:]):
            center=(a+b)/2
            if side=='N' and abs(center-CENTER)<2.54:
                continue
            if side=='W' and center<7.70:
                continue
            points=[]
            for s,d in ((a,-.027),(b,-.027),(b,-.365),(a,-.365)):
                x,y,_=face_map(side,s,d,0)
                points.append((x,y,g(x,y)+.002))
            strip.add(points,[(0,1,2),(0,2,3)],'site_soil')
        for fraction in (.18,.32,.68,.82):
            x,y,_=face_map(side,span*fraction,-.19,0)
            height=west_grade(x,y,g(x,y)) if side=='W' and y<7.7 else g(x,y)
            building.contacts.append({'id':f'{side}-{fraction:.2f}', 'xyz':world((x,y,height+.002))})
    building.add('080-R19-Wall-foot','R19.3 / perimeter contact sample',strip,'site','Site verification',('080-GROUND',),'measured','support')

    west_ground=Mesh()
    west_x=np.unique(np.array([*np.linspace(-3.85,-.114,21),-.60,-.19]))
    west_y=np.unique(np.array([*np.linspace(-1.10,7.70,43),1.45,3.61,4.38,5.45]))
    vertices=[(x,y,west_grade(x,y,g(x,y))+.002) for y in west_y for x in west_x]
    quad=[]
    for j in range(len(west_y)-1):
        for i in range(len(west_x)-1):
            index=j*len(west_x)+i
            quad.extend([(index,index+1,index+1+len(west_x)),(index,index+1+len(west_x),index+len(west_x))])
    west_ground.add(vertices,quad,'site_soil')
    building.add('080-R196-W-grade','R19.6 / independently verifiable west exposure',west_ground,'site','Site verification',
                 ('080-W26','080-GROUND','080-DESIGN'),'inferred','support')

    approach=Mesh()
    track=[]
    for i,yy in enumerate(np.linspace(step0+.035,WIDTH+10.5,18)):
        track.append((CENTER,float(yy),g(CENTER,yy)+.006))
        for x in (CENTER-1.30,CENTER,CENTER+1.30):
            approach.vertices.append((x,yy,g(x,yy)+.006))
        if i:
            a=(i-1)*3
            approach.faces.extend([(a,a+1,a+4),(a,a+4,a+3),(a+1,a+2,a+5),(a+1,a+5,a+4)])
            approach.materials.extend(['site_path']*4)
    building.add('080-R19-Approach','North entry / aligned approach strip',approach,'site','Site verification',('080-N26','080-GROUND'),'inferred','support')
    building.contacts.append({'id':'primary-entry-foot','xyz':world(track[0])})
    building.contacts.append({'id':'primary-entry-landing','xyz':world((CENTER,APPROACH_Y-.26,z))})
    return [*reversed(track),*step_points,(CENTER,APPROACH_Y-.35,z),(CENTER,WIDTH+.32,z),
            (CENTER,WIDTH-.11,z),(CENTER,WIDTH-.67,z),(CENTER,HALL_Y,z)]


def circulation_slabs(building):
    for level,z in FLOORS.items():
        floor=Mesh()
        x0,x1,y0,y1=WELL
        dz=.27 if level=='L1' else .24
        floor.box(T,x0,T,WIDTH-T,z-dz,z,'floor')
        floor.box(x1,LENGTH-T,T,WIDTH-T,z-dz,z,'floor')
        floor.box(x0,x1,T,y0,z-dz,z,'floor')
        floor.box(x0,x1,y1,WIDTH-T,z-dz,z,'floor')
        building.add(f'080-Floor-{level}',f'{level} / finished slab and stair trimmer',floor,'floor',level,walk='both')
    ceiling=Mesh()
    ceiling.box(T,LENGTH-T,T,WIDTH-T,EAVE-.19,EAVE-.04,'plaster')
    building.add('080-Ceiling-Top','Third-floor ceiling',ceiling,'ceiling','Roof',walk='obstacle')


def stair_flights(building):
    routes={}
    levels=list(LEVELS.items())
    for (lev,z),(upper,high) in zip(levels,levels[1:]):
        mesh=Mesh()
        rail=Mesh()
        n=10
        going=.282
        start=14.30
        far=start-n*going
        half=z+(high-z)/2
        rise=(high-z)/(2*n)
        low_y0,low_y1=.56,1.94
        hi_y0,hi_y1=2.13,3.51
        low_center=(low_y0+low_y1)/2
        hi_center=(hi_y0+hi_y1)/2
        first=[(start,z-.13),(start,z+rise)]
        second=[(far,half-.13),(far,half+rise)]
        low,up=[],[]
        for i in range(n):
            outer=start-i*going
            inner=outer-going
            zz=z+(i+1)*rise
            if i:
                first.append((outer,zz))
            first.append((inner,zz))
            low.append(((outer+inner)/2,low_center,zz))
            outer=far+i*going
            inner=outer+going
            zz=half+(i+1)*rise
            if i:
                second.append((outer,zz))
            second.append((inner,zz))
            up.append(((outer+inner)/2,hi_center,zz))
        first.append((far,half-.17))
        second.append((start,high-.17))
        for cross,y0,y1 in ((first,low_y0,low_y1),(second,hi_y0,hi_y1)):
            mesh.prism([(x,y0,zz) for x,zz in cross],[(x,y1,zz) for x,zz in cross],'stone')
        mesh.box(10.41,far,low_y0,hi_y1,half-.185,half,'stone')
        for points,y in ((low,1.883),(up,2.19)):
            rail.tube([(x,y,zz+.88) for x,_,zz in reversed(points)],.040,'metal',12)
            for i,(x,_,zz) in enumerate(points):
                rail.tube([(x,y,zz-.020),(x,y,zz+.891)],.019 if i%3 else .025,'metal',10)
        sources=BASEMENT_EVIDENCE if lev=='B1' else ('080-DESIGN',)
        building.add(f'080-Stair-{lev}-{upper}',f'{lev}–{upper} / shaped flights and half landing',mesh,'stair',lev,sources,walk='both')
        building.add(f'080-Handrail-{lev}-{upper}',f'{lev}–{upper} / inner rails and anchored balusters',rail,'railing',lev,sources,walk='obstacle')
        routes[upper]=[(STAIR_X,HALL_Y,z),(STAIR_X,3.72,z),(STAIR_X,low_center,z),(14.50,low_center,z),*low,
                       (11.17,low_center,half),(11.02,hi_center,half),*up,(14.51,hi_center,high),
                       (STAIR_X,hi_center,high),(STAIR_X,3.72,high),(STAIR_X,HALL_Y,high)]
    guard=Mesh()
    z=levels[-1][1]
    guard.tube([(14.34,.58,z+.96),(14.34,1.99,z+.96)],.038,'metal',12)
    for y in (.59,.88,1.17,1.46,1.76,1.98):
        guard.tube([(14.34,y,z-.018),(14.34,y,z+.973)],.021,'metal',10)
    building.add('080-Stair-TopGuard','L3 / guard at stair void return',guard,'railing','L3',walk='obstacle')
    return_rail=Mesh()
    z=FLOORS['L1']
    return_rail.tube([(10.42,3.55,z+.93),(14.21,3.55,z+.93)],.037,'metal',12)
    for x in np.linspace(10.42,14.21,8):
        return_rail.tube([(x,3.55,z-.017),(x,3.55,z+.948)],.021,'metal',10)
    building.add('080-B1-Upper-Guard','L1 / north edge guard over the added stair void',return_rail,'railing','L1',
                 BASEMENT_EVIDENCE,walk='obstacle')
    return routes


ROOMS = {
    'L1': {
        'N': [(0,5.80,'Consult','诊室','exam'),(5.80,8.64,'Reception','登记收费','desk'),(8.64,14.31,'Lobby','门厅与候诊','lobby'),
              (14.31,18.70,'Triage','预检和注射','exam'),(18.70,LENGTH,'Observe','留观室','ward')],
        'S': [(0,4.70,'Pharmacy','药剂储存及配发','pharmacy'),(4.70,9.43,'Treatment','换药和处置','exam'),
              (9.43,15.68,'Stair','折返楼梯间','stair'),(15.68,19.32,'Supplies','洁物备品','stock'),(19.32,LENGTH,'WC','卫生间','wc')],
    },
    'L2': {
        'N': [(0,7.68,'WardA','普通观察病房','ward'),(7.68,14.09,'WardB','小观察病房','ward'),
              (14.09,18.48,'Nurses','护理工作间','desk'),(18.48,LENGTH,'Duty','值班休息室','duty')],
        'S': [(0,6.02,'Examination','护理处置室','exam'),(6.02,9.43,'Linen','布草备品','stock'),
              (9.43,15.68,'Stair','折返楼梯间','stair'),(15.68,19.02,'Clean','清洁准备','stock'),(19.02,LENGTH,'WC','卫生间','wc')],
    },
    'L3': {
        'N': [(0,7.04,'Teaching','健康培训','class'),(7.04,14.99,'Meeting','联合会商室','meeting'),(14.99,LENGTH,'Assess','健康评估室','exam')],
        'S': [(0,5.24,'Records','资料室','pharmacy'),(5.24,9.43,'Support','培训器材室','stock'),
              (9.43,15.68,'Stair','折返楼梯间','stair'),(15.68,19.46,'Staff','值班办公室','desk'),(19.46,LENGTH,'WC','卫生间','wc')],
    },
}


def table(mesh,cx,cy,z,w,d,h=.75,finish='casework'):
    mesh.box(cx-w/2,cx+w/2,cy-d/2,cy+d/2,z+h-.055,z+h,finish)
    for x in (cx-w/2+.067,cx+w/2-.067):
        for y in (cy-d/2+.063,cy+d/2-.063):
            mesh.box(x-.028,x+.028,y-.027,y+.027,z,z+h-.045,'metal')


def chair(mesh,x,y,z,direction):
    mesh.box(x-.23,x+.23,y-.19,y+.19,z+.42,z+.48,'fabric')
    by=y+.16*direction
    mesh.box(x-.23,x+.23,by-.025,by+.025,z+.46,z+.83,'fabric')
    for sx in (x-.185,x+.185):
        for sy in (y-.14,y+.14):
            mesh.tube([(sx,sy,z),(sx,sy,z+.459)],.023,'metal',8)


def cupboard(mesh,cx,cy,z,w,d,height=1.82,stock=False):
    x0,x1=cx-w*.5,cx+w*.5
    y0,y1=cy-d*.5,cy+d*.5
    mesh.box(x0,x1,y0,y1,z+.045,z+.12,'casework')
    for x in (x0,x1-.038):
        mesh.box(x,x+.038,y0,y1,z+.12,z+height,'casework')
    mesh.box(x0+.038,x1-.038,y1-.037,y1,z+.12,z+height,'casework')
    for k in range(5):
        zz=z+.14+(height-.15)*k/4
        mesh.box(x0+.038,x1-.038,y0,y1-.037,zz-.032,zz,'casework')
        if stock and k<4:
            for j in range(3):
                xx=x0+.092+(w-.16)*j/3
                mesh.box(xx,xx+(w-.16)*.258,y0+.061,y1-.08,zz,zz+.15+.03*(j%2),'equipment')


def bed(mesh,cx,cy,z,length=2.10):
    w=.92
    for x in (cx-.35,cx+.35):
        for y in (cy-length*.5+.12,cy+length*.5-.12):
            mesh.tube([(x,y,z),(x,y,z+.45)],.038,'metal',10)
    mesh.box(cx-w/2,cx+w/2,cy-length/2,cy+length/2,z+.43,z+.50,'equipment')
    mesh.box(cx-w/2+.021,cx+w/2-.021,cy-length/2+.028,cy+length/2-.028,z+.50,z+.665,'fabric')
    mesh.box(cx-.36,cx+.36,cy+length/2-.49,cy+length/2-.095,z+.664,z+.74,'fabric')
    for y,h in ((cy-length*.5,.76),(cy+length*.5,1.02)):
        mesh.box(cx-w*.51,cx+w*.51,y-.035,y+.035,z+.43,z+h,'equipment')
    for x in (cx-.435,cx+.435):
        mesh.tube([(x,cy-.63,z+.52),(x,cy-.53,z+.84),(x,cy+.47,z+.84),(x,cy+.53,z+.51)],.024,'metal',10)


def basin(mesh,x,y,z):
    for x0,x1,y0,y1 in ((x-.27,x+.27,y-.19,y-.14),(x-.27,x+.27,y+.14,y+.19),
                         (x-.27,x-.21,y-.14,y+.14),(x+.21,x+.27,y-.14,y+.14)):
        mesh.box(x0,x1,y0,y1,z+.80,z+.912,'equipment')
    mesh.box(x-.24,x+.24,y-.15,y+.15,z+.785,z+.81,'equipment')
    mesh.box(x-.055,x+.055,y-.014,y+.095,z,z+.794,'equipment')
    mesh.tube([(x,y+.153,z+.91),(x,y+.153,z+.99),(x,y+.121,z+1.033),(x,y+.040,z+1.033),(x,y+.018,z+1.00)],.018,'metal',10)


def room_furniture(building,room,lo,hi,direction,z,kind):
    near = 8.5 if direction=='N' else 1.40
    center=(lo+hi)/2
    sign=1 if direction=='N' else -1
    far=WIDTH-.57 if direction=='N' else .57
    mesh=Mesh()
    def place_table_and_chairs(x,y,w,d,h=.75):
        table(mesh,x,y,z,w,d,h)
        chair(mesh,x,y-sign*(d/2+.285),z,-sign)
    if kind=='exam':
        x=lo+.76
        bed(mesh,x,near,z)
        place_table_and_chairs(hi-.79,near+.34*sign,1.13,.59)
        basin(mesh,center,far,z)
        cartx=min(hi-.58,x+.96)
        table(mesh,cartx,near-.43*sign,z,.48,.41,.91,'equipment')
        for xx in (cartx-.16,cartx+.16):
            mesh.tube([(xx,near-.43*sign-.153,z+.08),(xx,near-.43*sign+.153,z+.08)],.073,'metal',12)
        if hi-lo>5.7:
            cupboard(mesh,hi-.55,near-.55*sign,z,.83,.39,1.25,True)
    elif kind=='ward' or kind=='duty':
        count=2 if hi-lo>5 and kind=='ward' else 1
        for x in np.linspace(lo+.81,hi-.85,count):
            bed(mesh,x,near,z)
            table(mesh,x+.77,near+.59*sign,z,.42,.49,.64,'casework')
        if hi-lo>3.7:
            place_table_and_chairs(center,far-.58*sign,.78,.53)
    elif kind in ('pharmacy','stock'):
        cupboard(mesh,lo+1.04,far,z,1.54,.44,stock=True)
        cupboard(mesh,hi-.81,far,z,1.08,.44,stock=True)
        place_table_and_chairs(center,near-.37*sign,1.01,.64,.89)
    elif kind=='wc':
        x=lo+.61
        y=far+.13
        mesh.box(x-.205,x+.205,y-.195,y+.195,z,z+.36,'equipment')
        ring=[]
        for i in range(21):
            angle=2*pi*i/20
            ring.append((x+.20*cos(angle),y+.265*sin(angle),z+.444))
        mesh.tube(ring,.039,'equipment',9)
        mesh.box(x-.18,x+.18,y-.29,y-.13,z+.37,z+.81,'equipment')
        basin(mesh,hi-.62,near-.15,z)
        for end in (x-.36,x+.36):
            mesh.tube([(end,y-.25,z+.74),(end,y+.20,z+.74),(end,y+.26,z+.68),(end,y+.26,z+.49)],.022,'metal',10)
    elif kind=='lobby':
        for x in (lo+.69,hi-.69):
            table(mesh,x,near,z,.94,.51,.452,'fabric')
            mesh.box(x-.465,x+.465,near+.17,near+.23,z+.45,z+.84,'fabric')
        table(mesh,lo+.72,near-1.38,z,.96,.45,.88)
    elif kind=='class':
        place_table_and_chairs(lo+.72,far-.55,1.06,.60)
        for x in np.linspace(lo+2.02,hi-.76,3):
            place_table_and_chairs(x,near+.41,1.12,.49)
            place_table_and_chairs(x,near-.62,1.12,.49)
    elif kind=='meeting':
        table(mesh,center,near,z,3.77,1.05)
        for x in (center-1.35,center-.44,center+.44,center+1.35):
            for y in (-.825,.825):
                chair(mesh,x,near+y,z,1 if y>0 else -1)
        cupboard(mesh,lo+.72,far,z,.94,.36,1.44,True)
    else:
        place_table_and_chairs(center,near,1.50,.65)
        cupboard(mesh,hi-.64,far,z,.91,.38,1.48,True)
        mesh.box(center-.25,center+.25,near-.13,near+.13,z+.746,z+.79,'equipment')
        mesh.box(center-.26,center+.26,near+.016,near+.058,z+.79,z+1.12,'dark_recess')
    role='equipment' if kind in ('exam','ward','wc') else 'furniture'
    building.add(f'080-Fit-{room["id"]}',f'{room["name"]} / complete fittings',mesh,role,room['level'],('080-CLINIC','080-DESIGN'),'inferred','obstacle',room)


def partition_plan(building):
    for level,z in FLOORS.items():
        ceiling = {'L1': FLOORS['L2']-.24, 'L2': FLOORS['L3']-.24, 'L3': EAVE-.18}[level]
        partitions=Mesh()
        doors=Mesh()
        for side,rooms in ROOMS[level].items():
            north=side=='N'
            y=NORTH_HALL if north else SOUTH_HALL
            sign=1 if north else -1
            half=.077
            for index,(lo,hi,key,name,kind) in enumerate(rooms):
                if index:
                    inner=WIDTH-T if north else T
                    partitions.box(lo-half,lo+half,min(inner,y+sign*half),max(inner,y+sign*half),z,ceiling,'plaster')
                cx=STAIR_X if kind=='stair' else (lo+hi)/2
                clear=1.26 if kind in ('stair','lobby') else 1.13
                a,b=cx-clear/2,cx+clear/2
                start=max(T,lo)
                end=min(LENGTH-T,hi)
                partitions.box(start,a,y-half,y+half,z,ceiling,'plaster')
                partitions.box(b,end,y-half,y+half,z,ceiling,'plaster')
                partitions.box(a,b,y-half,y+half,z+2.18,ceiling,'plaster')
                for x in (a,b-.052):
                    doors.box(x,x+.052,y-.105,y+.105,z,z+2.18,'door_wood')
                doors.box(a+.052,b-.052,y-.105,y+.105,z+2.116,z+2.18,'door_wood')
                if kind!='stair':
                    x=b-.088
                    near=y+sign*.014
                    far=y+sign*.90
                    ymin,ymax=sorted((near,far))
                    doors.box(x-.018,x+.029,ymin,ymax,z+.019,z+2.10,'door_wood')
                    doors.box(x-.022,x-.017,ymin+.105,ymax-.105,z+.24,z+1.57,'casework')
                    handle_x=x-.054
                    handle_y=y+sign*.80
                    doors.tube([(x,handle_y,z+1.04),(handle_x,handle_y,z+1.04),(handle_x,handle_y-sign*.10,z+1.04)],.013,'metal',8)
                    building.path(f'{level}-to-{key}',level,[(cx,HALL_Y,z),(cx,y+sign*.86,z)],.26)
                room={'id':f'{level}-{key}', 'level':level, 'name':name, 'use':kind, 'state':'inferred', 'fixture_ids':[],
                      'door_xyz':world((cx,y,z)), 'source_ids':['080-CLINIC','080-DESIGN']}
                building.rooms.append(room)
                if kind!='stair':
                    room_furniture(building,room,T if index==0 else lo, min(LENGTH-T,hi),side,z,kind)
        building.add(f'080-Partitions-{level}',f'{level} / partitions with through-jambs',partitions,'wall',level,walk='obstacle')
        building.add(f'080-Doors-{level}',f'{level} / open door leaves, stiles and levers',doors,'door',level,walk='obstacle')
        building.rooms.append({'id':f'{level}-Hall','level':level,'name':'东西走廊','use':'corridor','state':'inferred','fixture_ids':[]})


def basement_rooms(building):
    z=BASEMENT_Z
    top=FLOORS['L1']-.27
    floor=Mesh()
    floor.box(T,BASEMENT_WEST,T,WIDTH-T,z-.20,z,'floor')
    floor.box(BASEMENT_WEST,BASEMENT_EAST,T,BASEMENT_ARM_Y,z-.20,z,'floor')
    building.add('080-Floor-B1','B1 / west slab and stair approach',floor,'floor','B1',BASEMENT_EVIDENCE,walk='both')

    walls=Mesh()
    walls.box(T,BASEMENT_EAST+T,0,T,z-.20,top,'stone')
    walls.box(T,BASEMENT_WEST+T,WIDTH-T,WIDTH,z-.20,top,'stone')
    walls.box(BASEMENT_EAST,BASEMENT_EAST+T,T,BASEMENT_ARM_Y+T,z-.20,top,'stone')
    walls.box(BASEMENT_WEST,BASEMENT_EAST,BASEMENT_ARM_Y,BASEMENT_ARM_Y+T,z-.20,top,'stone')
    walls.box(BASEMENT_WEST,BASEMENT_WEST+T,BASEMENT_ARM_Y+T,WIDTH-T,z-.20,top,'stone')
    building.add('080-Retaining-B1','B1 / load-bearing retaining walls',walls,'wall','B1',BASEMENT_EVIDENCE,walk='obstacle')

    room_plans=[('Utility','给排水与检修','equipment',T,4.92,4.50,-1),
                ('Supplies','护理备品储藏','stock',4.92,BASEMENT_WEST,4.50,-1),
                ('Archive','备件和资料储藏','stock',T,5.41,6.70,1),
                ('Care','维护工具间','stock',5.41,BASEMENT_WEST,6.70,1)]
    partitions=Mesh()
    doors=Mesh()
    wall_half=.082
    for key,name,use,lo,hi,edge,sign in room_plans:
        room={'id':f'B1-{key}','level':'B1','name':name,'use':use,'state':'inferred','fixture_ids':[],
              'door_xyz':world(((lo+hi)/2,edge,z)),'source_ids':list(BASEMENT_EVIDENCE)}
        building.rooms.append(room)
        cx=(lo+hi)/2
        width=1.14
        p,q=cx-width/2,cx+width/2
        for x0,x1,lower in ((lo,p,z),(q,hi,z),(p,q,z+2.08)):
            partitions.box(x0,x1,edge-wall_half,edge+wall_half,lower,top,'plaster')
        if lo>T:
            interior=T if sign<0 else WIDTH-T
            partitions.box(lo-wall_half,lo+wall_half,min(interior,edge),max(interior,edge),z,top,'plaster')
        for x in (p,q-.049):
            doors.box(x,x+.049,edge-.113,edge+.113,z,z+2.08,'door_wood')
        doors.box(p+.049,q-.049,edge-.101,edge+.101,z+2.029,z+2.083,'door_wood')
        leaf_bounds=sorted((edge+sign*.015,edge+sign*.90))
        doors.box(q-.078,q-.030,*leaf_bounds,z+.017,z+2.017,'door_wood')
        doors.tube([(q-.084,edge+sign*.77,z+.99),(q-.118,edge+sign*.77,z+.99),
                    (q-.118,edge+sign*.68,z+.99)],.013,'metal',8)
        building.path(f'B1-to-{key}','B1',[(cx,BASEMENT_CORRIDOR_Y,z),(cx,edge+sign*.84,z)],.24)
        fittings=Mesh()
        if use=='equipment':
            table(fittings,lo+1.05,1.28,z,1.35,.64,.9,'equipment')
            fittings.box(lo+.62,lo+1.52,.96,1.60,z+.90,z+1.26,'equipment')
            for s in (lo+.73,lo+1.38):
                fittings.tube([(s,1.32,z+1.258),(s,1.32,z+1.65),(s,1.16,z+1.78),(s,.39,z+1.78)],.046,'metal',12)
            fittings.box(hi-.98,hi-.43,1.20,1.85,z,z+1.73,'equipment')
            fittings.box(hi-.86,hi-.55,1.19,1.205,z+1.03,z+1.38,'dark_recess')
            for i in range(5):
                fittings.box(hi-.88,hi-.57,1.19,1.205,z+.33+i*.076,z+.356+i*.076,'metal')
        else:
            y=T+.38 if sign<0 else WIDTH-T-.34
            cupboard(fittings,lo+.92,y,z,1.45,.52,1.78,True)
            cupboard(fittings,hi-.87,y,z,1.36,.52,1.75,True)
            table(fittings,hi-.76,y-sign*.95,z,1.03,.53,.82)
            if key=='Care':
                fittings.box(hi-.96,hi-.53,y-sign*.95-.08,y-sign*.95+.098,z+.82,z+1.02,'equipment')
        building.add(f'080-Fit-B1-{key}',f'B1 / {name} fittings',fittings,'equipment' if use=='equipment' else 'furniture',
                     'B1',BASEMENT_EVIDENCE,walk='obstacle',room=room)
    # Two return walls separate the broad circulation off the stair from the enclosed rooms.
    partitions.box(BASEMENT_WEST-.082,BASEMENT_WEST+.082,T,4.50,z,top,'plaster')
    partitions.box(BASEMENT_WEST-.082,BASEMENT_WEST+.082,6.37,6.70,z,top,'plaster')
    building.add('080-Partitions-B1','B1 / partitions with through-jambs',partitions,'wall','B1',BASEMENT_EVIDENCE,walk='obstacle')
    building.add('080-Doors-B1','B1 / open doors and cased frames',doors,'door','B1',BASEMENT_EVIDENCE,walk='obstacle')
    for key,name,use in (('B1-Hall','检修及备品走廊','corridor'),('B1-Stair','通往首层的内部折梯','stair')):
        building.rooms.append({'id':key,'level':'B1','name':name,'use':use,'state':'inferred','fixture_ids':[]})


def terrain_void():
    return [list(world((x,y,0)))[:2] for x,y in ((.285,.265),(15.755,.265),(15.755,6.435),(9.615,6.435),
            (9.615,WIDTH-.264),(.285,WIDTH-.264),(.285,.265))]


def view_settings(scene):
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.render.engine='BLENDER_WORKBENCH'
    scene.render.image_settings.file_format='PNG'
    scene.render.resolution_x=1140
    scene.render.resolution_y=780
    scene.render.resolution_percentage=100
    scene.display.render_aa='16'
    scene.view_settings.view_transform='Standard'
    scene.display.shading.light='STUDIO'
    scene.display.shading.studio_light='paint.sl'
    scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.display.shading.cavity_type='BOTH'
    scene.display.shading.cavity_ridge_factor=1.25
    scene.display.shading.cavity_valley_factor=1.12
    scene.display.shading.curvature_ridge_factor=1.13
    scene.display.shading.curvature_valley_factor=1.28
    scene.display.shading.shadow_intensity=.39
    scene.display.shading.background_type='WORLD'
    if scene.world is None:
        scene.world=bpy.data.worlds.new('Neutral background')
    scene.world.color=(.83,.85,.875)


def create():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='279 / Infirmary / R19.6'
    scene['project_crs']='EPSG:32649'
    scene['world_origin_json']=json.dumps(CAMPUS['coordinates']['origin_v01'])
    scene['vertical_datum']='EGM2008 display'
    view_settings(scene)
    building=Building()
    envelope(building)
    build_roof(building)
    entry=site_and_entry(building)
    circulation_slabs(building)
    basement_rooms(building)
    flights=stair_flights(building)
    partition_plan(building)
    building.path('Kangle-to-L1','L1',entry)
    prior=entry
    for upper in ('L2','L3'):
        prior=[*prior,*flights[upper]]
        building.path(f'Kangle-to-{upper}',upper,prior)
    z=BASEMENT_Z
    building.path('Kangle-to-B1','B1',[*entry,*reversed(flights['L1']),(14.92,BASEMENT_CORRIDOR_Y,z),
                                      (8.95,BASEMENT_CORRIDOR_Y,z),(2.83,BASEMENT_CORRIDOR_Y,z)])
    for key in ('080-Plinth-W','080-Wall-E-L2','080-Roof-main-skin','080-Entry-Foot'):
        building.control(key,0)
    report={key:CAMPUS[key] for key in ('part_id','entity_id','geometry_revision')}
    report.update({'name':'马应彪夫人护养院','campus_building_number':'279','scene':scene.name,'collection':'Campus_Model',
                   'display_geometry_revision':'080-R196-279-west-B1',
                   'levels':[{'id':l,'floor_z_m':z,'state':'inferred',**({'existence_state':'documented','source_ids':list(BASEMENT_EVIDENCE)} if l=='B1' else {})} for l,z in LEVELS.items()],
                   'rooms':building.rooms,'paths':building.paths,'site_contacts':building.contacts,'control_points':building.control_points,
                   'primary_entry':{'orientation':'north-northwest','threshold_xyz':world((CENTER,WIDTH,FLOORS['L1'])),
                                    'outer_stair_toe_xyz':world((CENTER,APPROACH_Y+TREAD_COUNT*.291,entry[17][2])),
                                    'axis_xy':V.tolist(),'site_collection':'Site verification'},
                   'wall_outline_world':[world((0,0,GRADE)),world((LENGTH,0,GRADE)),world((LENGTH,WIDTH,GRADE)),world((0,WIDTH,GRADE))],
                   'terrain_void_world':terrain_void(),
                   'site_west_grade':{'component_id':'080-R196-W-grade','operation':'smooth lowering relative to saved R19.3 ground',
                                      'depth_m':WEST_CUT_M,'local_axis_range_m':[-3.85,-.114],
                                      'local_along_wall_range_m':[-1.10,7.70],'near_wall_grade_m':19.20,
                                      'site_sample_offset_m':.002,'estimated_cut_m3':14.22,
                                      'west_distance_plateau_m':.60,'west_fade_m':3.25,
                                      'south_ramp_start_m':-1.10,'south_ramp_higher_end_m':1.45,
                                      'north_ramp_start_m':5.45,'north_ramp_end_m':7.70},
                   'west_daylight_openings':[{'center_world':world((-.114,s,(z+h)/2)), 'sill_world':world((-.114,s,z)),
                                              'head_z_m':h,'width_m':w,'state':'photo_estimated'} for s,w,z,h in WEST_B1_OPENINGS],
                   'review_frame':{'origin':ORIGIN.tolist(),'u':U.tolist(),'v':V.tolist(),'length':LENGTH,'width':WIDTH,'eave_z':EAVE,'ridge_z':32.734}})
    (ROOT/'model.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    bpy.context.preferences.filepaths.save_version=0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                region=area.spaces.active.region_3d
                region.view_location=world((CENTER,WIDTH*.5,26.3))
                region.view_rotation=(Vector((-.38,.9,.41))).to_track_quat('Z','Y')
                region.view_distance=37
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'model.blend'),compress=True)
    print(f'Saved {len(building.objects)} editable components and {len(building.rooms)} rooms')


if __name__=='__main__':
    create()
