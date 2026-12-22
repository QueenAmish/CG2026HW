"""Reconstructed envelope from the mapped East Gate imagery and surveyed outline."""

from white_mesh import Geometry, frame_opening, glazing


def wall(project,level,key,span,faces,z,top,openings,axis,orient,source):
    near,far=faces
    start,end=span
    face = near if orient<0 else far
    mesh,frames,glass,lining,precast,housing,covers = (Geometry() for _ in range(7))
    project.b.wall_bands(mesh,start,end,near,far,z,top,[a for a,_ in openings],axis)

    def shape(geom,a,b,t0,t1,z0,z1):
        low,high=sorted((face+t0*orient,face+t1*orient))
        geom.between(a,b,low,high,z0,z1,axis)

    for op,use in openings:
        a,b,s,h=op
        if use == "entry":
            recess=face-.075*orient
            frame_opening(frames,op,recess,.130,axis,open_floor=True,width=.071)
            if key=="west":
                for at in (a+.105,b-.105):
                    shape(frames,at-.032,at+.032,-.747,-.024,s+.019,h-.071)
                    shape(frames,at-.036,at+.036,-.22,-.037,h-.128,h-.085)
            continue
        if use == "opening":
            shape(precast,a-.031,b+.030,-.136,.111,s-.050,s+.007)
            shape(precast,a+.008,b-.009,-.056,.054,h-.065,h+.025)
            extend=.121
            shape(precast,a-.031,b+.030,-.098,extend,s-.213,s-.149)
            continue
        target=face-.142*orient
        pane_count=2 if b-a<1.68 else 3
        glazing(frames,glass,op,target,.098,axis,panes=pane_count,transom=use in {"bedroom","end-side"})
        shape(lining,a-.038,a+.025,-.221,-.024,s-.011,h+.012)
        shape(lining,b-.025,b+.038,-.221,-.024,s-.011,h+.012)
        shape(lining,a+.014,b-.014,-.219,-.022,h-.015,h+.037)
        shape(precast,a-.082,b+.076,-.091,.123,s-.075,s+.014)
        shape(precast,a-.033,b+.028,.065,.118,s-.095,s-.076)
        if use == "bedroom":
            shape(precast,a-.075,b+.075,-.016,.107,h+.041,h+.126)
            last=b-.115
            left=last-.620
            low=s-.562
            shape(housing,left,last,.159,.455,low,low+.411)
            for k in range(10):
                y=low+.05+k*.031
                shape(covers,left+.056,last-.07,.456,.474,y,y+.010)
            for t in (left+.091,last-.10):
                shape(housing,t-.025,t+.025,.013,.44,low-.051,low+.012)
                shape(precast,t-.038,t+.038,-.017,.096,low-.237,low-.036)
            shape(covers,last-.159,last-.119,.045,.151,low-.309,low+.039)
    if end-start>3.2 and orient>0 and axis=="x":
        left, right = start+.018, end-.018
        trims = [(left, right)]
        if project.b.tag=="D205" and key=="north-belt":
            doors = sorted((op[0], op[1]) for op,use in openings if use=="entry")
            trims = []
            for a,b in doors:
                edge = max(left, a-.014)
                if edge-left > .001:
                    trims.append((left, edge))
                left = min(right, b+.014)
            if right-left > .001:
                trims.append((left, right))
        for a,b in trims:
            shape(precast,a,b,-.027,.050,z+.166,z+.235)
    for geo, name,role,material,walk in [
        (mesh,"masonry","wall","plaster","obstacle"),(frames,"frame-and-sash","window","window","obstacle"),
        (glass,"window-infill","window","pane","obstacle"),(lining,"reveal","trim","interior","obstacle"),
        (precast,"sill-and-fascia","trim","pilaster",None),(housing,"mini-split-stands","equipment","structure",None),
        (covers,"mini-split-intakes","equipment","metal",None),
    ]:
        if geo.faces:
            owner,coords=project.b.add(f"{level}-{key}-{name}",geo,role,material,walk=walk,
                state="photo_estimated" if source else "inferred",src=source or [project.b.tag+"-DESIGN"])
            if name=="masonry" and level in {"L1","L6"} and key in {"east","north-belt"}:
                project.b.add_checks(owner,coords,[0])


def shell(project,level,n,z,top):
    b=project.b
    l,s=project.l,project.s
    source=[b.tag+"-AERIAL-2024",b.tag+"-DESIGN"]
    lift=project.lift.shell_portal(z)
    # Bedroom-window rhythm is constrained by the nine suite references, with service windows at the ends.
    apertures=[]
    for i,(left,right) in project.bays.bays.items():
        mid=(left+right)*.5
        span=(2.26 if i in {1,9} else 2.08) if i in project.bays.four else 1.49
        apertures.append(((mid-span*.5,mid+span*.5,z+(.83 if i in project.bays.four else .99),z+2.30),"bedroom"))
    apertures.extend([((.52,2.74,z+1.13,z+2.32),"end-side"),
                      ((project.bays.service_start+.216,l-.27,z+1.32,z+2.36),"service")])
    wall(project,level,"south",(0,l),(0,.232),z,top,apertures,"x",-1,None)

    start=4.16 if b.tag=="D204" else project.opt["west_end_wing_m"]
    end=l-(4.24 if b.tag=="D204" else project.opt["east_end_wing_m"])
    l0,r0=lift[:2]
    middle=[]
    lengths=((start+.28,start+5.2),(start+5.46,start+10.30),(start+10.59,l0-.26),
             (r0+.30,end-5.48),(end-5.26,end-.22))
    for i,(a,d) in enumerate(lengths):
        if d-a>.92:
            open_air=n>0 and (b.tag=="D205" or i in {1,2,3,4})
            if open_air:
                middle.append(((a,d,z+1.027,z+2.335),"opening"))
            else:
                for j in range(max(1,round((d-a)/2.7))):
                    count=max(1,round((d-a)/2.7))
                    x=a+(j+.5)*(d-a)/count
                    width=min(1.72,(d-a)/count-.23)
                    middle.append(((x-width/2,x+width/2,z+1.166,z+2.249),"landing"))
    middle.append((lift,"entry"))
    # Both studies retain the short end returns as coherent masonry wings.
    if len(project.shoulders)==3:
        corridor_sources=source if b.tag=="D204" else [*source,"D205-GALLERY"]
        wall(project,level,"north-belt",(start,end),(s-.232,s),z,top,middle,"x",1,corridor_sources)
        n_side=project.shoulders[0][2]
        wing_spans=((0,start),(end,l))
        for j,(a,d) in enumerate(wing_spans,1):
            nw=(a+(1.04 if j==1 else .49),d-(.55 if j==1 else 1.02),z+1.05,z+2.37)
            wall(project,level,f"north-end-wing-{j}",(a,d),(n_side-.232,n_side),z,top,
                 [(nw,"end-side")],"x",1,source if j==2 or b.tag=="D205" else None)
            x=d if j==1 else a
            b0,b1=(x-.23,x) if j==1 else (x,x+.23)
            t=.38 if j==1 else .53
            wall(project,level,f"wing-return-{j}",(s-.232,n_side-.232),(b0,b1),z,top,
                 [((s+t,s+t+.655,z+.99,z+2.34),"slit")],"y",1 if j==1 else -1,source)
        end_side=n_side
    else:
        for a,d in ((0,start),(end,l)):
            middle.append(((a+.62,d-.65,z+1.22,z+2.29),"end-side"))
        wall(project,level,"north-belt",(0,l),(s-.232,s),z,top,middle,"x",1,source)
        end_side=s

    gate=project.gate.lateral
    west=[((1.485,2.345,z+1.16,z+2.34),"slit")]
    west.append(((gate-1.045,gate+1.045,z,z+2.42),"entry") if n==0 else
                ((gate-.784,gate+.784,z+1.046,z+2.294),"end-side"))
    wall(project,level,"west",(.232,end_side-.232),(0,.232),z,top,west,"y",-1,None)
    east=[((1.72,2.471,z+.96,z+2.331),"slit")]
    if b.tag=="D204":
        east.extend([((4.95,5.94,z+1.09,z+2.30),"end-side"),((6.94,7.51,z+1.064,z+2.237),"slit")])
    else:
        east=[((4.82,5.44,z+1.07,z+2.38),"slit")]
    wall(project,level,"east",(.232,end_side-.232),(l-.232,l),z,top,east,"y",1,source)

    leaders,mounts=Geometry(),Geometry()
    for x in (.343, l-.392):
        for y in (-.101,s-.22):
            start=(x,y,z-.14 if n==0 else z-.035)
            end=(x,y,top+.209)
            leaders.tube(start,end,.043 if y<0 else .038,14)
            for h in (.486,1.61):
                mounts.chamfer_box(x-.059,x+.059,y-.057,y+.067,z+h,z+h+.072,.011)
    b.create(level+"-water-leader-pipes",leaders,"equipment","metal",src=[b.tag+"-AERIAL-2024",b.tag+"-DESIGN"],state="inferred")
    b.create(level+"-water-leader-supports",mounts,"trim","metal",src=[b.tag+"-DESIGN"])
