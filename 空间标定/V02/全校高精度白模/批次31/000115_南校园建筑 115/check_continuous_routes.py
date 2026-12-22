"""Check links between the preserved Blackstone paths in the saved R19.4 file."""

from collections import deque
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent.parent/'共享'))
from check_model import make_tree, point_z_error, validate_routes


def connect(path_start,path_end,z,support,obstacles):
    first,last=Vector(path_start),Vector(path_end)
    resolution=.20
    minimum=(min(first.x,last.x)-6,min(first.y,last.y)-6)
    maximum=(max(first.x,last.x)+6,max(first.y,last.y)+6)
    shape=(int((maximum[0]-minimum[0])/resolution),int((maximum[1]-minimum[1])/resolution))
    cache={}
    def coord(ij):
        return Vector((minimum[0]+ij[0]*resolution,minimum[1]+ij[1]*resolution,z))
    def surface_point(ij):
        if ij not in cache:
            p=coord(ij)
            error=point_z_error(support,p)
            cache[ij]=error is not None and error<=.024
        return cache[ij]
    def ray_clear(a,b):
        direction=b-a
        distance=direction.length
        if distance<.001:
            return True
        normal=Vector((-direction.y,direction.x,0)).normalized()
        return all(obstacles.ray_cast(a+normal*width+Vector((0,0,h)),direction.normalized(),distance)[0] is None
                   for width in (-.15,0.,.15) for h in (.64,1.48))
    def nearby(p):
        i,j=(round((p.x-minimum[0])/resolution),round((p.y-minimum[1])/resolution))
        return [(i+a,j+b) for a in (-1,0,1) for b in (-1,0,1) if surface_point((i+a,j+b)) and ray_clear(p,coord((i+a,j+b)))]
    begins=nearby(first)
    goals=set(nearby(last))
    queue=deque(begins)
    backlinks={p:None for p in begins}
    found=None
    while queue:
        node=queue.popleft()
        if node in goals:
            found=node
            break
        i,j=node
        for next_node in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
            x,y=next_node
            if not (0<=x<=shape[0] and 0<=y<=shape[1]) or next_node in backlinks or not surface_point(next_node):
                continue
            if ray_clear(coord(node),coord(next_node)):
                backlinks[next_node]=node
                queue.append(next_node)
    if found is None:
        raise ValueError(f'Open path absent at {z:.3f} between {list(first)} and {list(last)}')
    accepted=[]
    while found is not None:
        accepted.append(list(coord(found)))
        found=backlinks[found]
    return [list(first),*reversed(accepted),list(last)]


def main():
    model=json.loads((ROOT/'model.json').read_text(encoding='utf-8'))
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'model.blend'),load_ui=False)
    scene=bpy.data.scenes[model['scene']]
    bpy.context.window.scene=scene
    mesh={o['component_id']:o for o in bpy.data.collections[model['collection']].all_objects if o.type=='MESH'}
    graph=bpy.context.evaluated_depsgraph_get()
    support=make_tree([obj for obj in mesh.values() if obj.get('walk_role') in {'support','both'}],graph)
    obstacles=make_tree([obj for obj in mesh.values() if obj.get('walk_role') in {'obstacle','both'}],graph)
    routes={path['id']:path['points'] for path in model['paths']}
    levels={item['id']:item['floor_z_m'] for item in model['levels']}
    entrance=routes['west_entry_reception'][:-4]
    basement=routes['west_to_basement']
    second=routes['main_stairs_F2']
    third=routes['main_stairs_F3']
    beta=connect(entrance[-1],basement[0],levels['F1'],support,obstacles)
    up=connect(entrance[-1],second[0],levels['F1'],support,obstacles)
    top=connect(second[-1],third[0],levels['F2'],support,obstacles)
    paths=[{'id':'west-outdoor-to-F1','level':'F1','points':routes['west_entry_reception'],'clearance_m':.14},
           {'id':'west-outdoor-to-B1','level':'B1','points':[*entrance,*beta[1:-1],*basement],'clearance_m':.12},
           {'id':'west-outdoor-to-F2','level':'F2','points':[*entrance,*up[1:-1],*second],'clearance_m':.12},
           {'id':'west-outdoor-to-F3','level':'F3','points':[*entrance,*up[1:-1],*second,*top[1:-1],*third],'clearance_m':.12}]
    report=validate_routes({**model,'paths':paths},mesh,graph)
    report.update({'passed':True,'proven_paths':paths,'source':'115/model.blend','clearances':'三条横向侧距、两档人体高度'})
    (ROOT/'完整通行复验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print({k:v for k,v in report.items() if k!='proven_paths'})


if __name__=='__main__':
    main()
