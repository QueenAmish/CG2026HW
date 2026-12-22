"""Furniture and distinct sheltered spaces for the two four-person blocks."""

from importlib.util import module_from_spec, spec_from_file_location
import math
from pathlib import Path

from white_mesh import Geometry


def verified_bath():
    script=Path(__file__).resolve().parent.parent/"既验独卫参考"/"south_fittings.py"
    spec=spec_from_file_location("checked_123_wet_fittings",script)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.private_bath


make_private_bath=verified_bath()


def four_beds(templates,b,room,left,right,z):
    objects=[]
    for side,base in ((1,left+.181),(-1,right-.181)):
        for i,y in enumerate((1.814,3.949),1):
            slot=i if side==1 else i+2
            for source,kind,color in templates:
                g=Geometry()
                g.add_mirrored(source,lambda p:(base+side*p[0],y+p[1],z+p[2]),side<0)
                key=f"{room}-{kind}-{slot}"
                b.create(key,g,"furniture",color,room=room,fixture=kind,bed_slot=slot,
                         walk="obstacle",state="inferred",src=[b.tag+"-FIT",b.tag+"-DESIGN"])
                objects.append(key)
    return objects


def ceiling_service(b,key,l,r,z,top):
    x=(l+r)/2
    y=3.724
    fan=Geometry()
    fan.tube((x,y,top-.41),(x,y,top),.022)
    fan.tube((x,y,top-.045),(x,y,top),.052,18)
    fan.tube((x,y,top-.445),(x,y,top-.385),.106,22)
    for k in range(3):
        a=math.tau*k/3
        fan.prism([(x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a))
                   for u,v in ((.07,-.04),(.454,-.067),(.492,.021),(.408,.083),(.07,.037))],
                 top-.426,top-.404)
    fan.chamfer_box(x-.64,x+.64,5.30,5.441,top-.047,top,.017)
    fan.chamfer_box(r-.991,r-.175,1.503,1.685,top-.412,top-.078,.025)
    for i in range(7):
        h=top-.364+i*.025
        fan.box(r-.947,r-.221,1.686,1.695,h,h+.009)
    name=key+"-room-fan-light-and-ac"
    b.create(name,fan,"equipment","ceramic",room=key,fixture="fan_light_ac",
             state="inferred",src=[b.tag+"-FIT",b.tag+"-DESIGN"])
    return name


def balcony_fixtures(b,key,l,r,z,top):
    """An outdoor condenser, fixed wall brackets and an overhead hanging rail."""
    g=Geometry()
    u=r-.84
    for left in (u,u+.46):
        g.chamfer_box(left,left+.053,.237,.718,z,z+.113,.009)
    g.chamfer_box(u-.049,u+.57,.214,.702,z+.111,z+.633,.034)
    x=u+.267
    g.tube((x,.208,z+.378),(x,.214,z+.378),.190,28)
    g.tube((x,.202,z+.378),(x,.208,z+.378),.158,28)
    for i in range(-7,8):
        u0=i*.019
        span=math.sqrt(.155**2-u0**2)
        g.tube((x-span,.198,z+.378+u0),(x+span,.198,z+.378+u0),.003,8)
    for x0 in (u+.413,u+.486):
        g.tube((x0,.653,z+.37),(x0,.825,z+.37),.013)
        g.tube((x0,.825,z+.37),(x0,1.485,z+.514),.013)
    g.tube((l+.304,.92,top-.303),(r-.29,.92,top-.303),.016,16)
    for x0 in (l+.36,r-.358):
        g.tube((x0,.92,top-.310),(x0,.92,top),.018,16)
    name=key+"-condenser-and-hanging-rail"
    b.create(name,g,"equipment","metal",room=key,fixture="outdoor_unit_and_drying_rail",
             walk="obstacle",src=[b.tag+"-FIT",b.tag+"-DESIGN"])
    return name


def luggage(b,key,l,r,a,n,z):
    g=Geometry()
    for x in (l+.462,l+1.743,l+3.024,l+4.305):
        for u,v in ((x,a+.238),(x+1.15,a+.236),(x,a+.65),(x+1.15,a+.65)):
            g.box(u-.020,u+.020,v-.021,v+.021,z,z+1.857)
        for i in range(4):
            h=z+.178+i*.42
            g.chamfer_box(x-.024,x+1.169,a+.208,a+.68,h,h+.041,.013)
            for j in range(3):
                u=x+.073+j*.342
                g.chamfer_box(u,u+.289,a+.238,a+.587,h+.041,h+.318-(i+j)%3*.028,.029)
                g.tube((u+.107,a+.235,h+.257),(u+.203,a+.235,h+.257),.011)
    for u in (r-1.116,r-.211):
        for v in (n-2.78,n-1.24):
            g.box(u-.028,u+.028,v-.034,v+.034,z,z+.911)
    g.chamfer_box(r-1.169,r-.156,n-2.849,n-1.181,z+.905,z+.957,.022)
    g.box(r-.631,r-.337,n-1.59,n-1.347,z+.958,z+.983)
    g.chamfer_box(r-.543,r-.441,n-1.551,n-1.389,z+.979,z+1.296,.019)
    name=key+"-shelves-luggage-and-checkin-desk"
    b.create(name,g,"furniture","furniture",room=key,fixture="luggage_racks_and_desk",
             walk="obstacle",src=[b.tag+"-GROUND2026",b.tag+"-DESIGN"])
    return [name]


def recharge_terminal(b,key,x,d,z):
    g=Geometry()
    g.chamfer_box(x-.245,x+.246,d-.67,d-.32,z,z+.176,.039)
    g.chamfer_box(x-.194,x+.198,d-.599,d-.391,z+.175,z+1.320,.026)
    g.chamfer_box(x-.158,x+.161,d-.612,d-.586,z+.804,z+1.147,.017)
    g.box(x-.128,x+.129,d-.613,d-.608,z+.892,z+1.087)
    g.chamfer_box(x-.082,x+.084,d-.632,d-.599,z+.731,z+.763,.007)
    name=key+"-recharge-terminal"
    b.create(name,g,"equipment","structure",room=key,fixture="campus_recharge_pos",
             walk="obstacle",src=[b.tag+"-POS",b.tag+"-DESIGN"])
    return [name]
