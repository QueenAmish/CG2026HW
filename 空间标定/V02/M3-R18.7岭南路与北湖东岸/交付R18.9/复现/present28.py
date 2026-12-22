from guide28 import *
from urllib.parse import quote
links={
'stores':[['沿街走拍 · 07:38','https://www.bilibili.com/video/BV1eh4y1F72y/?t=458'],['商铺招租资料','https://zwc.sysu.edu.cn/article/616']],
'shop':[['羊城通旧照','https://m.thepaper.cn/newsDetail_forward_5048545'],['351 首层招租','https://zwc.sysu.edu.cn/article/550']],
'post':[['服务站旧照','https://www.jubaowu.com.cn/img/jubaowuliu7.jpg'],['学校总务部','https://zwc.sysu.edu.cn/article/473']],
'school':[['2021 年航拍','https://www.bilibili.com/video/BV1Y3411i7wY/?t=340'],['学校地图','https://mkszyxy.sysu.edu.cn/docs/2025-08/20250822104843103331.pdf#page=1']],
'tennis':[['校工会场地记录','https://zdgh.sysu.edu.cn/article/2317'],['2024 年航拍 · 02:53','https://www.bilibili.com/video/BV12mydYWE2o/?t=173']],
'itf':[['ITF 网球规则','https://www.itftennis.com/media/7221/2025-rules-of-tennis-english.pdf#page=36']],
'tank':[['校方报道','https://www.sysu.edu.cn/news/info/2161/1315951.htm'],['智能水池','https://soet.sysu.edu.cn/zh-hans/indemnification/zhinengshuichi']],
'song':[['开业时的南弧照片','https://mp.weixin.qq.com/s/n6Dnd1btVYhB-0SHPOdkvw']],
'spring':[['总务部食堂介绍','https://zwc.sysu.edu.cn/article/219'],['维修施工范围','https://zwc.sysu.edu.cn/node/740']],
'lake':[['2021 年工程图出处','https://zwc.sysu.edu.cn/article/377'],['2021 年航拍','https://www.bilibili.com/video/BV1Y3411i7wY/?t=443']],
'hall':[['学院建筑沿革','https://ce.sysu.edu.cn/zh-hans/SchoolIntro/LuDaHall'],['维修公告','https://zwc.sysu.edu.cn/article/543']],
'hall2':[['校友会沿革资料','https://edf-edaao.sysu.edu.cn/article/622']],
'west':[['西片航拍 · 00:48','https://www.bilibili.com/video/BV1Y3411i7wY/?t=48']]}
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
def main():
 data=pictures()
 data=sorted(data,key=lambda q:q['zone'])
 html=(W/'sights28.html').read_text('utf8')
 for mark,text in [('MAP',index_map()),('DATA',dump(data)),('ZONES',dump(titles)),('ROUTES',dump(read(TALK/'巡览路线.json'))),('LINKS',dump(links))]:
    html=html.replace('{{'+mark+'}}',text)
 out=RELEASE/'南校园实走.html';out.write_text(html,'utf8')
 write(TALK/'实走图册.json',data)
 print(len(data),sum(bool(r['before'])for r in data),data[0],flush=True)
if __name__=='__main__':main()
