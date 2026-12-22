"""277 exterior balconies, masonry grilles and roof edge assemblies."""

import math

import build124 as b
from elevation32 import NW, PLATE, TERMINAL_N_D, TERMINAL_N_X, mark, parts_to_remove


def rect_grid_transform(rects, depth, transform):
    xs=sorted({x for r in rects for x in r[:2]})
    zs=sorted({z for r in rects for z in r[2:]})
    good=set()
    for i,(a,c) in enumerate(zip(xs,xs[1:])):
        for j,(d,e) in enumerate(zip(zs,zs[1:])):
            x,z=(a+c)/2,(d+e)/2
            if any(b.in_rect(x,z,r) for r in rects):
                good.add((i,j))
    vertices,faces=b.profile_grid(xs,zs,*depth,good)
    return [transform((x,d,z)) for x,z,d in vertices],[tuple(reversed(f)) for f in faces]


def side_balcony(label,a,edge,bounds):
    u0,u1=bounds
    _,frame=b.edge_basis(a,edge)
    z=b.Z[1]
    depth=1.19 if label=="east" else .96
    rail_z=z+.91
    group="L2"
    outer=-depth
    base=[(u0,u1,outer-.045,0.,z-.186,z),(u0,u1,0.,.118,z-.186,z-.039)]
    b.blocks(label+"-terrace-deck",base,"stone_light","balcony",group,transform=frame,
             walk="support",sources=PLATE,status="photo_estimated")
    edges=[(u0-.028,u1+.025,outer-.065,outer+.086,z-.163,z-.116)]
    b.blocks(label+"-terrace-fascia",edges,"stonewashed","balcony",group,transform=frame,
             sources=PLATE,status="photo_estimated")
    for i,u in enumerate((u0+.33,(u0+u1)/2,u1-.32),1):
        profile=[(.117,z-.173),(outer+.101,z-.173),(.117,z-.55)]
        verts=[frame((x,d,h)) for x in (u-.086,u+.086) for d,h in profile]
        faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
        b.mesh(f"{label}-terrace-corbel-{i}",verts,faces,"stone_light","balcony",group,
               sources=PLATE,status="photo_estimated")
    y0,y1=outer-.029,outer+.088
    b.blocks(label+"-fret-parapet-bands",
           [(u0-.040,u1+.046,y0-.035,y1+.032,z+.723,z+.839),
            (u0-.025,u1+.043,y0-.03,y1+.027,z,z+.144)],
           "stonewashed","railing",group,transform=frame,walk="obstacle",
           sources=PLATE,status="photo_estimated")
    modules=8 if label=="east" else 5
    pitch=(u1-u0)/modules
    rectangles=[]
    for i in range(modules):
        a1,a2=u0+i*pitch,u0+(i+1)*pitch
        d=pitch/6
        # Stepped profile joins the base, top and neighboring module.
        rectangles.extend([(a1,a1+d*.60,z+.11,z+.75),
                  (a1+d*.49,a2-d*.80,z+.231,z+.295),
                  (a1+d*2.33,a1+d*2.90,z+.259,z+.588),
                  (a1+d*2.33,a2-d*.33,z+.521,z+.588),
                  (a2-d*.96,a2-d*.40,z+.525,z+.748),
                  (a1+d*3.95,a2-d*.46,z+.360,z+.431),
                  (a1+d*3.52,a1+d*4.06,z+.364,z+.548),
                  (a2-d*.26,a2,z+.11,z+.751)])
    status="photo_estimated" if label=="west" else "inferred"
    b.mesh(label+"-terrace-square-fret",*rect_grid_transform(rectangles,(y0,y1),frame),
           "stone_light","railing",group,walk="obstacle",sources=PLATE,status=status)
    returns=[]
    for u in (u0,u1):
        returns += [(u-.067,u+.067,outer-.065,.060,z,z+.71),
                    (u-.098,u+.098,outer-.082,.066,z+.71,rail_z)]
    b.blocks(label+"-terrace-returns",returns,"brick_aged","railing",group,transform=frame,
             walk="obstacle",sources=PLATE,status="photo_estimated")
    hz=b.Z[2]-.043
    length=.93 if label=="east" else .68
    b.blocks(label+"-terrace-overhang-slab",[(u0-.156,u1+.174,-length,.130,hz-.111,hz)],
             "stone_light","soffit","L3",transform=frame,sources=PLATE,status="photo_estimated")
    b.blocks(label+"-terrace-overhang-drip",[(u0-.16,u1+.17,-length-.029,-length+.050,hz-.138,hz+.008)],
             "stonewashed","soffit","L3",transform=frame,sources=PLATE,status="photo_estimated")


def north_railing():
    z=b.Z[1]
    for key,x0,x1,outer0,outer1 in [("west",13.06,b.PX0-.04,TERMINAL_N_X,13.06),
                                       ("east",b.PX1+.04,30.72,30.72,43.31)]:
        y0,y1=10.96,11.143
        w=x1-x0
        count=math.floor(w/.238)
        geometry=[]
        for j in range(count):
            x=x0+(j+.5)*w/count
            geometry.append(b.ring_plate_data(x,(y0+y1)/2,z+.106,z+.765,
                  [(0,.077),(.13,.073),(.24,.047),(.45,.067),(.57,.064),(.84,.041),(1,.062)]))
        b.mesh("north-"+key+"-short-balusters",*b.combine(geometry),"stonewashed","railing","L2",
               walk="obstacle",sources=NW,status="photo_estimated")
        b.blocks("north-"+key+"-short-caps",[(x0-.039,x1+.056,y0-.045,y1+.063,z+.764,z+.883),
                (x0-.040,x1+.056,y0-.043,y1+.064,z,z+.108)],"stone_light","railing","L2",
                walk="obstacle",sources=NW,status="photo_estimated")
        b.blocks("north-"+key+"-small-returns",[(x-.067,x+.067,b.D,11.002,z,z+.883) for x in (x0,x1)],
                "brick_aged","railing","L2",walk="obstacle",sources=NW,status="photo_estimated")
        if key=="west":
            windowed_gallery(outer0,outer1)
        else:
            b.box("north-"+key+"-balcony-solid-apron",(outer0,outer1,10.982,11.148,z,z+.832),
                  "brick_aged","railing","L2",walk="obstacle",sources=NW,status="inferred")
            b.box("north-"+key+"-balcony-stone-coping",(outer0-.012,outer1+.019,10.927,11.191,z+.832,z+.905),
                  "stonewashed","railing","L2",walk="obstacle",sources=NW,status="inferred")


def windowed_gallery(xa,xb):
    a,e=(xb,11.149),(xa,11.149)
    lo,hi=b.Z[1],b.Z[2]-.076
    span=xb-xa
    bay=span/3
    cuts=[b.aperture((n+.5)*bay,bay-.31,lo+.36,2.14) for n in range(3)]
    frame=b.panel("northwest-glazed-gallery-brick",a,e,lo,hi,.176,cuts,"L2",
                  mat="brick_aged",sources=NW,state="photo_estimated")
    for i,cut in enumerate(cuts,1):
        b.masonry_window(f"northwest-glazed-gallery-{i}",frame,cut,"L2",special=True,sources=NW)
    b.box("northwest-glazed-gallery-top-edge",(xa-.015,xb+.018,10.945,11.169,hi-.068,hi+.030),
          "stonewashed","trim","L2",sources=NW,status="photo_estimated")
    for j,x in enumerate((xa,xb),1):
        b.box(f"northwest-glazed-gallery-return-{j}",(x-.038,x+.037,b.D-.014,11.11,lo,hi),
              "brick_aged","trim","L2",sources=NW,status="inferred")


def ring_cell(a,c,mid,low,top,depth,r):
    cx=(a+c)/2
    outer=[(cx,low),(c,low),(c,mid),(c,top),
           (cx,top),(a,top),(a,mid),(a,low)]
    hole=[(cx,mid-r),(cx+r*.5,mid-r*.5),(cx+r,mid),(cx+r*.5,mid+r*.5),
          (cx,mid+r),(cx-r*.5,mid+r*.5),(cx-r,mid),(cx-r*.5,mid-r*.5)]
    pts=outer+hole
    verts=[(x,y,z) for y in depth for x,z in pts]
    faces=[]
    for i in range(8):
        j=(i+1)%8
        faces.extend(((i,j,j+8,i+8),(i+16,i+24,j+24,j+16),(i,i+16,j+16,j),(i+8,j+8,j+24,i+24)))
    return verts,faces


def diamond_inserts():
    floor=b.Z[2]
    for key,x0,x1 in (("west",12.02,b.PX0-.027),("east",b.PX1+.027,31.71)):
        n0,n1=10.632,10.808
        mid,lo,hi=floor+.483,floor+.163,floor+.798
        first=(x0+x1)/2-.62
        centers=[first,first+.346,first+.934,first+1.28]
        holes=[]
        for j,x in enumerate(centers):
            r=.127
            holes.append(ring_cell(x-.173,x+.173,mid,lo,hi,(n0,n1),r))
            out=[(x,mid-r-.019),(x+r+.019,mid),(x,mid+r+.019),(x-r-.019,mid)]
            inn=[(x,mid-r+.017),(x+r-.017,mid),(x,mid+r-.017),(x-r+.017,mid)]
            verts=[(cx,y,z) for y in (n1-.009,n1+.031) for cx,z in out+inn]
            ff=[]
            for i in range(4):
                k=(i+1)%4
                ff += [(i,k,k+4,i+4),(i+8,i+12,k+12,k+8),
                       (i,i+8,k+8,k),(i+4,k+4,k+12,i+12)]
            b.mesh(f"north-{key}-glazed-flower-{j+1}",verts,ff,"roof_edge_glaze","railing","L3",
                   sources=NW,status="photo_estimated")
            b.blocks(f"north-{key}-glazed-flower-cross-{j+1}",[
                (x-.104,x+.104,n1-.070,n1+.016,mid-.010,mid+.010),
                (x-.010,x+.010,n1-.071,n1+.017,mid-.103,mid+.103)],
                "roof_edge_glaze","railing","L3",sources=NW,status="photo_estimated")
        b.mesh(f"north-{key}-diamond-apron-body",*b.combine(holes),"brick_aged","railing","L3",
              walk="obstacle",sources=NW,status="photo_estimated")
        left=centers[0]-.173
        right=centers[-1]+.173
        inner_left,inner_right=centers[1]+.173,centers[2]-.173
        b.blocks(f"north-{key}-diamond-apron-solids",[(a,c,n0,n1,lo,hi)
                 for a,c in [(x0,left),(inner_left,inner_right),(right,x1)]],"brick_aged","railing","L3",
                 walk="obstacle",sources=NW,status="photo_estimated")
        b.blocks(f"north-{key}-diamond-apron-caps",[(x0-.036,x1+.036,n0-.04,n1+.043,floor,lo),
                (x0-.032,x1+.034,n0-.036,n1+.046,hi,floor+.895)],"stone_light","railing","L3",
                walk="obstacle",sources=NW,status="photo_estimated")
        b.blocks(f"north-{key}-diamond-apron-returns",[(x-.047,x+.047,b.D,n0+.02,floor,floor+.89)
                 for x in (x0,x1)],"brick_aged","railing","L3",walk="obstacle",sources=NW,
                 status="photo_estimated")


def curved_tile_skin(cid,corners,count,curve,sources=NW):
    aa,bb,cc,dd=[b.Vector(p) for p in corners]
    strips,rows=count*6,10
    verts=[]
    for j in range(rows+1):
        v=j/rows
        for i in range(strips+1):
            u=i/strips
            pt=aa.lerp(bb,u).lerp(dd.lerp(cc,u),v)
            pt.z+=curve*(1-v)*abs(2*u-1)**3
            pt.z+=.028*max(0,math.cos(2*math.pi*u*count))**1.2
            verts.append(tuple(pt))
    k0=len(verts)
    verts+= [(x,y,z-.104) for x,y,z in verts]
    faces=[]
    width=strips+1
    for j in range(rows):
        for i in range(strips):
            s=j*width+i
            f=(s,s+1,s+1+width,s+width)
            faces.extend((f,tuple(k0+n for n in reversed(f))))
    border=list(range(width))
    border += [j*width+strips for j in range(1,rows+1)]
    border += [rows*width+i for i in range(strips-1,-1,-1)]
    border += [j*width for j in range(rows-1,0,-1)]
    faces += [(j,j+k0,k+k0,k) for j,k in zip(border,border[1:]+border[:1])]
    if (bb-aa).cross(dd-aa).z<0:
        faces=[tuple(reversed(f)) for f in faces]
    b.mesh(cid,verts,faces,"roof_edge_glaze","roof","Roof",sources=sources,status="photo_estimated")


def porch_canopy():
    left,right=b.PX0-.58,b.PX1+.51
    y0,y1=10.079,b.PYN+.85
    wall_z,eave=26.675,26.092
    nw,ne=(left,y1,eave),(right,y1,eave)
    sw,se=(left,y0,eave+.15),(right,y0,eave+.15)
    a=(left+.86,10.41,wall_z)
    c=(right-.84,10.41,wall_z)
    curved_tile_skin("porch-hip-north-tiles",[nw,ne,c,a],46,.097)
    curved_tile_skin("porch-hip-west-tiles",[sw,nw,a,(a[0]-.082,a[1]-.033,a[2]-.015)],11,.097)
    curved_tile_skin("porch-hip-east-tiles",[ne,se,(c[0]+.083,c[1]-.03,c[2]-.015),c],11,.097)
    curved_tile_skin("porch-hip-rear-tiles",[se,sw,a,c],44,.038)
    for j,(s,t) in enumerate(((nw,a),(ne,c),(sw,a),(se,c)),1):
        s=(s[0],s[1],s[2]+.093)
        b.tube(f"porch-hip-miter-cap-{j}",[s,t],.060,"roof_edge_glaze","roof","Roof",sources=NW,
               status="photo_estimated")
    b.tube("porch-hip-ridge",[a,c],.079,"roof_edge_glaze","roof","Roof",sources=NW,status="photo_estimated")
    b.blocks("porch-hip-pale-soffit",[(left+.015,right-.015,b.D+.18,y1-.036,eave-.167,eave-.045),
                (left+.015,left+.31,y0+.031,b.D+.18,eave-.14,eave+.093),
                (right-.309,right-.015,y0+.031,b.D+.18,eave-.14,eave+.093)],
                "stone_light","soffit","Roof",sources=NW,status="photo_estimated")
    b.blocks("porch-hip-painted-fascia",[(left+.011,right-.012,y1-.092,y1-.013,eave-.168,eave+.005),
                (left+.016,left+.100,y0+.015,y1-.055,eave-.135,eave+.064),
                (right-.097,right-.012,y0+.015,y1-.055,eave-.135,eave+.064)],
             "wood_stained","trim","Roof",sources=NW,status="photo_estimated")
    ends=[]
    for j in range(46):
        u=(j+.5)/46
        h=eave+.022+.097*abs(2*u-1)**3
        x=left+(right-left)*u
        ends.append(b.tube_data([(x,y1-.020,h),(x,y1+.032,h-.012)],.048,10))
    for xs,sgn in ((left,-1),(right,1)):
        for j in range(11):
            t=(j+.55)/11
            y=y0+(y1-y0)*t
            h=eave+.15*(1-t)+.097*abs(2*t-1)**3
            ends.append(b.tube_data([(xs-.019*sgn,y,h+.021),(xs+.039*sgn,y,h-.01)],.043,10))
    b.mesh("porch-hip-ceramic-drips",*b.combine(ends),"roof_edge_glaze","trim","Roof",sources=NW,
           status="photo_estimated")


def terminal_glazed_eave():
    x0,x1=-.31,TERMINAL_N_X+.23
    y0=b.D-.376
    y1=b.D+TERMINAL_N_D+.54
    z=b.TOP-.025
    curved_tile_skin("northwest-green-roof-edge",[(x0,y1,z),(x1,y1,z),
          (x1-.06,y0,z+.354),(x0+.075,y0,z+.354)],29,.061)
    b.box("northwest-eave-exposed-soffit",(x0,x1,b.D+TERMINAL_N_D-.078,y1-.019,z-.155,z-.062),
          "stone_light","soffit","Roof",sources=NW,status="photo_estimated")
    b.box("northwest-eave-wood-edge",(x0,x1,y1-.083,y1-.010,z-.155,z+.002),
          "wood_stained","trim","Roof",sources=NW,status="photo_estimated")


def west_gallery_tiled_eave():
    x0,x1=TERMINAL_N_X-.022,b.PX0-.18
    y0,y1=10.56,11.42
    z=22.78
    curved_tile_skin("west-gallery-green-edge",[(x0,y1,z),(x1,y1,z),
          (x1,y0,z+.273),(x0,y0,z+.273)],round((x1-x0)/.224),.037)
    b.box("west-gallery-green-edge-soffit",(x0,x1,10.8,y1-.015,z-.111,z-.06),
          "stone_light","soffit","Roof",sources=NW,status="photo_estimated")


def fit_balconies():
    north_railing()
    diamond_inserts()
    side_balcony("east",(b.W,0),(b.W,b.N),(6.36,11.64))
    side_balcony("west",(0,b.D),(0,0),(b.D-8.93,b.D-5.31))
