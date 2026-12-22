"""Guarded update of R19.6 inside this project only, never the source R19.5."""
from context196 import *
from checkrun19 import task
from pathlib import Path
def deploy():
    source=temp196/'corrected.blend'
    assert source.is_file()and sha(target196)==readback('总图独立回读')['sha']and sha(prior195)==parentSig
    assert target196.resolve().parent==root196.resolve()and not target196.is_symlink()and target196.stat().st_nlink==1
    p=root196/'机位/after';history=temp196/'first_pass'
    assert p.resolve().parent==(root196/'机位').resolve()and not p.is_symlink() and not p.is_junction()and history.parent.resolve()==temp196.resolve()
    p.rename(history)
    new=sha(source);source.replace(target196);assert sha(target196)==new
    print('corrected',new,flush=True)
if __name__=='__main__':deploy()
