"""Small inferred wayfinding and waiting fittings in the 161 entrance lobby."""
from __future__ import annotations

import bpy

from geom161 import Form

SOURCES=("S161-entry","S161-fit","S161-lobbyfit-r02")


def relief(form,label,x,y,z,size,material="frame"):
    """Convert Blender's built-in font to shallow editable relief on a south-facing panel."""
    font=bpy.data.curves.new("161 relief text template",type="FONT")
    font.body=label
    font.size=size
    font.extrude=.0024
    font.resolution_u=6
    cutter=bpy.data.objects.new("161 relief text template",font)
    bpy.context.scene.collection.objects.link(cutter)
    evaluated=cutter.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        form.geometry([(x+v.co.x,y-v.co.z,z+v.co.y) for v in mesh.vertices],
                      [tuple(p.vertices) for p in mesh.polygons],material)
    finally:
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(cutter,do_unlink=True)
        bpy.data.curves.remove(font)


def furnish_lobby(m,z,rid):
    wall_y=3.900
    panel=Form()
    left,right=63.41,68.21
    low,high=z+1.082,z+2.30
    panel.box(left,right,wall_y-.071,wall_y+.004,low,high,"wood")
    panel.box(left+.052,right-.052,wall_y-.089,wall_y-.063,low+.051,high-.051,"equipment")
    panel.box(left-.013,right+.014,wall_y-.114,wall_y-.054,low-.025,low+.061,"metal")
    panel.box(left+.005,right-.005,wall_y-.094,wall_y-.052,high-.049,high+.007,"frame")
    for x in (left+.13,right-.133):
        panel.cylinder((x,wall_y-.10,low+.103),(x,wall_y-.085,low+.103),.016,"metal",12)
        panel.cylinder((x,wall_y-.10,high-.103),(x,wall_y-.084,high-.103),.016,"metal",12)
    relief(panel,"RESIDENCE 161",left+.24,wall_y-.088,high-.270,.215)
    for i,(a,b) in enumerate(((left+.25,left+1.60),(left+1.74,left+3.10),(left+3.24,right-.24))):
        y=wall_y-.111
        d=z+1.275
        panel.box(a,b,y-.017,y+.027,d,d+.65,"frame")
        panel.box(a+.032,b-.032,y-.027,y-.015,d+.037,d+.616,"porcelain")
        panel.box(a+.049,b-.047,y-.030,y-.026,d+.487,d+.595,"wood")
        for j in range(3):
            ln=d+.139+j*.087
            panel.box(a+.099,b-.125-(i+j)*.037,y-.029,y-.026,ln,ln+.017,"metal")
    m.add("L1-S-LOBBY-NOTICE-PANEL","furniture",panel,level="L1",group="Common area furnishings",
          room=rid,walk="obstacle",sources=SOURCES,feature="lobby_notice_and_fitted_moldings")

    wayfinding=Form()
    u0,u1=68.46,70.20
    y0=wall_y-.061
    wayfinding.box(u0,u1,y0,wall_y,z+1.554,z+1.897,"equipment")
    wayfinding.box(u0+.033,u1-.042,y0-.022,y0+.003,z+1.588,z+1.862,"trim")
    relief(wayfinding,"RECEPTION",u0+.10,y0-.022,z+1.662,.148)
    # Right arrow built as shallow geometry, including the mounting trim below.
    edge_arrow=((u1-.342,z+1.705),(u1-.197,z+1.705),(u1-.197,z+1.758),
                (u1-.076,z+1.675),(u1-.197,z+1.592),(u1-.197,z+1.647),(u1-.342,z+1.647))
    wayfinding.prism(edge_arrow,y0-.030,y0-.021,"frame",axis="Y")
    wayfinding.box(u0-.017,u1+.017,y0-.047,wall_y-.025,z+1.541,z+1.583,"metal")
    m.add("L1-S-LOBBY-READABLE-WAYFINDING","furniture",wayfinding,level="L1",
          group="Common area furnishings",room=rid,walk="obstacle",sources=SOURCES,
          feature="lobby_wayfinding_relief")

    seating=Form()
    for x in (73.23,74.77,76.31):
        a,b=x,x+1.39
        y0,y1=3.03,3.66
        for xx in (a+.075,b-.125):
            for yy in (y0+.061,y1-.109):
                seating.box(xx,xx+.059,yy,yy+.065,z,z+.418,"metal")
            seating.beam((xx+.028,y1-.069,z+.31),(xx+.028,y1-.018,z+.87),.042,.045,"metal")
            seating.box(xx-.010,xx+.089,y0+.049,y1-.030,z+.385,z+.416,"metal")
        seating.box(a+.034,b-.034,y0+.030,y1-.053,z+.410,z+.466,"wood")
        for xx in (a+.06,a+.722):
            seating.box(xx,xx+.603,y0+.062,y1-.099,z+.465,z+.518,"fabric")
            seating.beam((xx+.308,y1-.073,z+.563),(xx+.308,y1-.015,z+.840),.603,.068,"fabric")
        seating.beam((a+.697,y0+.081,z+.479),(a+.697,y1-.050,z+.667),.041,.043,"metal")
        seating.box(a+.672,a+.727,y0+.084,y1-.064,z+.658,z+.69,"wood")
    m.add("L1-S-LOBBY-WAITING-SEATS","furniture",seating,level="L1",group="Common area furnishings",
          room=rid,walk="obstacle",sources=SOURCES,feature="lobby_waiting_seats")

    accessories=Form()
    desk=z+.967
    accessories.box(74.06,74.78,1.49,1.826,desk,desk+.024,"wood")
    accessories.prism([(74.102,desk+.024),(74.689,desk+.024),(74.689,desk+.225),
                       (74.137,desk+.225)],1.591,1.674,"trim",axis="Y")
    relief(accessories,"CHECK IN",74.146,1.590,desk+.091,.091)
    accessories.box(75.03,75.48,1.614,1.89,desk,desk+.025,"frame")
    accessories.box(75.053,75.435,1.632,1.868,desk+.025,desk+.047,"equipment")
    accessories.box(75.056,75.417,1.639,1.856,desk+.047,desk+.059,"porcelain")
    accessories.cylinder((75.168,1.756,desk+.061),(75.341,1.732,desk+.064),.008,"metal",8)
    m.add("L1-S-LOBBY-DESK-FITTINGS","equipment",accessories,level="L1",
          group="Common area furnishings",room=rid,sources=SOURCES,feature="lobby_desk_fittings")

    trim=Form()
    trim.box(62.01,69.93,wall_y-.021,wall_y,z+.065,z+.164,"masonry")
    trim.box(62.025,69.916,wall_y-.030,wall_y-.005,z+.154,z+.172,"trim")
    m.add("L1-S-LOBBY-WALL-BASE-TRIM","trim",trim,level="L1",group="Common area furnishings",
          sources=SOURCES,feature="lobby_base_moldings")

