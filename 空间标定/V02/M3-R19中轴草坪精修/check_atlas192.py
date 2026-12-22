from package192 import *
from playwright.sync_api import sync_playwright
from urllib.parse import unquote,urlparse
import re
for path,expected in [(D/'私有取证/中轴多角度实景对照.html',37),(new/'离线审阅.html',17)]:
 doc=path.read_text('utf8')
 values=json.loads(re.search(r'const data=(.*);',doc).group(1))
 assert len(values)==expected
 for row in values:
    for k in ('left','right'):
        if row[k]:
            photo=path.parent/unquote(row[k])
            assert photo.is_file(),photo
            with Image.open(photo)as im:im.verify()
 with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={'width':1280,'height':900})
    errors=[]
    page.on('pageerror',lambda error:errors.append(str(error)))
    page.on('requestfailed',lambda request:errors.append(request.url[:86]))
    page.goto(path.as_uri(),wait_until='load')
    first=page.locator('#title').inner_text()
    assert page.locator('#tiles>button').count()==expected
    page.locator('#next').click()
    assert first!=page.locator('#title').inner_text()
    page.locator('#mini summary').click()
    assert page.locator('#plan polyline').count()==9
    page.get_by_role('button',name='西侧院落',exact=True).click()
    assert page.locator('#tiles>button').count()>=2
    page.locator('#tiles>button').nth(1).click()
    page.set_viewport_size({'width':384,'height':816})
    page.wait_for_timeout(300)
    assert page.evaluate('document.documentElement.scrollWidth<=384')
    assert page.evaluate('Array.from(document.querySelectorAll("#pair img")).every(im=>im.naturalWidth>0)')
    print(path.name,len(values),len(errors),page.locator('#position').inner_text(),flush=True)
    assert not errors,errors[:2]
    browser.close()
