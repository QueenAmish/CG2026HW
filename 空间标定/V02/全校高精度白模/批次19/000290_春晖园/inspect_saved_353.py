"""Reopen Blender's serialized meshes and report every failed support/clearance ray."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import site
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.append(site.getusersitepackages())
from shapely.geometry import MultiPoint


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def tree(objects):
    vs=[]; fs=[]; ids=[]
    for obj in objects:
        offset=len(vs); vs.extend(obj.matrix_world@v.co for v in obj.data.vertices)
        fs.extend([offset+i for i in p.vertices] for p in obj.data.polygons)
        ids.extend([obj['component_id']]*len(obj.data.polygons))
    return BVHTree.FromPolygons(vs,fs),ids


def ray(collection):
    support,sid=tree([o for o in collection if o.get('walk_role') in ('support','both')]); obstacles,oid=tree([o for o in collection if o.get('walk_role') in ('obstacle','both')])
    return (support,sid),(obstacles,oid)


def surface(v,support,offset=.08):
    p,normal,index,d=support[0].ray_cast(v+Vector((0,0,offset)),Vector((0,0,-1)),offset+.17)
    return (None,None) if p is None else (round(float(p.z),6),support[1][index])


def fixture_contact_audit(objects, levels):
    bookshelves=checked=wet_units=wet_passed=0; bad=[]
    for obj in objects:
        sid=obj['component_id']
        if not sid.endswith(('_writing_and_storage','_WC_vanity_toilet_and_shower')):continue
        floor=levels[sid.partition('-')[0]]
        coords=[obj.matrix_world@v.co for v in obj.data.vertices]
        links=[[] for v in coords]
        for e in obj.data.edges:
            a,b=e.vertices;links[a].append(b);links[b].append(a)
        alive=set(range(len(coords))); pieces=[]
        while alive:
            seed=alive.pop();part=[seed];scan=[seed]
            while scan:
                for n in links[scan.pop()]:
                    if n in alive:alive.remove(n);scan.append(n);part.append(n)
            sub=[coords[k] for k in part]
            pieces.append((min(v.z for v in sub)-floor,max(v.z for v in sub)-floor,
                           MultiPoint([(v.x,v.y) for v in sub]).convex_hull))
        tol=.003
        near=lambda x,y:abs(x-y)<tol
        meet=lambda a,b:a[2].intersection(b[2]).area>.0004
        if sid.endswith('_writing_and_storage'):
            tops=[p for p in pieces if near(p[0],.692) and near(p[1],.737)]
            uprights=[p for p in pieces if (near(p[0],.724) or near(p[0],.715)) and p[1]>1.16]
            shelves=[p for p in pieces if near(p[0],.90) or near(p[0],1.10)]
            grounded=[up for up in uprights if any(meet(up,table) for table in tops)]
            for shelf in shelves:
                bookshelves+=1
                if any(meet(shelf,up) for up in grounded):checked+=1
                else:bad.append(sid+' shelf not supported')
        else:
            bottom=[p for p in pieces if near(p[0],0) and near(p[1],.055)]
            sink=[p for p in pieces if near(p[0],.035) and near(p[1],.760)]
            for part in sink:
                wet_units+=1
                if any(meet(part,k) for k in bottom):wet_passed+=1
                else:bad.append(sid+' vanity not supported')
    return {'desk_shelves_read':bookshelves,'desk_shelves_linked_to_uprights_and_desk':checked,
            'vanities_read':wet_units,'vanities_linked_to_floor_plinth':wet_passed,'issues':bad}


def main(folder):
    m=read(folder/'model.json'); bpy.ops.wm.open_mainfile(filepath=str(folder/'model.blend'),load_ui=False)
    col=bpy.data.collections['Campus_Model']; objects=[o for o in col.all_objects if o.type=='MESH']; support,obstacles=ray(objects)
    errs=defaultdict(list); sights=defaultdict(list)
    for route in m['paths']:
        points=list(map(Vector,route['points'])); clear=route['clearance_m']; rid=route['id']
        for i,p in enumerate(points):
            s,obj=surface(p,support)
            if s is None or abs(p.z-s)>.030:
                errs[rid].append([i+1,list(p),s,obj])
        for i,(a,b) in enumerate(zip(points,points[1:])):
            d=b-a; side=Vector((-d.y,d.x,0)); side.normalize()
            if d.length<.00002:continue
            dvec=d.normalized()
            for j in (0,clear,-clear):
                for h in (.64,1.48):
                    hit,n,idx,t=obstacles[0].ray_cast(a+side*j+Vector((0,0,h)),dvec,d.length)
                    if hit is not None:
                        sights[rid].append([i+1,[round(float(k),3) for k in a],[round(float(k),3) for k in b],j,h,obstacles[1][idx],[round(float(k),3) for k in hit]])
    # An allocated door clears the frame and the centered threshold; furnished rooms are checked individually.
    checks=[]; bad=[]
    for e in m['openings']:
        p=Vector(e['center_xyz']); v=Vector((*e['inward'],0.)); v.normalize()
        tangent=Vector((*e['tangent_xy'],0.)); tangent.normalize()
        full=e['clear_width_m']; ok=True; failures=[]
        for s in (-.18,0,.18):
            a=p-v*.26+tangent*full*s
            for h in (.68,1.40):
                hit,n,i,t=obstacles[0].ray_cast(a+Vector((0,0,h)),v,.52)
                if hit:
                    ok=False; failures.append({'offset_m':round(full*s,4),'height_m':h,'obstacle':obstacles[1][i]})
        z,ground=surface(p,support)
        if z is None or abs(z-p.z)>.031:
            ok=False; failures.append({'support':ground,'z':z,'expected':p.z})
        record={'id':e['id'],'room_id':e['room_id'],'kind':e['kind'],'passed':ok,'issues':failures}
        checks.append(record)
        if not ok:bad.append(record)
    side=m['layout']['south_photo_stair']; foot=Vector(side['start_xyz']); top=Vector(side['top_xyz'])
    shift=top-foot; heading=Vector((shift.x,shift.y,0)).normalized(); delta=shift.z/21
    stair_samples=[foot-heading*.44]+[Vector((foot.x+shift.x*(j+.5)/21,foot.y+shift.y*(j+.5)/21,foot.z+(j+1)*delta)) for j in range(21)]+[top+heading*.44]
    flight=[]; photo_obstacles=[]
    for ix,q in enumerate(stair_samples):
        rz,component=surface(q,support)
        flight.append({'index':ix,'expected_xyz':list(q),'z_readback':rz,'support':component,
                       'within_0_03_m':rz is not None and abs(rz-q.z)<.03})
    for ix,(start,end) in enumerate(zip(stair_samples,stair_samples[1:])):
        diff=end-start
        for ht in (.64,1.48):
            hit,_,fid,_=obstacles[0].ray_cast(start+Vector((0,0,ht)),diff.normalized(),diff.length)
            if hit is not None:photo_obstacles.append({'segment':ix+1,'height':ht,'component':obstacles[1][fid]})
    print('Photo side stair',sum(v['within_0_03_m'] for v in flight),len(flight),'obstacles',[v for v in photo_obstacles][:7])
    output={'model_sha256':hashlib.sha256((folder/'model.blend').read_bytes()).hexdigest(),
            'photo_side_stair':{'treads_and_landings':flight,'centerline_obstacles':photo_obstacles},
            'route_station_issues':dict(errs),'route_clearance_issues':dict(sights),
            'fixture_contacts':fixture_contact_audit(objects,{x['id']:x['floor_z_m'] for x in m['levels']}),
            'opening_checks':checks,'opening_issue_count':len(bad),'opening_kinds':dict(Counter(x['kind'] for x in checks)),
            'unique_components':len(objects),'checks_supported':sum(1 for x in checks if x['passed'])}
    (folder/'独立门洞通行回读.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Furniture contacts', {k:v if k!='issues' else len(v) for k,v in output['fixture_contacts'].items()})
    for names in (errs,sights):
        for rid,x in names.items():print(rid,len(x),x[:3])
    print('Door issues',len(bad),'out of',len(checks),Counter(q['kind'] for q in bad),bad[:3])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('folder',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]); main(args.folder)
