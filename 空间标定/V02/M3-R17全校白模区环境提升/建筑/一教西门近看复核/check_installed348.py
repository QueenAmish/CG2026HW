"""Check the separately assembled 348 near-view library without mutating the stage sources."""

import json
from pathlib import Path
import sys

sys.dont_write_bytecode=True
import bpy

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check348near import CODE,OLD_LAMPS,PACKED_LAMPS,ROOT,SOURCE,indoor17,load,near,patch_plan,sha,signature,transfer


PACKED=ROOT/"实景精修/装配/实网格/000291.blend"


def reopen_prior_bindings(scene):
    group=near.group_for(scene)
    restored=[]
    for item in json.loads(group["material_record"]):
        if len(item)!=4:
            continue
        name,index,_,original_name=item
        if bpy.data.materials.get(original_name):
            continue
        current=scene.objects[name].material_slots[index].material
        key=current.get(near.old.KEY)
        base=current.get("r171_348_photo_source")
        if not isinstance(base,bpy.types.Material):
            base=None
        prior=near.old.surface(key,base)
        if prior.name!=original_name:
            raise ValueError(f"Prior recipe reconstructed {prior.name!r} instead of {original_name!r}")
        if base:
            prior["r171_348_photo_source"]=base
        restored.append(prior.name)
    return restored


def main():
    packed_proof={}
    before_current=sha(SOURCE)
    packed_sha=sha(PACKED)
    installed=load()
    current=near.review(installed,CODE)
    assert current["passed"] and current["applicable"]
    rebind=transfer(installed,current)
    draft=json.loads((PACKED_LAMPS if PACKED_LAMPS.exists() else OLD_LAMPS).read_text(encoding="utf-8"))
    corrected=patch_plan(draft)
    lookup=indoor17.component_index(installed,[CODE])[CODE]
    native={row["id"] for row in corrected["lights"] if indoor17.match_anchor(lookup,row)}
    assert set(rebind["replace_only_ids"])<=native
    packed=load(PACKED)
    indoor17.HERE=ROOT/"实景精修/装配/室内照明"
    indoor17.LOOKUPS=ROOT/"实景精修/装配/构件定位"
    indoor17.read_plan.cache_clear()
    indoor17.packed_lookup.cache_clear()
    look=indoor17.component_index(packed,[CODE])[CODE]
    maybe={row["id"] for row in corrected["lights"] if indoor17.match_anchor(look,row)}
    if look:
        assert set(rebind["replace_only_ids"])<=maybe
        packed_proof={"passed":True,"packed_sha256":packed_sha,"matched_lamps":len(maybe),
                      "replacement_ids":rebind["replace_only_ids"]}

    phase=load(SOURCE)
    restored_recipes=reopen_prior_bindings(phase)
    assert near.restore(phase,CODE)["passed"] and near.old.review(phase,CODE)["passed"]
    guard=signature(phase,False)
    before_apply=signature(phase)
    new=near.apply(phase,CODE)
    assert new["passed"] and signature(phase)==before_apply,new["errors"]
    assert near.restore(phase,CODE)["passed"] and signature(phase,False)==guard
    assert sha(SOURCE)==before_current and sha(PACKED)==packed_sha
    report={"code":CODE,"passed":True,"installed_editable_sha256":before_current,"installed_native_matched":len(native),
            "installed_plan_lights":len(corrected["lights"]),"packed_scene":packed_proof,
            "rollback_rehearsal_in_memory_from_reconstructed_released_photo_palette":restored_recipes,
            "rollback_restored":True,
            "latest_entry_sha256":sha(HERE/"west_near348.py"),"checked_lamp_replacements":rebind["replace_only_ids"]}
    (HERE/"当前装配与独立撤销复验.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("installed 348 native",len(native),"packed",len(maybe),"rollback",len(new["openings"]),flush=True)


if __name__=="__main__":main()
