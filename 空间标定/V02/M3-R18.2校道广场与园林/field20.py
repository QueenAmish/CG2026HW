import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
from mathutils import Vector
def readfield(src,tag):
 s=op(src);s.view_layers[0].update()
 dg=bpy.context.evaluated_depsgraph_get()
 field=TMP/tag;field.mkdir(exist_ok=True)
 rows=[];decor=[];cams={};bg=[]
 known={x['key']for x in GRID}
 from shader_walk171 import colors
 for ob in s.objects:
    k=str(cid(ob));name=ob.name
    if ob.type=='CAMERA' and ob.get('r17_anchor'):
        cams[ob['r17_anchor']]=[ob.matrix_world.translation[:],(ob.matrix_world@Vector((0,0,-10)))[:],ob.data.lens]
    if ob.type!='MESH' or ob.hide_render or not len(ob.data.polygons):continue
    if code(ob) in CODES or code(ob)=='SCX339':continue
    if k.startswith(('R17/AMENITY/','R17/SPORT/','CAMPUS/R07/NORTH/PAIFANG/','SYSU/R172/','R18/NETWORK/KERB','M4.YD','R172/PLANT/ROOTS')):
        box=np.array([ob.matrix_world@Vector(q)for q in ob.bound_box]);decor.append([k,name,box.min(0),box.max(0)])
        if not k.startswith('R18/NETWORK/KERB'):continue
    if not (k in known or k.startswith(('R18/NETWORK/','R15/NORTH/','R15/CITY/GROUND/','R171/ROAD/','CAMPUS/OPEN/way/262345156','R17/EAST-LAKE','CAMPUS/R17/ROAD/','R17/LINGNAN','R171/BRIDGE/','R11/PAVING','R04/road','R03-CAMPUS','R12/ROAD')) or (k.startswith('SYSU-SC/B3A-01')and ('EASTBANK'not in k or 'paver'in k or 'bedding'in k)) or k.startswith('R182/')):
        if 'tree'not in k.lower()and len(bg)<10000:
            box=np.array([ob.matrix_world@Vector(q) for q in ob.bound_box]);bg.append([k,name,box.min(0),box.max(0)])
        continue
    ev=ob.evaluated_get(dg);m=ev.data
    if not m or not len(m.polygons):continue
    slots=[p.material.name if p.material else '' for p in ev.material_slots]
    v=xyz(ev).astype('f');m.calc_loop_triangles();a=np.empty((len(m.loop_triangles),3),'i');mi=np.empty(len(a),'i')
    m.loop_triangles.foreach_get('vertices',a.ravel());m.loop_triangles.foreach_get('material_index',mi)
    center=np.ptp(v,axis=0)
    key=f'f{len(rows):04d}.npz'
    np.savez(field/key,v=v,f=a,i=mi)
    rows.append(dict(key=k,name=name,file=key,lo=v.min(0),hi=v.max(0),slots=slots,tri=len(a),original=k in known,visible=ob.visible_get(),sha=digest(field/key),lib=ob.library.filepath if ob.library else 'local'))
 write(field/'list.json',dict(master=digest(src),fields=rows,decor=decor,cams=cams))
 write(field/'misc.json.gz',bg)
 print('recorded',len(rows),sum(z['tri']for z in rows),'decor',len(decor),len(bg),'missing',len(known-{z['key']for z in rows}),flush=True)
if __name__=='__main__':readfield(CAMPUS,'before')
