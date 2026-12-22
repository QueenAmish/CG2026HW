"""Build only from saved walk stations and explicit floor-level links. Verify after reopening."""
from context196 import *
from plan196 import modelinfo as data, revised as source
R=root196
delivery=target196
wr=journal
import csv,ast,base64,zlib,math
def make():
 routes=[]
 names={80:'279　护养院',81:'501　原第四寄宿舍',89:'304　美臣屋二号',91:'305　希伦高屋',115:'306　黑石屋',124:'277　校医院'}
 def route(n,lv,name,ids):
    rows=data(n)['paths']if n!=115 else read(source(115)/'完整通行复验.json')['proven_paths']
    by={r['id']:r for r in rows}
    raw=[];w=min(by[k]['clearance_m'] for k in ids)
    for k in ids:
        for p in by[k]['points']:
            if raw and math.dist(raw[-1],p)<.000001:continue
            if raw and math.dist(raw[-1],p)>1.2 and abs(raw[-1][2]-p[2])<.001:
                a=raw[-1];count=int(math.dist(a,p)/.5)
                raw+=[[(1-t)*x+t*y for x,y in zip(a,p)] for t in np.linspace(0,1,count+1)[1:-1]]
            raw.append(p)
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(raw,axis=0),axis=1))]
    assert np.all(np.diff(d)>0)
    routes.append(dict(title=names[n]+' · '+name,part=n,level=lv,pts=raw,cum=d.tolist(),inside=True,way='registered '+str(n),step=.25,legs=ids,clearance_m=w))
 route(91,'L2','北门至二楼会议室',['GATE','F-U','L2E1'])
 route(91,'L1','北门至接待室',['GATE','L1W1'])
 route(124,'L1','北门至挂号候诊',['campus-north-entry-L1'])
 route(124,'L2','北门经东楼梯到二层',['campus-north-east-stair-L2'])
 route(124,'L3','西楼梯至三楼诊室',['campus-north-west-stair-L3','L3-S03-access'])
 for j in [1,2,3]:route(80,'L'+str(j),'康乐路至'+str(j)+'层',['Kangle-to-L'+str(j)])
 route(89,'L1','北门至讨论室',['street','L1N2'])
 route(89,'L2','北门到二层',['street','L1-L2'])
 route(89,'A1','北门至阁楼',['street','L1-L2','L2-A1'])
 route(89,'B1','北门至地窖',['street','lower'])
 for lv in ['F1','F2','F3','B1']:route(115,lv,'西门至 '+lv,['west-outdoor-to-'+lv])
 route(81,'L1','北门到 103 室',['north-path-to-L1','room-L1-103'])
 for j in (2,3):route(81,'L'+str(j),'北廊至'+str(j)+'层',['entry-to-L'+str(j)])
 route(80,"B1","西翼半地下层",["Kangle-to-B1"])
 return routes
def write(routes):
 lines=(here/'中央草坪巡览.py').read_text('utf8').splitlines()
 src=next(r for r in lines if r.startswith('PACK='))
 existing=json.loads(zlib.decompress(base64.b85decode(ast.literal_eval(src[5:]))))
 newdata=existing+routes
 lines[lines.index(src)]='PACK='+repr(base64.b85encode(zlib.compress(json.dumps(newdata,ensure_ascii=False,separators=(',',':')).encode('utf8'),9)).decode('ascii'))
 body='\n'.join(lines)+'\n'
 body=body.replace("        box.prop(p,'mode',expand=True)","        if not r.get('inside'):box.prop(p,'mode',expand=True)")
 body=body.replace("if fly else (.79 if route.get('inside')else 3.2)","if fly else (.60 if route.get('part') else .79 if route.get('inside')else 3.2)")
 body=body.replace("route:EnumProperty(name='校道'","route:EnumProperty(name='漫游路线'")
 body=body.replace("中轴草坪 R19.2 · 九条路线","中轴 R19.6 · 29 条路线")
 body=body.replace("if r.get('inside') and not any(c.name.startswith('P000005') for c in ctx.scene.collection.children_recursive):","if r.get('part'):")
 body=body.replace("box.label(text='此分区可能未启用室内，请打开总图',icon='INFO')","box.label(text='目的层　'+r['level']+'　·　眼高建议 1.63 m',icon='INFO')")
 body=body.replace("return bool(ctx.scene.get('r190_edition'))","return bool(ctx.scene.get('source194') or ctx.scene.get('r190_edition'))")
 body=body.replace("not ctx.scene.get('r190_edition'):return","not (ctx.scene.get('source194') or ctx.scene.get('r190_edition')):return")
 compile(body,'校园与入楼巡览.py','exec')
 (R/'校园与入楼巡览.py').write_text(body,'utf8')
 (R/'去中轴漫游.cmd').write_text((here/'去中轴漫游.cmd').read_text('utf8').replace(model.name,delivery.name).replace('中央草坪巡览.py','校园与入楼巡览.py'),'utf8')
 wr('室内外连续路径',routes)
 with (R/'漫游路线.csv').open('w',encoding='utf-8-sig',newline='')as f:
    writer=csv.writer(f);writer.writerow(['序号','路线','长度（米）','终点层位','脚面控制站'])
    for j,q in enumerate(newdata):writer.writerow([j+1,q['title'],round(q['cum'][-1],3),q.get('level',''),len(q['pts'])])
if __name__=='__main__':write(make())
