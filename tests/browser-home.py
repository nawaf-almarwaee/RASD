from playwright.sync_api import sync_playwright
from pathlib import Path
import os,hashlib
deps=Path(os.environ['RASD_CDN_DIR'])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['RASD_CHROMIUM'],args=['--no-sandbox'])
 for w,h in [(1440,900),(390,844)]:
  page=b.new_page(viewport={'width':w,'height':h}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def route(r):
   u=r.request.url
   if '127.0.0.1:8765' in u:
    from urllib.parse import urlsplit
    file=Path(__file__).resolve().parents[1]/(urlsplit(u).path.lstrip('/') or 'index.html')
    if file.is_file():r.fulfill(path=file)
    else:r.abort()
   elif 'leaflet.js' in u:r.fulfill(path=deps/'leaflet.js',content_type='application/javascript')
   elif 'leaflet.css' in u:r.fulfill(path=deps/'leaflet.css',content_type='text/css')
   elif 'd3.min.js' in u:r.fulfill(path=deps/'d3.js',content_type='application/javascript')
   elif 'qrcode.js' in u:r.fulfill(path=deps/'qr.js',content_type='application/javascript')
   else:r.abort()
  page.route('**/*',route); page.goto('http://127.0.0.1:8765/',wait_until='domcontentloaded');page.wait_for_timeout(500)
  assert page.locator('#p-ov').is_visible() and not page.locator('#welcome').is_visible()
  credit=page.locator('#projBox').inner_text();assert all(x in credit for x in ['منصة علمية لرصد الأمطار ودراسة السيول','الحبيب صالح صميدة','نواف يحيى المروعي','طارق صلاح العباسي','محمد ظافر الزبيدي'])
  page.locator('#quickFlood').click();page.locator('.floodRow').first.wait_for()
  assert page.locator('.floodRow').count()==36
  assert page.locator('#floodRefs li').count()==48
  assert page.locator('.floodRow a').count()==30
  if w==1440:
   with page.expect_download(timeout=30000) as d: page.locator('#floodDOCX').click()
   assert hashlib.sha256(Path(d.value.path()).read_bytes()).hexdigest()=='89ca0deac8258a2d9a7978caae58189a5a9d7387539c3caa63af9aeb604c93e4'
  page.locator('#floodQuery').fill('2009');assert 0<page.locator('.floodRow').count()<36
  page.locator('#pageBack').click();assert page.locator('#p-ov').is_visible()
  page.locator('#quickRain').click();assert page.locator('#p-rain').is_visible()
  page.locator('#pageClose').click();assert page.locator('#p-ov').is_visible()
  page.locator('#langBtn').click();assert 'Scientific platform' in page.locator('#projBox').inner_text()
  page.locator('#quickFlood').click();assert 'Historical flood archive' in page.locator('#floodHead').inner_text()
  page.locator('#pageClose').click()
  page.wait_for_timeout(700)
  # Screenshots optional; assertions are deterministic.
  page.goto('http://127.0.0.1:8765/#p=floods',wait_until='domcontentloaded');page.wait_for_timeout(500);assert page.locator('#p-floods').is_visible()
  print(w,'PASS',errors); assert not errors,errors
  page.close()
 b.close()
