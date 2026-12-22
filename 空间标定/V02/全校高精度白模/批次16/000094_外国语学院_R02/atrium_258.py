"""Open hall of 258 and the documented Dai Liuling bust with its surrounding fixtures."""
import gzip
import json
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from data_258 import DESIGN, ENTRY, HEIGHTS, MAIN_Y, ROOT, WEST
from fixtures_258 import box, lateral_storage, table, chair
from mesh_258 import Face, MeshBuffer


def reading_glasses(vertices,faces,loc):
    """Fit fine carved rims to the visible frontal shapes without an opaque lens."""
    surface=BVHTree.FromPolygons(vertices,faces)
    buf=MeshBuffer()
    rims=[]
    for cy,cz,w,h,tilt in ((.102,.624,.037,.022,-.084),(.014,.632,.033,.022,-.064)):
        points=[]
        steps=53
        for j in range(steps):
            a=math.tau*j/steps
            y=cy+w*math.cos(a)
            z=cz+h*math.sin(a)+(y-cy)*tilt
            hit=surface.ray_cast(Vector((-1,y,z)),Vector((1,0,0)),1.4)[0]
            if hit is None:
                raise RuntimeError("Spectacle rim crossed the bust perimeter")
            points.append((hit.x,y,z))
        depth=[sum(points[(j+k)%steps][0] for k in range(-3,4))/7 for j in range(steps)]
        rim=[(min(px+.0006,d-.0044),py,pz) for d,(px,py,pz) in zip(depth,points)]
        buf.tube([loc(*p) for p in (*rim,rim[0])],.00415,"stone",n=8)
        rims.append(rim)
    a=rims[0][len(rims[0])//2]
    b=rims[1][0]
    bridge=(((a[0]+b[0])*.5-.009,(a[1]+b[1])*.5,(a[2]+b[2])*.5+.007))
    buf.tube([loc(*q) for q in (a,bridge,b)],.0042,"stone",n=8)
    return buf


def statue(builder):
    z=HEIGHTS[0]
    x,y=23.12,MAIN_Y
    top=z+1.145
    pedestal=MeshBuffer()
    box(pedestal,x,y,z,1.10,1.736,.101,"stone")
    box(pedestal,x,y,z+.101,.942,1.621,.999,"stone_light")
    box(pedestal,x,y,z+1.097,1.012,1.691,.048,"stone")
    pfront=x-.481
    box(pedestal,pfront,y,z+.584,.024,.721,.342,"panelling")
    for i in range(7):
        box(pedestal,pfront-.020,y,z+.624+.037*i,.012,.565-.01*(i%3),.008,"ivory")
    builder.emit("atrium-dai-granite-base","Dai Liuling pedestal, stone cap and relief label",
                 pedestal,"equipment",(ENTRY,),"photo_estimated","L1","obstacle",
                 group="258 | 入口大厅")
    bust=MeshBuffer()
    asset=ROOT/"dai_bust_mesh_258.json.gz"
    with gzip.open(asset,"rt",encoding="utf8") as f:
        sculpt=json.load(f)
    span=1.47

    def placement(a,b,c):
        return (x+span*a,y+span*b,top+span*c)

    verts=[placement(*v) for v in sculpt["vertices"]]
    source=(ENTRY,"FLS-DAI-TRIPO")
    bust.add(verts,sculpt["faces"],"stone_light",True)
    obj=builder.emit("atrium-dai-carved-bust","Dai Liuling bust in neutral editable geometry",
                 bust,"exhibit",source,"photo_estimated","L1","obstacle",
                 group="258 | 入口大厅")
    obj["tripo_input_sha256"]=sculpt["input_sha256"]
    obj["bust_width_m"]=span
    obj["bust_yaw_degrees"]=sculpt["best_original_angle_deg"]
    obj["front_reference"]="258 号院楼同一戴镏龄像；侧背依据生成形体推定"
    glasses=reading_glasses(sculpt["vertices"],sculpt["faces"],placement)
    builder.emit("atrium-dai-spectacles","Thin carved spectacle rims and bridge",
                 glasses,"exhibit",source,"photo_estimated","L1",None,
                 group="258 | 入口大厅")
    flora=MeshBuffer()
    moss=(x-.545,y)
    box(flora,moss[0],moss[1],z+.004,.63,2.373,.139,"panelling")
    for s in range(41):
        theta=s*math.tau/41.
        radius=.59+.12*math.sin(11.1*s)
        bx=moss[0]+.233*math.cos(theta)
        by=moss[1]+radius*math.sin(theta)
        for i in range(4):
            a=i*math.pi*.5+theta
            points=[]
            for k in range(7):
                t=k/6
                points.append((bx+(.23*math.cos(a)*t),by+(.238*math.sin(a)*t),
                               z+.138+.316*sin_shape(t)+.026*(s%4)))
            flora.tube(points,[.016,.027,.034,.039,.036,.024,.004],"edge",n=6)
    builder.emit("atrium-bust-planter","Low layered plant foreground with supported leaves",flora,
                 "site_detail",(ENTRY,),"photo_estimated","L1","obstacle",group="258 | 入口大厅")


def sin_shape(t):
    return math.sin(t*1.95)*(.76+.23*t)


def soften_path(nodes):
    padded=[nodes[0],*nodes,nodes[-1]]
    output=[]
    for j in range(len(nodes)-1):
        a,b,c,d=padded[j:j+4]
        for i in range(7):
            t=i/7.
            output.append(tuple(.5*((2*y)+(-x+z)*t+(2*x-5*y+4*z-w)*t*t+
                            (-x+3*y-3*z+w)*t*t*t) for x,y,z,w in zip(a,b,c,d)))
    return [*output,nodes[-1]]


def ribbon(mesh,base_x,polyline,width,material,phase=0.):
    polyline=soften_path(polyline)
    coords=[]
    for i,(y,h) in enumerate(polyline):
        a=polyline[max(0,i-1)]
        b=polyline[min(i+1,len(polyline)-1)]
        dy,dz=b[0]-a[0],b[1]-a[1]
        norm=max(.001,math.hypot(dy,dz))
        wa=width*(.65+.34*math.sin(math.pi*i/max(1,len(polyline)-1)))
        for k in (-1,1):
            coords.append((base_x+.017*math.sin(i+phase),y-k*dz/norm*wa,h+k*dy/norm*wa))
    verts=coords+[(x+.062,y,z) for x,y,z in coords]
    n=len(coords)
    faces=[]
    for i in range(0,n-2,2):
        faces+= [(i,i+1,i+3,i+2),(n+i,n+i+2,n+i+3,n+i+1),
                  (i,i+2,n+i+2,n+i),(i+1,n+i+1,n+i+3,i+3)]
    faces+= [(0,n,n+1,1),(n-2,n-1,2*n-1,2*n-2)]
    mesh.add(verts,faces,material,True)


def backdrop(builder):
    z=HEIGHTS[0]
    y=MAIN_Y
    art,detail,digital=MeshBuffer(),MeshBuffer(),MeshBuffer()
    box(art,24.658,y,z+.084,.207,6.65,3.40,"frame")
    for rail in (-3.31,-3.22,3.22,3.31):
        box(art,24.531,y+rail,z+.092,.071,.040,3.375,"ridge")
    for h in (.163,.241,3.37,3.477):
        box(art,24.531,y,z+h,.066,6.63,.046,"ridge")
    base_patterns=[
       ([(-2.65,2.84),(-2.21,3.099),(-1.73,3.12),(-1.10,3.04),(-.38,2.98),(.36,3.08),(1.04,3.32)],.071),
       ([(-2.553,2.94),(-2.06,2.89),(-1.63,2.96),(-1.05,3.175),(-.64,3.239),(-.35,3.24)],.043),
       ([(-2.88,1.04),(-2.25,1.28),(-1.51,1.33),(-.79,1.22),(.05,1.19),(.58,1.35),(.87,1.47)],.076),
       ([(.67,1.41),(1.26,1.43),(1.85,1.64),(2.33,1.63),(2.84,1.53)],.104),
       ([(-1.63,2.28),(-1.11,2.58),(-.42,2.70),(.24,2.608),(.92,2.52),(1.38,2.46),(2.61,2.56)],.100),
       ([(-2.17,1.92),(-1.73,1.73),(-1.18,1.62),(-.76,1.59),(-.28,1.754),(.40,1.958),
         (.61,2.201),(.39,2.409),(.12,2.462),(-.38,2.422),(-.74,2.348),(-1.18,2.10)],.098),
       ([(.24,2.31),(.83,2.26),(1.41,2.17),(1.98,2.16),(2.61,2.31)],.082),
    ]
    for i,(points,w) in enumerate(base_patterns):
        ribbon(detail,24.506-.013*i,[(y+u,z+h) for u,h in points],w,("ridge","ivory","stone")[i%3])
    for j in range(22):
        a=y-2.16+j*.198
        h=z+1.88+.009*(j%4)
        box(detail,24.497,a,h,.128,.167,.034,"stone_light")
        hp=z+2.49+.10*math.sin(j*.172)
        detail.lathe(24.445,a,[(hp-.043,.019),(hp-.018,.056),(hp+.017,.054),
                              (hp+.050,.008)],"ridge",18)
    for signal in (-1,1):
        for i in range(5):
            c=y+signal*(1.63+.29*i)
            zmid=z+2.79+.044*i
            lines=[(c-.138,zmid+.016),(c-.073,zmid+.11),(c+.012,zmid+.162),
                   (c+.067,zmid+.046),(c+.129,zmid-.045),(c+.178,zmid-.029)]
            ribbon(detail,24.468,lines,.031,"stone")
    for angle in (.22,.83,1.41,2.108,2.74,3.40,4.197,4.88,5.54):
        yy=y+1.12+.635*math.cos(angle)
        zz=z+2.012+.469*math.sin(angle)
        detail.lathe(24.466,yy,[(zz-.055,.052),(zz,.09),(zz+.059,.073),
                               (zz+.087,.023)],"stone_light",19)
    h=HEIGHTS[1]-.89
    box(digital,22.865,y,h-.016,.296,7.73,.693,"frame")
    box(digital,22.708,y,h+.053,.065,7.62,.553,"equipment")
    for j in range(6):
        box(digital,22.671,y,h+.118+.075*j,.017,7.49,.006,"frame")
    for ident,obj,role,source in (
        ("atrium-folk-metal-mural-background",art,"equipment",(ENTRY,)),
        ("atrium-folk-metal-mural-relief",detail,"exhibit",(ENTRY,)),
        ("atrium-overhead-LED-panel",digital,"equipment",(ENTRY,)),
    ):
        builder.emit(ident,ident,obj,role,source,"photo_estimated","L1",
                     "obstacle",group="258 | 入口大厅")


def hall_architecture(builder):
    from profiles_258 import band_brick
    z=HEIGHTS[0]
    y=MAIN_Y
    tiles,pier,services=MeshBuffer(),MeshBuffer(),MeshBuffer()
    for j in range(45):
        yy=y-8.41+j*.372
        for i in range(48):
            x=1.50+i*.461+(.231 if j%2 else 0.)
            for_clip=x+.443<=23.44
            if not for_clip:
                continue
            mat="panelling" if i in {0,1,41,42,43} or j in {0,1,11,34,43} else (
                "stone_light" if (i*3+j*2)%13<8 else "plaster")
            tiles.box(x+.013,x+.443,yy+.009,yy+.352,z-.004,z+.006,mat)
    for j in range(2):
        yy=y+(j*2-1)*4.00
        a,b=22.86,23.802
        c,d=yy-.397,yy+.397
        pier.box(a,b,c,d,z,z+4.24,"mortar")
        for band in (Face((a,d),(a,c)),Face((b,c),(b,d)),
                     Face((a,c),(b,c)),Face((b,d),(a,d))):
            band_brick(pier,band,0.,band.length,z+.091,z+4.153,-.006,.004,br=.237,height=.070)
        pier.box(a-.025,b+.027,c-.031,d+.026,z,z+.103,"stone")
    for yy in (y-6.14,y-2.13,y+2.16,y+6.11):
        services.box(22.824,24.968,yy-.176,yy+.185,z+4.09,z+4.316,"plaster")
        services.tube([(22.92,yy,z+4.053),(25.219,yy,z+4.053)],.031,"equipment",n=10)
    for j in range(4):
        y1=y-7.1+j*4.78
        services.tube([(24.87,y1,z+4.33),(24.87,y1,z+4.018)],.026,"iron",n=9)
    services.tube([(24.87,y-7.48,z+4.019),(24.87,y+7.52,z+4.019)],.048,"equipment",n=9)
    for name,buf,role in (("atrium-patterned-tiles",tiles,"floor_detail"),
                          ("atrium-paired-mural-piers",pier,"column"),
                          ("atrium-beams-and-visible-services",services,"equipment")):
        builder.emit(name,name,buf,role,(ENTRY,),"photo_estimated","L1",
                     "obstacle" if role!="floor_detail" else None,group="258 | 入口大厅")


def hall_fixtures(builder):
    hall_architecture(builder)
    statue(builder)
    backdrop(builder)
    z=HEIGHTS[0]
    desk=MeshBuffer()
    box(desk,6.27,21.21,z,.71,2.21,.802,"panelling")
    box(desk,6.27,21.21,z+.799,.79,2.32,.047,"stone_light")
    table(desk,6.91,20.93,z,1.1,.59,.756)
    chair(desk,7.16,20.28,z,1)
    lateral_storage(desk,5.78,18.92,z,1.98,1)
    for x,y in ((1.42,21.51),(1.42,30.41)):
        desk.lathe(x,y,[(z,.173),(z+.09,.228),(z+.40,.296),(z+.519,.31)],"ceramic",25,top=False)
        for j in range(12):
            a=j*math.tau/12
            desk.tube([(x,y,z+.485),(x+.15*math.cos(a),y+.15*math.sin(a),z+.90),
                       (x+.255*math.cos(a),y+.255*math.sin(a),z+.91)],.015,"edge",n=8)
    builder.emit("atrium-visitor-desk-and-entry-urns","Actual clear lobby-side furniture and freestanding pots",
                 desk,"furniture",(ENTRY,DESIGN),"inferred","L1","obstacle",
                 group="258 | 入口大厅")
