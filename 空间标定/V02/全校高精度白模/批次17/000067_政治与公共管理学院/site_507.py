"""Fit the 507 footings, approach paving and documented entrances to frozen terrain."""

import math
from geometry import Mesh, NORTH, P0, P1, PLAN, SOIL_Z, SOUTH, SRC_N, SRC_S, SRC_SITE
from geometry import U0, U1, V0, V1, VP, Z, lerp, world


SOUTH_TREADS = [(-1.65, -1.12, 17.650), (-1.12, -.62, 17.805), (-.62, V0, Z[0])]
NORTH_TREADS = [(VP-.006, VP+.19, Z[0]), (VP+.19, VP+.49, 17.798), (VP+.49, VP+.79, 17.649)]
SITE_EXTENT = (-3.70, 45.10, -9.50, 16.85)


def eased(w):
    t = min(1., max(0., w))
    return t*t*(3 - 2*t)


def local_finish(building, u, v):
    frozen = building.frozen_height(u, v)
    # Small pads at both stair feet fade to frozen grade within two metres.
    south = (1 - eased((abs(u-SOUTH)-1.45)/2)) * (1 - eased((abs(v+1.65)-.35)/1.85))
    north = (1 - eased((abs(u-NORTH)-1.20)/1.85)) * (1 - eased((abs(v-(VP+.79))-.34)/1.62))
    return frozen + south*(17.491-frozen) + north*(17.485-frozen)


def terrain_patch(building):
    u0, u1, v0, v1 = SITE_EXTENT
    nu = math.ceil((u1-u0)/.39)
    nv = math.ceil((v1-v0)/.39)
    du, dv = (u1-u0)/nu, (v1-v0)/nv
    mesh = Mesh()
    increments = []
    for j in range(nv+1):
        for i in range(nu+1):
            u, v = u0+du*i, v0+dv*j
            z = local_finish(building,u,v)
            mesh.vertices.append((u,v,z))
            increments.append(z-building.frozen_height(u,v))
    for j in range(nv):
        for i in range(nu):
            n = j*(nu+1)+i
            mesh.faces.extend(((n,n+1,n+nu+2),(n,n+nu+2,n+nu+1)))
            mesh.materials.extend(("field","field"))
    building.add("507-SITE-TERRAIN-PATCH",mesh,"site",SRC_SITE,group="支承和铺地",walk="support")

    def display_height(u,v):
        i = max(0,min(nu-1,int((u-u0)/du)))
        j = max(0,min(nv-1,int((v-v0)/dv)))
        a = j*(nu+1)+i
        x,y = (u-u0-i*du)/du,(v-v0-j*dv)/dv
        z0,zx,zxy,zy = (mesh.vertices[k][2] for k in (a,a+1,a+nu+2,a+nu+1))
        if x >= y:
            return z0*(1-x)+zx*(x-y)+zxy*y
        return z0*(1-y)+zy*(y-x)+zxy*x

    edge = [abs(increments[j*(nu+1)+i]) for i,j in ((0,0),(nu,0),(0,nv),(nu,nv))]
    building.site = {
        "basis":"冻结地表三角面保存版；出入口局部低幅顺接",
        "display_extent_uv_m": SITE_EXTENT, "spacing_uv_m":[du,dv],
        "sampling_cut_m3": round(-sum(min(value,0) for value in increments)*du*dv,5),
        "sampling_fill_m3": round(sum(max(value,0) for value in increments)*du*dv,5),
        "maximum_cut_m": round(-min(increments),5), "maximum_fill_m": round(max(increments),5),
        "corner_edge_height_change_m":max(edge),
        "sections": {},
    }
    for name,u,a,b in [("南门—北门",SOUTH,-8.5,16.6),("东墙脚",U1+.12,-3,13),("西墙脚",U0-.12,-3,13)]:
        building.site["sections"][name] = [
            {"uv":(u,v),"frozen_z_m":round(building.frozen_height(u,v),5),"display_z_m":round(display_height(u,v),5)}
            for v in [lerp(a,b,k/24) for k in range(25)]]
    return display_height


def paving(building, surface, name, center, start, end, width):
    # A thin stone finish follows the triangulated display surface with visible joints.
    slab = Mesh()
    rows = math.ceil((end-start)/.45)
    cols = math.ceil(width/.42)
    for j in range(rows):
        va,vb = (lerp(start,end,k/rows) for k in (j,j+1))
        for i in range(cols):
            ua,ub = (center-width/2+width*k/cols for k in (i,i+1))
            low = [(u,v,surface(u,v)-.011) for u,v in
                   ((ua+.006,va+.006),(ub-.006,va+.006),(ub-.006,vb-.006),(ua+.006,vb-.006))]
            slab.extrude(low,(0,0,.028),"paving_alt" if (i+2*j)%7==0 else "paving")
    building.add(name,slab,"site_path",SRC_SITE,group="支承和铺地")
    # The thin underbed carries the stone finish continuously through the joints.
    bed = Mesh()
    for i in range(rows+1):
        v=lerp(start,end,i/rows)
        for j in range(cols+1):
            u=center-width/2+width*j/cols
            bed.vertices.append((u,v,surface(u,v)+.010))
    for i in range(rows):
        for j in range(cols):
            index=i*(cols+1)+j
            bed.faces.extend(((index,index+1,index+cols+2),(index,index+cols+2,index+cols+1)))
            bed.materials.extend(("stone_dark","stone_dark"))
    building.add(name+"-BED",bed,"site_path",SRC_SITE,group="支承和铺地",walk="support")
    # A point through a transverse joint is naturally supported by the underbed.
    result=[]
    for i in range(rows+1):
        v=lerp(start,end,i/rows)
        result.append((center,v,surface(center,v)+.010))
    return result


def stair_blocks(building, center, treads, width, side, sources):
    for index,(a,c,ztop) in enumerate(treads,1):
        taper=.12*(index-1) if side=="S" else .07*(len(treads)-index)
        left,right=center-width/2+taper,center+width/2-taper
        piece=Mesh().box(left,right,a,c,17.43,ztop,"stone_dark")
        # A slightly proud stone nosing meets the tread at the outer arris.
        if side=="S":
            piece.box(left-.026,right+.026,a-.024,a+.078,ztop-.045,ztop-.001,"stone")
        else:
            piece.box(left-.026,right+.026,c-.078,c+.021,ztop-.045,ztop-.001,"stone")
        building.add(f"507-{side}-ENTRY-STEP-{index}",piece,"stair",sources,state="photo_estimated",
                     group="支承和铺地",level="L1",walk="support")


def campus_fittings(building,surface):
    # The south photograph shows a three-globe post, an announcement board and frame.
    u,v=28.35,-4.42
    z=surface(u,v)
    pole=Mesh()
    pole.rod((u,v,z-.04),(u,v,z+.15),.21,"stone_dark",16)
    pole.rod((u,v,z+.14),(u,v,z+2.52),.060,"dark",13)
    for sign in (-1,1):
        last=(u,v,z+2.28)
        for step in range(1,9):
            t=step/8
            aft=(u+sign*.57*t,v,z+2.29+.27*t*t)
            pole.rod(last,aft,.033,"metal",8)
            last=aft
        pole.rod(last,(last[0],v,last[2]+.12),.074,"dark",10)
    for x,h in [(u-.57,2.68),(u,2.88),(u+.57,2.68)]:
        # Polygonal central globe profile, with a shallow mounting collar.
        rows=[(-.18,.06),(-.15,.16),(-.06,.216),(.045,.216),(.14,.16),(.19,.04)]
        vertices=[(x+r*math.cos(2*math.pi*j/16),v+r*math.sin(2*math.pi*j/16),z+h+dz)
                  for dz,r in rows for j in range(16)]
        faces=[tuple(range(15,-1,-1)),tuple(range(80,96))]
        faces.extend((i*16+j,i*16+(j+1)%16,(i+1)*16+(j+1)%16,(i+1)*16+j)
                     for i in range(5) for j in range(16))
        pole.add(vertices,faces,"paper")
    building.add("507-SOUTH-THREE-GLOBE-POST",pole,"site_fixture",SRC_S,group="场地设施",
                 state="photo_estimated",walk="obstacle")
    u,v=13.65,-4.06
    z=surface(u,v)
    board=Mesh()
    for x in (u-.77,u+.77):
        for y in (v-.33,v+.30):
            board.beam((x,y,surface(x,y)-.018),(x,v,z+1.62),.069,.068,"timber")
    board.box(u-.91,u+.91,v-.055,v+.044,z+.77,z+1.66,"timber")
    board.box(u-.83,u+.83,v-.089,v-.057,z+.83,z+1.59,"timber_light")
    for x,high in [(u-.55,.55),(u-.17,.61),(u+.28,.40),(u+.57,.47)]:
        board.box(x-.13,x+.12,v-.099,v-.091,z+.90,z+.90+high,"paper")
    building.add("507-SOUTH-NOTICE-BOARD",board,"site_fixture",SRC_S,state="photo_estimated",
                 group="场地设施",walk="obstacle")
    for index,u in enumerate((17.95,23.0,24.16),1):
        v=15.80
        z=surface(u,v)
        post=Mesh().rod((u,v,z-.033),(u,v,z+.43),.096,"stone_dark",12)
        post.rod((u,v,z+.40),(u,v,z+.49),.088,"stone",12)
        building.add(f"507-NORTH-PATH-BOLLARD-{index}",post,"site_fixture",SRC_N,state="photo_estimated",
                     group="场地设施",walk="obstacle")


def site(building):
    surface=terrain_patch(building)
    approach=paving(building,surface,"507-SOUTH-APPROACH",SOUTH,-8.65,-1.65,3.25)
    exit_walk=paving(building,surface,"507-NORTH-APPROACH",NORTH,VP+.78,16.57,2.72)
    stair_blocks(building,SOUTH,SOUTH_TREADS,3.02,"S",SRC_S)
    stair_blocks(building,NORTH,NORTH_TREADS,2.31,"N",SRC_N)
    campus_fittings(building,surface)
    for id,u,v in [("SW",U0-.12,V0-.13),("SE",U1+.12,V0-.13),("NE",U1+.13,V1+.17),
                   ("NW",U0-.12,V1+.17),("S-WALL",9.32,V0-.13),("N-PROJECTION",25.93,VP+.175)]:
        building.contact(id,u,v,surface(u,v))
    building.contact("南门石阶第一踏面",SOUTH,-1.44,SOUTH_TREADS[0][2])
    building.contact("北门石阶外支承",NORTH,VP+1.04,surface(NORTH,VP+1.04)+.010)
    return approach, exit_walk
