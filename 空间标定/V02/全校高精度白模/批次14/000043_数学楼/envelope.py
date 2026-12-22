"""Masonry openings, exterior joinery and the hipped tiled roof."""

import math

from building_data import EAVE, LEVELS, RIDGE, WALL
from model_geom import Shape


def solid_wall(a,b,z0,z1,holes,thickness,material):
    """A single wall mesh with open jambs, lintels, sills and a welded boundary."""
    xs = sorted(set([a,b]+[u for l,r,_,_ in holes for u in (l,r)]))
    zs = sorted(set([z0,z1]+[z for _,_,lo,hi in holes for z in (lo,hi)]))
    solid = {}
    for j,(bot,top) in enumerate(zip(zs,zs[1:])):
        for i,(l,r) in enumerate(zip(xs,xs[1:])):
            u,z=(l+r)/2,(bot+top)/2
            if not any(p<u<q and s<z<t for p,q,s,t in holes):
                solid[i,j] = (l,r,bot,top)
    vertices,faces,indices = [],[],{}
    for (i,j),(x0,x1,za,zb) in solid.items():
        coords = [(x0,0,za),(x1,0,za),(x1,0,zb),(x0,0,zb),
                  (x0,thickness,za),(x1,thickness,za),(x1,thickness,zb),(x0,thickness,zb)]
        cell = []
        for v in coords:
            if v not in indices:
                indices[v]=len(vertices)
                vertices.append(v)
            cell.append(indices[v])
        panels = [(0,1,2,3),(7,6,5,4)]
        for key,quad in [((i-1,j),(4,0,3,7)),((i+1,j),(1,5,6,2)),
                         ((i,j-1),(4,5,1,0)),((i,j+1),(3,2,6,7))]:
            if key not in solid:
                panels.append(quad)
        faces.extend(tuple(cell[k] for k in quad) for quad in panels)
    return Shape().add(vertices,faces,material)


def face_transform(s,side,plane):
    out = Shape()
    remap = {
        "south":lambda x,y,z:(x,plane+y,z), "north":lambda x,y,z:(x,plane-y,z),
        "west":lambda x,y,z:(plane+y,x,z), "east":lambda x,y,z:(plane-y,x,z),
    }[side]
    out.vertices = [remap(*p) for p in s.vertices]
    out.faces = ([tuple(reversed(f)) for f in s.faces] if side in {"north","west"} else s.faces)
    out.materials = s.materials
    return out


def window_geometry(left,right,sill,head,lights,has_transom):
    f = Shape()
    l,r,b,t = left+.012,right-.012,sill+.012,head-.012
    w=.055
    outside,inside=.115,.195
    f.box(l,l+w,outside,inside,b,t,"frame")
    f.box(r-w,r,outside,inside,b,t,"frame")
    f.box(l+w,r-w,outside,inside,b,b+w,"frame")
    f.box(l+w,r-w,outside,inside,t-w,t,"frame")
    transom = t-.33
    if has_transom:
        f.box(l+w,r-w,outside,inside,transom-w/2,transom+w/2,"frame")
    mullion_top = transom-w/2 if has_transom else t-w
    openings = []
    for i in range(lights):
        mid0=l+i*(r-l)/lights
        mid1=l+(i+1)*(r-l)/lights
        a = mid0+(w if i==0 else w/2)
        q = mid1-(w if i==lights-1 else w/2)
        openings.append((a,q,b+w,mullion_top))
        if i<lights-1:
            f.box(mid1-w/2,mid1+w/2,outside,inside,b+w,mullion_top,"frame")
    if has_transom:
        openings.append((l+w,r-w,transom+w/2,t-w))
    f.box(l+.021,l+.055,.186,.232,b+.012,t-.012,"trim")
    f.box(r-.055,r-.021,.186,.232,b+.012,t-.012,"trim")
    s=Shape()
    s.skin([(left-.087,-.117,sill+.004),(right+.087,-.117,sill+.004),
            (right+.087,.136,sill+.041),(left-.087,.136,sill+.041)],.066,"trim")
    s.box(left-.092,right+.092,-.081,.073,head,head+.078,"trim")
    g=Shape()
    for a,q,lo,hi in openings:
        g.box(a,q,.148,.161,lo,hi,"glass")
    return f,s,g


def opening_positions(p,k,side):
    z=LEVELS[k]
    windows = []
    for i,u in enumerate(p.opening_centres(side)):
        if side=="south" and k==0 and i in {5,6}:
            continue
        if side=="south":
            width = 2.05 if i in {0,11} else 2.32
            low,hi,lights,transom = .89,2.81,3,True
        elif side=="north":
            if i in {2,3,8,9}:
                width,low,hi,lights,transom = 1.53,.77,2.94,2,True
            elif i in {10,11}:
                width,low,hi,lights,transom = 1.48,1.63,2.70,2,False
            else:
                width,low,hi,lights,transom = 2.02,1.04,2.76,3,True
        elif side=="west":
            if i in {1,3}:
                continue
            width,low,hi,lights,transom = ((1.47,1.26,2.80,2,True) if i==2 else (2.04,.9,2.76,3,True))
        else:
            if i not in {0,1,2,4}:
                continue
            width,low,hi,lights,transom = ((1.86,1.19,2.82,2,True) if i==2 else (1.77,1.03,2.72,2,True))
        windows.append((i+1,u-width/2,u+width/2,z+low,z+hi,lights,transom))
    return windows


def build_envelope(m,p):
    side_config = {
        "south":(p.y0,p.x0,p.x1), "north":(p.y1,p.x0,p.x1),
        "west":(p.x0,p.isouth,p.inorth), "east":(p.x1,p.isouth,p.inorth),
    }
    outer = m.collections["envelope"]
    for k,z in enumerate(LEVELS):
        top = LEVELS[k+1] if k+1<len(LEVELS) else EAVE-.12
        low = z-.17 if k==0 else z
        level_group=m.collection(f"External envelope L{k+1}",outer)
        for side,(plane,a,b) in side_config.items():
            wins = opening_positions(p,k,side)
            holes = [x[1:5] for x in wins]
            if k==0 and side=="south":
                holes.append((p.cx-p.entry_half,p.cx+p.entry_half,LEVELS[0],LEVELS[0]+2.71))
            key=f"336-{side}-L{k+1}"
            body=face_transform(solid_wall(a,b,low,top,holes,WALL,"wall"),side,plane)
            m.add(key+"-wall","wall",body,level_group,
                  "inferred",["E08","I02"],level=k,walk="obstacle",group=side,
                  name=f"{side.title()} masonry · L{k+1}",
                  anchor_indices=(0,) if k in {0,3} and side in {"south","north"} else ())
            for position,left,right,sill,head,light_count,transom in wins:
                root=f"{key}-opening-{position:02d}"
                f,s,g=window_geometry(left,right,sill,head,light_count,transom)
                for suffix,role,shape in (("frame","window",f),("dressings","trim",s),("glazing","glazing",g)):
                    m.add(root+"-"+suffix,role,face_transform(shape,side,plane),level_group,
                          "inferred",["E08","I02"],level=k,group=side)
                # Independent audit can ray-cast through the masonry at the centre of every scheduled opening.
                hole_mid=(left+right)/2
                into=face_transform(Shape().box(hole_mid,hole_mid+.001,-.16,-.159,sill+.38,sill+.381,"frame"),side,plane)
                m.openings.append({"id":root,"wall_component":key+"-wall","side":side,"level":f"L{k+1}",
                                   "open_probe_xyz":m.world(*into.vertices[0]),
                                   "clear_width_m":right-left,"sill_z_m":sill,"head_z_m":head})
            trim=Shape()
            trim.box(a,b,-.094,0,top-.148,top-.022,"band")
            if side=="south":
                # The aerial oblique view resolves a repeated light vertical cadence. Its exact depth is designed.
                for x in p.div[1:-1]:
                    if k==0 and abs(x-p.cx)<2.15:
                        continue
                    trim.box(x-.115,x+.115,-.103,0,z+.04,top-.155,"trim")
            elif side=="north":
                for x in p.div[2:-1:2]:
                    trim.box(x-.095,x+.095,-.072,0,z+.06,top-.168,"trim")
            m.add(key+"-belt-and-piers","trim",face_transform(trim,side,plane),level_group,
                  sources=["E08","I02"],level=k,group=side)
    build_entry(m,p)
    build_roof(m,p)


def build_entry(m,p):
    q=m.collections["envelope"]
    z=LEVELS[0]
    left,right=p.cx-p.entry_half,p.cx+p.entry_half
    s=Shape()
    s.box(left-.28,left+.02,p.y0-.18,p.y0+.03,z,z+2.78,"trim")
    s.box(right-.02,right+.28,p.y0-.18,p.y0+.03,z,z+2.78,"trim")
    s.box(left-.30,right+.30,p.y0-.18,p.y0+.03,z+2.71,z+2.91,"trim")
    s.box(left+.04,p.cx-1.17,p.y0+.077,p.y0+.155,z+.02,z+2.64,"frame")
    s.box(p.cx+1.17,right-.04,p.y0+.077,p.y0+.155,z+.02,z+2.64,"frame")
    s.box(left+.25,right-.25,p.y0+.087,p.y0+.173,z+2.21,z+2.274,"frame")
    s.box(left+.25,right-.25,p.y0+.09,p.y0+.12,z+2.274,z+2.635,"glass")
    # Both framed glass leaves are held open along the exterior vestibule margins.
    for x in (p.cx-1.13,p.cx+1.13):
        s.box(x-.037,x+.037,p.y0+.14,p.y0+1.20,z+.022,z+2.18,"glass")
        for y in (p.y0+.14,p.y0+1.156):
            s.box(x-.055,x+.055,y,y+.044,z+.022,z+2.18,"frame")
        for h in (z+.022,z+2.11):
            s.box(x-.051,x+.051,p.y0+.184,p.y0+1.156,h,h+.066,"frame")
        s.rod((x-.06,p.y0+1.04,z+.88),(x-.06,p.y0+1.04,z+1.13),.016,"metal")
    m.add("336-south-entry-frame","door",s,q,sources=["E08","I02"],level=0,
          walk="obstacle",group="south",name="South vestibule / frame, transom and open leaves")
    t=Shape().box(left,right,p.y0,p.isouth,z-.055,z,"stone")
    m.add("336-south-entry-threshold","threshold",t,q,sources=["I02","I03"],level=0,
          walk="support",group="south")
    entry=Shape()
    entry.box(p.cx-2.86,p.cx+2.86,-.96,p.y0+.077,z+2.94,z+3.15,"stone")
    entry.box(p.cx-2.86,p.cx+2.86,-1.035,-.96,z+2.951,z+3.19,"trim")
    entry.box(p.cx-2.888,p.cx-2.802,-.915,p.y0+.07,z+2.95,z+3.18,"trim")
    entry.box(p.cx+2.802,p.cx+2.888,-.915,p.y0+.07,z+2.95,z+3.18,"trim")
    for x in (p.cx-2.46,p.cx+2.46):
        entry.box(x-.187,x+.187,-.82,-.50,z+.001,z+2.945,"trim")
        entry.box(x-.227,x+.227,-.861,-.459,z,z+.145,"stone")
        entry.box(x-.22,x+.22,-.846,-.467,z+2.824,z+2.945,"trim")
    m.add("336-south-portico-and-canopy","canopy",entry,q,sources=["E08","I02"],
          level=0,walk="obstacle",group="south",name="South portico / cap, supports and bases")
    for i,x in enumerate((p.cx-2.46,p.cx+2.46),1):
        m.support_checks.append({"id":f"portico-post-{i}","xyz":m.world(x,-.66,z),
                                 "support":"336-entry-upper-landing","borne":"336-south-portico-and-canopy",
                                 "base_embed_m":0})
    sign=Shape()
    sign.box(right+.38,right+.78,p.y0-.085,p.y0-.009,z+1.78,z+2.04,"band")
    # Number is a separate, small relief. Seven strokes form the reference-style building number.
    for digit,pos in zip("336",(right+.433,right+.541,right+.649)):
        stroked_digit(sign,digit,pos,p.y0-.089,z+1.835)
    m.add("336-entrance-building-number","sign",sign,q,"documented",["E01","I02"],level=0,group="south")


def stroked_digit(s,digit,x,y,z):
    def bar(a,b,l,h):
        s.box(x+a,x+b,y-.006,y,z+l,z+h,"dark")
    bar(.006,.077,.124,.135)
    bar(.013,.068,.063,.073)
    bar(.006,.077,0,.011)
    if digit!="6":
        bar(.073,.083,.075,.122)
    bar(.073,.083,.013,.062)
    if digit=="6":
        bar(0,.010,.013,.062)
        bar(0,.010,.075,.122)


def build_roof(m,p):
    # Two independent aerial views resolve the cap and the diagonals. Edge heights and profiles remain proposed display dimensions.
    col=m.collections["roof"]
    w,d=p.w,p.d
    west,east = 7.58,w-6.95
    south_ridge = d*.48
    eave_plan=[(0,0,EAVE),(w,0,EAVE),(w,d,EAVE),(0,d,EAVE)]
    sw,se,ne,nw=eave_plan
    rw,re=(west,south_ridge,RIDGE),(east,south_ridge,RIDGE)
    facets=[
        ("south",[sw,se,re,rw]),("east",[se,ne,re]),
        ("north",[ne,nw,rw,re]),("west",[nw,sw,rw]),
    ]
    fascia=Shape()
    fascia.box(.0,w,.0,.17,EAVE-.18,EAVE-.013,"roof_cap")
    fascia.box(.0,w,d-.17,d,EAVE-.18,EAVE-.013,"roof_cap")
    fascia.box(.0,.17,.17,d-.17,EAVE-.18,EAVE-.013,"roof_cap")
    fascia.box(w-.17,w,.17,d-.17,EAVE-.18,EAVE-.013,"roof_cap")
    # Projected masonry cornice and timber soffit remain physically connected to the wall line.
    fascia.box(0,w,.15,p.y0+.04,EAVE-.205,EAVE-.017,"trim")
    fascia.box(0,w,p.y1-.04,d-.15,EAVE-.205,EAVE-.017,"trim")
    fascia.box(.0,p.x0+.042,p.y0+.03,p.y1-.03,EAVE-.205,EAVE-.017,"trim")
    fascia.box(p.x1-.042,w,p.y0+.03,p.y1-.03,EAVE-.205,EAVE-.017,"trim")
    m.add("336-roof-eaves-and-soffit","roof",fascia,col,sources=["E08","I02"],group="roof")
    for side,polygon in facets:
        shape=Shape().skin(polygon,.16,"roof")
        m.add(f"336-roof-{side}-deck","roof",shape,col,"photo_estimated",["E08","E09","I02"],
              group="roof",anchor_indices=(len(polygon),len(polygon)+2) if side=="south" else (),
              name=f"Hipped roof · {side} structure")
        thick_tiles = tile_field(polygon,side)
        m.add("336-roof-"+side+"-tiles","roof_tile",thick_tiles,col,"inferred",["E08","E09","I02"],group="roof")
    hips=Shape()
    for a,b in [(sw,rw),(nw,rw),(se,re),(ne,re),(rw,re)]:
        hips.rod((a[0],a[1],a[2]+.064),(b[0],b[1],b[2]+.077),.087,"roof_cap",12)
    for x,y,z in (rw,re):
        hips.rod((x,y,z-.014),(x,y,z+.141),.091,"roof_cap",12,.069)
    m.add("336-hip-and-ridge-caps","roof_trim",hips,col,"photo_estimated",["E08","E09","I02"],group="roof")
    gutters=Shape()
    for y in (.017,d-.017):
        gutters.rod((.14,y,EAVE-.108),(w-.14,y,EAVE-.108),.059,"metal",10)
    for x,y in [(p.x0+.43,p.y0-.095),(p.x1-.46,p.y0-.092),
                (p.x0+.32,p.y1+.10),(p.x1-.38,p.y1+.10)]:
        v=(-1 if y<p.cy else 1)
        top=(x,y,EAVE-.14)
        bottom=(x,y,LEVELS[0]-.48)
        gutters.rod(bottom,top,.049,"metal",12)
        gutters.rod(top,(x,y+v*.30,EAVE-.095),.049,"metal",12)
        for z in (LEVELS[0]+1, LEVELS[1]+1, LEVELS[2]+1, LEVELS[3]+1):
            gutters.rod((x,y,z),(x,y-v*.10,z),.062,"frame",10)
    m.add("336-roof-rainwater-joinery","drainage",gutters,col,sources=["E09","I02"],group="rainwater")


def clip_halfspace(poly,index,bound,above):
    if not poly:
        return poly
    def inside(p):
        return (p[index]>=bound-1e-8 if above else p[index]<=bound+1e-8)
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ia,ib=inside(a),inside(b)
        if ia:
            out.append(a)
        if ia!=ib:
            f=(bound-a[index])/(b[index]-a[index])
            out.append(tuple(x+f*(y-x) for x,y in zip(a,b)))
    return out


def tile_field(polygon, side):
    """Bake shingled tile courses and the alternating roll ribs into editable geometry."""
    s=Shape()
    direction=1 if side in {"south","north"} else 0
    cross=1-direction
    us=[a[direction] for a in polygon]
    vs=[a[cross] for a in polygon]
    u0,u1,v0,v1=min(us),max(us),min(vs),max(vs)
    rows=math.ceil((u1-u0)/.34)
    cols=math.ceil((v1-v0)/.35)
    for i in range(rows):
        a=u0+i*(u1-u0)/rows+.005
        b=u0+(i+1)*(u1-u0)/rows-.005
        row=clip_halfspace(clip_halfspace(polygon,direction,a,True),direction,b,False)
        for j in range(cols):
            c=v0+j*(v1-v0)/cols+.006
            d=v0+(j+1)*(v1-v0)/cols-.006
            tile=clip_halfspace(clip_halfspace(row,cross,c,True),cross,d,False)
            if len(tile)<3:
                continue
            area=abs(sum(x[0]*y[1]-y[0]*x[1] for x,y in zip(tile,tile[1:]+tile[:1])))/2
            if area<.006:
                continue
            heights = .022+(j%2)*.017
            s.skin([(x,y,z+heights) for x,y,z in tile],heights+.013,"roof")
    return s

