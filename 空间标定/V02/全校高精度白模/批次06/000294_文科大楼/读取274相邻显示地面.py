"""Export actual geometry from the sealed neighboring building without saving it."""

from hashlib import file_digest
import gzip
import json
from pathlib import Path
import sys

import bpy


def checksum(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def main(path, output, exterior_output=None):
    before = checksum(path)
    bpy.ops.wm.open_mainfile(filepath=str(path))
    target = bpy.data.collections['Campus_Model']
    wanted = {'site.terrain_contact_surface/terrain': 'ground'}
    paving_ids = ('site.entry_wing_paving/foot_pavers', 'site.entry.')
    slabs = []
    selections = []
    for obj in target.all_objects:
        component = str(obj.get('component_id', ''))
        if obj.type != 'MESH':
            continue
        if component in wanted:
            selections.append((obj, wanted[component]))
        elif component.startswith(paving_ids) and obj.get('walk_role') == 'support':
            selections.append((obj, 'walk_paving'))
        elif component.startswith('structural.L1.slab/'):
            slabs.append(component)
            selections.append((obj, 'level_1'))
    depsgraph = bpy.context.evaluated_depsgraph_get()
    data = []
    for obj, category in selections:
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            points = [list(evaluated.matrix_world @ vertex.co) for vertex in mesh.vertices]
            triangles = [list(triangle.vertices) for triangle in mesh.loop_triangles]
            data.append({'component_id': obj['component_id'], 'category': category,
                         'vertices': points, 'triangles': triangles})
        finally:
            evaluated.to_mesh_clear()
    if not any(v['category'] == 'ground' for v in data) or not slabs:
        raise ValueError('已封存的 274 存档缺少场地或一层楼板')
    if exterior_output is not None:
        read_exterior(target, before, exterior_output)
    if before != checksum(path):
        raise RuntimeError('读取过程中原文件哈希变化')
    result = {'source': '批次05/000070_中文堂/model.blend', 'source_sha256': before,
              'part_id': 'SYSU-SC-DRAFT-PART-000070', 'geometry_revision': 'SYSU-SC-DRAFT-GEOM-000070-R001',
              'coordinates': 'V01 local XY and EGM2008 display Z, metres', 'components': data}
    payload = json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    output.write_bytes(gzip.compress(payload, compresslevel=8, mtime=0))
    print('274 保存读取', before, [(d['component_id'], len(d['vertices']), len(d['triangles'])) for d in data])


def read_exterior(target, sha, output):
    roles=('facade.', 'roof.', 'site.entry.', 'site.terrain_contact_surface/', 'site.masonry_grade_return/', 'site.entry_wing_paving/')
    dep=bpy.context.evaluated_depsgraph_get()
    mesh_groups={}
    keys=[]
    for obj in target.all_objects:
        if obj is None or obj.type!='MESH' or not str(obj.get('component_id','')).startswith(roles):
            continue
        evaluated=obj.evaluated_get(dep)
        mesh=evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            vertices=[list(evaluated.matrix_world@v.co) for v in mesh.vertices]
            palettes={}
            for t in mesh.loop_triangles:
                polygon=mesh.polygons[t.polygon_index]
                idx=polygon.material_index
                if idx not in palettes:
                    material=obj.material_slots[idx].material if len(obj.material_slots)>idx else None
                    name=material.name if material else 'stone'
                    m=mesh_groups.setdefault(name,{'vertices':[],'faces':[],'smooth':[],
                                                    'rgba':list(material.diffuse_color) if material else [.77,.78,.76,1.0]})
                    palettes[idx]=(m,{})
                m,lookup=palettes[idx]
                tri=[]
                for vertex in t.vertices:
                    if vertex not in lookup:
                        lookup[vertex]=len(m['vertices'])
                        m['vertices'].append(vertices[vertex])
                    tri.append(lookup[vertex])
                m['faces'].append(tri)
                m['smooth'].append(bool(polygon.use_smooth))
            keys.append(obj['component_id'])
        finally:
            evaluated.to_mesh_clear()
    record={'source_part_id':'SYSU-SC-DRAFT-PART-000070','source_sha256':sha,
            'source_components':keys,'meshes_by_material':mesh_groups}
    output.write_bytes(gzip.compress(json.dumps(record,ensure_ascii=False,separators=(',',':')).encode('utf-8'),8,mtime=0))
    print('274 保存外廓诊断副本',len(keys),'original components in',len(mesh_groups),'material groups')


if __name__ == '__main__':
    paths=[Path(s).resolve() for s in sys.argv[sys.argv.index('--') + 1:]]
    main(*paths)
