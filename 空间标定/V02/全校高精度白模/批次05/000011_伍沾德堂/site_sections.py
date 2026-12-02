"""Four sections physically resampled from the output file."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE=Path(__file__).resolve().parent
d=json.loads((HERE/"专项回读.json").read_text(encoding="utf-8"))
runs=d["site_ground"]["sections"]
stats=d["site_ground"]["preview_grade_stats"]
for name in ("Microsoft YaHei","SimHei"):
    try:
        font_manager.findfont(name,fallback_to_default=False)
    except ValueError:
        continue
    plt.rcParams["font.family"]=name
    break
plt.rcParams["axes.unicode_minus"]=False
titles={"east_access":"东入口踏步与连向逸仙路的铺地","west_service":"西侧试显辅助门的接地",
        "north_wall_low":"北侧低墙脚回接","south_wall_high":"南墙高侧压脚与渐挖"}
fig,axes=plt.subplots(2,2,figsize=(12.8,7.6),layout="constrained",facecolor="#f8f8f6")
fig.suptitle(f"伍沾德堂 586｜场地保存网格与冻结 TIN\n挖 {stats['cut_display_m3']:.1f} m³，填 {stats['fill_display_m3']:.1f} m³（显示量）",
             fontsize=15,color="#2b383e")
for ax,(key,records) in zip(axes.flat,runs.items()):
    x=[r["xy_uv_m"][1 if key.endswith("access") or key.endswith("service") else 0] for r in records]
    a=[r["ref_z_m"] for r in records]
    b=[r["view_z_m"] for r in records]
    ax.plot(x,a,ls=(0,(3,4)),lw=1.55,c="#5b6a5e",label="冻结 TIN")
    ax.plot(x,b,lw=2.1,c="#2d7186",label="实际保存饰面")
    ax.fill_between(x,a,b,where=[u>v for u,v in zip(b,a)],interpolate=True,color="#acccb0",alpha=.51)
    ax.fill_between(x,a,b,where=[u<v for u,v in zip(b,a)],interpolate=True,color="#df9c7d",alpha=.52)
    if key=="east_access":
        t=[r for r in d["stairs"]["east_steps"] if r["site_uv"][0]==0]
        ax.step([r["site_uv"][1] for r in t],[r["actual_z_m"] for r in t],where="mid",lw=1.7,c="#b6664d",label="东门踏面回读")
    ax.set_title(titles[key],loc="left",fontsize=11)
    ax.set_ylabel("显示 Z（m）")
    ax.set_xlabel("建筑局部短轴（m）" if key.endswith("access") or key.endswith("service") else "建筑局部长轴（m）")
    ax.grid(alpha=.19)
    ax.legend(loc="best",fontsize=8)
fig.savefig(HERE/"visual"/"site_sections.png",dpi=164,bbox_inches="tight")
plt.close(fig)

