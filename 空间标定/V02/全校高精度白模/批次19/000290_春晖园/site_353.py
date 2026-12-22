"""Physical entrance assemblies and restrained terrain edits around 353."""
import gzip
import json
import math
from functools import lru_cache

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
import shapely

from geometry_353 import (Geometry, DOOR, INF, SITE, FROZEN, point_xyz, polygons, rect,
                          sample_bvh, generate_bvh, vector, perp, unit)
from architecture_353 import portal_entry


MAIN_EXTERIOR=[(442.0,304.0),(444.5961,294.6627),(438.1442,292.782),(431.0,284.0),
               (433.0,279.0),(442.0,270.0),(453.0,260.0),(462.283,255.1527)]
EAST_CONTEXT=[(462.283,255.1527),(478.0,251.8),(484.0,253.8),(488.0,268.5),
              (492.1073,278.1048),(497.0181,290.0496),(498.4698,292.1389)]


def frozen_lookup(project):
    with gzip.open(project.root/'terrain_input.json.gz','rt',encoding='utf8') as stream:
        terrain=json.load(stream)
    pts=np.array(terrain['vertices'],dtype=float); tris=pts[np.array(terrain['faces'])]
    origin=tris[:,0]; inverse=np.linalg.inv((tris[:,1:,:2]-tris[:,:1,:2]).transpose(0,2,1))

    @lru_cache(maxsize=None)
    def surface(x,y):
        bary=np.einsum('nij,nj->ni',inverse,[x,y]-origin[:,:2]);
        choices=np.flatnonzero((bary.min(axis=1)>=-1e-7)&(bary.sum(axis=1)<=1.+1e-7))
        if not len(choices):
            raise ValueError(f'Outside frozen terrain [{x:.2f}, {y:.2f}]')
        j=choices[0]
        return float(origin[j,2]+np.dot(bary[j],tris[j,1:,2]-origin[j,2]))
    return terrain,surface


def cubic(value):
    t=min(1.,max(0.,value));return t*t*(3.-2.*t)


def exact_support(poly, origin, direction, margin=.13):
    line=LineString([origin+direction*.20,origin+direction*15]); overlap=line.intersection(poly)
    res=[]
    for part in list(overlap.geoms) if hasattr(overlap,'geoms') else [overlap]:
        if part.geom_type=='LineString' and not part.is_empty:
            res.extend(float(np.dot(vector(q)-origin,direction)) for q in part.coords)
    return max(res)-margin if res else 1.4


def face_steps(project,key,portal,porch,ground,z_floor,steps,tread,span):
    p,u,v=portal['xy'],portal['u'],-portal['in']
    top_edge=exact_support(porch,p,v)
    top_edge=min(top_edge,3.08 if key=='south' else 1.52)
    r=(z_floor-ground)/steps; d=tread; t0=top_edge+steps*d
    g, trim, landing=Geometry(),Geometry(),Geometry()
    for j in range(steps):
        dist=top_edge+(j+.5)*d; top=z_floor-j*r
        g.box(p+v*dist,ground-.24,(span,d+.001,top-ground+.24),'stair',u)
        trim.between(p+v*(dist+d*.38)-u*(span*.5-.035),p+v*(dist+d*.38)+u*(span*.5-.035),
                     top-.026,.035,.033,'stone')
    floor_center=p+v*(top_edge*.5+.015)
    landing.box(floor_center,z_floor-.24,(span,top_edge+.12,.24),'terrace',u)
    landing.box(p+v*(t0+.44),ground-.18,(span+.28,.98,.18),'terrace',u)
    group='Site_353'
    ob=project.add(f'site_{key}_exterior_treads',g,'stair',group,source=(SITE,DOOR,INF),state='photo_estimated',walk='support')
    project.add(f'site_{key}_nosing',trim,'trim',group,source=(DOOR,INF))
    project.add(f'site_{key}_upper_and_lower_landings',landing,'site',group,source=(SITE,DOOR,INF),walk='support')
    if key=='south':project.anchor(ob,g,7)
    path=[point_xyz(p+v*(t0+.50),ground)]
    for j in reversed(range(steps)):
        path.append(point_xyz(p+v*(top_edge+(j+.50)*d),z_floor-j*r))
    path.extend([point_xyz(p+v*.65,z_floor),point_xyz(p-v*.44,z_floor)])
    return {'path':path,'outward':v,'lip':p+v*t0,'p':p,'u':u,'span':span,'ground':ground,'top_edge':top_edge,'bottom_edge':t0}


def south_return_alignment():
    foot=vector((477.10,254.40)); angle=math.radians(145.)
    direction=vector((math.cos(angle),math.sin(angle)))
    return foot,direction,21*.272


def south_return_opening(reach=0.):
    p,d,run=south_return_alignment()
    return LineString([p-d*.82,p+d*(run+reach)]).buffer(.88,cap_style='flat')


def portico_structure(project,south,east,ports):
    z1,z2=project.levels['L1'],project.levels['L2']; z3=project.sketch['roof']['court_deck_z_m']
    g=Geometry(); bs=Geometry(); rails=Geometry(); cornice=Geometry(); ceiling=Geometry(); wall_lo=project.forms['skirt_wall']; group='Porticoes_353'
    for side,area in [('south',south),('east',east)]:
        base=Geometry()
        sheet=area.difference(wall_lo.buffer(-.075))
        p=ports['east' if side=='east' else 'public']
        run=1.48 if side=='east' else 3.08
        cut=rect(portal_entry(p,-(run+2.0)),p['u'],1.76 if side=='east' else 18.31,4.0)
        base.prism(sheet.difference(cut),z1-.28,z1-.006,'terrace')
        open_sheet=sheet.difference(south_return_opening(-.07)) if side=='south' else sheet
        base.prism(open_sheet,z2-.28,z2,'terrace')
        roof_sheet=sheet.buffer(.16,join_style='mitre')
        base.prism(roof_sheet,z3-.34,z3,'cream')
        project.add(side+'_portal_slabs_and_canopy',base,'floor',group,source=(SITE,DOOR,INF),state='photo_estimated',walk='support')
        cols=project.sketch['columns_xy'][side]
        for index,place in enumerate(cols,1):
            column=Geometry(); place=vector(place)
            for bottom,top in ((z1,z2),(z2,z3)):
                column.cylinder(place,bottom-.024,.545,.099,'stone',36)
                column.cylinder(place,bottom+.075,.496,.055,'rib',36,top_radius=.445)
                column.cylinder(place,bottom+.130,.429,.195,'rib',36,top_radius=.395)
                column.cylinder(place,bottom+.325,.375,top-bottom-.795,'cream',40,top_radius=.352)
                column.cylinder(place,top-.47,.37,.137,'rib',36,top_radius=.417)
                column.cylinder(place,top-.334,.419,.123,'cream',36)
            ob=project.add(f'{side}_round_column_{index:02}',column,'column',group,source=(DOOR,SITE),state='photo_estimated',walk='obstacle')
            if index==1:project.anchor(ob,column,0)
        perimeter=orient(area).exterior
        for a,b in zip(perimeter.coords,list(perimeter.coords)[1:]):
            a,b=vector(a),vector(b); length=np.linalg.norm(b-a)
            if length<.13:continue
            tangent=unit(b-a); middle=(a+b)*.5
            if wall_lo.distance(Point(middle))<.16: continue
            line=LineString([a,b]); usable=line.difference(south_return_opening(.72)) if side=='south' else line
            cornice.between(a,b,z3-.29,.30,.275,'cream')
            for part in list(usable.geoms) if hasattr(usable,'geoms') else [usable]:
                if part.geom_type!='LineString' or part.length<.10:continue
                u,v=map(vector,(part.coords[0],part.coords[-1])); size=part.length
                cornice.between(u,v,z2-.245,.22,.30,'cream')
                bs.between(u,v,z2-.04,.16,.083,'rib')
                if size>.60:
                    rails.between(u,v,z2+.977,.051,.051,'metal')
                    rails.between(u,v,z2+.40,.045,.046,'metal')
                    count=max(2,math.ceil(size/.76)); a_dir=unit(v-u)
                    for j in range(count): rails.cylinder(u+a_dir*(j+.5)*size/count,z2,.022,1.0,'metal',10)
        for place in cols:
            ceiling.cylinder(vector(place)+ports['public']['in']*.48,z2-.354,.17,.021,'fixture',20)
    project.add('353_porches_split_level_cornices',cornice,'trim',group,source=(DOOR,SITE),state='photo_estimated',walk='obstacle')
    project.add('353_porch_drip_edge_and_sign_fascia',bs,'trim',group,source=(DOOR,SITE),state='photo_estimated')
    project.add('353_porch_upper_guard_rails',rails,'railing',group,source=(DOOR,SITE,INF),walk='obstacle')
    project.add('353_porch_soffit_lights',ceiling,'equipment',group,source=(DOOR,INF))
    return south,east


def visible_side_stair(project, south):
    # The 2019 right-hand flight ends inside the 353 south gallery, beside the outer round column.
    z0,z1=project.levels['L1'],project.levels['L2']; p,direction,run=south_return_alignment(); cross=perp(direction)
    rise=z1-z0; count=21; stride=run/count
    stair,steel,side,landing=Geometry(),Geometry(),Geometry(),Geometry()
    for i in range(count):
        center=p+direction*(i+.5)*stride; top=z0+(i+1)*rise/count
        stair.box(center,top-.289,(1.41,stride+.002,.289),'stair',cross)
        stair.between(center-cross*.70,center+cross*.70,top-.035,.037,.035,'stone')
        for sign in (-1,1):
            pos=center+cross*sign*.669
            if i%3==0:steel.cylinder(pos,top+.31,.026,.65,'metal',12)
    end=p+direction*run
    for elevation,pos,h in ((z0,p-direction*.45,.35),(z1,end+direction*.45,.26)):
        landing.box(pos,elevation-h,(1.61,1.08,h),'terrace',cross)
    landing.box(p-direction*.55,z0-.61,(1.56,.98,.35),'stone',cross)
    for k in range(3):
        step_z=z0-.155*(k+1); t=1.10+k*.275
        landing.box(p-direction*t,12.045,(1.55,.276,step_z-12.045),'stair',cross)
    for sign in (-1,1):
        outer=sign*.721; thickness=.13
        sidepoly=[(p+cross*outer,z0-.37),(end+cross*outer,z1-.37),(end+cross*outer,z1+.34),(p+cross*outer,z0+.34)]
        vertices=[point_xyz(x+cross*sign*k*z,z0_) for z in (0,1) for x,z0_ in sidepoly for k in (thickness,)]
        side.new_points(vertices,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],'cream')
        first=point_xyz(p+cross*outer,z0+.94);last=point_xyz(end+cross*outer,z1+.94)
        steel.beam3(first,last,.051)
    project.add('south_visible_return_stair',stair,'stair','Porticoes_353',source=(DOOR,SITE,INF),state='photo_estimated',walk='support')
    project.add('south_return_stair_landings',landing,'floor','Porticoes_353',source=(DOOR,SITE,INF),walk='support')
    project.add('south_stair_solid_inclined_side_plates',side,'wall','Porticoes_353',source=(DOOR,SITE,INF),state='photo_estimated',walk='obstacle')
    project.add('south_return_handrails',steel,'railing','Porticoes_353',source=(DOOR,INF),walk='obstacle')
    project.layout['south_photo_stair']={'start_xyz':point_xyz(p,z0),'top_xyz':point_xyz(end,z1),'inference':'right-hand attached south gallery flight mapped against entrance photograph and southeast landing line'}


def display_terrain(project,ports,faces):
    _,frozen=frozen_lookup(project)
    footprint=project.forms['skirt_wall']; near357=project.forms['357_low_context']
    south,east=faces['south'],faces['east']
    paths=[MAIN_EXTERIOR,EAST_CONTEXT]
    grade_hints=[]
    for key,info in faces.items():
        if key=='south': buffer=5.9
        elif key=='east': buffer=3.8
        else: buffer=2.45
        p, out=info['p'],info['outward']; end=info['lip']+out*1.3
        lc=LineString([p,end]); mask=lc.buffer(info['span']*.5+.1,cap_style='flat')
        grade_hints.append((mask,buffer,info['ground']))
    roof=project.forms['south_portico'].union(project.forms['east_portico'])
    paths_area=unary_union([LineString(p).buffer(4.2,cap_style='round') for p in paths])
    region=footprint.union(roof).buffer(7.8,join_style='round').union(paths_area)
    region=region.difference(near357.buffer(.13))
    adjacent=[]
    for item in project.campus['nearby_buildings']:
        context=shape(item['shape']); region=region.difference(context.buffer(.40))
        adjacent.append(context)
    origins=[]; controls=[]
    tie_line=LineString(MAIN_EXTERIOR[:3])
    foot,d,_=south_return_alignment()
    grade_hints.append((LineString([foot-d*1.95,foot+d*.75]).buffer(1.02),1.75,12.066))

    def height(x,y):
        a=frozen(round(x,6),round(y,6)); b=a; point=Point(x,y)
        for mask,falloff,goal in grade_hints:
            distance=mask.distance(point)
            blend=cubic(1-distance/falloff)
            b+=blend*(goal-b)
        taper=cubic(region.boundary.distance(point)/2.1)
        approach=cubic((tie_line.distance(point)-.9)/2.3)
        return a+(b-a)*taper*approach

    def make_top(g,shape_,lift=0.,material='site', base=None):
        vertices=[]; tris=[]; ids={}; count=0
        step=.80; minx,miny,maxx,maxy=shape_.bounds
        for ix in range(math.floor(minx/step),math.ceil(maxx/step)):
            x=ix*step
            for iy in range(math.floor(miny/step),math.ceil(maxy/step)):
                y=iy*step
                cut=shape_.intersection(box(x,y,x+step,y+step))
                for pg in polygons(cut):
                    if pg.area<.00001:continue
                    for tri in shapely.constrained_delaunay_triangles(pg).geoms:
                        if tri.area<.000002:continue
                        face=[]; xy=list(orient(tri).exterior.coords)[:-1]
                        for px,py in xy:
                            key=(round(px,7),round(py,7))
                            if key not in ids:
                                ids[key]=len(vertices);z=(height(px,py) if base is None else base((px,py)))+lift
                                vertices.append((px,py,z))
                            face.append(ids[key]);
                        tris.append(face)
        g.new_points(vertices,tris,material)
        return vertices

    g=Geometry()
    samples=make_top(g,region)
    ob=project.add('353_local_terrain_display',g,'site','Site_353',source=(SITE,FROZEN,INF),walk='support')
    site_tree=generate_bvh(ob);project.site_object=ob
    report_bounds={'cut_m':0.,'fill_m':0.}
    for x,y,z in samples:
        delta=z-frozen(round(x,6),round(y,6))
        report_bounds['cut_m']=min(report_bounds['cut_m'],delta)
        report_bounds['fill_m']=max(report_bounds['fill_m'],delta)
    project.layout['local_terrain']={**report_bounds,'region_area_m2':region.area,
                                   'existing_surface_blend_m':2.1,'mesh_xy_cell_m':.80,
                                   'neighbor_357_context_polygon_omitted':True}
    wg=Geometry(); way=unary_union([LineString(MAIN_EXTERIOR).buffer(.82,cap_style='round'),LineString(EAST_CONTEXT).buffer(.74,cap_style='round')]).intersection(region).difference(footprint.buffer(.24))
    # Walk supports use the same sampled triangles; pavers sit just above the display terrain.
    make_top(wg,way,.025,'terrace',base=lambda pt:sample_bvh(site_tree,pt))
    pave=project.add('353_existing_footway_direction',wg,'site','Site_353',source=(SITE,FROZEN,INF),walk='support')
    way_tree=generate_bvh(pave)

    def z_at(xy):
        val=sample_bvh(site_tree,xy)
        hit=way_tree.ray_cast(__import__('mathutils').Vector((xy[0],xy[1],90)),__import__('mathutils').Vector((0,0,-1)),100)[0]
        return max(val,round(hit.z,6)) if hit is not None else val
    return z_at


def build_site(project,ports):
    south,east=(project.forms[k+'_portico'] for k in ('south','east'))
    portico_structure(project,south,east,ports)
    z=project.levels['L1']
    west=rect(portal_entry(ports['res_w'],-1.20),ports['res_w']['u'],1.62,2.32)
    side=rect(portal_entry(ports['res_s'],-1.13),ports['res_s']['u'],1.62,2.18)
    faces={
        'south':face_steps(project,'south',ports['public'],south,12.02,z,4,.31,18.25),
        'east':face_steps(project,'east',ports['east'],east,11.18,z,9,.27,1.72),
        'west_dorm':face_steps(project,'west_dorm',ports['res_w'],west,11.36,z,8,.27,1.44),
        'south_dorm':face_steps(project,'south_dorm',ports['res_s'],side,11.94,z,4,.285,1.47),
    }
    z_at=display_terrain(project,ports,faces)
    visible_side_stair(project,south)
    values=[('west_curve',(432.21,283.87)),('south_plaza',tuple(MAIN_EXTERIOR[-1])),('east_wall',(488.76,273.2)),
            ('north_footway',(452.0,298.21)),('east_357_endpoint',tuple(EAST_CONTEXT[-1]))]
    for key,xy in values:
        project.contacts.append({'id':key,'xyz':point_xyz(xy,z_at(xy))})
    for key,info in faces.items():
        project.contacts.append({'id':key+'_first_exterior_tread','xyz':info['path'][1]})
    return faces,z_at


def ground_path(points,z_at):
    p=[vector(v) for v in points];out=[]
    for a,b in zip(p,p[1:]):
        count=max(1,math.ceil(np.linalg.norm(b-a)/1.55))
        for j in range(count):
            q=a+(b-a)*j/count;out.append(point_xyz(q,z_at(q)))
    out.append(point_xyz(p[-1],z_at(p[-1]))); return out
