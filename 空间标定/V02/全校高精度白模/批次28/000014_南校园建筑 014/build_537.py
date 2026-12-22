"""Blender 5.2 background 2-thread generator for the documented Ten Alumni Hall."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from fabric537 import *
from wall537 import shell
from roof537 import roof
def build():
    d=create()
    shell(d);slabs(d);flights(d)
    entry(d,'N');entry(d,'E')
    roof(d)
    if '--envelope' not in sys.argv:
        from plan537 import rooms
        rooms(d)
    d.finish()
if __name__=='__main__':build()
