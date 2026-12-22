"""Continuous elliptical hall and its preserved R02 door station."""

from bisect import bisect_right
import math

from geometry_296 import Parts, WallLine, hole, openings_frame


CENTRE=(70.383824,22.917554)
AXES=(7.791779,5.767840)
ROTATION=.777373
START,END=-2.63912,1.54166
JOIN_S,JOIN_N=(67.44,16.09),(66.58,27.10)
DOOR_A,DOOR_B=(77.08,26.74),(75.01,28.82)
DOOR_T0,DOOR_T1=-.24263,.06435
LOWER_PREFIX=[(54.19,8.45),(67.42,8.45)]
LOWER_SUFFIX=[(54.19,27.10)]
SOURCES=["S-ENTRY23","S-ENTRY14","S-MAP24","S-BASE"]


def smooth(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2*t)


def interpolate(a,b,f):
    return tuple(x+(y-x)*f for x,y in zip(a,b))


def basis(t):
    ca,sa=math.cos(ROTATION),math.sin(ROTATION)
    x,y=AXES[0]*math.cos(t),AXES[1]*math.sin(t)
    u=AXES[1]*math.cos(t); v=AXES[0]*math.sin(t)
    length=math.hypot(u,v)
    return ((CENTRE[0]+ca*x-sa*y,CENTRE[1]+sa*x+ca*y),((ca*u-sa*v)/length,(sa*u+ca*v)/length))


RAW_S,RAW_N=basis(START)[0],basis(END)[0]
DOOR=WallLine(DOOR_A,DOOR_B,.31)
DOOR_OUT=tuple(-r for r in DOOR.cross)
DOOR_LEFT=DOOR.xyz(DOOR.length/2-.86,0,0)[:2]
DOOR_RIGHT=DOOR.xyz(DOOR.length/2+.86,0,0)[:2]


def xy(t,offset=0.,recess=False):
    point,normal=basis(t)
    south=smooth(1-(t-START)/.32)
    north=smooth(1-(END-t)/.32)
    point=tuple(p+south*(q-a)+north*(r-b) for p,q,a,r,b in zip(point,JOIN_S,RAW_S,JOIN_N,RAW_N))
    if recess and DOOR_T0-.16<t<DOOR_T1+.16:
        p=(t-DOOR_T0)/(DOOR_T1-DOOR_T0)
        weight=min(smooth(1-(DOOR_T0-t)/.16),smooth(1-(t-DOOR_T1)/.16))
        point=interpolate(point,interpolate(DOOR_LEFT,DOOR_RIGHT,p),weight)
        normal=interpolate(normal,DOOR_OUT,weight)
    return tuple(p+offset*n for p,n in zip(point,normal))


def samples(a,b,step=.020):
    full=max(1,math.ceil((b-a)/step))
    marks=[a+(b-a)*j/full for j in range(full+1)]
    return sorted(set(marks+[q for q in (DOOR_T0,DOOR_T1) if a<q<b]))


def outline(recess=False):
    return LOWER_PREFIX+[xy(t,recess=recess) for t in samples(START,END)]+LOWER_SUFFIX


def ring(parts,a,b,inside,outside,low,high,finish,recess=False):
    """One closed annular mesh solid, with radial end caps and mitred continuous faces."""
    if b-a<.0005 or high-low<.0005:
        return
    angles=samples(a,b)
    n=len(angles)
    vertices=[(*xy(t,offset,recess),z) for z in (low,high) for offset in (inside,outside) for t in angles]
    faces=[(j,n+j,n+j+1,j+1) for j in range(n-1)]
    faces.extend((2*n+j,2*n+j+1,3*n+j+1,3*n+j) for j in range(n-1))
    faces.extend((j,j+1,2*n+j+1,2*n+j) for j in range(n-1))
    faces.extend((n+j,3*n+j,3*n+j+1,n+j+1) for j in range(n-1))
    faces.extend([(0,2*n,3*n,n),(n-1,2*n-1,4*n-1,3*n-1)])
    parts.add(vertices,[face[::-1] for face in faces],finish)


def curved_shading(obj):
    # The model keeps its mesh chords. Adjacent vertical faces share normals only across the curve.
    mesh=obj.data
    mesh.set_sharp_from_angle(angle=math.radians(18))
    for face in mesh.polygons:
        if abs(face.normal.z)<.21:
            face.use_smooth=True


class ArcLength:
    def __init__(self,a,b,recess):
        self.angles=samples(a,b,.013)
        self.lengths=[0.]
        for p,q in zip(self.angles,self.angles[1:]):
            self.lengths.append(self.lengths[-1]+math.dist(xy(p,recess=recess),xy(q,recess=recess)))

    def at(self,position):
        idx=min(len(self.angles)-2,max(0,bisect_right(self.lengths,position)-1))
        fraction=(position-self.lengths[idx])/(self.lengths[idx+1]-self.lengths[idx])
        return self.angles[idx]+(self.angles[idx+1]-self.angles[idx])*fraction


def glass_run(wall,frame,panes,sector,z,top,recess):
    span=sector.lengths[-1]
    bay_count=max(1,round(span/1.74))
    low=z+(.456 if recess else .525)
    high=top-(.423 if recess else .454)
    a,b=sector.angles[0],sector.angles[-1]
    ring(wall,a,b,-.155,.155,z,low,"lime",recess)
    ring(wall,a,b,-.155,.155,high,top,"lime",recess)

    def r(part,first,last,inside,outside,lo,hi,material):
        a0=sector.at(max(0.,first)); b0=sector.at(min(span,last))
        ring(part,a0,b0,inside,outside,lo,hi,material,recess)

    for i in range(bay_count):
        a=i*span/bay_count
        b=(i+1)*span/bay_count
        left,right=a+.116,b-.116
        r(wall,a,left,-.155,.155,low,high,"lime")
        r(wall,right,b,-.155,.155,low,high,"lime")
        r(panes,left+.026,right-.026,.017,.049,low+.037,high-.031,"glass")
        for x0,x1 in ((left-.025,left+.032),(right-.032,right+.025)):
            r(frame,x0,x1,.041,.171,low,high,"lime")
        mid=(left+right)/2
        r(frame,mid-.022,mid+.022,.046,.114,low+.036,high-.031,"rail")
        for height in (low+.052,low+(high-low)*.44,high-.039):
            r(frame,left,right,.034,.123,height-.019,height+.019,"rail")
    return [sector.at((i+.5)*span/bay_count) for i in range(bay_count)]


def round_walls(builder,level,z,top):
    hall_wall,frames,panes=Parts(),Parts(),Parts()
    recess=level=="L1"
    sectors=[(START,DOOR_T0),(DOOR_T1,END)] if recess else [(START,END)]
    bay_points=[t for a,b in sectors for t in glass_run(hall_wall,frames,panes,ArcLength(a,b,recess),z,top,recess)]
    ident=f"494.{level}.Annex.RoundHallRegisteredArc"
    zone="02 外围护及开洞"
    if recess:
        port=hole(DOOR,DOOR.length*.5,width=1.72,low=z,high=top-.42,kind="door",divisions=2)
        ring(hall_wall,DOOR_T0,DOOR_T1,-.155,.155,port["hi"],top,"lime",True)
        f,d=Parts(),Parts()
        openings_frame(DOOR,port,f,d)
        builder.mesh("494.L1.Annex.CurveOrReturn08.frame",f,zone,"window_frame","photo_estimated",["S-ENTRY23","S-MAP24","S-AIR24"],walk="obstacle",level=level)
        builder.mesh("494.L1.Annex.CurveOrReturn08.leaf_glass",d,zone,"opening_infill","photo_estimated",["S-ENTRY23","S-MAP24","S-AIR24"],walk="obstacle",level=level)
        centre=DOOR.length*.5
        z_mid=z+(port["hi"]-z)*.48
        builder.geometry_qa["openings"].append({"wall_id":ident,"kind":"door","width_m":1.72,"source_ids":SOURCES,
            "centre":builder.world(DOOR.xyz(centre,0,z_mid)),"outer":builder.world(DOOR.xyz(centre,-.25,z_mid)),
            "inner":builder.world(DOOR.xyz(centre,.25,z_mid))})
    for t in bay_points:
        mid=z+1.38
        builder.geometry_qa["openings"].append({"wall_id":ident,"kind":"window","source_ids":SOURCES,
             "centre":builder.world((*xy(t,recess=recess),mid)),"outer":builder.world((*xy(t,.22,recess),mid)),
             "inner":builder.world((*xy(t,-.22,recess),mid))})
    for name,parts,role in ((ident,hall_wall,"wall"),(ident+".RadialMullions",frames,"window_frame"),(ident+".CurvedGlass",panes,"opening_infill")):
        curved_shading(builder.mesh(name,parts,zone,role,"photo_estimated",SOURCES,walk="obstacle",level=level))

    profiles=Parts()
    for outer,low,high,material in ((.272,z+.18,z+.29,"concrete"),(.213,z+.307,z+.378,"lime")):
        for a,b in sectors:
            ring(profiles,a,b,.085,outer,low,high,material,recess)
    if recess:
        courses=[(.41,top-.435,top-.29,"concrete"),(.515,top-.33,top-.193,"lime"),
                 (.64,top-.215,top-.066,"lime"),(.582,top-.057,top+.085,"concrete"),(.69,top+.029,top+.084,"lime")]
        for outer,lo,hi,finish in courses:
            ring(profiles,START,END,.079,outer,lo,hi,finish,False)
    else:
        for outer,lo,hi,finish in ((.274,top-.37,top-.285,"concrete"),(.411,top-.291,top-.182,"lime"),
                                   (.497,top-.195,top-.089,"lime"),(.435,top-.075,top+.141,"concrete")):
            ring(profiles,START,END,.079,outer,lo,hi,finish)
    curved_shading(builder.mesh(f"494.{level}.Annex.ContinuousCurvedEaves",profiles,zone,"moulding","photo_estimated",SOURCES,level=level))
    builder.geometry_qa.setdefault("round_hall",{}).setdefault("level_window_bays",{})[level]=len(bay_points)
    builder.geometry_qa["round_hall"].setdefault("glass_probes",{})[level]=[
            {"outside":builder.world((*xy(t,.23,recess),z+1.52)),"inside":builder.world((*xy(t,-.25,recess),z+1.52))}
            for t in bay_points]


def round_roof(builder):
    shell=Parts(); fascia=Parts()
    angles=samples(START,END)
    curved=[xy(t,.285) for t in angles]
    closure=(65.89,22.22)
    shell.prism(curved+[closure],22.195,22.474,"roof")
    ring(shell,START,END,.24,.941,22.197,22.443,"roof")
    ring(fascia,START,END,.236,.941,22.183,22.225,"lime")
    ring(fascia,START,END,.834,1.014,22.182,22.386,"concrete")
    ring(fascia,START,END,.944,1.032,22.357,22.448,"rail")
    ring(fascia,START,END,.722,.889,22.095,22.175,"lime")
    ring(fascia,START,END,.598,.725,22.058,22.112,"lime")
    # Solid short returns close the two fascia ends against the rectangular connector.
    for t in (START,END):
        u,v=xy(t,.42)
        fascia.beam((u,v,22.172),(u-.56,v,22.172),.15,.148,"lime")
    curved_shading(builder.mesh("494.Roof.LowRoundVolumeCap",shell,"03 屋面及檐线","roof","photo_estimated",SOURCES,walk="obstacle"))
    curved_shading(builder.mesh("494.Roof.LowRoundVolumeCap.RadialSoffitGutter",fascia,"03 屋面及檐线","eaves","photo_estimated",SOURCES))
    builder.geometry_qa.setdefault("round_hall",{}).update({"arc_mesh_segments":len(angles)-1,
        "axes_m":AXES,"tilt_deg":math.degrees(ROTATION),"round_eave_projection_from_wall_m":1.032-.155,
        "door_r02_unchanged_station":[*DOOR.xyz(DOOR.length*.5,0,0)[:2]],
        "wall_arc_xy":[builder.world((*xy(t),0))[:2] for t in angles],
        "roof_arc_xy":[builder.world((*xy(t,1.032),22.44))[:2] for t in angles],
        "soffit_probes":[builder.world((*xy(t,.57),22.183)) for t in (-2.43,-1.82,-1.12,-.59,-.15,.45,.91,1.33)]})
