"""Evidence-based exterior revisions for the 277 clinic façades."""

import json
import math

import build124 as b

NW=("277-NW26","HZ69-PLATE","P277-R196")
PLATE=("HZ69-PLATE","P277-R196")

TERMINAL_N_X=6.53
TERMINAL_N_D=.318
SOUTH_PANEL_X=47.62
SOUTH_PANEL_D=.075
EAST_PANEL_Y=6.42
EAST_PANEL_D=.096
SOUTH_DOOR_X=53.16
SOUTH_DOOR_SILL=19.025
SOUTH_DOOR_TOP=21.885

MATERIAL_FINISH = {
    "brick_aged": ((.523,.517,.497), "old red brick, soft gray-brown joints and varied faces"),
    "brick_repair": ((.635,.621,.590), "more even warm red-orange brick at the southeast repaired corner"),
    "brick_damp": ((.478,.467,.443), "lower brick with local darker deposits at the ground contact"),
    "brick_sill": ((.590,.569,.541), "soldier brick sill and shallow window return"),
    "brick_mortar": ((.677,.663,.632), "slightly recessed lime/cement pointing"),
    "stonewashed": ((.554,.548,.523), "washed aggregate on shaded base and parapet"),
    "stone_light": ((.701,.684,.652), "old pale concrete or dressed stone fascia and threshold"),
    "metal_dark": ((.376,.373,.353), "dark aged steel grille, support angle or sash hardware"),
    "metal_ac": ((.699,.693,.666), "neutral powder-coated outdoor air-conditioner shell"),
    "pvc_aged": ((.721,.703,.664), "cream-white PVC drainage or cable conduit"),
    "copper_aged": ((.484,.456,.421), "weathered brown cast/metal drainage riser"),
    "wood_stained": ((.435,.422,.394), "brown-black stained timber frame"),
    "glass_frosted": ((.493,.511,.516), "slightly opaque pale lower pane"),
    "paint_pale": ((.773,.758,.711), "pale warm-painted service door"),
    "roof_edge_glaze": ((.406,.410,.386), "deep green glazed edge tiles and balcony flower grilles"),
}


def mark(obj, sources, state="photo_estimated"):
    obj["source_ids_json"]=json.dumps(sources)
    obj["evidence_state"]=state
    return obj


def component_material(cid, material, sources):
    obj=b.OBJECTS[cid]
    obj.data.materials[0]=b.MATERIALS[material]
    mark(obj,sources)


def parts_to_remove(prefix):
    ids=[cid for cid in b.OBJECTS if cid.startswith(prefix)]
    for cid in ids:
        obj=b.OBJECTS.pop(cid)
        data=obj.data
        import bpy
        bpy.data.objects.remove(obj,do_unlink=True)
        if data.users==0:
            bpy.data.meshes.remove(data)


def front_frame(frame, projection):
    def shifted(p):
        u,d,z=p
        return frame((u,d-projection,z))
    return shifted


def revised_aperture(name,a,i,cut,level):
    u0,u1,z0,z1,mode=cut
    u=(u0+u1)/2
    if name in {"north-west","north-run"} and a[0]-u<TERMINAL_N_X:
        width=(1.72,1.55)[a[0]-u<3.5]
        sill=b.Z[level]+(.59,.61,.56)[level]
        return b.aperture(u,width,sill,(1.83,1.91,1.77)[level])
    if name=="south-long" and level==0 and abs(u-50.51)<.02:
        return None
    if name=="east" and level==1 and abs(u-8.52)<.02:
        return b.aperture(u,1.43,b.Z[level],2.23,"balcony")
    if name=="west" and level==1 and abs(b.D-u-7.50)<.02:
        return b.aperture(u,1.31,b.Z[level],2.19,"balcony")
    return cut


def window_mode(name,a,cut,level):
    u=(cut[0]+cut[1])/2
    if name in {"north-west","north-run"} and a[0]-u<TERMINAL_N_X:
        return ("aged-north",TERMINAL_N_D,NW)
    if name=="south-long" and u>SOUTH_PANEL_X:
        return ("repair",SOUTH_PANEL_D,PLATE)
    if name=="east" and u<EAST_PANEL_Y:
        return ("repair",EAST_PANEL_D,PLATE)
    if name in {"west","court-return"}:
        return ("shade",0.,PLATE)
    return ("regular",0.,PLATE)


def window_grille(cid,frame,cut,group,arch=False,sources=PLATE):
    u0,u1,z0,z1,_=cut
    a,d0=u0+.046,.025
    width=u1-u0-.092
    members=[(a,a+width,d0-.016,d0+.018,h-.013,h+.013)
             for h in (z0+.10,z1-.089)]
    members += [(q-.011,q+.011,d0-.015,d0+.021,z0+.11,z1-.085)
                for q in (a+.024,a+width-.024)]
    rods=[]
    bar_height=z1-z0-.17
    count=7 if width>=1.5 else 6
    for j in range(1,count+1):
        u=a+width*j/(count+1)
        h=z1-.107
        if arch:
            h=z1-.198-.155*(abs(2*(u-a)/width-1))**2
        rods.append(b.tube_data([frame((u,d0,z0+.092)),frame((u,d0,h))],.0105,8))
        if arch:
            tip=u + .025*(u-a-width*.5)
            rods.append(b.tube_data([frame((u,d0,h-.009)),frame((tip,d0,z1-.087))],.0105,8))
    if arch:
        path=[frame((a+.017+(width-.034)*j/14,d0,
                     z1-.198-.155*(abs(2*j/14-1))**2)) for j in range(15)]
        rods.append(b.tube_data(path,.0105,10))
    b.blocks(cid+"-guard-perimeter",members,"metal_dark","window",group,transform=frame,
             sources=sources,status="photo_estimated")
    b.mesh(cid+"-guard-inner",*b.combine(rods),"metal_dark","window",group,
           sources=sources,status="photo_estimated")


def detailed_window(cid, frame, cut, group, mode, sources, i):
    b.masonry_window(cid,frame,cut,group,sources=sources)
    component_material(cid+"-sash","wood_stained",sources)
    if mode=="aged-north":
        component_material(cid+"-sill","brick_sill",sources)
        panes=b.OBJECTS[cid+"-panes"]
        panes.data.materials.append(b.MATERIALS["glass_frosted"])
        for poly in panes.data.polygons:
            if (poly.index//6)%2==0:
                poly.material_index=1
        mark(panes,sources)
        if group=="L1":
            window_grille(cid,frame,cut,group,arch=i%2==1,sources=sources)
        elif i%2==1:
            u0,u1,z0,z1,_=cut
            v=u1-.265
            blades=[(v,v+.202,.084,.127,z1-.12-j*.048,z1-.099-j*.048) for j in range(7)]
            b.blocks(cid+"-fixed-louver",blades,"wood_stained","window",group,
                     transform=frame,sources=sources,status="photo_estimated")
    elif mode in {"repair","shade"} and group=="L1":
        window_grille(cid,frame,cut,group,sources=sources)


def closed_door(cid,frame,cut,group,mode):
    u0,u1,z0,z1,_=cut
    if mode=="pale":
        z0=SOUTH_DOOR_SILL
    size=u1-u0
    depth=.079 if mode=="pale" else .108
    face="paint_pale" if mode=="pale" else "wood_stained"
    pad=.052
    up=min(z1-pad, z0+1.97)
    sides=[(m,m+pad,depth-.042,depth+.118,z0,z1) for m in (u0,u1-pad)]
    sides += [(u0+pad,u1-pad,depth-.042,depth+.118,z1-pad,z1),
              (u0+pad,u1-pad,depth-.033,depth+.082,up-.017,up+.017)]
    b.blocks(cid+"-frame",sides,"stone_light" if mode=="pale" else "wood_stained",
             "door",group,transform=frame,walk="obstacle",sources=PLATE,status="photo_estimated")
    if mode=="pale":
        b.blocks(cid+"-leaf",[(u0+pad+.006,u1-pad-.006,depth,depth+.047,z0+.022,z1-pad-.004)],
                 face,"door",group,transform=frame,walk="obstacle",sources=PLATE,status="photo_estimated")
        b.blocks(cid+"-pull",[(u1-.147,u1-.101,depth-.052,depth+.001,z0+.92,z0+1.015)],
                 "metal_dark","door",group,transform=frame,sources=PLATE,status="photo_estimated")
    else:
        leafs=[(u0+pad,u1-pad,depth,depth+.057,z0+.020,z0+.573)]
        for u in (u0+pad,u1-pad-.051,(u0+u1)/2-.023):
            leafs.append((u,u+.046,depth,depth+.055,z0+.573,up-.017))
        b.blocks(cid+"-framed-leaf",leafs,face,"door",group,transform=frame,
                 walk="obstacle",sources=PLATE,status="photo_estimated")
        spans=[(u0+pad+.046,(u0+u1)/2-.023),((u0+u1)/2+.023,u1-pad-.043)]
        glass=[(l,r,depth+.018,depth+.034,z0+.573,up-.017) for l,r in spans]
        glass += [(u0+pad,u1-pad,depth+.018,depth+.034,up+.017,z1-pad)]
        b.blocks(cid+"-glazing",glass,"glass","door",group,transform=frame,
                 walk="obstacle",sources=PLATE,status="photo_estimated")
    mid=(u0+u1)/2
    b.PORTALS.append({"id":cid,"level":group,"room_id":None,"width_m":round(size-2*pad,3),
                      "state":"inferred","shown":"closed",
                      "threshold_xyz":list(b.world(frame((mid,.17,z0)))),
                      "sides_xyz":[list(b.world(frame((mid,h,z0)))) for h in (-.57,.93)]})


def add_outer_leaf(cid,name,a,end,z,high,details,group):
    if name in {"north-west","north-run"}:
        p=(TERMINAL_N_X,b.D+TERMINAL_N_D)
        q=(-.018,b.D+TERMINAL_N_D)
        delta=a[0]-TERMINAL_N_X
        openings=[(u0-delta,u1-delta,l,h,m) for u0,u1,l,h,m in details
                  if a[0]-(u0+u1)/2<TERMINAL_N_X]
        b.panel(cid+"-terminal-brick",p,q,z,high,TERMINAL_N_D+.014,openings,group,
                mat="brick_aged",sources=NW,state="photo_estimated")
    elif name=="south-long":
        p=(SOUTH_PANEL_X,-SOUTH_PANEL_D)
        q=(b.W+EAST_PANEL_D,-SOUTH_PANEL_D)
        openings=[(u0-SOUTH_PANEL_X,u1-SOUTH_PANEL_X,l,h,m) for u0,u1,l,h,m in details
                  if (u0+u1)/2>SOUTH_PANEL_X]
        b.panel(cid+"-repair-brick",p,q,z,high,SOUTH_PANEL_D+.009,openings,group,
                mat="brick_repair",sources=PLATE,state="photo_estimated")
    elif name=="east":
        p=(b.W+EAST_PANEL_D,-SOUTH_PANEL_D)
        q=(b.W+EAST_PANEL_D,EAST_PANEL_Y)
        openings=[(u0+SOUTH_PANEL_D,u1+SOUTH_PANEL_D,l,h,m) for u0,u1,l,h,m in details
                  if (u0+u1)/2<EAST_PANEL_Y]
        b.panel(cid+"-corner-repair-brick",p,q,z,high,EAST_PANEL_D+.009,openings,group,
                mat="brick_repair",sources=PLATE,state="photo_estimated")


def exterior_shell():
    for level,z in enumerate(b.Z):
        group=b.level_group(level)
        z1=b.Z[level+1] if level<2 else b.TOP
        for name,a,end,corners in b.facade_specs(level):
            cid=f"{group}-wall-{name}"
            old=b.facade_holes(name,a,end,level)
            new=[]
            for i,cut in enumerate(old,1):
                detail=revised_aperture(name,a,i,cut,level)
                if detail:
                    new.append((i,detail))
            if name=="south-long" and level==0:
                new.append(("service",b.aperture(SOUTH_DOOR_X,1.21,z,SOUTH_DOOR_TOP-z,"pale")))
            profiles=[cut for _,cut in new]
            sources=("HZ69","CLINIC-N24","P277-FIT") if "porch" in name else ("HZ69","P277-FIT")
            frame=b.panel(cid,a,end,z,z1,b.THICK,profiles,group,corner=corners,sources=sources,
                       state="photo_estimated" if "porch" in name else "inferred",
                       control=0 if (level,name) in {(0,"south-long"),(1,"porch"),(2,"east")} else None)
            add_outer_leaf(cid,name,a,end,z,z1,profiles,group)
            for i,cut in new:
                mode=cut[-1]
                key=f"{group}-{name}-{i:02d}" if isinstance(i,int) else f"{group}-south-end-service"
                style,shift,refs=window_mode(name,a,cut,level)
                f=front_frame(frame,shift)
                if mode in {"pale","balcony"}:
                    closed_door(key,f,cut,group,mode)
                elif mode=="door":
                    public=name in {"porch","east"}
                    b.door(key,frame,cut,group,public=public,hinge_in=1 if public else -1)
                elif style!="regular":
                    detailed_window(key,f,cut,group,style,refs,i)
                else:
                    b.masonry_window(key,frame,cut,group,special="porch" in name,sources=sources)
    for name,a,end,corners in b.facade_specs(0):
        mat="stonewashed" if name in {"west","south-long","east"} else "stone"
        src=PLATE if mat=="stonewashed" else ("HZ69","R193-GROUND","P277-FIT")
        rebate=[b.aperture(SOUTH_DOOR_X,1.21,SOUTH_DOOR_SILL,b.Z[0]-SOUTH_DOOR_SILL,"pale")] if name=="south-long" else []
        b.panel("plinth-"+name,a,end,18.32,b.Z[0],b.THICK,rebate,"Site",corner=corners,
                mat=mat,sources=src,state="photo_estimated" if mat=="stonewashed" else "inferred",
                role="foundation")
    b.box("northwest-terminal-foot",(-.018,TERMINAL_N_X,b.D-.018,b.D+TERMINAL_N_D,18.93,b.Z[0]),
          "stonewashed","foundation","Site",sources=NW,status="photo_estimated")
    gap=b.aperture(SOUTH_DOOR_X-SOUTH_PANEL_X,1.21,SOUTH_DOOR_SILL,b.Z[0]-SOUTH_DOOR_SILL,"pale")
    b.panel("south-rectified-foot",(SOUTH_PANEL_X,-SOUTH_PANEL_D),(b.W+EAST_PANEL_D,-SOUTH_PANEL_D),
          18.32,b.Z[0],SOUTH_PANEL_D+.008,[gap],"Site",mat="stonewashed",role="foundation",
          sources=PLATE,state="photo_estimated")
    b.box("east-rectified-foot",(b.W-.009,b.W+EAST_PANEL_D,-.003,EAST_PANEL_Y,18.35,b.Z[0]),
          "stonewashed","foundation","Site",sources=PLATE,status="photo_estimated")
    south_service_trim()


def south_service_trim():
    x=SOUTH_DOOR_X
    lo=SOUTH_DOOR_SILL
    # Bay scale follows the visible window to the east. Concealed attachment
    # extends into the masonry return and the threshold seat rests in the slab.
    foot=min(b.ground_z(u,v) for u in (x-.652,x+.652) for v in (-.264,.067))-.056
    b.box("south-service-stone-cill",(x-.652,x+.652,-.264,.067,foot,lo),
          "stone_light","threshold","L1",walk="support",sources=PLATE,status="photo_estimated")
    canopy=SOUTH_DOOR_TOP+.105
    b.mesh("south-service-slim-canopy",*wedge((x-.89,x+.89),(-.75,-.056),canopy,canopy-.068,.092),
           "stone_light","soffit","L1",sources=PLATE,status="photo_estimated")
    b.blocks("south-service-canopy-seat",[(x+q-.027,x+q+.027,-.600,-.02,canopy-.147,canopy-.019)
             for q in (-.63,.63)],"metal_dark","trim","L1",sources=PLATE,status="photo_estimated")


def wedge(xs,ys,far_z,near_z,thickness):
    x0,x1=xs
    y0,y1=ys
    v=[(x0,y0,near_z-thickness),(x1,y0,near_z-thickness),
       (x1,y1,far_z-thickness),(x0,y1,far_z-thickness),
       (x0,y0,near_z),(x1,y0,near_z),(x1,y1,far_z),(x0,y1,far_z)]
    return v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
