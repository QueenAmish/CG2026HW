"""Reconstruct the rear elevation and carry verified details through the flank returns."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from build_exterior import sill, wall, window
from model_mesh import cuboid, eased_box, elliptical_arch, loft, prism, ring_segment, tube


def diamond(add,center,z,half,axis,plane,sign):
    motif=Polygon([(center-half,z),(center,z-half*.58),(center+half,z),(center,z+half*.58)])
    add("stone",prism(motif,-.03,.055,axis,plane,sign))
    add("trim",prism(motif.difference(motif.buffer(-.033)),-.004,.069,axis,plane,sign))


def north_opening(add,aperture,y,rear,kind):
    if kind=="door":
        window(add,aperture,"xz",y-.075,1,bars=5,horizontals=4)
        x0,z0,x1,z1=aperture.bounds
        add("stone",prism(box(x0-.09,z0-.082,x1+.09,z0+.016),-.037,.13,"xz",y,1))
        for x in (-.13,.13):
            add("trim",tube([(x,y-.036,z0+.94),(x,y+.012,z0+.987),(x,y+.012,z0+1.22),
                             (x,y-.036,z0+1.257)],.015,14),True)
    else:
        window(add,aperture,"xz",y-.19,1,bars=2 if kind=="slim" else 4,horizontals=4 if kind!="attic" else 2)
        x0,z0,x1,z1=aperture.bounds
        sill(add,"xz",y,1,x0,x1,z0)


def north_facade(builder,site,field):
    a,y=site["width"]/2,site["depth"]
    f1,f2,f3,f4=site["floors"]
    z0=f1-.30
    roof=site["eaves"]-.075
    primary=builder.sub("Exterior / North","北面中央三开间、后门和成组高窗", "photo_form_dimension_estimated")
    wing=builder.sub("Exterior / North","两翼拱窗及后侧转角 · 旧照补足", "historic_style_design")
    sources=[]
    for center in (-7.02,0.,7.02):
        for section,base,first_h,last_h in (("lower",f2,.31,3.045),("upper",f3,.32,2.69)):
            for shift,width in ((-1.58,.76),(0,1.64),(1.58,.76)):
                pos=center+shift
                door=section=="lower" and center==0 and shift==0
                bounds=(pos-(.94 if door else width/2), f2-.01 if door else base+first_h,
                        pos+(.94 if door else width/2),base+last_h)
                sources.append((box(*bounds),"door" if door else ("slim" if shift else "main")))
        for shift in (-.95,.95):
            sources.append((box(center+shift-.61,f4+.66,center+shift+.61,f4+1.45),"attic"))
    below=[]
    for x in (-16.0,-12.0,-7.02,7.02,12.0,16.0):
        grade=max(field.z_mapping((x+r,y+.085))[0] for r in (-.66,0,.66))
        bottom=max(f1+.77,grade+.275)
        if f2-.31>bottom+.31:
            below.append(box(x-.57,bottom,x+.57,f2-.31))
    center_section=box(-10.76,z0,10.76,roof).difference(unary_union([p for p,_ in sources]+below))
    wall(primary,center_section,"xz",y,1,.52,True)
    for p,k in sources:
        north_opening(primary,p,y,True,k)
    for x,lo,hi in ((-14.73,-a,-10.76),(14.73,10.76,a)):
        ar=[elliptical_arch(x,1.84,f2+.34,f2+2.24,.62,110),
            elliptical_arch(x,1.74,f3+.34,f3+2.06,.68,104)]
        high=[box(x+c-.65,f4+.61,x+c+.65,f4+1.55) for c in (-.88,.88)]
        cut=[p for p in below if lo<(p.bounds[0]+p.bounds[2])*.50<hi]
        face=box(lo,z0,hi,roof).difference(unary_union(ar+high+cut))
        wall(wing,face,"xz",y,1,.52,True)
        for p in ar+high+cut:
            north_opening(wing,p,y,False,"main")
        for base,rx,rz in ((f2+2.24,1.84,.62),(f3+2.06,1.74,.68)):
            for k in range(27):
                angle=k*math.pi/27
                v=ring_segment(x,base,rx,rz,.14,angle+.005,angle+math.pi/27-.004,5)
                wing("brick",prism(v,-.01,.063,"xz",y,1))
    for ap in below:
        if abs((ap.bounds[0]+ap.bounds[2])*.50)<10.76:
            north_opening(primary,ap,y,True,"slim")
    for x in (-a+.39,-10.67,-3.56,3.56,10.67,a-.39):
        primary("brick",eased_box(x-.236,y-.04,x+.236,y+.175,f1-.25,f4+1.97,.021))
        for z in (f2+.01,f3-.31,f4+1.67):
            primary("stone",eased_box(x-.292,y-.03,x+.292,y+.196,z,z+.102,.014))
        if abs(x)<4.1:
            # The entrance piers and rhombus plaques are visible in the 2016 north photograph.
            primary("brick",eased_box(x-.61,y-.03,x+.61,y+.37,f2-.05,f3+.32,.026))
            for dz in (f2-.08,f3+.11,f3+.27):
                primary("stone",eased_box(x-.63,y+.01,x+.63,y+.429,dz,dz+.107,.018))
            diamond(primary,x,f3-.02,.32,"xz",y+.365,1)
    z=f3-.295
    for center in (-7.02,0.,7.02):
        left,right=center-2.65,center+2.65
        primary("trim",prism(box(left,z-.09,right,z+.11),-.022,.113,"xz",y,1))
        primary("sash",prism(box(left+.03,z-.057,right-.03,z+.070),.108,.128,"xz",y,1))
        for cx in np.linspace(left+.18,right-.18,20):
            rose=Point(cx,z+.006).buffer(.061,quad_segs=14)
            primary("trim",prism(rose.difference(rose.buffer(-.014)),.126,.146,"xz",y,1))
            outline=ring_segment(cx,z+.006,.035,.035,.008,.23,math.pi-.23,14)
            primary("trim",prism(outline,.143,.156,"xz",y,1))
        sill(primary,"xz",y,1,left+.12,right-.12,z-.12)
    belt=builder.sub("Exterior / North","北面通长石勒脚与檐线", "photo_form_dimension_estimated")
    for z,h,pr in ((f2-.26,.15,.121),(f4-.17,.12,.108),(roof-.19,.125,.212)):
        belt("trim",prism(box(-a-.037,z,a+.037,z+h),-.043,pr,"xz",y,1))
    return len(sources),len(below)


def flanks(builder,site,field,flank_config):
    a,d=site["width"]/2,site["depth"]
    f1,f2,f3,f4=site["floors"]
    counts={}
    for side,sign in (("East",1),("West",-1)):
        x=sign*a
        row=flank_config[side]
        add=builder.sub("Exterior / "+side,row["label"],row["evidence"])
        holes=[]
        for slot in row["bays"]:
            y=d*slot["center_fraction"]
            width=slot["width_m"]
            for level,offset in enumerate((f2,f3,f4),2):
                chosen=slot["levels"][str(level)]
                if chosen=="blind":
                    continue
                if chosen=="arch":
                    panel=elliptical_arch(y,width/2,offset+.48,offset+2.06,.59,90)
                elif chosen=="paired":
                    pair=[box(y+t-width*.248,offset+.53,y+t+width*.248,offset+2.62) for t in (-width*.30,width*.30)]
                    holes.extend((v,level,False) for v in pair)
                    continue
                else:
                    panel=box(y-width*.38,offset+.62,y+width*.38,offset+(1.61 if level==4 else 2.56))
                holes.append((panel,level,chosen=="arch"))
            if not slot.get("base_opening",True):
                continue
            z=max(field.z_mapping((x+sign*.08,y+dy))[0] for dy in (-.57,0,.57))
            sill_z=max(f1+.79,z+.275)
            top=min(f2-.39,f1+2.59)
            if top-sill_z>.38:
                holes.append((box(y-.46,sill_z,y+.46,top),1,False))
        surface=box(0,f1-.30,d,site["eaves"]-.075).difference(unary_union([p for p,_,_ in holes]))
        wall(add,surface,"yz",x,sign,.52,True)
        for p,level,arch in holes:
            y0,z0,y1,z1=p.bounds
            window(add,p,"yz",x-sign*.163,sign,bars=3 if level in (2,3) else 2,horizontals=4 if level in (2,3) else 2)
            sill(add,"yz",x,sign,y0,y1,z0)
            if arch:
                for i in range(23):
                    start=i*math.pi/23
                    trim=ring_segment((y0+y1)/2,z1-.59,(y1-y0)/2,.59,.13,start+.004,start+math.pi/23-.004,5)
                    add("brick",prism(trim,-.035,.072,"yz",x,sign))
            else:
                head=box(y0-.069,z1-.012,y1+.069,z1+.101).difference(p)
                add("stone",prism(head,-.029,.095,"yz",x,sign))
        # End pilasters continue the evidence from the photographed north and south returns.
        for y in (0.34,d-.36):
            add("trim",prism(box(y-.095,f2-.05,y+.095,f4+1.78),-.03,.081,"yz",x,sign))
            for z in (f2-.14,f3-.30,f4+1.58):
                add("stone",prism(box(y-.242,z,y+.242,z+.108),-.03,.142,"yz",x,sign))
        for z,h,layer in ((f2-.26,.15,.123),(f4-.17,.12,.107),(site["eaves"]-.265,.125,.213)):
            add("trim",prism(box(0,z,d,z+h),-.033,layer,"yz",x,sign))
        counts[side]=len(holes)
    return counts


def north_steps(builder,site,field):
    d=site["depth"]
    f2=site["floors"][1]
    add=builder.sub("Exterior / North","后门踏步、石护边与转角压顶", "photo_form_dimension_estimated")
    step_count=13
    begin=d+.435
    length=3.64
    end=begin+length
    ref=field.z_mapping((0,end+.024))[0]
    width=4.47
    step_plans=[box(-width*.5,d-.021,width*.5,begin)]
    add("tread",prism(step_plans[0],ref-.33,f2))
    datum=ref-.55
    step_height=(f2-ref)/step_count
    for i in range(step_count):
        front=begin+i*length/step_count
        back=front+length/step_count
        z=f2-i*step_height
        step=box(-width/2,front,width/2,back)
        step_plans.append(step)
        add("stone",prism(step,datum,z-.025))
        add("tread",prism(step,z-.025,z))
        add("trim",tube([(-width/2,back-.009,z-.018),(width/2,back-.009,z-.018)],.012,14),True)
    for side in (-1,1):
        min_x,max_x=sorted((side*width/2,side*(width/2+.59)))
        stations=[]
        for t in np.linspace(0,1,73):
            iy=begin+length*t
            iz=f2+.43 - (f2-ref-.032)*t + .235*(1-t)**3 + .16*t**5
            stations.append((iy,iz))
        lower=[(d-.02,datum),(end+.11,datum),(end+.11,stations[-1][1]+.012)]
        outline=Polygon(lower+stations[::-1]+[(d-.02,f2+.64)])
        add("brick",prism(outline,min_x,max_x,"yz"))
        add("stone",loft([[(min_x-.041,y,z-.061),(max_x+.06,y,z-.061),
                           (max_x+.079,y,z+.033),(min_x-.059,y,z+.033)] for y,z in stations]),True)
        step_plans.append(box(min_x,d-.023,max_x,end+.11))
    return unary_union(step_plans),{"riser_count_design":step_count,"front_to_ground_m":f2-ref,"display_riser_m":step_height,
                                    "reconstructed_from":"2016北面照片的中央台阶和两侧曲边，级数和标高沿场地估算"}
