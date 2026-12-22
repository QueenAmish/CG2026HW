"""Preserve the exact lower wall outline and reconstruct each facade's real openings."""
from math import ceil, pi, sin, sqrt

from data_258 import (DOC, FU, FROZEN, HEIGHTS, MAIN_Y, ORTHO, PLAN, ROOF, WALL, WEST,
                      WEST_ATTIC, WEST_ATTIC_GABLE_WIDTH, WEST_PIER_OFFSETS)
from mesh_258 import Face, MeshBuffer
from profiles_258 import Opening, arc_runs, band_brick, cut_wall, facebox, mould, wall_profile


def pair_positions(center,steps):
    return sorted(center+k*value for k in (-1,1) for value in steps)


def attic_pier_stations(face):
    center=face.length*.5
    return [(s, abs(s-center)<5.) for s in pair_positions(center,WEST_PIER_OFFSETS)]


def attic_wing_bays(face):
    stations=attic_pier_stations(face)
    ends=[(.21,stations[0][0]-.659),(stations[-1][0]+.659,face.length-.21)]
    spans=[(stations[i][0]+(.779 if stations[i][1] else .659),
            stations[i+1][0]-(.779 if stations[i+1][1] else .659))
           for i in (0,1,3,4)]
    return ends,spans


def attic_openings(face):
    ends,spans=attic_wing_bays(face)
    sill,head=HEIGHTS[-1]+.827,ROOF-.586
    openings=[]
    for lo,hi in ends:
        center=(lo+hi)*.5
        width=min(3.24,hi-lo-.47)
        openings.append(Opening(center-width*.5,center+width*.5,sill,head,0.,"west-window"))
    for lo,hi in spans:
        center=(lo+hi)*.5
        for a,b in ((lo+.183,center-.268),(center+.268,hi-.183)):
            openings.append(Opening(a,b,sill,head,0.,"west-window"))
    return sorted(openings,key=lambda item:item.a)



def windows(face,index,heading):
    z=HEIGHTS[index]
    c=face.length*.5
    if heading=="west":
        if index==0:
            slots=[Opening(c-2.47,c+2.47,z,z+3.31,0.,"main-entry")]
            slots.extend(Opening(p-2.34,p+2.34,z+.41,z+1.74,1.55,"west-arc")
                         for p in pair_positions(c,(8.02,15.19,22.30)))
            return slots
        if index==5:
            return attic_openings(face)
        groups=pair_positions(c,(6.71,10.33,14.38,18.10,22.10))
        z0=z+.59
        height=1.65
        slots=[Opening(p-1.626,p+1.626,z0,z0+height,0.,"west-window") for p in groups]
        if index<5:
            slots.append(Opening(c-3.044,c+3.044,z,HEIGHTS[index+1],0.,"curtain"))
        return slots
    if heading=="east":
        centers=[2.43,6.73,11.03,15.33,19.63,23.93,27.96,32.20,36.47,40.77,45.05,49.30]
        windows=[(p,2.83 if i%4 else 2.46) for i,p in enumerate(centers)]
    elif heading=="north":
        windows=[(i,2.34 if j not in {1,4} else 1.78)
                 for j,i in enumerate((2.47,6.57,10.59,14.74,18.83,23.0,27.18,30.17))]
    else:
        windows=[(i,2.56 if n in {1,2,5} else 1.89)
                 for n,i in enumerate((2.60,6.95,11.42,15.73,20.01,24.29,28.89))]
    boxes=[]
    for at,w in windows:
        if index==0 and heading=="east" and 19.<=at<=24.:
            continue
        height=1.68 if index else 2.11
        z0=z+.92 if index else z+.97
        if at+w*.5<face.length-.68:
            boxes.append(Opening(at-w*.5,at+w*.5,z0,z0+height,0.,"plain-window"))
    if index==0 and heading=="east":
        boxes.append(Opening(19.14,22.64,z,z+2.65,0.,"service-entry"))
    return boxes


def sash(mesh,glass,sill,face,h,deep=.117):
    a,b,z,t=h.a,h.b,h.base,h.spring
    if h.kind=="main-entry":
        # The recess is open to the interior, with individually modelled concertina leaves at its sides.
        return
    if h.kind=="west-arc":
        grate=mesh
        for i in range(29):
            s=a+.078+(b-a-.156)*i/28.
            facebox(grate,face,s-.012,s+.012,z+.043,h.top(s)-.029,deep+.12,deep+.15,"frame")
        for h0 in (z+.095,z+.675,t-.035):
            facebox(grate,face,a+.028,b-.028,h0-.021,h0+.022,deep+.09,deep+.15,"frame")
        return
    is_curtain=h.kind=="curtain"
    span=b-a
    if is_curtain:
        divides=6
        horizontal=(z+.05,z+.65,z+1.73,z+2.80,t-.055)
        d0,d1=.087,.157
    elif h.kind=="service-entry":
        divides=3
        horizontal=(z+.055,z+1.02,z+2.03,t-.047)
        d0,d1=.12,.22
    else:
        divides=3 if h.kind=="west-window" or span>2.5 else 2
        horizontal=(z+.048,t-.08)
        d0,d1=deep,deep+.092
    stations=[a+.043+i*(b-a-.086)/divides for i in range(divides+1)]
    for i,x in enumerate(stations):
        w=.040 if is_curtain else .056
        facebox(mesh,face,x-w/2,x+w/2,z+.012,t-.012,d0,d1,"frame")
    for h0 in horizontal:
        facebox(mesh,face,a+.017,b-.018,h0-.023,h0+.023,d0,d1,"frame")
    for zi,(l,r) in enumerate(zip(horizontal,horizontal[1:])):
        for k,(a0,b0) in enumerate(zip(stations,stations[1:])):
            mat="glass_mid" if (k+zi)%4 else "glass_light"
            facebox(glass,face,a0+.023,b0-.023,l+.026,r-.025,d1-.016,d1+.003,mat)
    if is_curtain:
        # An opened inner awning is physically projected from the otherwise nearly flat wall of glazing.
        if 19.<z<28.:
            s=a+.22+span*.35
            z0=z+.684
            p=(s,z0),(s+.41,z0-.114),(s+.41,z0+.47),(s,z0+.47)
            xyz=[face.p(x,h,d) for (x,h),d in zip(p,(-.196,-.195,.068,.070))]
            xyz2=[(x+face.n[0]*.029,y+face.n[1]*.029,h) for x,y,h in xyz]
            mesh.add([*xyz,*xyz2], [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),
                                    (2,6,7,3),(3,7,4,0)],"frame")
        return
    facebox(sill,face,a-.073,b+.073,z-.076,z+.016,-.104,deep+.136,"stone_light")
    if h.kind=="west-window":
        facebox(sill,face,a-.05,b+.05,z-.107,z-.064,-.073,.128,"stone")
    elif h.kind!="service-entry":
        facebox(sill,face,a-.035,b+.035,t-.007,t+.037,-.028,.114,"stone")


def balusters(mesh,face,a,b,z,d,radius,count):
    facebox(mesh,face,a,b,z-.035,z+.082,d-.151,d+.18,"stone")
    facebox(mesh,face,a,b,z+.626,z+.703,d-.172,d+.202,"stone_light")
    for k in range(count):
        s=a+(b-a)*(k+.5)/count
        x,y,_=face.p(s,z,d)
        mesh.lathe(x,y,[(z+.076,radius*.60),(z+.109,radius*.67),(z+.175,radius*.42),
            (z+.246,radius*.47),(z+.285,radius*.77),(z+.350,radius),
            (z+.431,radius*.66),(z+.520,radius*.42),(z+.562,radius*.60),
            (z+.629,radius*.67)],"stone_light",14)


def ground_west_detail(builder,face,ports):
    z=HEIGHTS[0]
    c=face.length/2.
    masonry,rail,moulding,lights= (MeshBuffer() for _ in range(4))
    for op in ports:
        if op.kind!="west-arc":
            continue
        a,b=op.a,op.b
        arc_runs(masonry,face,op.center,op.spring,(b-a)/2.,op.rise,.284,-.107,.005,
                 "alt",segments=11,seams=.006)
        balusters(rail,face,a+.125,b-.125,z+.285,-.135,.066,20)
    for row in range(11):
        low=z+.311*row+.012
        high=z+.311*(row+1)-.008
        for i in range(int(face.length/.608)+1):
            l=.007+i*.608+(.304 if row%2 else 0.)
            r=min(face.length-.006,l+.581)
            if r<=l:
                continue
            spans=[(l,r)]
            for op in ports:
                if low>=op.spring+op.rise+.278 or high<=op.base-.015:
                    continue
                nearest=op.center
                if op.rise:
                    R=op.rise+.283
                    cuty=max(0.,low-op.spring)
                    half=((op.b-op.a)/2.+.283)*sqrt(max(0.,1.-(cuty/R)**2))
                else:
                    half=(op.b-op.a)/2.+.019
                left,right=nearest-half,nearest+half
                remain=[]
                for start,stop in spans:
                    x,y=max(start,left),min(stop,right)
                    if y<=x:
                        remain.append((start,stop))
                    else:
                        if x-start>.012:
                            remain.append((start,x-.005))
                        if stop-y>.012:
                            remain.append((y+.005,stop))
                spans=remain
            for start,stop in spans:
                facebox(masonry,face,start,stop,low,high,-.078,.006,
                        "brick" if (i*3+row)%6!=1 else "alt")
    cut=(c-5.359,c+5.359)
    for a,b in ((.005,cut[0]),(cut[1],face.length-.007)):
        mould(moulding,face,a,b,[(.067,z+3.788),(-.153,z+3.788),(-.212,z+3.85),
                                 (-.22,z+3.96),(-.293,z+4.07),(-.281,z+4.23),
                                 (.047,z+4.233)],"stone")
        facebox(moulding,face,a,b,z+4.23,z+4.283,-.256,.127,"stone_light")
        facebox(moulding,face,a,b,z+.038,z+.159,-.117,.016,"stone_dark")
    for s in pair_positions(c,(11.65,19.03)):
        x,y,_=face.p(s,z,-.26)
        lights.tube([face.p(s,z+2.23,.013),face.p(s,z+2.14,-.258),
                     face.p(s,z+2.24,-.29)],.022,"iron",n=8)
        lights.lathe(x,y,[(z+2.10,.047),(z+2.18,.064),(z+2.49,.105),
                (z+2.511,.118),(z+2.548,.097),(z+2.612,.032)],"frame",10)
    for key,mesh,kind in (("arc-stonework",masonry,"brickwork"),("arc-balustrades",rail,"railing"),
                          ("arc-cornice",moulding,"facade_trim"),("period-lanterns",lights,"equipment")):
        builder.emit("west-"+key,key,mesh,kind,(WEST,FU),"photo_estimated","L1",
                     "obstacle",group="258 | 西墙")


def west_vertical(builder,face):
    c=face.length/2
    z2=HEIGHTS[1]
    z6=HEIGHTS[5]
    for i,s in enumerate(pair_positions(c,WEST_PIER_OFFSETS)):
        face_data=MeshBuffer()
        width=1.382 if abs(s-c)<6 else 1.19
        facebox(face_data,face,s-width/2,s+width/2,z2-.028,z6-.222,-.171,.036,"stone")
        for j in range(ceil((z6-z2-.56)/.278)):
            low=z2+.19+j*.278
            high=min(z6-.368,low+.266)
            edges=(s-width/2+.002,s-.171 if j%2 else s+.174,s+width/2-.002)
            for left,right in zip(edges,edges[1:]):
                facebox(face_data,face,left+.005,right-.005,low,high,-.181,-.168,"stone_light")
        for extra_depth,low,high,widen,mat in (
            (-.241,z2-.056,z2+.098,.060,"stone_dark"),
            (-.205,z2+.083,z2+.239,.048,"stone_light"),
            (-.249,z6-.362,z6-.164,.069,"brick"),
            (-.263,z6-.200,z6-.124,.084,"stone_light")
        ):
            facebox(face_data,face,s-width/2-widen,s+width/2+widen,low,high,
                    extra_depth,.048,mat)
        builder.emit(f"west-rusticated-pier-{i+1:02d}",f"White block pier {i+1}",
                     face_data,"pilaster",(WEST,FU),"photo_estimated","",
                     "obstacle",group="258 | 西墙")
    top,cornice,wing_eave=MeshBuffer(),MeshBuffer(),MeshBuffer()
    end_bays,wing_bays=attic_wing_bays(face)
    for a,b in sorted(end_bays+wing_bays):
        balusters(top,face,a,b,z6+.111,-.166,.066,round((b-a)/.258))
    facebox(top,face,.105,face.length-.105,z6-.009,z6+.098,-.435,.181,"stone_light")
    a,b=.105,face.length-.105
    mould(cornice,face,a,b,[(.071,z6-.445),(-.136,z6-.445),(-.182,z6-.383),
                             (-.228,z6-.357),(-.293,z6-.275),(-.272,z6-.13),
                             (-.322,z6-.083),(-.342,z6+.001),(.076,z6+.006)],"stone_light")
    for k in range(int(face.length/.28)):
        x=.13+k*.28
        facebox(cornice,face,x-.044,x+.044,z6-.411,z6-.329,-.233,-.134,"stone_light")
    for a,b in ((.105,c-4.94),(c+4.94,face.length-.105)):
        mould(wing_eave,face,a,b,[(.134,ROOF-.161),(-.440,ROOF-.161),(-.469,ROOF-.113),
                              (-.482,ROOF-.028),(-.531,ROOF+.020),(-.549,ROOF+.127),
                              (-.494,ROOF+.217),(.164,ROOF+.217)],"stone")
    evidence=(WEST_ATTIC,WEST,FU)
    builder.emit("west-attic-balustrade","Top-floor bottle rails between the paired pilasters",top,
                 "balcony",evidence,"photo_estimated","L6","obstacle",group="258 | 西墙")
    builder.emit("west-long-cornice","Continuous lower stone belt with dentils",cornice,
                 "facade_trim",evidence,"photo_estimated","L6","obstacle",group="258 | 西墙")
    builder.emit("west-attic-wing-eave","Continuous wing soffit terminating at the pediment bearings",
                 wing_eave,"facade_trim",evidence,"photo_estimated","L6","obstacle",group="258 | 西墙")
    return attic_supports(builder,face)


def attic_supports(builder,face):
    z=HEIGHTS[-1]
    center=face.length*.5
    sources=(WEST_ATTIC,WEST,FU)
    records=[]
    for i,(s,gable_end) in enumerate(attic_pier_stations(face),1):
        axis_id=f"west-attic-axis-{i:02d}"
        projection=-.358 if gable_end else -.239
        spacing=.829 if gable_end else .724
        half=.775 if gable_end else .655
        front=projection-.167
        back_front=projection+.036
        foot,backing=MeshBuffer(),MeshBuffer()
        facebox(foot,face,s-half,s+half,z-.014,z+.093,front-.058,.147,"stone")
        facebox(foot,face,s-half+.024,s+half-.024,z+.082,z+.149,front-.030,.134,"stone_light")
        facebox(backing,face,s-half+.008,s+half-.008,z+.017,ROOF-.150,back_front,.037,"brick")
        if gable_end:
            # Behind the flat head course the backing rises into the sloping pediment.
            a,b=s-half+.008,s+half-.008
            width=WEST_ATTIC_GABLE_WIDTH
            underside=lambda t:ROOF-.130+1.16*(1.-abs(t-center)/(width*.5))-.129
            wall_profile(backing,face,[(a,ROOF-.162),(b,ROOF-.162),(b,underside(b)),(a,underside(a))],
                         -.401,.238,"brick")
        builder.emit(axis_id+"-seat",f"Paired stone landing {i:02d} over the window pier",
                     foot,"facade_trim",sources,"photo_estimated","L6","obstacle",
                     group="258 | 西立面顶层柱廊")
        builder.emit(axis_id+"-backing",f"Brick backing of the paired columns {i:02d}",
                     backing,"pilaster",sources,"photo_estimated","L6","obstacle",
                     group="258 | 西立面顶层柱廊")
        head_id="west-attic-wing-eave"
        if gable_end:
            head_id=axis_id+"-beam"
            beam=MeshBuffer()
            mould(beam,face,s-half-.108,s+half+.108,
                  [(.202,ROOF-.176),(-.557,ROOF-.176),(-.596,ROOF-.132),
                   (-.637,ROOF-.084),(-.674,ROOF+.004),(-.642,ROOF+.071),(.223,ROOF+.071)],"stone_light")
            builder.emit(head_id,f"Short molded pediment bearing {i:02d}",beam,"facade_trim",
                         sources,"photo_estimated","L6","obstacle",group="258 | 西立面顶层柱廊")
        column_rows=[]
        for tag,sign in (("a",-1),("b",1)):
            at=s+sign*spacing*.5
            x,y,_=face.p(at,z,projection)
            foot,shaft,capital=MeshBuffer(),MeshBuffer(),MeshBuffer()
            r=.155 if gable_end else .147
            foot.lathe(x,y,[(z+.135,r+.043),(z+.169,r+.043),(z+.184,r+.029),
                          (z+.214,r+.015),(z+.237,r+.019),(z+.259,r)],"stone_light",40)
            shaft.lathe(x,y,[(z+.245,r),(z+.357,r-.008),(z+.791,r-.014),(z+1.51,r-.018),
                            (ROOF-.441,r-.024),(ROOF-.307,r-.021)],"stone_light",48)
            capital.lathe(x,y,[(ROOF-.321,r-.021),(ROOF-.296,r-.016),(ROOF-.277,r+.006),
                              (ROOF-.240,r+.013),(ROOF-.221,r+.008),(ROOF-.207,r+.024),
                              (ROOF-.176,r+.035),(ROOF-.143,r+.035)],"stone_light",40)
            column=axis_id+"-"+tag
            for name,buf,role in (("foot",foot,"facade_trim"),("shaft",shaft,"column"),
                                  ("capital",capital,"capital")):
                builder.emit(column+"-"+name,f"Top-column {i:02d} {tag} {name}",
                             buf,role,sources,"photo_estimated","L6","obstacle",
                             group="258 | 西立面顶层柱廊")
            column_rows.append({"axis_along_west_m":at,"base":column+"-foot",
                                "shaft":column+"-shaft","capital":column+"-capital"})
        records.append({"wall_pier":f"west-rusticated-pier-{i:02d}","tier_seat":axis_id+"-seat",
                        "wall_backing":axis_id+"-backing","soffit":head_id,
                        "axis_along_west_m":s,"horizontal_pair_spacing_m":spacing,
                        "depth_inside_west_face_m":projection,"central_gable_end":gable_end,
                        "columns":column_rows,"evidence_state":"photo_estimated"})
    return records



def continuous_west_curtain(builder,face):
    center=face.length/2.
    z0,z1=HEIGHTS[1]+.014,HEIGHTS[5]-.014
    a,b=center-3.042,center+3.042
    m,glass=MeshBuffer(),MeshBuffer()
    ss=[a+i*(b-a)/6. for i in range(7)]
    zz=[z0+i*(z1-z0)/15. for i in range(16)]
    for x in ss:
        facebox(m,face,x-.023,x+.023,z0,z1,-.043,.118,"frame")
    for h in zz:
        facebox(m,face,a-.008,b+.009,h-.020,h+.020,-.036,.120,"frame")
    for j,(lo,hi) in enumerate(zip(zz,zz[1:])):
        for i,(left,right) in enumerate(zip(ss,ss[1:])):
            opened=(j,i) in {(5,1),(8,4),(12,1)}
            mat="glass" if (j*2+i)%7 else "glass_mid"
            if opened:
                panel=MeshBuffer()
                coords=[face.p(s,z,d) for s,z,d in (
                    (left+.031,lo+.035,-.290),(right-.027,lo+.035,-.290),
                    (right-.027,hi-.025,.006),(left+.031,hi-.025,.006))]
                offset=[(x+face.n[0]*.029,y+face.n[1]*.029,z) for x,y,z in coords]
                panel.add(coords+offset,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),
                                        (2,6,7,3),(3,7,4,0)],"frame")
                glass.merge(panel,lambda x,y,z:(x,y,z))
            else:
                facebox(glass,face,left+.021,right-.021,lo+.020,hi-.019,-.016,.019,mat)
    builder.emit("west-continuous-curtain-frame","Continuous mullion and transom grid",
                 m,"window_frame",(WEST,FU),"photo_estimated","", "obstacle",group="258 | 西墙")
    builder.emit("west-continuous-curtain-glass","Single full-height entrance curtain glazing",
                 glass,"window",(WEST,FU),"photo_estimated","", "obstacle",group="258 | 西墙")


def facades(builder):
    openings=[]
    west=Face(PLAN[-1],PLAN[0])
    ground_west_detail(builder,west,windows(west,0,"west"))
    attic=west_vertical(builder,west)
    continuous_west_curtain(builder,west)
    for index,z in enumerate(HEIGHTS):
        level=f"L{index+1}"
        high=HEIGHTS[index+1] if index+1<len(HEIGHTS) else ROOF+.11
        for i,direction in enumerate(("south","east","north","west")):
            face=Face(PLAN[i],PLAN[(i+1)%len(PLAN)])
            src=(WEST,FU,FROZEN) if direction=="west" else (ORTHO,DOC,FROZEN)
            if direction=="west" and index==5:
                src=(*src,WEST_ATTIC)
            fact="photo_estimated" if direction=="west" else "inferred"
            ports=windows(face,index,direction)
            name=f"{level}-{direction}"
            shell=cut_wall(face,z,high,WALL,ports)
            builder.emit(name+"-wall",name+" wall with geometric reveals",shell,"wall",
                         src,fact,level,"obstacle",group="258 | 外墙")
            panes,frame,sills,finish=(MeshBuffer() for _ in range(4))
            for op in ports:
                if op.kind!="curtain":
                    sash(frame,panes,sills,face,op)
                openings.append({"id":name+f"-{op.kind}-{op.center:.3f}",
                     "wall":name+"-wall","width_m":op.b-op.a,
                     "points":[builder.xyz(face.p(op.center,(op.base+op.spring)*.5,d))
                               for d in (-.14,WALL+.12)]})
            if direction=="west" and index>0:
                # Fine brick courses are kept in the wall plane beneath bold string-courses.
                band_brick(finish,face,.03,face.length-.066,z,high,-.0029,.0020,
                           br=.326,height=.094,exclude=ports)
            elif direction!="west":
                facebox(finish,face,.006,face.length-.006,high-.151,high-.091,-.024,.029,"stone")
                if index==0:
                    facebox(finish,face,.013,face.length-.021,z+.015,z+.16,-.047,.038,"stone_dark")
            for key,item,role in (("glass",panes,"window"),("sashes",frame,"window_frame"),
                         ("sills",sills,"window_sill"),("finish",finish,"facade_trim")):
                if item.faces:
                    builder.emit(name+"-"+key,name+" "+key,item,role,src,fact,level,
                                 "obstacle" if key in {"sashes","glass"} else None,group="258 | 外墙")
    return openings,attic
