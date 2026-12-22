from pathlib import Path
import gzip
import json
from math import cos, exp, hypot, pi, sin
from itertools import pairwise

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry_415 import Mesh, interior

SOURCE=("S415-FROZEN","S415-HZ","S415-MAP")
PLAZA=("S415-DARWIN","S415-NORTH","S415-MAP")
CONTROL=("S415-DARWIN","S415-NORTH")

def clamp(t):
    return max(0.0,min(1.0,t))

def smooth(t):
    t=clamp(t)
    return t*t*(3.-2.*t)

def distance(a,b,p):
    x,y=a
    dx=b[0]-x
    dy=b[1]-y
    f=clamp(((p[0]-x)*dx+(p[1]-y)*dy)/(dx*dx+dy*dy))
    return hypot(x+f*dx-p[0],y+f*dy-p[1])


class RefGround:
    def __init__(self,b,terrain):
        self.b=b
        tri=np.asarray(terrain["vertices"])[np.asarray(terrain["faces"])]
        self.tri=tri
        self.a=tri[:,0,:2]
        self.ab=tri[:,1,:2]-self.a
        self.ac=tri[:,2,:2]-self.a
        self.det=self.ab[:,0]*self.ac[:,1]-self.ab[:,1]*self.ac[:,0]
    def source(self,x,y):
        delta=np.asarray(self.b.xyz((x,y,0))[:2])-self.a
        with np.errstate(divide="ignore",invalid="ignore"):
            p=(delta[:,0]*self.ac[:,1]-delta[:,1]*self.ac[:,0])/self.det
            q=(self.ab[:,0]*delta[:,1]-self.ab[:,1]*delta[:,0])/self.det
        matches=np.flatnonzero((abs(self.det)>1e-8)&(p>=-4e-7)&(q>=-4e-7)&(p+q<1.00000041))
        if not len(matches):
            return None
        i=matches[0]
        return float(np.dot([1-p[i]-q[i],p[i],q[i]],self.tri[i,:,2]))


def ground_patch(b,refs):
    poly=b.plan["candidate_wall_uv_m"]
    edges=list(pairwise(poly+[poly[0]]))
    z=b.plan["levels"][0]["floor_z_m"]
    xr=(-8.5,106.50)
    yr=(-29.0,37.95)
    def target(x,y,old):
        d=min(distance(a,c,(x,y)) for a,c in edges)
        if interior((x,y),poly):
            return min(z-.13,old)
        # Keep the low southwest footing exposed. Cut a narrow terrace only where the
        # existing display ground would cover the east part of the inhabited first level.
        relief = 5.15 if x>78 else 3.40
        result=old+(min(old,z-.13)-old)*(1-smooth((d-.30)/relief))
        if 38.0 < x < 57.0 and 8.30 < y < 37.4:
            w=(1-smooth((abs(x-47.33)-5.7)/3.7))*smooth((37.4-y)/5.2)
            result+=(15.42-result)*w
        if 39.7 < x < 55.0 and -28.9 < y < -8.31:
            w=(1-smooth((abs(x-47.21)-4.0)/2.75))*smooth((y+29.0)/4.50)
            south_target=15.45+.155*smooth((-y-13.0)/10.2)
            result+=(south_target-result)*w
        if x>92.8 and abs(y)<10.9:
            w=(1-smooth((abs(y)-1.74)/8.98))*smooth((x-92.8)/1.67)
            east_target=15.46+1.57*smooth((x-98.1)/6.8)
            result+=(east_target-result)*(1-smooth((x-103.5)/2.9))*w
        if x<.05 and -7 < y < 9.0:
            w=(1-smooth((abs(y-2.8)-2.2)/6.45))*smooth((x+8.1)/5.3)
            result+=(15.27-result)*w
        taper=smooth(min(x-xr[0],xr[1]-x,y-yr[0],yr[1]-y)/1.34)
        return old+(result-old)*taper
    xcoords=np.linspace(*xr,184).tolist()
    ycoords=np.linspace(*yr,121).tolist()
    terrain=Mesh()
    indexes={}
    deltas=[]
    for i,x in enumerate(xcoords):
        for j,y in enumerate(ycoords):
            source=refs.source(x,y)
            if source is None:
                continue
            dest=target(x,y,source)
            indexes[i,j]=len(terrain.vertices)
            terrain.vertices.append((x,y,dest))
            if not interior((x,y),poly):
                deltas.append(dest-source)
    mats=[]
    asphalt_poly=[(39.3,10.88),(55.38,10.88),(54.75,27.5),(53.3,37.4),(40.17,37.4),(39.7,27.0)]
    for i,(x,xx) in enumerate(zip(xcoords,xcoords[1:])):
        for j,(y,yy) in enumerate(zip(ycoords,ycoords[1:])):
            keys=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if not all(k in indexes for k in keys):
                continue
            a,c,d,e=(indexes[k] for k in keys)
            terrain.faces.extend([(a,c,d),(a,d,e)])
            uc,vc=(x+xx)/2,(y+yy)/2
            south=(42.48<uc<52.32 and -22.6<vc<-10.2) or (-7.82<uc<74.38 and -24.65<vc<-22.12)
            side=(95.5<uc<106.15 and -1.91<vc<1.66) or (uc<-.4 and -8.7<vc<6.0)
            mats.extend([2 if south or side else 0]*2)
    surf=b.solid("SITE.SURFACE",terrain,"Earth","Site","site",SOURCE,walk="support",tag="terrain")
    surf.data.materials.append(b.palette["Tarmac"])
    surf.data.materials.append(b.palette["Pave"])
    for cell,mat in zip(surf.data.polygons,mats):
        cell.material_index=mat
    cell_space=(xcoords[1]-xcoords[0])*(ycoords[1]-ycoords[0])
    b.stats.update({
        "site_patch_uv_m":[list(xr),list(yr)],
        "exterior_cut_estimate_m3":round(sum(-z for z in deltas if z<0)*cell_space,3),
        "exterior_fill_estimate_m3":round(sum(z for z in deltas if z>0)*cell_space,3),
        "exterior_cut_max_m":round(min(deltas),4),
        "exterior_fill_max_m":round(max(deltas),4),
    })
    tree=BVHTree.FromPolygons([Vector(v) for v in terrain.vertices],terrain.faces,all_triangles=True)
    def floor(x,y):
        hit=tree.ray_cast(Vector((x,y,22)),Vector((0,0,-1)),10)[0]
        if hit is None:
            raise ValueError(f"Terrain mesh did not cover {x}, {y}")
        return float(hit.z)
    pavement=Mesh()
    center=(47.34,22.50)
    for p,q in pairwise(asphalt_poly+[asphalt_poly[0]]):
        indices={}
        n=24
        for i in range(n+1):
            for j in range(n+1-i):
                aa=i/n
                bb=j/n
                x=(1-aa-bb)*center[0]+aa*p[0]+bb*q[0]
                y=(1-aa-bb)*center[1]+aa*p[1]+bb*q[1]
                indices[i,j]=len(pavement.vertices)
                pavement.vertices.append((x,y,floor(x,y)+.010))
        for i in range(n):
            for j in range(n-i):
                pavement.faces.append((indices[i,j],indices[i+1,j],indices[i,j+1]))
                if i+j+1<n:
                    pavement.faces.append((indices[i+1,j],indices[i+1,j+1],indices[i,j+1]))
    b.solid("SITE.N.DARWIN_FORECOURT",pavement,"Tarmac","Site","site",PLAZA,
            walk="support",state="photo_estimated",tag="terrain")
    def forecourt(x,y):
        return floor(x,y)+(.010 if interior((x,y),asphalt_poly) else 0)
    b.site_floor=forecourt


def entry_steps(b,z):
    b.site_paths={}
    for side,begin,end,count,low,span,inrun in [
        ("N",12.45,11.41,3,15.42,(43.80,50.83),10.95),
        ("S",-12.87,-11.91,3,15.45,(43.32,51.36),-11.49),
    ]:
        mesh=Mesh()
        center=(span[0]+span[1])*.5
        step=(end-begin)/count
        points=[(center,begin+(.12 if step<0 else -.12),b.site_floor(center,begin+(.12 if step<0 else -.12)))]
        for k in range(count):
            w,q=begin+k*step,begin+(k+1)*step
            top=low+(z-low)*(k+1)/count
            mesh.box(*span,*sorted((w,q)),low-.19,top)
            points.append((center,(w+q)/2,top))
        points.append((center,inrun,z))
        b.solid(f"SITE.{side}.ENTRY_TREADS",mesh,"Stone","Site","stair",SOURCE,
                walk="support",state="photo_estimated")
        b.site_paths[side]=points
        b.contact(f"{side.lower()}_stair_toe",points[1])
    west=Mesh()
    w_pts=[]
    low=15.27
    for k in range(6):
        v0=5.66-1.18*k
        v1=v0-1.18
        zz=low+(z-low)*(k+1)/6
        west.box(-2.71,-.21,v1,v0,min(b.site_floor(-1.5,(v0+v1)*.5),low)-.18,zz)
        w_pts.append((-1.52,(v0+v1)/2,zz))
    b.solid("SITE.W.OUTER_LADDER",west,"Stone","Site","stair",SOURCE,walk="support")
    b.site_paths["W"]=w_pts
    east,sidewalls=Mesh(),Mesh()
    steps=[]
    at_foot=15.46
    for k in range(3):
        x0=98.39-k*.30
        zz=at_foot+(z-at_foot)*(k+1)/3
        east.box(x0-.30,x0,-1.86,1.51,15.24,zz)
        steps.append((x0-.15,-.27,zz))
    for k in range(10):
        x0=98.41+k*.49
        zz=at_foot+.141*(k+1)
        east.box(x0,x0+.50,-1.86,1.51,min(b.site_floor(x0+.245,-.27),at_foot)-.15,zz)
    for yy in (-2.02,1.67):
        sidewalls.box(97.56,98.46,yy-.12,yy+.12,15.25,15.81)
        for k in range(9):
            x0=98.39+k*.53
            zz=15.70+.167*(k+1)
            sidewalls.box(x0,x0+.531,yy-.12,yy+.12,15.33,zz)
    b.solid("SITE.E.SHORT_AND_TERRACE_STAIRS",east,"Stone","Site","stair",SOURCE,walk="support")
    b.solid("SITE.E.TERRACE_EDGEWALLS",sidewalls,"Plinth","Site","retaining_wall",SOURCE,walk="obstacle")
    b.site_paths["E"]=steps
    for name,x,y in [
        ("NW",2.0,10.73),("SW",2.0,-10.42),("NE",92.41,10.53),("SE",92.4,-10.79),
        ("W_annex",-.91,-7.80),("south_branch",33.8,-23.5),("east_stair_base",98.40,-.27),
    ]:
        zq=z if name=="W_annex" else b.site_floor(x,y)
        if name=="east_stair_base":
            continue
        b.contact(name,(x,y,zq))
    b.contact("north_threshold",(47.30,8.40,z))
    b.contact("east_lower_tread",steps[0])


def interpolate(rows,z):
    for left,right in pairwise(rows):
        if left[0]<=z<=right[0]:
            t=(z-left[0])/(right[0]-left[0])
            return tuple(a+(b-a)*t for a,b in zip(left[1:],right[1:]))
    return rows[-1][1:]


def add_facsimile_signature(b, u, v, floor):
    path=Path(__file__).resolve().parent/"darwin_signature_curve.json"
    trace=json.loads(path.read_text(encoding="utf-8"))
    name=trace["component_id"]
    ctx=b.campus
    data=bpy.data.curves.new(name,"CURVE")
    data.dimensions="3D"
    data.resolution_u=24
    data.bevel_depth=trace["round_stroke_base_radius_m"]
    data.bevel_resolution=3
    data.use_fill_caps=True
    data.materials.append(b.palette["Text"])
    at_front=v+trace["depth_from_local_pedestal_center_m"]
    def coordinate(p):
        return b.xyz((u+p[0],at_front,floor+p[1]))
    for record in trace["local_strokes"]:
        span=record["segments"]
        points=[(record["start"],record["start_radius"])]
        points += [(part["end"],part["end_radius"]) for part in span]
        spline=data.splines.new("BEZIER")
        spline.bezier_points.add(len(points)-1)
        for j,(point,desc) in enumerate(zip(spline.bezier_points,points)):
            mark,radius=desc
            point.co=coordinate(mark)
            point.handle_left_type="FREE"
            point.handle_right_type="FREE"
            point.handle_left=coordinate(span[j-1]["controls"][1] if j else mark)
            point.handle_right=coordinate(span[j]["controls"][0] if j<len(span) else mark)
            point.radius=radius
    obj=bpy.data.objects.new(name,data)
    b.collections["Statuary"].objects.link(obj)
    for key in ("part_id","entity_id","geometry_revision"):
        obj[key]=ctx[key]
    obj["component_id"]=name
    obj["role"]="inscription"
    obj["evidence_state"]="photo_estimated"
    obj["source_ids_json"]=json.dumps(["S415-DARWIN-ANGLE","S415-DARWIN-FRONT","S415-DARWIN-SIGNATURE"])
    obj["display_group"]="Statuary"
    obj["editable_signature_strokes"]=len(trace["local_strokes"])
    obj["reference_asset_sha256"]=trace["fund_photo_sha256"]


def bust(b):
    U,V=47.35,24.10
    ground=b.site_floor(U,V)
    rim=Mesh()
    widths=[(-3.52,-1.03),(-2.96,-2.0),(-.93,-2.32),(1.46,-2.37),(3.32,-1.54),
            (3.61,-.52),(3.40,1.19),(2.96,2.02),(1.43,2.42),(-1.45,2.28),(-3.18,1.43)]
    outer=[(U+x,V+y) for x,y in widths]
    inner=[(U+x*.935,V+y*.902) for x,y in widths]
    n=len(widths)
    for i in range(n):
        j=(i+1)%n
        rim.prism([outer[i],outer[j],inner[j],inner[i]],ground-.06,ground+.19)
    b.solid("DARWIN.ISLAND.CURB",rim,"Stone","Statuary","site",PLAZA,state="photo_estimated",walk="obstacle")
    lawn=Mesh()
    lawn.prism(inner,ground-.048,ground+.147)
    b.solid("DARWIN.ISLAND.TURF",lawn,"Lawn","Statuary","site",PLAZA,state="photo_estimated",walk="support")
    pedestal=Mesh()
    floor=ground+.147
    pedestal.box(U-.55,U+.55,V-.365,V+.345,floor-.035,floor+.089)
    # The front granite has a curved shoulder that fits the asymmetric chest underside.
    arc=[(-.52,.88),(-.40,.91),(-.31,1.03),(-.23,1.12),(-.11,1.19),(.11,1.21),(.49,1.21)]
    arc=[(-x,h) for x,h in reversed(arc)]
    profile=[(arc[0][0],.078),(arc[-1][0],.078)]+list(reversed(arc))
    def to_xyz(x,h,depth):
        return U+x,V+depth,floor+h
    pedestal.polygon_in_plane(profile,-.328,.323,to_xyz)
    b.solid("DARWIN.PEDESTAL.CARVED_SUPPORT",pedestal,"Pedestal","Statuary","plinth",CONTROL,
            state="photo_estimated",walk="obstacle")
    bust_mesh=Mesh()
    base=floor+1.164
    rings=[
       (-.29,.011,.08,-.415,.121),(-.245,.100,.09,-.390,.126),(-.18,.178,.12,-.341,.110),
       (-.13,.228,.153,-.297,.070),(-.07,.313,.210,-.217,.044),(.0,.445,.239,-.091,.018),
       (.09,.507,.258,-.029,.006),(.20,.533,.267,-.010,-.009),(.33,.479,.258,-.006,-.008),
       (.46,.401,.231,.011,-.015),(.55,.285,.196,.019,-.020),(.62,.194,.171,.024,-.006),
       (.683,.165,.186,.021,.009),(.748,.164,.196,.019,.022),(.831,.180,.201,.017,.032),
       (.923,.179,.184,.013,.027),(.995,.167,.163,.006,.018),(1.06,.125,.135,.003,.015),
       (1.106,.052,.073,.001,.010),(1.127,.004,.009,.0,.010),
    ]
    count=84
    steps=117
    v=[]
    for j,q in enumerate(np.linspace(rings[0][0],rings[-1][0],steps)):
        rx,ry,cx,cy=interpolate(rings,float(q))
        for i in range(count):
            t=2*pi*i/count
            p=rx*cos(t)
            front=max(0,sin(t))**2.1
            back=max(0,-sin(t))
            noise=(sin(29*t+61*q)*sin(53*q-11*t)*.0010+
                   sin(103*q+3*t)*cos(18*t-39*q)*.0011)
            mask=.60+.52*back
            width,mass,center=interpolate([
                 (.40,.043,0.,-.049),(.45,.078,.057,-.044),(.49,.126,.135,-.036),
                 (.55,.158,.191,-.023),(.61,.171,.185,-.014),(.68,.155,.147,-.008),
                 (.733,.153,.087,-.006),(.777,.151,.036,-.002),(.81,.153,.018,.003),
                 (.85,.165,.0,.004),
            ],q) if .40<=q<=.85 else (0.16,0,0)
            locus=abs(p-center)/width
            beard=mass*(max(0,1-locus*locus)**.68)
            grooves=mass*(.095*sin(24*p+17*q)+.048*cos(87*p-14*q))*(max(0,1-locus)**.62)
            beard_edge=.020*exp(-((locus-1.025)/.093)**2)*smooth(mass/.10)
            sideburn=sum(.029*exp(-((q-.804)/.092)**2-((p-c)/.027)**2) for c in (-.143,.144))
            cheek=sum(.028*exp(-((q-.781)/.069)**2-((p-c)/.052)**2) for c in (-.121,.109))
            eye_depth=sum(.042*exp(-((q-.855)/.023)**2-((p-c)/.040)**2) for c in (-.083,.083))
            brow=sum(.040*exp(-((q-.886-.12*(p-c))/.031)**2-((p-c)/.065)**2) for c in (-.092,.076))
            eyelid=sum(.018*exp(-((q-.852)/.010)**2-((p-c)/.029)**2) for c in (-.08,.082))
            pupils=sum(.014*exp(-((q-.853)/.012)**2-((p-c)/.013)**2) for c in (-.08,.083))
            nose=(.077*exp(-((q-.825)/.064)**2-((p-.003)/.040)**2)
                +.053*exp(-((q-.788)/.032)**2-((p-.008)/.057)**2))
            nostril=sum(.022*exp(-((q-.775)/.011)**2-((p-c)/.016)**2) for c in (-.029,.031))
            moustache=sum(.048*exp(-((q-.752+.28*abs(p))/.030)**2-((p-c)/.096)**2) for c in (-.062,.053))
            separation=-.034*exp(-((q-.724-.092*p)/.010)**2-(p/.101)**2)
            jacket=.034*exp(-((q-.261-.48*abs(p))/.071)**2)
            collar=-.026*exp(-((q-.478+.22*abs(p))/.042)**2-((abs(p)-.148)/.091)**2)
            ear=.024*exp(-((q-.808)/.057)**2)*abs(cos(t))**22
            sculpt=beard+grooves-beard_edge+sideburn+brow+nose+moustache+separation+jacket+collar+cheek+eyelid-eye_depth-nostril-pupils
            verts=(U+cx+p+(noise*mask+ear)*cos(t),
                   V+cy+ry*sin(t)+(noise*mask+ear)*sin(t)+front*sculpt,
                   base+q+.011*sin(3*t+1.9)*exp(-((q-.19)/.24)**2))
            v.append(verts)
    faces=[tuple(reversed(range(count)))]
    for j in range(steps-1):
        for i in range(count):
            k=(i+1)%count
            faces.append((j*count+i,j*count+k,(j+1)*count+k,(j+1)*count+i))
    faces.append(tuple((steps-1)*count+i for i in range(count)))
    candidate=Path(__file__).resolve().parent/"darwin_tripo_mesh.json.gz"
    bust_id="DARWIN.BUST.HAND_SCULPTED"
    sources=CONTROL
    if not candidate.is_file():
        v=[(2*U-x,y,z) for x,y,z in v]
        faces=[face[::-1] for face in faces]
    if candidate.is_file():
        with gzip.open(candidate,"rt",encoding="utf-8") as f:
            asset=json.load(f)
        bust_id="DARWIN.BUST.TRIPO"
        sources=(*CONTROL,"S415-DARWIN-FRONT","S415-DARWIN-ANGLE","S415-DARWIN-TRIPO")
        v,faces=asset["vertices"],asset["faces"]
        b.stats["tripo_source_sha256"]=asset["source_sha256"]
    bust_mesh.geometry(v,faces)
    obj=b.solid(bust_id,bust_mesh,"Statuary","Statuary","sculpture",sources,
                state="photo_estimated",walk="obstacle",smooth=True)
    if candidate.is_file():
        obj["generation_tool"]="Tripo H3.5"
        obj["tripo_source_sha256"]=asset["source_sha256"]
        obj["tripo_generation_task_id"]="70b46d01-9f27-4a5a-81ee-7ddae42a7eea"
    obj["same_object_reference"]="1984 fabrication / 2024 north-facing original and rear view"
    obj["silhouette_members"]="offset lower jacket, broad lapels, beard, brow sockets, asymmetric shoulders and back"
    if hasattr(obj,"display"):
        obj.display.show_shadows=True
    plaque=Mesh()
    plaque.frustum(U,V+1.63,floor,floor+.42,.228,.18,.231,.16)
    plaque.frustum(U,V+1.65,floor+.41,floor+.52,.31,.225,.315,.25)
    b.solid("DARWIN.ISLAND.PLAQUE",plaque,"Stone","Statuary","plinth",CONTROL,
            state="photo_estimated",walk="obstacle")
    add_facsimile_signature(b,U,V,floor)
    for txt,height,size,depth,side,cid in [
            ("1809 – 1882",.57,.111,.326,1,"DATES"),
            ("幸運喜歡照",.785,.095,.330,-1,"REAR_LINE_1"),
            ("顧勇敢的人",.640,.095,.330,-1,"REAR_LINE_2"),
            ("達爾文",.490,.081,.330,-1,"REAR_AUTHOR"),
            ("中大生物系七九級贈",.288,.058,.330,-1,"REAR_DONOR")]:
        font_mesh=Mesh()
        data=bpy.data.curves.new(f"{cid}.TEMP","FONT")
        if side<0:
            font_path="C:/Windows/Fonts/msyh.ttc"
            try:
                data.font=bpy.data.fonts.load(font_path,check_existing=True)
            except RuntimeError:
                continue
        data.body=txt
        data.align_x="CENTER"
        data.extrude=.001
        data.size=size
        font=bpy.data.objects.new(f"{cid}.TEMP",data)
        b.scene.collection.objects.link(font)
        bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        sample=font.evaluated_get(dg).to_mesh()
        font_mesh.geometry([(U-side*p.co.x,V+depth*side+p.co.z*side,floor+height+p.co.y) for p in sample.vertices],
                           [tuple(f.vertices) for f in sample.polygons])
        font.evaluated_get(dg).to_mesh_clear()
        bpy.data.objects.remove(font,do_unlink=True)
        if font_mesh.faces:
            b.solid(f"DARWIN.PEDESTAL.{cid}",font_mesh,"Text","Statuary","inscription",CONTROL,
                    state="photo_estimated")
    b.stats["darwin_same_object_height_model_m"]=round(max(vv[2] for vv in v)-ground,3)
    b.stats["darwin_status"]="photo_estimated"
    b.contact("darwin_bed_path",(U-4.18,V,b.site_floor(U-4.18,V)))
    b.checkpoint(bust_id,v[0])


def grade_and_site(b,terrain,z):
    refs=RefGround(b,terrain)
    ground_patch(b,refs)
    entry_steps(b,z)
    bust(b)
