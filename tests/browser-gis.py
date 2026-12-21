"""Manual QA helper. Run with Playwright Python, RASD_CHROMIUM and RASD_CDN_DIR."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,urllib.parse
root=Path(__file__).resolve().parents[1]
deps=Path(os.environ['RASD_CDN_DIR'])
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ['RASD_CHROMIUM'],args=['--no-sandbox'])
 for width,height in [(1440,900),(390,844)]:
  page=b.new_page(viewport={'width':width,'height':height},accept_downloads=True)
  errs=[]
  page.on('pageerror',lambda e:errs.append(str(e)))
  def route(r):
   u=r.request.url
   for suffix,name,typ in [('d3.min.js','d3.js','text/javascript'),('leaflet.js','leaflet.js','text/javascript'),('leaflet.css','leaflet.css','text/css'),('qrcode.js','qr.js','text/javascript')]:
    if u.endswith(suffix):r.fulfill(path=str(deps/name),content_type=typ);return
   if u.startswith('http://rasd.test/'):
    f=root/urllib.parse.urlparse(u).path.lstrip('/')
    if f.is_file():r.fulfill(path=str(f))
    else:r.fulfill(status=404,body='')
   elif u.startswith('http'):r.abort()
   else:r.continue_()
  page.route('**/*',route)
  page.add_init_script("localStorage.setItem('rasd_tour','1')")
  page.goto('http://rasd.test/index.html',wait_until='domcontentloaded')
  page.locator('#nav [data-p=gis]').evaluate('(e)=>e.click()')
  page.wait_for_selector('#gisA')
  assert page.locator('#gisA option').count()==70
  assert page.locator('#gisB option').count()==70
  assert page.locator('#gisStats').inner_text().find('26')>=0
  page.locator('#gisA').select_option('5')
  assert page.locator('#gisA').input_value()=='5'
  with page.expect_download() as dl:page.locator('[data-gexport="5"]').click()
  data=json.loads(Path(dl.value.path()).read_text())
  assert data['features'][0]==page.evaluate('BAS.features[5]')
  assert 'creativecommons.org' in data['license']
  page.locator('#langBtn').click()
  assert page.locator('#gisHead').inner_text()=='Geospatial data explorer'
  assert page.locator('#gisA').input_value()=='5'
  page.evaluate("window.scrollTo(0,0)")
  assert page.locator(".gis-basin-table").evaluate("e=>e.scrollWidth<=e.parentElement.clientWidth+1")
  page.screenshot(path=f'/tmp/rasd-phase2-{width}-basins.png',full_page=True)
  page.locator('[data-gv=stations]').click()
  assert page.locator('.gis-table tbody tr').count()==26
  page.locator('#gisQ').fill('TA109')
  assert page.locator('.gis-table tbody tr').count()==1
  assert 'TA109' in page.locator('.gis-table tbody').inner_text()
  page.locator('#gisQ').fill('no match')
  assert 'No results' in page.locator('.gis-table tbody').inner_text()
  page.locator('#gisQ').fill('')
  page.locator('#gisFilter').select_option('short')
  expected=page.evaluate('R.filter(s=>stQual(s).n<GUM_MIN_N).length')
  assert page.locator('[data-gstation]').count()==expected
  page.locator('#gisFilter').select_option('all')
  page.screenshot(path=f'/tmp/rasd-phase2-{width}-stations.png',full_page=True)
  page.locator('[data-gstation=TA109]').click()
  assert page.locator('#p-rain').is_visible()
  assert page.evaluate('stCode')=='TA109'
  page.evaluate("showPage('gis')")
  page.locator('[data-gv=layers]').click()
  assert page.locator('.gis-layer').count()==14
  assert page.locator('.gis-layer .pending').count()==4
  page.locator('#langBtn').click()
  assert page.locator('#gisHead').inner_text()=='مستكشف البيانات الجيومكانية'
  page.screenshot(path=f'/tmp/rasd-phase2-{width}-layers.png',full_page=True)
  for key,layer in [('geo','geoLayer'),('soil','soilLayer')]:
   page.locator('[data-glayer='+key+']').click()
   page.wait_for_function('!!'+layer,timeout=8000)
   assert page.evaluate(layer+'.getLayers().length>0')
   page.evaluate("showPage('gis')")
  page.locator('[data-glayer=basin]').click()
  assert page.locator('#p-ov').is_visible()
  assert page.evaluate('!!basinLayer')
  page.evaluate("showPage('gis')")
  page.locator('[data-gv=basins]').click()
  page.locator('[data-gmap="5"]').click()
  page.wait_for_timeout(300)
  assert page.locator('#p-ov').is_visible()
  assert page.evaluate('map.getBounds().intersects(L.geoJSON(BAS.features[5]).getBounds())')
  assert not errs,errs
  print(width,'PASS',flush=True)
  page.close()
 b.close()
