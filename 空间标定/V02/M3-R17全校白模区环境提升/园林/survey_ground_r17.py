"""Read actual dry support for the near ground-cover sample, without editing the scene."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
FOLDER = HERE / '布局草案'
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from survey_candidates import cast, classification, read, source_grid


def main():
    source = FOLDER / 'ground_candidates.npz'
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    with np.load(source) as f:
        ground = f['xyz']
    soft = set(read(HERE / 'layout_controls.json')['soft_terrain_codes'])
    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    grid = source_grid(scene)
    allowed = np.zeros(len(ground), dtype=bool)
    causes = Counter()
    example = []
    for i, (x, y, z) in enumerate(ground):
        z = float(z) + .0048
        hit = cast(float(x), float(y), z, grid, deps)
        state = classification(hit, soft)
        if state == 'soil_candidate' and abs(hit['z_m'] - z) > .030:
            state = 'support_delta'
        if state == 'soil_candidate':
            allowed[i] = True
        elif len(example) < 32:
            example.append({'index': i, 'state': state, 'input_xyz_m': [float(x), float(y), z], 'hit': hit})
        causes[state] += 1
    output = FOLDER / 'ground_surface_eligibility.npz'
    np.savez_compressed(output, valid=allowed, input_sha256=source_digest)
    result = dict(state='saved_environment_evidence', checked_candidates=len(ground), cases=dict(causes),
                  source=source_digest, examples=example)
    (FOLDER / '地被保存环境复核.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('R17 ground saved environment:', dict(causes), flush=True)


if __name__ == '__main__':
    main()
