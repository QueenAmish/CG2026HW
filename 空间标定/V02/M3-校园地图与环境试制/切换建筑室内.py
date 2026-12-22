"""Toggle a mapped building's interior without moving any geometry."""

import sys
from pathlib import Path

import bpy


def toggle(suffix):
    if not suffix.isdecimal() or len(suffix) != 6:
        raise ValueError("请输入进度地图里的六位建筑部件号")
    root = Path(bpy.data.filepath).resolve().parent
    library = root / "建筑库" / (suffix + ".blend")
    if not library.is_file():
        raise ValueError(f"当前部件尚无完整白模 {suffix}")
    activated = bpy.data.collections["已加载室内"]
    name = "Interior_" + suffix
    existing = activated.children.get(name)
    if existing:
        activated.children.unlink(existing)
        print(f"室内已隐藏 {suffix}")
        return None
    collection = next((col for col in bpy.data.collections if col.name == name and col.library and
                       Path(bpy.path.abspath(col.library.filepath)).resolve() == library), None)
    if collection is None:
        with bpy.data.libraries.load(str(library), link=True, relative=True) as (source, target):
            if name not in source.collections:
                raise ValueError(f"白模资产内室内集合缺失 {suffix}")
            target.collections = [name]
        collection = target.collections[0]
    activated.children.link(collection)
    bpy.context.view_layer.update()
    print(f"室内已加载 {suffix}，共 {len(collection.all_objects)} 个构件")
    return collection


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    selected = bpy.context.view_layer.objects.active
    if not arguments and not (selected and selected.get("part_id")):
        raise ValueError("请先在三维地图中选中一栋白模的构件")
    toggle(arguments[0] if arguments else selected["part_id"][-6:])
