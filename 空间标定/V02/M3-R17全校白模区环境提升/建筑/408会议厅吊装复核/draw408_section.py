"""Draw the comparable room-side sections from the verified north-return coordinates."""

from html import escape
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
report=json.loads((HERE/"实体吊装与原灯兼容复验.json").read_text(encoding="utf-8"))
detail=report["packed"]["fixture_hardware"]
north=next(r for r in detail["soffit_returns"] if r["key"]=="NORTH")
hanger=next(r for r in detail["hangers"] if r["original_light_face"]==96 and r["support_number"]==7)
anchor_x=hanger["local_xy_m"][0]
inset_bottom,inset_top=hanger["solid_insertions_m"]

blocks=['<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="562" viewBox="0 0 1260 562">',
        '<rect width="1260" height="562" fill="#fbfaf7"/>',
        '<style>text{font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;fill:#243335}.main{font-size:24px;font-weight:650}.head{font-size:20px;font-weight:650}.small{font-size:14px}.m{fill:#78522e;font-size:15px;font-weight:650}</style>']


def label(x,y,message,css="small"):
    blocks.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{css}">{escape(message)}</text>')


def line(x1,y1,x2,y2,color="#8d9b9a",width=1,dash=None):
    parts=f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width}"'
    if dash:
        parts+=f' stroke-dasharray="{dash}"'
    blocks.append(f'<line {parts}/>')


def box(x,y,width,height,fill,stroke=None):
    border=f' stroke="{stroke}"' if stroke else ''
    blocks.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" fill="{fill}"{border}/>')


label(38,47,"408 · 124 国际会议厅东侧收口与线槽吊装","main")
label(39,78,"厅内坐标 Y = 44.97 m。两幅为同一剖面，X 与 Z 使用等比例。")


for offset,after in ((50,False),(660,True)):
    sx=lambda x:offset+(x-42.83)*228.
    sz=lambda z:171+(22.40-z)*228.

    def element(x0,x1,z0,z1,color,edge=None):
        box(sx(x0),sz(z1),(x1-x0)*228.,(z1-z0)*228.,color,edge)

    label(offset,132,"接回后" if after else "原保存剖面","head")
    box(offset-12,150,550,289,"#f6f5f0","#dce1dc")
    for z in (21.70,21.98,22.15,22.35):
        line(offset-2,sz(z),offset+520,sz(z),"#cbd3d1",1,"4 4")
        label(offset+452,sz(z)-5,f"Z {z:.2f} m")
    element(42.91,north["source_edge_x"],22.15,22.35,"#aab8b6","#6f8180")
    element(44.755,44.945,21.62,22.24,"#aab8b6","#6f8180")
    element(42.91,43.92,21.72,21.98,"#c4cac6","#84918d")
    element(42.91,44.10,21.67,21.73,"#e4e9e6","#7e8a86")
    if after:
        x0,x1=north["local_x"]
        z0,z1=north["local_z"]
        element(x0,x1,z0,z1,"#d7aa74","#9d713b")
        element(anchor_x-.006,anchor_x+.006,21.98,22.15,"#416f69")
        element(anchor_x-.030,anchor_x+.030,21.98-inset_bottom,21.989,"#416f69")
        element(anchor_x-.029,anchor_x+.029,22.141,22.15+inset_top,"#416f69")
        label(offset+55,404,"35 组同类细吊件按五排分布")
    else:
        x1,x2=sx(north["source_edge_x"]),sx(44.755)
        line(x1,sz(22.28),x2,sz(22.28),"#93643f",1.5)
        for x in (x1,x2):
            line(x,sz(22.28)-6,x,sz(22.28)+6,"#93643f",1.5)
        label(x1+32,sz(22.28)-11,f"{north['open_region_width_m']:.3f} m 开口","m")
        label(offset+55,404,f"槽顶至原板底净差 {hanger['open_height_m']:.3f} m")
    label(offset+32,460,"原低顶")
    label(offset+352,460,"厅东墙")
    label(offset+127,460,"原槽条与五排灯面")

box(40,509,16,13,"#aab8b6")
label(64,522,"保存实测实体")
box(220,509,16,13,"#d7aa74")
label(244,522,"新增室内收口")
box(412,509,16,13,"#416f69")
label(436,522,"推定吊装件")
label(620,522,"原暗带的射线命中 Z 24.515–24.520 m 上层板底，位于图示范围上方")
blocks.append('</svg>')
(HERE/"124会议厅-东顶吊装剖面.svg").write_text("\n".join(blocks)+"\n",encoding="utf-8")
