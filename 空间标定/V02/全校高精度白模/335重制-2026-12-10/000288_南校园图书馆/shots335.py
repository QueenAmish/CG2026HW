from fabric import *
def views():
    for key,view in zip(['match_west_2026','match_east_2021'],json.loads((P/'preflight/camera_fit.json').read_text('utf8'))['views']):
        x,y,h=view['position_uv_height_relative_to_threshold'];fw,rx,up=view['look_right_up']
        look1=(x+fw[0]*24,y+fw[1]*24,F+h+fw[2]*24)
        target(key,(x,y,F+h),look1,view['blender_lens_at_sensor_width_36mm'],size=[1920,1440],up=[*(np.asarray(up[:2])@T).tolist(),up[2]],light=[-.42,.68,-.64] if 'west' in key else [.57,-.43,-.72],source=view['source'])
    target('exterior',(-97,-58,88),(34,60,33),41,size=[1920,1370])
    target('entry_west',(-30.4,W+.82,F-2.74),(.8,W,F+5.41),27,size=[1800,1312])
    target('west_door_detail',(-10.8,W+1.65,F-.67),(3.50,W,F+1.85),29,size=[1800,1190])
    target('west_portico',(-4.7,W+10.6,F+1.08),(2.63,W+1.33,F+2.23),26)
    target('entry_east',(95.6,A-.75,F+.95),(75.2,A,F+4.0),26)
    target('east_door_detail',(88.5,A+1.0,F+1.08),(74,A,F+3.01),30)
    target('east_arch_oblique',(87.05,A-6.75,F+2.34),(76.8,A,F+4.50),23)
    target('east_ramp',(87.75,A-4.25,F+.87),(79.6,A-1.92,F+.06),29)
    target('air_south_0357',(68,-159,104),(39,61,34),48,size=[1920,1200])
    target('air_northeast_0415',(195,196,129),(39,71,32),38,size=[1920,1300])
    target('air_west_0500',(-131,0,163),(39,69,31),40,size=[1920,1440])
    target('wall_site',(-16,-10,F+4.37),(-2,20,F-1.44),31)
    target('roof',(38,69,215),(38,69,27),ortho=161,up=[*T[1],0],size=[1800,2330])
    target('corner_north_east',(97,164,52),(50,118,40),32)
    target('corner_south_west',(-33,-25,42),(9,19,34),32)
    target('west_fold',(-13,W+9,F+7),(.95,W,F+9.5),30)
    target('north_monitor',(-4,153,58),(30,128,44),44)
    target('tower',(-3,93,60),(25.5,78.1,43),41)
    target('court',(46,32,F+1.80),(32,47,34.80),23)
    target('skylight',(7,41,60),(20,27,43.5),34)
    for name,eye,look,scale in [('west',(-230,69,34),(32,69,34),158),('east',(298,69,34),(32,69,34),158),('north',(39,325,35),(39,45,35),102),('south',(39,-208,35),(39,45,35),102)]:
        target(name,eye,look,ortho=scale,size=[2100,1020],hide_groups=['TREES'])
    for name,z in Z.items():
        if name=='SG':continue
        x,y,k=(39.6,69,164) if name.startswith('L') else ((41,68,46) if name=='B1' else (12,58,30))
        target('floor_'+name,(x,y,z+104),(x,y,z),ortho=k,up=[*T[1],0],size=[1660,2180] if name.startswith('L') else [1520,1050],top=z+1.66,bottom=z-.21,inside=True,cut_plane=[[[0,0,z+1.66],[0,0,1]]])
    target('section',(39,-155,62),(39,65,33.5),ortho=101,size=[1920,1100],cut_plane=[[xyz((0,68.50,0)),[*(-T[1]),0]]],inside=True)
    target('section_west',(-4,-31,F+8.41),(4,W,F+3.20),ortho=43,size=[1720,1120],cut_plane=[[xyz((0,W,0)),[*(-T[1]),0]]],inside=True)
    target('section_east',(85,31,F+5),(77,A,F+3.34),ortho=35,size=[1720,1120],cut_plane=[[xyz((0,A,0)),[*(-T[1]),0]]],inside=True)

