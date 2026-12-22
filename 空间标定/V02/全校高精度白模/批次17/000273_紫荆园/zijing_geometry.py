"""World-coordinate solids and construction details for Zijingyuan 259."""
from __future__ import annotations

import json
import math
from itertools import product

import bpy
from mathutils import Vector


DEFAULT_SOURCES = ["ZJ-DESIGN-INTERIOR"]
ID = "SYSU-SC-DRAFT-PART-000273"
ORIGIN = (88.47310524061322, -459.5751052265987)
ANGLE = math.radians(3.112004126739342)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
SOURCES = {
    "frozen": ["SYSU-SC-DRAFT-GEOM-000273-R001"],
    "west": ["ZJ-WEST-PORTAL"],
    "south": ["ZJ-SOUTH-GARDEN"],
    "garden": ["ZJ-COURTYARD"],
    "back": ["ZJ-ROOF-AIR", "ZJ-DESIGN-DARK-SIDES"],
    "roof": ["ZJ-ROOF-AIR", "ZJ-ROOF-ORTHO", "ZJ-DESIGN-LEVELS"],
    "site": ["V01/校园显示地形", "ZJ-SITE"],
    "dining": ["ZJ-DINING-DETAIL", "ZJ-RESTAURANT-L1"],
    "lobby": ["ZJ-RECEPTION"],
    "rooms": ["ZJ-SOUTH-ROOMS", "ZJ-DESIGN-INTERIOR"],
    "bay-r02": ["ZJ-R02-BAY", "ZJ-SOUTH-ROOMS"],
    "annex-r02": ["ZJ-R02-ANNEX", "ZJ-R02-ANNEX-DEPTH"],
    "foyer-r02": ["ZJ-R02-FOYER", "ZJ-WEST-PORTAL"],
}


def world(point):
    u, v, z = point
    return (ORIGIN[0] + COS*u - SIN*v, ORIGIN[1] + SIN*u + COS*v, z)


def local(point):
    x, y, z = point
    dx, dy = x - ORIGIN[0], y - ORIGIN[1]
    return (COS*dx + SIN*dy, -SIN*dx + COS*dy, z)


def collection(name, parent):
    result = bpy.data.collections.new(name)
    parent.children.link(result)
    return result


def materials():
    values = {
        "stucco": (0.75, 0.707, 0.663),
        "plaster": (0.78, 0.763, 0.729),
        "trim": (0.87, 0.854, 0.818),
        "stone": (0.55, 0.538, 0.504),
        "base": (0.46, 0.462, 0.433),
        "slab": (0.69, 0.68, 0.64),
        "roof": (0.54, 0.545, 0.508),
        "metal": (0.39, 0.404, 0.39),
        "glass": (0.38, 0.455, 0.465),
        "curtain": (0.65, 0.636, 0.586),
        "linen": (0.89, 0.872, 0.823),
        "wood": (0.59, 0.558, 0.513),
        "cloth": (0.67, 0.631, 0.586),
        "appliance": (0.755, 0.762, 0.722),
        "dark": (0.27, 0.282, 0.268),
        "paver": (0.63, 0.616, 0.579),
        "ground": (0.61, 0.611, 0.558),
        "garden": (0.557, 0.589, 0.492),
        "light": (0.91, 0.885, 0.806),
    }
    result = {}
    for key, color in values.items():
        mat = bpy.data.materials.new(key)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        node = mat.node_tree.nodes.get("Principled BSDF")
        node.inputs["Base Color"].default_value = (*color, 1)
        node.inputs["Roughness"].default_value = 0.22 if key == "glass" else 0.72
        if key in ("metal", "appliance"):
            node.inputs["Metallic"].default_value = 0.20
        result[key] = mat
    return result


class Solid:
    def __init__(self, group, paints):
        self.group = group
        self.paints = paints
        self.current_level = None
        self.ids = set()
        self.objects = {}

    def mesh(
        self, key, verts, faces, paint, role, source=None, state="inferred",
        walk=None, room=None, bevel=0, world_space=False, scope="building",
    ):
        if key in self.ids:
            raise ValueError(f"Duplicate component {key}")
        self.ids.add(key)
        pts = verts if world_space else [world(v) for v in verts]
        anchor = Vector(pts[0])
        data = bpy.data.meshes.new(key)
        data.from_pydata([Vector(point) - anchor for point in pts], [], faces)
        data.update()
        ob = bpy.data.objects.new(key, data)
        ob.location = anchor
        self.group.objects.link(ob)
        data.materials.append(self.paints[paint])
        ob["part_id"] = ID
        ob["component_id"] = key
        ob["role"] = role
        ob["evidence_state"] = state
        ob["source_ids_json"] = json.dumps(source or DEFAULT_SOURCES, ensure_ascii=False)
        ob["scope"] = scope
        if self.current_level is not None:
            ob["view_level"] = self.current_level
        if walk:
            ob["walk_role"] = walk
        if room:
            ob["room_id"] = room
        if bevel:
            mod = ob.modifiers.new("Construction edge", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            mod.affect = "EDGES"
        self.objects[key] = ob
        return ob

    def box(self, key, x0, x1, y0, y1, z0, z1, paint, role, **kwargs):
        if min(x1-x0, y1-y0, z1-z0) < 1e-5:
            raise ValueError(f"Empty solid {key}: {(x0, x1, y0, y1, z0, z1)}")
        verts = [
            (x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
            (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),
        ]
        return self.mesh(
            key, verts, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
            paint, role, **kwargs,
        )

    def prism(self, key, points, z0, z1, paint, role, **kwargs):
        orientation = sum(a[0]*b[1] - b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))
        points = points if orientation > 0 else list(reversed(points))
        n = len(points)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
        return self.mesh(key, [(x,y,z) for z in (z0,z1) for x,y in points], faces, paint, role, **kwargs)

    def beam(self, key, a, b, width, height, paint, role, **kwargs):
        line = Vector(b) - Vector(a)
        along = line.normalized()
        side = Vector((-along.y,along.x,0))
        if side.length < .001:
            side = Vector((1,0,0))
        side.normalize()
        up = along.cross(side).normalized()
        corners = [
            tuple(Vector(center) + d*side*width/2 + e*up*height/2)
            for center in (a,b)
            for d,e in ((-1,-1),(1,-1),(1,1),(-1,1))
        ]
        return self.mesh(
            key, corners, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
            paint, role, **kwargs,
        )

    def tube(self, key, a, b, radius, paint, role, sides=14, radius_top=None, **kwargs):
        axis = (Vector(b) - Vector(a)).normalized()
        tangent = axis.cross(Vector((0,0,1)))
        if tangent.length < .001:
            tangent = Vector((1,0,0))
        tangent.normalize()
        normal = axis.cross(tangent)
        r2 = radius if radius_top is None else radius_top
        verts = [
            tuple(Vector(center) + r*(math.cos(2*math.pi*i/sides)*tangent + math.sin(2*math.pi*i/sides)*normal))
            for center,r in ((a,radius),(b,r2))
            for i in range(sides)
        ]
        faces = [tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        faces += [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        return self.mesh(key,verts,faces,paint,role,**kwargs)

    def disc(self, key, x, y, bottom, top, r, paint, role, sides=24, **kwargs):
        return self.tube(key, (x,y,bottom), (x,y,top), r, paint, role, sides=sides, **kwargs)

    def ellipse(self, key, center, dims, paint, role, rings=7, sides=12, **kwargs):
        x,y,z=center
        rx,ry,rz=(n/2 for n in dims)
        verts=[(x,y,z-rz)]
        for j in range(1,rings):
            a=math.pi*j/rings-math.pi/2
            verts.extend(
                (x+rx*math.cos(a)*math.cos(2*math.pi*i/sides),
                 y+ry*math.cos(a)*math.sin(2*math.pi*i/sides),z+rz*math.sin(a))
                for i in range(sides)
            )
        verts.append((x,y,z+rz))
        faces=[]
        for i in range(sides):
            nxt=(i+1)%sides
            faces.append((0,1+nxt,1+i))
            for j in range(rings-2):
                p=1+j*sides
                faces.append((p+i,p+nxt,p+nxt+sides,p+i+sides))
            p=1+(rings-2)*sides
            faces.append((p+i,p+nxt,len(verts)-1))
        ob=self.mesh(key,verts,faces,paint,role,**kwargs)
        for poly in ob.data.polygons:
            poly.use_smooth=True
        return ob

    def grid_prism(self, key, xs, ys, solid, point, paint, role, **kwargs):
        """Extrude an orthogonal region with actual opening boundaries and no internal faces."""
        xs = sorted(set(round(x,6) for x in xs))
        ys = sorted(set(round(y,6) for y in ys))
        cells = {
            (i,j) for i,j in product(range(len(xs)-1),range(len(ys)-1))
            if solid((xs[i]+xs[i+1])*0.5,(ys[j]+ys[j+1])*0.5)
        }
        verts, faces, indices = [],[],{}
        def vertex(i,j,k):
            ref=(i,j,k)
            if ref not in indices:
                indices[ref]=len(verts)
                verts.append(point(xs[i],ys[j],k))
            return indices[ref]
        def add(coordinates):
            faces.append(tuple(vertex(*coord) for coord in coordinates))
        for i,j in sorted(cells):
            add([(i,j,0),(i,j+1,0),(i+1,j+1,0),(i+1,j,0)])
            add([(i,j,1),(i+1,j,1),(i+1,j+1,1),(i,j+1,1)])
            if (i,j-1) not in cells: add([(i,j,0),(i+1,j,0),(i+1,j,1),(i,j,1)])
            if (i+1,j) not in cells: add([(i+1,j,0),(i+1,j+1,0),(i+1,j+1,1),(i+1,j,1)])
            if (i,j+1) not in cells: add([(i+1,j+1,0),(i,j+1,0),(i,j+1,1),(i+1,j+1,1)])
            if (i-1,j) not in cells: add([(i,j+1,0),(i,j,0),(i,j,1),(i,j+1,1)])
        # Vertical walls on a constant V plane reverse the orientation of the extrusion.
        e0=Vector(point(xs[-1],ys[0],0))-Vector(point(xs[0],ys[0],0))
        e1=Vector(point(xs[0],ys[-1],0))-Vector(point(xs[0],ys[0],0))
        e2=Vector(point(xs[0],ys[0],1))-Vector(point(xs[0],ys[0],0))
        if e0.cross(e1).dot(e2)<0:
            faces=[tuple(reversed(face)) for face in faces]
        return self.mesh(key,verts,faces,paint,role,**kwargs)

    def plates(self, key, add, subtract, z0, z1, paint="slab", role="floor", **kwargs):
        def in_bounds(x,y,r):
            return r[0]<x<r[2] and r[1]<y<r[3]
        xs=[v for r in add+subtract for v in (r[0],r[2])]
        ys=[v for r in add+subtract for v in (r[1],r[3])]
        def solid(x,y):
            return any(in_bounds(x,y,r) for r in add) and not any(in_bounds(x,y,r) for r in subtract)
        return self.grid_prism(key,xs,ys,solid,lambda x,y,k:(x,y,(z0,z1)[k]),paint,role,**kwargs)

    def wall(self, key, axis, start, end, position, thickness, z0, z1, holes, paint, **kwargs):
        clean=[]
        for l,r,b,t in holes:
            if l < start-.00001 or r > end+.00001 or b < z0-.00001 or t > z1+.00001:
                raise ValueError(f"Opening outside {key}: {(l,r,b,t)}")
            clean.append((l,r,b,t))
        xs=[start,end]+[p for item in clean for p in item[:2]]
        zs=[z0,z1]+[p for item in clean for p in item[2:]]
        def solid(s,z):
            return not any(l<s<r and b<z<t for l,r,b,t in clean)
        def point(s,z,k):
            p=position+thickness*(k-.5)
            return (s,p,z) if axis=="u" else (p,s,z)
        return self.grid_prism(key,xs,zs,solid,point,paint,"wall",**kwargs)

    def side_box(self, key, axis, start, end, n0, n1, z0, z1, paint, role, **kwargs):
        if axis=="u":
            return self.box(key,start,end,n0,n1,z0,z1,paint,role,**kwargs)
        return self.box(key,n0,n1,start,end,z0,z1,paint,role,**kwargs)

    def glazing(
        self,key,axis,start,end,position,z0,z1,panes=3,transom=True,source=None,state="photo_estimated",
        depth=.11,strip=.045,shade=False,role="window",
    ):
        detail={"source":source,"state":state}
        shapes=[
            ("sill",start,end,z0,z0+strip),
            ("head",start,end,z1-strip,z1),
            ("jamb-a",start,start+strip,z0+strip,z1-strip),
            ("jamb-b",end-strip,end,z0+strip,z1-strip),
        ]
        step=(end-start-2*strip)/panes
        for i in range(1,panes):
            c=start+strip+i*step
            shapes.append((f"mullion-{i}",c-strip/2,c+strip/2,z0+strip,z1-strip))
        upper=z0+.72*(z1-z0)
        has_transom=transom and z1-z0>.85
        spans=[
            (start+strip+i*step+(strip/2 if i else 0),
             start+strip+(i+1)*step-(strip/2 if i+1<panes else 0))
            for i in range(panes)
        ]
        if has_transom:
            for i,(l,r) in enumerate(spans):
                key_part="transom" if i==0 else f"transom-{i+1}"
                shapes.append((key_part,l,r,upper-strip/2,upper+strip/2))
        for shape,l,r,b,t in shapes:
            self.side_box(f"{key}-{shape}",axis,l,r,position-depth/2,position+depth/2,b,t,"metal",role,**detail)
        panel_low=z0+strip
        panel_high=z1-strip
        for i,(l,r) in enumerate(spans):
            sections=[(panel_low,panel_high)]
            if has_transom:
                sections=[(panel_low,upper-strip/2),(upper+strip/2,panel_high)]
            for index,(b,t) in enumerate(sections):
                self.side_box(
                    f"{key}-light-{i}-{index}",axis,l,r,position-.008,position+.008,b,t,"glass",role,**detail,
                )
        if shade:
            for i in range(2):
                l=start+.08+i*(end-start-.15)*.76
                r=min(l+(end-start)*.15,end-.06)
                self.side_box(f"{key}-curtain-{i}",axis,l,r,position+.12,position+.145,z0+.04,z1-.1,
                              "curtain","finish",**detail)

    def swing_door(
        self,key,axis,start,end,position,base,height=2.10,direction=1,hinge="left",source=None,
        state="inferred",glass=False,room=None,
    ):
        opts={"source":source,"state":state,"room":room}
        width=end-start
        trim=.040
        for n,l,r,b,t in [
            ("jamb-a",start,start+trim,base,base+height),
            ("jamb-b",end-trim,end,base,base+height),
            ("header",start+trim,end-trim,base+height-trim,base+height),
        ]:
            self.side_box(f"{key}-{n}",axis,l,r,position-.07,position+.07,b,t,"trim","door",**opts)
        h=(start+trim+0.028 if hinge=="left" else end-trim-.028)
        distal=position+direction*(width-.08)
        low,high=sorted((position,distal))
        self.side_box(f"{key}-open-leaf",axis,h-.022,h+.022,low,high,base+.025,base+height-.048,
                      "glass" if glass else "wood","door",walk="obstacle",bevel=.009,**opts)
        tip=distal-direction*.09
        knob=(h,tip,base+.98) if axis=="u" else (tip,h,base+.98)
        for direction in (-1,1):
            offset=.039*direction
            end_knob=(knob[0]+offset,knob[1],knob[2]) if axis=="u" else (knob[0],knob[1]+offset,knob[2])
            self.tube(f"{key}-handle-{direction}",knob,end_knob,.016,"metal","door",**opts)
