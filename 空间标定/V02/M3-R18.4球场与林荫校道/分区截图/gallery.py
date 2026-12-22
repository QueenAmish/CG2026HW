from views import *
import json
sections=[['松园湖与管理学院','北湖、学人馆、新体育馆、松涛园'],['东区宿舍院落','四墩院落、东区宿舍、东侧球场'],['图书馆西侧','第一教学楼、中央草坪、南校园图书馆'],['西大球场','西侧住宅院落、研究生饭堂、西大球场'],['怀士堂','怀士堂、马丁堂、格兰堂、逸夫文化艺术中心'],['园东湖对岸球场','园东湖、英东体育场、湖畔球场'],['园西湖与教工活动中心','园西湖、教工活动中心、科技园'],['生命科学学院与南区路肩','中山楼、第三教学楼、生命科学学院、外国语学院']]
def setup():
 items=[]
 for i,(name,_,_,_)in enumerate(AREAS):
    tag=name[:2];opts=sorted((ROOTC/'实景机位').glob(tag+' *.png'));q=next((v for v in opts if v.stem[3:]in ('中山楼东门','英东田径场与球场','图书馆西门引道')),opts[0]if opts else None)
    bonus=next((v.relative_to(ROOTC).as_posix()for v in opts if v!=q),'')
    a='各区鸟瞰/'+name+'.png';b=q.relative_to(ROOTC).as_posix()if q else ''
    items.append([tag,name[3:],a,b,sections[i][1],q.stem[3:]if q else sections[i][0],bonus])
 template=(ROOTC/'layout.htm').read_text('utf8')
 (ROOTC/'分区截图.html').write_text(template.replace('@@items@@',json.dumps(items,ensure_ascii=False)).replace('@@points@@',json.dumps(read(ROOTC/'记录/索引.json'),ensure_ascii=False)),'utf8')
if __name__=='__main__':setup()
