"""Separate load-bearing roof deck, tiled planes, steep end hips and eave carpentry."""

from math import ceil
from geometry import EAVE_Z, Mesh, P0, P1, PLAN, RIDGE_Z, SRC_N, SRC_ROOF, U0, U1, V0, V1, VP, Z, lerp

EU0,EU1=PLAN["roof"]["eaves_u_m"]
EV0,EV1=PLAN["roof"]["eaves_v_m"]
RU0,RU1=PLAN["roof"]["ridge_u_m"]
RV=PLAN["roof"]["ridge_v_m"]


def roof_planes():
    return (
        ("SOUTH",[(EU0,EV0),(EU1,EV0),(RU1,RV),(RU0,RV)],"v",EV0,RV),
        ("NORTH",[(EU1,EV1),(EU0,EV1),(RU0,RV),(RU1,RV)],"v",EV1,RV),
        ("EAST",[(EU1,EV0),(EU1,EV1),(RU1,RV)],"u",EU1,RU1),
        ("WEST",[(EU0,EV1),(EU0,EV0),(RU0,RV)],"u",EU0,RU0),
    )


def plane_z(axis,start,finish,u,v):
    return lerp(EAVE_Z,RIDGE_Z,((u if axis=="u" else v)-start)/(finish-start))


def course_bounds(axis,start,finish,at):
    offset=(at-start)/(finish-start)
    if axis=="v":
        return lerp(EU0,RU0,offset),lerp(EU1,RU1,offset)
    return lerp(EV0,RV,offset),lerp(EV1,RV,offset)


def count_mesh(axis,start,finish):
    tiles, rolls=Mesh(),Mesh()
    along_resolution=.304
    across_resolution=.268
    rows=ceil(abs(finish-start)/along_resolution)
    base=course_bounds(axis,start,finish,start)
    rib_count=ceil((base[1]-base[0])/across_resolution)
    def xyz(across,down,zshift):
        u,v=(down,across) if axis=="u" else (across,down)
        return u,v,plane_z(axis,start,finish,u,v)+zshift
    for row in range(rows):
        a=lerp(start,finish,row/rows)
        c=lerp(start,finish,(row+1)/rows)
        if row==rows-1 and axis=="u":
            c=lerp(a,c,.985)
        for col in range(rib_count):
            # Keep the grid fixed along the eave. Tiles taper where it meets a hip.
            x=lerp(base[0],base[1],col/rib_count)
            y=lerp(base[0],base[1],(col+1)/rib_count)
            p,q=course_bounds(axis,start,finish,a)
            pp,qq=course_bounds(axis,start,finish,c)
            va,vb=max(x+.007,p+.004),min(y-.007,q-.004)
            ca,cb=max(x+.007,pp+.004),min(y-.007,qq-.004)
            if va>=vb or ca>=cb:
                continue
            low=[xyz(va,a,.016),xyz(vb,a,.016),xyz(cb,c,.006),xyz(ca,c,.006)]
            if (b:=((low[1][0]-low[0][0])*(low[2][1]-low[0][1])-(low[1][1]-low[0][1])*(low[2][0]-low[0][0])))<0:
                low.reverse()
            skin="tile_alt" if (col+row*3)%11 in (2,6) else "tile"
            tiles.extrude(low,(0,0,.028),skin)
            t=(x+y)/2
            if va<t<vb and ca<t<cb:
                begin=xyz(t,a,.069)
                end=xyz(t,c,.046)
                rolls.rod(begin,end,.050,skin,7)
    return tiles,rolls


def roof(b):
    for name,corners,axis,start,end in roof_planes():
        lower=[(u,v,plane_z(axis,start,end,u,v)-.14) for u,v in corners]
        shell=Mesh().extrude(lower,(0,0,.143),"roof_skin")
        b.add("507-ROOF-DECK-"+name,shell,"roof",SRC_ROOF,state="photo_estimated",group="屋顶")
        tiles,roll=count_mesh(axis,start,end)
        b.add("507-ROOF-LAPPED-TILES-"+name,tiles,"roof_tile",SRC_ROOF,state="photo_estimated",group="屋顶")
        b.add("507-ROOF-ROLL-CAPS-"+name,roll,"roof_tile",SRC_ROOF,state="photo_estimated",group="屋顶")
    ridge=Mesh()
    ridge.beam((RU0,RV,RIDGE_Z+.022),(RU1,RV,RIDGE_Z+.022),.29,.093,"roof_skin")
    ridge.rod((RU0-.08,RV,RIDGE_Z+.104),(RU1+.08,RV,RIDGE_Z+.104),.105,"tile_alt",12)
    for corner,end in [((EU0,EV0,EAVE_Z),(RU0,RV,RIDGE_Z)),((EU0,EV1,EAVE_Z),(RU0,RV,RIDGE_Z)),
                       ((EU1,EV0,EAVE_Z),(RU1,RV,RIDGE_Z)),((EU1,EV1,EAVE_Z),(RU1,RV,RIDGE_Z))]:
        ridge.rod(tuple(a+b for a,b in zip(corner,(0,0,.062))),
                  tuple(a+b for a,b in zip(end,(0,0,.081))),.109,"tile_alt",9)
    b.add("507-ROOF-MAIN-RIDGE-AND-HIP-CAPS",ridge,"roof",SRC_ROOF,state="photo_estimated",group="屋顶")

    # Wall plate and fascia carry the real underside of the overhang.
    fascia=Mesh()
    fascia.box(EU0,EU1,EV0-.025,EV0+.105,EAVE_Z-.278,EAVE_Z-.035,"timber")
    fascia.box(EU0,EU1,EV1-.100,EV1+.016,EAVE_Z-.278,EAVE_Z-.035,"timber")
    for a,c in ((EU0-.009,EU0+.104),(EU1-.104,EU1+.011)):
        fascia.box(a,c,EV0+.103,EV1-.098,EAVE_Z-.278,EAVE_Z-.033,"timber")
    fascia.box(U0,U1,V0-.048,V0+.558,EAVE_Z-.290,EAVE_Z-.067,"trim")
    fascia.box(U0,U1,V1-.379,V1+.015,EAVE_Z-.278,EAVE_Z-.061,"brick")
    fascia.box(U0,U0+.34,V0+.552,V1-.36,EAVE_Z-.277,EAVE_Z-.050,"brick")
    fascia.box(U1-.34,U1,V0+.552,V1-.36,EAVE_Z-.277,EAVE_Z-.050,"brick")
    b.add("507-ROOF-FASCIA-AND-WALL-PLATE",fascia,"roof_detail",SRC_ROOF,state="photo_estimated",group="屋顶")
    tails=Mesh()
    for i in range(82):
        u=lerp(EU0+.29,EU1-.29,i/81)
        tails.beam((u,EV0+.045,EAVE_Z-.178),(u,V0+.651,EAVE_Z+.095),.095,.107,"timber_light")
        tails.beam((u,EV1-.044,EAVE_Z-.177),(u,V1-.456,EAVE_Z+.087),.090,.102,"timber_light")
    for i in range(16):
        v=lerp(EV0+.27,EV1-.27,i/15)
        tails.beam((EU0+.057,v,EAVE_Z-.173),(U0+.54,v,EAVE_Z+.098),.095,.105,"timber_light")
        tails.beam((EU1-.064,v,EAVE_Z-.177),(U1-.56,v,EAVE_Z+.087),.095,.105,"timber_light")
    b.add("507-ROOF-EDITABLE-RAFTER-TAILS",tails,"roof_detail",SRC_ROOF,state="photo_estimated",group="屋顶")
    soffit=Mesh().box(U0+.32,U1-.32,V0+.50,V1-.32,EAVE_Z-.402,EAVE_Z-.284,"plaster")
    b.add("507-TOP-STOREY-CEILING",soffit,"ceiling",SRC_ROOF,group="屋顶",level="L3")
    low=Mesh()
    low.extrude([(P0+.035,V1-.025,25.287),(P1-.034,V1-.025,25.287),
                 (P1-.034,VP-.15,25.188),(P0+.035,VP-.15,25.188)],(0,0,.13),"tile_alt")
    low.box(P0+.115,P1-.116,VP-.194,VP-.060,25.253,25.328,"stone_dark")
    b.add("507-NORTH-LOW-PORTAL-ROOF",low,"roof",SRC_N+SRC_ROOF,state="inferred",group="屋顶")
