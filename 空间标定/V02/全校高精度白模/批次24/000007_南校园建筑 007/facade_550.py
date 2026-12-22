"""550 brick elevations from the four heritage photographs."""
from math import cos, sin, pi
from metric_geometry import Face,MeshBuffer,Port
from plan_550 import CAP,FLOORS,ENTRY,WEST_DOOR,W,L,label

SOUTH=[1.90,5.54,9.27,12.96,16.62,20.31,24.03,26.73,31.76,35.33,39.02,42.71,46.45,50.12,53.77,57.43]
NORTH=[1.84,5.32,8.78,12.12,15.82,19.36,22.91,26.35,29.51,32.89,36.35,39.97,43.52,47.33,50.68,54.43,57.70]

def emit(b,key,name,mesh,role,source="550-design",n=None,status="inferred",walk=None,room=None):
    return b.emit("550-"+key,name,mesh,role,(source,),status,label(n) if n else "",walk,room)


def ceramic(f,q,s,z,size=.247):
    r=size/2
    for a,c,h,t in [(s-r,s+r,z-r,z-r+.027),(s-r,s+r,z+r-.027,z+r),
                    (s-r,s-r+.027,z-r+.025,z+r-.025),(s+r-.027,s+r,z-r+.025,z+r-.025)]:
        f.band(q,a,c,h,t,-.015,.078,"ceramic_trim")
    outline=[]
    for j in range(61):
        a=j*2*pi/60
        radial=.064+.019*cos(a*4)
        outline.append((s+radial*cos(a),z+radial*sin(a)))
    f.line(q,outline,.015,"ceramic_trim",.021,10)
    for j in range(8):
        a=(j+.5)*pi/4
        f.line(q,[(s+.066*cos(a),z+.066*sin(a)),(s+.103*cos(a),z+.103*sin(a))],.009,"ceramic_trim",.02,10)


def sash(f,q,p,security=False,small=False):
    a,c,z,h=p.left,p.right,p.bottom,p.head
    reveal=.155
    for v,w,l,t in [(a-.027,a+.053,z,h),(c-.052,c+.030,z,h),
                    (a,c,z-.022,z+.060),(a,c,h-.048,h+.022)]:
        f.band(q,v,w,l,t,.11,.262,"steel_frame")
    for x in (a+.06,c-.058):
        f.band(q,x-.020,x+.022,z+.048,h-.041,.082,.165,"equipment")
    bar=h-.431 if h-z>1.58 else h-.30
    f.band(q,a+.035,c-.034,bar-.021,bar+.026,.11,.240,"steel_frame")
    dim=(c-a)/ (2 if small else 3)
    for j in range(2 if small else 3):
        x=a+j*dim
        y=x+dim
        if j: f.band(q,x-.028,x+.03,z+.042,h-.034,.129,.259,"steel_frame")
        for low,top in [(z+.066,bar-.029),(bar+.041,h-.055)]:
            f.band(q,x+.039,y-.037,low,top,.19,.208,"glass_light" if j%2==1 else "glass")
        if j%2==0:
            f.line(q,[(y-.116,z+.59),(y-.116,z+.722)],.012,"metal",.102,10)
    f.band(q,a-.108,c+.11,z-.049,z-.008,-.105,.164,"stone")
    f.band(q,a-.090,c+.093,h+.017,h+.080,-.041,.151,"brick")
    if security:
        for i in range(12):
            x=a+.052+(c-a-.104)*i/11
            f.line(q,[(x,z+.031),(x,h-.029)],.0095,"steel_frame",-.024,9)
            if 0<i<11 and i%2==0:
                f.line(q,[(x+.039*sin(j*2*pi/24),z+.644+.093*cos(j*2*pi/24)) for j in range(25)],.008,"steel_frame",-.025,9)
        for k in (z+.048,z+.70,h-.045):
            f.line(q,[(a+.04,k),(c-.042,k)],.013,"steel_frame",-.020,10)


def vent(f,details,ports,center,z,nx=3,ny=2):
    half=.258*nx/2
    height=.258*ny/2
    ports.append(Port(center-half-.012,center+half+.012,z-height-.008,z+height+.008))
    f.band(details,center-half-.012,center+half+.012,z-height-.008,z+height+.008,.252,.276,"joint")
    for i in range(nx):
        for j in range(ny):
            ceramic(f,details,center+(i-(nx-1)*.5)*.258,z+(j-(ny-1)*.5)*.258)
    f.band(details,center-half-.052,center+half+.057,z-height-.048,z-height-.006,-.027,.083,"brick")


def portal(f,q,p,wide):
    a,c,z,h=p.left,p.right,p.bottom,p.head
    x=(a+c)*.5
    width=c-a
    skin=.162 if wide else .121
    for s,t in [(a-.19,a+skin),(c-skin,c+.19)]:
        f.band(q,s,t,z,z+2.635 if wide else z+2.46,-.15,.380,"wood_frame" if wide else "stone")
        f.band(q,s+.019,t-.025,z+.134,z+2.37,-.182,-.151,"wood_panel")
    f.band(q,a-.16,c+.16,z+2.247,z+2.347,-.114,.410,"wood_frame")
    f.band(q,a-.19,c+.19,h-.031,h+.099,-.179,.41,"stone_dark")
    upper=z+2.35
    if h>upper+.084:
        f.band(q,a+.10,c-.10,upper,h-.056,.217,.234,"glass_mid")
        for j in range(1,4 if wide else 2):
            s=a+j*width/(4 if wide else 2)
            f.band(q,s-.034,s+.034,upper,h-.024,.137,.314,"wood_frame")
    for flip,t in ((1,a+skin),(-1,c-skin)):
        w=(width-skin*2)*.48 if wide else (width-skin*2)*.45
        def axes(j,h,d): return f.p(t+flip*(j*.256+d*.967),h,.265+j*.967-d*.257)
        for s,v,l,r in [(0,w,.024,.154),(0,w,2.049,2.239),(0,.088,.15,2.100),(w-.099,w,.15,2.093)]:
            q.prism([(s,z+l),(v,z+l),(v,z+r),(s,z+r)],-.033,.032,"wood_frame",matrix=axes,flip=flip>0)
        for l,r in [(.168,.563),(.618,1.343),(1.395,2.041)]:
            q.prism([(.09,z+l),(w-.096,z+l),(w-.096,z+r),(.09,z+r)],-.024,.023,"wood_panel" if l<.6 else "glass_light",matrix=axes,flip=flip>0)
        q.tube([axes(w-.167,z+.891,-.061),axes(w-.167,z+1.138,-.061)],.017,"metal",15)
    if not wide:
        for i in range(7):
            p=a+.135+i*.039
            f.line(q,[(p,z+.09),(p,z+2.18)],.014,"metal",.095+.031*i)
            f.line(q,[(p,z+.18),(p+.051,z+.46),(p,z+.702)],.012,"metal",.105+.031*i)


def build_elevations(b,ring):
    directions=["west","south","east","north"]
    for i,(a,c) in enumerate(zip(ring,ring[1:]+ring[:1])):
        f=Face(a,c)
        side=directions[i]
        for n,z in FLOORS.items():
            cap=FLOORS.get(n+1,CAP)
            q,trim,fields=MeshBuffer(),MeshBuffer(),MeshBuffer()
            if side=="south":
                entries=[((u-ENTRY*.0),1.91 if j in {0,7,8,15} else 2.18) for j,u in enumerate(SOUTH)]
            elif side=="north":
                entries=[(f.length-u,1.71 if j in {3,8,14} else 1.85) for j,u in enumerate(NORTH)]
            elif side=="west":
                entries=[(f.length-3.22,1.74),(f.length-7.11,1.94),(f.length-11.15,1.69)]
            else:
                entries=[(3.31,1.76),(7.32,1.94),(11.44,1.74)]
            main=side=="south" and n==1
            short=side=="west" and n==1
            service=side=="east" and n==1
            center=ENTRY if main else f.length-WEST_DOOR if short else 7.32
            wide=main
            door=Port(center-(1.63 if main else .67),center+(1.63 if main else .67),z,z+(2.822 if wide else 2.36)) if main or short or service else None
            if door:
                portal(f,q,door,wide)
            apertures=[door] if door else []
            for j,(s,w) in enumerate(entries):
                if door and max(s-w/2,door.left-.23)<min(s+w/2,door.right+.23):
                    if side!="south": continue
                    s=door.left-1.03 if s<ENTRY else door.right+1.03
                    w=1.66
                lo=z+(.88 if n>1 else .77)
                top=z+(2.948 if side=="south" else 2.799)
                p=Port(s-w/2,s+w/2,lo,top)
                apertures.append(p)
                sash(f,q,p,security=n==1,small=side in {"east","west"})
                if n>1 and side=="south" and j not in (1,14) or n>1 and side=="north" and j%4 not in (0,):
                    vent(f,fields,apertures,s,z+.413,3 if side=="south" or j%3==0 else 2,2)
                if n>=2 and side=="south" and j%4 in (0,3) or n>=2 and side=="north" and j%3==1:
                    x=min(f.length-.412,s+w*.5+.67)
                    q.box(x-.39,x+.39,-.44,-.11,z+.14,z+.578,"equipment",matrix=lambda s,d,z:f.p(s,z,d))
                    for j2 in range(9):
                        f.band(q,x-.33,x+.33,z+.184+j2*.039,z+.198+j2*.039,-.465,-.438,"metal")
                    for side_dist in (-.265,.265):
                        f.line(q,[(x+side_dist,z+.139),(x+side_dist,z+.007)],.022,"metal",-.378)
                        q.tube([f.p(x+side_dist,z+.02,-.368),f.p(x+side_dist,z+.015,-.037),f.p(x+side_dist,z+.10,-.018)],.020,"metal",10)
            qwall=f.wall(z,cap,.34,apertures,masonry=True)
            for j in range(len(entries)-1):
                if side not in ("south","north"): continue
                x=.5*(entries[j][0]+entries[j+1][0])
                if door and door.left-.45<=x<=door.right+.45:
                    continue
                w=.254 if side=="south" else .192
                for k in range(max(1,round((cap-z)/.143))):
                    lo=z+k*.143+.006
                    f.band(trim,x-w/2,x+w/2,lo,min(lo+.136,cap),-.098,.037,"brick")
                if side=="south" and j not in (7,8) and j%2==0 and n>1:
                    vent(f,fields,[],x,z+.41,1,2)
            if n==1:
                spans=[(door.right,f.length),(0,door.left)] if door else [(0,f.length)]
                for l,r in spans: f.band(trim,l,r,z+.032,z+.16,-.111,.048,"stone_light")
                f.band(trim,0,f.length,cap-.173,cap-.084,-.076,.045,"stone_light")
            if n==4:
                f.band(trim,0,f.length,cap-.141,cap-.053,-.068,.079,"stone")
            if side in ("north","south","east"):
                for s in ([.33,f.length-.38] if side=="east" else [3.22,22.23,42.63,55.42] if side=="south" else [5.44,23.6,35.74,50.08]):
                    if s>=f.length or door and door.left-.36<s<door.right+.36: continue
                    q.tube([f.p(s,z+.023,-.110),f.p(s,cap-.078,-.11)],.045,"drainpipe",14)
                    for h in (z+.38,cap-.54):
                        f.band(q,s-.061,s+.061,h-.015,h+.019,-.146,-.091,"metal")
            emit(b,f"{side}-wall-{n}",f"550 {side} walls with recessed masonry joints",qwall,"wall","550-her",n,"photo_estimated","obstacle")
            if q.faces: emit(b,f"{side}-glazing-{n}",f"550 {side} laps, sashes, protective bars and pipes",q,"door" if door else "window","550-her",n,"photo_estimated","obstacle")
            if trim.faces: emit(b,f"{side}-piers-and-trim-{n}",f"550 {side} brick projection, cap and belt line",trim,"moulding","550-her",n,"photo_estimated")
            if fields.faces: emit(b,f"{side}-openwork-{n}",f"550 {side} glazed quatrefoil insert bands",fields,"facade_detail","550-her",n,"photo_estimated")
