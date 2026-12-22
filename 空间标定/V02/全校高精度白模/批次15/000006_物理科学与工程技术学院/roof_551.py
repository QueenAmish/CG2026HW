"""Hipped tile roof, flat wing roofs with narrow tiled eaves, and the 2026 entrance."""
import math

from data_551 import (FLOORS, MAIN_EAVE, WING_EAVE, MAIN_RIDGE, MAIN_ENTRY, NORTH_ENTRY,
                      FREEZE, PLAN, SURVEY, PHOTO, SCOPE, ROOF_AERIAL)
from facade_551 import Face, wall_block
from geometry_551 import MeshBuffer
from relief_551 import profile, pier_courses


def mix(a,b,t):
    return tuple(p+(q-p)*t for p,q in zip(a,b))


def roof_height(outer, inner, along, up):
    x,y = mix(mix(*outer,along),mix(*inner,along),up)
    z0 = MAIN_EAVE+.235+.48*abs(2*along-1)**5
    # The lower courses flatten and lift softly at the four eave corners.
    z=z0+(MAIN_RIDGE-z0)*(up*(.70+.30*up))
    return x,y,z


def sweep_eave(mesh,edge,face,shape,material):
    width=len(shape)
    vertices=[(x+face.n[0]*d,y+face.n[1]*d,z+h) for x,y,z in edge for d,h in shape]
    polys=[]
    for j in range(len(edge)-1):
        for k in range(width):
            n=(k+1)%width
            polys.append((j*width+k,j*width+n,(j+1)*width+n,(j+1)*width+k))
    pts_last=len(vertices)-width
    polys.extend((tuple(range(width-1,-1,-1)),tuple(range(pts_last,len(vertices)))))
    mesh.add(vertices,polys,material)


def eave_assembly(face,path,soffit,beams,corner_mark):
    sweep_eave(soffit,path,face,[(-.034,-.058),(.105,-.053),(.111,-.132),(.072,-.172),
                                (-.015,-.179),(-.033,-.113)],"stone")
    sweep_eave(soffit,path,face,[(.060,-.142),(.132,-.136),(.208,-.193),(.305,-.205),
                                (.342,-.247),(.286,-.274),(.087,-.236),(.057,-.201)],"stone_light")
    sweep_eave(soffit,path,face,[(.178,-.173),(.410,-.209),(.677,-.286),(1.03,-.305),
                                (1.11,-.348),(.83,-.397),(.545,-.338),(.268,-.257)],"plaster")
    sweep_eave(soffit,path,face,[(.865,-.36),(1.108,-.328),(1.139,-.431),
                                (1.119,-.578),(.965,-.575),(.942,-.478)],"panelling")
    step=lambda v: (.15+.48*abs(2*v-1)**5)+MAIN_EAVE+.085
    supports=max(2,int(face.length/3.85))
    for i in range(supports):
        ratio=(i+.5)/supports
        width=.305 if i%3 else .37
        at=ratio*face.length
        z=step(ratio)
        profile(face,beams,at-width/2,at+width/2,
                [(.06,z-.176),(.19,z-.127),(.49,z-.181),(.77,z-.264),
                 (1.23,z-.422),(1.29,z-.561),(1.11,z-.602),(.96,z-.526),
                 (.75,z-.471),(.64,z-.380),(.44,z-.347),(.24,z-.302)],"stone_dark")
        profile(face,beams,at-.133,at+.133,[(.69,z-.303),(1.12,z-.396),
                 (1.29,z-.50),(1.30,z-.645),(1.14,z-.591),(1.05,z-.482),(.82,z-.428)],"stone")
    for s in (.52,face.length-.52):
        z=step(s/face.length)
        for j in range(3):
            f=j*.091
            profile(face,beams,s-.245-j*.040,s+.245+j*.040,
                    [(.04+f,z-.145-f),(.29+f,z-.150-f),(.50+f,z-.217-f),
                     (.60+f,z-.285-f),(.70+f,z-.341-f),(.80+f,z-.377-f),
                     (1.16,z-.417-f),(1.40,z-.573-f),(1.39,z-.651-f),
                     (1.11,z-.611-f),(.86+f,z-.529-f),(.69+f,z-.470-f),
                     (.53+f,z-.364-f),(.27+f,z-.306-f)],"stone")
        head=z+.083
        wall_block(corner_mark,face,s-.225,s+.225,head,head+.28,.046,.32,"ridge")
        wall_block(corner_mark,face,s-.19,s+.19,head+.268,head+.325,.066,.31,"roof")
        for i in (-1,1):
            x=s+i*.101
            stroke=[(x-.081,head+.064),(x+.073,head+.064),(x+.073,head+.229),
                    (x-.070,head+.229),(x-.070,head+.130),(x+.004,head+.130),
                    (x+.004,head+.175)]
            corner_mark.tube([face.p(a,b,.041) for a,b in stroke],.013,"stone_dark",n=7)


def main_roof(builder):
    corners=((12.66,4.10),(53.48,4.10),(52.77,27.27),(12.66,27.27))
    r0,r1=(22.56,15.64),(43.30,15.64)
    ridge_sides=((r0,r1),(r1,r1),(r1,r0),(r0,r0))
    sources=(SURVEY,PHOTO,SCOPE,ROOF_AERIAL)
    structure,cover,caps,fascia,brackets,terminals= (MeshBuffer() for _ in range(6))
    roof_vertices, roof_faces, index = [], [], {}
    def register(point):
        key=tuple(round(q,7) for q in point)
        if key not in index:
            index[key]=len(roof_vertices)
            roof_vertices.append(point)
        return index[key]
    for i,(left,right) in enumerate(zip(corners,corners[1:]+corners[:1])):
        out=(left,right)
        inner=ridge_sides[i]
        f=lambda u,v: roof_height(out,inner,u,v)
        count=max(26,round(math.dist(left,right)/.32))
        path=[f(n/38,0) for n in range(39)]
        eave_assembly(Face(left,right),path,fascia,brackets,terminals)
        for row in range(28):
            lo,hi=row/28,min(.997,(row+1)/28)
            for col in range(count):
                a,b=col/count,(col+1)/count
                # Barrel courses vary in section. The overlap reads from the eave.
                pos=col/count
                span=(.025+.065*math.sin(math.pi*((row%2)*.16+.30)))
                if col not in (0,count-1):
                    coords=[]
                    for up,offset in ((lo,.009),(hi,.005)):
                        for k in range(6):
                            x,y,z=f(pos+(k-2.5)*.54/(5*count),up)
                            coords.append((x,y,z+offset+span*math.sin(math.pi*k/5)))
                    cover.add(coords,[(k,k+1,k+7,k+6) for k in range(5)],"tile",True)
        for q in range(0,count,1):
            x,y,z=f((q+.5)/count,0)
            a,b,c=f((q+.5)/count,.019)
            cover.tube([(x,y,z+.007),(a,b,c+.014)],.060,"tile",n=8)
        resolution, courses = 48, 26
        for row in range(courses):
            v0,v1=row/courses,(row+1)/courses
            for col in range(resolution):
                a,b=col/resolution,(col+1)/resolution
                face_ids=tuple(dict.fromkeys(register(p) for p in (f(a,v0),f(b,v0),f(b,v1),f(a,v1))))
                if len(face_ids)>=3:
                    roof_faces.append(face_ids)
        for col in range(resolution):
            a,b=col/resolution,(col+1)/resolution
            p,q=f(a,0),f(b,0)
            eave_bottom=(p[0],p[1],p[2]-.19),(q[0],q[1],q[2]-.19)
            structure.add([p,q,*eave_bottom],[(1,0,2,3)],"roof")
        caps.tube([tuple(q if d<2 else q+.081 for d,q in enumerate(f(0,k/22)))
                   for k in range(23)],.121,"ridge",n=11)
    n=len(roof_vertices)
    structure.add(roof_vertices+[(x,y,z-.19) for x,y,z in roof_vertices],
                  roof_faces+[tuple(n+i for i in reversed(face)) for face in roof_faces],"roof")
    # Caps at the principal ridge and four corners cover the last trimmed tile course.
    ridge=[(r0[0]+(r1[0]-r0[0])*j/30,r0[1],MAIN_RIDGE+.12+.18*abs(2*j/30-1)**7)
           for j in range(31)]
    caps.tube(ridge,.158,"ridge",n=12)
    for x,sign in ((r0[0],-1),(r1[0],1)):
        caps.tube([(x,r0[1],MAIN_RIDGE+.21),(x+.35*sign,r0[1],MAIN_RIDGE+.30),
                   (x+.53*sign,r0[1],MAIN_RIDGE+.405)],.10,"ridge",n=10)
    ceiling=MeshBuffer()
    ceiling.prism(list(PLAN[2:4])+[PLAN[8],(PLAN[2][0],PLAN[8][1])],
                  MAIN_EAVE-.18,MAIN_EAVE+.015,"plaster")
    settings=(("main-structure",structure,"roof"),("main-tile-courses",cover,"roof_tile"),
              ("main-hips-and-ridge",caps,"roof_ridge"),("main-eaves-and-fascia",fascia,"roof_eave"),
              ("main-eave-brackets",brackets,"roof_bracket"),("main-eave-terminals",terminals,"roof_eave"),
              ("main-roof-bearing",ceiling,"roof"))
    for key,mesh,role in settings:
        builder.emit("roof-"+key,key.replace("-"," "),mesh,role,sources,"photo_estimated","",None,
                     group="551 | Roof")


def wing_roof(builder,label,poly,inner_indices):
    roof=MeshBuffer()
    trim,detail=MeshBuffer(),MeshBuffer()
    roof.prism(poly,WING_EAVE-.02,WING_EAVE+.18,"roof")
    for i,(left,right) in enumerate(zip(poly,poly[1:]+poly[:1])):
        if i in inner_indices:
            continue
        f=Face(left,right)
        wall_block(trim,f,0,f.length,WING_EAVE+.12,WING_EAVE+.59,-.035,.18,"stone")
        wall_block(trim,f,0,f.length,WING_EAVE+.53,WING_EAVE+.64,-.27,.18,"stone_light")
        wall_block(trim,f,0,f.length,WING_EAVE+.39,WING_EAVE+.50,-.24,.00,"panelling")
        for k in range(max(1,round(f.length/.31))):
            s=min(f.length-.08,.13+.31*k)
            trim.tube([f.p(s,WING_EAVE+.626,-.34),f.p(s,WING_EAVE+.74,.20)],.064,"tile",n=9)
    if label=="east":
        for x,y,r in ((61.28,1.96,.56),(60.55,20.65,.38),(63.31,28.43,.31)):
            p=WING_EAVE+.175
            detail.lathe(x,y,[(p,r*.8),(p+.12,r*.77),(p+.46,r*.77),(p+.56,r*.91),
                              (p+.62,r),(p+.75,r*.77)],"stone",24)
            for j in range(14):
                a=j*math.tau/14
                b=math.tau/14*.34+a
                q=WING_EAVE+.185
                detail.prism([(x+.85*r*math.cos(t),y+.85*r*math.sin(t)) for t in (a,b)]+
                              [(x+.98*r*math.cos(t),y+.98*r*math.sin(t)) for t in (b,a)],
                              q+.31,q+.48,"frame")
        for j in range(3):
            x,y=58.90,7.12+j*2.12
            detail.box(x,x+1.29,y,y+.88,WING_EAVE+.176,WING_EAVE+.77,"equipment")
    else:
        # The lighter north deck in the aerial is kept low and separate from the tiled ridge.
        detail.box(2.11,9.82,16.10,23.9,WING_EAVE+.173,WING_EAVE+.304,"stone_light")
        for j in range(3):
            x,y=1.72+j*1.68,5.76+j*.8
            detail.box(x,x+.94,y,y+.61,WING_EAVE+.174,WING_EAVE+.71,"equipment")
    for key,mesh,role,state in (("deck",roof,"roof","photo_estimated"),
                                ("perimeter-tile",trim,"roof_eave","photo_estimated"),
                                ("vents",detail,"roof_equipment","photo_estimated" if label=="east" else "inferred")):
        builder.emit(f"roof-{label}-{key}",label+" wing "+key,mesh,role,
                     (SURVEY,SCOPE,PHOTO,ROOF_AERIAL),state,"",None,group="551 | Roof")


GLYPHS=(
    (((.21,.91),(.14,.57),(.06,.49)),((.13,.67),(.40,.67)),((.28,.93),(.27,.13)),
     ((.08,.42),(.41,.51)),((.57,.92),(.47,.68),(.40,.59)),((.50,.69),(.92,.69),(.87,.20),(.79,.14),(.69,.18)),
     ((.62,.69),(.54,.48),(.42,.34)),((.76,.69),(.70,.41),(.58,.24),(.43,.16))),
    (((.08,.79),(.42,.79)),((.08,.57),(.40,.57)),((.24,.79),(.24,.28)),
     ((.08,.24),(.41,.37)),((.52,.87),(.90,.87),(.90,.50),(.51,.50),(.52,.87)),
     ((.52,.69),(.89,.69)),((.71,.87),(.71,.20)),((.51,.37),(.91,.37)),((.47,.18),(.96,.18))),
    (((.22,.90),(.28,.80)),((.43,.91),(.48,.79)),((.77,.92),(.66,.77)),
     ((.14,.55),(.15,.74),(.85,.74),(.85,.57)),((.26,.57),(.74,.57),(.54,.39),(.52,.19),(.44,.15),(.36,.17)),
     ((.12,.36),(.91,.36))),
    (((.83,.88),(.63,.82),(.27,.79)),((.42,.79),(.28,.58),(.57,.59)),
     ((.67,.71),(.37,.42),(.21,.37),(.79,.41)),((.72,.53),(.87,.34)),
     ((.51,.40),(.50,.17),(.38,.14)),((.31,.30),(.15,.15)),((.68,.29),(.85,.15))),
)


def south_canopy(builder):
    a,b=PLAN[2],PLAN[3]
    face=Face(a,b)
    s=(MAIN_ENTRY-a[0])/face.u[0]
    z=FLOORS[0]
    canopy,sign,pier_set,brackets= (MeshBuffer() for _ in range(4))
    a,b=s-4.24,s+4.24
    profile(face,canopy,a,b,[(.26,z+2.54),(-1.60,z+2.54),(-1.84,z+2.62),
                             (-1.892,z+2.70),(-1.892,z+2.91),(.183,z+2.94)],"ivory")
    profile(face,canopy,a-.04,b+.04,[(-1.931,z+2.856),(-1.974,z+2.895),
                                     (-1.974,z+2.987),(-1.894,z+3.012),
                                     (-1.715,z+2.994),(-1.715,z+2.856)],"stone_light")
    wall_block(canopy,face,a-.044,b+.044,z+2.995,z+3.344,-1.952,-1.395,"mortar")
    wall_block(canopy,face,a-.069,b+.068,z+3.329,z+3.399,-2.015,-1.342,"stone_dark")
    wall_block(canopy,face,a+.014,b-.017,z+3.377,z+3.427,-1.971,-1.286,"brick")
    front=Face(face.p(a-.044,z,-1.953)[:2],face.p(b+.044,z,-1.953)[:2])
    pier_courses(canopy,front,z+2.996,z+3.331,course=.054,brick=.219)
    for i,x in enumerate((s-3.72,s-2.13,s+2.13,s+3.72)):
        width=.66 if i in {0,3} else .67
        wall_block(pier_set,face,x-width/2,x+width/2,z+.008,z+2.62,-.633,.077,"mortar")
        pier_front=Face(face.p(x-width/2,z,-.633)[:2],face.p(x+width/2,z,-.633)[:2])
        pier_courses(pier_set,pier_front,z+.131,z+2.57)
        wall_block(pier_set,face,x-width/2-.031,x+width/2+.031,z-.094,z+.172,-.688,.066,"stone")
        half=.248
        # Curved transition from the plastered pendant into the deep soffit.
        axial=[(x-half,z+2.351),(x-half,z+2.49),(x-.30,z+2.49),(x-.333,z+2.652),
               (x-.379,z+2.738),(x-.454,z+2.802),(x-.605,z+2.814),(x-.607,z+2.933),
               (x+.606,z+2.933),(x+.604,z+2.815),(x+.457,z+2.801),
               (x+.380,z+2.748),(x+.334,z+2.644),(x+.300,z+2.486),
               (x+half,z+2.486),(x+half,z+2.351)]
        face.prism(brackets,axial,-1.700,-.545,"ivory")
        for j,(w,h) in enumerate(((.37,.081),(.401,.101),(.501,.071),(.557,.105))):
            base=z+2.04+sum(item[1] for item in ((.37,.081),(.401,.101),(.501,.071),(.557,.105))[:j])
            wall_block(brackets,face,x-w/2,x+w/2,base,base+h,-.834-.050*j,-.493,"stone_light")
        profile(face,brackets,x-.19,x+.19,[(-.574,z+2.303),(-1.649,z+2.71),
                                           (-1.74,z+2.775),(-1.64,z+2.863),
                                           (-.525,z+2.653)],"ivory")
    for i,strokes in enumerate(GLYPHS):
        x=s+(i-1.5)*.61
        wall_block(sign,face,x-.207,x+.207,z+3.002,z+3.312,-1.985,-1.951,"frame")
        for stroke in strokes:
            sign.tube([face.p(x+(.362*u-.181),z+3.012+.282*v,-1.991) for u,v in stroke],.0099,"ivory",n=7)
    number=s-3.72
    wall_block(sign,face,number-.114,number+.114,z+1.27,z+1.432,-.653,-.632,"frame")
    for i,style in enumerate(("5","5","1")):
        line=((.73,.91),(.19,.91),(.19,.52),(.65,.52),(.73,.38),(.64,.15),(.15,.15)) if style=="5" else (
              ((.26,.71),(.58,.88),(.58,.16)))
        sign.tube([face.p(number-.085+i*.055+.046*x,z+1.280+.104*h,-.657) for x,h in line],
                  .0042,"ivory",n=7)
    for key,label,mesh,role in (
        ("main-south-canopy","South deep veranda and brick fascia",canopy,"canopy"),
        ("main-south-portal-piers","Four south door porch bearing piers",pier_set,"pilaster"),
        ("main-south-carved-corbelwork","Paired south door curved and stepped brackets",brackets,"canopy"),
        ("main-south-plaques","物理学系 / four raised plaques and number 551",sign,"sign"),
    ):
        builder.emit(key,label,mesh,role,(SURVEY,PHOTO),"photo_estimated","L1",
                     "obstacle" if role!="sign" else None,group="551 | Entrances")
    back=Face(PLAN[8],PLAN[9])
    s=(NORTH_ENTRY-PLAN[8][0])/back.u[0]
    nord=MeshBuffer()
    wall_block(nord,back,s-2.83,s+2.83,z+2.47,z+2.69,-.88,.09,"stone_light")
    wall_block(nord,back,s-2.80,s+2.80,z+2.68,z+2.76,-.83,.07,"stone")
    builder.emit("north-entry-canopy","North straight concrete porch",nord,"canopy",
                 (SURVEY,),"photo_estimated","L1","obstacle",group="551 | Entrances")


def roof(builder):
    west=(PLAN[0],PLAN[1],PLAN[2],(PLAN[2][0],PLAN[9][1]),PLAN[9])
    east=(PLAN[4],PLAN[5],PLAN[6],PLAN[7],PLAN[8],PLAN[3])
    main_roof(builder)
    wing_roof(builder,"west",west,{2})
    wing_roof(builder,"east",east,{4})
    south_canopy(builder)
