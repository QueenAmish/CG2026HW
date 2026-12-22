"""Build the South Campus north arch's stone components from its observed form."""

from math import cos, pi, sin
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import numpy as np

from blender_campus_environment import mat, mesh


STONE = [
    {"name":"北门牌坊 · 花岗岩柱身","hex":"#cbc5b8"},
    {"name":"北门牌坊 · 石构接缝","hex":"#a39d90"},
    {"name":"北门牌坊 · 线脚与切石","hex":"#d1cbbd"},
    {"name":"北门牌坊 · 题字石面","hex":"#d7d0c2"},
    {"name":"北门牌坊 · 雕饰表面","hex":"#bab3a5"},
    {"name":"北门牌坊 · 题字凹面","hex":"#9f998d"},
]
KEY="CAMPUS/R07/NORTH/PAIFANG"


class Draft:
    def __init__(self):
        self.v, self.f = [], []

    def rings(self, rings, color, close=True):
        if not rings:
            return
        start=len(self.v)
        self.v.extend([q for r in rings for q in r])
        n=len(rings[0])
        for k in range(len(rings)-1):
            a=start+k*n
            b=a+n
            for j in range(n):
                s=(j+1)%n
                self.f.extend([[a+j,a+s,b+s,color],[a+j,b+s,b+j,color]])
        if close:
            end=start+(len(rings)-1)*n
            for j in range(1,n-1):
                self.f.extend([[start,start+j+1,start+j,color],[end,end+j,end+j+1,color]])

    def block(self, u, v, lower, upper, width, depth, color=0, bevel=.022):
        c=min(bevel,.12*min(width,depth,upper-lower))
        if upper<=lower:
            raise ValueError("石材分段标高倒置")

        def loop(z,t):
            w,d=width/2-t,depth/2-t
            cut=min(c,.3*min(w,d))
            xy=[(-w+cut,-d),(w-cut,-d),(w,-d+cut),(w,d-cut),
                (w-cut,d),(-w+cut,d),(-w,d-cut),(-w,-d+cut)]
            return [(x+u,y+v,z) for x,y in xy]

        self.rings([loop(lower,c*.68),loop(lower+c,0),
                    loop(upper-c,0),loop(upper,c*.68)],color)

    def portrait(self, profile, a, b, color=4):
        # Polygon lives in its own vertical X/Z plane. Thickness is along the
        # two rows of pillars, so the scroll and wing can be edited as solids.
        raw=[tuple(t) for t in profile]
        if sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(raw,raw[1:]+raw[:1]))<0:
            raw.reverse()
        start=len(self.v)
        n=len(raw)
        self.v.extend([(x,a,z) for x,z in raw]+[(x,b,z) for x,z in raw])
        loop=[Vector((x,z,0.)) for x,z in raw]
        part={tuple(p):i for i,p in enumerate(loop)}
        for tri in tessellate_polygon([loop]):
            ids=[part[tuple(q)] for q in tri]
            self.f.extend([[*(i+start for i in ids),color],[*(i+start+n for i in reversed(ids)),color]])
        for j in range(n):
            k=(j+1)%n
            self.f.extend([[start+j,start+n+j,start+n+k,color],[start+j,start+n+k,start+k,color]])

    def cord(self, path, radius, color=4, resolution=8):
        rings=[]
        for i,p in enumerate(path):
            p=Vector(p)
            t=Vector(path[min(i+1,len(path)-1)])-Vector(path[max(i-1,0)])
            if t.length<1e-7:
                return
            t.normalize()
            a=Vector((0.,1.,0.))
            b=a.cross(t).normalized()
            rings.append([tuple(p+radius*(a*cos(2*pi*j/resolution)+b*sin(2*pi*j/resolution)))
                          for j in range(resolution)])
        self.rings(rings,color)


class Arch:
    def __init__(self, group, config):
        self.group, self.cfg=group,config
        axis=np.array(config["across_east"],dtype=float)
        axis/=np.linalg.norm(axis)
        self.basis=np.column_stack((axis,[-axis[1],axis[0]]))
        self.origin=np.array(config["photo_constrained_gate_center_xy_m"],dtype=float)
        self.base=float(config["arch_footing_display_z_m"])
        self.record={}

    def world(self,p):
        xy=np.asarray(p[:2]) @ self.basis.T + self.origin
        return [float(xy[0]),float(xy[1]),float(p[2]+self.base)]

    def add(self,code,label,draft,smooth=False):
        obj=mesh(self.group,label,[self.world(p) for p in draft.v],draft.f,STONE,smooth)
        obj["component_id"]=KEY+"/"+code
        obj["feature_id"]=KEY+"/"+code
        obj["geometry_revision"]="M3-R07-NORTH-ARCH-01"
        obj["display_state"]="photo_estimated"
        obj["source_ids_json"]='["NORTH-FRONT-2026","NORTH-FRONT-2021","NORTH-REAR-2021"]'
        self.record[code]=obj.name
        return obj

    def post(self,u,v,width,head,i,side):
        pillar=Draft()
        # Stone block courses, a sunk solid core at the bed joints, and a
        # separate moulded capital below the carved lotus-bud finial.
        footing=self.cfg["photo_envelope_m"][0]-2*abs(u) if i in (0,5) else width+.26
        pillar.block(u,v,-.12,.16,footing,width+.25,2,.027)
        top=head-1.07
        shaft=top-.74
        levels=[.095,1.35,2.65,4.05,5.28,6.66,shaft]
        pillar.block(u,v,.04,shaft,width-.095,width-.093,1,.017)
        for k,(z0,z1) in enumerate(zip(levels[:-1],levels[1:],strict=True)):
            w=width-(.063*k/(len(levels)-2))
            pillar.block(u,v,z0+.006,z1-.006,w,w+.025,0,.023)
        pillar.block(u,v,shaft-.018,top-.30,width-.032,width+.138,4,.016)
        for a,b,w,code in ((top-.32,top-.20,width+.13,2),(top-.20,top-.115,width+.21,0),
                          (top-.115,top,width+.12,2)):
            pillar.block(u,v,a,b,w,w+.11,code,.020)
        post=self.add(f"{side}/P{i+1:02}/shaft",f"北门牌坊 · {side}第{i+1}柱 石础与分段柱身",pillar)
        post["role"]="stone_post"
        fin=Draft()
        rim=[(0.,.34),(.065,.39),(.134,.47),(.27,.53),(.403,.50),(.553,.414),
             (.671,.325),(.749,.308),(.851,.264),(.95,.186),(1.,.011)]
        spans=[]
        for t,r in rim:
            step=[]
            for n in range(56):
                a=2*pi*n/56.
                r0=width*r*(.89+(.10*(sin(pi*t)**.75)+.029)*cos(8*a))
                step.append((u+r0*cos(a),v+r0*sin(a),top+t*1.07))
            spans.append(step)
        fin.rings(spans,2)
        self.add(f"{side}/P{i+1:02}/bud",f"北门牌坊 · {side}第{i+1}柱 莲瓣柱顶",fin,True)

        decor=Draft()
        outward=1 if v>0 else -1
        face=v+outward*(width+.14)/2
        for n in range(8):
            x=u+width*(-.408+.115*n)
            line=[(x+.034*sin(2*pi*t/9),face+outward*.014,shaft+.26*(t/9)) for t in range(10)]
            decor.cord(line,.022,2,6)
        if i in (2,3):
            z=top-.99
            # Petalled stone/metal rosette seen below the decorated capital.
            points=[]
            for k in range(65):
                a=2*pi*k/64.
                r=.12+.026*cos(8*a)
                points.append((u+r*cos(a),v+outward*width*.49,z+r*sin(a)))
            decor.cord(points,.023,4,8)
        for sign in (-1,1):
            if (i==0 and sign<0) or (i==5 and sign>0):
                continue
            s=u+sign*(width*.39)
            curve=[(s+sign*a,top+z) for a,z in [(0.,-.36),(.30,-.42),(.55,-.31),(.78,-.15),
                (.84,.04),(.75,.075),(.62,-.019),(.47,-.041),(.37,-.15),(.22,-.12),(0.,-.16)]]
            decor.portrait(curve,v-.367,v+.367,4)
        self.add(f"{side}/P{i+1:02}/carved",f"北门牌坊 · {side}第{i+1}柱 花纹与卷翅",decor)

    def buttress(self,u,v,width,i,side):
        # Carved voluted stone foot blocks visible at the plinth fronts.
        outward=1 if v>0 else -1
        body=Draft()
        scale=1. if i in (2,3) else .73
        foot_v=v+outward*(width*.52+.57*scale)
        body.block(u,foot_v,-.065,.162*scale,.76*scale,.84*scale,2,.031)
        body.block(u,foot_v,.16*scale,.32*scale,.67*scale,.79*scale,0,.027)
        outline=[(-.28,.28),(.28,.28),(.28,.56),(.20,.76),(.16,.982),(.16,1.40),(.10,1.65),
                 (.06,1.78),(-.11,1.78),(-.12,1.68),(-.20,1.55),(-.19,1.30),
                 (-.13,1.04),(-.19,.88),(-.27,.69)]
        profile=[(u+x*scale,z*scale) for x,z in outline]
        ym,yp=sorted([v+outward*width*.43,foot_v+outward*.29*scale])
        body.portrait(profile,ym,yp,2)
        face=foot_v+outward*.306*scale
        for height in (.73,1.18):
            sweep=[]
            for j in range(47):
                t=j/46.
                angle=10.4*t
                r=(.032+.121*t)*scale
                sweep.append((u+r*cos(angle),face,scale*height+r*sin(angle)))
            body.cord(sweep,.018*scale,4,7)
        self.add(f"{side}/P{i+1:02}/foot-scroll",f"北门牌坊 · {side}第{i+1}柱 卷纹夹柱石",body)

    def lintel(self,u0,u1,w0,w1,v,i,side):
        lo=u0+w0*.42
        hi=u1-w1*.42
        u=(lo+hi)/2
        width=hi-lo
        height=[7.87,8.24,8.55,8.24,7.87][i]
        bottom=[5.25,5.51,5.64,5.51,5.25][i]
        beams=Draft()
        beams.block(u,v,bottom,bottom+.38,width,.95,0,.031)
        beams.block(u,v,bottom+.38,height-.29,width,.825,0,.022)
        beams.block(u,v,height-.29,height,width+.07,.98,2,.034)
        front=v+.422
        back=v-.422
        profile=[(lo+.09,bottom+.465),(lo+.20,bottom+.465),(lo+.30,bottom+.58),(hi-.30,bottom+.58),
                 (hi-.20,bottom+.465),(hi-.09,bottom+.465),(hi-.09,height-.43),(lo+.09,height-.43)]
        beams.portrait(profile,front-.028,front+.025,3)
        beams.portrait(profile,back-.026,back+.025,3)
        self.add(f"{side}/span{i+1}/lintel",f"北门牌坊 · {side}开间{i+1} 叠石横额",beams)
        corners=Draft()
        for u,sign in ((lo,1),(hi,-1)):
            branch=[(u+sign*x,bottom+z) for x,z in [(0.,.029),(.92,.029),(.83,-.077),(.72,-.144),(.66,-.305),
                        (.49,-.313),(.44,-.445),(.30,-.461),(.25,-.54),(0.,-.60)]]
            corners.portrait(branch,v-.41,v+.41,4)
            for off in (-1,1):
                for x,z in ((.29,-.22),(.58,-.12)):
                    points=[(u+sign*(x+(.019+.112*t)*cos(9.0*t)),v+off*.424,
                             bottom+z+(.019+.083*t)*sin(9.0*t)) for t in np.linspace(0.,1.,35)]
                    corners.cord(points,.016,2,7)
        self.add(f"{side}/span{i+1}/brackets",f"北门牌坊 · {side}开间{i+1} 卷草雀替",corners)

    def lettering(self,v,side,body):
        sign=1 if v>0 else -1
        slab=Draft()
        y=v+sign*.507
        slab.block(0.,y,6.535,8.138,4.92,.126,3,.018)
        plate=self.add(f"{side}/inscription",f"北门牌坊 · {side}凹刻题额",slab)
        cut=font_cutter(self,body[::-1],sign,y+sign*.069,7.337,4.36,
                        .685 if sign>0 else .58)
        cutter_mesh=bpy.data.meshes.new(f"北门牌坊 · {side}刻字刀型")
        cutter_mesh.from_pydata(*cut)
        cutter_mesh.materials.append(mat(STONE[5]))
        cutter=bpy.data.objects.new(cutter_mesh.name,cutter_mesh)
        self.group.objects.link(cutter)
        mod=plate.modifiers.new("凹刻", "BOOLEAN")
        mod.operation,mod.solver,mod.object="DIFFERENCE","EXACT",cutter
        mod.material_mode="TRANSFER"
        plate.modifiers.new("保存三角网","TRIANGULATE")
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        geometry=bpy.data.meshes.new_from_object(plate.evaluated_get(deps),depsgraph=deps)
        if len(geometry.polygons)<150:
            raise ValueError("石材题额未形成可保存的凹刻网格")
        plate.modifiers.clear()
        plate.data=geometry
        plate["display_state"]="documented_text_kaishu_geometry"
        plate["reading_order"]=body
        bpy.data.objects.remove(cutter,do_unlink=True)

    def build(self):
        u=self.cfg["column_axes_m"]
        widths=self.cfg["column_body_widths_m"]
        heights=self.cfg["column_finial_heights_m"]
        south,north=self.cfg["front_and_rear_column_centers_m"]
        for y,side in ((south,"校内一面"),(north,"珠江一面")):
            for i,(x,w,h) in enumerate(zip(u,widths,heights,strict=True)):
                self.post(x,y,w,h,i,side)
                self.buttress(x,y,w,i,side)
            for i in range(len(u)-1):
                self.lintel(u[i],u[i+1],widths[i],widths[i+1],y,i,side)
            phrase=self.cfg["front_inscription_reading_order" if y>0 else "rear_inscription_reading_order"]
            self.lettering(y,side,phrase)
        ties=Draft()
        for i,(x,w) in enumerate(zip(u,widths,strict=True)):
            h=5.62 if i in (2,3) else 5.51
            ties.block(x,0.,h-.16,h+.39,w*.79,north-south,0,.025)
            ties.block(x,0.,h+.39,h+.53,w*.91,north-south,2,.024)
        self.add("row-ties","北门牌坊 · 两排石柱横向连接梁",ties)
        return self.record


def font_cutter(arch,text,sign,face,z0,width,height):
    source=Path("C:/Windows/Fonts/simkai.ttf")
    if not source.is_file():
        raise FileNotFoundError(source)
    font=bpy.data.fonts.load(str(source),check_existing=True)
    fontdata=bpy.data.curves.new("北门题额字形","FONT")
    fontdata.font=font
    fontdata.body=text
    fontdata.size=1.
    fontdata.extrude=.025
    fontdata.resolution_u=11
    temp=bpy.data.objects.new("北门题额字形临时对象",fontdata)
    arch.group.objects.link(temp)
    bpy.context.view_layer.update()
    evaluated=temp.evaluated_get(bpy.context.evaluated_depsgraph_get())
    local=evaluated.to_mesh()
    points=np.array([tuple(v.co) for v in local.vertices])
    center=(points.max(axis=0)+points.min(axis=0))/2
    extent=points.max(axis=0)-points.min(axis=0)
    points-=center
    vertices=[arch.world((-sign*x*width/extent[0],face+sign*d,z0+h*height/extent[1])) for x,h,d in points]
    faces=[list(p.vertices) for p in local.polygons]
    evaluated.to_mesh_clear()
    bpy.data.objects.remove(temp,do_unlink=True)
    return vertices,[],faces
