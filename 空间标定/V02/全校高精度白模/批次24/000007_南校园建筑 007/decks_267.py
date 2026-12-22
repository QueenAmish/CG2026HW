"""Convert projected deck triangulation into thick editable slabs."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree
DOWN=Vector((0,0,-1))
def plates(mesh, triangles, high, low, material):
    values=[]
    index={}
    faces=[]
    edges={}
    for tri in triangles:
        ix=[]
        for x,y in tri:
            xy=(round(x,7),round(y,7))
            if xy not in index:
                index[xy]=len(values)
                values.append(xy)
            ix.append(index[xy])
        a,b,c=[values[i] for i in ix]
        if (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])<0:
            ix.reverse()
        faces.append(tuple(ix))
        for a,b in zip(ix,ix[1:]+ix[:1]):
            edge=tuple(sorted((a,b)))
            if edge in edges:
                edges.pop(edge)
            else:
                edges[edge]=a,b
    length=len(values)
    underside=[tuple(j+length for j in reversed(face)) for face in faces]
    wall=[(b,a,a+length,b+length) for a,b in edges.values()]
    mesh.add([(x,y,z) for z in (high,low) for x,y in values],faces+underside+wall,material)


def surface_tree(vertices,faces):
    return BVHTree.FromPolygons([Vector(v) for v in vertices],faces,all_triangles=True)


def section_height(tree, x,y):
    hit=tree.ray_cast(Vector((x,y,100)),DOWN,130)[0]
    return None if hit is None else hit[2]


