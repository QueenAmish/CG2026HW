"""Plot the interpreted 2021 works-plan control rectangles in the project grid.
The article is a traffic enclosure plan with no surveyed definition for its red line.
Pixel coordinates are manually inspected red stroke centres, not a CAD survey.
"""
from pathlib import Path
import numpy as np, json,hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
source=ROOT.parents[2]/'九栋待验工作-20261203/私有取证-347348/逸仙路东侧原图.pdf'
check=hashlib.sha256(source.read_bytes()).hexdigest()
assert check=='7fe6d14e17e4d158d4d77a14d5a575f7378c5432b2cfa2e6dd6982bb74fc64f5'
def read(f):return json.loads(f.read_text('utf8'))
def save(f,v):f.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
# First page viewed in two north-up windows. Coordinates start at top left in the rendered crop.
records={
 342:([(341,418),(637,475),(609,607),(315,549)],17,[924,788,978,830],42),
 343:([(550,24),(845,81),(818,213),(527,153)],17,[924,788,978,830],40),
 344:([(194,915),(562,984),(529,1143),(161,1072)],21,[965,724,1024,781],44),
 345:([(604,448),(977,522),(942,689),(571,612)],21,[965,724,1024,781],41)}
def prepared():
    rows=[];plan=[];target=[]
    for n,(uv,scale,rect,k) in records.items():
        sheet=(np.array(uv)/scale+rect[:2])*[1,-1]
        path=next((ROOT.parents[1]/'批次14' if n==343 else ROOT.parent).glob(f'{k:06d}_*'))
        base=read(path/'campus_input.json')
        xy=np.array(base['frozen_plan']['coordinates'][0][:-1])
        plan.append(sheet.mean(0));target.append(xy.mean(0))
        rows.append((n,path,base,sheet,xy))
    a=np.array(plan);b=np.array(target)
    center0=a.mean(0);center=b.mean(0);w=a-center0;z=b-center
    k=((w[:,0]+1j*w[:,1]).conjugate()*(z[:,0]+1j*z[:,1])).sum()/(w*w).sum()
    mat=np.array([[k.real,k.imag],[-k.imag,k.real]])
    return rows,center0,center,mat
def main():
    rows,c0,c,r=prepared()
    proj=lambda sheet:(sheet-c0)@r+c
    scale=float(np.linalg.norm(r[0]))
    result=dict(article='https://zwc.sysu.edu.cn/article/377',pdf_sha256=check,page=1,
           rule='V01 XY = ([pdf_x, -pdf_y]-source_middle) @ matrix + target_middle. 342–345 frozen polygon centroids, unweighted similarity fit.',
           source_middle=c0.tolist(),target_middle=c.tolist(),matrix=r.tolist(),scale_m_per_pt=scale,calibration=[])
    plt.rcParams.update({'font.family':'Microsoft YaHei','font.size':9.4,'axes.unicode_minus':False})
    fig,axs=plt.subplots(2,2,figsize=(12.6,8.15))
    for ax,(n,path,base,sheet,xy) in zip(axs.flat,rows):
        world=proj(sheet)
        lengths=np.linalg.norm(world-np.roll(world,1,axis=0),axis=1)
        a,b=map(float,[np.mean(lengths[[1,3]]),np.mean(lengths[[0,2]])])
        gap=np.linalg.norm(world.mean(0)-xy.mean(0))
        row=dict(number=n,part_id=base['part_id'],red_control_xy=world.tolist(),
                 measured_on_plan=[a,b],center_fit_gap_m=float(gap),raw_crop=records[n][:3],
                 state='inferred',scope='2021 施工示意图红线平面约束，非测量成果，墙基或檐口口径不明')
        result['calibration'].append(row)
        def plot(points,col,caption,width=1.74,dashes='solid'):
            points=np.array(points);pts=np.vstack([points,points[0]])
            ax.plot(*pts.T,lw=width,color=col,label=caption,ls=dashes)
        plot(xy,'#9b7139','冻结 R001',3.5)
        if n!=343:
            v=read(path/'R17原位设计.json');basis=np.array(v['basis']);ctr=np.array(v['center'])
            plot(v['world_walls']['coordinates'][0],'#325666','建造墙基',1.3)
            a0,b0=np.array(v['half'])+{342:(.57,.831),344:(.783,.783),345:(.819,.819)}[n]
            roof=np.array([[-a0,-b0],[a0,-b0],[a0,b0],[-a0,b0]])@basis+ctr
            plot(roof,'#528b7b','主屋面水平边界',1.1,'dotted')
            ax.scatter(*v['entry'][:2],c='#325666',s=29,marker='^',label='推定门轴')
            row['wall_xy']=v['world_walls']['coordinates'][0];row['roof_xy']=roof.tolist()
            row['entry']=v['entry']
        plot(world,'#c3483c','2021 示意红框',1.8,'dashed')
        ax.set_title(f'{n} 栋    红框折算约 {a:.2f} × {b:.2f} m     楼心拟合差 {gap:.2f} m')
        cx,cy=xy.mean(0)
        ax.set_xlim(cx-12.6,cx+12.6);ax.set_ylim(cy-8.72,cy+8.42);ax.set_aspect('equal')
        ax.grid(alpha=.19)
    handles,labels=axs.flat[0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=5,loc='lower center')
    fig.suptitle('附小斜列  ·  V01 米制同点核对    /    施工围蔽红线未标墙基、檐口定义，门阶未逐栋标注',fontsize=15)
    fig.tight_layout(rect=(.01,.043,.99,.983));fig.savefig(ROOT/'施工图控制线与檐墙叠图.png',dpi=128);plt.close(fig)
    result['fit_max_m']=max(v['center_fit_gap_m'] for v in result['calibration'])
    for n,path,*_ in rows:
        if n==343:continue
        record=next(it for it in result['calibration'] if it['number']==n)
        save(path/'2021红框同位候选.json',dict(placement=record,pdf_sha256=check,
                    fit_max_m=result['fit_max_m'],scale_m_per_pt=scale,source='https://zwc.sysu.edu.cn/article/377',
                    note='四栋无旋切、无各栋缩放的统一相似配准，原 PDF 可复查。推定的檐口单独记。'))
        evidence=read(path/'evidence.json')
        for q in evidence['records']:
            if q['id']=='BASE':
                q['locator']=q['locator'].split('。')[0]+'。早期核验用批次14邻楼定位。补证已实读同一原始文件，见 CAD21。2025 考点图此处局部遮挡。'
        if not any(q['id']=='CAD21' for q in evidence['records']):
            evidence['records'].append(dict(id='CAD21',state='documented',title='南校园逸仙路、岭南路西段道路维修工程第一施工段围蔽方案',
                   url='https://zwc.sysu.edu.cn/article/377',sha256=check,page=1,
                   locator='一教东翼以东，东北斜列。342、343、344、345 均为 G2 主红框，依次标 1916、1916、1919、1930。342、343、345 标注出版社，344 标注学报编辑部及出版研究。部分字形遮挡。未示独立檐线和明确门轴。'))
        save(path/'evidence.json',evidence)
        a,b=record['measured_on_plan']
        detail={342:'南侧黄色硬地界与西侧校路连通，北院另有未编号细部。未发现足以指定门轴和檐线的符号。',
           344:'南侧通行界与西路连接。图注第一行可辨中山大学学报编辑部，次行涉及编辑学与出版研究，个别字不完整。与 2011 年实际举办过学术沙龙的记录分开。模型以编辑与学术研究共用空间展示，保留讲座、访谈及资料处理设备。当前管理单位仍未确认。',
           345:'楼南侧有硬地，东面、东南及北侧另见独立标 C 的体量。红框折转和 C 类用途、时期、是否与主楼连通待核，未将其并入本栋主壳，也未将该轮廓当作已核实屋面。'}[n]
        f=path/'资料与建模依据.md';out=f.read_text('utf8').split('## 2021 年施工示意图补证')[0]
        out=out.replace('后者沿用批次 14 的存档判读，本站本次未能重取。','初验据批次 14 的存档判读，后续在本机找到相同指纹的原图并复读。')
        out=out.rstrip()+f'\n\n## 2021 年施工示意图补证\n\n[校方围蔽方案](https://zwc.sysu.edu.cn/article/377) 第 1 页已核原图指纹。该排 342 至 345 均画 G2 矩形，分列 1916、1916、1919、1930 年。{detail}以四栋中心拟合一个无剪切的统一平面相似变换，楼心最大残差 {result["fit_max_m"]:.2f} m。本栋红框折算约 {a:.2f} × {b:.2f} m，另列 [同位候选](2021红框同位候选.json)。四框近等宽深，底图没有标出其与墙基、檐口的几何关系，用作位置与轮廓形态旁证，保留 R001 校正墙基及原位地形接合方案，不据此把四栋改成相同尺度。\n'
        f.write_text(out,encoding='utf8')
    save(ROOT/'施工图相似配准.json',result)
    print(scale,[(r['number'],r['measured_on_plan'],r['center_fit_gap_m']) for r in result['calibration']])
if __name__=='__main__':main()
