"""Hipped roof, real tile profiles, and the two masonry stacks visible at 371."""
from math import ceil, floor
from mathutils import Vector
from alumni_geometry import Solids

SRC=["HERITAGE-P74-ROOF","HERITAGE-P74-E","MATH-2024-DONATION"]
PIER_SRC=["HERITAGE-P74-PIER","HERITAGE-P74-S","HERITAGE-P74-ROOF"]

class RoofPlane:
    def __init__(self,name,eave,left,right,span,z0,z1,world_xy,penetrations=()):
        self.name=name
        self.eave=eave
        self.left=left
        self.right=right
        self.span=span
        self.z0=z0
        self.z1=z1
        self.world_xy=world_xy
        self.penetrations=penetrations

    def fraction(self,t):return t/self.span

    def extent(self,t):
        r=self.fraction(t)
        return (self.eave[0]+(self.left-self.eave[0])*r,
                self.eave[1]+(self.right-self.eave[1])*r)

    def xyz(self,u,t,lift=0):
        x,y=self.world_xy(u,t)
        return (x,y,self.z0+(self.z1-self.z0)*self.fraction(t)+lift)

    def structural_deck(self):
        layers=Solids()
        fixed=sorted({0.,self.span,*[v for o in self.penetrations for v in o[2:]]})
        for lo,hi in zip(fixed,fixed[1:]):
            a0,b0=self.extent(lo)
            a1,b1=self.extent(hi)
            blocks=sorted((a,b) for a,b,x,y in self.penetrations if x<.5*(lo+hi)<y)
            runs=[]
            begin0,begin1=a0,a1
            for u0,u1 in blocks:
                runs.append((begin0,begin1,u0,u0))
                begin0=begin1=u1
            runs.append((begin0,begin1,b0,b1))
            for l0,l1,r0,r1 in runs:
                if min(r0-l0,r1-l1)<-0.01:continue
                poly=[(l0,lo),(r0,lo),(r1,hi),(l1,hi)]
                if abs(r1-l1)<1e-5:poly.pop()
                top=[self.xyz(u,t,-.025) for u,t in poly]
                soft=[self.xyz(u,t,-.145) for u,t in poly]
                layers.patch(top,soft)
        return layers

    def build_tiles(self):
        pans=Solids();caps=Solids()
        column=.225;tile_length=.32;stride=.257
        rows=ceil(self.span/stride)
        columns=ceil((self.eave[1]-self.eave[0])/column)
        for row in range(rows):
            t0=row*stride
            t1=min(self.span,t0+tile_length)
            for col in range(columns+1):
                center=self.eave[0]+col*column+.08
                self.tile(pans,center,t0,t1,.103,(.035,.010,.005,.010,.035),.017)
                self.tile(caps,center+.1125,t0,t1,.051,(.019,.076,.103,.076,.019),.019)
        return pans,caps

    def tile(self,geom,center,t0,t1,halfwidth,cross,thickness):
        if t1-t0<.055:return
        lo0,hi0=self.extent(t0)
        lo1,hi1=self.extent(t1)
        u0=max(center-halfwidth,lo0+.007)
        u1=min(center+halfwidth,hi0-.007)
        v0=max(center-halfwidth,lo1+.007)
        v1=min(center+halfwidth,hi1-.007)
        if min(u1-u0,v1-v0)<.040:
            return
        for a,b,x,y in self.penetrations:
            if max(u0,v0)<b and min(u1,v1)>a and max(t0,x)<min(t1,y):
                if center<(a+b)/2 and center<a:
                    u1=min(u1,a);v1=min(v1,a)
                elif center>b:
                    u0=max(u0,b);v0=max(v0,b)
                elif t0<x:
                    t1=min(x,t1)
                elif t1>y:
                    t0=max(y,t0)
                else:
                    return
        if min(u1-u0,v1-v0)<.038 or t1-t0<.055:
            return
        points0=[self.xyz(u0+i*(u1-u0)/4,t0,zz+.013) for i,zz in enumerate(cross)]
        points1=[self.xyz(v0+i*(v1-v0)/4,t1,zz-.003) for i,zz in enumerate(cross)]
        full=points0+points1
        geometry=full+[(x,y,z-thickness) for x,y,z in full]
        faces=[]
        for i in range(4):
            faces.extend(((i,i+1,i+6,i+5),(i+10,i+15,i+16,i+11),
                          (i+1,i,i+10,i+11),(i+5,i+6,i+16,i+15)))
        faces.extend(((0,5,15,10),(4,14,19,9)))
        geom.supply(geometry,faces)

def mitered_rectangle(geom, corners,width,low,high):
    center=sum((Vector(c) for c in corners),Vector((0.,0.)))/len(corners)
    outward=[Vector((1. if x>center.x else -1.,1. if y>center.y else -1.))*width*.5 for x,y in corners]
    outer=[Vector(pt)+normal for pt,normal in zip(corners,outward)]
    inner=[Vector(pt)-normal for pt,normal in zip(corners,outward)]
    for i in range(len(corners)):
        j=(i+1)%len(corners)
        geom.prism([outer[i],outer[j],inner[j],inner[i]],low,high)

def ridge_cover(geom,a,b,rad,pieces):
    begin,end=Vector(a),Vector(b)
    for i in range(pieces):
        p0=begin.lerp(end,i/pieces)
        p1=begin.lerp(end,min(1,(i+1.08)/pieces))
        geom.rod(p0,p1,rad,10)

def roof(p):
    o=p.p["roof_eave_projection_m"]
    w=p.w;d=p.d
    z0=p.z["eave_cover"];z1=p.z["ridge"]
    r0,r1=p.spec["roof"]["hip_ridge_ends_uv"]
    center=r0[1]
    cuts=[]
    for xy,width,depth in ((p.spec["roof"]["riser_1_uv"],.50,.50),(p.spec["roof"]["riser_2_uv"],.48,.42)):
        x,y=xy
        cuts.append((x-width*.5,x+width*.5,y+o-depth*.5,y+o+depth*.5))
    out=[(-o,-o),(w+o,-o),(w+o,d+o),(-o,d+o)]
    components=[
        RoofPlane("south",(-o,w+o),r0[0],r1[0],center+o,z0,z1,
                  lambda u,t:(u,t-o),cuts),
        RoofPlane("north",(-o,w+o),r0[0],r1[0],d-center+o,z0,z1,
                  lambda u,t:(u,d+o-t)),
        RoofPlane("west",(-o,d+o),center,center,r0[0]+o,z0,z1,
                  lambda u,t:(t-o,u)),
        RoofPlane("east",(-o,d+o),center,center,w+o-r1[0],z0,z1,
                  lambda u,t:(w+o-t,u)),
    ]
    for plane in components:
        deck=plane.structural_deck()
        pans,caps=plane.build_tiles()
        for suffix,geometry,color in (("deck",deck,"structure"),("pan-tiles",pans,"tile_light"),
                                      ("cover-tiles",caps,"tile")):
            p.object("roof-"+plane.name+"-"+suffix,plane.name.title()+" roof "+suffix,geometry,
                     "Roof","roof" if suffix=="deck" else "roof_tiles",color,SRC)
    primary=Solids()
    hips=Solids()
    crest1=(*r0,z1+.086); crest2=(*r1,z1+.086)
    ridge_cover(primary,crest1,crest2,.107,ceil((r1[0]-r0[0])/.284))
    for pos,crest in zip(out,(crest1,crest2,crest2,crest1)):
        angle_start=(*pos,z0+.051)
        ridge_cover(hips,angle_start,crest,.093,ceil((Vector(crest)-Vector(angle_start)).length/.269))
    p.object("roof-main-ridge-cap","Lapped tiles of short east–west ridge",primary,"Roof","ridge","tile",SRC)
    p.object("roof-four-hips","Lapped hip covers to four eave corners",hips,"Roof","ridge","tile",SRC)
    fascia=Solids(); lip=Solids(); soffit=Solids(); rafters=Solids(); beams=Solids()
    mitered_rectangle(fascia,out,.133,z0-.231,z0-.012)
    mitered_rectangle(lip,out,.194,z0-.071,z0-.019)
    soffit_corners=[(-o+.33,-o+.33),(w+o-.33,-o+.33),(w+o-.33,d+o-.33),(-o+.33,d+o-.33)]
    mitered_rectangle(soffit,soffit_corners,.65,z0-.255,z0-.222)
    for index,a in enumerate(out):
        b=out[(index+1)%4]
        direction=(Vector(b)-Vector(a)).normalized()
        n=Vector((-direction.y,direction.x))
        count=ceil((Vector(b)-Vector(a)).length/.385)
        for i in range(1,count):
            location=Vector(a).lerp(Vector(b),i/count)
            outer=location+n*.055
            inner=location+n*.625
            p1=(*outer,z0-.207);p2=(*inner,z0-.054)
            rafters.rod(p1,p2,.048,4)
    for x0,y0,x1,y1 in [
        (7.33,.226,7.43,2.83),(13.04,.226,13.16,2.83),
        (6.04,10.93,p.w-.145,11.07),
        (0.11,.161,p.w-.12,.301),
        (0.09,p.d-.258,p.w-.11,p.d-.103),
        (.105,.209,.265,p.d-.195),
        (p.w-.258,.210,p.w-.103,p.d-.192),
        (p.p["south_porch_start_x"]-.08,.22,p.p["south_porch_start_x"]+.10,2.65),
    ]:
        beams.box((x0,y0,p.z["eave_soffit"]-.014,x1,y1,z0-.05))
    p.object("roof-eave-fascia","Four runs of deep eave boards",fascia,"Roof","eave","wood",PIER_SRC,bevel=.009)
    p.object("roof-drip-lip","Raised edge and continuous drip",lip,"Roof","eave","tile",PIER_SRC,bevel=.008)
    p.object("roof-eave-soffit","Slatted eave underside boards",soffit,"Roof","eave","wood_high",PIER_SRC)
    p.object("roof-rafter-tails","Roof ends and exposed rafter tails",rafters,"Roof","roof_structure","structure",PIER_SRC)
    p.object("roof-porch-ring-beams","Eave beams bearing on masonry and porch piers",beams,"Roof","roof_structure","wood",PIER_SRC)
    x0=.22;x1=w-.22;y0=.22;y1=d-.22
    break_x=p.p["south_porch_start_x"]-.22
    recess=p.p["south_porch_back_y"]+.22
    ceiling=Solids()
    ceiling.prism([(x0,y0),(break_x,y0),(break_x,recess),(x1,recess),(x1,y1),(x0,y1)],p.f+2.846,p.f+2.907)
    p.object("l1-interior-ceiling","Physical L1 ceiling below the roof void",ceiling,"Roof","ceiling","plaster",
             ["HERITAGE-P74-MAP","PROGRAM-2026-SALON"],state="inferred")
    for idx,((x,y),key,width,depth) in enumerate(zip(
            (p.spec["roof"]["riser_1_uv"],p.spec["roof"]["riser_2_uv"]),
            ("tall_vent","short_vent"),(.50,.48),(.50,.42)),1):
        stack(p,components[0],idx,x,y,key,width,depth)

def stack(p,plane,i,x,y,key,w,d):
    halfx=w/2;halfy=d/2
    start=plane.xyz(x,y+p.p["roof_eave_projection_m"])[2]-.19
    roof_top=p.z[key]
    if i==1:
        shaft_top=roof_top-.24
    else:
        shaft_top=roof_top-.20
    ring=Solids(); surface=Solids();cap=Solids(); apron=Solids()
    for u0,v0,u1,v1 in ((x-halfx,y-halfy,x+halfx,y-halfy+.105),
                       (x-halfx,y+halfy-.105,x+halfx,y+halfy),
                       (x-halfx,y-halfy+.105,x-halfx+.105,y+halfy-.105),
                       (x+halfx-.105,y-halfy+.105,x+halfx,y+halfy-.105)):
        if i==2 and (v1-v0)<.11:
            for bounds in ((u0,v0,start,u1,v1,shaft_top-.31),
                           (u0,v0,shaft_top-.31,u0+.12,v1,shaft_top-.06),
                           (u1-.12,v0,shaft_top-.31,u1,v1,shaft_top-.06),
                           (u0,v0,shaft_top-.06,u1,v1,shaft_top)):
                ring.box(bounds)
        else:
            ring.box((u0,v0,start,u1,v1,shaft_top))
    courses=ceil((shaft_top-start)/.066)
    for j in range(courses):
        z=start+.067*j
        if z+.061>shaft_top:break
        for facing in (-1,1):
            if i!=2 or z<shaft_top-.337:
                for dx in (-halfx+.004,.004 if j%2==0 else -.065):
                    width=halfx-.012 if dx<-.07 else min(halfx-.013,halfx-dx-.007)
                    outside=y+facing*halfy
                    yy=sorted((outside-facing*.007,outside+facing*.009))
                    surface.box((x+dx,yy[0],z,x+dx+width,yy[1],z+.059))
            outside=x+facing*halfx
            span=sorted((outside-facing*.006,outside+facing*.010))
            surface.box((span[0],y-halfy+.003,z,span[1],y+halfy-.003,z+.059))
    for jump,z in ((.035,shaft_top-.063),(.070,shaft_top-.011)):
        for u0,v0,u1,v1 in (
                (x-halfx-jump,y-halfy-jump,x+halfx+jump,y-halfy+.055),
                (x-halfx-jump,y+halfy-.055,x+halfx+jump,y+halfy+jump),
                (x-halfx-jump,y-halfy+.055,x-halfx+.055,y+halfy-.055),
                (x+halfx-.055,y-halfy+.055,x+halfx+jump,y+halfy-.055)):
            surface.box((u0,v0,z,u1,v1,z+.059))
    apron_shape=[(x-halfx-.065,y-halfy-.070),(x+halfx+.065,y-halfy-.07),
                 (x+halfx+.065,y+halfy+.07),(x-halfx-.065,y+halfy+.07)]
    for a,b in zip(apron_shape,apron_shape[1:]+apron_shape[:1]):
        aa=Vector(a);bb=Vector(b)
        n=(Vector((x,y))-(aa+bb)*.5).normalized()*.085
        pts=[aa,bb,bb+n,aa+n]
        top=[plane.xyz(point.x,point.y+p.p["roof_eave_projection_m"],.075) for point in pts]
        apron.patch(top,[(u,v,z-.027) for u,v,z in top])
    spread=halfx+.093
    length=halfy+.115
    for side in (-1,1):
        top=[(x,y-length,roof_top-.05),(x+side*spread,y-length,shaft_top+.056),
             (x+side*spread,y+length,shaft_top+.056),(x,y+length,roof_top-.05)]
        cap.patch(top,[(u,v,z-.048) for u,v,z in top])
        for k in range(4 if i==1 else 5):
            yy=y-length+.042+k*(2*length-.078)/(3 if i==1 else 4)
            cap.rod((x,yy,roof_top-.044),(x+side*spread,yy,shaft_top+.071),.030,7)
    cap.rod((x,y-length-.013,roof_top-.028),(x,y+length+.013,roof_top-.028),.028,10)
    for suffix,role,label,geometry,color in (
        ("shaft","chimney","Brick stack",ring,"brick"),
        ("courses","brick_relief","Stack brick courses and projecting cap base",surface,"brick_light"),
        ("flashing","roof_flashing","Fitted flashing above tiles",apron,"metal"),
        ("cap","chimney_cap","Pitched grey tile cap",cap,"tile")):
        p.object(f"roof-stack-{i}-{suffix}",label+" "+str(i),geometry,"Roof",role,color,SRC,bevel=.005)

