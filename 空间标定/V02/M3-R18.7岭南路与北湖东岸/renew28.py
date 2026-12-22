from sites28 import *
import review27
def install():
 review27.install()
 qa=RELEASE/'复核/运动与接坡';qa.mkdir(parents=True,exist_ok=True)
 for f in TALK.glob('*.json'):shutil.copyfile(f,qa/f.name)
 shutil.copyfile(SR/'沿途复位.json',qa/'沿途复位.json')
 p=RELEASE/'独立复核.py'
 s=p.read_text('utf8').replace('len(links)==135','len(links)==136')
 one=read(TALK/'street.json')[1]
 assert one['prev_tops']==18838
 check="""          cut=rd(QA/'运动与接坡/street.json')[1]
          assert delta['tops']==cut['prev_tops'] and delta['tops']+delta['walls']==cut['original']
          assert o['top_count']==cut['top_count'] and len(o.data.polygons)==cut['after']
          assert cut['after']==cut['original']-cut['deleted']+cut['added']"""
 phrase="assert o['top_count']==delta['tops'] and len(o.data.polygons)==delta['tops']+delta['walls']"
 s=s.replace(phrase,'\n'.join(q.strip()if i==0 else '        '+q.strip()for i,q in enumerate(check.splitlines())))
 s=s.replace("n==909462+delta['tops']-delta['original']","n==909462+cut['top_count']-delta['original']")
 s=s.replace(" for row in rd(sub/'219地形改接.json'):assert len(seen[row['key']].data.polygons)==row['final']", """ lands={t['key']:t for t in rd(QA/'运动与接坡/网球地形.json')['touched']}
 for row in rd(sub/'219地形改接.json'):
    tile=lands[row['key']]
    assert tile['before']==row['final'] and len(seen[row['key']].data.polygons)==tile['after']""")
 s=s.replace('def inspect_neighborhood(s,seen,rooms):',(W/'verifyplay28.py').read_text('utf8')+'\ndef inspect_neighborhood(s,seen,rooms):')
 s=s.replace(' neighborhood=inspect_neighborhood(s,seen,rooms)',' neighborhood=inspect_neighborhood(s,seen,rooms)\n play=inspect_play(s,seen)')
 s=s.replace('neighborhood=neighborhood,tank219','play=play,neighborhood=neighborhood,tank219')
 if (TALK/'沿边定植.json').exists():
    n=read(TALK/'沿边定植.json')['grove']
    s=s.replace("'R18_Grove':100","'R18_Grove':"+str(n))
 compile(s,str(p),'exec')
 assert 'cut=rd(QA/'in s and 'tile=lands'in s and 'play=play'in s
 p.write_text(s,'utf8')
if __name__=='__main__':install()
