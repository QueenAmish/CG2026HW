"""Write measured-in-file entrance sections, then draw them using regular Python."""

from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT))
from museum_dimensions import L1,RADIUS,STUDY,front


def measure():
    import bpy
    from mathutils import Vector
    from audit_museum import map_point, tree

    bpy.ops.wm.open_mainfile(filepath=str(ROOT/"model.blend"),load_ui=False)
    records={o.get("component_id"):o for o in bpy.data.collections["Campus_Model"].all_objects if o is not None}
    pieces=("PLATE-L1","ENTRY-THREE-ARCS","COURTYARD-DISPLAY")
    sections={k:tree([records[k]]) for k in pieces}
    center=[]
    for i in range(115):
        r=RADIUS-2.42+i*.085
        point=map_point((*front(r),L1+.126))
        values={}
        for k in sections:
            record=sections[k].ray_cast(point,Vector((0,0,-1)),1.71)[0]
            if record is not None:
                values[k]=record.z
        pick=max(values,key=values.get,default=None)
        center.append({"distance_from_curtain_m":r-RADIUS,"saved_surface_z_m":None if pick is None else values[pick],
                       "hit_component_id":pick,"samples_by_component":values})
    model=json.loads((ROOT/"model.json").read_text(encoding="utf-8"))
    route=next(p["points"] for p in model["paths"] if p["id"]=="ramp-physical-walk")
    structure=tree([records["ENTRY-RAMP"]])
    ramp=[]
    from_start=0.
    last=None
    for p in route:
        point=Vector(p)
        if last is not None:
            from_start+=(point.xy-last.xy).length
        launch=point+Vector((0,0,.12))
        deck=structure.ray_cast(launch,Vector((0,0,-1)),.30)[0]
        lawn=sections["COURTYARD-DISPLAY"].ray_cast(launch,Vector((0,0,-1)),1.05)[0]
        identifier="ENTRY-RAMP"
        if deck is None:
            # At the geometric end of the slab, measure the adjacent walkable surface itself.
            legal=[]
            for k,obj in sections.items():
                candidate=obj.ray_cast(launch,Vector((0,0,-1)),.31)[0]
                if candidate is not None and abs(candidate.z-point.z)<=.030:
                    legal.append((abs(candidate.z-point.z),k,candidate))
            if legal:
                _,identifier,deck=min(legal,key=lambda q:q[0])
        ramp.append({"station_m":from_start,"walk_surface_m":None if deck is None else deck.z,
                     "hit_component_id":identifier if deck is not None else None,
                     "terrain_below_m":None if lawn is None else lawn.z})
        last=point
    out={"part_id":model["part_id"],"entry_axis":center,"ramp_axis":ramp,
         "frozen_display_ground_profile":STUDY["existing_terrain"]["front_profile"],
         "note":"Metrics are on the displayed geometry, in the campus EGM2008 display convention."}
    (ROOT/"入口接缝实向剖面.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    assert all(p["saved_surface_z_m"] is not None for p in center)
    assert all(p["walk_surface_m"] is not None for p in ramp)


def chart():
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import fontManager, FontProperties

    results=json.loads((ROOT/"入口接缝实向剖面.json").read_text(encoding="utf-8"))
    font=Path("C:/Windows/Fonts/msyh.ttc")
    if font.exists():
        fontManager.addfont(str(font))
        plt.rcParams["font.family"]=FontProperties(fname=font).get_name()
    plt.rcParams["axes.unicode_minus"]=False
    fig,ax=plt.subplots(1,2,figsize=(12.7,4.8))
    a=results["entry_axis"]
    b=results["frozen_display_ground_profile"]
    ax[0].plot([r["distance_from_curtain_m"] for r in a],[r["saved_surface_z_m"] for r in a],c="#286a7b",lw=1.8,
               drawstyle="steps-mid",label="保存版·踩踏面")
    ax[0].plot([r["signed_station_m"] for r in b],[r["terrain_display_z_m"] for r in b],c="#93989d",lw=1.15,
               ls="--",label="冻结参考地形")
    ax[0].axvline(0.,c="#936761",ls=":",lw=1.10)
    ax[0].set(xlabel="相对弧幕墙外向距离（m）",ylabel="显示高程（m）",title="正入口·室内楼面、三道弧阶及院地")
    c=results["ramp_axis"]
    ax[1].plot([r["station_m"] for r in c],[r["walk_surface_m"] for r in c],c="#286a7b",lw=1.8,label="实体坡面")
    ax[1].plot([r["station_m"] for r in c],[r["terrain_below_m"] for r in c],c="#93989d",lw=1.13,ls="--",label="实体地面")
    ax[1].set(xlabel="由门槛沿坡道的里程（m）",ylabel="显示高程（m）",title="东侧坡道及上、下水平过渡")
    for plot in ax:
        plot.grid(alpha=.24)
        plot.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(ROOT/"visual"/"entrance_section.png",dpi=188)


if __name__=="__main__":
    if "measure" in sys.argv:
        measure()
    else:
        chart()
