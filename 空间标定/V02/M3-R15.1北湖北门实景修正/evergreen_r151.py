"""Closed leaf meshes and secondary twig systems for mature evergreen crowns."""
import math
import random

import numpy as np
from mathutils import Vector

from tree_geometry import Geometry, make_shoots, point_on, wood_path

UP=Vector((0,0,1))


def leaf_shape(g,start,axis,size,width,rng,tone):
    d=axis.normalized()
    across=d.cross(UP)
    if across.length<.05:
        across=d.cross(Vector((0,1,0)))
    across.normalize()
    normal=across.cross(d).normalized()
    bank=rng.uniform(-.56,.56)
    across,normal=across*math.cos(bank)+normal*math.sin(bank),normal*math.cos(bank)-across*math.sin(bank)
    curve=rng.uniform(.045,.19)*size
    mid=start+d*(size*.43)+normal*curve
    neck=start+d*(size*.76)+normal*(curve*.74)
    tip=start+d*size-normal*size*.042
    body=[start,mid-across*width*.53,neck-across*width*.35,tip,
          neck+across*width*.35,mid+across*width*.53,mid+normal*size*.025]
    upper=[g.vertex(v+normal*.0009) for v in body]
    lower=[g.vertex(v-normal*.0009) for v in body]
    for i in range(6):
        j=(i+1)%6
        g.face((upper[6],upper[i],upper[j]),1,tone)
        g.face((lower[6],lower[j],lower[i]),2,tone)
        g.face((lower[i],lower[j],upper[j],upper[i]),2,tone)


def lobe_mesh(name,habit,variant,materials):
    rng=random.Random(97223+variant*10591+sum(ord(c) for c in name.split()[1]))
    g=Geometry()
    extent=rng.uniform(.91,1.16)
    gait=[
        Vector((extent*f,.068*math.sin(4.4*f),.17*math.sin(2.9*f)-.067*f))
        for f in (0.,.22,.49,.72,1.)
    ]
    g.tube(gait,[.027,.021,.015,.009,.004],6,rng,ridges=.062)
    for i in range(13+variant%2):
        f=.09+.81*(i+.55)/(13+variant%2)
        a=point_on(gait,f)
        twist=i*2.399963+rng.uniform(-.16,.16)
        span=(.41+.33*math.sin(math.pi*f))*rng.uniform(.84,1.18)
        d=Vector((.49+rng.uniform(0,.30),math.cos(twist),.64*math.sin(twist))).normalized()
        b=a+d*span
        path=wood_path(a,b,rng.uniform(-.07,.09),rng.uniform(-.09,.11),UP,5)
        g.tube(path,[.007,.0057,.0044,.003,.0015,.0006],5,rng)
        for j in range(15):
            step=.12+.86*(j+.42)/15
            anchor=point_on(path,step)
            angle=j*2.399963+.71*i+rng.uniform(-.39,.39)
            length=rng.uniform(.95,1.54)*habit.leaf_length*(1.+.34*math.sin(step*math.pi))
            width=length*rng.uniform(.34,.55)
            bearing=(d*.68+Vector((rng.uniform(.2,.42),math.cos(angle)*.83,math.sin(angle)*.56))).normalized()
            leaf_shape(g,anchor,bearing,length,width,rng,rng.betavariate(2.4,2.3))
    return g.mesh(name,materials,with_tone=True)


def lobe_prototypes(habit):
    group=make_shoots(habit,mesh_builder=lobe_mesh,prefix="R151 常绿冠叶")
    coll=next(n for n in group.nodes if n.type=="COLLECTION_INFO").inputs["Collection"].default_value
    extremes=[]
    for o in sorted(coll.objects,key=lambda o:o.name):
        p=np.asarray([list(v.co) for v in o.data.vertices])
        # Every instance checks both projection extrema and its complete envelope corners.
        min_xyz,max_xyz=p.min(axis=0),p.max(axis=0)
        extremes.append(np.array([(x,y,z) for x in (min_xyz[0],max_xyz[0])
                         for y in (min_xyz[1],max_xyz[1]) for z in (min_xyz[2],max_xyz[2])]))
    return group,extremes


def canopy_lobes(shoots,rng,size,bank,clear):
    _,envelopes=bank
    rows=[]
    for i,(p,_,s,turn) in enumerate(shoots):
        if i%3!=0 and rng.random()>.16:
            continue
        k=rng.randrange(len(envelopes))
        factor=rng.uniform(.88,1.27)*size
        scale=(factor,factor*rng.uniform(.95,1.31),factor*rng.uniform(.86,1.17))
        rotation=np.asarray(turn.to_matrix())
        if all(clear(p+Vector(v),.035) for v in (envelopes[k]*scale)@rotation.T):
            rows.append((p,k,scale,turn))
    return rows
