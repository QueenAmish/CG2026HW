"""Apply the four explicitly measured porch replacements to an in-memory 000291 plan."""

import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
RECORD=HERE/"西檐四条灯面重绑.json"
CODE="000291"


def patch_plan(plan, new_source_sha256=None):
    if str(plan.get("code"))!=CODE:
        raise ValueError("This optical supplement applies only to 000291")
    proof=json.loads(RECORD.read_text(encoding="utf-8"))
    replacement={m["id"]:m for m in proof["matches"]}
    assert len(replacement)==4
    seen=set()
    result=[]
    for row in plan["lights"]:
        patch=replacement.get(row["id"])
        if patch is None:
            result.append(row)
            continue
        recorded=patch["new_registered_row"]
        if (row["id"] in seen or row["component"]!=recorded["component"] or row["room_id"]!=recorded["room_id"] or
                row["source_face"]!=patch["previous_native_face"]["native_face"]):
            raise ValueError(f"Unexpected original binding for {row['id']}")
        seen.add(row["id"])
        # Preserve any caller's phase or output tuning. The delta only changes the geometry handles.
        fields=("source_face","source_center_m","face_center_m","source_surface_normal","origin_m","size_m",
                "support_below","structure_above","height_to_first_surface_m","source_evidence","fixture_binding")
        result.append({**row,**{key:recorded[key] for key in fields}})
    if seen!=set(replacement):
        raise ValueError("The four published porch records must be present together")
    corrected={**plan,"lights":result}
    if new_source_sha256 is not None:
        corrected["source_sha256"]=new_source_sha256
    return corrected
