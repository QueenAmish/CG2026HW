"""Build editable furniture and equipment for 572's modeled room uses."""
import math
from geometry_572 import Mesh

PHOTO = "B572-MEET"
DESIGN = "B572-FITOUT"


def chair(mesh,x,y,z,yaw,soft=False):
    co,si=math.cos(yaw),math.sin(yaw)
    def local(a,b,h):
        return (x+co*a-si*b,y+si*a+co*b,z+h)
    seat=.49 if soft else .44
    mesh.plate(x,y,seat,seat,z+.43,z+.49,.052,"seat",yaw)
    for i in (-1,1):
        if soft:
            mesh.tube([local(i*.22,-.19,.49),local(i*.23,-.18,.66),local(i*.23,.19,.66),
                       local(i*.22,.18,.49)],.019,"steel")
        for j in (-1,1):
            mesh.tube([local(i*.20,j*.21,.016),local(i*.18,j*.18,.46)],.018,"steel")
            footx,footy,_=local(i*.20,j*.21,0)
            mesh.plate(footx,footy,.044,.044,z,z+.025,.007,"frame",yaw)
    h=.98 if soft else .82
    mesh.box(-.225,.225,-.246,-.177,.51,h,"seat",local)
    mesh.tube([local(-.184,-.195,.32),local(-.184,-.212,.51)],.016,"steel")
    mesh.tube([local(.184,-.195,.32),local(.184,-.212,.51)],.016,"steel")


def table(mesh,x,y,z,w,d,worktop="wood"):
    mesh.plate(x,y,w,d,z+.71,z+.766,.035,worktop)
    for a in (x-w/2+.105,x+w/2-.105):
        for b in (y-d/2+.105,y+d/2-.105):
            mesh.box(a-.034,a+.034,b-.034,b+.034,z,z+.72,"steel")
    for a in (x-w/2+.105,x+w/2-.105):
        mesh.box(a-.025,a+.025,y-d/2+.10,y+d/2-.10,z+.628,z+.71,"steel")


def shelves(mesh,x,y,z,w,d,h,contents=True,glass=False):
    a,b=x-w/2,x+w/2
    c,e=y-d/2,y+d/2
    mesh.box(a+.036,b-.036,c+.027,e-.027,z,z+.066,"frame")
    mesh.box(a,b,c,e,z+.06,z+.108,"wood")
    mesh.box(a,a+.038,c,e,z+.09,z+h,"wood")
    mesh.box(b-.038,b,c,e,z+.09,z+h,"wood")
    mesh.box(a+.038,b-.038,c,c+.023,z+.108,z+h,"wood")
    for k in range(1,5):
        shelf_z=z+.108+(h-.108)*k/4
        mesh.box(a+.038,b-.038,c+.023,e,shelf_z-.032,shelf_z,"wood")
        if contents:
            for j in range(max(1,int((w-.13)/.108))):
                x0=a+.071+j*.106
                ht=min((h-.108)/4-.045,.16+.025*((j+2*k)%5))
                mesh.box(x0,x0+.063,c+.063,min(e-.02,c+.252),shelf_z-.032-ht,shelf_z-.032,"paper" if j%4 else "cover")
    if glass:
        for x0 in (a+.034,x,b-.034):
            mesh.box(x0-.016,x0+.016,e,e+.026,z+.107,z+h,"frame")
        mesh.box(a,b,e,e+.026,z+.102,z+.132,"frame")
        mesh.box(a,b,e,e+.026,z+h-.04,z+h,"frame")
        mesh.box(a+.055,b-.055,e+.007,e+.015,z+.131,z+h-.04,"glass")


def monitor(mesh,x,y,z):
    mesh.box(x-.132,x+.132,y-.102,y+.109,z+.768,z+.797,"equipment")
    mesh.box(x-.023,x+.023,y-.03,y+.019,z+.797,z+.989,"steel")
    mesh.plate(x,y,.52,.046,z+.877,z+1.168,.012,"frame")
    mesh.box(x-.241,x+.241,y-.024,y-.021,z+.89,z+1.146,"glass")
    mesh.plate(x,y-.28,.42,.13,z+.768,z+.789,.014,"equipment")


def emit_fit(model, room, key, obj, role="furniture", source=DESIGN, physical=True):
    state="photo_estimated" if source == PHOTO else "inferred"
    model.emit(room["id"]+"-"+key,obj,role,room["level"],source,state,
               "obstacle" if physical else None,room["id"])


def photo_conference(model,room,z):
    x=39.68
    work=Mesh()
    for xx in (x-1.82,x+1.82):
        table(work,xx,4.39,z,.82,3.95)
        inside=xx+(.27 if xx<x else -.27)
        work.box(inside-.049,inside+.049,2.62,6.26,z+.064,z+.717,"wood")
    table(work,x,6.00,z,2.83,.73)
    work.box(x-1.42,x+1.42,5.79,5.87,z+.09,z+.729,"wood")
    emit_fit(model,room,"u-shaped-meeting-table",work,source=PHOTO)
    seating=Mesh()
    for dx in (-2.51,2.51):
        for yy in (2.84,3.62,4.40,5.18,5.96):
            chair(seating,x+dx,yy,z,math.pi*.5 if dx<0 else -math.pi*.5,True)
    for dx in (-.91,0,.91):
        chair(seating,x+dx,6.72,z,math.pi,True)
    emit_fit(model,room,"armchairs",seating,source=PHOTO)
    # The cabinets are rotated to open toward the center of the room.
    cabinet=Mesh()
    for j in range(5):
        item=Mesh()
        shelves(item,0,0,z,1.18,.43,1.83,glass=True)
        cabinet.add([(43.95-y,1.65+j*1.21+x,h) for x,y,h in item.vertices],item.faces,"wood")
        offset=len(cabinet.tags)-len(item.tags)
        cabinet.tags[offset:]=item.tags
    emit_fit(model,room,"glazed-archive-cabinets",cabinet,source=PHOTO)
    av=Mesh()
    av.box(x-1.66,x+1.66,.265,.332,z+1.09,z+2.445,"frame")
    av.box(x-1.59,x+1.59,.331,.348,z+1.155,z+2.365,"panel")
    av.tube([(x-1.73,.36,z+2.475),(x+1.73,.36,z+2.475)],.043,"frame")
    av.plate(x+.15,5.92,.35,.25,z+.768,z+.835,.035,"equipment")
    av.tube([(x+.15,5.795,z+.803),(x+.15,5.757,z+.803)],.028,"frame")
    for xx in (x-1.83,x+1.83):
        for y in (3.13,4.44,5.59):
            av.plate(xx,y,.185,.135,z+.766,z+.802,.018,"equipment")
            av.tube([(xx,y,z+.802),(xx,y,z+.938),(xx,y+.051,z+.964)],.009,"frame",7)
    for xx in (x-2.17,x+2.17):
        av.box(xx-.14,xx+.14,.28,.53,z+2.215,z+2.57,"equipment")
    emit_fit(model,room,"projection-screen-speakers-microphones",av,"equipment",PHOTO)
    ceiling=Mesh()
    for i in range(7):
        for j in range(9):
            xx=35.28+i*1.26
            yy=.27+j*.91
            material="luminous" if i in (1,3,5) and j in (1,3,5,7) else "stone_light"
            ceiling.box(xx,xx+1.246,yy,yy+.896,z+2.66,z+2.715,material)
    ceiling.box(x-.48,x+.48,4.22,4.98,z+2.61,z+2.665,"equipment")
    for i in range(10):
        xx=x-.41+i*.088
        ceiling.box(xx,xx+.057,4.29,4.91,z+2.59,z+2.615,"frame")
    emit_fit(model,room,"ceiling-grid-lights-and-cassette",ceiling,"equipment",PHOTO)


def furnish(model,room,z):
    if room["id"]=="L2-205":
        photo_conference(model,room,z)
        return
    x0,x1,y0,y1=room["bounds"]
    x,y=(x0+x1)/2,(y0+y1)/2
    w,d=x1-x0,y1-y0
    style=room["style"]
    furniture,loose=Mesh(),Mesh()
    if style in {"seminar","studio","meeting"}:
        long=min(3.8,w-1.78)
        positions=[(x,y-.75),(x,y+1.19)] if d > 6.5 and style!="meeting" else [(x,y)]
        for tx,ty in positions:
            table(furniture,tx,ty,z,long,1.17)
            for j in range(max(2,int(long/.82))):
                p=tx-long*.37+j*long*.74/max(1,int(long/.82)-1)
                chair(loose,p,ty-.98,z,0,style=="meeting")
                chair(loose,p,ty+.98,z,math.pi,style=="meeting")
        if style=="meeting":
            loose.plate(x,y,.23,.17,z+.767,z+.815,.025,"equipment")
            loose.tube([(x,y,z+.815),(x,y,z+.968),(x,y+.08,z+1.0)],.010,"frame")
            loose.box(x0+.66,x0+.79,y-.86,y+.86,z+.94,z+2.23,"panel")
        else:
            loose.box(x0+.38,x0+.47,y-.72,y+.72,z+1.04,z+2.22,"panel")
    elif style in {"office","map"}:
        for j in range(2 if w>5.65 else 1):
            xx=x0+1.36+j*2.11
            yy=y1-1.11 if room["access"]=="south" else y0+1.04
            table(furniture,xx,yy,z,1.36,.73)
            monitor(loose,xx,yy+.12,z)
            chair(loose,xx,yy-.68,z,0)
        shelves(furniture,x1-.73,y1-.30,z,1.05,.40,1.41,glass=style=="map")
        if style=="map":
            furniture.box(x1-1.16,x1-.38,y0+.36,y0+1.13,z+.032,z+.79,"equipment")
            for j in range(4):
                h=z+.16+j*.138
                furniture.box(x1-1.18,x1-.36,y0+.34,y0+.37,h,h+.088,"wood")
    elif style in {"reading","lounge"}:
        ty=y-.45 if room["access"]=="north" else y+.47
        table(furniture,x,ty,z,min(2.1,w-.85),.82)
        for p in (x-.54,x+.54):
            chair(loose,p,ty-.72,z,0)
            chair(loose,p,ty+.72,z,math.pi)
        for offset in (-.64,.65):
            shelves(furniture,x1-1.05,y+offset,z,1.23,.32,1.70) if d>5.0 else shelves(furniture,x1-.75,y1-.27,z,1.05,.36,1.58)
            if d <= 5.0:
                break
        loose.plate(x-.34,ty,.23,.29,z+.769,z+.790,.007,"paper")
        loose.plate(x+.44,ty-.22,.26,.19,z+.769,z+.788,.007,"paper")
    elif style=="store":
        shelves(furniture,x0+.66,y1-.35,z,.99,.53,1.92)
        shelves(furniture,x1-.78,y1-.35,z,1.16,.53,1.92)
        loose.box(x0+.46,x0+.98,y0+.41,y0+.99,z+.03,z+.43,"equipment")
    else:
        for j in range(2):
            px=x0+.65+j*.89
            py=y1-.71
            furniture.plate(px,py+.028,.32,.39,z,z+.218,.086,"panel")
            furniture.plate(px,py,.56,.72,z+.155,z+.447,.123,"panel")
            furniture.plate(px,py+.32,.43,.23,z+.443,z+.75,.027,"panel")
            furniture.box(px-.31,px-.29,y1-1.34,y1-.20,z+.17,z+1.94,"stone_light")
        px=x1-.61
        py=y0+.55
        furniture.plate(px,py,.65,.49,z+.788,z+.845,.088,"panel")
        furniture.box(px-.19,px+.19,py-.15,py+.16,z,z+.788,"stone_light")
        loose.tube([(px,py+.16,z+.84),(px,py+.16,z+1.04),(px,py+.056,z+1.04)],.022,"steel")
    emit_fit(model,room,style+"-furnishings",furniture)
    if loose.faces:
        emit_fit(model,room,style+"-equipment-and-chairs",loose,"equipment")
