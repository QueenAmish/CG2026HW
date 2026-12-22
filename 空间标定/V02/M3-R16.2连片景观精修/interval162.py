"""A private progress release, separate from the full final film."""
from project162 import *
import time,subprocess,imageio_ffmpeg,zipfile,hashlib,json
from spool162 import folder,load_done
from PIL import Image
D=ROOT/"阶段成果";D.mkdir(exist_ok=True)
V=D/"伍沾德堂东门_前25秒_4K.mp4"
A=D/"R16.2_阶段成果_含母版.zip"
def run():
    clips=load_done(folder(0))
    assert set(range(1,601))<=clips.keys()
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-threads','4','-filter_threads','3',
      '-framerate','24','-start_number','1','-i',str(folder(0)/'%04d.jpg'),'-frames:v','600','-an',
      '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
      '-c:v','libx264','-preset','veryfast','-threads','7','-crf','17','-movflags','+faststart','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',str(V)]
    subprocess.run(args,check=True)
    n,t=imageio_ffmpeg.count_frames_and_secs(str(V));assert n==600 and abs(t-25.)<.05
    print('4K 25 seconds verified',V.name,V.stat().st_size,flush=True)
    text="""# 南校园 R16.2 阶段交付

本包是阶段快照，包含当前可编辑母版和已经完成的前 25 秒实景尺度漫游。最终片长目标 62 秒。当前可直接查看 3 张 Cycles 定稿图、同机位试拍及盲检。完整脚本、全片与后续定稿会随正式包交付。

在 Blender 5.2 中直接打开母版，选择 M162 相机查看 1–1488 帧。所有图片均已内嵌。夜间在场景自定义属性「照明 · 00 时段」设为 2，设为 0 恢复日光。室外陈设、部分根系、照明与表皮老化含艺术补全。远处楼群为独立参照。

基础地理信息 © OpenStreetMap contributors，ODbL 1.0。出处见 evidence.json。第三方原始照片保留在本地取证目录。
"""
    (D/'阶段说明.md').write_text(text,'utf8')
    files=[OUT,V,D/'阶段说明.md',ROOT/'evidence.json',ROOT/'视觉问题清单.md',CHECK/'主审回读.json',CHECK/'路线与细件.json',CHECK/'成品几何复查.json',CHECK/'漫游实像控制核对.json']
    for group in ['定稿首组','微距改进','四修光影','五修图','盲验返修','复验','同机二次','四修近看','原场']:
        files.extend(sorted((VIS/group).glob('*.png')))
    records=[]
    with zipfile.ZipFile(A,'w',allowZip64=True) as zip:
        for f in files:
            k=f.name if f in (V,D/'阶段说明.md',OUT) else f.relative_to(ROOT).as_posix()
            zip.write(f,'R16.2阶段/'+k,compress_type=zipfile.ZIP_DEFLATED if f.suffix in ('.json','.md') else zipfile.ZIP_STORED)
            records.append([k,digest(f)])
        zip.writestr('R16.2阶段/文件摘要.json',json.dumps(records,ensure_ascii=False,indent=1).encode('utf8'))
    with zipfile.ZipFile(A) as zip:
        for k,v in records:
            with zip.open('R16.2阶段/'+k) as f: assert hashlib.file_digest(f,"sha256").hexdigest()==v
    write(D/'阶段包核对.json',dict(verified=len(records),SHA256=digest(A),bytes=A.stat().st_size,video=digest(V),seconds=t,frames=n))
    print('verified',len(records),A.stat().st_size,flush=True)
if __name__=='__main__':run()
