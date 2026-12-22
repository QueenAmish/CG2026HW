"""Build the courtyard entrance and the separate elevation families of 471."""
import math
from pathlib import Path
import bpy

from metric_geometry import Face, MeshBuffer, Port, basic_rails
from plan_269 import CAP, ENTRY, FLOORS, TOP_FLOORS, WING_RECTANGLES, level


def emit(b, key, q, role, src="T471-FAB", status="inferred", n=None, walk=None, room=None):
    if q.faces:
        return b.emit(key, key, q, role, (src,),status,level(n) if n else "",walk,room)


def rectangular_sash(face,q,p,d=.165):
    left,right=p.left+.014,p.right-.014
    lo,hi=p.bottom+.02,p.head-.025
    for x in (left,right):
        face.band(q,x-.026,x+.026,lo,hi,d-.021,d+.10,"frame")
    for z in (lo,hi):
        face.band(q,left,right,z-.030,z+.028,d-.022,d+.103,"frame")
    count=3 if right-left<2.3 else 4
    mids=[left+(right-left)*i/count for i in range(count+1)]
    heights=(lo,lo+.71*(hi-lo),hi)
    for x in mids[1:-1]:
        face.band(q,x-.023,x+.023,lo,hi,d-.030,d+.041,"lining")
    for z in heights[1:-1]:
        face.band(q,left,right,z-.022,z+.022,d-.033,d+.036,"lining")
    for xa,xb in zip(mids,mids[1:]):
        for za,zb in zip(heights,heights[1:]):
            face.band(q,xa+.027,xb-.026,za+.034,zb-.03,d+.012,d+.024,"glass")
    face.band(q,p.left-.08,p.right+.08,lo-.084,lo-.007,-.096,.202,"stone_light")
    face.band(q,p.left-.024,p.right+.024,hi+.028,hi+.108,-.049,.015,"stone")


def openings(face,n,lower,upper,a,c):
    z=FLOORS[n]
    length=face.length
    if length<4.2:
        return [], False, False
    east_west=abs(c[1]-a[1])<.03
    inside_n=east_west and abs(a[1]-31.052)<.025 and min(a[0],c[0])<37.75
    inside_s=east_west and abs(a[1]-17.087)<.025 and min(a[0],c[0])<38.0
    main=inside_n and min(a[0],c[0])+.55<ENTRY<max(a[0],c[0])-.55 and n==1
    if main:
        center=math.dist(a,(ENTRY,a[1]))
        ports=[Port(center-2.64,center+2.64,z-.012,z+2.94)]
        for x in (center-3.76,center+3.65):
            if 1.<x<length-1.:
                ports.append(Port(x-.68,x+.68,z+.68,z+2.71))
        return ports, main, True
    if inside_n and n>=3 and length<17.:
        nxb=max(2,round(length/2.67))
        x_left=.49
        span=(length-2*x_left)/nxb
        fixed=[Port(x_left+span*i+.29,x_left+span*(i+1)-.37,z+.96,min(upper-.39,z+2.79)) for i in range(nxb)]
        return fixed, False, True
    divisor=(3.75 if abs(a[1]-.405)<.02 else (4.19 if inside_s else (3.27 if east_west else 3.71)))
    usable=length-1.42
    count=max(1,round(usable/divisor))
    span=usable/count
    ports=[]
    for i in range(count):
        mid=.71+(i+.5)*span
        width=span*(.66 if inside_s else (.735 if east_west else .62))
        if i%4==2 and not inside_s: width*=.81
        high=min(upper-.45,z+(2.70 if inside_s else 2.69))
        if i in (0,count-1) and length<18.4 and not inside_s: width*=.86
        ports.append(Port(mid-width/2,mid+width/2,z+(1.012 if a[1]<20 else .925),high))
    return ports, False, inside_s or inside_n


def style_segment(b,face,a,c,n,j):
    z=FLOORS[n]
    top=FLOORS.get(n+1,CAP)
    lower=z-.025
    ports,main,inner=openings(face,n,lower,top,a,c)
    core=face.wall(lower,top-.019,.28,ports)
    sash=MeshBuffer()
    named=f"{level(n)}-elevation-{j+1:02d}"
    relief=MeshBuffer()
    for o,p in enumerate(ports):
        if main and o==0:
            continue
        rectangular_sash(face,sash,p,.177 if inner else .143)
    west_east=abs(a[1]-c[1])<.025
    if ports:
        up=.092 if west_east else .061
        face.band(relief,.014,face.length-.015,z+.108,z+.197,-up,.005,"mortar")
        face.band(relief,.013,face.length-.016,top-.270,top-.192,-up-.026,.014,"stone")
    if inner and ports:
        joints=sorted((l.right+r.left)*.5 for l,r in zip(ports,ports[1:]) if r.left-l.right>.39)
        for x in joints:
            face.band(relief,x-.144,x+.144,z-.015,top-.02,-.188,.008,"stone_light")
            face.band(relief,x-.185,x+.185,z+.012,z+.16,-.212,-.016,"stone")
        if n>=2:
            is_court_front=abs(a[1]-31.052)<.023
            pad=.31 if is_court_front else .19
            face.band(relief,.025,face.length-.025,top-.294,top-.194,-pad,.007,"stone_light")
            if is_court_front and n in (3,4,5) and min(a[0], c[0])>26.0:
                face.band(relief,.007,face.length-.006,z+.21,z+.718,-.187,.012,"mortar")
                face.band(relief,.009,face.length-.008,z+.692,z+.746,-.217,.008,"stone")
    if n==1:
        plank=MeshBuffer()
        face.band(plank,.02,face.length-.025,z-.48,z+.142,-.043,.05,"stone")
        for port in ports:
            if port.bottom<z+.2:
                plank=MeshBuffer()
                for start,end in ((.02,port.left-.015),(port.right+.015,face.length-.024)):
                    if end-start>.01: face.band(plank,start,end,z-.594,z+.101,-.075,.049,"stone")
        emit(b,named+"-foot-sill",plank,"foundation","V01/校园显示地形",n=n)
    emit(b,named+"-opened-masonry",core,"wall","T471-CAD",n=n,walk="obstacle")
    emit(b,named+"-reveals-and-shallow-formed-bands",relief,"detail","T471-FRONT" if inner else "T471-AIR",
         "photo_estimated" if inner else "inferred",n)
    emit(b,named+"-separate-frames-and-glazing",sash,"window","T471-FRONT" if inner else "T471-FAB",
         "photo_estimated" if inner else "inferred",n,"obstacle")
    if main:
        entry(b, face, ports[0])


def entry(b, face, opening):
    z=FLOORS[1]
    a,c=opening.left,opening.right
    x=(a+c)/2
    q=MeshBuffer()
    for ds in (-2.52,-1.81,1.81,2.52):
        face.band(q,x+ds-.047,x+ds+.047,z,z+2.928,.04,.184,"frame")
    for l,r in ((a+.08,x-1.84),(x+1.84,c-.088)):
        for low,high in ((z+.016,z+1.018),(z+1.082,z+2.48)):
            face.band(q,l,r,low,high,.118,.146,"glass")
    face.band(q,a+.038,c-.031,z+2.46,z+2.537,.064,.204,"frame")
    face.band(q,a+.036,c-.035,z+2.871,z+2.935,.058,.191,"frame")
    face.band(q,a+.062,c-.07,z+2.545,z+2.86,.098,.128,"glass_mid")
    for ds in (-1.77,1.77):
        lx=x+ds
        side=Face(face.p(lx,z,.19)[:2], face.p(lx+(-.12 if ds<0 else .13),z,1.46)[:2])
        side.band(q,.02,side.length-.02,z+.07,z+2.404,-.018,.015,"glass")
        for zz in (z+.061,z+1.25,z+2.42):
            side.band(q,0,side.length,zz-.039,zz+.039,-.027,.027,"frame")
        for yy in (.024, side.length-.024):
            side.band(q,yy-.027,yy+.028,z+.058,z+2.443,-.031,.029,"frame")
        side.line(q,[(side.length-.14,z+.96),(side.length-.14,z+1.24)],.016,"metal")
    emit(b,"471-court-entry-safety-glass-with-open-paired-leaves",q,"door","T471-DOOR","photo_estimated",1,"obstacle")
    marble=MeshBuffer()
    for ax in (x-2.94,x,x+2.94):
        if abs(ax-x)<.01: ax=x-1.97
        face.band(marble,ax-.215,ax+.215,z,z+3.038,-.93,-.46,"stone")
        face.band(marble,ax-.23,ax+.23,z-.01,z+.131,-.977,-.424,"stone_dark")
        face.band(marble,ax-.243,ax+.243,z+2.855,z+3.075,-.96,-.434,"stone_light")
    face.band(marble,x-4.22,x+4.14,z+2.981,z+3.195,-2.08,.085,"stone")
    face.band(marble,x-4.22,x+4.14,z+3.179,z+3.577,-2.107,-1.939,"stone_light")
    face.band(marble,x-4.24,x+4.155,z+3.548,z+3.628,-2.116,.037,"stone_dark")
    for t in (-4.08,-2.78,-1.42,0.,1.38,2.73,4.02):
        face.band(marble,x+t-.03,x+t+.03,z+3.621,z+4.386,-1.972,-1.903,"frame")
    for h in (3.721,3.838,3.956,4.075,4.193,4.313,4.384):
        face.band(marble,x-4.093,x+4.031,z+h,z+h+.021,-1.981,-1.907,"frame")
    for t in (-3.18,-1.17,1.03,3.06):
        xx,yy,zz=face.p(x+t,z+2.97,-1.19)
        marble.circle(xx,yy,zz-.039,zz+.010,.122,"light",32)
        marble.circle(xx,yy,zz-.064,zz-.038,.109,"ivory",32)
    emit(b,"471-marble-canopy-columns-bases-and-recessed-lamps",marble,"column","T471-DOOR",
         "photo_estimated",1,"obstacle")
    # The fascia's individual letters are geometry and stay in its plane.
    signs=MeshBuffer()
    font_path=Path("C:/Windows/Fonts/msyh.ttc")
    if font_path.exists():
        from mathutils import Matrix
        font=bpy.data.fonts.load(str(font_path),check_existing=True)
        for i,char in enumerate("測試大樓"):
            curve=bpy.data.curves.new(f"471-sign-{i}","FONT")
            curve.body=char
            curve.font=font
            curve.size=.505
            curve.extrude=.025
            curve.align_x="CENTER"
            curve.align_y="CENTER"
            ob=bpy.data.objects.new(f"glyph-{i}",curve)
            b.scene.collection.objects.link(ob)
            dg=bpy.context.evaluated_depsgraph_get()
            handle=ob.evaluated_get(dg)
            mesh=handle.to_mesh()
            shift=x+(i-1.5)*1.33
            positions=[face.p(shift+vert.co.x,z+3.402+vert.co.y,-2.130-vert.co.z) for vert in mesh.vertices]
            signs.add(positions,[tuple(p.vertices) for p in mesh.polygons],"metal")
            handle.to_mesh_clear()
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.curves.remove(curve)
    emit(b,"471-four-individual-fascia-letters",signs,"sign","T471-DOOR","photo_estimated",1)


def build_shell(b,records):
    for i,rows in records["facades"].items():
        n=int(i)
        for j,(a,c) in enumerate(rows):
            style_segment(b,Face(a,c),a,c,n,j)
