"""Editable masonry, component openings, the north canopy and iron balcony."""

import math

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from rong_common import (ANNEX, ANNEX_ROOF, EAVE, ENTRY_HALF, ENTRY_Z, FLOORS, WALL_THICKNESS,
                         XE, XW, YN, YS, cuboid, eased_box, elliptical_arch, loft, polygons,
                         prism, relief_bricks, ring_segment, sphere, tube, turned)

NORTH=("RG-NW26","RG-NORTH21","RG-GATE21")
WEST=("RG-NW26","RG-WEST10","RG-WEST11")
OTHER=("RG-FOUND","RG-WGB","RG-AIR")
ENTRY=elliptical_arch(0,ENTRY_HALF,ENTRY_Z-.009,14.61,.935)
ANNEX_ARCHES=(-14.22,-11.43,-8.58,-5.78,-2.78)
BALCONY_Y=(-13.94,-10.56)


def plane(axis,at,out):
    if axis=="xz":
        return lambda a,b,d=0.: (a,at+d*out,b)
    return lambda a,b,d=0.: (at+d*out,a,b)


def outward_profile(add,mat,shape,axis,at,out,d0,d1):
    if shape.area>1e-9:
        add(mat,prism(shape,d0,d1,axis,at,out))


def offset_box(add,mat,bounds,axis,at,out,d0,d1):
    outward_profile(add,mat,box(*bounds),axis,at,out,d0,d1)


def window(model,key,ap,axis,face,out,refs,state,ornate=False,grille=False):
    x,z,l,u=ap.bounds
    pane=ap.buffer(-.056,join_style=2)
    group=model.group(key,"window",refs,state=state,walk="obstacle")
    profile=lambda m,geom,a,b: outward_profile(group,m,geom,axis,face,out,a,b)
    profile("stone",ap.buffer(.126,join_style=2).difference(ap),-.134,.083)
    profile("frame",ap.difference(pane),-.159,-.043)
    profile("frame",ap.difference(ap.buffer(-.028,join_style=2)),-.405,-.366)
    profile("frost" if grille else "glass",pane,-.162,-.139)
    profile("stone_light",box(x-.18,z-.091,l+.18,z-.021),-.123,.182)
    if grille:
        for ax in np.arange(x+.09,l-.011,.118):
            profile("metal",box(ax,z+.035,ax+.014,u-.033).intersection(ap),-.028,-.003)
        for ax in (z+.095,u-.095):
            profile("metal",box(x+.019,ax,l-.019,ax+.017).intersection(ap),-.028,-.003)
        return
    bars=[(x+l)*.5] if l-x<1.76 else [x+(l-x)/3.,x+2*(l-x)/3.]
    for a in bars:
        profile("frame",box(a-.023,z+.022,a+.023,u-.008).intersection(ap),-.142,-.065)
        profile("frame",box(a-.012,z+.022,a+.012,u-.008).intersection(ap),-.196,-.153)
    for a in (z+(u-z)*.28,z+(u-z)*.70) if ornate else (z+(u-z)*.64,):
        profile("frame",box(x+.021,a,l-.021,a+.043).intersection(ap),-.143,-.065)
        profile("frame",box(x+.021,a+.006,l-.021,a+.037).intersection(ap),-.198,-.151)
    if ornate:
        r=min(.38,(l-x)*.22)
        for a in np.linspace(x+(l-x)*.22,x+(l-x)*.78,3):
            point=plane(axis,face,out)
            for phi in np.linspace(0.,2*math.pi,4,endpoint=False):
                xx=a+.072*math.cos(phi)
                zz=z+.285+.075*math.sin(phi)
                curve=[point(xx+math.cos(t)*r*.27,zz+math.sin(t)*r*.27,-.046)
                       for t in np.linspace(0.,math.tau,17)]
                group("metal",tube(curve,.0105,7),True)


def facade(model,key,axis,at,out,start,stop,zmin,zmax,items,refs,state,course=.117):
    cuts=unary_union([shape for _,shape,_ in items])
    body=polygons(box(start,zmin,stop,zmax).difference(cuts))
    add=model.group("envelope."+key,"wall",refs,state=state,walk="obstacle")
    outward_profile(add,"mortar",body,axis,at,out,-WALL_THICKNESS,0.)
    above=max(zmin,12.12)
    relief_bricks(add,body.intersection(box(start,above,stop,zmax)),axis,at,out,course=course,length=.285,rise=.014)
    base_body=polygons(body.intersection(box(start,zmin,stop,12.11)))
    outward_profile(add,"granite",base_body,axis,at,out,.001,.038)
    for token,shape,use in items:
        if use in {"window","arched","grille"}:
            window(model,"openings."+key+"."+token,shape,axis,at,out,refs,state,use=="arched",use=="grille")
    for level_z in FLOORS.values():
        if level_z>=12.13 and level_z<zmax-1.0:
            stripe=polygons(box(start,level_z+.025,stop,level_z+.108).difference(cuts))
            outward_profile(add,"stone",stripe,axis,at,out,.005,.085)


def rectangular(c,z,w,height):
    return box(c-w*.5,z,c+w*.5,z+height)


def entrance(model,surface):
    main=model.group("entrance.arch","portal",NORTH,state="photo_estimated",walk="obstacle")
    step=.117
    for course in range(3):
        radius=ENTRY_HALF+step*course
        crown=.935+step*course
        for j in range(23+course*2):
            delta=math.pi/(23+course*2)
            ring=ring_segment(0,14.61,radius,crown,step-.007,
                              j*delta+.006,(j+1)*delta-.006,5)
            outward_profile(main,"brick_edge",ring,"xz",YN,1,.012,.159-course*.026)
        for side in (-1,1):
            for j in range(18):
                base=ENTRY_Z+j*.114
                a,b=sorted((side*radius,side*(radius+step-.005)))
                offset_box(main,"brick_edge",(a,base,b,min(14.61,base+.107)),"xz",YN,1,.013,.151-.026*course)
    board=model.group("entrance.inner_wooden_portal","portal",("RG-GATE21","RG-INTERVIEW"),state="photo_estimated",walk="obstacle")
    left,right=-1.044,1.044
    for a,b in ((left,left+.106),(right-.106,right)):
        board("frame",eased_box(a,-1.84,b,-1.67,ENTRY_Z,14.717,.012))
    board("timber",eased_box(left,-1.87,right,-1.64,14.695,15.046,.023))
    board("trim",eased_box(left+.07,-1.650,right-.07,-1.615,14.759,14.978,.015))
    model.sign("sign.north_portal","荣光堂",(0,-1.610,14.838),math.pi,.155,("RG-GATE21",))
    for x in (-1.85,1.85):
        board("metal",cuboid(x-.042,YN+.021,x+.042,YN+.235,14.69,14.752))
        board("glass",sphere(x,YN+.256,14.801,.117,.117,.135),True)
    iron=model.group("entrance.iron_leaves_open","door",("RG-GATE21",),state="photo_estimated",walk="obstacle",
                     extras={"open_for_navigation":True})
    for side in (-1,1):
        x=side*1.023
        a,b=-1.23,-.099
        for z in (12.704,12.86,13.71,14.363):
            iron("metal",tube(((x,a,z),(x,b,z)),.016,9))
        for i,y in enumerate(np.linspace(a,b,9)):
            h=14.63+.23*math.sin(math.pi*i/16.)
            iron("metal",tube(((x,y,ENTRY_Z+.11),(x,y,h)),.0126,9))
            iron("metal",sphere(x,y,h+.032,.023,.018,.054,14,8),True)
        for cy in (-.95,-.61,-.28):
            for sign in (-1,1):
                points=[(x,cy+sign*(.03+.093*t)*math.sin(t*5.9),13.655+.13*t*math.cos(t*5.9))
                        for t in np.linspace(.07,1.,29)]
                iron("metal",tube(points,.009,8))
    porch=model.group("entrance.canopy","canopy",NORTH,state="photo_estimated",walk="obstacle")
    end=-1.025
    def profile(x):
        return 15.266+.463*(1.-(x/1.86)**2)
    across=np.linspace(-1.84,1.84,29)
    for start,stop in zip(np.linspace(end,5.78,12)[:-1],np.linspace(end,5.78,12)[1:],strict=True):
        vertices=[(float(x),float(y),profile(float(x))+h) for h in (-.016,0.) for y in (start,stop) for x in across]
        n=len(across)
        faces=[]
        for i in range(n-1):
            faces.extend(((i,i+n,i+n+1,i+1),(i+2*n,i+1+2*n,i+1+3*n,i+3*n)))
        porch("glass",{"vertices":vertices,"faces":faces},True)
    for y in np.linspace(end,5.78,12):
        porch("metal",tube([(float(x),float(y),profile(x)-.024) for x in across],.026,9),True)
    for x in (-1.84,0.,1.84):
        porch("metal",tube(((x,end,profile(x)),(x,5.86,profile(x))),.039,10))
    for x in (-1.78,1.78):
        for y in (.152,3.10,5.61):
            ground=surface(x,y)[2]
            porch("stone",eased_box(x-.129,y-.129,x+.129,y+.129,ground-.036,ground+.077,.013))
            porch("metal",cuboid(x-.036,y-.035,x+.036,y+.035,ground+.06,profile(x)))
            porch("metal",tube(((x,y,14.782),(x,y-.475,15.244)),.025,8))
            model.landmarks.append({"id":"canopy_column","point_local":[x,y,ground],"type":"grade_support"})
    for x in (-3.92,3.92):
        board("stone_light",tube(((x,YN,14.68),(x,YN+.245,14.68)),.041,10))
        board("glass",sphere(x,YN+.27,14.80,.128,.128,.138),True)
    plaque=model.group("entrance.ronggeng_stone_plaque","sign",("RG-ID","RG-WGB","RG-FOUND"),state="photo_estimated")
    plaque("stone_light",eased_box(-1.38,YN+.041,1.38,YN+.102,16.344,17.207,.029))
    model.sign("sign.ronggeng_architectural_plaque","荣 光 堂",(0,YN+.105,16.783),math.pi,.25,
               ("RG-ID","RG-WGB","RG-FOUND"))


def annex(model,surface):
    decorate=model.group("annex.arch_masonry","wall",WEST,state="photo_estimated",walk="obstacle")
    sign_wall=model.group("annex.west_cafe_board","sign",("RG-RENT","RG-NW26"),state="photo_estimated")
    x,y0,edge,y1=ANNEX
    zz=ANNEX_ROOF
    west=[(f"W{i+1}",elliptical_arch(y,.968,13.239,14.962,.82),"arched") for i,y in enumerate(ANNEX_ARCHES)]
    north=[("Nreturn",elliptical_arch(-18.87,.775,13.239,14.962,.74),"arched")]
    south=[("Sreturn",rectangular(-18.92,13.26,1.43,1.96),"window")]
    facade(model,"annex_west","yz",x,-1,y0,y1,11.92,zz,west,WEST,"photo_estimated",.103)
    facade(model,"annex_north","xz",y1,1,x,edge,11.92,zz,north,WEST,"photo_estimated",.103)
    facade(model,"annex_south","xz",y0,-1,x,edge,11.92,zz,south,("RG-WEST11","RG-AIR"),"inferred",.103)
    for side,at,out,items in (("yz",x,-1,west),("xz",y1,1,north)):
        for _,shape,_ in items:
            a,b,d,e=shape.bounds
            center=(a+d)*.5
            for k in range(19):
                ring=ring_segment(center,14.962,(d-a)*.5+.065,e-14.962+.06,.153,
                                  k*math.pi/19+.006,(k+1)*math.pi/19-.006,6)
                outward_profile(decorate,"brick_edge",ring,side,at,out,.069,.135)
            for start in (a-.186,d+.073):
                for z in np.arange(13.25,14.92,.126):
                    offset_box(decorate,"brick_edge",(start,z,start+.119,z+.116),side,at,out,.019,.109)
    cover=model.group("annex.roof","roof",WEST,state="photo_estimated")
    cover("stone",cuboid(x-.35,y0-.27,edge+.23,y1+.27,zz-.087,zz+.133))
    for lo,hi in ((zz-.21,zz-.15),(zz+.086,zz+.157)):
        cover("trim",cuboid(x-.29,y0-.234,edge+.13,y1+.233,lo,hi))
    grill_z0,grill_z1=zz-.179,zz+.268
    rail_spans=[(t-.49,t+.49) for t in (-13.92,-9.45,-4.94)]
    top_region=box(y0-.184,zz+.118,y1+.19,zz+.395).difference(
        unary_union([box(a,grill_z0,b,grill_z1) for a,b in rail_spans]))
    outward_profile(cover,"stone",top_region,"yz",x,-1,.056,.226)
    for t in (y0-.184,y1+.015):
        cover("stone",cuboid(x-.056,t,edge+.12,t+.175,zz+.118,zz+.395))
    for i,y in enumerate(ANNEX_ARCHES):
        frame=model.group(f"annex.west_planter_{i+1}","site_detail",WEST,state="photo_estimated",walk="obstacle")
        region=box(x-.497,y-.844,x+.026,y+.844).buffer(-.045).buffer(.045)
        ground=surface(x-.336,y)[2]
        ext_base=min(12.65,ground-.101)
        frame("granite",prism(region,ext_base,12.904))
        frame("stone",prism(region.difference(region.buffer(-.081,join_style=2)),12.886,13.136))
        frame("ground",prism(region.buffer(-.086,join_style=2),12.882,13.053))
        for z in np.linspace(14.14,14.895,12):
            offset_box(frame,"vent",(y-.930,z,y+.93,z+.021),"yz",x,-1,.006,.025)
        for z in (13.427,13.731):
            for a in np.linspace(y-.683,y+.69,6):
                shape=box(a-.118,z-.090,a+.118,z+.086)
                holes=unary_union([
                    Polygon(((a,z+.082),(a+.060,z+.016),(a,z-.052),(a-.055,z+.016))),
                    box(a-.101,z-.050,a-.072,z+.039),box(a+.072,z-.050,a+.101,z+.039)])
                outward_profile(frame,"frost",shape.difference(holes),"yz",x,-1,.139,.165)
    for a,b in rail_spans:
        for z in (zz-.049,zz+.082,zz+.214):
            for t in np.arange(a+.069,b-.031,.119):
                outward_profile(cover,"metal",ring_segment(t,z,.06,.048,.018,.08,math.pi*1.91,15),"yz",x,-1,.222,.240)
    sign_wall("frame",eased_box(x-.060,-14.87,x-.023,-13.58,14.63,15.038,.013))
    model.sign("sign.west_cafe","luckin coffee",(x-.063,-14.21,14.889),-math.pi*.5,.150,("RG-RENT","RG-NW26"))
    model.sign("sign.west_cafe_zh","瑞幸咖啡",(x-.063,-14.21,14.749),-math.pi*.5,.119,("RG-RENT","RG-NW26"))


def balcony(model):
    refs=("RG-FOUND","RG-SAT")
    deck=model.group("east.balcony","balcony",refs,level="L2",state="inferred",walk="both",
                     extras={"placement_status":"iron balcony documented; level and shape inferred"})
    z=FLOORS["L2"]
    a,b=BALCONY_Y
    deck("stone",prism(Polygon(((XE,a),(XE+.96,a),(XE+1.24,a+.22),(XE+1.24,b-.22),(XE+.96,b),(XE,b))),z-.185,z))
    for y in (a+.29,(a+b)*.5,b-.29):
        deck("metal",tube(((XE+.018,y,z-.984),(XE+.95,y,z-.184)),.036,10))
        deck("metal",tube(((XE+.012,y,z-.05),(XE+1.02,y,z-.055)),.034,9))
        deck("metal",cuboid(XE+.007,y-.083,XE+.043,y+.083,z-1.043,z-.795))
        deck("metal",cuboid(XE+.007,y-.083,XE+.043,y+.083,z-.204,z+.019))
    pts=((XE+.023,a+.038),(XE+.945,a+.038),(XE+1.203,a+.24),
         (XE+1.203,b-.242),(XE+.945,b-.038),(XE+.023,b-.038))
    for height in (z+.169,z+.994):
        deck("metal",tube([(x,y,height) for x,y in pts],.028 if height>z+.2 else .0137,10))
    for start,end in zip(pts,pts[1:]):
        for t in np.linspace(0.,1.,max(3,int(math.dist(start,end)/.15))):
            x,y=[u+t*(v-u) for u,v in zip(start,end,strict=True)]
            deck("metal",tube(((x,y,z+.024),(x,y,z+1.009)),.0113,8))
    middle=(a+b)*.5
    framed=model.group("openings.east.balcony_door","door",refs,level="L2",state="inferred",walk="obstacle")
    for y in (middle-.50,middle+.50):
        framed("frame",cuboid(XE-.413,y-.029,XE+.048,y+.029,z,z+2.06))
    framed("frame",cuboid(XE-.414,middle-.535,XE+.053,middle+.535,z+2.02,z+2.08))
    framed("metal",cuboid(XE-.34,middle-.52,XE-.295,middle+.52,z-.020,z-.005))


def shell(model,surface):
    north=[("north_arch",ENTRY,"portal")]
    south=[]; east=[]; west=[]
    north_run=(-15.14,-11.93,-8.67,-5.47,5.52,8.74,11.97,15.18)
    south_run=(-15.08,-12.05,-8.22,-4.94,4.72,8.25,12.09,15.19)
    for level in ("L1","L2","L3","L4"):
        z=FLOORS[level]
        for i,c in enumerate(north_run):
            north.append((level+str(i),rectangular(c,z+(.68 if level=="L1" else .79),1.177,
                                                   1.925 if level=="L1" else 1.615),"window"))
        for i,c in enumerate(south_run):
            south.append((level+str(i),rectangular(c,z+.82,1.198,1.555),"window"))
        if level in {"L2","L3"}:
            for j,c in enumerate((-2.7,2.74)):
                north.append((level+"inner"+str(j),rectangular(c,z+.965,.79,1.235),"window"))
        for j,t in enumerate((-13.94,-10.54,-6.31,-3.27)):
            if level=="L2" and j in (0,1):
                continue
            east.append((level+str(j),rectangular(t,z+.78,1.127,1.652),"window"))
        for j,t in enumerate((-13.3,-10.81,-6.30,-3.07)):
            if level!="L1":
                west.append((level+str(j),rectangular(t,z+.83,1.146,1.565),"window"))
    for i,c in enumerate((-15.19,-11.97,-8.46,8.75,11.94,15.00)):
        north.append((f"B1{i}",rectangular(c,12.289,1.156,.759),"grille"))
    ax=(BALCONY_Y[0]+BALCONY_Y[1])*.5
    east.append(("balcony",rectangular(ax,FLOORS["L2"]-.008,1.09,2.07),"door"))
    facade(model,"north","xz",YN,1,XW,XE,10.18,EAVE,north,NORTH,"photo_estimated")
    facade(model,"south","xz",YS,-1,XW,XE,10.18,EAVE,south,OTHER,"inferred")
    facade(model,"east","yz",XE,1,YS+WALL_THICKNESS,YN-WALL_THICKNESS,10.18,EAVE,east,OTHER,"inferred")
    facade(model,"west","yz",XW,-1,YS+WALL_THICKNESS,YN-WALL_THICKNESS,ANNEX_ROOF-.05,EAVE,west,WEST,"photo_estimated")
    model.add("envelope.west_b1","granite",cuboid(XW,YS+.403,XW+.398,YN-.402,10.18,12.918),
              "wall",("RG-ALUMNI-B1","RG-GIS"),state="inferred",walk="obstacle")
    belt=model.group("envelope.trim_and_cornice","trim",NORTH+OTHER,state="photo_estimated",walk="obstacle")
    for axis,at,out,a,b in (("xz",YN,1,XW,XE),("xz",YS,-1,XW,XE),("yz",XE,1,YS,YN),("yz",XW,-1,YS,YN)):
        for i,(start,end,d) in enumerate(((26.275,26.388,.126),(26.388,26.461,.195),(26.461,26.522,.247),
                                         (26.522,26.618,.293),(26.618,26.722,.350))):
            offset_box(belt,"stone" if i%2 else "stone_light",(a-.055,start,b+.06,end),axis,at,out,-.028,d)
        for u in (.15,b-a-.14):
            for z in np.arange(13.07,26.25,.405):
                offset_box(belt,"brick_edge",(a+u-.15,z,a+u+.15,z+.183),axis,at,out,-.022,.047)
    vents=model.group("north.screened_mechanical_banks","equipment",NORTH,state="photo_estimated")
    for z in (16.54,19.922,23.26):
        for a,b in ((-16.13,-10.72),(-9.66,-4.56),(4.23,9.92),(10.71,16.38)):
            vents("frame",cuboid(a,YN+.027,b,YN+.226,z,z+.086))
            for x in np.arange(a+.054,b-.015,.145):
                vents("vent",cuboid(x,YN+.213,x+.034,YN+.276,z+.024,z+.51))
            for h in (z+.154,z+.456):
                vents("frame",cuboid(a,YN+.195,b,YN+.263,h,h+.030))
            for x in np.linspace(a+.94,b-.94,3):
                vents("equip",eased_box(x-.419,YN+.007,x+.419,YN+.199,z+.069,z+.447,.018))
    pipes=model.group("north.screened_routes","equipment",NORTH,state="photo_estimated")
    for x in (-15.69,-7.36,7.04,15.98):
        pipes("metal",tube(((x,YN+.041,13.169),(x,YN+.046,24.223),(x+.27,YN+.056,24.525)),
                           .0172,8),True)
    entrance(model,surface)
    annex(model,surface)
    balcony(model)
