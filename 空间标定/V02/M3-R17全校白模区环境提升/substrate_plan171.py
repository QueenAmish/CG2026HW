"""Recover continuous plant, clay and maintenance fields from R17. The planting exclusion mask
is for living shoots. It must never reveal a Blender default material at the shoreline."""
from phase171 import *
import numpy as np,shapely as sh
from scipy.ndimage import distance_transform_edt,gaussian_filter,zoom
from affine import Affine
from rasterio.features import rasterize
from shapely.geometry import shape,Point
GARDEN=ROOT/'园林'
SOURCE=GARDEN/'布局草案/layout_fields.npz'
def plan():
    rng=np.random.default_rng(171620)
    src=np.load(SOURCE)
    orig=src['upper_left_xy_m'];px=float(src['pixel_m'])
    domain=src['area'];dim=domain.shape
    grid=Affine(px,0.,orig[0],0.,-px,orig[1])
    geo=read(R09/'冻结空间索引.json')
    masks={x['properties']['id']:shape(x['geometry'])for x in read(GARDEN/'布局草案/layout_masks.geojson')['features']}
    images=[]
    def draw(geos):
        return rasterize(((sh.geometry.mapping(g),1)for g in geos if not g.is_empty),out_shape=dim,transform=grid,all_touched=False,dtype='uint8').astype(bool)
    support=draw([masks['campus']])
    hard=draw([masks['route_and_entry'],masks['nominal_road_context'],masks['sports_or_plaza']])
    footprint=draw([masks['building_footprints']])
    shore=src['water']
    trees=read(GARDEN/'接地复筛/tree_candidates.json')['proposed']
    txy=[(q['xy_z_m'][0],q['xy_z_m'][1],q['height_m'],q.get('diameter_m',.3))for q in trees]
    new=read(GARDEN/'北湖标志群落/北湖落位与旧植被修整.json.gz')
    txy.extend((v['xyz_m'][0],v['xyz_m'][1],v.get('height_m',6.),v.get('width_m',.4))for v in new['trees'])
    tree_root=np.zeros(dim,'f')
    for x,y,h,r in txy:
        cx=(x-orig[0])/px-.5;cy=(orig[1]-y)/px-.5
        radius=np.clip(float(r or .3)*1.4+float(h)*.028,.35,2.15)
        w=int(np.ceil(2*radius/px))
        i,j=int(round(cy)),int(round(cx))
        if not 0<=i<dim[0] or not 0<=j<dim[1]:continue
        imin,imax=max(0,i-w),min(dim[0],i+w+1)
        jmin,jmax=max(0,j-w),min(dim[1],j+w+1)
        yy,xx=np.ogrid[imin:imax,jmin:jmax]
        z=np.exp(-((xx-cx)**2+(yy-cy)**2)*px**2/max(radius**2,.13))
        patch=tree_root[imin:imax,jmin:jmax]
        np.maximum(patch,z,out=patch)
    # Interior aprons are hard only where an actual ground storey or explicit landing supports this use.
    foot_data=read(WORK/'门阶筛查对象.json');samples=np.load(WORK/'门阶筛查位置.npz')
    xyz=samples['xyz']
    ind=samples['owner'];entries=[]
    for i,v in enumerate(foot_data):
        if v['projection']>.06 and v['projection']<680 and not any(r in v['id'].lower()for r in ['b1-','underground','understructure','interior','emergency','garage']):
            sub=xyz[ind==i,:2]
            poly=sh.convex_hull(sh.multipoints(sub))
            if not poly.is_empty and poly.area <430.:entries.append(poly.buffer(.72))
    plugs=draw(entries)
    shade=src['shade'].astype('f')/255
    damp=src['moisture'].astype('f')/255
    grass=src['short_grass'].astype('f')/255
    soil=src['soil'].astype('f')/255
    near,field=distance_transform_edt(~domain,return_indices=True)
    near=(near*px).astype('f')
    def eased(a):a=np.clip(a,0,1);return a*a*(3.-2.*a)
    def project(v,extension):
        shift=v[field[0],field[1]]
        fallback=eased((near-.15)/4.6)
        return np.where(domain,v,shift*(1.-fallback)+extension*fallback)
    def noise(scale):
        a=gaussian_filter(rng.standard_normal(dim,dtype='f'),sigma=scale/px)
        return np.clip(a/max(float(np.std(a)),.0001),-2.,2.)
    broad=noise(5.6);fine=noise(.86)
    chm=gaussian_filter(np.clip(src['chm_height_m'].astype('f')/18.,0.,1.),sigma=1.23)
    water=distance_transform_edt(~shore).astype('f')*px
    at_edge=np.exp(-water/3.4)
    free_to_road=distance_transform_edt(~hard).astype('f')*px
    free_to_plinth=distance_transform_edt(~footprint).astype('f')*px
    wear=np.exp(-free_to_road/.91)
    lawn=src['lawns'].astype('f')
    shade=np.maximum(project(shade,.59*chm),chm*.24)
    shade=np.clip(gaussian_filter(shade,.59)+.049*broad,0.,.93)
    damp=np.clip(.71*project(damp,.25+.21*shade+.33*at_edge)+.29*(.23+.22*shade+.46*at_edge)+.02*broad,.116,.89)
    collar=np.maximum(tree_root,src['root_collars'].astype('f')/255.)
    soil=np.clip(.61*project(soil,.19+.37*shade+.45*collar+.13*wear)+.38*(.086+.56*shade+.48*collar+.17*wear)+.09*at_edge+.044*fine,0,1.)
    soil*=1.-.16*lawn
    grass=np.clip(.63*project(grass,1.-soil-.24*shade)+.37*(1.-soil-.24*shade+.05*broad),.045,1.)
    # Soft assignment on otherwise unclassified borrowed building plots:
    # preserve hard links and entry priority; no global colour based on age or a random seed.
    landing=distance_transform_edt(~plugs).astype('f')*px
    edge_walk=1.-eased((free_to_road-.28)/.92)
    at_door=1.-eased((landing-.44)/2.15)
    structure=1.-eased((free_to_plinth-.27)/1.7)
    mix_soft=np.clip((1.-.87*structure)*(1.-edge_walk)*(1.-at_door)+.09*fine,0,1)
    mix_soft=np.maximum(mix_soft,collar*.93)
    mix_soft=np.where(footprint,0.,mix_soft)
    mix_soft=np.maximum(mix_soft,at_edge*.94*(1.-at_door))
    mix_soft=np.maximum(mix_soft,lawn)
    mix_soft=np.clip(mix_soft,0.,1.)
    shade_walk=np.clip(.5*shade+.27*chm+.19*at_edge+.081*fine,0,1)
    litter=np.clip(.48*collar+.55*shade+.22*at_edge+.05*fine+.043*broad,0,1.)
    service=np.clip(.24+.21*broad+.052*fine+.29*at_door+.08*edge_walk,0.,1.)
    rgb=np.stack((grass,shade,damp,soil),axis=2)
    age=np.stack((mix_soft,shade_walk,litter,service),axis=2)
    for data in (rgb,age):assert np.isfinite(data).all()
    profile=PLAN/'连续生境.npz'
    np.savez_compressed(profile,habitat=np.rint(np.clip(rgb,0,1)*255).astype('uint8'),
                         context=np.rint(np.clip(age,0,1)*255).astype('uint8'),upper=orig,px=px)
    invalid=(~domain)|(src['moisture']<=14)
    report={'baseline':digest(SOURCE),'map':digest(profile),'shape':dim,'pitch_m':px,'min_blue':float(damp.min()),'upper':orig,
        'pixels_before_mask_off':int((invalid&support).sum()),'pixels_after_zero_fallback':int((damp<.055).sum()),
        'semantics':'前一项统计含建筑内部、水体与硬铺的禁种像元，不是可见白斑面积。仅已核绿色和可恢复的场地槽消费生境。独立保留真实地被与禁种遮罩。',
        'base_map':['短草叶色','冠下遮阴','相对湿润','红褐土与落叶'], 'context':['软地权重','铺面雨印','落叶倾向','修缮分区变化'],
        'locked_inputs':['R09 场地','园林原禁种栅格','现状植物坐标','348 西阶、389 西口及 049 地坪'],
        'inputs_inferred':'冠下小生境和缺测地段均为风格推测。植草来源位置与位置审批不变。'}
    write(VER/'生境与地表材质判据.json',report)
    print('continuous field',dim,report['pixels_before_mask_off'],report['pixels_after_zero_fallback'],flush=True)
if __name__=='__main__':plan()
