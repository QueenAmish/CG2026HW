"""Snapshot native, individually approved-to-test receiving libraries, never move a part."""
import sys,json,hashlib
from phase171 import *
from collections import Counter
DEST=EXPORT/'新增入图库'
COORDS=EXPORT/'新增构件'
PLANIN=VER/'新增入库签名.json'
def intake(selected,batch='25'):
    placed=read(PLANIN)['placements']if PLANIN.exists()else {}
    files={r['part_id'][-6:]:HIGH/r['directory']for r in read(LEDGER)['parts']if r.get('batch')==batch}
    DEST.mkdir(exist_ok=True);COORDS.mkdir(exist_ok=True)
    frozen={i['part_id'][-6:]:i for i in read(TEMP/'R09签名台账正本.json')['parts']}
    if batch=='SC':
        home=HIGH/'补录01/SCX339_一九一五原附小';files['SCX339']=home
        task=read(home/'现场补录任务.json')
        frozen['SCX339']={h:task['working_'+h]for h in ['part_id','entity_id','geometry_revision']}
        assert not task['approved']
    for k in selected:
        home=files[k]
        doc=read(home/'model.json')
        ep=home/'evidence.json'
        data=read(home/'contacts_R172.json')
        assert doc['part_id'][-6:]==k and all(doc[j]==frozen[k][j]for j in ['part_id','entity_id','geometry_revision'])
        assert len(doc['control_points'])>=3 and len(doc['site_contacts'])>=3 and doc['rooms']and doc['paths']
        assert (home/'资料与建模依据.md').exists()and ep.exists()
        assert digest(home/'contacts_R172.json')==read(PLAN/'入户全图接合172.json')['contact_sha'][k],k
        v=read(ep);scene=home/'scene.blend'
        signature=copy_verified(scene,DEST/(k+'.blend'))
        body={'model':doc,'contact':data}
        out=COORDS/(k+'.json.gz');write(out,body)
        row=dict(batch=batch,code=k,folder=home.name,source_sha=digest(home/'model.blend'),library_sha=signature,
            doc_sha=digest(out),evidence_sha=digest(ep),basis_sha=digest(home/'资料与建模依据.md'),contact_sha=digest(home/'contacts_R172.json'),
            controls=len(doc['control_points']),supports=len(doc['site_contacts']),levels=len(doc['levels']),paths=len(doc['paths']),rooms=len(doc['rooms']),
            state='in_map_reopen_pending_review',geometry_revision=doc['geometry_revision'],part_id=doc['part_id'],entity_id=doc['entity_id'])
        placed[k]=row
        print(k,row['levels'],row['rooms'],row['controls'],row['library_sha'][:13],flush=True)
    write(PLANIN,dict(placements=dict(sorted(placed.items())),base=digest(SURF),origin='V01',native=True,profile=None))
if __name__=='__main__':intake([q.zfill(6)for q in sys.argv[2:]],sys.argv[1])
