"""Common mesh assembly for the 628 A block. Geometry coordinates are local metres."""
import math
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

PROJECT = None
MATS = {}
EVIDENCE = {
    "wall":("A-PHASE1","A-CURRENT","A-2024-LEASE"),
    "floor":("A-2024-LEASE","A-2020-AV","A-LAYOUT-INFER"),
    "window":("A-PHASE1","A-CURRENT","A-2024-LEASE"),
    "stair":("A-2024-LEASE","A-LAYOUT-INFER"),
    "roof":("A-CURRENT","A-ESRI","A-GOOGLE"),
    "door":("A-REPAIR","A-2024-LEASE","A-LAYOUT-INFER"),
    "site":("V01/校园显示地形","A-MAP","A-LAYOUT-INFER"),
    "equipment":("A-LAYOUT-INFER",),
    "furniture":("A-LAYOUT-INFER",),
    "trim":("A-CURRENT","A-LAYOUT-INFER"),
}

def angle_point(x, y, radius, angle):
    return x+radius*math.cos(angle), y+radius*math.sin(angle)

class Batch:
    """One named editable assembly made from explicit solid components."""

    def __init__(self, name, role, destination, source=None, state="inferred", room=None, walk=None):
        self.name = name
        self.role = role
        self.destination = destination
        self.source = tuple(source or EVIDENCE[role])
        self.state = state
        self.room = room
        self.walk = walk
        self.vertices = []
        self.faces = []
        self.materials = []

    def surface(self, points, faces, material):
        start = len(self.vertices)
        self.vertices.extend(points)
        self.faces.extend(tuple(start+k for k in f) for f in faces)
        self.materials.extend([material]*len(faces))

    def box(self, a, b, mat="porcelain", theta=0):
        """Axis-aligned box, optionally rotated about its plan centroid."""
        u0, v0, z0 = a
        u1, v1, z1 = b
        if min(u1-u0,v1-v0,z1-z0) <= 1e-7:
            raise ValueError((self.name,a,b))
        points = [(u0,v0,z0),(u1,v0,z0),(u1,v1,z0),(u0,v1,z0),
                  (u0,v0,z1),(u1,v0,z1),(u1,v1,z1),(u0,v1,z1)]
        if theta:
            cx, cy = (u0+u1)/2, (v0+v1)/2
            s,c = math.sin(theta), math.cos(theta)
            points = [(cx+(x-cx)*c-(y-cy)*s,cy+(x-cx)*s+(y-cy)*c,z) for x,y,z in points]
        self.surface(points,((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),mat)
        return self

    def center(self, x, y, z, length, depth, height, mat="porcelain", theta=0):
        return self.box((x-length/2,y-depth/2,z),(x+length/2,y+depth/2,z+height),mat,theta)

    def along(self, origin, tangent, a, b, inward0, inward1, z0, z1, mat="porcelain"):
        """Rectangular section along a wall segment. Inward is its left side."""
        x,y = origin
        u,v = tangent
        return self.prism([(x+s*u-d*v,y+s*v+d*u) for s,d in
                           ((a,inward0),(b,inward0),(b,inward1),(a,inward1))],z0,z1,mat)

    def prism(self, ring, bottom, top, mat="porcelain"):
        if top-bottom <= 1e-7:
            raise ValueError((self.name,bottom,top))
        ring = [tuple(p) for p in ring]
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]+ring[:1])) < 0:
            ring.reverse()
        sides = len(ring)
        poly = [Vector((x,y,top)) for x,y in ring]
        lookup = {tuple(p):i for i,p in enumerate(poly)}
        caps = []
        for triangle in tessellate_polygon([poly]):
            tri = list(triangle) if isinstance(triangle[0],int) else [lookup[tuple(p)] for p in triangle]
            a,b,c = (ring[j] for j in tri)
            if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) < 0:
                tri.reverse()
            caps.append(tuple(tri))
        side_faces = [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        self.surface([(x,y,bottom) for x,y in ring]+[(x,y,top) for x,y in ring],
                     [f[::-1] for f in caps]+[tuple(i+sides for i in f) for f in caps]+side_faces,mat)
        return self

    def tube(self, a, b, radius, mat="iron", count=12, radius_top=None):
        p,q = Vector(a),Vector(b)
        delta = q-p
        if delta.length <= 1e-7:
            raise ValueError((self.name,a,b))
        diag = delta.normalized()
        perp = diag.cross(Vector((0,0,1)))
        if perp.length < .001:
            perp = diag.cross(Vector((1,0,0)))
        perp.normalize()
        tangent = diag.cross(perp)
        def circle(point,r):
            return [tuple(point + r*(math.cos(2*math.pi*i/count)*perp+math.sin(2*math.pi*i/count)*tangent))
                    for i in range(count)]
        points = circle(p,radius)+circle(q,radius if radius_top is None else radius_top)
        faces = [tuple(reversed(range(count))),tuple(range(count,2*count))]
        faces.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
        self.surface(points,faces,mat)
        return self

    def slab_ramp(self, x0,x1,y0,y1,z0,z1,depth,mat="paving",axis="x"):
        if axis == "x":
            z = [z0,z1,z1,z0]
        else:
            z = [z0,z0,z1,z1]
        xy=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        pts=[(x,y,h-depth) for (x,y),h in zip(xy,z)]+[(x,y,h) for (x,y),h in zip(xy,z)]
        self.surface(pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat)
        return self

    def annular(self, x,y,ri,ro,lower,height,mat="trim",step=64,angle0=0,span=math.tau,slope=0,slope_u=0):
        radii=(ri,ro)
        pts=[]
        for z_add in (0,height):
            for rad in radii:
                for i in range(step+1):
                    a=angle0+span*i/step
                    u,v=angle_point(x,y,rad,a)
                    pts.append((u,v,lower+z_add+slope*(v-y)+slope_u*(u-x)))
        k=step+1
        faces=[]
        for i in range(step):
            j=i+1
            faces.extend([(i,j,k+j,k+i),(2*k+i,3*k+i,3*k+j,2*k+j),
                          (i,2*k+i,2*k+j,j),(k+i,k+j,3*k+j,3*k+i)])
        faces += [(0,k,3*k,2*k),(step,2*k+step,3*k+step,k+step)]
        self.surface(pts,faces,mat)
        return self

    def finish(self):
        if not self.faces:
            return None
        return PROJECT.add_assembly(self)

def distance(a,b):
    return math.hypot(b[0]-a[0],b[1]-a[1])

def rect(a,b,c,d):
    return [(a,c),(b,c),(b,d),(a,d)]

def in_polygon(x,y,poly):
    inside=False
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:
            inside=not inside
    return inside

def open_wall(batch, orient, fixed, left, right, z, top, thick, apertures, mat="porcelain"):
    start=(left,fixed) if orient=="X" else (fixed,left)
    tangent=(1,0) if orient=="X" else (0,1)
    pos = 0
    for center,width,height in sorted(apertures):
        a,b=center-left-width/2,center-left+width/2
        if a<pos-.0001 or b>right-left+.0001:
            raise ValueError((batch.name, orient, left, right, center, width))
        if a>pos+1e-6:
            batch.along(start,tangent,pos,a,-thick/2,thick/2,z,top,mat)
        batch.along(start,tangent,a,b,-thick/2,thick/2,z+height,top,mat)
        pos=b
    if right-left>pos+1e-6:
        batch.along(start,tangent,pos,right-left,-thick/2,thick/2,z,top,mat)

def doorway(assembly,axis, fixed, center, width, z, height=2.18, swing_toward=1, half=False):
    pivot=(center-width/2,fixed) if axis=="X" else (fixed,center-width/2)
    tangent=(1,0) if axis=="X" else (0,1)
    start=(center-width/2,fixed) if axis=="X" else (fixed,center-width/2)
    assembly.along(start,tangent,0,.045,-.102,.102,z,z+height,"iron")
    assembly.along(start,tangent,width-.045,width,-.102,.102,z,z+height,"iron")
    assembly.along(start,tangent,0,width,-.102,.102,z+height-.035,z+height+.005,"iron")
    leaf=min(.95,width-.10)
    px,py=pivot
    if axis=="X":
        assembly.center(px+.065,py+swing_toward*leaf/2,z+.035,.055,leaf,height-.13,"timber")
        assembly.center(px+.106,py+swing_toward*(leaf-.10),z+1.025,.045,.10,.033,"iron")
        if half:
            assembly.center(px+.065+width-.13,py+swing_toward*leaf/2,z+.035,.055,leaf,height-.13,"timber")
    else:
        assembly.center(px+swing_toward*leaf/2,py+.065,z+.035,leaf,.055,height-.13,"timber")
        assembly.center(px+swing_toward*(leaf-.10),py+.106,z+1.025,.10,.045,.033,"iron")
        if half:
            assembly.center(px+swing_toward*leaf/2,py+.065+width-.13,z+.035,leaf,.055,height-.13,"timber")


