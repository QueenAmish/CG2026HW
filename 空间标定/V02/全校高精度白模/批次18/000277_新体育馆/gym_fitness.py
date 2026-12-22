"""B1 gym equipment shaped from the 369 opening photograph."""
from __future__ import annotations

import math

from mathutils import Vector

from gym_mesh import Solid, line_at

FRAME, DARK, STEEL, SHELL, DISPLAY, RUBBER, WARM = range(7)
MATERIALS = ("trim","structure","metal","plinth","screen","seat_temp","floor")
SOURCE = ("GYM369-ROOMS","GYM369-B1-FITOUT-R02")


def eased_box(mesh, lo, hi, chamfer, material):
    """A closed body with octagonal plan and milled rim returns."""
    x0,y0,z0=lo
    x1,y1,z1=hi
    corner=min(chamfer,(x1-x0)*.34,(y1-y0)*.34)
    bevel=min(chamfer*.45,(z1-z0)*.245)
    profiles=[]
    for inset,z in ((bevel,z0),(0.,z0+bevel),(0.,z1-bevel),(bevel,z1)):
        a,b,c,d=x0+inset,y0+inset,x1-inset,y1-inset
        step=max(.006,corner-inset*.46)
        profiles.extend([(a+step,b,z),(c-step,b,z),(c,b+step,z),(c,d-step,z),
                         (c-step,d,z),(a+step,d,z),(a,d-step,z),(a,b+step,z)])
    faces=[tuple(reversed(range(8))),tuple(range(24,32))]
    for j in range(3):
        off=j*8
        faces.extend((off+i,off+(i+1)%8,off+(i+1)%8+8,off+i+8) for i in range(8))
    mesh.append(profiles,faces,material)


def tube(mesh, start, end, width, height, material):
    """Rectangular section for welded frames and the bent press arms."""
    a,b=Vector(start),Vector(end)
    direction=(b-a).normalized()
    across=direction.cross(Vector((0,0,1)))
    if across.length<.1:
        across=direction.cross(Vector((0,1,0)))
    across.normalize()
    side=across*width*.5
    top=direction.cross(across).normalized()*height*.5
    profile=[-side-top,side-top,side+top,-side+top]
    mesh.append([tuple(p+q) for p in (a,b) for q in profile],
                [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)


def chair(mesh, x,y,z, wide=.42, recline=.12):
    tube(mesh,(x,y,z-.365),(x,y,z-.038),.087,.087,STEEL)
    eased_box(mesh,(x-wide/2,y-.217,z),(x+wide/2,y+.216,z+.078),.075,RUBBER)
    tube(mesh,(x,y+.164,z-.088),(x,y+.228+recline,z+.660),.081,.059,STEEL)
    # Two real side shells and a rounded octagonal back pad, tilted away from the occupant.
    a=[(x-wide*.51,y+.194,z+.133),(x+wide*.51,y+.194,z+.133),
       (x+wide*.51,y+.270+recline,z+.657),(x+wide*.33,y+.281+recline,z+.735),
       (x-wide*.33,y+.281+recline,z+.735),(x-wide*.51,y+.270+recline,z+.657)]
    b=[(u,v+.060,h+.008) for u,v,h in a]
    shell=[tuple(reversed(range(6))),tuple(range(6,12))]
    shell.extend((i,(i+1)%6,(i+1)%6+6,i+6) for i in range(6))
    mesh.append(a+b,shell,DARK)
    for sgn in [-1,1]:
        mesh.bar((x+sgn*wide*.43,y-.145,z+.073),(x+sgn*wide*.43,y+.145,z+.073),.012,7,RUBBER)
    for i in range(3):
        zz=z-.094-.056*i
        mesh.bar((x-.039,y-.047,zz),(x+.038,y-.047,zz),.011,7,DARK)


def running_deck():
    mesh=Solid()
    # Four separate pads touch the floor. The cable/motor chassis leaves the rear roller visible.
    for sx in (-1,1):
        eased_box(mesh,(sx*.333-.101,-.99,0),(sx*.333+.101,-.779,.102),.054,DARK)
        eased_box(mesh,(sx*.333-.11,.68,0),(sx*.333+.11,.911,.11),.050,DARK)
        x=sx*.398
        eased_box(mesh,(x-.092,-1.102,.069),(x+.092,.959,.264),.082,SHELL)
        eased_box(mesh,(x-.078,-.968,.256),(x+.078,.684,.290),.021,DARK)
        for j in range(11):
            y=-.905+j*.143
            mesh.box(x-.06,y-.009,.291,x+.06,y+.013,.302,RUBBER)
        eased_box(mesh,(x-.089,-1.097,.112),(x+.087,-.895,.221),.047,RUBBER)
    eased_box(mesh,(-.322,-.840,.122),(.322,.679,.221),.046,STEEL)
    eased_box(mesh,(-.439,.672,.177),(.439,1.114,.398),.115,SHELL)
    for j in range(9):
        x=-.265+j*.066
        mesh.box(x-.017,.892,.399,x+.016,1.044,.407,DARK)
    for y,z,r in [(-.925,.232,.064),(.694,.245,.066)]:
        mesh.bar((-.349,y,z),(.349,y,z),r,20,STEEL)
        mesh.bar((-.392,y,z),(.392,y,z),.023,12,DARK)
        for x in (-.375,.375):
            mesh.bar((x-.03,y,z),(x+.03,y,z),.038,12,STEEL)
    # The upper span, roll-over ends and lower return form one editable belt loop.
    contour=[]
    for axis_y,axis_z,a0,a1 in [(.694,.245,0.,math.pi),(-.925,.232,math.pi,2*math.pi)]:
        for i in range(17):
            t=a0+(a1-a0)*i/16
            contour.append((axis_y+.074*math.sin(t),axis_z+.074*math.cos(t),
                            axis_y+.068*math.sin(t),axis_z+.068*math.cos(t)))
    n=len(contour)
    vertices=[]
    for x in (-.299,.299):
        vertices.extend((x,q[0],q[1]) for q in contour)
        vertices.extend((x,q[2],q[3]) for q in contour)
    for i in range(n):
        j=(i+1)%n
        mesh.append([vertices[k] for k in (i,j,j+2*n,i+2*n)],[(0,1,2,3)],DARK)
        mesh.append([vertices[k] for k in (i+3*n,j+3*n,j+n,i+n)],[(0,1,2,3)],DARK)
        mesh.append([vertices[k] for k in (i+n,j+n,j,i)],[(0,1,2,3)],DARK)
        mesh.append([vertices[k] for k in (i+2*n,j+2*n,j+3*n,i+3*n)],[(0,1,2,3)],DARK)
    for i in range(24):
        t=i/23
        y=-.896+1.51*t
        h=.306+.013*t
        mesh.bar((-.295,y,h),(.295,y,h),.0038,6,RUBBER)
    for sign in (-1,1):
        x=sign*.394
        tube(mesh,(x,.743,.265),(x*.98,.713,.783),.098,.106,FRAME)
        tube(mesh,(x*.98,.713,.783),(x*.96,.534,1.225),.088,.112,FRAME)
        tube(mesh,(x*.96,.534,1.225),(x*.96,.458,1.247),.073,.077,SHELL)
        mesh.bar((x*.96,.513,1.246),(x*.98,.204,1.231),.044,14,DARK)
        mesh.bar((x*.98,.204,1.231),(x*.94,-.123,1.195),.038,14,DARK)
        mesh.bar((x*.94,-.123,1.195),(x*.91,-.217,1.174),.035,14,RUBBER)
        mesh.bar((x*.85,.320,1.273),(x*.48,.254,1.239),.021,10,STEEL)
    tube(mesh,(-.384,.446,1.217),(.384,.446,1.217),.069,.076,DARK)
    # Tilting control housing toward the runner gives the screen and button panel actual profiles.
    outline=[(-.34,.353,1.276),(.34,.353,1.276),(.383,.420,1.325),(.370,.708,1.548),
             (.296,.756,1.589),(-.296,.756,1.589),(-.370,.708,1.548),(-.383,.420,1.325)]
    mesh.append(outline+[(x,y+.035,z-.058) for x,y,z in outline],
                [tuple(range(8)),tuple(range(15,7,-1))]+
                [(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],SHELL)
    screen=[(-.245,.497,1.396),(.245,.497,1.396),(.235,.706,1.562),(-.235,.706,1.562)]
    mesh.append(screen+[(x,y-.008,z+.013) for x,y,z in screen],
                 [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],DISPLAY)
    for i in range(6):
        x=(i-2.5)*.073
        mesh.bar((x-.019,.427,1.352),(x+.019,.427,1.352),.013,9,DARK)
    for x in (-.301,.301):
        mesh.ring((x,.458,1.380),.043,.008,"xy",14,STEEL)
    return mesh


def shield(mesh, x,y,z, width=.54, height=1.57):
    """Weight stack housing with a visible dark recess and pin at the working side."""
    eased_box(mesh,(x-width/2,y-.341,z+.122),(x+width/2,y+.343,z+height+.129),.124,SHELL)
    eased_box(mesh,(x-width*.356,y-.371,z+.305),(x+width*.356,y-.336,z+height-.041),.071,DARK)
    eased_box(mesh,(x-width*.264,y-.387,z+height-.317),(x+width*.264,y-.369,z+height-.139),.031,DISPLAY)
    for i in range(9):
        zz=z+.393+i*.070
        mesh.box(x-width*.287,y-.394,zz,x+width*.287,y-.373,zz+.019,STEEL)
    mesh.bar((x+.008,y-.431,z+.478),(x+.008,y-.390,z+.478),.017,10,WARM)
    for side in [-1,1]:
        mesh.bar((x+side*width*.319,y-.345,z+.194),(x+side*width*.319,y-.345,z+height+.044),.015,9,STEEL)
    eased_box(mesh,(x-width*.61,y-.391,z),(x+width*.61,y+.406,z+.105),.081,DARK)


def press_machine(variant):
    mesh=Solid()
    for x in (-.704,.703):
        eased_box(mesh,(x-.102,-1.019,0),(x+.102,-.741,.100),.059,DARK)
        eased_box(mesh,(x-.114,.631,0),(x+.114,.944,.112),.065,DARK)
        tube(mesh,(x,-1.002,.130),(x,.921,.130),.111,.127,WARM)
        tube(mesh,(x,.639,.126),(x,.476,1.964+variant*.055),.146,.119,WARM)
        tube(mesh,(x,-.893,.178),(x*.82,.453,1.691),.096,.124,WARM)
        tube(mesh,(x*.92,.702,.138),(x*.94,.750,1.355),.071,.091,DARK)
    tube(mesh,(-.70,.679,.148),(.70,.679,.148),.12,.12,WARM)
    tube(mesh,(-.70,.442,1.999+variant*.055),(.70,.442,1.999+variant*.055),.124,.115,WARM)
    tube(mesh,(-.69,-.684,.126),(.69,-.684,.126),.113,.112,WARM)
    shield(mesh,.505,.683,0,.500,1.55)
    shield(mesh,-.479,.704,0,.327,1.40)
    for x in (-.672,.672):
        p=(x,.283,1.696+variant*.049)
        q=(x*.86,-.508,1.588+variant*.071)
        r=(x*.82,-.840,1.236+variant*.057)
        for a,b in ((p,q),(q,r)):
            tube(mesh,a,b,.103,.148,WARM)
        mesh.bar((x-.084,p[1],p[2]),(x+.093,p[1],p[2]),.104,16,DARK)
        mesh.bar((x-.101,p[1],p[2]),(x+.112,p[1],p[2]),.057,12,STEEL)
        mesh.bar(r,(x*.47,r[1]-.19,r[2]+.043),.040,14,RUBBER)
        mesh.bar((x*.47,r[1]-.19,r[2]+.043),(x*.45,r[1]-.185,r[2]+.197),.036,14,DARK)
        tube(mesh,(x,.620,.948),(x*.83,-.166,1.331),.069,.098,WARM)
        mesh.bar((x,.617,1.50),(x*.906,-.335,1.595),.018,8,STEEL)
        for offset in (.02,.104,.192,.278):
            cx=x*(.86+offset*.07)
            mesh.bar((cx-.036,-.503-offset,1.578-offset*.576),
                     (cx+.036,-.503-offset,1.578-offset*.576),.015,8,DARK)
    tube(mesh,(-.060,-.684,.127),(-.060,-.150,.127),.233,.103,WARM)
    chair(mesh,-.060,-.482,.448,.442,.117 if not variant else .176)
    for x in (-.29,.29):
        tube(mesh,(x,-.695,.142),(x,-1.016,.159),.119,.086,STEEL)
        eased_box(mesh,(x-.129,-1.089,.130),(x+.129,-.844,.199),.034,DARK)
        for i in range(6):
            y=-1.071+i*.034
            mesh.box(x-.102,y,.201,x+.102,y+.010,.209,RUBBER)
    return mesh


def selector_machine(variant):
    mesh=Solid()
    for x in (-.487,.493):
        eased_box(mesh,(x-.110,-.891,0),(x+.110,-.636,.107),.047,DARK)
        eased_box(mesh,(x-.104,.647,0),(x+.103,.875,.111),.047,DARK)
        tube(mesh,(x,-.831,.119),(x,.768,.119),.091,.093,FRAME)
        tube(mesh,(x,.585,.124),(x*.936,.541,1.753+variant*.04),.081,.102,FRAME)
    shield(mesh,.207,.392,0,.707,1.665+variant*.038)
    tube(mesh,(-.495,.528,1.728+variant*.037),(.503,.528,1.728+variant*.037),.069,.089,FRAME)
    tube(mesh,(-.49,-.367,.122),(.490,-.367,.122),.129,.097,FRAME)
    chair(mesh,-.085,-.354,.456,.428,.072+variant*.024)
    if variant%2:
        mesh.bar((-.510,-.693,.631),(.360,-.693,.631),.030,12,STEEL)
        for x in (-.359,.198):
            mesh.bar((x-.098,-.693,.631),(x+.098,-.693,.631),.106,15,RUBBER)
        for x in (-.50,.381):
            tube(mesh,(x,-.695,.627),(x*.84,-.265,.236),.065,.093,FRAME)
            mesh.bar((x-.041,-.47,1.192),(x+.044,-.47,1.192),.045,12,DARK)
    else:
        for sign in (-1,1):
            x=sign*.517
            tube(mesh,(x,.347,1.520),(x,.060,1.216),.079,.091,FRAME)
            tube(mesh,(x,.060,1.216),(x,-.575,1.109),.080,.105,FRAME)
            mesh.bar((x,-.574,1.111),(x*.63,-.670,1.112),.039,12,DARK)
            mesh.bar((x*.63,-.667,1.112),(x*.63,-.667,1.322),.034,12,RUBBER)
            mesh.bar((x-.065,.344,1.519),(x+.067,.344,1.519),.077,13,STEEL)
    return mesh


def add_item(model, component, title, template, position, angle, hardware, number):
    c,s=math.cos(angle),math.sin(angle)
    moved=Solid()
    moved.vertices=[(position[0]+x*c-y*s,position[1]+x*s+y*c,position[2]+z)
                    for x,y,z in template.vertices]
    moved.faces=list(template.faces)
    moved.indices=list(template.indices)
    model.create(component,title,"equipment","B1_FURN",moved,MATERIALS,"photo_estimated",
                 list(SOURCE),room="B1-GYM",
                 tags={"fitness_type":hardware,"fitness_instance":number,"local_floor_z_m":position[2]})


def build_fitness(model, r, floor):
    x0,y0,x1,y1=r["rect"]
    running=running_deck()
    for i in range(6):
        pos=(x0+1.75,y0+3.45+i*2.70,floor)
        add_item(model,f"369-B1-GYM-treadmill-{i+1:02}",f"左墙第 {i+1} 台商用跑步机",running,pos,
                 math.pi/2,"treadmill",i+1)
    for i,(x,y,angle) in enumerate([(25.85,-6.75,-.41),(25.47,-2.29,-.15),(25.68,2.18,.11)]):
        ident="369-B1-GYM-fitout" if not i else f"369-B1-GYM-articulated-{i+1:02}"
        add_item(model,ident,f"中央第 {i+1} 台折臂组合力量机",press_machine(i), (x,y,floor),angle,
                 "articulated_strength",i+1)
    for i,y in enumerate((-6.9,-2.82,1.28,5.34,9.39)):
        x=x1-1.72-(.27 if i%2 else 0)
        add_item(model,f"369-B1-GYM-shrouded-{i+1:02}",f"右侧第 {i+1} 台带护罩单项力量机",
                 selector_machine(i),(x,y,floor),-math.pi/2+.08*(i%2),"guarded_strength",i+1)

