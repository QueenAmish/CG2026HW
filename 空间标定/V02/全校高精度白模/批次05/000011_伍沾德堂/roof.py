"""Flat roof around the long glazed barrel vault, with gasketed caps and accessible maintenance geometry."""
import math
import numpy as np
from shapely.geometry import Polygon, box

from design import A,B,BORE_HALF_LANG,BORE_HALF_SPAN,BORE_X_C,BORE_Y_C,ROOF,SKY
from kit import Plane,cube,eased,loft,prism,revolve,rod

REF=("WZ-04","WZ-07","WZ-08")
left,right=BORE_X_C-BORE_HALF_LANG,BORE_X_C+BORE_HALF_LANG
skirt=ROOF+.178
rise=SKY-skirt
radius=(BORE_HALF_SPAN**2+rise**2)/(2*rise)
arch_angle=math.asin(BORE_HALF_SPAN/radius)
center_z=SKY-radius

BORE=box(left,BORE_Y_C-BORE_HALF_SPAN,right,BORE_Y_C+BORE_HALF_SPAN)


def z_y(y):
    return center_z+math.sqrt(max(0.,radius**2-(y-BORE_Y_C)**2))


def comp(g,key,name,role,status="photo_estimated",walk="obstacle"):
    return g.component(key,name,role,"L6","Roof",status,REF,walk)


def flat(g):
    bounds=box(-19.79,-12.49,19.79,12.49)
    sheet=bounds.difference(BORE)
    plate=comp(g,"flat-roof-deck","有实际天窗洞口的独立平台和顶层梁边","roof")
    plate("stone",prism(sheet,ROOF-.262,ROOF-.055))
    plate("roof_shell",prism(sheet,ROOF-.054,ROOF))
    border=comp(g,"parapet-and-drain-band","平屋面女儿墙、倒角与排水压条","wall")
    for x in (-19.58,19.58):
        border("stone_soft",eased(x-.207,-12.448,x+.207,12.448,ROOF-.028,ROOF+.764,.024))
        border("stone_light",eased(x-.229,-12.495,x+.229,12.495,ROOF+.758,ROOF+.856,.019))
    for y in (-12.29,12.29):
        border("stone_soft",eased(-19.39,y-.19,19.39,y+.19,ROOF-.026,ROOF+.757,.022))
        border("stone_light",eased(-19.39,y-.222,19.39,y+.225,ROOF+.745,ROOF+.856,.016))
    f=comp(g,"skylight-upstands","屋面天窗的四边实底座和排水挡边","trim")
    inner=box(left-.206,BORE_Y_C-6.34,right+.206,BORE_Y_C+6.34)
    f("stone",prism(inner.difference(BORE.buffer(-.010)),ROOF-.122,skirt-.018))
    caps=inner.buffer(.065,join_style=2).difference(BORE.buffer(.029,join_style=2))
    f("stone_light",prism(caps,skirt-.069,skirt-.023))
    # Small independently editable rooftop utilities at footprints visible in the imagery.
    equip=comp(g,"service-roof-upstands","影像中屋顶附属圆管和小检修间","roof_equipment","inferred")
    equip("stone",eased(-15.7,5.11,-13.32,7.19,ROOF-.03,ROOF+1.74,.032))
    equip("roof_shell",eased(-15.81,5.02,-13.21,7.31,ROOF+1.715,ROOF+1.843,.022))
    equip("metal",eased(-14.89,5.061,-13.99,5.161,ROOF+.013,ROOF+1.59,.015))
    for x,y in ((-12.95,7.21),(-14.8,-7.43),(13.76,4.98)):
        equip("metal",revolve(x,y,[(ROOF-.012,.273),(ROOF+.05,.282),
                      (ROOF+.102,.207),(ROOF+.59,.205),(ROOF+.65,.277),(ROOF+.714,.271)],32),True)
        for j in range(3):
            z=ROOF+.45+.05*j
            equip("joinery",revolve(x,y,[(z,.209),(z+.016,.209)],25),True)


def pane_section(x0,x1,y0,y1):
    n=max(3,round(abs(y1-y0)/.13))
    strips=np.linspace(y0,y1,n)
    upper=[(x,y,z_y(y)) for y in strips for x in (x0,x1)]
    lower=[(x,y,z-.027) for x,y,z in upper]
    f=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(n-1)]
    order=[0,1]+list(range(3,2*n,2))+list(range(2*n-2,0,-2))
    k=len(upper)
    return upper+lower,f+[tuple(v+k for v in face[::-1]) for face in f]+[
        (b,a,a+k,b+k) for a,b in zip(order,order[1:]+order[:1])]


def vaulted(g):
    panes=comp(g,"barrel-sky-panels","玻璃筒拱每块真实曲面盖板及可编辑厚度","roof")
    profile=comp(g,"barrel-ribs","筒拱沿长向的重复承拱肋、金属压缝及边框","roof")
    ys=[BORE_Y_C+radius*math.sin(a) for a in np.linspace(-arch_angle,arch_angle,17)]
    xs=np.linspace(left,right,13)
    for i,(a,b) in enumerate(zip(xs[:-1],xs[1:])):
        for j,(y0,y1) in enumerate(zip(ys[:-1],ys[1:])):
            panes("glazing" if (i+j)%7 else "sky-glass",pane_section(a+.020,b-.020,y0+.019,y1-.019),True)
    for x in xs:
        zlines=np.linspace(ys[0],ys[-1],95)
        line=[(x,y,z_y(y)-.063) for y in zlines]
        profile("metal",rod(line,.053 if x in {xs[0],xs[-1]} else .038,12),True)
        profile("joinery",rod([(x,y,z+.113) for x,y,z in line],.024,10),True)
    for j,y in enumerate(ys):
        h=z_y(y)-.037
        profile("metal",rod([(left-.092,y,h),(right+.092,y,h)],.035 if j in {0,len(ys)-1} else .024,12),True)
    for x,sign in ((left,1),(right,-1)):
        end=comp(g,"barrel-end-north" if sign==-1 else "barrel-end-south","竖向真实拱端玻璃幕墙与框架","window")
        plane=Plane((x,0),(0,1),(sign,0))
        shape=Polygon([(ys[0],ROOF+.109),(ys[-1],ROOF+.109)]+[
                       (q,z_y(q)-.049) for q in np.linspace(ys[-1],ys[0],91)])
        for ys0,ys1 in zip(ys[:-1],ys[1:]):
            part=shape.intersection(box(ys0+.02,ROOF+.109,ys1-.02,SKY+.04))
            end("sky-glass",plane.extrude(part,.007,.039))
        for v in np.linspace(ys[0]+.072,ys[-1]-.073,17):
            top=z_y(v)-.028
            if top>ROOF+.17:
                end("roof_edge",plane.block(v-.025,ROOF+.113,v+.025,top,-.035,.062))
        end("metal",plane.block(ys[0]-.036,ROOF+.127,ys[-1]+.036,ROOF+.199,-.039,.078))
    return {"stable_axes":"barrel direction equals local X; section across local Y","aperture_uv_m":[left,right,ys[0],ys[-1]],
            "span_m":ys[-1]-ys[0],"length_m":right-left,"circular_radius_design_m":radius,
            "glass_leaf_count":(len(xs)-1)*(len(ys)-1),"peak_Z_m":SKY}


def roof(g):
    flat(g)
    return vaulted(g)

