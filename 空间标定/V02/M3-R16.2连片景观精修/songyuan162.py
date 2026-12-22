"""Second blind audit: the historic R10 edging was 0.65–0.95 m inside the R11 strip.
Fit a new reversible display position field to its real upper mesh, retaining all stone IDs."""
from project162 import *
import bpy,numpy as np,math
from mathutils import Vector,Euler
from mathutils.bvhtree import BVHTree
from site_support import world_vertices,triangles
from earth162 import create,assign,tidy
import duff162
ATTR="r162_laid_edge"
IDS=['R10.GARDEN.road.songyuan.west','R10.GARDEN.road.songyuan.east']
def around(s):
    by={key(o):o for o in s.objects if o.type=='MESH' and not o.hide_render}
    def tree(objects):
        t=np.concatenate([world_vertices(o)[triangles(o)] for o in objects]).reshape(-1,3)
        return BVHTree.FromPolygons(t.tolist(),np.arange(len(t)).reshape(-1,3).tolist(),all_triangles=True)
    way=tree([o for k,o in by.items() if k.startswith("松园路 · 石板")])
    site=tree([by['R11/SITE/GROUND/359-BASEMENT-CLIP']])
    def ground(q):
        hits=[]
        for t in [way,site]:
            v=t.ray_cast((q[0],q[1],22.),(0,0,-1),18.)[0]
            hits.append(v.z if v else -1.)
        return hits
    return by,ground
def apply(s):
    by,ground=around(s);rec={}
    for k in IDS:
        o=by[k];m=o.data
        old=world_vertices(o);v=old.reshape(-1,8,3).copy()
        centres=v[:,:,:2].mean(1);d=centres[-1]-centres[0];d/=np.linalg.norm(d)
        n=np.array([-d[1],d[0]])
        assert n[1]>.93
        sr=[];drop=[];cast=[]
        # Estimate outside edge of existing continuous stone pavement on a 5 mm transverse survey.
        for u,unit in enumerate(v):
            for it in (-1,1):
                pt=centres[u]+it*d*.290
                candidates=np.arange(.04,1.25,.005)
                z=np.array([ground(pt+n*x)[0] for x in candidates])
                good=candidates[z>0]
                assert len(good)>8
                sr.append(float(max(good)))
        station=((v[:,:,:2]-centres[0])@d).reshape(-1)
        axes=np.ravel(((centres-centres[0])@d)[:,None]+np.array([[-.290,.290]]))
        # Robust fit follows the edge, not isolated notches where a piece of mortar is missing.
        cf=np.polyfit(axes,sr,1)
        for _ in range(3):
            valid=np.abs(np.polyval(cf,axes)-sr)<.105
            cf=np.polyfit(axes[valid],np.array(sr)[valid],1)
        target_axis=np.polyval(cf,station)-.105
        # The northern edge has surveyed notches, the widest at the east start. Fit each
        # end to continuous bedding, and ease back after the cut rather than bridging grass.
        joint=np.linspace(axes[0],axes[-1],len(v)+1)
        allowed=np.polyval(cf,joint)-.105
        for j in range(len(v)):
            r=[]
            for t0 in np.linspace(joint[j]+.004,joint[j+1]-.004,12):
                pt=centres[0]+d*t0
                section=np.arange(.025,1.16,.008)
                occ=np.array([ground(pt+n*u)[0] for u in section])
                good=section[occ>0]
                if len(good):r.append(max(good)-.114)
            if r:
                allowed[j:j+2]=np.minimum(allowed[j:j+2],min(r))
        for j in range(len(joint)):
            allowed[j]=min(allowed+np.abs(joint-joint[j])*.31)
        shift=np.interp(station,joint,allowed)
        assert .235<=np.min(shift) and np.max(shift)<1.15
        moves=v.reshape(-1,3)
        moves[:,:2]+=n*shift[:,None]
        before=np.array([ground(w)for w in old])
        origin=np.max(before,axis=1)
        raised=(old[:,2]>origin+.007)
        assert np.count_nonzero(raised)==len(v)*4
        dest=np.array([max(ground(w)) for w in moves])
        assert np.min(dest)>0
        # z is evaluated at each vertex, allowing pieces to lean into the broad slope.
        for i,unit in enumerate(v):
            r=slice(i*8,(i+1)*8);cap=raised[r]
            xy=unit[:,:2];samples=np.vstack([xy[cap],xy[cap].mean(0),.5*(xy[cap]+np.roll(xy[cap],1,axis=0))])
            h=np.array([max(ground(w)) for w in samples]);co=np.c_[samples-xy.mean(0),np.ones(len(h))]
            beta=np.linalg.lstsq(co,h,rcond=None)[0];beta[-1]+=float(np.max(h-co@beta))+.0046
            new=np.c_[xy-xy.mean(0),np.ones(8)]@beta
            unit[:,2]=np.where(cap,new,dest[r]-.034)
        inv=np.array(o.matrix_world.inverted());target=moves@inv[:3,:3].T+inv[:3,3]
        a=m.attributes.new(ATTR,'FLOAT_VECTOR','POINT');a.data.foreach_set('vector',np.ascontiguousarray(target,'f').ravel());m.update()
        g=bpy.data.node_groups.new("R16.2 · 松园路压边复位 "+k.split(".")[-1],"GeometryNodeTree")
        for io in ("INPUT","OUTPUT"):g.interface.new_socket(name="Geometry",in_out=io,socket_type='NodeSocketGeometry')
        src=create(g,'NodeGroupInput');out=create(g,'NodeGroupOutput')
        lift=create(g,"GeometryNodeSetPosition");attr=create(g,'GeometryNodeInputNamedAttribute')
        attr.data_type='FLOAT_VECTOR';attr.inputs['Name'].default_value=ATTR
        assign(g,lift.inputs['Geometry'],src.outputs[0]);assign(g,lift.inputs['Position'],attr.outputs['Attribute'])
        assign(g,out.inputs[0],lift.outputs['Geometry']);tidy(g)
        mod=o.modifiers.new('R16.2 · 对齐松园路实铺（关闭可回读原位）','NODES');mod.node_group=g
        o['r162_display_revision']="R162-VERGE-02"
        o['r162_ground_role']="display edging, actual R11 top footprint, height inferred"
        rec[k]=dict(pieces=len(v),edge_pair_count=len(sr),offset_control=sr,fit=cf,
             shift_m=[min(shift),max(shift)],old_reveal=[min((old[:,2]-origin)[raised]),max((old[:,2]-origin)[raised])])
    s.view_layers[0].update()
    return rec
def release(s):
    by,ground=around(s);deps=bpy.context.evaluated_depsgraph_get();response={}
    for k in IDS:
        o=by[k];ev=o.evaluated_get(deps)
        original=world_vertices(o);verts=world_vertices(ev)
        assert verts.shape==original.shape
        corrected=np.asarray([tuple(o.matrix_world@p.vector) for p in o.data.attributes[ATTR].data])
        error=np.linalg.norm(verts-corrected,axis=1)
        assert max(error)<.00012
        v=verts.reshape(-1,8,3);probe=[]
        for unit in v:
            delta=np.array([q[2]-max(ground(q)) for q in unit]);hi=unit[delta>0]
            assert len(hi)==4 and delta.min()<-.01,(delta,k)
            local=[]
            for pt in np.vstack([hi,.5*(hi+np.roll(hi,1,axis=0)),hi.mean(0)]):
                p,q=ground(pt);local.append([*pt,p,q,pt[2]-max(p,q)])
            probe.extend(local)
        diff=np.array(probe)[:,-1];sample=np.array(probe)
        response[k]=dict(samples=len(probe),minimum=float(min(diff)),maximum=float(max(diff)),lateral_position_error=float(max(error)),within_pavement=int(sum(sample[:,3]>0)))
        print(k,response[k],flush=True)
        assert min(diff)>-.001 and max(diff)<.027,(k,min(diff),max(diff))
        assert response[k]["within_pavement"]>=int(.977*len(probe))
    return response

def terrain(s):
    # With distance, only leaf height should fade on rectangular turf cells.
    # Scaling their footprints opened grid-aligned borders in the blind uphill view.
    changed=[]
    for g in bpy.data.node_groups:
        if not (g.name.startswith('R16.2 · S') and '连续地被' in g.name):continue
        for v in g.nodes:
            if v.bl_idname!='ShaderNodeCombineXYZ':continue
            for pin in (v.inputs[0],v.inputs[1]):
                for e in list(pin.links):g.links.remove(e)
                pin.default_value=1.
        changed.append(g.name)
    assert len(changed)>=4,changed
    # Capture the habitat projection for the complete campus turf subset, independent of the camera.
    q=bpy.data.node_groups['R162 · 红褐土、腐叶、苔与草底'];b=next(t for t in q.nodes if t.type=='BSDF_PRINCIPLED')
    raw=b.inputs['Base Color'].links[0].from_socket
    hab=next(t for t in q.nodes if t.type=='GROUP' and t.node_tree.name=='R162 · 林荫土壤与草叶共用')
    from earth162 import rv,mix,clamp,scale,times,inv,noise,pos,fade,tint
    # The leaf mat and the grass substrate already share the exact habitat colour.
    # Lower excessive light returned through patch gaps at dry and shaded sites.
    cool=scale(q,hab.outputs[0],rv(q,noise(q,pos(q),24.,4.),.62,.195))
    weight=times(q,inv(q,hab.outputs[1]),rv(q,hab.outputs[3],.09,.32))
    assign(q,b.inputs['Base Color'],mix(q,weight,raw,cool));tidy(q)
    return changed
