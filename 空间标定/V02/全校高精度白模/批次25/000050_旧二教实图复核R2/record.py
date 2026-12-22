"""Preserve the R1 source manifest. Only explicit R2 observations and assumptions are changed."""
from position import *
def verify_old():
 bank=load('撤回首版与改版依据.json')
 assert all((OLD/k).exists()and sha(OLD/k)==v for k,v in bank['immutable'].items())
 return len(bank['immutable'])
def make():
 count=verify_old()
 e=load(OLD/'evidence.json');e['display_revision']=REV
 fn=load('CAD原图量读.json')
 old=load('撤回首版与改版依据.json')
 e['records']=[v for v in e['records']if v['id']!='DESIGN']
 for r in e['records']:
  if r['id']=='R07':r['visible_alternative']='https://edu.sina.cn/sa/2007-11-23/detail-ikftpnny8763760.d.html?vt=4'
  if r['id']=='R171':r['locator']='R17 总装前通路复核/场地索引.json、同版公共三角面及实网格/000043.blend。045仅作北侧原体量参照。'
 e['records'] += [
  dict(id='CAD21',state='documented',title='2021 年南校园逸仙路、岭南路西段道路维修工程逸仙路东侧围蔽方案',url=old['reference'],publisher='中山大学总务部',sha256=fn['file_sha256'],locator='附图第1页。以336正北的独立B、东邻339和西面逸仙路对位。主体56642，南接体56834，四角黑点35224至35227，东西短梯30907至30913与30917至30924。',limit='B、336和1956可读。未见户门、升阶方向箭头、断面与标高，不据图认定房号或使用权限。',distribution='link_only'),
  dict(id='FIT',state='photo_estimated',title='五邻座锚点相似拟合',locator='CAD原图量读.json 和 建造前骨架.png',rms_m=fn['RMS_m'],limit='个别邻栋中心残差超过3m。缘由可能包括制图误差、建筑中心口径与投影差异。原位贴合另读实网。'),
  dict(id='WALL336',state='measured',title='禁脚本重开 336 北墙工程实网',sha256=load(OLD/'R171.336.north.json')['source_sha256'],locator='R17_Out_000043，旧数学楼北面新接点及东西两组窗。',limit='北墙是已验数字模型。窗位不能当作已证实的现况。'),
  dict(id='R1',state='documented',title='撤回版本的同栋构造与实座记录',locator='撤回首版与改版依据.json',immutable_count=count,model_sha256=old['immutable']['model.blend'],scope='作为同址修订基线，复用于单件椅、音响、推拉板、讲桌、檐瓦和工艺，撤销北门、原体型和东端舞台布局。'),
  dict(id='DESIGN',state='inferred',title=REV+'单层讲厅',locator='资料与建模依据.md、建造前骨架.png、原位有效占地.geojson、contacts_R172.json',supports=['两列短梯由南往北上，各自在顶平台折向东西门，南中设门接开敞四柱廊，两侧下阶止于公面。','讲台北置。12 排，首排16、中七排各20、后四排各21，合计240实席。门扇、遮阳、开间、厅内布局、台基、台高与设备位置均为显示推定。']) ]
 e.update(frontage='西侧联系逸仙路前地，东侧联系院内支路。两侧门位和上行方向推定。南廊只通厅内和两侧院落，336北墙不改。',elevations_design_m=dict(floor=FLOOR,dais=FLOOR+.30,original_display_roof=C['display_roof_z_m']),
          sheet_labels=dict(main='336',year='1956',type='B',scope='在图纸上出现，未单独认定楼号、竣工年和结构。'))
 write('evidence.json',e)
if __name__=='__main__':make()

