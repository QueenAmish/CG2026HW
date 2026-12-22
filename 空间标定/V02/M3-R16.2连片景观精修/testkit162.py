"""Test the packaged dependencies from a fresh isolated folder, not from the authoring paths."""
from project162 import *
from rebuild162 import create_target,rebuild
import tempfile,time
def run():
    pilot='--probe-only' in sys.argv
    begin=time.monotonic()
    with tempfile.TemporaryDirectory(dir=WORK,prefix="BundleTest_")as tmp:
        assert Path(tmp).resolve().parent==WORK.resolve() and Path(tmp).name.startswith("BundleTest_")
        target=create_target(Path(tmp)/'standalone',pilot)
        try:rebuild(target,pilot)
        finally:
            for f in (target/'工作').glob('重算*.log'):
                (WORK/f.name).write_bytes(f.read_bytes())
        result={"input":BASE_HASH,"isolated":True,"passed":True,"steps":read(target/'分步再建.json'),"seconds":time.monotonic()-begin}
        if not pilot:
            v=read(target/'复核/完整母版.json')
            result.update(new_file_sha=v['sha'],objects=v['objects'],images=v['packed'],geometry=read(target/'复核/主审回读.json')['stable']['geometry_and_pose'],
                camera_error=read(target/'复核/路线与细件.json')['motion']['maximum_coordinate_error'])
            assert result['geometry']==read(CHECK/'主审回读.json')['stable']['geometry_and_pose']
        write(CHECK/("随包工具校核.json" if pilot else "独立再建检验.json"),result)
        print(result['seconds'],'s')
if __name__=='__main__':run()
