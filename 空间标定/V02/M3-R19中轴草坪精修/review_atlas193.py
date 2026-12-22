from base193 import *
from playwright.sync_api import sync_playwright
from PIL import Image
from collections import Counter
import sys
html=NEW/'全区照片.html'
def check():
 for p in (NEW/'照片').glob('*/*.png'):
    with Image.open(p)as im:im.verify()
 errors=[]
 with sync_playwright() as pp:
    path=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'),None)
    b=pp.chromium.launch(headless=True,executable_path=str(path)if path else None)
    p=b.new_page(viewport={'width':1400,'height':1000})
    p.on('pageerror',lambda error:errors.append(str(error)))
    p.on('requestfailed',lambda req:errors.append(req.url))
    p.goto(html.as_uri())
    print('load',errors,p.url[-12:],flush=True)
    assert p.url.endswith('#07a') and p.locator('#plan .z').count()==14
    assert p.locator('#items img').count()==50
    def verify(c):
        assert p.url.endswith('#'+c)
        p.wait_for_function('document.getElementById("now").naturalWidth>0')
    p.click('#next');verify('07b')
    p.click('#prev');verify('07a')
    p.select_option('#region','12');verify('12a')
    p.click('[data-mode="pair"]');p.press('#range','End')
    assert p.is_visible('#old') and p.input_value('#range')=='100'
    p.press('#range','Home')
    for key in ['before','after','light']:
        p.click('[data-mode="'+key+'"]');verify('12a')
        assert key in p.get_attribute('#now','src') and not p.is_visible('#old')
    for i in range(14):
        p.locator('#plan .z').nth(i).dispatch_event('click');verify(f'{i+1:02}a')
    for i in range(50):
        p.locator('.photos button').nth(i).evaluate('(b)=>b.click()')
        verify(p.locator('.photos button').nth(i).text_content()[:3])
    p.goto(html.as_uri()+'?test#07a');verify('07a')
    for w in (1400,768,375):
        p.set_viewport_size({'width':w,'height':900})
        assert p.evaluate("document.documentElement.scrollWidth")<=w
        if w==1400:p.screenshot(path=str(cache/'album.png'))
    assert not errors,errors
    b.close()
 print('50 camera positions, 14 markers, full/mobile, four modes, PNGs OK')
if __name__=='__main__':check()
