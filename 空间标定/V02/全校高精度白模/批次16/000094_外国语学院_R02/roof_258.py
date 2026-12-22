"""A flat upper deck and the large glazed cover visible over the interior court."""
from data_258 import DOC, LOBBY, ORTHO, PLAN, ROOF, WEST
from mesh_258 import Face, MeshBuffer


def roof_deck(builder):
    x0,x1,y0,y1=LOBBY
    roof,parapet,curb,pitchframe,panes,services=(MeshBuffer() for _ in range(6))
    sections=[(-.215,x0,-.218,52.13),(x1,32.66,-.218,52.23),
              (x0,x1,-.218,y0),(x0,x1,y1,52.14)]
    for a,b,c,d in sections:
        roof.box(a,b,c,d,ROOF-.252,ROOF,"roof")
    points=tuple((x+dx,y+dy) for (x,y),(dx,dy) in zip(PLAN,((-.14,-.15),(.14,-.15),(.14,.15),(-.14,.15))))
    for i,(a,b) in enumerate(zip(points,points[1:]+points[:1])):
        face=Face(a,b)
        for l,r in ((.006,face.length-.005),):
            face.band(parapet,l,r,ROOF-.064,ROOF+.61,-.043,.234,"panelling")
            face.band(parapet,l,r,ROOF+.610,ROOF+.738,-.079,.292,"stone_light")
    zone=((x0-.046,y0-.062),(x1+.062,y0-.062),(x1+.062,y1+.049),(x0-.046,y1+.049))
    for a,b in zip(zone,zone[1:]+zone[:1]):
        f=Face(a,b)
        f.band(curb,.004,f.length-.005,ROOF-.176,ROOF+.234,-.183,.026,"stone")
        f.band(curb,.004,f.length-.005,ROOF+.231,ROOF+.329,-.213,.056,"frame")
    mid=(x0+x1)/2
    def top(x):
        return ROOF+.344+.49*(1-abs(x-mid)/((x1-x0)/2.))
    n_axes,m_axes=8,11
    xx=[x0+(x1-x0)*i/n_axes for i in range(n_axes+1)]
    yy=[y0+(y1-y0)*j/m_axes for j in range(m_axes+1)]
    for x in xx:
        pitchframe.tube([(x,y0-.021,top(x)),(x,y1+.022,top(x))],.062,"iron",n=8)
    for y in yy:
        for x,yx in ((x0,mid),(mid,x1)):
            pitchframe.tube([(x,y,top(x)),(yx,y,top(yx))],.053,"frame",n=8)
    for i,(a,b) in enumerate(zip(xx,xx[1:])):
        for j,(c,d) in enumerate(zip(yy,yy[1:])):
            l,r=a+.022,b-.022
            pts=[(l,c+.02,top(l)+.021),(r,c+.02,top(r)+.021),
                 (r,d-.02,top(r)+.021),(l,d-.02,top(l)+.021)]
            pts.extend([(x,y,z-.04) for x,y,z in pts[:]])
            panes.add(pts,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],
                      "glass_light" if (i+2*j)%4==0 else "glass_mid")
    # Small raised rooms and fan plinths that flank the light court.
    for a,b,c,d,h in ((25.41,30.19,39.26,46.78,1.20),(26.48,29.21,33.81,38.04,.64),
                       (15.82,21.79,40.42,47.48,.927)):
        services.box(a,b,c,d,ROOF-.007,ROOF+h-.13,"mortar")
        services.box(a-.08,b+.08,c-.08,d+.08,ROOF+h-.135,ROOF+h,"stone")
    for i in range(6):
        y=18.47+i*3.40
        services.lathe(6.70,y,[(ROOF-.006,.157),(ROOF+.118,.186),(ROOF+.386,.133),
                              (ROOF+.448,.226),(ROOF+.526,.219)],"equipment",16)
    for i in range(5):
        services.box(25.76,26.93,19.6+i*2.37,20.49+i*2.37,ROOF-.008,ROOF+.61,"equipment")
    for name,mesh,role,source,status in (
        ("roof-flat-deck",roof,"roof",(ORTHO,DOC),"photo_estimated"),
        ("roof-eave-and-coping",parapet,"roof_eave",(ORTHO,WEST),"photo_estimated"),
        ("roof-258-skylight-curb",curb,"roof",(ORTHO,),"photo_estimated"),
        ("roof-258-skylight-frame",pitchframe,"roof_truss",(ORTHO,),"photo_estimated"),
        ("roof-258-skylight-glass",panes,"window",(ORTHO,),"photo_estimated"),
        ("roof-258-service-housings",services,"roof_equipment",(ORTHO,),"inferred")
    ):
        builder.emit(name,name,mesh,role,source,status,"",None,group="258 | 屋面")
