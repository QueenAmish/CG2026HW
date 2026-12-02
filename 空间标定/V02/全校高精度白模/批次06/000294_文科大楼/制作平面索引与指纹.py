"""Create a labelled overview from the eight actual floor renders and seal this building."""

from hashlib import file_digest
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat


HERE=Path(__file__).resolve().parent
VISUAL=HERE/'visual'
FLOOR_LABELS=[('首层','105／106／109 哲社科用房 · 108 课室 · 双院、南门及西门'),
              ('二层','223 课室 · 225 讲学厅 · 东翼低层'),
              ('三层','307 会议室 · 310 书墙会议室'),
              ('四层','401 会议室 · 421 办公室'),
              ('五层','501 教工之家 · 531 第一会议室'),
              ('六层','624 讲学厅 · 办公、资料与会务'),
              ('七层','708 研究办公 · 715 学术研讨'),
              ('八层','811 讲学厅 · 马哲研究与会议空间')]


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream,'sha256').hexdigest()


def make_sheet():
    fontfile=next((p for p in (Path('C:/Windows/Fonts/msyh.ttc'),Path('C:/Windows/Fonts/simsun.ttc')) if p.exists()),None)
    if fontfile is None:
        raise FileNotFoundError('本机缺中文平面索引字体')
    font=lambda size:ImageFont.truetype(str(fontfile),size)
    sheet=Image.new('RGB',(1810,2715),(242,245,244))
    draw=ImageDraw.Draw(sheet)
    ink=(26,46,55)
    draw.text((55,36),'文科大楼 275  |  八层白模平面索引',font=font(39),fill=ink)
    draw.text((57,91),'同建筑轴向俯视 · 来源能定位到房号，楼内落位按本次显示方案',font=font(21),fill=(77,93,98))
    for i,(heading,note) in enumerate(FLOOR_LABELS):
        left=54+(i%2)*868
        top=151+(i//2)*628
        draw.rounded_rectangle((left,top,left+831,top+598),radius=16,fill=(224,230,228),outline=(209,220,217),width=2)
        with Image.open(VISUAL/f'floor_L{i+1}.png') as source:
            im=source.convert('RGB')
        im.thumbnail((806,517),Image.Resampling.LANCZOS)
        sheet.paste(im,(left+(831-im.width)//2,top+47))
        draw.text((left+16,top+9),f'L{i+1} · {heading}',font=font(25),fill=ink)
        draw.text((left+16,top+564),note,font=font(18),fill=(48,65,67))
    sheet.save(VISUAL/'八层平面索引.png',optimize=True)


def main():
    make_sheet()
    model_path=HERE/'model.blend'
    audit=json.loads((HERE/'文科大楼保存实读.json').read_text(encoding='utf-8'))
    seam=json.loads((HERE/'两栋显示地面保存回读.json').read_text(encoding='utf-8'))
    contract=json.loads((HERE/'自检共享接口.json').read_text(encoding='utf-8'))
    model_sha=sha(model_path)
    if not (audit['passed'] and seam['passed'] and contract['passed'] and model_sha==audit['sha256_model']==seam['source_model_sha256']):
        raise ValueError('现存资产未通过同版读取验证')
    shots=[]
    for path in sorted(VISUAL.glob('*.png')):
        with Image.open(path) as im:
            aspect=im.size
            miniature=im.convert('RGB').resize((180,120),Image.Resampling.LANCZOS)
            contrast=max(ImageStat.Stat(miniature).stddev)
        if min(aspect)<480 or max(aspect)<700 or contrast<3.6:
            raise ValueError(f'输出视图为空或分辨率过低 {path.name}: {aspect}, {contrast:.3f}')
        if model_path.stat().st_mtime>path.stat().st_mtime:
            raise ValueError(f'输出视图早于模型保存时间 {path.name}')
        shots.append({'name':path.name,'file_size_bytes':path.stat().st_size,'pixel_size':aspect,'to_display_contrast':contrast})
    files=[]
    for path in sorted(HERE.rglob('*')):
        if not path.is_file() or path.name=='本栋成果指纹.json' or '__pycache__' in path.parts or path.suffix in ('.blend1','.tmp'):
            continue
        files.append({'path':path.relative_to(HERE).as_posix(),'bytes':path.stat().st_size,'sha256':sha(path)})
    out={'part_id':contract['part_id'],'model_sha256':model_sha,'archive_state':'sealed for primary review',
         'levels':audit['levels'],'rooms':audit['rooms'],'component_count':audit['objects'],
         'certified_views':len(shots),'verified_image_layouts':shots,'files':files}
    (HERE/'本栋成果指纹.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(model_sha,len(files),'files',len(shots),'visuals')


if __name__=='__main__':
    main()
