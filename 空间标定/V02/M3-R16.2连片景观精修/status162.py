from project162 import *
from datetime import datetime,timezone
import json,sys,shutil
from statistics import median
from spool162 import folder,PR,SECTORS
def sample(save=False):
    rows=[];unique=set();remaining=0.
    for i,(start,end,_,_) in enumerate(SECTORS):
        src=folder(i)/'帧记录.jsonl'
        if not src.exists():continue
        frames={}
        for l in src.read_text('utf8').splitlines():
            try:
                t=json.loads(l)
                p=src.parent/('%04d.jpg'%t['frame'])
                if p.exists() and p.stat().st_size>30000:frames[t['frame']]=t
            except (KeyError,ValueError):continue
        if not frames:continue
        unique.update(frames);last=list(frames.values())[-30:]
        tail=[t['s']for t in last if t['s']<240.]
        rows.append({"segment":i+1,"first":min(frames),"last":max(frames),"observed":len(frames),"tail_s":round(median(tail),2) if tail else 0.,
                 "last_utc":datetime.fromtimestamp(last[-1]['utc'],timezone.utc).isoformat(timespec="seconds"),
                 "remaining_segment_frames":end-max(frames)})
    through=0
    while through+1 in unique:through+=1
    got=sum(len(read(q).get("views",{})) for q in VIS.glob("定稿*/出图记录.json"))
    summary=dict(at=datetime.now(timezone.utc).isoformat(timespec="seconds"),sha=read(CHECK/"完整母版.json")['sha'],
        unique_frames=len(unique),through=through,seconds=round(through/24.,3),remaining=1488-through,
        segments=rows,cycles_stills=got,space_GiB=round(shutil.disk_usage(ROOT).free/2**30,1))
    if save:write(CHECK/'离线制作检查点.json',summary)
    print(json.dumps(summary,ensure_ascii=False))
if __name__=="__main__":sample('--save' in sys.argv)
