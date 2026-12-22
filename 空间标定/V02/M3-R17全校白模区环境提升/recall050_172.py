"""Reopen the archived first draft in response to the June 2021 construction drawing."""
from phase171 import *
import sys,os
sys.path.insert(0,str(HIGH/'共享'))
import update_review
def run():
    db=read(LEDGER);row=next(it for it in db['parts'] if it['part_id'].endswith('000050'))
    raw=HIGH/'批次25/000050_第二教学楼';child=HIGH/'批次25/000050_旧二教实图复核R2'
    assert row.get('state')=='accepted_white_model' and (HIGH/row['directory'])==raw and not child.exists()
    src=V02/'九栋待验工作-20261203/私有取证-347348/逸仙路东侧原图.pdf'
    assert update_review.current_fingerprints(HIGH)
    original_sha=digest(LEDGER)
    decision=dict(part_id=row['part_id'],prior_row=dict(row),before=original_sha,
          reference='https://zwc.sysu.edu.cn/article/377',sha256=digest(src),purpose='撤回首版用于当前场景的白模放行，交由独立版本核实 336 北侧单层体、东西踏阶和南接体。',
          immutable={f.name:digest(f)for f in raw.iterdir()if f.is_file()},new_location=child.relative_to(HIGH).as_posix(),status='revision_required')
    child.mkdir()
    write(child/'撤回首版与改版依据.json',decision)
    for f in ['campus_input.json','terrain_input.json.gz']:
        shutil.copy2(raw/f,child/f);assert digest(child/f)==digest(raw/f)
    row.update(state='revision_required',owner='astragrove_b25_R2',directory=child.relative_to(HIGH).as_posix(),
        review_status='新图纸到件，旧结论已撤回。历史档仅用于追溯。',review_file=(child/'撤回首版与改版依据.json').relative_to(HIGH).as_posix())
    assert len({r['owner'] for r in db['parts']if r['state']in ['research','modeling','revision_required']})<=4
    tmp=LEDGER.with_suffix('.json.r172_pending')
    write(tmp,db);assert digest(LEDGER)==original_sha and read(tmp)==db
    tmp.replace(LEDGER)
    write(VER/'050首版撤回.json',decision)
    print(row['directory'],row['state'])
if __name__=='__main__':run()
