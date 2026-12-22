from views197 import *
facts={
'axisN':('逸仙路向北','西缘排水，东侧树根边停放小型两轮车，有随车包裹。','车型、车身色、篮筐、物品与排水件细部按可见尺度补，留出中间通路。'),
'501N':('501 北门','入口左侧有带后视镜、车篮和防护罩的小车。右窗下可见一段红色立管和阀件。','车位偏距、石板范围、车篮物件、管线埋深和车色均按比例推定。不抄录车牌。'),
'MT-W1':('马丁堂西南向东北','西墙沿线多辆带车篮的自行车，有后货架、挡泥板、斜撑。附近可见竖向绿白导向。','仅复建西侧停放与导向，车数、漆色、停车围边和导向字为显示推定。'),
'277NW':('门诊部西北树下','北门旁有绿色尖顶折叠棚、木靠背椅和黄车。','展示照片拍摄时的临时布置。桌面文具、棚架尺寸、厂牌、位置与伸缩件细部为推定。'),
'279SW':('护养院西侧','坡道对侧草地有双立柱绿框、白板、暗红分栏和方向标识。','按近照可辨形式做简化导向，不虚构楼层科室或对外开放信息。'),
'305NW':('希伦高屋西北角','棕榈下有细小绿植，墙前低矮杆件及细绳。','近地引导和幼树支撑位置按花带及根颈推定。'),
'reading':('图书馆、黑石屋林径','R19.6 已有木石长凳。现场资料未提供凳面摆放示例。','书、袋、随行杯、布帽与收拢的雨具均为日常情境推定，与原凳面回读后定位。'),
'avenue':('怀士堂前林下','原件有林下木石凳，校内林荫校道照片另见黄筒分类设施。','仅参考同校设施语言，位置与车、分类设施为推定，不能视作怀士堂同址拍摄。')}
def run():
 assert sha(target196)==basehash==load197('原场地预审')['sha']
 out={'source':basehash,'region':'R19.6 原片区','edition':'R19.7','positions':views197(),'refs':{}}
 for k,(where,known,extra)in facts.items():
    src=dict(where=where,seen=known,approx=extra,level='inferred')
    if k in readback('方位与原照'):
        a=readback('方位与原照')[k];p=root196/a['file'];assert sha(p)==a['sha256']
        src.update(level='photo_estimated',date=a['date'],link=a['source'],author=a['author'],license=a['license'],rights=a['rights'],local=a['file'],sha256=sha(p))
    if k=='MT-W1':
        d=D.parent/'全校高精度白模/批次01/000004_马丁堂';r=next(r for r in read(d/'evidence.json')['records']if r['id']==k);p=next((d/'开放原图').glob('MT-W1*jpg'))
        src.update(level='photo_estimated',date=r['era'],link=r['url'],author=r['publisher'],license='CC BY-SA 4.0',rights='https://creativecommons.org/licenses/by-sa/4.0/',local='实景/MT-W1.jpg',sha256=sha(p))
    if k=='avenue':src.update(link=read(D/'私有取证/补图192/sources.json')['lane192_7']['page'],date='未定',sha256=sha(D/'私有取证/补图192/lane192_7.jpg'))
    out['refs'][k]=src
 dump(root197/'evidence.json',out)
 desc='# R19.7 · 日常物件依据\n\n使用 R19.6 同一坐标的总图、校道、绿地、踏步和长凳。重开过的工程指纹、入口连续性、建筑及地面抽样见 [原场地预审](核验/原场地预审.json)。本轮变更限于室外陈设与两处停放接地。护养院已有的两辆车、陈寅恪故居像旁已有铭牌均保留。\n\n'
 for k,r in out['refs'].items():
    title=r['where'];title=('['+title+']('+r['link']+')') if r.get('link')else title
    desc+='### '+title+'\n\n'+r['seen']+r['approx']+'\n\n'
    if r.get('author'):desc+=r['author']+'，'+r['date']+'，['+r['license']+']('+r['rights']+')。\n\n'
 (root197/'资料与建模依据.md').write_text(desc,'utf8')
if __name__=='__main__':run()
