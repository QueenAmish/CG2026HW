"""Regrade the steep modeled sections of Songyuan Road and its western connection."""

from dataclasses import dataclass
import json

import numpy as np


REVISION = "R10-SONGYUAN-ROADS-R01"
GROUND_ID = "R10/SITE/GROUND"
EPS = .00007
SONGYUAN = [(139.899619951,329.140237825),(256.294352949,311.493214157),
            (285.426460571,306.589103287),(288.827688310,306.022169837),
            (351.419692507,296.038469286),(414.587334290,285.953289390)]
ACCESS = [(285.426460571,306.589103287),(360.728116905,353.197714060),
          (366.368382443,362.094299849),(368.923007631,386.674596537),
          (476.004480407,378.621264207)]

# These saved site bounds include the adjoining altered triangles, not only the buildings' outlines.
PROTECTED = {
    "同舟轩西侧与北墙脚": (323.44,352.60,362.80,385.91),
    "松涛园南弧阶梯": (374.,290.20,430.32,312.63),
    "善思堂主体与南入口": (191.,336.4,261.2,403.2),
    "松园湖水岸及亭台": (248.,327.9,305.9,392.6),
    "松涛园主体": (343.4,301.,460.8,366.),
}
STONE_IDS = {f"CAMPUS/PAVE/way/301016548/松园路/{i:03}" for i in (2,3,4)}
DRAIN_CONTACTS = {"R10.GARDEN.songtao.north.drain.1": (383.62,379.14),
                  "R10.GARDEN.songtao.north.drain.2": (431.18,376.66)}


@dataclass(frozen=True)
class Corridor:
    id: str
    osm: str
    points: list
    width: float
    range: tuple
    taper: tuple
    shoulder: float
    smooth_m: float
    center_limit: float
    limit: float


CORRIDORS = (
    Corridor("松园路","way/301016548",SONGYUAN,3.5,(100.,208.),(13.5,22.),5.60,7.2,.42,.72),
    Corridor("松涛园连接路西南段","way/301016530",ACCESS,4.25,(-1.,50.),(3.,15.),5.95,3.6,.33,.70),
    Corridor("松涛园连接路北段","way/301016530",ACCESS,4.25,(134.,190.),(10.,13.),6.10,4.3,.24,.65),
)


def ease(value):
    x = np.clip(value,0.,1.)
    return x*x*x * (10.+x*(-15.+6.*x))


def topography(obj):
    xyz, matrix = world_coordinates(obj)
    if obj.type!="MESH" or not np.allclose(matrix,np.eye(4),rtol=0,atol=1.e-8):
        raise ValueError("R10 连续地表须使用世界原点和米制单位。")
    data=obj.data
    data.calc_loop_triangles()
    if len(data.loop_triangles)!=len(data.polygons):
        raise ValueError("R10 连续地表存有非三角面。")
    faces=np.empty(len(data.loop_triangles)*3,dtype=np.int32)
    data.loop_triangles.foreach_get("vertices",faces)
    materials=np.empty(len(data.polygons),dtype=np.int32)
    data.polygons.foreach_get("material_index",materials)
    codes=np.empty(len(data.polygons),dtype=np.int32)
    data.attributes["source_surface_code"].data.foreach_get("value",codes)
    return xyz,faces.reshape(-1,3),materials,codes


def world_coordinates(obj):
    matrix = np.asarray(obj.matrix_world,dtype=float)
    points = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",points)
    return points.reshape((-1,3)) @ matrix[:3,:3].T + matrix[:3,3], matrix


def assign_world_z(obj, xyz, matrix, delta):
    moved = xyz.copy()
    moved[:,2] += delta
    local = (moved-matrix[:3,3]) @ np.linalg.inv(matrix[:3,:3]).T
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    obj.data.vertices.foreach_set("co",local.astype(np.float32).ravel())
    obj.data.update()


class Surface:
    def __init__(self, xyz, faces):
        from mathutils.bvhtree import BVHTree

        self.tree = BVHTree.FromPolygons(xyz.tolist(),faces.tolist(),all_triangles=True)
        self.floor = float(xyz[:,2].min()-2.)
        self.start = float(xyz[:,2].max()+2.)

    def heights(self, xy, strict=True):
        samples=np.full(len(xy),np.nan)
        for i,(x,y) in enumerate(xy):
            # A submillimetre nudge deals with exact edge rays in the saved float32 TIN.
            for dx,dy in ((0.,0.),(.00018,0.),(-.00018,0.),(0.,.00018),(0.,-.00018)):
                hit,_,_,_=self.tree.ray_cast((float(x+dx),float(y+dy),self.start),(0.,0.,-1.),self.start-self.floor)
                if hit is not None:
                    samples[i]=hit.z
                    break
        if strict and not np.isfinite(samples).all():
            bad=np.flatnonzero(~np.isfinite(samples))
            raise ValueError(f"R10 道路范围缺失承托 {len(bad)} 点，例 {xy[bad[0]].tolist()}")
        return samples


class Line:
    def __init__(self, points):
        self.points=np.asarray(points,dtype=float)
        vectors=np.diff(self.points,axis=0)
        self.length=np.linalg.norm(vectors,axis=1)
        self.tangents=vectors/self.length[:,None]
        self.normals=self.tangents[:,::-1]*[-1.,1.]
        self.chain=np.r_[0.,np.cumsum(self.length)]

    def xyz_at(self, station):
        i=np.clip(np.searchsorted(self.chain,station,side="right")-1,0,len(self.length)-1)
        return self.points[i]+(station-self.chain[i])[:,None]*self.tangents[i]

    def section(self, station):
        # Average the approach directions across the map nodes for transverse probes.
        tangents=self.xyz_at(station+.4)-self.xyz_at(station-.4)
        tangents/=np.linalg.norm(tangents,axis=1)[:,None]
        return self.xyz_at(station),tangents[:,::-1]*[-1.,1.]

    def project(self, xy):
        arms=xy[:,None]-self.points[None,:-1]
        along=np.einsum("ijk,jk->ij",arms,self.tangents)
        local=np.clip(along,0.,self.length)
        local[:,0]=np.minimum(self.length[0],along[:,0])
        local[:,-1]=np.maximum(0.,along[:,-1])
        errors=arms-local[...,None]*self.tangents
        closest=np.argmin(np.sum(errors*errors,axis=-1),axis=1)
        picked=np.arange(len(xy))
        signed=np.sum(errors[picked,closest]*self.normals[closest],axis=1)
        return self.chain[closest]+local[picked,closest],signed


def gaussian(y, sigma, step):
    radius=int(np.ceil(3.0*sigma/step))
    x=np.arange(-radius,radius+1)*step
    kernel=np.exp(-.5*(x/sigma)**2)
    return np.convolve(np.pad(y,radius,mode="edge"),kernel/kernel.sum(),mode="valid")


class RoadFit:
    def __init__(self, settings, existing):
        self.settings=settings
        self.line=Line(settings.points)
        self.half=settings.width*.5
        sample_start=max(-4.,settings.range[0]-13.)
        sample_end=min(self.line.chain[-1],settings.range[1]+15.)
        self.station=np.linspace(sample_start,sample_end,1+round((sample_end-sample_start)/.36))
        center,normal=self.line.section(self.station)
        offsets=np.array([-self.half,0.,self.half])
        points=center[:,None]+normal[:,None]*offsets[None,:,None]
        current=existing.heights(points.reshape(-1,2)).reshape((-1,3))
        self.right,self.mid,self.left=current.T
        step=float(self.station[1]-self.station[0])
        softened=gaussian(self.mid,settings.smooth_m,step)
        self.mid_target=self.mid+np.clip(softened-self.mid,-settings.center_limit,settings.center_limit)
        cross=gaussian((self.left-self.right)/settings.width,2.8,step)
        self.cross_target=np.clip(cross*.55,-.031,.031)

    def tie_branch(self, main):
        # Keep a single joined surface through the T. Spread the descent along the arm
        # so the raised outer half of the main road does not create a short second crest.
        a,t=main.line.project(self.line.xyz_at(np.array([0.])))
        h0=float(main.profile(a,t)[0])
        end=21.
        h1=float(np.interp(end,self.station,self.mid_target))
        g1=float(np.diff(np.interp([end-.75,end+.75],self.station,self.mid_target))[0]/1.5)
        fraction=np.clip(self.station/end,0.,1.)
        f2,f3=fraction*fraction,fraction*fraction*fraction
        approach=(2*f3-3*f2+1.)*h0+(-2*f3+3*f2)*h1+(f3-f2)*end*g1
        active=self.station<end
        self.mid_target[active]=approach[active]

    def profile(self, station, offset):
        center=np.interp(station,self.station,self.mid_target)
        grade=np.interp(station,self.station,self.cross_target)
        return center+grade*offset

    def candidate(self, xy, prior, anchor=None):
        spec=self.settings
        station,offset=self.line.project(xy)
        distance=np.abs(offset)
        start,end=spec.range
        up,down=spec.taper
        along=ease((station-start)/up)*ease((end-station)/down)
        shoulder=1.-ease((distance-self.half-.14)/(spec.shoulder-self.half-.14))
        weight=along*shoulder
        ids=np.flatnonzero(weight>1.e-9)
        change=np.zeros(len(xy))
        if not len(ids):
            return change,weight

        s,t=station[ids],offset[ids]
        target_offset=np.clip(t,-self.half,self.half)
        old_edge=np.where(t<0,np.interp(s,self.station,self.right),np.interp(s,self.station,self.left))
        edge=self.profile(s,target_offset)-old_edge
        target=self.profile(s,t)
        delta=target-prior[ids]
        # At the pavement edge blend the measured old transverse height into the earthen shoulder.
        edge_blend=ease((np.abs(t)-self.half)/.38)
        delta=(1.-edge_blend)*delta+edge_blend*edge

        if anchor is not None:
            src_station,src_offset=anchor.line.project(xy[ids])
            axis_station,axis_offset=anchor.line.project(self.line.xyz_at(s))
            across_main=anchor.profile(src_station,src_offset)-anchor.profile(axis_station,axis_offset)
            across_branch=target-self.profile(s,np.zeros_like(t))
            joint=(1.-ease((s-.65)/4.8))*(1.-edge_blend)
            delta+=joint*(across_main-across_branch)
            # The first transverse line belongs to the Songyuan pavement through the T.
            weight[ids]*=ease((np.abs(src_offset)-anchor.half+.72)/1.45)

        change[ids]=np.clip(delta,-spec.limit,spec.limit)
        return change,weight


def protected_weight(xy):
    mask=np.ones(len(xy))
    for x0,y0,x1,y1 in PROTECTED.values():
        dx=np.maximum.reduce([x0-xy[:,0],xy[:,0]-x1,np.zeros(len(xy))])
        dy=np.maximum.reduce([y0-xy[:,1],xy[:,1]-y1,np.zeros(len(xy))])
        mask=np.minimum(mask,ease(np.hypot(dx,dy)/1.35))
    return mask


def plan(xyz, faces, profiles, codes=None):
    xy,z=xyz[:,:2],xyz[:,2]
    candidates=[r.candidate(xy,z,profiles[0] if i==1 else None) for i,r in enumerate(profiles)]
    allowed=protected_weight(xy)
    if codes is not None:
        # The actual R10 lake volume is separate. Also pin its wet bank collar in the base TIN.
        protected_surface=np.unique(faces[np.isin(codes,[141,142,143])])
        allowed[protected_surface] = 0.
    original_tri=xy[faces]
    a,b=original_tri[:,1]-original_tri[:,0],original_tri[:,2]-original_tri[:,0]
    area=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    area_at_vertex=np.bincount(faces.ravel(),weights=np.repeat(area/3.,3),minlength=len(xyz))

    main,branch,north=(item[0] for item in candidates)
    a_main,a_branch,a_north=(item[1] for item in candidates)
    # The secondary arm takes over outside the main road and shares its local road plane at the junction.
    west=allowed*((1.-a_branch)*a_main*main + a_branch*branch)
    north=allowed*a_north*north
    west_basis=allowed*(1.-(1.-a_main)*(1.-a_branch))
    north_basis=allowed*a_north
    pieces=[]
    for component,basis in ((west,west_basis),(north,north_basis)):
        # Undo the small net bias of an asymmetric hillside while retaining the tied outer surface.
        balance=-float(component@area_at_vertex)/max(1.e-8,float(basis@area_at_vertex))
        balance=float(np.clip(balance,-.045,.045))
        component+=balance*basis
        component[np.abs(component)<EPS]=0.
        pieces.append((component,balance))
    if np.any((np.abs(pieces[0][0])>EPS)&(np.abs(pieces[1][0])>EPS)):
        raise ValueError("分开的北段与西南段发生叠改。")
    return pieces


def positive_volume(tri, change):
    above=[]
    for i,j in ((0,1),(1,2),(2,0)):
        a,b=change[i],change[j]
        if a>=0.:
            above.append((tri[i],a))
        if a*b<0.:
            above.append((tri[i]+(tri[j]-tri[i])*a/(a-b),0.))
    total=0.
    if len(above)>2:
        measure=above[0]
        for a,b in zip(above[1:-1],above[2:],strict=True):
            x,y=a[0]-measure[0],b[0]-measure[0]
            double=abs(x[0]*y[1]-x[1]*y[0])
            total+=double*(a[1]+b[1]+measure[1])/6.
    return total


def earthwork(xyz,faces,delta,balance):
    selected=np.abs(delta)>EPS
    active=faces[np.any(selected[faces],axis=1)]
    if not len(active):
        raise ValueError("R10 道路在选定范围内无实际调坡。")
    xy=xyz[active,:2]
    values=delta[active]
    a,b=xy[:,1]-xy[:,0],xy[:,2]-xy[:,0]
    area=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])*.5
    direct=area*values.mean(axis=1)
    above=(values>=0.).all(axis=1)
    mixed=~(above|(values<=0.).all(axis=1))
    fill=float(direct[above].sum()+sum(positive_volume(t,d) for t,d in zip(xy[mixed],values[mixed],strict=True)))
    extent=xy.reshape(-1,2)
    return {"vertices":int(selected.sum()),"triangles":len(active),"area_m2":float(area.sum()),
            "bounds_xy_m":[*extent.min(axis=0).tolist(),*extent.max(axis=0).tolist()],
            "fill_m3":fill,"cut_m3":float(fill-direct.sum()),"net_m3":float(direct.sum()),
            "max_fill_m":float(delta.max()),"max_cut_m":float(-delta.min()),"grade_bias_m":balance}


def sample_profile(road, old, new):
    settings=road.settings
    start,end=settings.range
    core=(max(0.,start),end)
    station=np.linspace(*core,1+int(np.ceil((core[1]-core[0])/.65)))
    center,normal=road.line.section(station)
    offsets=settings.width*np.array([-.50,-.38,0.,.38,.50])
    xy=center[:,None]+normal[:,None]*offsets[None,:,None]
    z0,z1=(surf.heights(xy.reshape((-1,2))).reshape((-1,5)) for surf in (old,new))
    report={"road":settings.id,"osm_id":settings.osm,"display_width_m":settings.width,
            "core_station_m":list(core),"probe_count":len(station)*len(offsets),"station_step_m":float(station[1]-station[0])}
    for label,record in (("before",z0),("after",z1)):
        cross=(record[:,3]-record[:,1])/(.76*settings.width)
        along=np.diff(record[:,2])/np.diff(station)
        report[label]={"cross_max_fraction":float(max(abs(cross))),"cross_p95_fraction":float(np.quantile(abs(cross),.95)),
                       "cross_edge_max_fraction":float(max(abs(record[:,4]-record[:,0]))/settings.width),
                       "longitudinal_max_fraction":float(max(abs(along))),
                       "longitudinal_p95_fraction":float(np.quantile(abs(along),.95)),
                       "center_start_m":float(record[0,2]),"center_end_m":float(record[-1,2])}
    report["field_order"]=["station_m","x_m","y_m","right_edge","right_audit","center","left_audit","left_edge"]
    report["profiles_before"]=np.column_stack([station,center,z0]).round(6).tolist()
    report["profiles_after"]=np.column_stack([station,center,z1]).round(6).tolist()
    return report


def in_bounds(xy, bounds):
    select=np.zeros(len(xy),dtype=bool)
    for x0,y0,x1,y1 in bounds:
        select|=(xy[:,0]>=x0)&(xy[:,0]<=x1)&(xy[:,1]>=y0)&(xy[:,1]<=y1)
    return select


def deltas_at(old, new, xy, bounds):
    selected=in_bounds(xy,bounds)
    delta=np.zeros(len(xy))
    if not selected.any():
        return delta
    old_z=old.heights(xy[selected])
    new_z=new.heights(xy[selected])
    delta[selected]=new_z-old_z
    delta[np.abs(delta)<EPS]=0.
    return delta


def limits(values):
    return {"minimum_delta_m":float(values.min()),"maximum_delta_m":float(values.max())}


def nearby_object(obj,bounds):
    from mathutils import Vector

    xy=np.asarray([obj.matrix_world@Vector(p) for p in obj.bound_box])[:,:2]
    a,b=xy.min(axis=0),xy.max(axis=0)
    return any(a[0]<=x1 and b[0]>=x0 and a[1]<=y1 and b[1]>=y0 for x0,y0,x1,y1 in bounds)


def follow_existing(scene, old, new, bounds):
    mesh_updates,plant_updates,details=[],[],[]
    for obj in scene.objects:
        part=str(obj.get("part_id",""))
        cid=str(obj.get("component_id",""))
        feature=obj.get("feature_id","")
        if obj.type=="EMPTY" and obj.parent is None and part.startswith(("R10-TREES","R10-UNDERSTORY","R10-BUFFER")):
            pos=np.array(obj.matrix_world.translation)
            increment=deltas_at(old,new,pos[:2].reshape((1,2)),bounds)[0]
            if abs(increment)>EPS:
                plant_updates.append((obj,float(increment),pos.tolist()))
            continue
        if obj.type!="MESH" or not (feature in STONE_IDS or cid.startswith("R10.GARDEN.road.") or
                                     cid.startswith("R10.GARDEN.plants.") or cid in DRAIN_CONTACTS):
            continue
        if not nearby_object(obj,bounds) and feature not in STONE_IDS and cid not in DRAIN_CONTACTS:
            continue
        xyz,matrix=world_coordinates(obj)
        identity=feature or cid
        if cid.startswith("R10.GARDEN.plants."):
            if len(xyz)%20:
                raise ValueError(f"无法识别既有草本闭合叶片的网格分段 {cid}")
            roots=xyz.reshape(-1,20,3)[:,1,:2]
            offsets=deltas_at(old,new,roots,bounds)
            change=np.repeat(offsets,20)
            kind="individual_existing_blade_root"
            touched=int(np.count_nonzero(offsets))
        elif cid in DRAIN_CONTACTS:
            xy=np.array([DRAIN_CONTACTS[cid]])
            change=np.full(len(xyz),deltas_at(old,new,xy,bounds)[0])
            kind="rigid_drain_at_reserved_foot"
            touched=int(np.count_nonzero(change))
        else:
            change=deltas_at(old,new,xyz[:,:2],bounds)
            kind="saved_paving_vertex" if feature in STONE_IDS else "kerb_vertex"
            touched=int(np.count_nonzero(change))
        row={"id":identity,"kind":kind,"movements":touched,**limits(change)}
        if feature in STONE_IDS:
            obj.data.calc_loop_triangles()
            indices=np.empty(len(obj.data.loop_triangles)*3,dtype=np.int32)
            obj.data.loop_triangles.foreach_get("vertices",indices)
            tri=indices.reshape(-1,3)
            a,b=xyz[tri[:,1]]-xyz[tri[:,0]],xyz[tri[:,2]]-xyz[tri[:,0]]
            top=(a[:,0]*b[:,1]-a[:,1]*b[:,0])>.0008
            top&=np.any(abs(change[tri])>EPS,axis=1)
            test=tri[top]
            if len(test):
                face=xyz[test].mean(axis=1)
                old_gap=face[:,2]-old.heights(face[:,:2])
                new_gap=face[:,2]+change[test].mean(axis=1)-new.heights(face[:,:2])
                difference=np.abs(old_gap-new_gap)
                if np.count_nonzero(difference>.025) or max(abs(new_gap))>.035:
                    raise ValueError(f"松园路原铺石高程与新承托差异过大 {feature} {max(difference):.4f} 米")
                row.update({"top_face_probes":len(test),"max_support_reveal_m":float(max(abs(new_gap))),
                            "max_reveal_change_m":float(max(difference))})
        details.append(row)
        if touched:
            mesh_updates.append((obj,xyz,matrix,change))
    if {r["id"] for r in details if r["kind"]=="saved_paving_vertex"}!=STONE_IDS:
        raise ValueError("R10 缺少松园路原铺石 002–004。")
    return mesh_updates,plant_updates,details


def summarize_network(before_after):
    geometry=[]
    for row in before_after:
        b,a=row["before"],row["after"]
        geometry.append((row["road"],b["cross_max_fraction"],a["cross_max_fraction"],
                         b["longitudinal_max_fraction"],a["longitudinal_max_fraction"]))
    return geometry


def refit(scene):
    """Mutate the already loaded R10 copy in memory and return a JSON-safe receipt."""
    from bpy import context

    ground=next((o for o in scene.objects if o.get("component_id")==GROUND_ID),None)
    if ground is None:
        raise ValueError("缺少 R10 连续地表。")
    if ground.get("road_refit_revision")==REVISION:
        return json.loads(scene["road_refit_summary"])
    xyz,faces,materials,codes=topography(ground)
    old=Surface(xyz,faces)
    profiles=[RoadFit(spec,old) for spec in CORRIDORS]
    profiles[1].tie_branch(profiles[0])
    pieces=plan(xyz,faces,profiles,codes)
    work={key:earthwork(xyz,faces,delta,bias) for key,(delta,bias) in zip(("松园路与西南岔口","连接路北段"),pieces,strict=True)}
    delta=pieces[0][0]+pieces[1][0]
    adjusted=xyz.copy()
    adjusted[:,2]=(xyz[:,2]+delta).astype(np.float32)
    bounds=[item["bounds_xy_m"] for item in work.values()]
    if np.count_nonzero(delta[in_bounds(xyz[:,:2],PROTECTED.values())]):
        raise ValueError("道路调坡影响保护地形。")
    new=Surface(adjusted,faces)
    network=[sample_profile(route,old,new) for route in profiles]
    for row in network:
        before,after=row["before"],row["after"]
        if (after["cross_max_fraction"]>before["cross_max_fraction"]*.65 or
            after["longitudinal_max_fraction"]>before["longitudinal_max_fraction"]+.012):
            raise ValueError(f"道路调坡未能达到横纵坡复核门槛 {row['road']}")
    meshes,plants,finish=follow_existing(scene,old,new,bounds)
    if max(abs(delta))>.79:
        raise ValueError("道路地表单点升降超出显示方案范围。")

    assign_world_z(ground,xyz,np.eye(4),adjusted[:,2]-xyz[:,2])
    for obj,points,matrix,change in meshes:
        assign_world_z(obj,points,matrix,change)
    for obj,difference,_ in plants:
        obj.location.z+=difference
        if "root_z_display" in obj:
            obj["root_z_display"]=float(obj["root_z_display"])+difference
        obj["r10_road_ground_shift_m"]=difference
    context.view_layer.update()
    actual,geometry,material_after,code_after=topography(ground)
    if (not np.array_equal(actual[:,:2],xyz[:,:2]) or not np.array_equal(geometry,faces) or
        not np.array_equal(material_after,materials) or not np.array_equal(code_after,codes)):
        raise ValueError("道路调坡改变了原地表 XY、三角面或材质来源索引。")
    moved_plants=[{"id":obj.get("component_id",obj.name),"xy_m":start[:2],"before_z_m":start[2],
                   "after_z_m":start[2]+shift,"delta_z_m":shift} for obj,shift,start in plants]
    result={"revision":REVISION,"ground":GROUND_ID,"coordinate_ref":"V01 EPSG:32649 local m / EGM2008 display",
            "measurement_status":"inferred_R10_display_grades","source_centerlines":["way/301016548","way/301016530"],
            "terrain_vertices":len(xyz),"terrain_triangles":len(faces),"terrain_xy_mesh_material_changes":0,
            "protected_areas_xy":PROTECTED,"protected_change_count":0,"earthwork":work,
            "estimated_outline_walks":network,"paving_and_garden":finish,"moved_tree_roots":moved_plants}
    ground["road_refit_revision"]=REVISION
    scene["road_refit_summary"]=json.dumps(result,ensure_ascii=False,allow_nan=False)
    return result
