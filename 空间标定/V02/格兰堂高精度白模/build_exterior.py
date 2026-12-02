"""Model masonry openings, railings, bent roof tiles and the clock tower."""

import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from model_mesh import cuboid, eased_box, ellipse, elliptical_arch, loft, prism, relief_bricks, ring_segment, tube, turned

CLOCK_BODY_RADIUS = 1.80
CLOCK_OPENING_RADIUS = 1.787
CLOCK_TILE_CUT_RADIUS = 2.067


def wall(add, face, axis, position, outward, depth, brick=False):
    add("wall", prism(face, -depth, 0, axis, position, outward))
    if brick:
        relief_bricks(add, face, axis, position, outward)


def window(add, opening, axis, position, outward, bars=4, horizontals=3, open_from=None, rose=False):
    u0, z0, u1, z1 = opening.bounds
    inner = opening.buffer(-.087, quad_segs=8)
    add("sash", prism(opening.difference(inner), -.07, .034, axis, position, outward))
    glass = inner if open_from is None else inner.difference(box(*open_from))
    add("glass", prism(glass, -.028, -.006, axis, position, outward))
    rods = [box(u-.023,z0,u+.023,z1) for u in np.linspace(u0,u1,bars+2)[1:-1]]
    rods += [box(u0,z-.024,u1,z+.024) for z in np.linspace(z0,z1,horizontals+2)[1:-1]]
    infill = unary_union(rods).intersection(glass)
    if not infill.is_empty:
        add("sash", prism(infill,.006,.058,axis,position,outward))
    if rose:
        x=(u0+u1)/2
        z=z1-.98
        outline=Point(x,z).buffer(.74,quad_segs=28).difference(Point(x,z).buffer(.68,quad_segs=28))
        add("sash", prism(outline,.043,.091,axis,position,outward))
        for a in np.linspace(0, math.tau, 8, endpoint=False):
            petals=Point(x+.32*math.cos(a),z+.32*math.sin(a)).buffer(.24,quad_segs=11)
            add("sash",prism(petals.difference(petals.buffer(-.026)),.052,.09,axis,position,outward))


def sill(add, axis, position, outward, u0, u1, z):
    add("stone",prism(box(u0-.12,z-.083,u1+.12,z+.025),-.04,.144,axis,position,outward))
    add("trim",prism(box(u0-.09,z-.121,u1+.09,z-.079),0,.097,axis,position,outward))


def open_entry_door(add, z, y):
    # The two leaves are physically swung inside, so the visitor route shares the opening.
    for side in (-1,1):
        pivot = 1.45*side
        width = 1.425
        x0, x1 = sorted((pivot-.024, pivot+.045))
        add("sash",eased_box(x0,y,x1,y+width,z+.02,z+.86,.014))
        for u in (0,width-.067):
            add("sash",cuboid(x0,y+u,x1,y+u+.067,z+.86,z+2.61))
        for h in (1.30,1.80,2.28,2.56):
            add("sash",cuboid(x0,y,x1,y+width,z+h,z+h+.062))
        add("glass",cuboid(x0+.018,y+.067,x0+.036,y+width-.067,z+.862,z+2.56))
        handle_x=pivot+side*.048
        add("trim",tube([(handle_x,y+width-.15,z+.98),(handle_x+side*.055,y+width-.15,z+1.03),
                         (handle_x+side*.055,y+width-.15,z+1.24),(handle_x,y+width-.15,z+1.29)],.018,14),True)


def south(builder, site):
    w,d,f1,f2,f3,f4,eaves=site["width"],site["depth"],*site["floors"],site["eaves"]
    a=w/2
    facade = builder.sub("Exterior / South", "双层门廊与五个拱券", "photo_form_dimension_estimated")
    arches = ((-13.99,2.25,1.98),(-6.18,2.63,2.19),(0,2.58,2.21),(6.18,2.63,2.19),(13.99,2.25,1.98))
    plinth = builder.sub("Exterior / South", "麻石基座与下层门窗", "photo_form_dimension_estimated")
    basement = [box(c-.67,f1+1.37,c+.67,f1+2.45) for c in (-16.30,-13.95,-11.60,-7.0,7.0,11.60,13.95,16.30)]
    wall(plinth,box(-a,f1-.30,a,f2-.16).difference(unary_union(basement)),"xz",.08,-1,.49,True)
    for b in basement:
        window(plinth,b,"xz",.29,-1,3,2)
        sill(plinth,"xz",.065,-1,b.bounds[0],b.bounds[2],b.bounds[1])
    for z,h,r in ((f1+.76,.19,.075),(f2-.27,.15,.12),(f2-.11,.11,.19)):
        plinth("stone",eased_box(-a-.16,-r,a+.16,.45,z,z+h,.014))
    spring=f2+3.16
    for lo,hi,y,ids in ((-a,-9.42,0,(0,)),(-9.42,9.42,.69,(1,2,3)),(9.42,a,0,(4,))):
        upper=[]
        for i in ids:
            c,rx,rz=arches[i]
            upper.extend(box(c+t-.78,f4+.63,c+t+.78,f4+1.63) for t in (-1.07,1.07))
        openings=[elliptical_arch(arches[i][0],arches[i][1],f2-.004,spring,arches[i][2]) for i in ids]
        if len(ids)==3:
            for c in (-3.08,3.08):
                lattice=Polygon([(c-.29,spring+.42),(c+.29,spring+.42),(c+.72,spring+1.51),(c-.72,spring+1.51)])
                openings.append(lattice)
                window(facade,lattice,"xz",y+.16,-1,4,6)
        region=box(lo,f2-.018,hi,eaves-.08).difference(unary_union(openings+upper))
        wall(facade,region,"xz",y,-1,.51,True)
        for U in (-9.42,9.42):
            if U==hi or U==lo:
                facade("wall",cuboid(U-.14,0,U+.14,.78,f2,eaves-.08))
        for b in upper:
            window(facade,b,"xz",y+.19,-1,3,3)
            sill(facade,"xz",y,-1,b.bounds[0],b.bounds[2],b.bounds[1])
    for i,(c,rx,rz) in enumerate(arches):
        outer_y=0 if i in (0,4) else .69
        add=builder.sub("Exterior / South",f"拱券 {i+1:02d} · 券石、窗扇与圆花", "photo_form_dimension_estimated")
        for j in range(35):
            a0,a1=j*math.pi/35,(j+1)*math.pi/35
            voussoir=ring_segment(c,spring,rx,rz,.39,a0+.0016,a1-.0016,5)
            add("brick",prism(voussoir,-.033,.106,"xz",outer_y,-1))
        band=ring_segment(c,spring,rx+.39,rz+.39,.089,.0,math.pi,105)
        add("trim",prism(band,-.02,.137,"xz",outer_y,-1))
        for delta in (-rx-.23,rx+.23):
            x=c+delta
            for z,h,span in ((f2,.27,.36),(f2+.28,.18,.29),(spring-.32,.16,.36),(spring-.16,.17,.41)):
                add("stone",eased_box(x-span,outer_y-.18,x+span,outer_y+.48,z,z+h,.016))
            add("brick",eased_box(x-.225,outer_y-.125,x+.225,outer_y+.44,f2+.43,spring-.28,.015))
        inner_pos=2.02 if i in (1,2,3) else .88
        screen = elliptical_arch(c,rx-.34,f2+.08,spring-.37,rz-.44,96)
        surround = box(c-rx-.045,f2-.003,c+rx+.045,f2+5.79).difference(screen)
        if i==2:
            clear=(-1.466,f2-.20,1.466,f2+2.655)
            screen=screen.union(box(*clear))
            surround=surround.difference(box(*clear))
            open_entry_door(add,f2,inner_pos+.017)
        else:
            clear=None
        wall(add,surround,"xz",inner_pos,-1,.37)
        window(add,screen,"xz",inner_pos-.018,-1,8,3,open_from=clear,rose=True)
        if i!=2:
            rail_z=f2+.69
            for t in range(1,8):
                x=c+(t-4)*(rx*.22)
                add("stone",turned(x,outer_y-.17,[(f2+.16,.065),(f2+.27,.048),(f2+.43,.071),(f2+.59,.042),(rail_z,.06)],18),True)
            add("trim",eased_box(c-rx,outer_y-.31,c+rx,outer_y-.045,rail_z,rail_z+.11,.018))
    panels=builder.sub("Exterior / South","翼墙突出开间与线脚", "photo_form_dimension_estimated")
    for x in (-a+.57,-10.19,10.19,a-.57):
        for z0,z1 in ((f2+.66,spring-.26),(spring+.28,f4+1.48)):
            panels("trim",prism(box(x-.23,z0,x+.23,z1).difference(box(x-.172,z0+.05,x+.172,z1-.05)),-.012,.065,"xz",0,-1))
        for z in (f2+.48,spring-.22,f4+1.57):
            panels("stone",eased_box(x-.325,-.19,x+.325,.07,z,z+.11,.013))
    # The central monogram is an open set of raised bars within the photographed rose.
    mark=builder.sub("Exterior / South","中央 GH 圆花与中楣", "photo_form_dimension_estimated")
    z=f2+4.18
    for pts in ([(-.10,1.965,z+.30),(-.59,1.965,z+.30),(-.67,1.965,z+.22),(-.67,1.965,z-.24),(-.59,1.965,z-.31),
                 (-.14,1.965,z-.31),(-.10,1.965,z-.03),(-.40,1.965,z-.03)],
                [(.09,1.965,z-.32),(.09,1.965,z+.32)],[(.69,1.965,z-.32),(.69,1.965,z+.32)],
                [(.09,1.965,z),(.69,1.965,z)]):
        mark("sash",tube(pts,.033,14),True)
    mark("sash",eased_box(-1.41,1.91,1.41,2.02,f2+2.67,f2+2.98,.019))


def other_faces(builder, site):
    a,d=site["width"]/2,site["depth"]
    f1,f2,f3,f4=site["floors"]
    e=site["eaves"]
    for label,axis,position,sign,lo,hi in (("West","yz",-a,-1,0,d),("East","yz",a,1,0,d),("North","xz",d,1,-a,a)):
        add=builder.sub("Exterior / "+label,"对位窗洞、转角构架与饰带")
        openings=[]
        n=5 if axis=="yz" else 10
        for i,u in enumerate(np.linspace(lo+1.55,hi-1.55,n)):
            for level,z in enumerate((f1,f2,f3,f4)):
                hw=.55 if level in (0,3) else .68
                bottom=z+(.91 if level>0 else 1.38)
                top=z+([2.35,2.78,2.54,1.97][level])
                aperture = (elliptical_arch(u,hw,bottom,top-.27,.27,44) if level in (1,2) else box(u-hw,bottom,u+hw,top))
                openings.append(aperture)
                window(add,aperture,axis,position-sign*.18,sign,2 if level==0 else 3,3)
                sill(add,axis,position,sign,u-hw,u+hw,bottom)
                add("stone",prism(box(u-hw-.063,bottom-.02,u+hw+.063,top+.069).difference(aperture.buffer(.008)),
                                  -.015,.053,axis,position,sign)) if level in (0,3) else add("trim",prism(
                                      ring_segment(u,top-.27,hw,.27,.075,.0,math.pi,44),-.014,.087,axis,position,sign))
        area=box(lo,f1-.30,hi,e-.075).difference(unary_union(openings))
        wall(add,area,axis,position,sign,.52,True)
        for level in (f2-.14,f3-.11,f4-.13,e-.24):
            add("trim",prism(box(lo,level,hi,level+.11),-.03,.119,axis,position,sign))


def exterior_stairs(builder, f2, foot, base, count):
    add=builder.sub("Exterior / Entry","如意踏跺 15 级 · 踏面、圆鼻与压顶", "photo_form_dimension_estimated")
    nosings=[]
    pieces=[]

    def rim(t):
        half=3.45+(8.25-3.45)*(1-t)**1.43
        y=foot+(0.36-foot)*t
        return [(u*half,y-.175*(1-u*u)*(1-.56*t)) for u in np.linspace(-1,1,31)]

    for j in range(count):
        z=base+(f2-base)*(j+1)/count
        row=rim(j/count)
        plan=Polygon(row+rim((j+1)/count)[::-1])
        pieces.append(plan)
        add("stone",prism(plan,base-1.10,z-.034))
        add("tread",prism(plan.buffer(.009,quad_segs=4),z-.034,z))
        add("trim",tube([(x,y+.006,z-.023) for x,y in row],.020,12),True)
        nosings.append([j+1, row[15][1], z])
    for s in (-1,1):
        px0,px1=sorted((s*3.45,s*5.17))
        add("brick",eased_box(px0,-1.04,px1,.97,base-.24,f2+.80,.033))
        for h,d in ((.63,.10),(.79,.14),(.92,.10)):
            add("stone",eased_box(px0-d,-1.04-d,px1+d,1.04+d,f2+h,f2+h+.13,.023))
        for y in (-.74,.12,.74):
            x=s*4.32
            add("trim",eased_box(x-.16,y-.14,x+.16,y+.14,f2+.96,f2+1.007,.016))
    return unary_union(pieces),nosings


def hip_surface(a,b,cy,ridge,eave,rise):
    def surface(side,t,u):
        span=a-(a-ridge)*t
        z=eave+rise*(.49*t+.51*t*t)+.44*abs(u)**7*(1-t)**2
        if side in (0,2):
            return (u*span, cy+(-1 if side==0 else 1)*b*(1-t), z)
        return ((-1 if side==3 else 1)*span,cy+u*b*(1-t),z)
    return surface


def quad_grid(fn, n, m, down=False):
    vertices=[fn(j/n, -1+2*i/m) for j in range(n+1) for i in range(m+1)]
    a=m+1
    faces=[(j*a+i,j*a+i+1,(j+1)*a+i+1,(j+1)*a+i) for j in range(n) for i in range(m)]
    if down:
        faces=[f[::-1] for f in faces]
    return {"vertices":vertices,"faces":faces}


def roof_h(slope,side,a,cy,b,ridge,x,y):
    t=min(1,max(0,1-abs(y-cy)/b))
    u=max(-1,min(1,x/(a-(a-ridge)*t)))
    return slope(side,t,u)[2]


def cut_grid(mesh,opening,height):
    vertices,faces=mesh["vertices"][:],[]
    x0,y0,x1,y1=opening.bounds
    for face in mesh["faces"]:
        xy=[mesh["vertices"][i][:2] for i in face]
        xx,yy=zip(*xy)
        if max(xx)<=x0 or min(xx)>=x1 or max(yy)<=y0 or min(yy)>=y1:
            faces.append(face)
            continue
        patch=Polygon(xy)
        if not opening.intersects(patch):
            faces.append(face)
            continue
        left=patch.difference(opening)
        if left.area<1e-7:
            continue
        skin=prism(left,-.041,0)
        prior=len(vertices)
        vertices.extend((x,y,height(x,y)+z) for x,y,z in skin["vertices"])
        faces.extend(tuple(prior+i for i in f) for f in skin["faces"])
    return {"vertices":vertices,"faces":faces}


def tiled_cross_section(v):
    return float(np.interp(v,[0.,.10,.25,.41,.58,.75,.92,1.],[.016,.037,.058,.062,.047,.016,.005,.017]))


def tile(surface, side, j, n, k, m, opening, roof_frame):
    a,b=j/n,min(.997,(j+1.20)/n)
    lo,hi=-1+2*k/m+.001,-1+2*(k+1)/m-.001
    cc=[(0.,.016),(.10,.037),(.25,.058),(.41,.062),(.58,.047),(.75,.016),(.92,.005),(1.,.017)]
    vertices=[]
    for t,lift in ((a,.025),((a+b)/2,.009),(b,.003)):
        for v,z in cc:
            x,y,h=surface(side,t,lo+(hi-lo)*v)
            vertices.append((x,y,h+z+lift))
    if side in (0,2) and max(abs(vertices[0][0]),abs(vertices[7][0]))<3.6:
        footprint=Polygon([vertices[i][:2] for i in (0,7,23,16)])
        if footprint.intersects(opening):
            if opening.covers(footprint):
                return [],"removed"
            roof_a,cy,roof_b,ridge=roof_frame
            blocks=[]
            for row in range(2):
                for col in range(7):
                    p=row*8+col
                    section=Polygon([vertices[q][:2] for q in (p,p+1,p+9,p+8)]).difference(opening)
                    if section.area<1e-8:
                        continue
                    piece=prism(section,-.033,0)

                    def clipped_point(x,y,z):
                        t=1-abs(y-cy)/roof_b
                        u=x/(roof_a-(roof_a-ridge)*t)
                        g=(u-lo)/(hi-lo)
                        rise=float(np.interp(t,[a,(a+b)/2,b],[.025,.009,.003]))
                        return (x,y,z+surface(side,t,u)[2]+tiled_cross_section(g)+rise)

                    blocks.append({"vertices":[clipped_point(*p) for p in piece["vertices"]],"faces":piece["faces"]})
            return blocks,"trimmed"
    nv=len(vertices)
    vertices.extend((x,y,z-.035) for x,y,z in vertices[:])
    q=len(cc)
    top=[(y*q+x,y*q+x+1,(y+1)*q+x+1,(y+1)*q+x) for y in range(2) for x in range(q-1)]
    if side in (2,3):
        top=[f[::-1] for f in top]
    edges={}
    for f in top:
        for idx,i in enumerate(f):
            pair=(i,f[(idx+1)%4])
            if pair[::-1] in edges:
                del edges[pair[::-1]]
            else:
                edges[pair]=True
    skins=top+[tuple(i+nv for i in f[::-1]) for f in top]+[(i+nv,j+nv,j,i) for i,j in edges]
    return [{"vertices":vertices,"faces":skins}],"whole"


def octagonal_trace(cy,radius,segments=18):
    outline=ellipse(0,cy,0,radius,radius,8,math.pi/8)
    return [(a[0]+(b[0]-a[0])*j/segments,a[1]+(b[1]-a[1])*j/segments)
            for a,b in zip(outline,outline[1:]+outline[:1]) for j in range(segments)]


def roof_flashing(add,cy,height):
    stations=[(2.090,.054),(2.081,.091),(2.062,.115),(2.015,.119),(1.857,.188),(1.812,.238),(1.783,.259),(1.783,.196)]
    rings=[[(x,y,height(x,y)+dz) for x,y in octagonal_trace(cy,r)] for r,dz in stations]
    shell=loft(rings,closed=False)
    add("stone",shell)
    for r,dz in ((2.065,.106),(1.805,.246)):
        p=[(x,y,height(x,y)+dz) for x,y in octagonal_trace(cy,r,12)]
        add("trim",tube([*p,p[0]],.024,14),True)


def roof(builder, site):
    w,d,e=site["width"],site["depth"],site["eaves"]
    a,b,cy,ridge=w/2+1.16,d/2+1.14,d/2, w/2-d*.485
    rise=2.66
    surface=hip_surface(a,b,cy,ridge,e,rise)
    frame=a,cy,b,ridge
    core=Polygon(octagonal_trace(cy,CLOCK_OPENING_RADIUS,1))
    tile_opening=Polygon(octagonal_trace(cy,CLOCK_TILE_CUT_RADIUS,1))
    saddle=builder.sub("Roof","钟楼基座 · 八角披水和咬合瓦收边", "design_inference")
    roof_flashing(saddle,cy,lambda x,y:roof_h(surface,0 if y<=cy else 2,*frame,x,y))
    roof=builder.sub("Roof","曲面庑殿屋顶 · 基面与飞檐", "photo_form_dimension_estimated")
    tile_count=trimmed=removed=0
    for side in range(4):
        reverse=side in (2,3)
        slope=quad_grid(lambda t,u: surface(side,t*(1.0 if side in (0,2) else .999),u),41,46,reverse)
        if side in (0,2):
            slope=cut_grid(slope,core,lambda x,y:roof_h(surface,side,*frame,x,y))
        roof("roof",slope,True)
        edge=[surface(side,0,u) for u in np.linspace(-1,1,81)]
        roof("trim",tube([(x,y,z-.09) for x,y,z in edge],.12,18),True)
        roof("stone",tube([(x,y,z-.235) for x,y,z in edge],.072,16),True)
        add=builder.sub("Roof",f"坡 {side+1} · 咬合筒板瓦", "photo_form_dimension_estimated")
        rows=23
        for j in range(rows):
            t=j/rows
            length= 2*(a-(a-ridge)*t if side in (0,2) else b*(1-t))
            n=max(3,round(length/.293))
            for k in range(n):
                blocks,status=tile(surface,side,j,rows,k,n,tile_opening,frame)
                if status=="removed":
                    removed+=1
                    continue
                trimmed+=status=="trimmed"
                tile_count+=1
                for block in blocks:
                    add("tile",block,True)
        for f in np.linspace(-.91,.91,35 if side in (0,2) else 17):
            x,y,ze=surface(side,0,f)
            bx,by=((x, -.42 if side==0 else d+.42) if side in (0,2) else
                   ((-w/2-.42 if side==3 else w/2+.42),y))
            roof("stone",eased_box(bx-.13,by-.20,bx+.13,by+.20,ze-.51,ze-.17,.020))
            roof("trim",eased_box(bx-.26,by-.24,bx+.26,by+.24,ze-.27,ze-.13,.019))
    sculpt=builder.sub("Roof","正脊、四垂脊与吻兽轮廓", "historic_style_design")
    for s in (-1,1):
        for side in (0,2):
            hip=[surface(side,t,s) for t in np.linspace(.007,.998,100)]
            sculpt("stone",tube([(x,y,z+.094) for x,y,z in hip],.106,16),True)
            sculpt("trim",tube([(x,y,z+.205) for x,y,z in hip],.054,14),True)
        seed=[(s*(ridge-.59+.67*math.sin(t)),cy,e+rise+.27+.67*(1-math.cos(t))) for t in np.linspace(0,math.pi*.79,34)]
        sculpt("trim",tube(seed,.104,16),True)
        sculpt("stone",tube([(x,y-.13,z-.12) for x,y,z in seed],.062,14),True)
    ridge_end=CLOCK_TILE_CUT_RADIUS*math.cos(math.pi/8)+.032
    for h,r in ((.081,.143),(.225,.084)):
        for s in (-1,1):
            sculpt("trim",tube([(s*ridge,cy,e+rise+h),(s*ridge_end,cy,e+rise+h)],r,20),True)
    return {"rooftile_modules":tile_count,"clock_aperture_area_m2":core.area,"clock_aperture_radius_m":CLOCK_OPENING_RADIUS,
            "clock_tiles_trimmed":trimmed,"clock_tiles_within_mask_removed":removed,"main_ridge_interrupt_halfspan_m":ridge_end,
            "clock_aperture_local_xy":list(core.exterior.coords)}


def tower_roof(add,cx,cy,z,r,h):
    angles=[math.pi/8+i*math.tau/8 for i in range(8)]
    rings=[]
    for j in range(18):
        t=j/17
        rad=r*(1-.93*t)
        rings.append([(cx+rad*math.cos(a),cy+rad*math.sin(a),z+h*(.48*t+.52*t*t)+.146*(1-t)**3)
                      for a in angles])
    add("roof",loft(rings),True)
    for i in range(8):
        j=(i+1)%8
        for fraction in np.linspace(0,1,14):
            path=[tuple(a*(1-fraction)+b*fraction+(0.036 if k==2 else 0) for k,(a,b) in enumerate(zip(p[i],p[j])))
                  for p in rings]
            add("tile",tube(path,.038,10),True)
        a=angles[i]
        add("trim",tube([(cx+r*math.cos(a)*u,cy+r*math.sin(a)*u,z+.16+.17*(u-.92)**2/.08) for u in np.linspace(.88,1.08,22)],.066,12),True)


def clock_tower(builder,site):
    cy=site["depth"]/2
    z=site["eaves"]+2.24
    add=builder.sub("Roof","两重檐八角钟楼与四面机械钟", "photo_form_dimension_estimated")
    for base,r,h in ((z-.92,CLOCK_BODY_RADIUS,.99),(z+.07,CLOCK_BODY_RADIUS,.40),(z+1.46,CLOCK_BODY_RADIUS,.205),
                     (z+1.78,1.27,1.23)):
        add("stone",loft([ellipse(0,cy,base,r,r,8,math.pi/8),ellipse(0,cy,base+h,r,r,8,math.pi/8)]))
    tower_roof(add,0,cy,z+1.58,2.13,.48)
    tower_roof(add,0,cy,z+2.99,1.57,1.14)
    add("trim",turned(0,cy,[(z+4.09,.21),(z+4.31,.17),(z+4.47,.086),(z+4.62,.026)],30),True)
    for face_index in range(8):
        theta=face_index*math.pi/4
        dirx,diry=math.cos(theta),math.sin(theta)
        u=(diry,-dirx)

        def point(x,y,h):
            return (u[0]*x+dirx*y, cy+u[1]*x+diry*y, h)

        face=1.27*math.cos(math.pi/8)
        clock_z=z+2.41
        disk=Point(0,clock_z).buffer(.501,quad_segs=38)
        radial=CLOCK_BODY_RADIUS*math.cos(math.pi/8)
        hw=CLOCK_BODY_RADIUS*math.sin(math.pi/8)
        sash_width=hw-.117
        glazing=box(-sash_width,z+.51,sash_width,z+1.425)

        def local_add(material, mesh, smooth=False):
            add(material,{"vertices":[point(*p) for p in mesh["vertices"]],"faces":mesh["faces"]},smooth)

        wall(local_add,box(-hw,z+.403,hw,z+1.54).difference(glazing),"xz",radial,1,.115)
        window(local_add,glazing,"xz",radial-.032,1,3,2)
        sill(local_add,"xz",radial,1,-sash_width,sash_width,z+.51)
        if face_index%2:
            continue
        for color,geometry,lo,hi in (("sash",disk,face-.016,face+.07),
                                     ("stone",disk.buffer(-.057),face+.069,face+.10),
                                     ("trim",disk.difference(disk.buffer(-.032)),face+.08,face+.137)):
            m=prism(geometry,lo,hi,"xz")
            add(color,{"vertices":[point(*p) for p in m["vertices"]],"faces":m["faces"]})
        for i in range(12):
            q=i*math.tau/12
            add("sash",tube([point(.355*math.sin(q),face+.107,clock_z+.355*math.cos(q)),
                             point(.40*math.sin(q),face+.117,clock_z+.40*math.cos(q))],.019,12))
        for x,h in ((-.22,.13),(.286,.147)):
            add("sash",tube([point(0,face+.136,clock_z),point(x,face+.136,clock_z+h)],.026,14))
