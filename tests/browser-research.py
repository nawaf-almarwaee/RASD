"""Browser QA with existing pinned dependencies; set RASD_CHROMIUM, RASD_CDN_DIR."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,json,urllib.parse,zipfile,xml.etree.ElementTree as ET
root=Path(__file__).resolve().parents[1];deps=Path(os.environ['RASD_CDN_DIR'])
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
  page.route('**/*',route);page.add_init_script("localStorage.setItem('rasd_tour','1')")
  page.goto('http://rasd.test/index.html',wait_until='domcontentloaded')
  page.locator('#nav [data-p=research]').evaluate('(e)=>e.click()')
  page.wait_for_selector('#rsMethod')
  assert page.locator('#fsiChip').is_disabled()
  page.locator('[data-ract=wlc]').click();assert page.evaluate('RS_EXTRA.wlc===null')
  for i in range(10):page.locator(f'[data-rscore="{i}"]').select_option('3')
  page.locator('[data-ract=wlc]').click();assert abs(page.evaluate('RS_EXTRA.wlc')-3)<1e-9
  # Synthetic audit fixture tests software only; never published as field evidence.
  records=[dict(id=str(i),issuedAt='2020-01-01T00:00:00Z',eventAt='2020-01-02T00:00:00Z',observed=o,predicted=p) for i,(o,p) in enumerate([(True,True),(False,True),(True,False),(False,False)])]
  audit=dict(source='Synthetic QA fixture',model='Synthetic test',records=records)
  page.locator('#rsAuditImport').set_input_files(dict(name='audit.json',mimeType='application/json',buffer=json.dumps(audit).encode()))
  page.wait_for_function('RS_EXTRA.audit!==null');assert page.evaluate('RS_EXTRA.audit.pod')==0.5
  records[0]['issuedAt']='2020-01-03T00:00:00Z'
  page.locator('#rsAuditImport').set_input_files(dict(name='invalid.json',mimeType='application/json',buffer=json.dumps(audit).encode()))
  page.wait_for_function('RS_EXTRA.audit===null && !!RS_EXTRA.auditError')

  page.locator('[data-ract=run]').click()
  assert page.evaluate('RS.run.result.idw.n>0')
  page.locator('#rsCut').select_option('2000')
  assert page.evaluate('RS.run===null')
  page.locator('#rsTarget').select_option('TA109')
  page.locator('[data-ract=run]').click()
  assert page.evaluate('RS.run.result.target==="TA109"')
  page.locator('#langBtn').click()
  assert 'Research & validation centre'==page.locator('#rsHead').inner_text()
  page.evaluate('window.scrollTo(0,0)')
  page.screenshot(path=f'/tmp/rasd-research-{width}-validation.png',full_page=True)
  page.locator('#rsMethod').select_option('sensitivity')
  page.locator('#rsFactor').select_option('2')
  page.locator('#rsDelta').fill('15');page.locator('#rsDelta').press('Tab')
  page.locator('[data-ract=run]').click()
  assert page.evaluate('Math.abs(RS.run.result.reduce((a,r)=>a+r.scenario,0)-100)<1e-8')
  page.locator('[data-rview=workspace]').click()
  page.locator('#rsName').fill('Watershed test <test>')
  page.locator('#rsNotes').fill('QA note <script>bad</script>')
  page.locator('#rsBasin').select_option(index=1)
  page.locator('[data-ract=run]').click()
  page.locator('[data-ract=save]').click()
  assert page.locator('[data-rload]').count()==1
  with page.expect_download() as d:page.locator('[data-ract=json]').click()
  path=Path(d.value.path());obj=json.loads(path.read_text());assert obj['config']['factor']==2 and obj['name']=='Watershed test <test>'
  with page.expect_download() as d:page.locator('[data-ract=csv]').click()
  assert 'scenario_pct' in Path(d.value.path()).read_text()
  with page.expect_download() as d:page.locator('[data-ract=xlsx]').click()
  if width==1440:Path('/tmp/rasd-research-export.xlsx').write_bytes(Path(d.value.path()).read_bytes())
  with zipfile.ZipFile(d.value.path()) as z:
   assert z.testzip() is None
   assert 'scenario_pct' in z.read('xl/worksheets/sheet1.xml').decode()
   ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
  # Popup report from actual report generator, with print intercepted.
  page.evaluate("window.openReportOriginal=openReport;window.openReport=(title,body)=>{window.__report=reportShell(title,body)}")
  page.locator('[data-ract=pdf]').click();report=page.evaluate('window.__report')
  assert 'Reference basin' in report and '&lt;script&gt;bad&lt;/script&gt;' in report and '<path' in report
  if width==1440:
   reportpage=b.new_page()
   reportpage.set_content(report.replace('setTimeout(()=>print(),600)','void 0'))
   reportpage.pdf(path='/tmp/rasd-research-report-en.pdf',format='A4',print_background=True)
   reportpage.close()
   page.locator('#langBtn').click();page.locator('[data-ract=pdf]').click()
   reportpage=b.new_page();reportpage.set_content(page.evaluate('window.__report').replace('setTimeout(()=>print(),600)','void 0'))
   reportpage.pdf(path='/tmp/rasd-research-report-ar.pdf',format='A4',print_background=True);reportpage.close()
   page.locator('#langBtn').click()
  page.locator('#rsFactor').select_option('0')
  page.locator('[data-rload]').click();assert page.evaluate('RS.run.config.factor===2')
  page.locator('#rsImport').set_input_files(str(path))
  page.wait_for_function("RS.notice.includes('imported')")
  assert page.evaluate('RS.run.config.factor===2')
  page.evaluate('window.scrollTo(0,0)')
  page.screenshot(path=f'/tmp/rasd-research-{width}-workspace.png',full_page=True)
  page.reload(wait_until='domcontentloaded');page.evaluate("showPage('research')")
  page.locator('[data-rview=workspace]').click()
  assert page.locator('[data-rload]').count()==1
  page.once('dialog',lambda d:d.accept());page.locator('[data-rdelete]').click();assert page.locator('[data-rload]').count()==0
  page.evaluate("showPage('gis')");page.locator('[data-gv=layers]').click()
  page.locator('[data-gopacity=geo]').fill('30');page.locator('[data-gopacity=soil]').fill('80')
  page.locator('[data-glayer=geo]').click();page.wait_for_function('!!geoLayer')
  assert page.evaluate('geoLayer.getLayers()[0].options.fillOpacity')==0.3
  page.evaluate("showPage('gis')");page.locator('[data-gfront=soil]').click();page.wait_for_function('!!soilLayer')
  assert page.evaluate('soilLayer.getLayers()[0].options.fillOpacity')==0.8
  assert page.evaluate('GIS_FRONT')=='soil'
  assert not errs,errs
  print(width,'PASS research, workspace, export, import, report and storage',flush=True)
  page.close()
 b.close()
