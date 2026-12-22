"""Inspect the teaching entrance from the published view, a pullback, and the walk line."""
from pathlib import Path
import sys

from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "共用")]
from blender_campus_environment import read, write
from blender_walk import BLEND
import render_axis
from render_m31 import Views


def main():
    render_axis.BLEND = render_axis.common.BLEND = BLEND
    root = ROOT / "机位诊断"
    viewer = Views(ROOT, ROOT / BLEND, read(ROOT / "R09场景装配索引.json"))
    root.mkdir(exist_ok=True)
    viewer.vision = root
    target = Vector((194.7,247.5,16.6))
    initial = Vector((207.,234.4,25.9))
    back = initial + (initial-target).normalized()*65.
    tests = [
        ("原光轴拉远", back, target, 25., 36.),
        ("沿实测模型步行线看门阶", (198.9,247.52,18.25), (192.6,248.65,18.22), None, 19.),
        ("东门顶视", (195.8,248.5,103.), (195.8,248.5,16.6), 32., 36.),
        ("门阶南东近景", (198.3,244.9,19.75), (193.3,249.05,17.95), None, 22.),
    ]
    for name,pos,look,scale,lens in tests:
        viewer.image(name,(name,pos,look,scale,lens),(1180,755), (155.,206.,263.,307.), False, False)
    write(root / "东门机位诊断.json",viewer.rendered)


if __name__ == "__main__":
    main()
