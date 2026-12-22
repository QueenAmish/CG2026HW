"""Individually sized woody stems, curved leaf blades and fine raised veins."""

from math import cos, pi, sin
from random import Random

from mathutils import Vector

from mesh351 import Parts


def blade(parts, root, turn, length, lift, twist, key):
    direction = Vector((cos(turn), sin(turn), 0))
    side = Vector((-sin(turn), cos(turn), 0))
    width = length * .265
    thickness = .0012
    axes = (Vector((0,0,thickness*.5)), Vector((0,0,-thickness*.5)))

    def at(u, v):
        span = width * (.018 + sin(pi*u**.89)**.83)
        rise = length * (u*lift + .12*sin(pi*u) - .14*u*u)
        rise += span*(.16*v*v + twist*v)*sin(pi*u)
        return root + direction*(length*u) + side*(span*v) + Vector((0,0,rise))

    us = (0., .14, .33, .52, .72, .89, 1.)
    vs = (-1., -.50, 0., .50, 1.)
    vertices = [tuple(at(u,v)+axis) for axis in axes for u in us for v in vs]
    rows, columns = len(us),len(vs)
    size=rows*columns

    def index(u,v):
        return u*columns+v

    tops = [(index(u,v),index(u+1,v),index(u+1,v+1),index(u,v+1))
            for u in range(rows-1) for v in range(columns-1)]
    bottoms = [tuple(p+size for p in reversed(face)) for face in tops]
    outline = ([index(n,0) for n in range(rows)] + [index(rows-1,n) for n in range(1,columns)]
               +[index(n,columns-1) for n in range(rows-2,-1,-1)]
               +[index(0,n) for n in range(columns-2,0,-1)])
    rims = [(c,a,a+size,c+size) for a,c in zip(outline,outline[1:]+outline[:1])]
    parts.add(vertices,[*tops,*bottoms,*rims],key)

    centerline = [tuple(at(u,0)+Vector((0,0,.00070))) for u in (.017,.14,.33,.52,.72,.89,.974)]
    parts.tube(centerline,[.00106,.00095,.00083,.00071,.00057,.00043,.00024],"leaf_vein",6)
    for u in (.23,.39,.55,.69):
        for sign in (-1,1):
            paths = [tuple(at(a,b)+Vector((0,0,.00066))) for a,b in
                     ((u,0),(u+.052,sign*.32),(u+.088,sign*.62),(u+.106,sign*.87))]
            parts.tube(paths,[.00065,.00057,.00044,.00023],"leaf_vein",5)


def shrub(parts, center, height, spread, seed):
    rng=Random(seed)
    x,y,z=center
    root=Vector((x,y,z-.022))
    lean=Vector((rng.uniform(-.076,.060),rng.uniform(-.047,.049),0))
    positions=[root + Vector((0,0,height*t+.022*(t>0))) + lean*(t**1.4) for t in (0., .19, .36, .56, .77, .94)]
    parts.tube(positions,[.021,.019,.016,.012,.007,.0037],"bark",10)

    leaves = ("leaf", "leaf_dark", "leaf_young", "leaf", "leaf_dark")
    base_angle=rng.uniform(0,2*pi)
    for i in range(7):
        angle=base_angle+i*2.399+rng.uniform(-.31,.31)
        radial=Vector((cos(angle),sin(angle),0))
        perp=Vector((-sin(angle),cos(angle),0))
        scale=spread*(1.0-i*.072)*rng.uniform(.84,1.15)
        tier=min(4,1+i//2)
        begin=positions[tier]-Vector((0,0,.018))
        b=begin+radial*(scale*.35)+Vector((0,0,height*.115))
        c=begin+radial*(scale*.74)+perp*(scale*.11)+Vector((0,0,height*.26*rng.uniform(.78,1.14)))
        tip=begin+radial*scale+perp*(scale*.17)+Vector((0,0,height*.314))
        parts.tube((begin,b,c,tip),[.0085-i*.00048,.0056-i*.00033,.0033,.0013],"bark",9)
        for j,(a,v) in enumerate(((b,c),(b,c),(c,tip),(c,tip),(c,tip))):
            stem=a.lerp(v,(j+1)*.19 if j<4 else .87)
            angle2=angle+((-1)**j)*rng.uniform(.40,1.1)
            run=Vector((cos(angle2),sin(angle2),0))
            petiole=stem+run*rng.uniform(.027,.049)+Vector((0,0,rng.uniform(.015,.047)))
            reach=run*rng.uniform(.039,.064)+Vector((0,0,rng.uniform(.037,.064)))
            leaf_root=stem+reach
            length=rng.uniform(.074,.149)*(1.03-.06*i)*min(1,height/.65+.20)
            parts.tube((stem,petiole,leaf_root),[.0029,.0021,.0012],"leaf_vein",7)
            blade(parts,leaf_root,angle2,length,rng.uniform(-.26,.50),rng.uniform(-.30,.30),rng.choice(leaves))
        blade(parts,tip,angle+.23,rng.uniform(.071,.115),rng.uniform(.05,.53),.13,rng.choice(leaves))
    bud=positions[-1]
    blade(parts,bud,base_angle+1.0,height*.145,.56,.13,"leaf_young")
    blade(parts,bud,base_angle-1.7,height*.127,.39,-.18,"leaf_young")
    return parts
