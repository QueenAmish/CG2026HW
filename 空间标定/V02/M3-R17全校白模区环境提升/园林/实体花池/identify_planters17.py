"""Inventory all 98 building catalogues before loading any planter geometry."""

import gzip
import hashlib
import json
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CATALOGUE = ROOT / '工作/外观构件索引.json.gz'
BUILDINGS = ROOT / '建筑/逐栋资料与母件.json'
INDEX = HERE / '全校花池初筛.json'
TERMS = re.compile(r'planter|planting[_. -]?(?:box|bed)|flower[_. -]?(?:box|bed|trough)|'
                   r'plant[-_. ]?bed|flowerpot|flower.?soil|花池|花坛|花槽|种植槽|种植池|植槽|花箱|土盆|木槽|栽植面|花圃|绿化槽|绿化池', re.I)


def read(path):
    if path.suffix == '.gz':
        with gzip.open(path, 'rt', encoding='utf-8-sig') as f:
            return json.load(f)
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    models = read(CATALOGUE)
    parts = {r['part_id'][-6:]: r for r in read(BUILDINGS)['parts']}
    inventory = {}
    for code, rows in sorted(models.items()):
        model = parts[code]
        matches = [dict(id=r['id'], role=r['role'], name=r['name'], bounds=r['bounds'], source_hidden=r['hidden'],
                        mesh_fingerprint=r['coords_and_faces'])
                   for r in rows if TERMS.search(r['id'] + ' ' + r['name'])]
        inventory[code] = dict(name=model['name'], screened_components=len(rows), evidence=model['evidence'],
                               evidence_report=model['evidence_report'], candidates=matches)
    counts = dict(screened_parts=len(inventory), named_candidate_parts=sum(bool(r['candidates']) for r in inventory.values()),
                  named_candidates=sum(len(r['candidates']) for r in inventory.values()))
    if counts['screened_parts'] != 98:
        raise ValueError('The current building catalogue is incomplete.')
    result = dict(source_mesh_index_sha256=sha(CATALOGUE), building_index_sha256=sha(BUILDINGS),
                  counts=counts, buildings=inventory)
    INDEX.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(counts, flush=True)


if __name__ == '__main__':
    main()
