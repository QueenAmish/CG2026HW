"""Inventory the saved release lineage, the accepted registry and the actual current source receipts."""
from project162 import *
from collections import Counter
from zipfile import ZipFile
import os,re
B=V02/"全校高精度白模"
REPO=V02.parents[1]
def run():
    tasks=read(B/"全校建筑推进台账.json")
    parts=tasks["parts"];state=Counter(q["state"] for q in parts)
    acts=[]
    for q in parts:
        directory=q.get("active_model_directory") or q.get("directory")
        if not directory:continue
        active=B/directory
        row={"part":q["part_id"],"status":q["state"],"path":directory}
        for label in ("主审回读.json","model.json","evidence.json"):
            if (active/label).is_file():
                try:t=read(active/label)
                except (ValueError,UnicodeError):continue
                row[label]=digest(active/label)
                if label=="主审回读.json":row["review"]=t.get("passed")
                if label=="model.json":row["name"]=t.get("name");row["rooms"]=len(t.get("rooms",[]))
        acts.append(row)
    inventory=[];types=Counter();sums=Counter();receipt=[];releases=[]
    for path,sub,files in os.walk(REPO):
        p=Path(path)
        sub[:]=[child for child in sub if child not in (".git","__pycache__","node_modules",".venv",".codex","临时环境") and (p/child)!=ROOT]
        for name in files:
            f=p/name;key=str(f.relative_to(REPO)).replace(chr(92),"/")
            try:size=f.stat().st_size
            except OSError:continue
            tag=f.suffix.lower()
            types[tag]+=1;sums[tag]+=size
            if tag==".zip" and (f.parent==V02 or f.parent==B or '交付' in name):
                try:
                    with ZipFile(f) as arc:
                        lst=arc.namelist()
                        releases.append({"name":key,"bytes":size,"count":len(lst),"scenes":[v for v in lst if v.endswith(".blend")][:6]})
                except Exception as exc:releases.append({"name":key,"error":str(exc)})
            if tag=='.md' or (tag=='.json' and re.search('交付|归档|验收|主审|重开|施工|复核|报告|接合|台账|证据|修复|指纹',name)):
                try:
                    raw=f.read_bytes()
                    t=raw.decode('utf-8-sig')
                    row={"file":key,"bytes":size,"hash":__import__('hashlib').sha256(raw).hexdigest()}
                    if tag=='.md':row["headings"]=[text.lstrip('# ').strip()[:72] for text in t.splitlines() if text.startswith('#')][:9]
                    elif size<35000000:
                        a=json.loads(t)
                        if isinstance(a,dict):
                            row['fields']=list(a.keys())[:15]
                            for field in ["passed","state","geometry_revision","scene_sha256","zip","sha256"]:
                                if isinstance(a.get(field),(str,int,bool)) and len(str(a[field]))<170:row[field]=a[field]
                        elif isinstance(a,list):row["items"]=len(a)
                    receipt.append(row)
                except Exception as exc:receipt.append({"file":key,"error":str(exc)[:180]})
    main=read(R16/"西廊近景R16.1/交付压缩包复核.json")
    assert main["passed"] and any(q["sha256"]==BASE_HASH for q in main["reopened"])
    assert digest(BASE)==BASE_HASH
    write(CHECK/"项目交付与验收索引.json",{"registry":state,"rows":acts,"types":types,"size_by_extension":sums,"delivery":releases,
       "readbacks":receipt,"latest_reopened":main,"notes":"The repository queue records building acceptance. A re-opened package is not an additional human approval."})
    print("registry",state,"known",len(acts),"zip",len(releases),"receipts",len(receipt),"unreadable",sum('error' in v for v in receipt),"all",sum(types.values()),flush=True)
if __name__=='__main__':run()
