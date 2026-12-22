"""Rebuild the two delivery models from copied inputs in an isolated directory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter


HERE = Path(__file__).resolve().parent
BATCH = HERE.parent.parent
BUILDINGS = ('000025_南校园建筑 025','000030_南校园建筑 030')
INPUTS = ('campus_input.json','terrain_input.json.gz','design.json','evidence.json','build.py')
CHECKERS = ('check_model.py','check_link.py')
MODULE_DIRS = (HERE.name,'批八构件基准','124-125宿舍','既验独卫参考')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(arguments, work, env):
    report = subprocess.run([str(a) for a in arguments],cwd=work,env=env,capture_output=True,
                            text=True,encoding='utf-8',errors='replace',timeout=180)
    if report.returncode:
        raise RuntimeError(f'{arguments[0]} exited {report.returncode}\n{report.stdout}\n{report.stderr}')


def copy_sources(root):
    for module in MODULE_DIRS:
        original = HERE.parent/module
        place = root/'分片共享'/module
        place.mkdir(parents=True)
        for path in original.glob('*.py'):
            shutil.copyfile(path,place/path.name)
    public = root/'共享'
    public.mkdir()
    for name in CHECKERS:
        shutil.copyfile(BATCH.parent/'共享'/name,public/name)
    for name in BUILDINGS:
        folder = root/name
        folder.mkdir()
        for source in INPUTS:
            shutil.copyfile(BATCH/name/source,folder/source)


def reproduce(blender):
    start = perf_counter()
    stages = []
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    temp_base = Path(tempfile.gettempdir()).resolve()
    with tempfile.TemporaryDirectory(prefix='CG2026-B11-center-rebuild-',dir=temp_base) as temp:
        root = Path(temp).resolve()
        if root.parent!=temp_base or not root.name.startswith('CG2026-B11-center-rebuild-'):
            raise RuntimeError('隔离复建目录位置异常')
        copy_sources(root)
        slice_dir = root/'分片共享'/HERE.name
        command = [blender,'-b','-t','2','--python-exit-code','1','--python']
        for name in BUILDINGS:
            folder = root/name
            stage_start = perf_counter()
            run([sys.executable,slice_dir/'prepare_center_site.py',folder],root,env)
            run([*command,folder/'build.py'],root,env)
            compact = folder/'公共回读.json'
            run([*command,root/'共享'/'check_model.py','--',folder,'--skip-images','--output',compact],root,env)
            run([*command,slice_dir/'verify_center.py','--',folder],root,env)
            analysis_name = '寝具北廊与井道专项自检.json' if name.startswith('000025') else '内院双梯与寝具专项自检.json'
            generated = ('site_display.json.gz','model.json',analysis_name)
            checks = {path:sha(folder/path)==sha(BATCH/name/path) for path in generated}
            if not all(checks.values()):
                raise ValueError(f'{name} 关键可复算输出不一致 {checks}')
            public = json.loads(compact.read_text(encoding='utf-8'))
            stages.append({'part_id':public['part_id'],'matched_rebuilt_hashes':checks,'saved_mesh_count':public['components'],
                           'saved_floor_count':public['levels'],'saved_path_stations':public['path_stations'],
                           'saved_clearance_rays':public['path_clearance_rays'],
                           'max_world_roundtrip_m':public['maximum_world_roundtrip_m'],
                           'delivered_model_sha256':sha(BATCH/name/'model.blend'),
                           'seconds_from_inputs_to_mesh_checks':round(perf_counter()-stage_start,3)})
        pair_grade = root/'grade.json'
        models = [root/name for name in BUILDINGS]
        run([*command,slice_dir/'verify_center_site.py','--',*models,'--pair-output',pair_grade],root,env)
        combined = root/'append.json'
        run([*command,root/'共享'/'check_link.py','--',*models,'--output',combined],root,env)
        return {'passed':True,'isolation':'只复制冻结输入、设计、取证、生成器和独立检查程序',
                'buildings':stages,'common_road':json.loads(pair_grade.read_text(encoding='utf-8')),
                'same_world_append':json.loads(combined.read_text(encoding='utf-8')),
                'total_seconds':round(perf_counter()-start,3)}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=HERE/'独立目录复建结果.json')
    config = parser.parse_args()
    result = reproduce(config.blender.resolve())
    config.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(config.output)
