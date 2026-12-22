from center195 import *
from probe19 import *
from ground195 import height
def extra(s,record,h,obs,wr):
    from fields195 import export
    sub={}
    assigned=[o for o in s.objects if o.get('r195_unit') and o.get('r195_revision')]
    uid=[key(o)for o in assigned]
    assert len(set(uid))==len(uid)
    sub['components']=len(assigned);sub['rooms']=sorted(set(o['room_id']for o in assigned if o.get('room_id')))
    sub['lamp_controls']=[]
    ls=[o for o in s.objects if o.type=='LIGHT' and o.get('r195_unit')]
    for factor in [1.,0.,.4,1.]:
        s['室内灯光']=factor;s.update_tag();s.frame_set(s.frame_current);s.view_layers[0].update()
        x=[abs(o.data.energy-o['rated_preview_W']*float(o['active_day'])*factor) for o in ls]
        sub['lamp_controls'].append(dict(value=factor,peak_watt_error=max(x),on=sum(o.data.energy>.0001 for o in ls),off=sum(o.data.energy<.0001 for o in ls)))
    sub['court']=[]
    for o in assigned:
        if o.get('surface194')!='apron':continue
        n=pid(o);m=o.data;V=xyz(o);mapper=frames[n]
        get=height(s,h,n);surface_area=0;gaps=[];bad=[];where=[]
        for f in m.polygons:
            if f.normal.z<.7:continue
            p=V[list(f.vertices)].mean(0);x,y,z=mapper.inv(p);g=z-get(x,y)
            surface_area+=f.area;gaps.append(g)
            if g<0 or g>.03:bad.append([*p,g])
        sub['court'].append(dict(mesh=key(o),area=surface_area,samples=len(gaps),low=min(gaps),high=max(gaps),outside=len(bad),examples=bad[:9]))
    sub['bicycles']=[]
    for r in read(VPATH/'护养院停放点.json'):
        o=obs[r['component']];v=xyz(o);rows=[]
        for p in r['feet']+[r['stance']]:
            lo=v[np.linalg.norm(v[:,:2]-p[:2],axis=1)<.046]
            q=lo[lo[:,2].argmin()];z=h.hit(*q[:2],p[2]+.17,p[2]-.29,only=['soil'])[0]
            rows.append([*q,q[2]-z])
        sub['bicycles'].append(rows)
    sub['supports']=[]
    sub['partition_gaps_m']=[]
    for n,title,start,ext,edge,sgn in [(91,'305北窗','R194/091/','翼间墙1',6.4515,1),(91,'305南门','R194/091/','翼间墙1',6.171,-1),(89,'304南窗','R194/089/',' · 廊墙-1',-2.0675,-1)]:
        for j in ['L1','L2']:
            ob=obs[start+j+ext];v=frames[n].inv(xyz(ob))
            if n==91:wall=v[v[:,0]>5.7]
            else:wall=v[(v[:,1]<-2)&(abs(v[:,0]+1.91)<.08)]
            assert len(wall)
            a=float(wall[:,0].min());b=float(wall[:,0].max())
            gap=edge-b if sgn==1 else a-edge
            assert gap>.02,(title,j,gap)
            sub['partition_gaps_m'].append(dict(name=title,level=j,wall_min=a,wall_max=b,side_of_rough_opening=edge,margin=gap))
    for o in assigned:
        if o.type!='MESH' or not o.get('room_id') or o.get('role')not in ['furniture','equipment']:continue
        p=xyz(o);z=p[:,2].min();base=p[p[:,2]<=z+.002]
        leveldiff=min(abs(z-row['floor_z_m'])for row in data(pid(o))['levels'])
        sub['supports'].append([key(o),len(base),leveldiff])
    sub['footway_checks']=[]
    for name,n,pts in [('279门前',80,[(11.473,v) for v in np.arange(20.6,15.38,-.061)]),('277门前',124,[(21.821,v)for v in np.arange(19.67,13.58,-.059)])]:
        frame=frames[n];e=next(o for o in assigned if o.get('surface194')and pid(o)==n)
        tree=BVHTree.FromObject(e,bpy.context.evaluated_depsgraph_get())
        misses=0;peak=0
        for gap in [0.,.65,-.65]:
            levels=[]
            for x,y in pts:
                x1,y1=frame.xy(x+gap,y);p=tree.ray_cast(Vector((x1,y1,23)),Vector((0,0,-1)),6)[0]
                if p is None:misses+=1
                else:levels.append(p.z)
            peak=max(peak,float(np.max(np.abs(np.diff(levels)))))
        sub['footway_checks'].append([name,len(pts)*3,misses,peak])
    export(s,'saved')
    record['details']=sub;wr('新增构件回读',sub)
    note('readback',sub['lamp_controls'],[(a['samples'],a['outside'],a['low'],a['high'])for a in sub['court']],sub['footway_checks'])
VPATH=V
