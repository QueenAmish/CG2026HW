"""Check the image sequence, overlapping sectors, encoded packets, visual continuity and recovery."""
from project162 import *
from spool162 import PR,locate,folder,load_done,SECTORS
from datetime import datetime,timezone
import argparse,numpy as np,subprocess,time,re,os
from PIL import Image
import imageio_ffmpeg
from cinema162 import TRACK,COUNT,FPS
VIDEO=ROOT/"伍沾德堂至北湖_连续漫游_4K.mp4"
AUX=WORK/"漫游审核";AUX.mkdir(exist_ok=True)
def reduced(im,w=192):
    return np.array(im.convert('RGB').resize((w,w*9//16),Image.Resampling.BOX),np.float32)
def inspect_pair(frame,l,r):
    with Image.open(l) as one,Image.open(r) as two:
        a=reduced(one,768);b=reduced(two,768)
    d=np.abs(a-b).max(axis=2)
    return {"frame":frame,"mean_pixel_delta_255":float(d.mean()),"p99":float(np.quantile(d,.99)),"fraction_gt_24":float(np.mean(d>24.))}
def inspect(complete):
    records=[load_done(folder(i),verify=complete) if folder(i).exists() else {} for i in range(3)]
    track=read(TRACK)["points"]
    sampled=CHECK/'镜头曲线逐帧.json'
    if complete:assert sampled.is_file()
    eval_cam=read(sampled) if sampled.is_file() else None
    if eval_cam:assert eval_cam['scene']==digest(OUT)
    tick=[]
    for i,bank in enumerate(records):
        if not bank:continue
        for j,row in sorted(bank.items()):
            if eval_cam:
                xyz=eval_cam['readings'][j-1][1:4];length=eval_cam['readings'][j-1][6]
                delta=float(np.linalg.norm(np.array(xyz)-track[j-1][:3]))
                df=float(abs(length-track[j-1][5]))
                assert delta<.0001 and df<.001,(j,delta,df)
                # Blender render_write sees the source scene, whose camera pose is frozen
                # at the start of the session. Retain that observed value with its proper label.
                row["viewport_camera_at_callback"]=row.pop("camera")
                row["viewport_lens_at_callback"]=row.pop("lens")
                row["camera_from_animation"]=xyz;row["lens_from_animation"]=length
        keys=sorted(bank)
        elapsed=[bank[i]['s'] for i in keys if bank[i]['s']<220.]
        tick.append({"sector":i+1,"first":keys[0],"last":keys[-1],"frames":len(keys),"total_s":sum(p["s"] for p in bank.values()),
                     "median_s":round(float(np.median(elapsed)),3) if elapsed else 0.,
                     "mean_tail_s":round(float(np.mean(elapsed[-30:])),3) if elapsed else 0.})
    print('sequence status',tick,flush=True)
    if not complete:return tick
    points=[]
    for i in range(2):
        l,r=folder(i),folder(i+1)
        for v in [SECTORS[i+1][0],SECTORS[i][1]]:
            points.append(inspect_pair(v,l/("%04d.jpg"%v),r/("%04d.jpg"%v)))
    saved=[];current=None;diff=[];lum=[]
    for index in range(1,COUNT+1):
        file=locate(index)
        record=records[0 if index<=600 else 1 if index<=959 else 2][index]
        assert file.is_file()
        with Image.open(file) as im:
            assert im.size==(3840,2160)
            x=reduced(im)
        assert x.std()>3.1 and x.mean()>3. and x.mean()<246.,(file,x.std(),x.mean())
        lum.append(float(x.mean()))
        if current is not None:diff.append(float(abs(x-current).mean()))
        current=x
        saved.append(record)
    active_len=len({x['sha256'] for x in saved})
    assert active_len==COUNT
    rec=dict(master=digest(OUT),unique_frames=active_len,count=len(saved),fps=FPS,
         animation_readback_sha256=digest(sampled),telemetry="Raw render_write viewport pose retained separately. Animated coordinates come from the verified saved camera.",
         seconds=COUNT/FPS,dimensions=[3840,2160],source=read(PR/'镜头来源.json'),segments=tick,
         frame_proofs=saved,intersection=points,tail_delta=np.array(diff)[[599,958]],
         consecutive_mean_difference=np.percentile(diff,[0,25,50,90,99,100]),mean_lightness=np.percentile(lum,[0,25,50,90,100]),
         strongest_steps=[(int(i)+1,float(diff[i])) for i in np.argsort(diff)[-12:]])
    write(CHECK/'漫游全部帧核验.json',rec);print('overlaps',points,rec['tail_delta'],rec["consecutive_mean_difference"],flush=True)
    return rec
def encode():
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    # Read all source images as an ordered MJPEG elementary stream. There is no image interpolation.
    args=[ff,'-hide_banner','-y','-loglevel','warning','-filter_threads','5','-f','mjpeg','-framerate',str(FPS),'-i','pipe:0',
          '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
          '-an','-c:v','libx264','-preset','slow','-threads','14','-profile:v','high','-level:v','5.1','-x264-params','keyint=96:min-keyint=24:scenecut=0:aq-mode=3:aq-strength=0.77',
          '-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-colorspace','bt709','-color_primaries','bt709',
          '-color_trc','bt709','-metadata','title=中山大学南校园 · 伍沾德堂到北湖','-metadata','comment=Blender R16.2 / Guangzhou / © OpenStreetMap contributors / geometry render',str(VIDEO)]
    log=AUX/'成片编码.log'
    with log.open('wb') as f:
        proc=subprocess.Popen(args,stdin=subprocess.PIPE,stderr=f,stdout=f)
        try:
            for i in range(1,COUNT+1):
                proc.stdin.write(locate(i).read_bytes())
                if i%100==0:print('encode',i,flush=True)
        finally:
            proc.stdin.close();status=proc.wait()
    if status!=0:raise RuntimeError(log.read_text(errors='replace')[-1000:])
def movie(path=VIDEO):
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,'-hide_banner','-loglevel','info','-threads','10','-i',str(path),'-an','-vf','scale=192:108:flags=area','-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    log=AUX/'成片解码.log'
    with log.open('wb') as f:
        job=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=f)
        n=0;diff=[];means=[];current=None
        while True:
            raw=job.stdout.read(192*108*3)
            if not raw:break
            x=np.frombuffer(raw,np.uint8).reshape(108,192,3).astype(float)
            n+=1
            if current is not None:diff.append(float(abs(x-current).mean()))
            means.append(x.mean());current=x
        assert job.wait()==0
    data=log.read_text(encoding='utf8',errors='replace')
    head=next(l for l in data.splitlines() if 'Stream #' in l and 'Video:' in l)
    assert '3840x2160' in head and '24 fps' in head and n==COUNT and min(means)>3.
    rec=dict(file=path.name,sha256=digest(path),bytes=path.stat().st_size,decoder=head,frames=n,fps=24,seconds=n/24,
              min_max_frame_mean=[min(means),max(means)],frame_delta_quantiles=np.percentile(diff,[0,25,50,75,99,100]),
              strongest_steps=[int(i)+1 for i in np.argsort(diff)[-10:]],boundary_deltas=np.array(diff)[[599,958]])
    write(CHECK/'漫游成片回读.json',rec);print(rec,flush=True)
    # Real frames from the encoded file, kept in the visual audit.
    folder=VIS/'正片回读';folder.mkdir(exist_ok=True)
    frames=sorted(set([0,31,144,299,433,548,599,600,714,806,958,959,1033,1100,1210,1279,1396,1487]+rec['strongest_steps']))
    filt='select='+ '+'.join("eq(n\\,%d)"%j for j in frames)+',scale=1280:720:flags=area'
    subprocess.run([ff,'-hide_banner','-loglevel','error','-threads','10','-y','-i',str(path),'-vf',filt,'-fps_mode','vfr','-q:v','2',str(folder/'seen_%02d.jpg')],check=True)
    write(folder/'镜头索引.json',{f'seen_{i+1:02d}.jpg':j+1 for i,j in enumerate(frames)})
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('command',choices=['status','check','encode','decode','all']);a=p.parse_args().command
    if a=='status':inspect(False)
    if a in ('all','check'):inspect(True)
    if a in ('all','encode'):encode()
    if a in ('all','decode'):movie()
