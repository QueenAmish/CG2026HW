"""Rebuild the R04 building using the archive's pinned project inputs."""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "generator"))
import assemble_262
import fuse_213


def build(folder):
    sources = ROOT / "build_sources"
    out = folder.resolve()
    if out == (ROOT / "building").resolve():
        raise ValueError("Choose a separate output directory for a rebuilt copy.")
    fused = out.parent / f"{out.name}-213-local"
    fuse_213.fuse(SimpleNamespace(
        room_base=sources / "local213" / "study" / "model.blend",
        terminal=sources / "terminal" / "model.blend",
        r03_audit=sources / "r03" / "audit.json",
        output=fused,
    ))
    # Both original generators name their primitives 'mesh'. Use the R03 module here.
    sys.modules.pop("mesh", None)
    assemble_262.main(SimpleNamespace(r03=sources / "r03" / "building", fused=fused, output=out))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]).output)
