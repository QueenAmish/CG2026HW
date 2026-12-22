"""Separate mitred overhangs attached to the unchanged R02 hips."""

import math

from geometry_296 import Parts, rect


# Order: west, south, east, north. The court edges have shorter explicit extensions.
PROFILES={
    "NorthLongHip": {"extension":(.20,.085,.96,.40),"bearing":(-.151,23.43,54.415,40.381),"directions":["east","north"]},
    "SouthLongHip": {"extension":(.43,1.02,.75,.085),"bearing":(-.157,-.155,54.379,13.69),"directions":["south","east"]},
    "East08Hip": {"extension":(.022,.68,.90,.51),"bearing":(54.81,8.298,67.533,27.248),"directions":["east","south","north"]},
    "WestRaisedStairPavilion": {"extension":(.82,.69,.49,.76),"bearing":(-.69,12.51,12.896,24.785),"directions":["north","west","south","east"]},
}


def expanded(bounds,t):
    u0,v0,u1,v1=bounds
    return u0-t[0],v0-t[1],u1+t[2],v1+t[3]


def strip(out, inner,outer,low_inner,low_outer,top_inner,top_outer,material):
    """Four closed mitred eave-strip solids meeting along radial corner seams."""
    inside=rect(*inner)
    outside=rect(*outer)
    for i in range(4):
        j=(i+1)%4
        a,b,c,d=inside[i],outside[i],outside[j],inside[j]
        lo=[(*p,z) for p,z in zip((a,b,c,d),(low_inner,low_outer,low_outer,low_inner))]
        hi=[(*p,z) for p,z in zip((a,b,c,d),(top_inner,top_outer,top_outer,top_inner))]
        out.loft(lo,hi,material)


def deep_eaves(builder,roof_id,reference,eave,ridge,source_ids):
    key=roof_id.rsplit(".",1)[1]
    cfg=PROFILES[key]
    beyond=expanded(reference,cfg["extension"])
    outside_outer=expanded(beyond,(.035,)*4)
    bearing=cfg["bearing"]
    shell=Parts(); trim=Parts(); soffit=Parts(); joints=Parts()

    # The existing top slopes and ridge never move. Tapered welded-in plates continue the eave edge.
    strip(shell,reference,beyond,eave-.202,eave-.249,eave,eave-.073,"roof")
    strip(trim,expanded(beyond,(-.139,)*4),outside_outer,eave-.239,eave-.305,eave-.052,eave-.052,"rail")
    strip(trim,expanded(beyond,(-.242,)*4),expanded(beyond,(-.052,)*4),eave-.303,eave-.351,eave-.263,eave-.254,"lime")
    strip(trim,expanded(beyond,(-.182,)*4),expanded(beyond,(-.132,)*4),eave-.353,eave-.382,eave-.31,eave-.308,"concrete")
    cover=expanded(beyond,(-.212,)*4)
    cover=(min(cover[0],bearing[0]-.018),min(cover[1],bearing[1]-.018),
           max(cover[2],bearing[2]+.018),max(cover[3],bearing[3]+.018))
    strip(soffit,bearing,cover,eave-.317,eave-.317,eave-.240,eave-.240,"lime")
    strip(soffit,bearing,expanded(bearing,(.171,)*4),eave-.464,eave-.425,eave-.312,eave-.312,"concrete")

    inn=rect(*bearing); ext=rect(*expanded(beyond,(-.252,)*4))
    for ix,(a,b,c,d) in enumerate(zip(inn,inn[1:]+inn[:1],ext,ext[1:]+ext[:1])):
        count=max(3,round(math.dist(c,d)/2.83))
        for j in range(count):
            f=(j+.52)/count
            r=tuple(x+(y-x)*f for x,y in zip(a,b))
            s=tuple(x+(y-x)*f for x,y in zip(c,d))
            joints.beam((*r,eave-.322),(*s,eave-.322),.024,.016,"rail")
            if key=="WestRaisedStairPavilion" or ix==1:
                inset=tuple(.84*x+.16*y for x,y in zip(r,s))
                joints.beam((*r,eave-.393),(*inset,eave-.326),.082,.071,"lime")
    joints.beam(ridge[0],ridge[1],.12,.10,"roof")

    zone="03 屋面及檐线"
    builder.mesh(roof_id+".EaveExtensionDeck",shell,zone,"roof_edge","photo_estimated",source_ids)
    builder.mesh(roof_id+".CapSoffitAndDrip",trim,zone,"eaves","photo_estimated",source_ids)
    builder.mesh(roof_id+".ContinuousUnderside",soffit,zone,"soffit","photo_estimated",source_ids)
    builder.mesh(roof_id+".SoffitSeamsAndBrackets",joints,zone,"moulding","photo_estimated",source_ids)

    # The final 0.035 m fascia return is included in the recorded projection, not the roof plane.
    probes=[]
    for tag,axis,sign in (("south",1,-1),("east",0,1),("north",1,1),("west",0,-1)):
        if tag not in cfg["directions"]:
            continue
        j=(axis+1)%2
        inside=(bearing[axis if sign<0 else axis+2]); outer=outside_outer[axis if sign<0 else axis+2]
        range_lo,range_hi=bearing[j],bearing[j+2]
        for f in (.155,.50,.845):
            point=[0.,0.]
            point[axis]=outer-sign*.327
            point[j]=range_lo+(range_hi-range_lo)*f
            probes.append({"id":f"{tag}-{f:.3f}","soffit_xyz":builder.world((*point,eave-.317)),"normal_to_wall_m":abs(outer-inside)})
    builder.geometry_qa.setdefault("hip_eaves",{})[key]={"roof_id":roof_id,"soffit_id":roof_id+".ContinuousUnderside",
        "old_eaves_uv_m":reference,"r03_eaves_uv_m":outside_outer,"bearing_uv_m":bearing,"ridge_xyz":[builder.world(p) for p in ridge],"probes":probes}
