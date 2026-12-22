"""Shared branching crown meshes for the campus canopy-reference layer."""

from math import cos, pi, sin
from pathlib import Path
import random
import sys

from mathutils import Vector


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/"M3-全校园环境集成"))
from blender_campus_environment import mesh


MATERIAL=[
    {"name":"林荫精修 · 近灰木质枝干","hex":"#84796a"},
    {"name":"林荫精修 · 背阴叶簇","hex":"#627b5a"},
    {"name":"林荫精修 · 中间叶簇","hex":"#718d66"},
    {"name":"林荫精修 · 向光叶簇","hex":"#849a72"},
    {"name":"林荫精修 · 新叶轮廓","hex":"#8d9f75"},
]


class Draft:
    def __init__(self):
        self.points=[]
        self.faces=[]

    def join(self,vertices,triangles,mat):
        offset=len(self.points)
        self.points.extend(tuple(v) for v in vertices)
        self.faces.extend((a+offset,b+offset,c+offset,mat) for a,b,c in triangles)

    def stem(self,path,radii,sides=9):
        sample=[]
        tris=[]
        for j,(p,r) in enumerate(zip(path,radii,strict=True)):
            advance=path[min(len(path)-1,j+1)]-path[max(0,j-1)]
            norm=advance.normalized()
            u=norm.cross(Vector((0.,0.,1.)))
            if u.length<.02:
                u=norm.cross(Vector((1.,0.,0.)))
            u.normalize()
            v=norm.cross(u).normalized()
            for i in range(sides):
                a=i*2*pi/sides
                sample.append(p+r*(1.+.082*sin(a*3.+j*.68))*(cos(a)*u+sin(a)*v))
        for j in range(len(path)-1):
            a,b=j*sides,(j+1)*sides
            for i in range(sides):
                k=(i+1)%sides
                tris.extend([(a+i,a+k,b+k),(a+i,b+k,b+i)])
        base=len(sample); sample.append(path[0])
        top=len(sample); sample.append(path[-1])
        for i in range(sides):
            k=(i+1)%sides
            tris.extend([(base,k,i),(top,(len(path)-1)*sides+i,(len(path)-1)*sides+k)])
        self.join(sample,tris,0)

    def leaf_cluster(self,centre,radii,phase,mat):
        # The thin irregular rings subdivide each branch crown rather than fill the entire tree with one shape.
        vertices=[]
        faces=[]
        n=9
        for j in range(1,6):
            theta=j*pi/6.
            for i in range(n):
                a=i*2*pi/n
                wave=1.+.18*sin(3*a+phase+j*.84)+.075*sin(5*a-phase)
                vertices.append(centre+Vector((radii[0]*sin(theta)*cos(a)*wave,radii[1]*sin(theta)*sin(a)*wave,
                                                radii[2]*cos(theta)*(.91+.13*sin(a+phase)))))
        top=len(vertices); vertices.append(centre+Vector((0.,0.,radii[2])))
        bottom=len(vertices); vertices.append(centre-Vector((0.,0.,radii[2]*.85)))
        for j in range(4):
            for i in range(n):
                k=(i+1)%n
                a,b=j*n,(j+1)*n
                faces.extend([(a+i,b+i,b+k),(a+i,b+k,a+k)])
        for i in range(n):
            k=(i+1)%n
            faces.extend([(top,i,k),(bottom,4*n+k,4*n+i)])
        self.join(vertices,faces,mat)

    def leaflet(self,c,length,width,declination,angle,mat):
        arm=Vector((cos(angle),sin(angle),declination)).normalized()
        side=Vector((-sin(angle),cos(angle),0.))
        ridge=Vector((0.,0.,.017*length))
        vertices=[c-.52*length*arm,c-.19*length*arm-width*.58*side,c+.05*length*arm+ridge,
                  c-.19*length*arm+width*.58*side,c+.27*length*arm-width*.41*side,
                  c+.55*length*arm,c+.24*length*arm+width*.42*side]
        self.join(vertices,[(0,1,2),(0,2,3),(1,4,2),(4,5,2),(2,5,6),(2,6,3)],mat)


def bend(a,b,c,d,steps):
    pts=[]
    for i in range(steps):
        t=i/(steps-1)
        pts.append(a*(1.-t)**3+b*3*(1.-t)**2*t+c*3*(1.-t)*t*t+d*t**3)
    return pts


def taper(r0,r1,steps):
    return [r0*(r1/r0)**(k/(steps-1)) for k in range(steps)]


def tree_shape(seed,wide,near):
    rng=random.Random(12579+seed*103)
    tree=Draft()
    lobe_material=1+seed%2
    offset=Vector((rng.uniform(-.12,.10),rng.uniform(-.10,.13),0.))
    r=.077+rng.uniform(.015,.038)
    foot=Vector((0.,0.,-.012))
    stem=bend(foot,offset*.17+Vector((0.,0.,.23)),offset*.9+Vector((0.,0.,.40)),
              offset+Vector((0.,0.,.84 if not wide else .73)),13)
    radii=taper(r,r*.13,len(stem))
    radii[0]*=1.24
    tree.stem(stem,radii,10)
    for i in range(4 if wide else 3):
        a=i*2*pi/4+rng.uniform(-.37,.34)
        axis=Vector((cos(a),sin(a),0.))
        soil=axis*r*rng.uniform(1.46,2.19)+Vector((0,0,-.016))
        root=bend(axis*r*.26+Vector((0.,0.,.031)),axis*r*.56+Vector((0.,0.,.013)),soil,soil,5)
        tree.stem(root,taper(r*.38,r*.062,5),7)
    angle=rng.random()*2*pi
    branches=(7 if wide else 6) if near else (6 if wide else 5)
    for j in range(branches):
        a=angle+j*2*pi/branches+rng.uniform(-.37,.35)
        axis=Vector((cos(a),sin(a),0.))
        plus=Vector((-sin(a),cos(a),0.))
        start=stem[5+j%4]
        reach=(.58 if wide else .48)*rng.uniform(.74,1.25)
        tip=offset*.83+reach*axis+Vector((0.,0.,rng.uniform(.65,.82)))
        path=bend(start,start+axis*.22+Vector((0.,0.,.013)),tip-Vector((0.,0.,.055)),tip,9)
        tree.stem(path,taper(r*rng.uniform(.36,.53),.012,9),8)
        for n in range(3 if near else 2):
            root=path[5+n]
            a1=plus*(-1 if n%2 else 1)*rng.uniform(.11,.24)
            end=root+a1+axis*rng.uniform(.10,.24)+Vector((0,0,rng.uniform(.04,.13)))
            twig=bend(root,root+axis*.083,end-Vector((0.,0.,.027)),end,5)
            tree.stem(twig,taper(.022,.003,5),6)
            clumps=(twig[-2],twig[-1]) if near else (twig[-1],)
            for q,c in enumerate(clumps):
                rr=rng.uniform(.125,.28)*(1.+.10*wide)
                c=c+axis*.036+plus*(q-.4)*.054
                radii=(rr*rng.uniform(.98,1.31),rr*rng.uniform(.86,1.22),
                       rng.uniform(.038,.077)*(1.05 if not wide else .84))
                tree.leaf_cluster(c,radii,a+j*.86,lobe_material+(q+n+j)%3)
                for leaf in range(20 if near else 7):
                    phi=leaf*2.39996+rng.uniform(-.31,.31)
                    zs=rng.uniform(-.45,.92)
                    horiz=(1.-zs*zs)**.5
                    sway=Vector((cos(phi)*radii[0]*horiz,sin(phi)*radii[1]*horiz,zs*radii[2]))
                    where=c+sway*rng.uniform(.84,1.22)
                    tree.leaflet(where,rng.uniform(.058,.106),rng.uniform(.023,.040),
                                 rng.uniform(-.37,.35),phi,rng.choice((2,3,3,4)))
    for j in range(5):
        a=angle+j*2*pi/5.
        centre=offset+Vector((.24*cos(a),.22*sin(a),.84+.035*rng.random()))
        tree.leaf_cluster(centre,(.27,.248,.084),a,lobe_material+1)
    zscale=max(p[2] for p in tree.points)
    xy_scale=max((p[0]**2+p[1]**2)**.5 for p in tree.points)
    tree.points=[(x/xy_scale,y/xy_scale,z/zscale) for x,y,z in tree.points]
    return tree


def shared_meshes(holder,near,count=12):
    forms=[]
    for n in range(count):
        shape=tree_shape(n,n<8,near)
        region="近景" if near else "背景"
        obj=mesh(holder,f"{region}分枝树冠形态 {n+1:02}",shape.points,shape.faces,MATERIAL,True)
        obj["canopy_source_class"]="branching_visual_reference"
        forms.append(obj.data)
    return forms
