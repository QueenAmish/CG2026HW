"""Ten Alumni Hall facades digitised from NORTH. Returned windows and openings follow each datum."""
from fabric537 import *
from joinery import fan_unit,rain_pipe
import bpy
def stone_letters(p,txt,x,y,z,size,tag='ink'):
    font=bpy.data.curves.new('刻字','FONT')
    font.font=bpy.data.fonts.load('C:/Windows/Fonts/simhei.ttf',check_existing=True)
    font.size=size;font.body=txt;font.extrude=.002;font.resolution_u=3
    font.align_x='CENTER';font.align_y='CENTER'
    o=bpy.data.objects.new('temp',font);bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update();t=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=t.to_mesh()
    p.mesh([(x+v.co.x,y-v.co.z,z+v.co.y)for v in m.vertices],[tuple(f.vertices)for f in m.polygons],tag)
    t.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(font)
def panel(d,key,frame,a,b,z,h,holes,ref,lev,finish=True):
    p=d.piece('body.'+key,'wall','out',ref,level=lev,at=frame[0],ang=frame[1])
    jamb_panel(p,a,b,0,T,z,h,holes,'mortar')
    p.finish(0 if key in ['north.core.L1','south.body.L2','west.L1','east.B1'] else None)
    p=d.piece('plaster.'+key,'return','in',ref,level=lev,at=frame[0],ang=frame[1])
    jamb_panel(p,a,b,T,T+.009,z,h,holes,'wall');p.finish()
    if finish:
        p=d.piece('bond.'+key,'brick','out',ref,level=lev,at=frame[0],ang=frame[1])
        bottom=z if lev!='B1' else 16.998
        bond(p,d,a,b,bottom,h,holes,.083,.253,.009)
        if lev=='B1':p.block(a,b,-.03,0,z,16.998,'ashlar')
        if p.v:p.finish()
    p=d.piece('band.'+key,'plinth','out',ref,level=lev,at=frame[0],ang=frame[1])
    for u,v in opening_intervals(a,b,holes,z,z+.088):
        if lev!='B1':p.block(u,v,-.048,0,z,z+.085,'soldier')
    for u,v in opening_intervals(a,b,holes,h-.090,h):
        p.block(u,v,-.052,0,h-.089,h,'stone' if lev=='B1' else 'fired')
        # The floor lip is faced, including the recessed half-landing doorways.
        p.block(u,v,-.015,-.002,h,h+.162,'fired')
    if p.v:p.finish()
def arched(d,key,fr,u,width,sill,spring,rise,source,lev,entrance=False):
    # Shoulder to shoulder radial brick arch, true curved intrados and dark timber frame.
    r=width/2
    p=d.piece(key+'.head','arch','out',source,level=lev,at=fr[0],ang=fr[1],why='photo_estimated')
    ts=seq(pi,0,36)
    def pt(t,dr=0):return (u+(r+dr)*cos(t),spring+(rise+dr)*sin(t))
    top=spring+rise+.082
    for i,(a,b) in enumerate(zip(ts,ts[1:])):
        x0,y0=pt(a);x1,y1=pt(b)
        p.extrude([(x0,y0),(x1,y1),(x1,top),(x0,top)],0,T,'mortar','xz')
        p.extrude([pt(a-.002),pt(b+.002),pt(b+.002,.155),pt(a-.002,.155)],-.038,.027,
                  'soldier' if i%3 else 'fired','xz')
        p.extrude([pt(a),pt(b),pt(b,-.073),pt(a,-.073)],.089,.237,'blackwood','xz')
        p.extrude([(u,spring-.001),pt(a,-.071),pt(b,-.071)],.148,.159,'glazing','xz')
    for i in range(1,7):
        x,y=pt(i*pi/7,-.049)
        p.beam((u,.155,spring-.015),(x,.155,y),.029,.033,'blackwood')
    p.center(u,.153,spring-.016,width,.146,.071,'blackwood')
    p.finish()
    if entrance:
        door(d,key,*fr,u,sill,width,spring-sill,T,1,True,True,lev,'dark',True,False,source=source)
    else:
        wood_window(d,key,*fr,u,sill,width,spring-sill,sashes=2,panes=(2,3),source=source,
                  frame='blackwood',sill='stone',header=False,why='photo_estimated')
    return (u-r,u+r,sill,top)
def rosette(p,u,v,z,r):
    # Four cut-out petals per ceramic block. Raised frame and centre are genuinely open.
    for j in range(4):
        ang=pi/4+j*pi*.5
        def xy(x,y):return u+r*(x*cos(ang)-y*sin(ang)),z+r*(x*sin(ang)+y*cos(ang))
        ts=seq(0,2*pi,10)
        for a,b in zip(ts,ts[1:]):
            def pt(t,d):return xy(.392+(.364+d)*cos(t),(.206+d)*sin(t))
            p.extrude([pt(a,0),pt(b,0),pt(b,.083),pt(a,.083)],v-.016,v+.016,'purple','xz')
    for x in (-r,r):p.center(u+x,v,z-r,.027,.049,2*r,'purple')
    for h in (-r,r):p.center(u,v,z+h-.014,2*r,.049,.028,'purple')
    p.rod((u,v-.019,z),(u,v+.019,z),r*.138,'jade',8)
def fret(d,k,fr,u,width,h,source):
    p=d.piece(k+'.ceramic','tracery','out',source,at=fr[0],ang=fr[1],why='photo_estimated')
    n=max(2,round(width/.252));r=.123
    p.center(u,-.022,h-.249,n*.246+.081,.022,.498,'blackwood')
    cells=seq(u-(n-1)*r,u+(n-1)*r,n-1)
    for x in cells:
        for j in (-1,1):rosette(p,x,-.055,h+j*r,r)
    for z in (h-.305,h+.245):
        p.center(u,-.023,z,n*.246+.182,.154,.061,'soldier')
    p.finish()
def square(d,k,frame,u,z,w,h,ref,short=False):
    wood_window(d,k,*frame,u,z,w,h,sashes=(2 if w>1.42 else 1),panes=(2 if w>1.42 else 3,4 if not short else 2),
             source=ref,frame='blackwood',sill='fired',header=False,why='photo_estimated' if 'NORTH' in ref else 'inferred')
    p=d.piece(k+'.course','lintel','out',ref,at=frame[0],ang=frame[1])
    nn=seq(u-w*.5-.082,u+w*.5+.082,max(7,round(w/.077)))
    for i,(a,b) in enumerate(zip(nn,nn[1:])):
        p.block(a+.003,b-.003,-.025,0,z+h,z+h+.147,'soldier' if i%5 else 'fired')
    if not short:
        p.center(u,.121,z+h-.493,w-.064,.094,.059,'dark')
    p.finish()
    return (u-w/2,u+w/2,z,z+h)
def entrance_sign(d,fr):
    p=d.piece('tablet.537','plaque','out','NORTH DETAIL HIST',at=fr[0],ang=fr[1],why='photo_estimated')
    z=F2+.475
    p.center(0,-.058,z,.89,.113,1.939,'stone')
    p.center(0,-.118,z+.046,.782,.022,1.848,'marble')
    for j,ch in enumerate('十友堂'):stone_letters(p,ch,0,-.1302,z+1.514-.537*j,.408,'blackwood')
    for s in (-1,1):
        p.center(s*.767,-.02,z,.38,.034,1.944,'jade')
        for i in range(7):rosette(p,s*.767,-.063,z+.184+i*.263,.127)
    p.finish()
    p=d.piece('north.plates','plaque','out','NORTH USE ADMIN',at=fr[0],ang=fr[1],why='photo_estimated')
    for s in (-1,1):
        u=s*1.696
        p.center(u,-.037,F+1.94,.594,.068,.354,'stone')
        p.center(u,-.073,F+1.96,.549,.01,.307,'marble')
        stone_letters(p,'物理学院' if s==1 else '中山大学',u,-.079,F+2.101,.106,'ink')
    p.center(-1.735,-.042,F+2.403,.381,.074,.222,'cobalt')
    stone_letters(p,'537',-1.735,-.080,F+2.512,.146,'marble')
    p.finish()
def shell(d):
    # Local exterior is -V. North axes reverse world X. Each bay is taken from this house.
    wings=[('north.west',((0,S),pi),M,X,'NORTH DETAIL DESIGN'),
       ('north.core',((0,Y),pi),-M,M,'NORTH DETAIL DESIGN'),
       ('north.east',((0,S),pi),-X,-M,'NORTH DETAIL DESIGN'),
       ('south.west',((0,-S),0),-X,-M,'CAD DESIGN'),
       ('south.body',((0,-Y),0),-M,M,'CAD DESIGN'),
       ('south.east',((0,-S),0),M,X,'CAD DESIGN'),
       ('east',((X,0),pi/2),-S+T,S-T,'DETAIL CAD DESIGN'),
       ('west',((-X,0),-pi/2),-S+T,S-T,'DETAIL CAD DESIGN')]
    for side,fr,a,b,src in wings:
        north=side.startswith('north');end=side in ('east','west')
        axis=d.b['ends' if end else ('north' if north else 'rear')]['axis']
        for i,lv in enumerate(LVS[:-1]):
            z=d.z[lv];top=d.ceiling[lv];key=side+'.'+lv;holes=[]
            for j,xx in enumerate(axis):
                u=-xx if north else xx
                if not a<u<b:continue
                k=key+'.light.'+str(j)
                if north and abs(abs(xx)-STAIR)<.005:
                    if i==0:
                        holes.append((u-.787,u+.787,17.672,top))
                        door(d,k,*fr,u,17.672,1.574,2.307,T,-1,True,True,'L1','red',True,False,source=src)
                    elif i==1:holes.append((u-.787,u+.787,z,19.979))
                    elif i==2:holes.append(square(d,k,fr,u,z+.173,1.316,2.784,src))
                    else:holes.append(square(d,k,fr,u,z+.654,1.157,2.063,src))
                    continue
                if not i:
                    # Ground drops west. All low sills remain clear of the upper real surface.
                    if (north and abs(xx)<3.1) or (end and abs(xx)<1) or abs(xx) in [11.226]:continue
                    h=17.791
                    holes.append(square(d,'basement.'+k,fr,u,h,1.367 if j%2 else .985,.541,'CAD DESIGN',True))
                    continue
                if i==1 and ((north and abs(xx)<.01) or (end and side=='east' and abs(xx)<.25)):
                    holes.append(arched(d,k,fr,u,2.338 if north else 1.834,z,z+2.416,.843,src,lv,True))
                    continue
                if north and abs(xx)<.01 and i==2:continue
                broad=(j in (1,5,7,9,13) if not end else j!=1)
                wide=(2.067 if broad else 1.093) if not end else (2.248 if broad else 1.269)
                if north and i==1 and broad:
                    holes.append(arched(d,k,fr,u,wide,z+.628,z+2.442,.749,src,lv))
                else:
                    heads=[None,2.925,2.731,2.703]
                    hs=.727 if i==1 else .764
                    holes.append(square(d,k,fr,u,z+hs,wide,heads[i]-hs,src))
                if i>1 and (i==3 or not north):
                    fret(d,k,fr,u,wide*.909,z+.292,src)
            panel(d,key,fr,a,b,z,top,holes,src,lv)
        if side=='north.core':entrance_sign(d,fr)
    for j,s in enumerate((-1,1)):
        # Return walls close the steps between the narrow ends and the broad centre.
        for k,t in enumerate((-1,1)):
            fr=((s*M,0),s*pi/2)
            a,b=sorted((t*s*(S-T),t*s*(Y-T)))
            for i,lv in enumerate(LVS[:-1]):
                panel(d,f'cheek.{j}{k}.{lv}',fr,a,b,d.z[lv],d.ceiling[lv],[],'CAD DESIGN',lv)
    for j,x in enumerate([-19.986,-13.838,13.838,19.986]):
        rain_pipe(d,f'drain.south.{j}',(0,-S if abs(x)>M else -Y),0,x,29.171,1.106,.055)
    rain_pipe(d,'down.north.west',(0,S),pi,14.436,29.166,1.117,.056)
    rain_pipe(d,'down.north.east',(0,S),pi,-14.436,29.166,1.117,.056)
    for i,x in enumerate((18.87,15.765,-15.766)):
        fan_unit(d,'north.AC.'+str(i),(0,S),pi,x,F2+1.371,.872,'NORTH DESIGN')
    for f in list(bpy.data.fonts):
        if 'simhei' in f.filepath.lower():bpy.data.fonts.remove(f,do_unlink=True)
