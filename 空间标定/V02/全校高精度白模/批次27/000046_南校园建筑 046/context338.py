"""Read-only R17.2 signatures. Preserve source triangles and provenance for the sample window.
Run with system Python from this directory. The single-building files do not write to the map.
"""
from pathlib import Path
import numpy as np,json,hashlib
ROOT=Path(__file__).resolve().parent
src=ROOT.parents[2]/'M3-R17全校白模区环境提升/工作/精修/总图签名复读'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(path):return json.loads(path.read_text('utf8'))
def main():
    sc=load(src/'受检场景.json')
    site=load(ROOT/'R17原位设计.json')
    assert sc['terrain']==site['source']
    lo=np.array(site['center'])-[41,38];hi=np.array(site['center'])+[50,38]
    rec=dict(input='工作/精修/总图签名复读/受检场景.json',scene=sc['scene'],terrain=sc['terrain'],
       terrain_digest=sc.get('primary_mesh_digest'),blender=sc['blender'],bounds=[lo.tolist(),hi.tolist()],
       inputs=[],method='邻域 AABB 相交的实际三角面，保留源坐标和原三角面号。用于重开近景和地面复核，不写回单栋或总图建筑集合。')
    tri=[];mat=[];source=[];face=[];row=[]
    for v in sc['fields']:
        if not v['key'].startswith(('CAMPUS/TERRAIN/','R172/APPROACH/')):continue
        if (np.asarray(v['hi'][:2])<lo).any() or (np.asarray(v['lo'][:2])>hi).any():continue
        path=src/v['file']
        h=sha(path)
        data=np.load(path)
        xyz=data['tri'];ids=np.flatnonzero((xyz[:,:,:2].max(1)>=lo).all(1)&(xyz[:,:,:2].min(1)<=hi).all(1))
        if not len(ids):continue
        source.append(np.full(len(ids),len(rec['inputs']),dtype='i'))
        rec['inputs'].append(dict(key=v['key'],file=v['file'],sha256=h,signed_source=v['sha'],
             slots=v['slots'],source_index=v.get('source_index'),samples=len(ids)))
        print(v['key'],len(ids),len(xyz),v['sha']==h)
        tri.append(xyz[ids]);mat.append(data['mat'][ids]);row.append(ids);face.append(data['face'][ids])
    path=ROOT/'总图实面_R172.npz'
    np.savez_compressed(path,tri=np.concatenate(tri),mat=np.concatenate(mat),source=np.concatenate(source),
                        row=np.concatenate(row),face=np.concatenate(face))
    rec['sha256']=sha(path)
    (ROOT/'总图实面_R172.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':main()
