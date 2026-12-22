"""Offline SHA-256 and Blender world-space check for the R17.2 shooting base."""
import sys,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
def hashfile(p):
    with p.open('rb')as s:return hashlib.file_digest(s,'sha256').hexdigest()
def load(p):return json.loads(p.read_text('utf-8-sig'))
def verify(root,reopen=False):
    count=0
    for line in (root/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split('  ',1);p=(root/n).resolve()
        if not p.is_relative_to(root.resolve())or hashfile(p)!=h:raise ValueError(n)
        count+=1
    states=[load(root/'复核/全图原位重开.json')]+[load(p)for p in sorted((root/'复核/连片实核').glob('*.json'))]
    assert len(states)==9 and all(r['passed']and r['extra']['rods']['verified'] and r['extra']['mondo']['passed'] for r in states)
    assert len({k for d in states for k in d['regional_interiors']})==98
    for d in states:
        assert hashfile(root/d['relative_file'])==d['scene']
        assert all((root/p).stat().st_size==m for p,m in d['links'].items())
    assert load(root/'复核/总图接地实测/接地实测摘要.json')['stage']==states[0]['scene']
    if reopen:
        import bpy
        q=states[0]
        bpy.ops.wm.open_mainfile(filepath=str(root/q['relative_file']),load_ui=False,use_scripts=False)
        s=bpy.context.scene;s.view_layers[0].update()
        assert len(bpy.data.libraries)==122
        for lib in bpy.data.libraries:
            f=Path(bpy.path.abspath(lib.filepath)).resolve()
            assert f.is_relative_to(root.resolve())and f.is_file()and not lib.is_missing
        assert all(not o.is_missing for o in s.objects)
        assert s['r172_rod_pieces']==q['extra']['rods']['totals']['pieces']
        assert s['h0_display_m']==0.
        print('verified in Blender',len(s.objects),len(bpy.data.libraries),s['high_detail_exteriors'])
    print('verified',count,'files')
if __name__=='__main__':verify(HERE,'--' in sys.argv and 'reopen'in sys.argv)
