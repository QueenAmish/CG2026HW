"""Reposition the earlier authored Blackstone Lodge survey model onto building 306."""

from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
import numpy as np


ROOT=Path(__file__).resolve().parent
BUNDLED_SOURCE=ROOT/'306原网格输入'
ORIGINAL=BUNDLED_SOURCE if (BUNDLED_SOURCE/'model.blend').is_file() else ROOT.parent.parent/'批次01'/'000091_黑石屋'
SITE_INPUT='site115.npz'
NORTH_X=-5.88
WEST_Y=-1.0
WEST_FOOT=-12.0
WEST_TOP=-9.31
NORTH_FOOT=12.46
NORTH_TOP=11.00
NORTH_LANDING_OLD=21.344
OLD_BASE_COLUMNS={'BS-W-entry-stairs','BS-N-entry-stairs','BS-W-entry-parapets'}
MATERIAL_NAMES={'alt':'brick_accent','frame':'window_frame','tile':'roof_tile','ridge':'roof_ridge',
                'lining':'plaster_lining','walk':'site_path','site':'site_soil','stone_light':'stone_tread',
                'stone_dark':'stone_base','glass_mid':'glass_transom_mid','glass_light':'glass_transom_light',
                'post':'painted_timber','panelling':'wood_panelling','edge':'site_edge'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


class Frame:
    def __init__(self, input_data, old_site):
        ring=np.asarray(input_data['frozen_plan']['coordinates'][0][:-1])
        east=ring[1]-ring[0]
        self.u=east/np.linalg.norm(east)
        self.v=np.array([-self.u[1],self.u[0]])
        self.origin=ring.mean(axis=0)-self.v*.95
        self.site=np.load(ROOT/SITE_INPUT)
        a,b,c=np.moveaxis(self.site['tri'].astype(float),1,0)
        self.a=a
        self.by=b-a
        self.cy=c-a
        det=self.by[:,0]*self.cy[:,1]-self.by[:,1]*self.cy[:,0]
        self.valid=np.abs(det)>1.e-9
        self.det=np.where(self.valid,det,1.)
        self.west_z=self.surface(WEST_FOOT,WEST_Y)
        self.north_z=self.surface(NORTH_FOOT,NORTH_X,'y')
        self.offset=self.west_z-old_site['west_stair_foot_z']
        self.f1=21.868036571+self.offset
        self.north_landing=NORTH_LANDING_OLD+self.offset
        old=old_site['transformation']
        self.old_matrix=self.to_matrix(old['translation'],old['u'],old['v'],0)
        self.rotation=self.to_matrix(self.origin,self.u,self.v,self.offset)@self.old_matrix.inverted()

    @staticmethod
    def to_matrix(origin,u,v,z):
        return Matrix(((u[0],v[0],0,origin[0]),(u[1],v[1],0,origin[1]),(0,0,1,z),(0,0,0,1)))

    def world(self, point):
        x,y,z=point
        xx,yy=self.origin+x*self.u+y*self.v
        return float(xx),float(yy),float(z)

    def surface(self,s,cross,axis='x'):
        x,y=(s,cross) if axis=='x' else (cross,s)
        p=np.asarray(self.world((x,y,0)))[:2]
        dx,dy=(p-self.a[:,:2]).T
        u=(dx*self.cy[:,1]-dy*self.cy[:,0])/self.det
        v=(self.by[:,0]*dy-self.by[:,1]*dx)/self.det
        valid=self.valid&(u>=-1.e-7)&(v>=-1.e-7)&(u+v<=1.0000001)
        if not np.any(valid):
            raise ValueError(f'No source contact at {x,y}')
        z=self.a[:,2]+u*self.by[:,2]+v*self.cy[:,2]
        return float(z[valid].max())


class SiteMesh:
    def __init__(self):
        self.vertices=[]
        self.faces=[]
        self.finish=[]

    def add(self, verts, faces, finish):
        n=len(self.vertices)
        self.vertices.extend(verts)
        self.faces.extend(tuple(i+n for i in face) for face in faces)
        self.finish.extend([finish]*len(faces))

    def profile(self,coord,cross,axis,finish):
        n=len(coord)
        def xyz(s,t,z):
            return (s,t,z) if axis=='x' else (t,s,z)
        self.add([xyz(s,t,z) for t in cross for s,z in coord],
                 [tuple(range(n-1,-1,-1)),tuple(range(n,2*n)),
                  *((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))], finish)

    def block(self,x0,x1,y0,y1,z0,z1,finish):
        self.profile([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],(y0,y1),'x',finish)


def emit(frame,campus,collection,mesh,code,name,role,state,source,walk=''):
    import bmesh
    data=bpy.data.meshes.new(name)
    data.from_pydata([frame.world(p) for p in mesh.vertices],[],mesh.faces)
    materials=list(dict.fromkeys(mesh.finish))
    neutral={'stone_tread':(.735,.737,.723),'stone':(.67,.67,.657),'stone_base':(.594,.596,.584),
             'brick':(.81,.803,.788),'site_path':(.716,.719,.692),'site_soil':(.759,.776,.739)}
    for key in materials:
        material=bpy.data.materials.get(key)
        if material is None:
            material=bpy.data.materials.new(key)
            material.diffuse_color=(*neutral[key],1)
        data.materials.append(material)
    for poly,finish in zip(data.polygons,mesh.finish):
        poly.material_index=materials.index(finish)
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    obj=bpy.data.objects.new(name,data)
    collection.objects.link(obj)
    for field in ('part_id','entity_id','geometry_revision'):
        obj[field]=campus[field]
    obj['component_id']=code
    obj['role']=role
    obj['evidence_state']=state
    obj['source_ids_json']=json.dumps(source)
    obj['model_level']=''
    obj['component_group']=collection.name
    if walk:
        obj['walk_role']=walk
    return obj


def shaped_flight(foot,top,level,target,n,cross,belt,axis):
    buffer=SiteMesh()
    direction=(top-foot)/abs(top-foot)
    run=(top-foot)/n
    rise=(target-level)/n
    base=level-.30
    profile=[(foot,base),(foot,level+rise)]
    samples=[]
    for k in range(n):
        outer=foot+k*run
        inner=outer+run
        height=level+(k+1)*rise
        if k:
            profile.append((outer,height))
        profile.append((inner,height))
        step_mid=(outer+inner)*.5
        samples.append((step_mid,cross,height) if axis=='x' else (cross,step_mid,height))
        lip=outer-direction*.016
        buffer.profile([(lip,height-.031),(outer+direction*.072,height-.031),
                        (outer+direction*.072,height-.006),(lip,height-.006)],belt,axis,'stone_tread')
    profile.append((top,base))
    buffer.profile(profile,belt,axis,'stone_tread')
    return buffer,samples,run,rise


def route_strip(frame,stations,axis,center,half,foot,foot_z):
    buffer=SiteMesh()
    samples=[]
    for i,s in enumerate(stations):
        points=[]
        for cross in (center-half,center,center+half):
            true=frame.surface(s,cross,axis)+.004
            near=max(0,1-abs(s-foot)/.36)
            z=(1-near)*true+near*(foot_z+.004)
            points.append((s,cross,z) if axis=='x' else (cross,s,z))
        buffer.vertices.extend(points)
        samples.append(points[1])
        j=(i-1)*3
        if i:
            buffer.faces.extend([(j,j+1,j+4),(j,j+4,j+3),(j+1,j+2,j+5),(j+1,j+5,j+4)])
            buffer.finish.extend(['site_path']*4)
    return buffer,samples


def ground_strip(frame,ring):
    support=SiteMesh()
    contacts=[]
    ring=np.asarray(ring[:-1],dtype=float)
    signed=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,np.roll(ring,-1,axis=0)))
    for index,(a,b) in enumerate(zip(ring,np.roll(ring,-1,axis=0))):
        diff=b-a
        length=np.linalg.norm(diff)
        unit=diff/length
        normal=np.array([unit[1],-unit[0]])*np.sign(signed)
        steps=max(2,int(length/.55))
        rows=np.linspace(a,b,steps+1)
        for p,q in zip(rows,rows[1:]):
            mid=(p+q)/2
            if (abs(mid[0]+8.6)<.05 and abs(mid[1]-WEST_Y)<1.51) or (abs(mid[1]-10)<.05 and abs(mid[0]-NORTH_X)<1.48):
                continue
            quad=[]
            for x,y in [p+.04*normal,q+.04*normal,q+.36*normal,p+.36*normal]:
                quad.append((x,y,frame.surface(x,y)+.002))
            support.add(quad,[(0,1,2),(0,2,3)],'site_soil')
            x,y=mid+.20*normal
            if len(contacts)<50:
                contacts.append({'id':f'wall-{index:02d}-{len(contacts):02d}','xyz':frame.world((x,y,frame.surface(x,y)+.002))})
    return support,contacts


def site_elements(frame,campus,root,old_site):
    entrances=bpy.data.collections.new('306 Entrance masonry')
    ground=bpy.data.collections.new('306 Site verification')
    root.children.link(entrances)
    root.children.link(ground)
    proof=('BS-WEST-STEPS','BS-WGB-W','115-SITE')
    west,west_points,run,rise=shaped_flight(WEST_FOOT,WEST_TOP,frame.west_z,frame.f1,8, WEST_Y,(-2.325,.325),'x')
    west.block(WEST_TOP,-8.03,-2.31,.31,frame.west_z-.266,frame.f1,'stone_tread')
    emit(frame,campus,entrances,west,'BS-W-entry-stairs','306 west gate / eight granite treads', 'stair','photo_estimated',proof,'support')
    west_wall=SiteMesh()
    for y in (-2.60,.60):
        west_wall.profile([(-11.94,frame.west_z-.27),(-9.34,frame.west_z-.27),(-9.34,frame.f1+.15),
                           (-11.94,frame.west_z+.43)],(y-.23,y+.23),'x','stone')
        west_wall.block(-9.37,-8.60,y-.23,y+.23,frame.west_z-.27,frame.f1+.423,'brick')
        west_wall.block(-9.40,-8.57,y-.26,y+.26,frame.f1+.423,frame.f1+.507,'stone_tread')
        west_wall.block(-11.96,-11.62,y-.246,y+.246,frame.west_z-.072,frame.west_z+.463,'stone_tread')
    emit(frame,campus,entrances,west_wall,'BS-W-entry-parapets','306 west gate / stone bases and parapets','parapet','photo_estimated',proof,'obstacle')
    w_path,w_ground=route_strip(frame,np.linspace(-17.56,WEST_FOOT-.039,21),'x',WEST_Y,1.36,WEST_FOOT,frame.west_z)
    emit(frame,campus,ground,w_path,'BS-W-path','306 west approach / sampled grade','site','inferred',('115-SITE','BS-COMMONS-W'),'support')

    north,north_points,nrun,nrise=shaped_flight(NORTH_FOOT,NORTH_TOP,frame.north_z,frame.north_landing,6,
                                               NORTH_X,(NORTH_X-1.22,NORTH_X+1.22),'y')
    north.block(NORTH_X-1.23,NORTH_X+1.23,9.84,NORTH_TOP,frame.north_z-.26,frame.north_landing,'stone_tread')
    # The brick canopy bases sit just beyond the clear stair width.
    for x in (NORTH_X-1.092,NORTH_X+1.092):
        north.block(x-.260,x+.26,10.44,10.974,frame.north_landing-.23,frame.north_landing,'stone_base')
    emit(frame,campus,entrances,north,'BS-N-entry-stairs','306 north gate / six treads and canopy footing','stair','inferred',('115-SITE','BS-WGB-N'),'support')
    n_path,n_ground=route_strip(frame,np.linspace(13.43,NORTH_FOOT+.035,11),'y',NORTH_X,1.31,NORTH_FOOT,frame.north_z)
    emit(frame,campus,ground,n_path,'BS-N-path','306 north short approach / footway contact','site','inferred',('115-SITE','BS-ROADS21'),'support')

    support,contacts=ground_strip(frame,old_site['building_outer_ring'])
    emit(frame,campus,ground,support,'BS-site','306 perimeter / narrow sampled support','site','measured',('115-SITE',),'support')
    contacts.extend([{'id':'west-stair-toe','xyz':frame.world(w_ground[-1])},
                     {'id':'north-stair-toe','xyz':frame.world(n_ground[-1])}])
    return w_ground[1:]+west_points,n_ground[1:]+north_points,contacts,{'west_n':8,'west_going_m':run,'west_riser_m':rise,
                                                                'north_n':6,'north_going_m':abs(nrun),'north_riser_m':nrise}


def blackstone_geometry(frame,campus):
    with bpy.data.libraries.load(str(ORIGINAL/'model.blend'),link=False) as (source,target):
        target.collections=['Campus_Model']
    root=target.collections[0]
    if not root:
        raise ValueError('Blackstone reference has no Campus_Model')
    bpy.context.scene.collection.children.link(root)
    keep=[]
    for obj in list(root.all_objects):
        if obj.get('role')=='site' or obj.get('component_id') in OLD_BASE_COLUMNS:
            bpy.data.objects.remove(obj,do_unlink=True)
        else:
            keep.append((obj,obj.matrix_world.copy()))
    for obj,matrix in keep:
        obj.matrix_world=frame.rotation@matrix
        obj['legacy_part_id']=obj.get('part_id','')
        for field in ('part_id','entity_id','geometry_revision'):
            obj[field]=campus[field]
    for mat in bpy.data.materials:
        if mat.name.startswith('BS / '):
            key=mat.name.removeprefix('BS / ')
            mat.name=MATERIAL_NAMES.get(key,key)
    return root


def evidence(campus,old_model,frame,old_site,stair_data):
    old=read(ORIGINAL/'evidence.json')
    sources=old['records']+[
        {'id':'115-MAP','state':'documented','source':'2026 校园地图，校方无线覆盖与总务处登记',
         'url':'https://inc.sysu.edu.cn/article/481','crosscheck_url':'https://zwc.sysu.edu.cn/article/660',
         'records':'西侧图斑为 306 黑石屋，东侧为 305 希伦高屋；北靠支校道。'},
        {'id':'115-SITE','state':'measured','source':'R19.3实际场地保存网格','file':SITE_INPUT,
         'records':'顶点来自校园场景工程回读。只在两段入口及墙脚窄带使用采样。'},
        {'id':'115-TRANSFER','state':'inferred','source':'早期同一建筑的手工白模由登记旧址转到 306 位置',
         'file':'../../批次01/000091_黑石屋/model.blend','sha256':sha256((ORIGINAL/'model.blend').read_bytes()).hexdigest()},
    ]
    write(ROOT/'evidence.json',{'part_id':campus['part_id'],'entity_id':campus['entity_id'],
                               'geometry_revision':campus['geometry_revision'],'name':'黑石屋','campus_building_number':'306',
                               'records':sources,'source_model_part_id':old_model['part_id']})
    data={'source_model':sources[-1]['file'],'source_model_sha256':sources[-1]['sha256'],
          'old_local_axes':old_site['transformation'],'new_local_axes':{'translation':frame.origin.tolist(),'u':frame.u.tolist(),'v':frame.v.tolist()},
          'world_reorientation':[[float(x) for x in row] for row in frame.rotation],
          'vertical_offset_m':frame.offset,'new_site_sha256':sha256((ROOT/SITE_INPUT).read_bytes()).hexdigest(),
          'site_decision':'为北门向校路的石阶留净空，候选建筑原点相对冻结轮廓中心向楼体南轴移 0.95 m。',
          'entry_geometry':stair_data,'frozen_geometry_revision':campus['geometry_revision']}
    write(ROOT/'坐标转换与入口.json',data)


def create():
    campus=read(ROOT/'campus_input.json')
    old_model=read(ORIGINAL/'model.json')
    with gzip.open(ORIGINAL/'site_model_input.json.gz','rt',encoding='utf-8') as stream:
        old_site=json.load(stream)
    frame=Frame(campus,old_site)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.name='306 / Blackstone Lodge / R19.4'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene['project_crs']='EPSG:32649'
    scene['world_origin_json']=json.dumps(campus['coordinates']['origin_v01'])
    scene['vertical_datum']='EGM2008 display'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.view_settings.view_transform='Standard'
    shade=scene.display.shading
    shade.light='STUDIO'
    shade.studio_light='paint.sl'
    shade.show_cavity=True
    shade.cavity_type='BOTH'
    shade.show_shadows=True
    shade.color_type='MATERIAL'
    shade.background_type='WORLD'
    shade.shadow_intensity=.43
    if scene.world is None:
        scene.world=bpy.data.worlds.new('Neutral background')
    scene.world.color=(.82,.843,.866)
    root=blackstone_geometry(frame,campus)
    west,north,contacts,stair_data=site_elements(frame,campus,root,old_site)
    bpy.context.view_layer.update()
    model=deepcopy(old_model)
    model.pop('geometry_comparison',None)
    for key in ('part_id','entity_id','geometry_revision'):
        model[key]=campus[key]
    model.update({'name':'黑石屋','campus_building_number':'306','scene':scene.name,
                  'display_geometry_revision':'115-R194-306-registered-L','site_contacts':contacts,
                  'terrain_surface_note':'仅保留原场地三角网的窄幅可复验接触支承，踏步与石栏可分件。'})
    for level in model['levels']:
        level['floor_z_m']+=frame.offset
    for route in model['paths']:
        points=[tuple(frame.rotation@Vector(p)) for p in route['points']]
        if route['id']=='west_entry_reception':
            points=[*(frame.world(p) for p in west),*points[9:]]
        elif route['id']=='north_entry':
            points=[*(frame.world(p) for p in north),*points[5:]]
        route['points']=points
    components={obj.get('component_id'):obj for obj in root.all_objects}
    for anchor in model['control_points']:
        code=anchor['component_id']
        if code in OLD_BASE_COLUMNS:
            obj=components[code]
            anchor['expected_xyz']=list(obj.matrix_world@obj.data.vertices[anchor['vertex_index']].co)
        else:
            anchor['expected_xyz']=list(frame.rotation@Vector(anchor['expected_xyz']))
    model['primary_entry']={'orientation':'west-northwest','threshold_xyz':frame.world((-8.60,WEST_Y,frame.f1)),
                            'outer_stair_toe_xyz':frame.world((WEST_FOOT,WEST_Y,frame.west_z)),
                            'axis_xy':(-frame.u).tolist(),'site_collection':'306 Site verification'}
    model['secondary_entry']={'orientation':'north-northeast','threshold_xyz':frame.world((NORTH_X,10,frame.north_landing)),
                              'outer_stair_toe_xyz':frame.world((NORTH_X,NORTH_FOOT,frame.north_z)),'axis_xy':frame.v.tolist()}
    model['wall_outline_world']=[frame.world((x,y,frame.west_z)) for x,y in old_site['building_outer_ring']]
    basement=[(-8.595,-9.956),(-.435,-9.956),(-.435,-2.78),(-1.94,-2.78),(-1.94,-2.58),
              (-3.44,-2.58),(-3.44,-2.78),(-8.595,-2.78),(-8.595,-9.956)]
    model['terrain_void_world']=[list(frame.world((x,y,0)))[:2] for x,y in basement]
    model['review_frame']={'origin':frame.origin.tolist(),'u':frame.u.tolist(),'v':frame.v.tolist(),'level_adjustment_m':frame.offset}
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                region=area.spaces.active.region_3d
                region.view_location=frame.world((-1.,.4,25.2))
                region.view_rotation=Vector((-.83,-.43,.34)).to_track_quat('Z','Y')
                region.view_distance=35.
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'model.blend'),compress=True)
    write(ROOT/'model.json',model)
    evidence(campus,old_model,frame,old_site,stair_data)
    print(json.dumps({'components':len(components),'rooms':len(model['rooms']),'primary_entry':model['primary_entry'],
                      'secondary_entry':model['secondary_entry'],'terrain_void_world':model['terrain_void_world']},ensure_ascii=False))


if __name__=='__main__':
    create()
