"""Editable furniture, terminal bank and two ceilings based on the 2017 room photos."""

import math

from geometry_296 import Parts


def rounded_rect(x, y, hx, hy, radius, segments=5):
    corners=((hx-radius,-hy+radius,-math.pi/2),(hx-radius,hy-radius,0),
             (-hx+radius,hy-radius,math.pi/2),(-hx+radius,-hy+radius,math.pi))
    return [(x+cx+radius*math.cos(a+j*math.pi/(2*segments)),y+cy+radius*math.sin(a+j*math.pi/(2*segments)))
            for cx,cy,a in corners for j in range(segments+1)]


def surfaced_loft(parts, rings, finish):
    n=len(rings[0]); count=len(rings)
    faces=[tuple(reversed(range(n))),tuple(range(n*(count-1),n*count))]
    for level in range(count-1):
        base=level*n
        faces.extend((base+i,base+(i+1)%n,base+n+(i+1)%n,base+n+i) for i in range(n))
    parts.add([p for layer in rings for p in layer],faces,finish)


def caster(parts, x, y, floor, radius):
    centre=floor+radius+.003
    parts.tube((x,y-.017,centre),(x,y+.017,centre),radius,"seminar_charcoal",12)
    parts.tube((x,y-.027,centre),(x,y+.027,centre),radius*.46,"seminar_trim",10)
    for sign in (-1,1):
        parts.beam((x,y+sign*.021,centre),(x-.004,y+sign*.017,centre+.045),.023,.021,"seminar_trim")
    parts.tube((x-.004,y,centre+.035),(x-.004,y,centre+.085),.022,"seminar_trim",10)


def rounded_seminar_chair(parts,x,y,z):
    cushions=[[(u,v,z+h) for u,v in rounded_rect(x-.006,y,.222-inset,.207-inset,.065-inset)]
              for h,inset in ((.431,.009),(.448,0),(.480,.006),(.489,.018))]
    surfaced_loft(parts,cushions,"seminar_charcoal")
    # The tapered, reclined open frame carries horizontal slats above a clear lumbar opening.
    outer=rounded_rect(0,.700,.230,.177,.043)
    inner=rounded_rect(0,.711,.181,.127,.032)

    def location(a,h,offset=0):
        taper=.84+.16*max(0.,min(1.,(h-.525)/.35))
        return (x+.145+.245*(h-.525)+offset,y+a*taper,z+h)

    n=len(outer)
    vertices=[location(a,h,o) for o in (-.014,.024) for contour in (outer,inner) for a,h in contour]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+j,n+i),(2*n+i,3*n+i,3*n+j,2*n+j),
                      (i,2*n+i,2*n+j,j),(n+i,n+j,3*n+j,3*n+i)))
    parts.add(vertices,faces,"seminar_trim")
    for j in range(12):
        h=.640+j*.0146
        width=.177-.032*max(0.,(h-.795)/.023)
        parts.beam(location(-width,h,.001),location(width,h,.001),.011,.007,"seminar_charcoal")
    parts.beam(location(-.147,.618,.001),location(.147,.618,.001),.028,.016,"seminar_trim")
    for a in (-.123,-.083,-.042,0,.042,.083,.123):
        parts.beam(location(a,.572,.002),location(a*.88,.614,.002),.010,.009,"seminar_trim")
    # The narrow opening below the lumbar plate remains empty and can be ray-checked.
    for side in (-1,1):
        v=y+side*.162
        parts.beam((x-.191,v,z+.107),(x+.165,v,z+.570),.030,.034,"seminar_trim")
        parts.beam((x+.196,v,z+.107),(x-.118,v,z+.438),.029,.031,"seminar_trim")
        parts.beam((x-.073,v,z+.453),(x+.164,v,z+.535),.041,.033,"seminar_trim")
        parts.tube((x+.012,v-.024,z+.344),(x+.012,v+.024,z+.344),.031,"seminar_charcoal",12)
        caster(parts,x-.191,v,z,.029)
        caster(parts,x+.196,v,z,.029)
    parts.beam((x-.068,y-.16,z+.365),(x-.068,y+.16,z+.365),.027,.026,"seminar_trim")


def mobile_seminar_table(parts,x,y,width,z):
    rings=[[(a,b,z+h) for a,b in rounded_rect(x,y,.258-i,width*.5-i,.034-i)]
           for h,i in ((.702,.008),(.710,0),(.731,0),(.739,.008))]
    surfaced_loft(parts,rings,"wood")
    # The continuous panel is suspended below the top and appears clearly from the front of a row.
    contour=rounded_rect(y,z+.456,width*.5-.039,.212,.022)
    parts.loft([(x-.221,a,b) for a,b in contour],[(x-.185,a,b) for a,b in contour],"wood")
    parts.beam((x-.167,y-width*.5+.04,z+.684),(x-.167,y+width*.5-.04,z+.684),.035,.039,"seminar_charcoal")
    for sign in (-1,1):
        v=y+sign*(width*.5-.079)
        parts.tube((x+.087,v,z+.137),(x+.087,v,z+.705),.037,"seminar_charcoal",14)
        parts.beam((x-.219,v,z+.095),(x+.240,v,z+.095),.034,.042,"seminar_trim")
        parts.beam((x+.10,v,z+.126),(x+.104,v,z+.697),.032,.028,"seminar_trim")
        parts.box(x-.19,v-.04,z+.679,x+.177,v+.041,z+.710,"seminar_trim")
        caster(parts,x-.209,v,z,.031)
        caster(parts,x+.227,v,z,.031)


def ceiling_parts(bounds, top, tray):
    u0,v0,u1,v1=bounds
    du=u1-u0
    shell, lighting, ventilation=Parts(),Parts(),Parts()
    face=top-.095 if tray else top-.064
    vb=v0+(.73 if tray else .33); vt=v1-(.73 if tray else .33)
    ub=u0+(.37 if tray else .16); ut=u1-(.37 if tray else .16)
    air_fractions=(.16,.375,.604,.835) if tray else (.21,.50,.779)
    slot_marks=[(u0+du*f,.166,False) for f in air_fractions]
    if tray:
        slot_marks.extend((u0+du*f,.069,True) for f in (.258,.491,.714,.918))
    slot_marks.sort()
    runs=[]
    lead=ub
    for pos,width,lit in slot_marks:
        a=pos-width/2; b=pos+width/2
        runs.append((lead,a))
        shell.box(a,vb,face+.063,b,vt,top,"seminar_neutral")
        for x in (a+.011,b-.011):
            shell.box(x-.008,vb,face+.006,x+.008,vt,face+.066,"seminar_trim")
        if lit:
            lighting.box(a+.018,vb+.022,face+.033,b-.018,vt-.022,face+.045,"seminar_lamp")
            for x in (a+.013,b-.013):
                lighting.box(x-.006,vb+.031,face+.006,x+.006,vt-.031,face+.022,"seminar_lamp")
        else:
            for j in range(5):
                x=a+.026+j*.028
                ventilation.box(x-.005,vb+.027,face+.030,x+.005,vt-.027,face+.050,"seminar_charcoal")
            for fraction in (.18,.48,.77):
                y=vb+(vt-vb)*fraction
                lighting.box(pos-.066,y-.123,face+.010,pos+.066,y+.123,face+.045,"seminar_trim")
                for dy in (-.049,.049):
                    lighting.tube((pos,y+dy,face+.008),(pos,y+dy,face+.030),.028,"seminar_lamp",12)
        lead=b
    runs.append((lead,ut))
    for a,b in runs:
        if tray:
            shell.box(a,vb,face,b,vt,top,"seminar_neutral")
            continue
        x=(a+b)/2
        y_positions=(vb+(vt-vb)*.22,vb+(vt-vb)*.505,vb+(vt-vb)*.78)
        shell.box(a,vb,face,x-.132,vt,top,"seminar_neutral")
        shell.box(x+.132,vb,face,b,vt,top,"seminar_neutral")
        y_lead=vb
        for y in y_positions:
            shell.box(x-.132,y_lead,face,x+.132,y-.132,top,"seminar_neutral")
            lighting.box(x-.111,y-.11,face+.015,x+.111,y+.11,face+.034,"seminar_lamp")
            y_lead=y+.132
        shell.box(x-.132,y_lead,face,x+.132,vt,top,"seminar_neutral")
    edge=face-(.215 if tray else .041)
    margin=.116 if tray else .066
    for p,q in ((v0-.012,vb-margin),(vt+margin,v1+.012)):
        shell.box(u0-.013,p,edge,u1+.013,q,top+.025,"seminar_neutral")
        near=q if p<v0 else p
        shell.box(ub,near-.018,edge+.008,ut,near+.018,edge+.11,"seminar_trim")
    for a,b in ((u0-.017,ub),(ut,u1+.016)):
        shell.box(a,vb-margin,edge,b,vt+margin,top+.019,"seminar_neutral")
    for y in (vb-margin*.52,vt+margin*.52):
        shell.box(ub,y-margin*.5-.005,face+.040,ut,y+margin*.5+.003,top,"seminar_neutral")
        lighting.box(ub+.025,y-.028,face+.012,ut-.025,y+.028,face+.034,"seminar_lamp")
    field_x=(runs[0][0]+runs[0][1])*.5+.08
    checks={"field":[field_x,vb+.83,face],"border":[u0+.45,v0+.28,edge],
            "edge_slot":[u0+.56,vb-margin*.52,face+.012],
            "transverse_light_slots":[[x,vb+.94,face+.033] for x,_,on in slot_marks if on],
            "air_channels":[[x-.003,vb+.50,face+.030] for x,_,on in slot_marks if not on]}
    return shell,lighting,ventilation,checks,face


def cabinet_bank(bounds,door,z):
    u0,_,_,v1=bounds
    left=u0+.59
    right=door-.885
    span=right-left
    bank=Parts()
    low=z+.82
    bank.box(left,v1-.481,z+.022,right,v1-.087,low-.061,"seminar_neutral")
    bank.box(left-.025,v1-.501,low-.060,right+.025,v1-.073,low,"seminar_neutral")
    bank.box(left+.038,v1-.134,low,right-.038,v1-.081,low+1.13,"seminar_neutral")
    for row in range(3):
        for i in range(9):
            a=left+span*i/9; b=left+span*(i+1)/9
            bottom=z+.10+row*.225
            bank.box(a+.007,v1-.505,bottom,b-.007,v1-.480,bottom+.212,"seminar_neutral")
            bank.box(b-.091,v1-.519,bottom+.153,b-.044,v1-.505,bottom+.165,"seminar_trim")
    for frac in (0.,1/3,2/3,1.):
        x=left+span*frac
        bank.box(x-.039,v1-.191,low,x+.038,v1-.075,low+1.13,"seminar_neutral")
    return bank,[left+span*f for f in (1/6,1/2,5/6)],low


def console_display(parts,x,y,base):
    view_w=55*.0254*16/math.hypot(16,9)
    view_h=55*.0254*9/math.hypot(16,9)
    x0=x-view_w*.5; x1=x+view_w*.5
    z0=base+.110; z1=z0+view_h
    # A separate inward-facing glass plane sits behind the actual front bezel.
    for a,b,c,d in ((x0-.062,x1+.062,z0-.071,z0),(x0-.062,x1+.062,z1,z1+.052),
                    (x0-.062,x0,z0,z1),(x1,x1+.062,z0,z1)):
        parts.box(a,y-.057,c,b,y+.018,d,"seminar_trim")
    parts.box(x0,y-.027,z0,x1,y-.005,z1,"av")
    for side in (-1,1):
        q=x+side*(view_w*.5-.124)
        parts.box(q-.046,y-.022,base+.003,q+.046,y+.051,z0-.050,"seminar_trim")
