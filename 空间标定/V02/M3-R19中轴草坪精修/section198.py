from context198 import *
import html
def draw(test=False):
    info=read8('根颈剖面'if test else'榕树独立剖面')
    recs=read8('501灰缝实面')
    old,new=np.array(info['before'])*1000,np.array(info['after'])*1000
    clay='#a04e34';pine='#174a3d';dim='#536d61';stroke='#bdc9bf'
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="910" viewBox="0 0 1440 910" font-family="Microsoft YaHei, sans-serif" fill="#183f36"><rect width="1440" height="910" fill="#f6f4ec"/>']
    def line(x0,y0,x1,y1,c=stroke,w=1,dash='none'):
        out.append(f'<line x1="{x0}" x2="{x1}" y1="{y0}" y2="{y1}" stroke="{c}" stroke-width="{w}" stroke-dasharray="{dash}"/>')
    def word(x,y,s,size=19,c=pine,bold=False):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{700 if bold else 400}">{html.escape(s)}</text>')
    word(48,66,'材料交界处的几何修订',37,pine,True);word(1118,62,'中轴草坪　 /　 R19.8',22)
    line(48,92,1390,92,pine,2)
    word(48,145,'01　逸仙路榕树南侧轮廓',26,pine,True)
    word(48,184,'每 20 毫米水平切一层，取截面最南端的 Y 坐标。',18,dim)
    # Horizontal plot scale expanded to make the collar visible.
    X=lambda v:126+1.20*(v+516)
    Y=lambda v:656-(v-240)*.452
    for h in range(300,1101,100):
        line(120,Y(h),644,Y(h));word(60,Y(h)+6,str(h),15,dim)
    for x in range(-500,-99,100):
        line(X(x),Y(1100),X(x),656);word(X(x)-18,681,str(x),15,dim)
    word(55,222,'树基以上高度 / mm',16,dim)
    word(332,709,'相对树基的南北偏移 / mm',16,dim)
    for v,c,dash in [(old,clay,'9 5'),(new,pine,'none')]:
        val=' '.join('%.2f,%.2f'%(X(t[2]),Y(t[0]))for t in v)
        out.append(f'<polyline points="{val}" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round" stroke-dasharray="{dash}"/>')
    line(372,555,427,555,clay,4,'9 5');word(439,562,'原版',18,clay)
    line(372,593,427,593,pine,4);word(439,600,'修订后',18,pine)
    line(707,116,707,792)
    word(757,145,'02　501 北面墙砖与灰缝',26,pine,True)
    word(757,184,'按修订网格的深度范围绘制，两图沿墙面法向等比例。',18,dim)
    for top,code,name,c in [(259,'pre','R19.7  原版',clay),(514,'post','R19.8  修订后',pine)]:
        data=[r for r in recs if r['key'].startswith('brick-N')]
        lo=min(r['min_'+code]for r in data)*1000;hi=max(r['max_'+code]for r in data)*1000
        word(762,top,name,21,c,True)
        word(982,top,f'砖面突出 {lo:.1f} – {hi:.1f} mm',21,c)
        out.append(f'<rect x="762" y="{top+32}" width="198" height="167" fill="#b1ab99"/>')
        for j,d in enumerate([hi,lo]):
            out.append(f'<rect x="926" y="{top+32+j*91}" width="{34+d*14}" height="76" fill="#a45c43" rx="2"/>')
        line(960,top+16,960,top+208,dim,1.3,'4 4')
        line(960,top+115,960+hi*14,top+115,c,1.8)
        line(960+hi*14,top+106,960+hi*14,top+122,c,1.8)
        word(813,top+121,'砂浆面',17,'#403f35');word(1211,top+121,'灰缝',17,dim)
    word(50,760,'四向相邻截面的最大轮廓变化',19)
    word(422,760,f"{1000*info['prior_jump']:.1f} → {1000*info['jump']:.1f} mm",23,pine,True)
    word(758,760,'501 四面砖皮及北侧 12 根砖墩，外表面后收 9.46 mm。',19)
    line(48,809,1392,809)
    word(48,852,'数据来自模型网格。树干图为纵向与横向独立缩放。墙砖图省略真实砖高，灰缝宽度仅为示意。',18,dim)
    word(48,882,'地面、根脚与砖墙承重层沿用 R19.7。实际树径、砖面突出量与风化程度未现场测量。',18,dim)
    out.append('</svg>')
    f=(T8 if test else R8)/'构造剖面.svg';f.write_text(''.join(out),'utf8')
if __name__=='__main__':draw('test'in sys.argv)
