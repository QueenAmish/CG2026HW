"""Resolve the common ground across old and new sites in a display-only working file."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from project_r16 import ROOT,WORK,REVIEW,WHITE,digest,read,write
from extract_r16 import read_surfaces, surface_key
from road_r16 import Surface, key, site_support, mesh_digest, triangle_indices, object_xyz, RECEIPT

GRADED=WORK/"衔接地形白模.blend"
NATIVE="R16/SITE/NATIVE"
HOTEL="local-frozen-land-display-contact-and-entry-transition"
WESTAXIS="R16/ROAD/PAVING/WEST-SPINE"


def smooth(v):
    t=np.clip(v,0,1)
    return t*t*(3.-2.*t)


def apron(x,y,z,center,tangent,half,back,outer,stations,curve=0):
    """Blend a whole stair width with its lower landing, including both ends of the arc."""
    dx,dy=x-center[0],y-center[1]
    u=dx*tangent[0]+dy*tangent[1]
    v=dx*tangent[1]-dy*tangent[0]+curve*np.minimum(np.abs(u),half)**2
    across=1.-smooth((np.abs(u)-half)/3.8)
    along=smooth((v+back)/max(.08,back-.27))*(1.-smooth((v-2.30)/(outer-2.30)))
    profile=np.asarray(stations)
    target=np.interp(v,profile[:,0],profile[:,1])
    return z+(target-z)*along*across


def revise(xyz,identifier):
    x,y,z=xyz.T
    result=z.copy()
    x0=120.675629+.18294*(y-487.434479)
    across=x-x0
    # The lake collar was lowered in R15.2, and its former approach had a double crest.
    # Both existing and new support owners must use the same longitudinal section.
    if identifier in (NATIVE,"R15/CONTEXT/GROUND",HOTEL):
        profile=np.array([(457.,8.15),(460.36,7.946),(464.,7.665),(470.,7.044),(475.,6.452),
                          (480.,5.85),(484.,5.395),(487.434,5.072),(491.,4.935),(496.,4.818),
                          (501.,4.590),(505.,4.308),(509.,4.04),(512.,3.85),(516.,3.79)])
        centre=np.interp(y,profile[:,0],profile[:,1])
        width=np.where(across<0,8.25,6.7+10.3*smooth((489.-y)/10.))
        blend=(1.-smooth((np.abs(across)-2.11)/(width-2.11)))*smooth((y-457.)/6.)*(1.-smooth((y-505.)/9.5))
        finish=centre+.012*across-.010*np.abs(across)
        result+=blend*(finish-result)
        # Ease the actual transverse service road into the north lake turning head.
        along=.9836*(x-120.67563)-.18119*(y-487.43448)
        across_n=.18119*(x-120.67563)+.9836*(y-487.43448)
        control=np.interp(along,[0.,1.5,4.,7.,10.,14.,17.,20.,23.,26.],
                          [5.072,5.056,4.79,4.48,4.16,3.77,3.55,3.37,3.26,3.22])
        shoulder=smooth((along-.10)/1.95)*(1.-smooth((along-20.)/4.))
        shoulder*=1.-smooth((np.abs(across_n)-1.55)/1.68)
        result+=shoulder*(control-.049*across_n-result)
    if identifier in (NATIVE,"site-locally-graded","site/world_display_surface/site","R16/ROAD/BED/WUZHANDE-EAST-SPINE-NOTCH"):
        # An existing stair and its threshold are the vertical controls for the southern round lobby.
        step=(x-35.801052)*.98018-(y-393.10886)*.19805
        side=(x-35.801052)*.19805+(y-393.10886)*.98018
        w=smooth((step+.67)/.42)*smooth((2.75-step)/.56)*(1.-smooth((np.abs(side)-1.05)/.67))
        toe=8.848+.193*step
        result+=w*np.minimum(0.,toe-result)
        # East hotel-style portico apron, constrained by archived 586 entrance and its top two slabs.
        u=(x-112.677871)*.97555-(y-461.049816)*.21965
        v=(x-112.677871)*.21965+(y-461.049816)*.97555
        hit=(1.-smooth((np.abs(v)-1.28)/1.90))*smooth((u+5.49)/1.18)*(1.-smooth((u-1.72)/1.27))
        target=np.interp(u,[-5.82,-2.91,0.,3.124],[6.9614,7.24657,7.52680,7.94235])
        result+=hit*(target-result)
        # A continuous narrow apron joins the C-wing circular lobby to its western walk.
        along=(x-54.1756)*.981-(y-463.08317)*.195
        cross=(x-54.1756)*.195+(y-463.08317)*.981
        blend=smooth((along+.36)/.40)*(1.-smooth((along-4.32)/1.94))*(1.-smooth((np.abs(cross)-.88)/1.55))
        result+=blend*(6.29+.076*along-result)
    if identifier in (NATIVE,"site/world_display_surface/site","R16/ROAD/BED/LIBRARY-EAST-SHORT-JOIN"):
        tangent=(x-91.174)*.98-(y-367.729)*.2
        normal=(x-91.174)*.2+(y-367.729)*.98
        w=smooth((tangent+.38)/.93)*(1.-smooth((tangent-2.54)/1.94))*(1.-smooth((np.abs(normal)-.86)/1.3))
        result+=w*(11.008+tangent*.115-result)
        result=apron(x,y,result,(86.863,368.599),(.19805,.98018),9.54,3.6,7.8,
                     [(-3.6,10.25),(-.35,10.535),(0.,10.573),(2.18,10.785),(4.40,11.006),(7.8,11.49)])
    if identifier in (NATIVE,"site-locally-graded","site/world_display_surface/site","R16/ROAD/BED/FENGSHENG-MAIN-PATH-NOTCH"):
        result=apron(x,y,result,(41.485,427.844),(.19265,.98127),18.85,2.6,12.5,
                     [(-2.6,8.73),(-.34,8.948),(0.,8.974),(.8,8.963),(3.2,8.925),
                      (6.8,9.18),(10.6,9.34),(13.,9.39)],3.02/(20.65**2))
    if identifier in (NATIVE,"R16/BUILDING/000011/ENTRY/SUPPORT-EAST","site-ground"):
        result=apron(x,y,result,(100.864,463.709),(.21965,.97555),4.31,1.3,7.35,
                     [(-1.3,6.98),(-.12,7.066),(0.,7.073),(1.78,7.022),(3.38,6.986),
                      (6.3,6.96),(7.35,7.06)])
    if identifier in (NATIVE,"site.blended_approaches/terrain","R16/ENTRY038/GRADED-COURT"):
        # Let the apron rise gently beyond the outside landing. Blend into the
        # transverse lane and back into undisturbed grade at the courtyard edges.
        u=(x-129.5882867)*.9833415862-(y-399.9272299)*.181767227
        v=(x-129.5882867)*.181767227+(y-399.9272299)*.9833415862
        front=21.56-1.18*np.minimum((u/5.935)**2,1.)
        ahead=v-front
        active=smooth((ahead-.015)/.18)*(1.-smooth((ahead-3.4)/4.2))*(1.-smooth((np.abs(u)-4.6)/3.1))
        target=10.325+np.clip(ahead,0.,6.15)*.056
        result+=active*(target-result)
    return result


def apply_grade(o):
    xyz=object_xyz(o)
    faces,a=triangle_indices(o)
    high=revise(xyz,key(o))
    changed=np.abs(high-xyz[:,2])>1.e-6
    if not changed.any():return None
    delta=high-xyz[:,2]
    tri=xyz[faces]
    plan_area=.5*np.abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2])
    change=delta[faces].mean(1)
    shift=np.asarray(o.matrix_world.inverted().to_3x3())[:,2]
    local=np.empty(len(xyz)*3,np.float32)
    o.data.vertices.foreach_get("co",local)
    corrected=local.reshape(-1,3)+delta[:,None]*shift
    o.data.vertices.foreach_set("co",corrected.astype(np.float32).ravel())
    o.data.update()
    o["r16_grade_basis"]="archived threshold controls, continuous north-lake shoulder"
    return {"component":key(o),"moved_vertices":int(changed.sum()),"min_delta":float(delta.min()),"max_delta":float(delta.max()),
            "display_cut_m3":float(-np.sum(plan_area*np.minimum(0.,change))),
            "display_fill_m3":float(np.sum(plan_area*np.maximum(0.,change)))}


def seat_stones(scene,bed):
    o=next(o for o in scene.objects if key(o)==WESTAXIS)
    world=object_xyz(o);faces,parent=triangle_indices(o)
    units=np.array([p.value for p in o.data.attributes["r16_paving_unit"].data])[parent]
    needs=np.unique(units[world[faces][:,:,1].max(axis=1)>455.])
    z=world[:,2].copy()
    # Retain each closed unit's thickness when shifting to the revised support.
    changed=0
    for u in needs:
        verts=np.unique(faces[units==u])
        patch=world[verts]
        xy,inv=np.unique(patch[:,:2].round(4),axis=0,return_inverse=True)
        if len(xy)<3: continue
        h0=np.full(len(xy),-np.inf)
        np.maximum.at(h0,inv.ravel(),patch[:,2])
        ground=np.array([bed.down((px,py))[0] or np.nan for px,py in xy])
        if not np.isfinite(ground).all(): continue
        z[verts]+=(ground+.0085-h0)[inv.ravel()]
        changed+=1
    world[:,2]=z
    assert np.allclose(np.asarray(o.matrix_world),np.eye(4))
    o.data.vertices.foreach_set("co",world.astype(np.float32).ravel());o.data.update()
    o["r16_reseated_display_units"]=changed
    receipt=json.loads(scene[RECEIPT])
    for item in receipt["objects"]:
        if item["key"]==WESTAXIS:
            item["prior_mesh_sha256"]=item["world_sha256"]
            item["world_sha256"]=mesh_digest(o)
    scene[RECEIPT]=json.dumps(receipt,ensure_ascii=False,allow_nan=False)
    return changed


def main():
    assert digest(WHITE)==read(REVIEW/"白模装配记录.json")["sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(WHITE),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    scene.frame_set(1);bpy.context.view_layer.update()
    changes=[];hidden=[]
    for o in scene.objects:
        k=key(o)
        if k in ("site-crop-closure","site/context_perimeter_cut/stone") and o.get("part_id","").endswith(("010","011")):
            o.hide_render=True;o.hide_viewport=True
            hidden.append([k,o["part_id"]])
        if k in {NATIVE,"R15/CONTEXT/GROUND",HOTEL,"site-locally-graded","site/world_display_surface/site",
                 "R16/ROAD/BED/WUZHANDE-EAST-SPINE-NOTCH","R16/ROAD/BED/LIBRARY-EAST-SHORT-JOIN",
                 "R16/BUILDING/000011/ENTRY/SUPPORT-EAST","R16/ROAD/BED/FENGSHENG-MAIN-PATH-NOTCH","site-ground",
                 "site.blended_approaches/terrain","R16/ENTRY038/GRADED-COURT"} and o.type=="MESH":
            if q:=apply_grade(o):changes.append(q)
    assert len(hidden)==2,hidden
    bpy.context.view_layer.update()
    support=Surface(o for o in scene.objects if site_support(o))
    restored=seat_stones(scene,support)
    moves=[]
    for o in scene.objects:
        if o.hide_render:continue
        k=key(o)
        if o.type=="EMPTY" and k.startswith(("R151/LANDSCAPE/TREE/","R151/LANDSCAPE/SHORE-PALM/","R152/SHORE/LOW-PALM/")):
            x,y,z=o.matrix_world.translation
            if 109.<x<133. and 452.<y<515.:
                h,_,_=support.down((x,y))
                if h is not None and abs(h-z)>.0005:
                    o.location.z+=h-z;moves.append([k,z,h])
        if o.type=="MESH" and k.startswith(("R152/TURF/","R151/LANDSCAPE/UNDERSTORY/","R152/SHORE/UNDERSTORY/")):
            pos=object_xyz(o)
            mask=(pos[:,0]>108.)&(pos[:,0]<133.)&(pos[:,1]>452.)&(pos[:,1]<515.)
            if np.any(mask):
                xyz=pos[mask];new=revise(xyz,NATIVE)
                for i,z in zip(np.flatnonzero(mask),new):o.data.vertices[int(i)].co.z=float(z)
                o.data.update()
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(GRADED),compress=True,relative_remap=False)
    write(REVIEW/"北湖南缘与旧裁边修复.json",{"source":digest(WHITE),"saved":digest(GRADED),
        "former_cut_faces_hidden":hidden,"display_grade":changes,"old_tree_reseats":moves,
        "original_closed_pavers_adjusted":restored})
    read_surfaces(scene,"衔接支承",GRADED)
    print("regraded",changes,"seated stone count",restored,flush=True)


if __name__=="__main__":main()
