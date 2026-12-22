"""Inspect actual shader terminal counts on the reopened landscape."""
from collections import Counter
from pathlib import Path
import sys
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from site152 import OUT, WORK, write


def terminals(output):
    n=output.node
    if n.type=="GROUP":
        g=next((q for q in n.node_tree.nodes if q.type=="GROUP_OUTPUT" and q.is_active_output),None)
        socket=g.inputs.get(output.name) if g else None
        return terminals(socket.links[0].from_socket) if socket and socket.is_linked else Counter()
    if n.type in ("ADD_SHADER","MIX_SHADER"):
        parts=Counter()
        for i in n.inputs:
            if i.type=="SHADER" and i.is_linked: parts.update(terminals(i.links[0].from_socket))
        return parts
    return Counter({n.type:1})


if __name__=="__main__":
    bpy.ops.wm.open_mainfile(filepath=str(OUT),load_ui=False,use_scripts=False)
    rows=[]
    for m in bpy.data.materials:
        if not m.node_tree or not m.users:continue
        o=next((n for n in m.node_tree.nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output),None)
        if o and o.inputs["Surface"].is_linked:
            t=terminals(o.inputs["Surface"].links[0].from_socket)
            rows.append((t.get("BSDF_PRINCIPLED",0),m.name,dict(t)))
    rows.sort(reverse=True)
    write(WORK/"地表着色器回读.json",rows[:24])
    print(rows[:11],flush=True)
