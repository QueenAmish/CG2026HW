from math import atan2, cos, hypot, pi, sin

from geometry_415 import Mesh

HERITAGE = ("S415-HZ",)
NORTH = ("S415-HZ","S415-NORTH","S415-DARWIN")
SOUTH = ("S415-HZ","S415-MAP","S415-AIR-S")
CAP = ("S415-HZ","S415-AIR-N","S415-AIR-S","S415-ORTHO")
ENTRY = {
    "N": (47.33, 5.75, 3.20), "S": (47.20,5.38,3.02),
    "E": (-.25,3.45,2.89), "W":(-6.36,2.70,2.87),
}

def facet(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=hypot(dx,dy)
    x,y=dx/length,dy/length
    def xyz(s,z,d):
        return a[0]+s*x-d*y,a[1]+s*y+d*x,z
    if abs(x)>.8:
        face="N" if x>0 else "S"
        def distance(t):
            return (t-a[0])/x
    else:
        face="W" if y>0 else "E"
        def distance(t):
            return (t-a[1])/y
    return face, length, xyz, distance


def spans_with_openings(mesh, span, z0,z1,cutouts,to_xyz,thickness=.46):
    cursor=0.0
    for lo,hi,bottom,top,kind,key in sorted(cutouts):
        mesh.block_in_plane(cursor,lo,-thickness,0.0,z0,z1,to_xyz)
        mesh.block_in_plane(lo,hi,-thickness,0.0,z0,bottom,to_xyz)
        mesh.block_in_plane(lo,hi,-thickness,0.0,top,z1,to_xyz)
        cursor=hi
    mesh.block_in_plane(cursor,span,-thickness,0.0,z0,z1,to_xyz)


def window_frame(ar,glass, trim, lo,hi,bottom,top,xyz,side,wide):
    border=.083 if wide else .066
    hot=-.21
    margin=.024
    for x0,x1 in [(lo+margin,lo+border),(hi-border,hi-margin)]:
        ar.block_in_plane(x0,x1,hot-.076,hot+.038,bottom+.031,top-.023,xyz)
    for z in (bottom+.045,top-.063,top-.53):
        ar.block_in_plane(lo+margin,hi-margin,hot-.074,hot+.044,z-.026,z+.035,xyz)
    for j in range(1, 10 if wide else 7):
        n=10 if wide else 7
        x=lo+(hi-lo)*j/n
        w=.029 if j%2 else .043
        if wide and j in (2,8):
            w=.081
        ar.block_in_plane(x-w/2,x+w/2,hot-.068,hot+.079,bottom+.047,top-.04,xyz)
        if j%2==0:
            ar.block_in_plane(x-.22,x+.21,hot+.064,hot+.085,bottom+1.11,bottom+1.135,xyz)
    glass.block_in_plane(lo+border,hi-border,hot-.066,hot-.048,bottom+.069,top-.054,xyz)
    trim.block_in_plane(lo-.116,hi+.116,-.20,.18,bottom-.095,bottom-.015,xyz)
    trim.block_in_plane(lo-.094,hi+.095,-.19,.10,top+.018,top+.114,xyz)
    trim.block_in_plane(lo-.075,lo,-.044,.034,bottom+.02,top+.11,xyz)
    trim.block_in_plane(hi,hi+.075,-.044,.034,bottom+.02,top+.11,xyz)
    if side=="S":
        trim.block_in_plane(lo+.01,hi-.01,.144,.184,bottom-.10,bottom-.07,xyz)


def entry_frame(frame,panes,leaf,lo,hi,z0,z1,to_xyz):
    depth=-.20
    width=hi-lo
    free=min(width-.44,max(1.56,.65*width))
    sides=(lo+hi-free)*.5,(lo+hi+free)*.5
    pane_head=z1-.52
    for s in [lo+.06,*sides,hi-.06]:
        frame.block_in_plane(s-.043,s+.043,depth-.082,depth+.071,z0+.012,z1-.025,to_xyz)
    for z in [pane_head,z1-.045]:
        frame.block_in_plane(lo+.06,hi-.06,depth-.08,depth+.070,z-.036,z+.036,to_xyz)
    for s0,s1 in [(lo+.11,sides[0]-.049),(sides[1]+.047,hi-.11)]:
        panes.block_in_plane(s0,s1,depth-.028,depth-.012,z0+.044,pane_head-.035,to_xyz)
    panes.block_in_plane(lo+.11,hi-.11,depth-.028,depth-.012,pane_head+.046,z1-.083,to_xyz)
    for a,b in [(sides[0],1),(sides[1],-1)]:
        handle=a+b*.13
        frame.block_in_plane(min(a,a+b*.13),max(a,a+b*.13),depth-.065,depth+.036,z0-.005,z0+.019,to_xyz)
        leaf.block_in_plane(a-.036,a+.036,depth-1.23,depth-.05,z0+.047,pane_head-.075,to_xyz)
        leaf.between(to_xyz(handle,z0+1.07,depth-.92),
                     to_xyz(handle,z0+1.07,depth-1.19),.024,8)
    return free


def east_end(b,z):
    piazza=Mesh()
    piazza.box(94.61,97.61,-7.84,7.23,z+3.40,z+3.64)
    piazza.box(94.55,97.73,-7.98,7.37,z+3.61,z+3.77)
    piazza.box(96.82,97.36,-7.64,-2.02,z,z+3.43)
    piazza.box(96.82,97.36,1.53,7.10,z,z+3.43)
    for y in (-2.07,1.57):
        piazza.box(96.70,97.42,y-.13,y+.13,z,z+3.48)
    piazza.box(94.64,96.86,-7.63,-7.32,z+.02,z+3.45)
    piazza.box(94.64,96.86,6.76,7.09,z+.02,z+3.45)
    b.solid("E.PORTICO.PANELS",piazza,"Stone","Envelope","portico",HERITAGE,state="photo_estimated",
            walk="obstacle",tag="east")
    b.box("E.PORTICO.FLOOR",(94.45,97.50,-7.68,7.15,z-.23,z),"Plinth","Site","plaza",HERITAGE,
          state="photo_estimated",walk="support")


def west_end(b,z):
    core,lights=Mesh(),Mesh()
    for x0,x1 in [(-2.94,-2.66),(-.56,.02)]:
        for y0,y1 in [(-8.73,-7.59),(-5.09,-1.51)]:
            core.box(x0,x1,y0,y1,z-.70,z+4.28)
    core.box(-2.96,.10,-8.90,-8.65,z-.70,z+4.35)
    core.box(-2.98,-2.13,-1.65,-1.38,z-.62,z+4.35)
    core.box(-.89,.11,-1.65,-1.38,z-.62,z+4.35)
    core.box(-2.13,-.89,-1.65,-1.38,z+2.36,z+4.35)
    for yy in (-7.61,-5.04):
        core.box(-2.97,-2.62,yy-.11,yy+.11,z,z+4.34)
    core.box(-2.98,-2.63,-7.59,-5.09,z+2.92,z+4.32)
    core.box(-3.07,.11,-9.04,-1.23,z+4.27,z+4.47)
    core.box(-3.18,.15,-9.16,-1.13,z+4.45,z+4.53)
    for y in [-8.52,-7.94,-4.72,-4.12,-3.52,-2.92,-2.32,-1.87]:
        lights.box(-3.008,-2.928,y-.051,y+.051,z+3.27,z+3.94)
    b.solid("W.STAIRHOUSE.ANNEX",core,"Stone","Envelope","wall",HERITAGE,
            walk="obstacle",tag="west")
    b.solid("W.STAIRHOUSE.VENTS",lights,"Sash","Envelope","window",HERITAGE,tag="west")
    b.box("W.ANNEX.DECK",(-2.99,.24,-8.91,-1.42,z-.25,z),"Plinth","Site","plaza",HERITAGE,walk="support")


def porticoes(b,z):
    north,south = Mesh(),Mesh()
    for x in (43.67,50.99):
        north.frustum(x,10.66,z,z+.14,.38,.35,.38,.35)
        north.frustum(x,10.66,z+.14,z+.29,.38,.35,.295,.292)
        north.frustum(x,10.66,z+.29,z+3.19,.292,.285,.258,.254)
        north.frustum(x,10.66,z+3.19,z+3.36,.258,.254,.34,.36)
        north.frustum(x,10.66,z+3.36,z+3.51,.34,.36,.41,.42)
        north.box(x-.45,x+.45,10.27,11.05,z+3.52,z+3.67)
    north.box(42.90,51.76,10.38,10.98,z+3.52,z+3.92)
    north.box(42.67,52.02,8.25,11.57,z+3.90,z+4.02)
    for x in (43.79,50.69):
        south.frustum(x,-11.05,z,z+.19,.36,.33,.23,.23)
        south.frustum(x,-11.05,z+.19,z+3.14,.23,.23,.21,.21)
        south.frustum(x,-11.05,z+3.14,z+3.32,.21,.21,.32,.32)
    south.box(42.08,52.3,-11.91,-8.25,z+3.30,z+3.55)
    south.box(41.98,52.42,-12.10,-8.25,z+3.54,z+3.69)
    south.box(42.06,52.35,-12.03,-11.91,z+3.34,z+3.54)
    b.solid("N.ENTRANCE.STONE_PORTICO",north,"Stone","Envelope","portico",NORTH,
            state="photo_estimated",walk="obstacle",tag="north")
    b.solid("S.ENTRANCE.SHALLOW_PORTICO",south,"Stone","Envelope","portico",SOUTH,
            state="photo_estimated",walk="obstacle",tag="south")
    for side,rect,source in [
            ("N",(42.93,51.72,8.29,11.42,z-.28,z),NORTH),
            ("S",(42.09,52.40,-11.92,-8.18,z-.28,z),SOUTH)]:
        b.box(f"{side}.ENTRY.FLOOR",rect,"Stone","Site","plaza",source,
              state="photo_estimated",walk="support")
    # Paired narrow returns, crown and hollow tile nose carry the little eave across the entrance.
    def profile(t, x, height_offset=0):
        flare = .17*((x-47.34)/4.5)**8
        return x,11.72-3.37*t,z+4.02+.78*t+.11*t*t+flare+height_offset
    tile=Mesh()
    frame=Mesh()
    sections=[(i/6) for i in range(7)]
    for k in range(34):
        x=42.78+k*.268
        for t0,t1 in zip(sections,sections[1:]):
            tile.between(profile(t0,x,.064),profile(t1,x,.061),.064,9)
        origin=profile(0,x)
        tile.between((origin[0],origin[1]+.07,origin[2]),(origin[0],origin[1]-.045,origin[2]),.080,10)
    roof_skin(frame,[[profile(t,x) for x in (42.65,52.04)] for t in sections], .14)
    frame.between(profile(1,42.57,.07),profile(1,52.06,.07),.11,10)
    for x in (42.61,52.06):
        for t0,t1 in zip(sections,sections[1:]):
            frame.between(profile(t0,x,.055),profile(t1,x,.055),.107,9)
    b.solid("N.ENTRANCE.TILED_COVER",frame,"Roof","Roof","roof",NORTH,
            state="photo_estimated",tag="portico")
    b.solid("N.ENTRANCE.TILE_NOSES",tile,"RoofTile","Roof","tile",NORTH,
            state="photo_estimated",tag="portico")
    title=Mesh()
    title.box(45.30,49.39,10.979,11.027,z+3.61,z+3.77)
    b.solid("N.ENTRANCE.ENTABLATURE_INSET",title,"Soffit","Envelope","trim",NORTH,
            state="photo_estimated",tag="north")
    east_end(b,z)
    west_end(b,z)


def roof_skin(obj,rows,depth):
    m,n=len(rows),len(rows[0])
    layer=[p for row in rows for p in row]
    verts=layer+[(x,y,z-depth) for x,y,z in layer]
    offset=m*n
    boundary=list(range(n))+[i*n+n-1 for i in range(1,m)]+ \
             [(m-1)*n+j for j in range(n-2,-1,-1)]+[i*n for i in range(m-2,0,-1)]
    det=sum(layer[a][0]*layer[c][1]-layer[c][0]*layer[a][1]
            for a,c in zip(boundary,boundary[1:]+boundary[:1]))
    faces=[]
    for i in range(m-1):
        for j in range(n-1):
            a,b=i*n+j,(i+1)*n+j
            q=(a,a+1,b+1,b) if det>0 else (a,b,b+1,a+1)
            faces.extend([q,tuple(x+offset for x in q[::-1])])
    if det<0:
        boundary=boundary[::-1]
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):
        faces.append((a+offset,b+offset,b,a))
    obj.geometry(verts,faces)


def caps(b):
    plan=b.plan["roof"]
    for name,rect in [
        ("WEST",(-.24,16.16,-10.26,10.69)),("EAST",(79.00,94.91,-10.66,10.25))
    ]:
        d=plan["west_end_flat" if name=="WEST" else "east_end_flat"]["eaves_z_m"]
        x0,x1,y0,y1=rect
        slab=Mesh()
        slab.box(x0,x1,y0,y1,d-.23,d)
        b.solid(f"R.{name}.FLAT_DECK",slab,"RoofEnd","Roof","roof",CAP,
                state="photo_estimated",tag="main_roof")
        rims=Mesh()
        for m,n in [(x0+.12,x0+.28),(x1-.28,x1-.12)]:
            rims.box(m,n,y0+.07,y1-.07,d-.02,d+.26)
            rims.box(m-.06,n+.06,y0+.04,y1-.04,d+.22,d+.30)
        for m,n in [(y0+.10,y0+.27),(y1-.27,y1-.10)]:
            rims.box(x0+.28,x1-.28,m,n,d-.02,d+.26)
            rims.box(x0+.23,x1-.23,m-.055,n+.055,d+.22,d+.30)
        b.solid(f"R.{name}.PARAPET",rims,"Stone","Roof","trim",CAP,
                state="photo_estimated",tag="main_roof")
    center=plan["center_pitched"]
    lo,hi=center["x"]
    a,b0=center["ridge_x"]
    z0,crest=center["eaves_z_m"],center["ridge_z_m"]
    detail = Mesh()
    for face,sign in (("N",1),("S",-1)):
        panels=Mesh()
        rolls=Mesh()
        def slope(t,fx,delta=0):
            west=lo+(a-lo)*min(1,t*1.16)
            east=hi+(b0-hi)*min(1,t*1.16)
            return (west+(east-west)*fx,
                    .04+sign*9.27*(1-t),
                    z0+(crest-z0)*(.78*t+.22*t*t)+delta)
        profile=[0,.075,.18,.31,.49,.68,.85,1.0]
        roof_skin(panels,[[slope(t,fx) for fx in (0,1)] for t in profile],.215)
        for x in range(218):
            offset=(x+.5)/218
            for t0,t1 in zip(profile,profile[1:]):
                rolls.between(slope(t0,offset,.019),slope(t1,offset,.018),.060,7)
            d=slope(0,offset,-.015)
            rolls.between((d[0],d[1],d[2]),(d[0],d[1]+.10*sign,d[2]),.072,9)
        for f in (0,1):
            for t0,t1 in zip(profile,profile[1:]):
                detail.between(slope(t0,f,.035),slope(t1,f,.060),.091,10)
        b.solid(f"R.MAIN.{face}.SLOPE",panels,"Roof","Roof","roof",CAP,state="photo_estimated",tag="main_roof")
        b.solid(f"R.MAIN.{face}.COVER_TILES",rolls,"RoofTile","Roof","tile",CAP,state="photo_estimated",tag="main_roof")
        fascia=Mesh()
        y0=(8.14,9.30) if sign>0 else (-9.26,-8.16)
        fascia.box(lo,hi,*y0,z0-.43,z0-.18)
        fascia.box(lo-.05,hi+.05,*y0,z0-.27,z0-.13)
        b.solid(f"R.MAIN.{face}.SOFFIT",fascia,"Stone","Roof","fascia",CAP,state="photo_estimated",tag="main_roof")
    detail.between((a-.18,.04,crest+.02),(b0+.18,.04,crest+.02),.145,14)
    for x,sign in [(a,-1),(b0,1)]:
        detail.between((x,.04,crest+.03),(x+.51*sign,.04,crest+.14),.12,12)
    b.solid("R.MAIN.RIDGE_AND_HIP_COVERS",detail,"RoofTile","Roof","ridge",CAP,
            state="photo_estimated",tag="main_roof")
    b.checkpoint("R.MAIN.N.SLOPE",(lo,.04+9.27,z0))
    # Each end is closed against the lower adjacent flat terrace. The end skirt follows the cut-back of the two pitches.
    for side,little,end,direction in [("WEST",lo,a,-1),("EAST",hi,b0,1)]:
        join=Mesh()
        edge=[]
        for j in range(23):
            y=.04-9.27+18.54*j/22
            t=1.0-abs(y-.04)/9.27
            edge.append((little+(end-little)*min(1,t*1.16),y,
                         z0+(crest-z0)*(.78*t+.22*t*t)-.035))
        roof_skin(join,[[p,(p[0]-.16*direction,p[1],p[2]-.021)] for p in edge],.14)
        for p,q in zip(edge,edge[1:]):
            x,y,t=p
            x1,y1,t1=q
            join.geometry([(x,y,t),(x1,y1,t1),(x1,y1,31.53),(x,y,31.53),
                           (x-.19*direction,y,t),(x1-.19*direction,y1,t1),
                           (x1-.19*direction,y1,31.53),(x-.19*direction,y,31.53)],
                         [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(0,3,7,4),(3,2,6,7)])
        for p,q in zip(edge,edge[1:]):
            x,y,t=p
            x1,y1,t1=q
            join.between((x,y,t+.027),(x1,y1,t1+.027),.076,8)
        b.solid(f"R.MAIN.{side}.GABLE",join,"Pier","Roof","wall",CAP,
                state="photo_estimated",tag="main_roof")


def facade(b,levels):
    plan=b.plan["candidate_wall_uv_m"]
    data={k:b.plan["bays_uv_m"][v] for k,v in [("N","north"),("S","south"),("E","east"),("W","west")]}
    source_for={"N":NORTH,"S":SOUTH,"E":HERITAGE,"W":HERITAGE}
    for idx,(a,c) in enumerate(zip(plan,plan[1:]+plan[:1]),1):
        side,length,xyz,distance=facet(a,c)
        sid=f"{side}.{idx:02}"
        source=source_for[side]
        # The perpendicular returns have no full-height facade group. The two short ends do.
        actual_face=length >= (13 if side in ("E","W") else 4.35)
        rated=actual_face and (length>=8 or side in ("E","W"))
        bays=[]
        for position in data[side] if actual_face else ():
            center=distance(position)
            if center<.95 or center>length-.95:
                continue
            width=(3.20 if side in ("N","S") else (3.54 if side=="E" else 3.71))
            if length<6.1:
                width=2.06
            if side in ("N","S") and abs(position-47.3)<.45:
                width=5.22 if side=="N" else 4.68
            width=min(width,2*(center-.41),2*(length-center-.41))
            if width>.65:
                bays.append((center,width,position))
        for level,z in enumerate(levels):
            story=f"L{level+1}"
            door_here=[]
            if rated and level==0:
                raw,clear,h=ENTRY[side]
                center=distance(raw)
                if clear/2+.20 < center < length-clear/2-.20:
                    door_here.append((center-clear/2,center+clear/2,z,z+h,"door",0))
            cuts=door_here[:]
            for order,(pos,width,location) in enumerate(bays,1):
                lo,hi=pos-width/2,pos+width/2
                if any(lo<row[1]+.17 and hi>row[0]-.17 for row in door_here):
                    continue
                sill=.85 if side in ("N","S") else (.91 if level else .95)
                hit=2.53 if side in ("N","S") else 2.38
                if side=="S" and (15.4<location<20.5 or 73<location<79):
                    sill=.63 if level==1 else .76
                    hit=2.56
                cuts.append((lo,hi,z+sill,z+sill+hit,"window",order))
            top=levels[level+1] if level<3 else 31.52
            shell=Mesh()
            spans_with_openings(shell,length,z if level else z-.36,top,cuts,xyz)
            b.solid(f"A.{sid}.{story}.MASONRY",shell,"Wall","Envelope","wall",source,state="photo_estimated",
                    walk="obstacle",tag=story)
            windows,glass,trim,entry,leaves,entry_panes = [Mesh() for _ in range(6)]
            for lo,hi,bottom,head,kind,key in cuts:
                if kind=="door":
                    entry_frame(entry,entry_panes,leaves,lo,hi,bottom,head,xyz)
                    trim.block_in_plane(lo-.13,hi+.13,-.22,.14,head+.001,head+.14,xyz)
                else:
                    window_frame(windows,glass,trim,lo,hi,bottom,head,xyz,side,hi-lo>4.25)
            for name,part,mat,kind,walk in [
                ("SASH",windows,"Sash","window",None),("GLASS",glass,"Glass","window",None),
                ("TRIM",trim,"Stone","trim",None),("DOOR_FRAME",entry,"Sash","door","obstacle"),
                ("DOOR_SIDES",entry_panes,"Glass","door","obstacle"),("OPEN_LEAVES",leaves,"Sash","door","obstacle"),
            ]:
                if part.faces:
                    b.solid(f"A.{sid}.{story}.{name}",part,mat,"Envelope",kind,source,
                            state="photo_estimated",walk=walk,tag=story)
            band=Mesh()
            if level:
                band.block_in_plane(.01,length-.01,-.03,.145,z-.18,z+.032,xyz)
                band.block_in_plane(.015,length-.015,.115,.234,z-.125,z-.043,xyz)
            if length>6 and side in ("N","S"):
                band.block_in_plane(.042,length-.043,.012,.07,top-.15,top-.062,xyz)
            if band.faces:
                b.solid(f"A.{sid}.{story}.BELT",band,"Reveal","Envelope","trim",source,
                        state="photo_estimated",tag=story)
            piers,shades=Mesh(),Mesh()
            if rated:
                mids=[((h[0]+j[0])/2) for h,j in zip(sorted(bays),sorted(bays)[1:])]
                for s in mids:
                    piers.block_in_plane(s-.31,s+.31,-.02,.205,z+.025,top-.13,xyz)
                    piers.block_in_plane(s-.235,s+.235,.198,.271,z+.082,top-.20,xyz)
                    piers.block_in_plane(s-.36,s+.36,-.02,.32,z+.02,z+.17,xyz)
                    piers.block_in_plane(s-.36,s+.36,-.02,.32,top-.31,top-.17,xyz)
                if side == "N" and level:
                    for lo,hi,sill,head,kind,k in cuts:
                        if kind != "window":
                            continue
                        # Visible after the repair, ventilated individual panels across the low strips.
                        for g in range(4):
                            raise_z=z+.19+.115*g
                            shades.block_in_plane(lo-.28,hi+.28,.19,.255,raise_z,raise_z+.052,xyz)
                        for q in range(5):
                            m=lo-.28+(hi-lo+.56)*q/4
                            shades.block_in_plane(m-.029,m+.029,.17,.285,z+.177,z+.64,xyz)
                if side=="S" and level in (1,2,3) and length<6.2:
                    for lo,hi,sill,head,kind,k in cuts:
                        if kind!="window":
                            continue
                        shades.block_in_plane(lo-.14,hi+.14,.02,.12,sill-.56,sill-.50,xyz)
                        for i in range(7):
                            m=lo+(hi-lo)*i/7
                            w=(hi-lo)/7
                            shades.block_in_plane(m,m+w*.11,.085,.155,sill-.50,sill-.135,xyz)
                            shades.block_in_plane(m+.103*w,m+.7*w,.085,.155,sill-.37,sill-.30,xyz)
                            shades.block_in_plane(m+.23*w,m+.82*w,.085,.155,sill-.205,sill-.139,xyz)
                            shades.block_in_plane(m+.67*w,m+.8*w,.085,.155,sill-.34,sill-.19,xyz)
            if piers.faces:
                b.solid(f"A.{sid}.{story}.PILASTERS",piers,"Pier","Envelope","pier",source,
                        state="photo_estimated",tag=story)
            if shades.faces:
                b.solid(f"A.{sid}.{story}.LATTICE",shades,"Louvre","Envelope","screen",source,
                        state="photo_estimated",tag=story)
            if idx in (1,10) and level==0:
                b.checkpoint(f"A.{sid}.{story}.MASONRY",xyz(0,z-.36,-.46))
        base=Mesh()
        floor=levels[0]
        raw,h,_=ENTRY[side]
        door_s=distance(raw)
        gap=(door_s-h/2-.05,door_s+h/2+.05) if rated and h/2+.20<door_s<length-h/2-.20 else None
        extents=[(.013,length-.013)] if gap is None else [(.013,gap[0]),(gap[1],length-.013)]
        for lo,hi in extents:
            n=max(1,round((hi-lo)/1.72))
            for i in range(n):
                x0,x1=lo+(hi-lo)*i/n+.015,lo+(hi-lo)*(i+1)/n-.015
                base.block_in_plane(x0,x1,-.29,.10,14.30,15.28,xyz)
                base.block_in_plane(x0,x1,-.29,.09,15.30,floor+.45,xyz)
            base.block_in_plane(lo,hi,-.07,.144,floor+.385,floor+.50,xyz)
        if base.faces:
            b.solid(f"A.{sid}.WASHED_STONE",base,"Plinth","Envelope","plinth",source,
                    state="photo_estimated",tag="L1")
        if side in ("N","S") and length>45:
            head, brackets=Mesh(),Mesh()
            head.block_in_plane(.02,length-.02,-.02,.234,30.99,31.46,xyz)
            head.block_in_plane(.01,length-.01,-.01,.311,31.46,31.65,xyz)
            head.block_in_plane(.01,length-.01,-.07,.385,31.63,31.80,xyz)
            for left,right in zip(sorted(bays), sorted(bays)[1:]):
                x=(left[0]+right[0])/2
                for lo,hi,d1,z1,z2 in [(x-.38,x+.38,.43,31.03,31.19),
                                         (x-.295,x+.295,.67,31.19,31.37),
                                         (x-.50,x+.50,.91,31.36,31.56),
                                         (x-.35,x+.35,1.08,31.55,31.76)]:
                    brackets.block_in_plane(lo,hi,.08,d1,z1,z2,xyz)
                brackets.polygon_in_plane([(x-.21,31.10),(x+.21,31.10),(x+.35,31.52),(x-.34,31.52)],.30,.48,xyz)
            b.solid(f"A.{sid}.CROWN_BAND",head,"Stone","Envelope","trim",source,state="photo_estimated",tag="L4")
            b.solid(f"A.{sid}.CORBEL_SET",brackets,"Soffit","Envelope","bracket",source,state="photo_estimated",tag="L4")
    # Separate solid corner keys join the floor bands and wall-base mouldings along exposed turns.
    for i,z in enumerate(levels):
        profile=Mesh()
        for j,(x,y) in enumerate(plan):
            prev=plan[j-1]
            nxt=plan[(j+1)%len(plan)]
            sx,sy=x-prev[0],y-prev[1]
            tx,ty=nxt[0]-x,nxt[1]-y
            if sx*ty-sy*tx>=0:
                continue
            ln=hypot(sx,sy)
            rn=hypot(tx,ty)
            vectors=((-sy/ln,sx/ln),(-ty/rn,tx/rn))
            def square(depth):
                a,c=vectors
                return [(x,y),(x+a[0]*depth,y+a[1]*depth),
                        (x+(a[0]+c[0])*depth,y+(a[1]+c[1])*depth),(x+c[0]*depth,y+c[1]*depth)]
            if i:
                profile.prism(square(.148),z-.18,z+.03)
                profile.prism(square(.236),z-.124,z-.048)
            else:
                profile.prism(square(.141),z+.393,z+.489)
        if profile.faces:
            b.solid(f"A.CORNER_L{i+1}.BELT_CLOSURES",profile,"Reveal","Envelope","trim",HERITAGE,
                    state="photo_estimated",tag=f"L{i+1}")
    porticoes(b,levels[0])
    caps(b)

