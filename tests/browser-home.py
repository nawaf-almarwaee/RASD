"""Run with the Playwright and pinned dependencies described in RASD_PHASE34_REVIEW.md."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,hashlib
root=Path(__file__).resolve().parents[1];deps=Path(os.environ['RASD_CDN_DIR'])
def route(r):
 u=r.request.url
 for suffix,name,typ in [('d3.min.js','d3.js','text/javascript'),('leaflet.js','leaflet.js','text/javascript'),('leaflet.css','leaflet.css','text/css'),('qrcode.js','qr.js','text/javascript')]:
  if u.endswith(suffix):r.fulfill(path=str(deps/name),content_type=typ);return
 if u=='http://rasd.test/index.html':r.fulfill(path=str(root/'index.html'));return
 tile=deps/'tiles'/hashlib.sha256(u.encode()).hexdigest()
 if tile.exists():r.fulfill(body=tile.read_bytes(),content_type='image/jpeg')
 else:r.abort()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['RASD_CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,900),(390,844),(768,1024),(360,740)]:
  page=b.new_page(viewport={'width':w,'height':h},has_touch=w<900)
  page.set_default_timeout(4000);page.route('**/*',route);errs=[]
  page.on('pageerror',lambda e:errs.append(e.stack))
  page.goto('http://rasd.test/index.html');page.wait_for_timeout(500)
  def shot(name):page.screenshot(path=f'/tmp/{name}-{w}.png')
  def click(s):page.locator(s).click()
  shot('intro');print(w,errs,flush=True)
  assert page.locator("#introMap path").count() >= 70
  page.locator("#introMap path").first.evaluate("e => e.dispatchEvent(new MouseEvent('click',{bubbles:true}))")
  assert "km²" in page.locator("#introMap .leaflet-popup-content").inner_text()
  click("#introReset")
  assert page.locator('#welcome').is_visible()
  assert '70' in page.locator('#introStats').inner_text()
  click('#introLang');assert page.locator('#enterMap').inner_text().startswith('Explore');shot('english')
  click('#enterTeam');assert page.locator('#p-team').is_visible()
  click('header .brand');click('#introLang');click('#enterMap');page.wait_for_timeout(500)
  shot('overview');assert page.locator('#map').is_visible()
  click('#layerToggle');shot('drawer');click('#chips [data-l=basin]');assert page.evaluate('!!basinLayer')
  page.keyboard.press('Escape');assert page.locator('#chips').is_hidden()
  click('header .brand');click('#introGuide');page.wait_for_selector('#tourBox');click('#tourBox [data-t=skip]')
  page.goto('http://rasd.test/index.html#p=gis&lang=en');page.reload();page.wait_for_timeout(1200)
  assert page.locator('#p-gis').is_visible() and page.locator('#welcome').is_hidden()
  assert not errs,errs
  print(w,'PASS',flush=True);page.close()
 b.close()
