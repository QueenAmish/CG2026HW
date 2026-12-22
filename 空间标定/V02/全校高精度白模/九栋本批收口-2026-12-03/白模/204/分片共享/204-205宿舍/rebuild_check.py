"""Rebuild one lock in a clean directory from frozen sources and editable programs."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command):
    subprocess.run([str(p) for p in command],check=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})


def reproduce(blender,root,common):
    shared=Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix='east-gate-dorm-rebuild-') as private:
        batch=Path(private)/'batch'
        code=batch/'分片共享'/'204-205宿舍'
        folder=batch/root.name
        shutil.copytree(shared,code,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        folder.mkdir(parents=True)
        for f in ('build.py','campus_input.json','terrain_input.json.gz','evidence.json'):
            shutil.copy2(root/f,folder/f)
        blend=[blender,'-b','-t','2','--python-exit-code','8','-P']
        run([sys.executable,code/'prepare_site_and_plan.py',folder])
        run([*blend,folder/'build.py'])
        output=folder/'reopened.json'
        run([*blend,common,'--',folder,'--skip-images','--output',output])
        run([*blend,code/'verify_plant.py','--',folder])
        run([*blend,code/'verify_suites.py','--',folder,'--output',folder/'套房电梯专项自检.json'])
        for f in ('model.json','site_display.json.gz'):
            assert digest(root/f)==digest(folder/f),f
        specialized=['屋面与开间专项回读.json','套房电梯专项自检.json']
        if 'lift_access_ramp' in json.loads((root/'model.json').read_text('utf-8')):
            run([*blend,code/'verify_access_204.py','--',folder])
            specialized.append('坡道外廊与楼梯保存网格回读.json')
        for name in specialized:
            a=json.loads((root/name).read_text('utf-8'))
            b=json.loads((folder/name).read_text('utf-8'))
            for item in (a,b):
                item.pop('saved_blend_sha256',None)
                item.pop('saved_model_sha256',None)
            assert a==b,name
        report={'passed':True,'final_blend_sha256':digest(root/'model.blend'),
                'rebuilt_blend_sha256':digest(folder/'model.blend'),
                'identical_manifest_sha256':digest(folder/'model.json'),
                'identical_site_sha256':digest(folder/'site_display.json.gz'),
                'specialized_checked':specialized,
                'reopened':json.loads(output.read_text('utf-8'))}
    (root/'隔离复建结果.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('blender',type=Path)
    parser.add_argument('building',type=Path)
    parser.add_argument('--check',type=Path,required=True)
    a=parser.parse_args()
    reproduce(a.blender,a.building.resolve(),a.check)
