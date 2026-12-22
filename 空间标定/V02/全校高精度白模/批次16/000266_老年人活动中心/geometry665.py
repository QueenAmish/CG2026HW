"""Reusable Blender solids in the local alignment of South Campus building 665."""
from dataclasses import dataclass
import math

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


PALETTE = {
    "walk": (.724,.721,.701), "linen": (.753,.748,.704), "fabric": (.595,.591,.568), "mortar": (.722,.716,.693),
    "wall": (.813, .810, .793), "cover": (.786, .782, .761),
    "stone": (.651, .652, .635), "stone_light": (.743, .740, .714),
    "plinth": (.587, .587, .568), "steel": (.415, .425, .416),
    "frame": (.357, .366, .361), "glass": (.597, .638, .640),
    "revetment": (.676, .680, .644), "roof": (.541, .549, .522),
    "seam": (.449, .457, .434), "floor": (.715, .698, .664),
    "tile": (.672, .665, .637), "paper": (.872, .866, .836),
    "wood": (.711, .684, .626), "seat": (.579, .572, .555),
    "equipment": (.546, .550, .535), "panel": (.892, .882, .838),
    "luminous": (.968, .957, .916), "ground": (.757, .768, .728),
    "road": (.706, .707, .680), "paver": (.735, .730, .689),
}


def materials():
    table = {}
    for label, color in PALETTE.items():
        mat = bpy.data.materials.new("665 · " + label)
        mat.diffuse_color = (*color, 1)
        mat.roughness = .72 if label != "glass" else .40
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = mat.roughness
        if label == "luminous":
            shader.inputs["Emission Color"].default_value = (*color, 1)
            shader.inputs["Emission Strength"].default_value = .38
        table[label] = mat
    return table


class Mesh:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.tags = []
        self.smooth = []

    def add(self, vertices, faces, material, smooth=False):
        offset = len(self.vertices)
        self.vertices.extend(tuple(v) for v in vertices)
        self.faces.extend(tuple(offset+i for i in face) for face in faces)
        self.tags.extend([material]*len(faces))
        self.smooth.extend([smooth]*len(faces))

    def prism(self, ring, low, high, material, transform=None, flipped=False):
        if high-low < 1e-7 or len(ring) < 3:
            return
        area = sum(x0*y1-y0*x1 for (x0,y0),(x1,y1) in zip(ring,ring[1:]+ring[:1]))
        if abs(area) < 1e-8:
            return
        planar = ring if area > 0 else list(reversed(ring))
        n = len(planar)
        order = [Vector((x, y, 0)) for x, y in planar]
        lookup = {tuple(v):i for i,v in enumerate(order)}
        triangles = [tuple(i if isinstance(i,int) else lookup[tuple(i)] for i in face)
                     for face in tessellate_polygon([order])]
        faces = [*map(tuple, (reversed(face) for face in triangles)),
                 *(tuple(i+n for i in face) for face in triangles),
                 *((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))]
        vertices = [(x,y,z) for z in (low,high) for x,y in planar]
        if transform is not None:
            vertices = [transform(*v) for v in vertices]
        if flipped:
            faces = [tuple(reversed(face)) for face in faces]
        self.add(vertices, faces, material)

    def box(self, x0, x1, y0, y1, z0, z1, material, transform=None, flipped=False):
        if min(x1-x0,y1-y0,z1-z0) <= 1e-7:
            return
        self.prism([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,material,transform,flipped)

    def plate(self, x, y, width, length, z0, z1, bevel, material, yaw=0):
        a,b=width/2,length/2
        outer=[(-a+bevel,-b),(a-bevel,-b),(a,-b+bevel),(a,b-bevel),
               (a-bevel,b),(-a+bevel,b),(-a,b-bevel),(-a,-b+bevel)]
        co,si=math.cos(yaw),math.sin(yaw)
        self.prism([(x+u*co-v*si,y+u*si+v*co) for u,v in outer],z0,z1,material)

    def tube(self, points, radius, material, segments=10):
        centers=[Vector(p) for p in points]
        ring=[]
        for i,c in enumerate(centers):
            direction=(centers[min(len(centers)-1,i+1)]-centers[max(0,i-1)]).normalized()
            guide=Vector((0,0,1)) if abs(direction.z)<.92 else Vector((0,1,0))
            u=direction.cross(guide).normalized()
            v=direction.cross(u).normalized()
            for j in range(segments):
                angle=j*math.tau/segments
                ring.append(c+radius*(u*math.cos(angle)+v*math.sin(angle)))
        faces=[(i*segments+j,i*segments+(j+1)%segments,(i+1)*segments+(j+1)%segments,(i+1)*segments+j)
               for i in range(len(centers)-1) for j in range(segments)]
        faces.append(tuple(reversed(range(segments))))
        faces.append(tuple(range(len(ring)-segments,len(ring))))
        self.add(ring,faces,material,smooth=True)


@dataclass(frozen=True)
class Opening:
    start: float
    end: float
    bottom: float
    top: float
    door: bool = False


class Wall:
    """Local facade distance along the line, height, inward offset."""

    def __init__(self, a, b, miter=(0,0)):
        self.a=a
        self.length=math.dist(a,b)
        self.ux=(b[0]-a[0])/self.length
        self.uy=(b[1]-a[1])/self.length
        self.miter=miter

    def point(self, s, z, inward):
        return (self.a[0]+self.ux*s-self.uy*inward,
                self.a[1]+self.uy*s+self.ux*inward,z)

    def mitred_point(self, s, z, inward):
        if s == 0:
            s += self.miter[0]*inward
        if s == self.length:
            s -= self.miter[1]*inward
        return self.point(s,z,inward)

    def box(self, mesh, s0, s1, z0, z1, d0, d1, mat, mitred=False):
        transform=self.mitred_point if mitred else self.point
        mesh.box(s0,s1,z0,z1,d0,d1,mat,transform,flipped=True)

    def body(self, z0, z1, depth, apertures, mat="wall"):
        mesh=Mesh()
        cuts=sorted({0,self.length,*(o.start for o in apertures),*(o.end for o in apertures)})
        for a,b in zip(cuts,cuts[1:]):
            sill,head=z0,z0
            for port in sorted((o for o in apertures if o.start <= a and b <= o.end),key=lambda o:o.bottom):
                sill=port.bottom
                self.box(mesh,a,b,head,sill,0,depth,mat,True)
                head=port.top
            self.box(mesh,a,b,head,z1,0,depth,mat,True)
        return mesh

    def pipe(self, mesh, points, inward, radius, mat="steel", segments=10):
        mesh.tube([self.point(s,z,inward) for s,z in points],radius,mat,segments)
