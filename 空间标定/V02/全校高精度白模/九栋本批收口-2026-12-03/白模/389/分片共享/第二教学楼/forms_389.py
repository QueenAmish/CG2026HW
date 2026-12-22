"""Small solid forms in the coordinate system of an individual room."""

from math import cos, pi, sin

from geometry import Geometry


FACE_SIDES = ((3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7))


def rounded(u, v, w, d, radius, steps=3):
    r = min(radius, w*.48, d*.48)
    ends = [(u+w/2-r,v+d/2-r), (u-w/2+r,v+d/2-r), (u-w/2+r,v-d/2+r), (u+w/2-r,v-d/2+r)]
    return [(x+r*cos(i*pi/2+j*pi/(2*steps)), y+r*sin(i*pi/2+j*pi/(2*steps)))
            for i,(x,y) in enumerate(ends) for j in range(steps+1)]


def ellipse(u,v,w,d,steps=20):
    return [(u+w*.5*cos(2*pi*i/steps),v+d*.5*sin(2*pi*i/steps)) for i in range(steps)]


class Form:
    def __init__(self, room, z):
        self.space, self.z = room, z
        self.mesh = Geometry()
        self.mirror = room.inward==(-1 if room.axis=="x" else 1)

    def xyz(self, u, v, z):
        return (*self.space.xy(u, v), self.z+z)

    def push(self, vertices, faces):
        self.mesh.push([self.xyz(*p) for p in vertices],
                       [tuple(reversed(f)) for f in faces] if self.mirror else faces)

    def box(self, l, r, n, f, z, h):
        x0,y0 = self.space.xy(l,n)
        x1,y1 = self.space.xy(r,f)
        self.mesh.box(min(x0,x1),max(x0,x1),min(y0,y1),max(y0,y1),self.z+z,self.z+h)

    def pipe(self, a, b, radius, sides=10, top=None):
        self.mesh.tube(self.xyz(*a), self.xyz(*b), radius, sides, rad_top=top)

    def slab(self, outline, lower, upper):
        n = len(outline)
        fs = [tuple(reversed(range(n))), tuple(range(n,n*2))]
        fs += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.push([(u,v,z) for z in (lower,upper) for u,v in outline], fs)

    def edge_slab(self, outline, lower, upper):
        n = len(outline)
        fs = [tuple(reversed(range(n))), tuple(range(n,n*2))]
        fs += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.push([(u,v,f(u,v)) for f in (lower,upper) for u,v in outline], fs)

    def bowl(self, u, v, sections, steps=16, close=True):
        """Stack elliptical rings from the underside across the ceramic lip into the hollow."""
        verts = [(x,y,z) for z,w,d,offset in sections for x,y in ellipse(u,v+offset,w,d,steps)]
        fs = [tuple(reversed(range(steps)))]
        for layer in range(len(sections)-1):
            a, b = layer*steps, (layer+1)*steps
            fs += [(a+i,a+(i+1)%steps,b+(i+1)%steps,b+i) for i in range(steps)]
        if close:
            fs.append(tuple(range((len(sections)-1)*steps,len(sections)*steps)))
        self.push(verts, fs)

    def bead(self, outline, z, radius=.01, sides=7):
        for a,b in zip(outline,outline[1:]+outline[:1]):
            self.pipe((*a,z), (*b,z), radius, sides)


class Fittings:
    def __init__(self, room, z):
        self.room, self.z = room, z
        self.groups = {}

    def part(self, name, material, role="furniture", walk="obstacle"):
        if name not in self.groups:
            self.groups[name] = (Form(self.room, self.z), material, role, walk)
        return self.groups[name][0]

    def save(self, rig, key, source, room_id=None):
        ids = []
        for suffix,(geometry,material,role,walk) in self.groups.items():
            if geometry.mesh.faces:
                ident = f"{key}-{suffix}"
                observed = key == "L1-106" and suffix in {
                    "ceiling-beams", "light-diffusers", "downlight-lenses",
                    "suspended-projectors", "projector-lenses", "projector-mounts", "relay-screens",
                }
                shape=rig.create(ident, geometry.mesh, role, material, room=room_id or key, fixture=suffix,
                                 walk=walk, src=source, state="photo_estimated" if observed else "inferred")
                if suffix in {"seat-pads", "seat-backs", "washbasins", "wc-bowls"}:
                    for face in shape.data.polygons:
                        face.use_smooth = len(face.vertices)==4
                ids.append(ident)
        return ids
