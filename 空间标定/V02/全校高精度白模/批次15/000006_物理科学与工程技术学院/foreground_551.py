"""Museum-side foreground from the case photo. Kept outside the 551 collection."""
import gzip
import json
import math

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from data_551 import ROOT, CAMPUS, PHOTO, SCOPE, ROOF_AERIAL
from facade_551 import Face, wall_block
from geometry_551 import MeshBuffer


def foreground(scene,builder):
    with gzip.open(ROOT/CAMPUS["context_terrain"],"rt",encoding="utf8") as stream:
        ref=json.load(stream)
    tree=BVHTree.FromPolygons([Vector(point) for point in ref["vertices"]],ref["faces"],all_triangles=True)

    def grade(x,y,extend=False):
        position=builder.xyz((x,y,48))
        hit=tree.ray_cast(Vector(position),Vector((0,0,-1)),45)[0]
        if hit is not None:
            return float(hit.z)
        if not extend:
            raise ValueError(f"Screen alignment lacks frozen terrain at {x:.2f}, {y:.2f}")
        # A photo-only extension of the lawn at the rectangular limits of the cropped TIN.
        neighbor=min(ref["vertices"],key=lambda v:(position[0]-v[0])**2+(position[1]-v[1])**2)
        return float(neighbor[2])

    context=bpy.data.collections.new("551 | 南侧博物馆前景对照")
    scene.collection.children.link(context)
    context["scope"]="2026 same-view context. Museum infrastructure, outside Campus_Model."
    context["evidence_state"]="photo_estimated"
    context["source_ids_json"]=json.dumps([PHOTO,SCOPE,ROOF_AERIAL],ensure_ascii=False)
    context.hide_render=True

    def component(name,buffer):
        mesh=bpy.data.meshes.new(name+" | editable mesh")
        mesh.from_pydata([builder.xyz(v) for v in buffer.vertices],[],buffer.faces)
        mats=list(dict.fromkeys(buffer.colors))
        for key in mats:
            mesh.materials.append(builder.materials[key])
        for face,key in zip(mesh.polygons,buffer.colors,strict=True):
            face.material_index=mats.index(key)
        mesh.update()
        obj=bpy.data.objects.new(name,mesh)
        context.objects.link(obj)
        return obj

    landscape=MeshBuffer()
    nx,ny=80,25
    points=[(x,y,grade(x,y,extend=True)) for j in range(ny+1)
            for y in [-36.15+(36.15-13.4)*j/ny] for i in range(nx+1)
            for x in [-7.+79.4*i/nx]]
    faces=[]
    for j in range(ny):
        for i in range(nx):
            k=(nx+1)*j+i
            faces.extend(((k,k+1,k+nx+2),(k,k+nx+2,k+nx+1)))
    landscape.add(points,faces,"site")
    component("博物馆草地冻结地形片 / render context",landscape)

    start,end=(38.12,-18.02),(48.48,-18.25)
    top=max(grade(*start),grade(*end))+.415
    lines=[(start,end),(end,(48.56,-15.02)),((48.56,-15.02),(45.23,-14.87)),
           ((38.08,-15.01),start)]
    plinth,cover,masonry=MeshBuffer(),MeshBuffer(),MeshBuffer()
    for side,(start,end) in enumerate(lines):
        f=Face(start,end)
        samples=math.ceil(f.length/.71)
        for i in range(samples):
            a,b=f.length*i/samples,f.length*(i+1)/samples
            rim=[f.p(s,0,d) for d in (-.083,.388) for s in (a,b)]
            shape=[(x,y,grade(x,y)-.045) for x,y,z in rim]
            shape.extend([(x,y,top-.048) for x,y,z in rim])
            plinth.add(shape,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],"stone")
        wall_block(plinth,f,.002,f.length-.002,top-.071,top+.065,-.118,.405,"stone_light")
        wall_block(cover,f,-.028,f.length+.027,top+1.013,top+1.186,-.106,.402,"stone_light")
        apertures=[(.305,6.46,.434,.915),(6.68,8.32,.199,.913),(8.64,f.length-.236,.199,.913)] if side==0 else [
            (.28,f.length-.24,.255,.918)]
        for row in range(13):
            z0,z1=top+.016+row*.078,top+.085+row*.078
            for index in range(math.ceil(f.length/.25)+2):
                a=max(.001,(index-(row%2)*.5)*.25+.003)
                b=min(f.length-.004,a+.239)
                in_open=any(a>=left and b<=right and z0>=top+lo and z1<=top+hi
                            for left,right,lo,hi in apertures)
                if in_open and row%2==0:
                    if (index+row//2)%2:
                        a+=.118
                    else:
                        b-=.112
                wall_block(masonry,f,a,b,z0,z1,-.004,.307,
                           "alt" if (index*3+row)%7==0 else "brick")
                wall_block(masonry,f,a-.002,b+.002,z0-.010,z0,.002,.302,"mortar")
    component("博物馆疏散口砖花格与侧向回折",masonry)
    component("博物馆疏散口连续灰座",plinth)
    component("博物馆疏散口顶压沿",cover)
