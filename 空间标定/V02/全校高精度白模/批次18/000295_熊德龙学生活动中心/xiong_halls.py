
"""Hall 205, its own seating racks, stage and equipment, and the 105 teaching auditorium."""
from __future__ import annotations

from math import cos, hypot, pi, sin
from xiong_interiors import L2_AISLE, ROOMS, cabinet, display_screen, fixture, soft_chair, table
from xiong_mesh import LEVEL, Mesh, add_path, material, poly_axis_mesh

HALL_SOURCES=('I-01','I-02','I-03','I-05','I-15')
ROOM_105=('I-01','I-02','I-07')
SEAT_DATA=[]

def auditorium_chair(m,u,s,z):
    # Fairly high solid pedestal, slim curved-top timber back, upholstered seat, and individual arms.
    m.block(u-.173,s-.128,z+.003,u+.174,s+.128,z+.068,'shadow')
    for dx in (-.181,.181):
        m.block(u+dx-.026,s-.14,z+.038,u+dx+.026,s+.17,z+.473,'wood_dark')
        m.block(u+dx-.043,s-.185,z+.57,u+dx+.043,s+.214,z+.627,'seat_back')
        m.panel((u+dx,s-.142),(u+dx,s+.173),z+.095,z+.576,.045,'shadow')
    seat_plan=[(u-.16,s-.174),(u+.16,s-.174),(u+.208,s-.125),(u+.208,s+.183),
               (u+.158,s+.228),(u-.158,s+.228),(u-.208,s+.183),(u-.208,s-.125)]
    m.wedge(seat_plan,z+.406,z+.479,'seat')
    x0,x1=u-.211,u+.211
    rear=s-.193
    backshape=[(x0,rear+.052,z+.41),(x1,rear+.052,z+.41),(x1,rear-.018,z+.888),(u+.154,rear-.035,z+.932),
               (u-.156,rear-.035,z+.932),(x0,rear-.018,z+.888)]
    m.append(backshape+[(x,y+.052,zz) for x,y,zz in backshape],
             [(0,5,4,3,2,1),(6,7,8,9,10,11),*( (k,(k+1)%6,(k+1)%6+6,k+6) for k in range(6))],'seat_back')
    m.panel((x0+.014,rear+.045),(x1-.014,rear+.045),z+.532,z+.862,.055,'seat')
    m.block(u-.045,rear-.044,z+.848,u+.045,rear-.033,z+.877,'shadow')
    return m

def stage_outline():
    across=[(u,44.08+.0039*(u-29.4)**2) for u in [21.6+i*.47 for i in range(34)]]
    return [*across,(37.26,50.76),(21.6,50.76)]

def stage_body(row,z):
    p=stage_outline()
    stage=poly_axis_mesh(p,z-.014,z+.705,'wood')
    stage.build('205 可编辑浅弧实台面','L2-205.stage-deck','Hall 205','floor',HALL_SOURCES,
                'photo_estimated','support','L2','L2-205',anchor=True)
    band=Mesh()
    for a,b in zip(p[:-2],p[1:-2]):
        band.panel(a,b,z+.066,z+.154,.043,'band')
        band.panel(a,b,z+.154,z+.197,.028,'light')
        band.panel(a,b,z+.632,z+.709,.042,'wood_dark')
    fixture(row,'curved-stage-edge-and-light-strip',band,'equipment','photo_estimated')
    side=Mesh()
    for u in (20.45,37.38):
        for j in range(4):
            zz=z+(j+1)*.705/4
            side.block(u,44.70+j*.31,z-.008,u+.99,45.01+j*.31,zz,'wood')
        side.block(u,45.94,z-.003,u+1.03,47.17,z+.705,'wood')
    side.block(21.48,45.94,z-.003,21.60,47.17,z+.705,'wood')
    side.block(37.26,45.94,z-.003,37.38,47.17,z+.705,'wood')
    side.build('两侧通台踏步','L2-205.stage-side-steps','Hall 205','stair',HALL_SOURCES,'inferred','support','L2','L2-205')
    bridge=Mesh().block(35.11,50.76,z-.01,36.68,51.50,z+.705,'wood')
    bridge.build('台后连接板','L2-205.stage-passage','Hall 205','floor',HALL_SOURCES,
                 'inferred','support','L2','L2-205')
    back_steps=Mesh()
    for i in range(4):
        s=51.50+i*.30
        back_steps.block(35.17,s,z-.02,36.52,s+.300,z+(.705/4.)*(3-i),'wood')
    back_steps.build('换层后台踏板','L2-205.backstage-treads','Hall 205','stair',HALL_SOURCES,
                     'inferred','support','L2','L2-205')
    add_path('205_stage_side_walk','L2',[(20.95,44.49,z),*[(20.95,44.855+i*.31,z+(i+1)*.705/4.) for i in range(4)],
                                          (20.95,46.30,z+.705),(22.05,46.30,z+.705)],.19)
    add_path('205_backstage_passage','L2',[(35.81,49.68,z+.705),(35.81,50.69,z+.705),(35.81,51.27,z+.705),
                   *[(35.81,51.65+i*.30,z+(.705/4.)*(3-i)) for i in range(4)],(35.81,52.88,z),
                   (33.15,52.88,z),(33.15,53.32,z)],.19)
    return z+.705

def hall_wall_details(row,z):
    rear=Mesh()
    for j in range(10):
        u=22.05+1.27*j
        delta=.053*(1-cos((u-29.45)*.45))
        s=50.67+delta
        rear.wedge([(u,s+.07),(u+.07,s-.020),(u+1.13,s-.020),(u+1.19,s+.072),
                     (u+1.19,s+.155),(u,s+.155)],z+.72,z+4.25,'acoustic')
        rear.panel((u,s+.095),(u+1.19,s+.095),z+2.27,z+2.302,.07,'joint')
    for j in range(112):
        u=21.94+j*.126
        rear.block(u,50.64,z+4.26,u+.042,50.80,z+5.54,'wood_dark')
    fixture(row,'sculpted-acoustic-panel-shell',rear,'equipment','photo_estimated')
    reartrim=Mesh().block(22.4,50.36,z+4.70,36.25,50.56,z+5.11,'shadow')
    reartrim.block(22.63,50.31,z+4.748,36.02,50.39,z+5.062,'screen')
    reartrim.block(22.61,50.294,z+4.812,36.04,50.327,z+4.861,'band')
    fixture(row,'13m-electronic-banner',reartrim,'equipment','photo_estimated')
    bands=Mesh()
    for xx in (19.94,38.88):
        for i in range(165):
            s=23.95+i*.158
            if xx>30 and any(a-.1<s<b+.1 for a,b in [(32.1,33.66),(38.3,39.86),(43.1,44.66)]):
                if s<44.66:
                    bands.block(xx-.032,s,z+2.83,xx+.032,s+.043,z+4.10,'wood_dark')
                continue
            bands.block(xx-.032,s,z+.17,xx+.032,s+.041,z+3.73 if s<43.7 else z+4.72,'wood_dark')
        bands.block(xx-.052,24.09,z+3.79,xx+.052,42.97,z+3.95,'shadow')
    fixture(row,'audience-wall-absorption-slats',bands,'equipment','photo_estimated')
    cols=Mesh()
    for u in (20.35,38.44):
        for s in (28.82,35.58,41.50):
            surface=z+max(0,.84-(s-29)*.072)
            cols.rod((u,s,surface-.08),(u,s,z+5.85),.27,'screen',24)
    cols.build('音乐厅同栋侧墙圆柱', 'L2-205.audience-columns','Hall 205','column',HALL_SOURCES,
               'photo_estimated','obstacle','L2','L2-205')
    booth=Mesh()
    for u in (20.75,25.21,29.67):
        booth.block(u,23.68,z+2.12,u+.075,23.80,z+3.08,'shadow')
    for dz in (2.12,3.02):
        booth.block(20.72,23.64,z+dz,29.72,23.81,z+dz+.067,'shadow')
    for a,b in [(20.82,25.17),(25.29,29.64)]:
        booth.block(a,23.707,z+2.18,b,23.739,z+3.00,'glass')
    fixture(row,'rear-control-booth-window',booth,'equipment','photo_estimated')
    frames=Mesh()
    for s in (32.1,38.3,43.1):
        for v in (s,s+1.52):
            frames.block(39.0,v-.049,z,39.24,v+.05,z+2.72,'wood_dark')
        frames.block(39.0,s,z+2.65,39.24,s+1.57,z+2.74,'wood_dark')
        frames.panel((39.14,s+.10),(39.92,s+.10),z+.044,z+2.59,.057,'wood')
    fixture(row,'side-egress-frames-and-open-leaves',frames,'fixture','photo_estimated')
    trim=Mesh()
    for u in (20.5,38.25):
        trim.block(u-.12,46.33,z+.694,u+.12,46.65,z+1.88,'shadow')
        for q in (1.03,1.43,1.74):
            trim.rod((u,46.29,z+q),(u,46.35,z+q),.079,'screen',18)
    fixture(row,'stage-speaker-columns',trim,'equipment','photo_estimated')

def rounded_rectangle(u,s,width,depth,radius):
    """One consistently oriented perimeter for all section rings of a cloud."""
    radius=min(radius,width*.23,depth*.46)
    u0,u1=u-width/2,u+width/2
    s0,s1=s-depth/2,s+depth/2
    corners=((u1-radius,s1-radius,0),(u0+radius,s1-radius,pi/2),
             (u0+radius,s0+radius,pi),(u1-radius,s0+radius,3*pi/2))
    return [(x+radius*cos(angle+pi*j/16),y+radius*sin(angle+pi*j/16))
            for x,y,angle in corners for j in range(9)]

def acoustic_cloud(u,s,z,width,depth):
    """Round all edges, give the panel a full curved underside and a separate crown."""
    section=((.80,.61,.50,-.304),(.94,.78,.56,-.295),(.982,.886,.615,-.254),
             (1.0,.964,.66,-.166),(1.0,1.0,.67,-.040),(1.0,1.0,.67,.052),
             (.990,.950,.635,.121),(.954,.863,.55,.171))
    rings=[rounded_rectangle(u,s,width*wu,depth*wd,r) for wu,wd,r,_ in section]
    verts=[(x,y,z+section[k][3]) for k,ring in enumerate(rings) for x,y in ring]
    count=len(rings[0])
    faces=[tuple(reversed(range(count)))]
    for k in range(len(rings)-1):
        start=k*count
        for i in range(count):
            j=(i+1)%count
            faces.append((start+i,start+j,start+count+j,start+count+i))
    faces.append(tuple(range(len(verts)-count,len(verts))))
    mats=['plaster']*(1+count*4)+['acoustic']*(len(faces)-1-count*4)
    return Mesh().append(verts,faces,mats,[False]+[True]*(len(faces)-2)+[False])

def suspended_acoustics(row,z):
    material('hall_slot',(.155,.176,.184),.72)
    material('hall_track',(.135,.153,.158),.62)
    material('hall_hanger',(.333,.358,.363),.52)
    clouds=((26.36,17.15,2.72,5.53),(29.78,17.20,2.81,5.56),(33.20,17.25,2.87,5.58),
            (36.63,17.23,2.83,5.60),(40.07,17.12,2.76,5.66),(43.38,16.24,2.56,5.77),
            (46.33,15.46,2.48,5.86),(49.16,14.10,2.30,5.92))
    c_u=29.40
    anchor_z=z+6.72
    hangers=Mesh()
    slots=Mesh()
    tracks=Mesh()
    aim=Mesh()
    supports=[]
    for i,(s,width,depth,offset) in enumerate(clouds):
        top=z+offset
        cloud=acoustic_cloud(c_u,s,top,width,depth)
        if i==0:
            comp='suspended-long-acoustic-clouds'
        else:
            comp=f'cloud-{i+1:02d}'
        fixture(row,comp,cloud,'equipment','photo_estimated',component_revision='R02',
                cloud_depth_m=depth,cloud_width_m=width,cloud_profile_height_m=.475,
                design_real_photo_clause='2024 观众侧可见圆钝白色长云板；设计尺寸推定')
        for frac in (-.39,-.13,.13,.39):
            u=c_u+frac*width
            for v in (s-.63,s+.63):
                hangers.block(u-.09,v-.084,anchor_z-.089,u+.09,v+.084,anchor_z+.02,'hall_hanger')
                hangers.rod((u,v,top+.123),(u,v,anchor_z-.06),.020,'hall_hanger',9)
                hangers.block(u-.12,v-.061,top+.103,u+.12,v+.061,top+.167,'hall_hanger')
                supports.append([u,v,top+.123,anchor_z])
            if abs(frac)>.2:
                hangers.rod((u,s+.63,top+.168),(u+.25,s+.78,anchor_z-.05),.012,'hall_hanger',8)
        if i+1==len(clouds):
            continue
        next_s,next_w,next_d,next_h=clouds[i+1]
        gap_a=s+depth/2
        gap_b=next_s-next_d/2
        ctr=(gap_a+gap_b)/2
        half=min(width,next_w)*.493
        aa,bb=c_u-half,c_u+half
        # The dark reveal has a solid backing above the fixtures and side blades
        # which rise behind the curved panel edges, leaving the visible channel open.
        slots.block(aa,gap_a-.072,z+6.412,bb,gap_b+.081,z+6.61,'hall_slot')
        for edge in (gap_a-.055,gap_b+.055):
            slots.block(aa,edge-.037,top+.070,bb,edge+.037,z+6.53,'hall_slot')
        rail_low=max(top,z+next_h)-.065
        tracks.block(aa+.15,ctr-.069,rail_low,bb-.15,ctr+.069,rail_low+.091,'hall_track')
        for u in (aa+.44,aa+2.90,c_u,bb-2.90,bb-.44):
            tracks.rod((u,ctr,rail_low+.074),(u,ctr,z+6.45),.018,'hall_track',10)
        qty=10 if i>=4 else 7
        for j in range(qty):
            x=aa+.60+(j/(qty-1))*(bb-aa-1.20)
            tracks.block(x-.111,ctr-.065,rail_low-.083,x+.111,ctr+.065,rail_low+.025,'hall_track')
            z0=rail_low-.070
            target=(x+(c_u-x)*.021,ctr+.108,z0-.197)
            aim.rod((x,ctr,z0),target,.087 if i>=4 else .071,'hall_track',14,tip=.077 if i>=4 else .065)
            tx,ts,tz=target
            aim.rod((tx,ts-.018,tz+.030),(tx,ts+.015,tz-.022),.053 if i>=4 else .047,'light',14)
    fixture(row,'cloud-hangers-and-slotted-braces',hangers,'equipment','inferred',
            component_revision='R02',support_count=len(supports))
    fixture(row,'deep-ceiling-light-troughs',slots,'equipment','photo_estimated',component_revision='R02')
    fixture(row,'real-track-carriers',tracks,'equipment','photo_estimated',component_revision='R02')
    fixture(row,'aimed-track-spotlights',aim,'equipment','photo_estimated',component_revision='R02')

def stage_wing_returns(row,stage_z):
    """Splayed left and right acoustic returns and framed recesses visible in 2024."""
    material("hall_wing_recess",(.115,.143,.148),.72)
    wings={
        'west':[
            ((21.81,46.60),(21.96,47.28),False),
            ((21.96,47.28),(22.25,48.23),False),
            ((22.25,48.23),(22.56,49.20),True),
            ((22.56,49.20),(23.30,49.98),False),
            ((23.30,49.98),(24.07,50.58),False),
        ],
        'east':[
            ((37.28,46.76),(37.09,47.46),False),
            ((37.09,47.46),(36.88,48.19),False),
            ((36.88,48.19),(36.64,49.15),True),
            ((36.64,49.15),(36.56,50.05),False),
            ((36.56,50.05),(36.58,50.61),False),
        ],
    }
    for side,segments in wings.items():
        off=-1 if side=='west' else 1
        base=Mesh()
        slats=Mesh()
        casing=Mesh()
        for a,b,opened in segments:
            base.panel(a,b,stage_z+2.49,stage_z+4.64,.32,'wood_dark')
            if opened:
                # Recess has real jambs, a ceiling reveal and a backed pocket.
                casing.panel(a,b,stage_z+2.43,stage_z+2.55,.42,'hall_wing_recess',off*.11)
                casing.panel(a,b,stage_z+.036,stage_z+2.50,.19,'hall_wing_recess',-off*.78)
                for anchor in (a,b):
                    cross=(b[0]-a[0],b[1]-a[1])
                    ort=(-cross[1]/hypot(*cross),cross[0]/hypot(*cross))
                    inner=(anchor[0]-ort[0]*off*.82,anchor[1]-ort[1]*off*.82)
                    casing.panel(anchor,inner,stage_z+.010,stage_z+2.49,.18,'wood_dark')
            else:
                base.panel(a,b,stage_z+.010,stage_z+2.50,.34,'wood_dark')
                casing.panel(a,b,stage_z+.023,stage_z+.167,.362,'shadow')
            casing.panel(a,b,stage_z+2.50,stage_z+2.645,.39,'wood_dark')
            casing.panel(a,b,stage_z+4.61,stage_z+4.708,.37,'shadow')
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=hypot(dx,dy)
            qty=max(2,round(length/.106))
            for i in range(qty):
                seg=(i+.15)/qty
                end=(i+.57)/qty
                x0=(a[0]+dx*seg,a[1]+dy*seg)
                x1=(a[0]+dx*end,a[1]+dy*end)
                slats.panel(x0,x1,stage_z+2.644,stage_z+4.622,.090,'acoustic',off*.207)
                if not opened:
                    slats.panel(x0,x1,stage_z+.168,stage_z+2.49,.081,'wood',off*.209)
        fixture(row,f'stage-return-{side}',base,'equipment','photo_estimated',
                component_revision='R02',return_plan_depth_m=round(segments[-1][1][1]-segments[0][0][1],3))
        fixture(row,f'stage-return-{side}-timber-slats',slats,'equipment','photo_estimated',component_revision='R02')
        fixture(row,f'stage-return-{side}-reveal-frames',casing,'fixture','photo_estimated',component_revision='R02')

def independent_stage_display(row,stage_z):
    material('hall_LED_face',(.266,.303,.311),.46)
    material('hall_LED_border',(.138,.160,.163),.50)
    material('hall_LED_back',(.258,.271,.277),.66)
    center_u=29.46
    face_span=10.62
    face_height=3.74
    s_face=49.65
    z_floor=stage_z+.155
    x0,x1=center_u-face_span/2,center_u+face_span/2
    bottom,top=z_floor,z_floor+face_height
    shell=Mesh().block(x0-.047,s_face+.027,bottom-.061,x1+.047,s_face+.203,top+.059,'hall_LED_back')
    shell.block(x0-.074,s_face-.005,bottom-.082,x0+.039,s_face+.097,top+.082,'hall_LED_border')
    shell.block(x1-.039,s_face-.005,bottom-.082,x1+.074,s_face+.097,top+.082,'hall_LED_border')
    shell.block(x0+.035,s_face-.005,bottom-.077,x1-.035,s_face+.093,bottom+.043,'hall_LED_border')
    shell.block(x0+.035,s_face-.005,top-.030,x1-.035,s_face+.093,top+.073,'hall_LED_border')
    fixture(row,'2024-central-display-housing',shell,'equipment','photo_estimated',
            component_revision='R02',visible_width_m=face_span,visible_height_m=face_height,
            display_context='2024-03-30 documented event equipment; mounting and current permanence are inferred')
    panel=Mesh()
    cols,rows=20,9
    for i in range(cols):
        for j in range(rows):
            u0=x0+.044+(face_span-.088)*i/cols
            u1=x0+.044+(face_span-.088)*(i+1)/cols
            z0=bottom+.044+(face_height-.088)*j/rows
            z1=bottom+.044+(face_height-.088)*(j+1)/rows
            panel.block(u0+.0018,s_face+.004,z0+.0015,u1-.0018,s_face+.025,z1-.0015,'hall_LED_face')
    fixture(row,'2024-central-display-LED-tiles',panel,'equipment','photo_estimated',
            component_revision='R02',panel_modules=cols*rows)
    support=Mesh()
    for u in (x0+.48,center_u-1.76,center_u+1.76,x1-.48):
        support.block(u-.143,s_face+.135,stage_z+.009,u+.143,s_face+.215,bottom+.229,'hall_LED_border')
        support.block(u-.210,s_face+.09,stage_z,u+.210,s_face+.530,stage_z+.039,'hall_LED_back')
        support.rod((u,s_face+.502,stage_z+.040),(u,s_face+.202,bottom+.416),.029,'hall_LED_back',10)
    for i in range(11):
        x=x0+.45+i*(face_span-.90)/10
        support.block(x-.078,s_face+.193,bottom+.24,x+.078,s_face+.258,top-.19,'hall_LED_border')
    fixture(row,'2024-central-display-floor-anchors',support,'equipment','inferred',
            component_revision='R02',support_floor='L2-205.stage-deck')

def grand_piano(row,z):
    u,s=33.17,47.02
    outline=[(-.72,-.64),(.74,-.64),(.74,-.28),(.70,.17),(.56,.56),(.37,.91),(.13,1.12),
             (-.21,1.16),(-.51,1.03),(-.63,.75),(-.64,.42),(-.72,.14)]
    keys=Mesh()
    body=poly_axis_mesh([(u+x,s+y) for x,y in outline],z+.714,z+.967,'shadow')
    for du,ds in [(-.57,-.47),(.56,-.48),(.17,.88)]:
        body.rod((u+du,s+ds,z+.088),(u+du,s+ds,z+.78),.049,'shadow',13,tip=.075)
        body.rod((u+du-.052,s+ds,z+.052),(u+du+.051,s+ds,z+.052),.056,'steel',14)
    body.block(u-.183,s-.60,z+.52,u+.184,s-.506,z+.721,'shadow')
    for dx in (-.087,0,.087):
        body.rod((u+dx,s-.555,z+.52),(u+dx*.93,s-.716,z+.115),.02,'wood_dark',9)
        body.block(u+dx-.024,s-.764,z+.101,u+dx+.025,s-.683,z+.133,'steel')
    body.block(u-.725,s-.834,z+.696,u+.742,s-.613,z+.757,'shadow')
    for n in range(52):
        x=u-.661+n*.026
        keys.block(x,s-.809,z+.754,x+.024,s-.622,z+.78,'white_keys')
        if n%7 in (0,1,3,4,5):
            keys.block(x+.016,s-.739,z+.777,x+.029,s-.626,z+.804,'black_keys')
    fixture(row,'grand-piano-keyboard-and-pedals',body,'equipment','photo_estimated')
    fixture(row,'grand-piano-white-and-raised-keys',keys,'equipment','photo_estimated')
    lid=Mesh().wedge([(u+x,s+y) for x,y in outline],[z+1.025+(x+.72)*.177 for x,y in outline],
                     [z+1.061+(x+.72)*.177 for x,y in outline],'shadow')
    lid.rod((u+.48,s+.42,z+.94),(u+.53,s+.49,z+1.23),.019,'wood_dark',10)
    lid.panel((u-.49,s-.39),(u+.42,s-.39),z+.99,z+1.25,.039,'shadow')
    fixture(row,'grand-piano-articulated-lid-and-music-desk',lid,'equipment','photo_estimated')
    table(Mesh(),u,s-1.26,z,.668,.369,.477,'seat').build('音乐厅钢琴凳','L2-205.piano-bench','Hall 205','furniture',
                                                       HALL_SOURCES,'photo_estimated','obstacle','L2','L2-205')
    props=Mesh()
    for x,y in [(24.86,47.24),(27.35,47.90),(29.22,47.62)]:
        for t in (0,2.09,4.19):
            props.rod((x,y,z+.11),(x+.27*cos(t),y+.27*sin(t),z+.012),.014,'steel',7)
        props.rod((x,y,z+.09),(x,y,z+1.10),.019,'steel',10)
        props.wedge([(x-.28,y-.083),(x+.28,y-.083),(x+.28,y+.083),(x-.28,y+.083)],
                    [z+.97,z+.97,z+1.14,z+1.14],[z+1.02,z+1.02,z+1.185,z+1.185],'shadow')
        soft_chair(props,x,y+.682,z,pi)
    fixture(row,'movable-music-stands-and-stage-chairs',props,'equipment','photo_estimated')

def music_hall():
    row=ROOMS['L2-205']; z=LEVEL['L2']
    pitch=.939; start=26.16
    steps=Mesh()
    aisle=[]
    seats=[]
    for j in range(18):
        vv=start+pitch*j
        tall=z+.042+(17-j)*.070
        steps.block(19.84,vv,z-.019,38.96,vv+pitch,tall,'wood_dark')
        aisle.append((L2_AISLE,vv+pitch*.47,tall))
        for native,x,n in [('west',21.50,8),('center',26.96,9),('east',32.94,8)]:
            cluster=Mesh()
            rows=[]
            for k in range(n):
                u=x+.260+.520*k
                s=vv+.54+.035*((u-29.4)/9.)**2
                auditorium_chair(cluster,u,s,tall)
                rows.append([u,s,tall])
            fixture(row,f'Row{j+1:02d}.{native}',cluster,evidence='photo_estimated',seat_count=n,
                    chair_back_plywood=True)
            seats.extend(rows)
    steps.build('205 阶梯式观众区实体踏面','L2-205.raked-audience','Hall 205','floor',
                HALL_SOURCES,'inferred','support','L2','L2-205',anchor=True)
    rises=Mesh()
    entry=[]
    for i in range(8):
        v=24.14+.245*i
        top=z+1.232*(i+1)/8
        rises.block(31.44,v,z-.027,33.13,v+.245,top,'wood_dark')
        entry.append((L2_AISLE,v+.13,top))
    rises.block(31.44,26.1,z-.025,33.13,26.16,z+1.232,'wood_dark')
    rises.build('后门至首排的实落差踏步','L2-205.rear-aisle-stair','Hall 205','stair',HALL_SOURCES,
                'inferred','support','L2','L2-205')
    add_path('205_center_right_aisle','L2',[(L2_AISLE,23.93,z),*entry,(L2_AISLE,26.128,z+1.232),
             *aisle,(L2_AISLE,43.33,z)],.24)
    add_path('205_full_front_cross_aisle','L2',[(21.30,43.42,z),(26.27,43.42,z),(32.29,43.42,z),(37.72,43.42,z)],.21)
    aisle_left=[(26.3,v,h) for _,v,h in aisle]
    add_path('205_second_interior_aisle','L2',aisle_left,.23)
    stage_z=stage_body(row,z)
    ceiling=Mesh().block(19.75,23.62,z+6.61,39.05,51.08,z+6.85,'acoustic')
    ceiling.build('205 云板上部独立实顶','L2-205.ceiling-shell','Hall 205','ceiling',HALL_SOURCES,
                  'inferred',None,'L2','L2-205')
    hall_wall_details(row,z)
    stage_wing_returns(row,stage_z)
    independent_stage_display(row,stage_z)
    suspended_acoustics(row,z)
    grand_piano(row,stage_z)
    SEAT_DATA.extend(seats)

def lecture_hall():
    row=ROOMS['L1-105']; z=LEVEL['L1']; u0,s0,u1,s1=row['bounds_architecture_u_s_m']
    treads=Mesh()
    for j in range(10):
        y=33.05+j*1.226
        h=z+(9-j)*.042+.018
        treads.block(u0+.17,y-.60,z-.025,u1-.17,y+.626,h,'terrazzo')
        audience=Mesh()
        for no,(ax,bx) in enumerate([(23.12,27.03),(28.52,32.44),(34.10,38.0)]):
            count=5
            chunks=[(ax+(bx-ax)*k/count,y+.32+.105*((ax+(bx-ax)*k/count-30)/8)**2) for k in range(count+1)]
            for k,(a,b) in enumerate(zip(chunks,chunks[1:])):
                xx=(a[0]+b[0])/2; yy=(a[1]+b[1])/2
                table(audience,xx,yy,h,(bx-ax)/count-.026,.325,.728)
                soft_chair(audience,xx,yy-.46,h)
        fixture(row,f'curved-teaching-desk-row-{j+1:02d}',audience,seat_count=15)
    treads.build('报告厅轻斜阶区实板','L1-105.raked-floor','Lecture 105','floor',ROOM_105,
                 'inferred','support','L1','L1-105')
    front=Mesh().block(u0+.46,46.42,z,u1-.46,48.93,z+.219,'wood')
    front.build('报告厅前区工作地台','L1-105.podium-platform','Lecture 105','floor',ROOM_105,'inferred','support','L1','L1-105')
    m=display_screen(Mesh(),29.46,48.65,z+1.36,5.54,1.62,'s')
    cabinet(m,27.86,47.16,z+.22,1.05,.58,1.12)
    for u in (24.18,35.73):
        m.block(u-.139,48.65,z+2.14,u+.139,48.91,z+2.85,'shadow')
    fixture(row,'projection-screen-lectern-and-loudspeakers',m,'equipment')
    power=Mesh()
    for y in (34.60,38.21,41.84,45.1):
        for u in (24.38,29.94,35.12):
            power.block(u-.53,y-.12,z+3.64,u+.53,y+.12,z+3.688,'light')
    fixture(row,'held-ceiling-light-panels',power,'equipment')
