from commons196 import *
import time,shutil
def run():
    menu=read(private196/'category.json')
    result={};p=private196/'licensed.json'
    if p.exists():result=read(p)
    for title,url in menu.items():
        if not any(k in title for k in ['博雅学院','陈耀真故居','门诊部','华南农村研究中心','逸仙路','社会学与社会工作系','老树']):continue
        key=title.replace('中山大学南校园_-_','').replace('_-_2026-05-12','').split('.')[0];dst=private196/(key+'.jpg')
        if key in result and dst.exists():continue
        try:
            doc=page(url)
            license=doc.xpath('//a[contains(@href,"creativecommons.org/licenses/")]/@href')
            im=doc.xpath('//*[@id="file"]//img/@src')[0]
            if not license:raise ValueError("no license")
            variants=doc.xpath('//a[contains(@href,"1280px-")]/@href')
            src=up.urljoin(url,variants[0]if variants else im)
            if '社会学'in key:shutil.copyfile(private196/'501-N-20260512.jpg',dst)
            else:
                i=session.get(src,timeout=24)
                i.raise_for_status()
                if i.content[:2]!=b'\xff\xd8':raise ValueError('type')
                dst.write_bytes(i.content)
            lat=doc.xpath('//*[contains(@class,"geo-dec")]/text()')
            heading=doc.xpath('//img[contains(@alt,"Heading")]/@alt')
            author=doc.xpath('//*[@id="fileinfotpl_aut"]/following-sibling::td[1]')
            sig=sha(dst)
            unit=dict(title=title,url=url,source=src,author=author[0].text_content().strip() if author else '',license=license[0],gps=lat,heading=heading,sha256=sig)
            rows=[a.text_content().strip() for a in doc.xpath('//tr')if any(s in a.text_content()for s in ['Camera location','Latitude','Longitude','Focal length in 35','Date and time of data generation','Direction of image'])and len(a.text_content())<550]
            unit['metadata']=rows
            result[key]=unit;dump(p,result)
            print(key,heading,lat,dst.stat().st_size,flush=True)
        except Exception as exc:print(key,str(exc)[:88],flush=True)
        time.sleep(.66)
if __name__=='__main__':run()
