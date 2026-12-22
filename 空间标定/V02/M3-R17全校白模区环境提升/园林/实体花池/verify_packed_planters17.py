"""Exercise the released planter API with only the signed packed exterior pages linked."""

import json
from pathlib import Path
import sys

import bpy


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from identify_planters17 import read, sha
from planter17 import GEOMETRY, LIBRARY, PLAN, apply, peak_rss_mib, review


def layouts():
    plan = read(PLAN)
    by_code = {}
    for code, count in plan['counts'].items():
        beds = [bed for bed in plan['beds'] if bed['part']==code]
        required = {bed[k] for bed in beds for k in ('soil_owner','coping')}
        group_name = f'R17_Out_{code}'
        lookup = ROOT / '装配/构件定位' / (code + '.json.gz')
        source = ROOT / '装配/实网格' / (code + '.blend')
        ranges = read(lookup)['parts'][group_name]
        owners = {row[0]:row[2] for row in ranges if row[0] in required}
        if set(owners) != required or any(not p.startswith(group_name + '_') for p in owners.values()):
            raise ValueError(f'The fixture must use merged exterior pages only: {code}')
        by_code[code] = dict(group_name=group_name, owners=owners, original_components=sorted(required),
                            pages=sorted(set(owners.values())), source=source, lookup=lookup, beds=count)
    return by_code


def add_exterior(parent, record):
    pages = record['pages']
    with bpy.data.libraries.load(str(record['source']),link=True,relative=False) as (available, packed):
        if set(pages) - set(available.objects):
            raise ValueError('A signed exterior page is missing.')
        packed.objects = list(pages)
    group = bpy.data.collections.new(record['group_name'])
    parent.children.link(group)
    for page in packed.objects:
        if page.library is None:
            raise ValueError('The test must exercise linked source meshes.')
        group.objects.link(page)


def sightings(scene, entries):
    meshes = [o for o in scene.objects if o.type=='MESH']
    original = {key for row in entries.values() for key in row['original_components']}
    have_original = [o.name for o in meshes if o.name in original or o.get('component_id') in original]
    packed = [o.name for o in meshes if o.name.startswith('R17_Out_') and o.library]
    expected = {name for row in entries.values() for name in row['pages']}
    return dict(packed_pages=sorted(packed), missing_pages=sorted(expected-set(packed)), original_objects=have_original)


def main():
    entries = layouts()
    locked = (LIBRARY, PLAN, GEOMETRY, HERE / 'planter17.py', HERE/'花池小库独立追加回读.json')
    inputs = list(locked) + [d[k] for d in entries.values() for k in ('source','lookup')]
    start = {p.relative_to(ROOT).as_posix():sha(p) for p in inputs}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assembly = bpy.data.collections.new('01 · 台账外观 · 验收夹具')
    scene.collection.children.link(assembly)
    add_exterior(assembly, entries['000289'])
    scene.view_layers[0].update()
    single_apply = apply(scene)
    single_review = review(scene)
    for code, record in entries.items():
        if code!='000289':
            add_exterior(assembly, record)
    scene.view_layers[0].update()
    total_apply = apply(scene)
    repeat = apply(scene)
    preopen = review(scene)
    fixture = HERE / '花池合批接口验证.blend'
    bpy.context.preferences.filepaths.save_version = 0
    if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):
        bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(fixture),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(fixture),load_ui=False,use_scripts=False)
    scene = bpy.context.scene
    scene.view_layers[0].update()
    seen = sightings(scene,entries)
    reopened = review(scene)
    after = {p.relative_to(ROOT).as_posix():sha(p) for p in inputs}
    verified = bool(start == after and single_apply['added']==['000289'] and single_review['passed']
                    and single_review['beds_reviewed']==entries['000289']['beds'] and not repeat['added']
                    and preopen['passed'] and reopened['passed']
                    and reopened['beds_reviewed']==sum(e['beds'] for e in entries.values())
                    and not seen['missing_pages'] and not seen['original_objects'])
    record = dict(passed=verified, held_input_fingerprints=start, sources_unchanged=start==after,
                  initial_scope=single_apply, initial_review=single_review, expanded_scope=total_apply,
                  repeated=repeat, before_reopening_passed=preopen['passed'], reopened=seen,
                  saved_fixture_sha256=sha(fixture), saved_review=reopened, peak_working_set_mib=peak_rss_mib())
    (HERE/'合批外观独立重开回读.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Release compatibility',verified,'reopened',reopened['beds_reviewed'],'beds and',reopened['roots'],
          'roots','peak working set',record['peak_working_set_mib'],'MiB',flush=True)
    if not verified:
        raise SystemExit(1)


if __name__=='__main__':
    main()
