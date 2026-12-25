# The optional "Send to airworthy" link: hidden until an address is set, carries the right numbers after the #,
# and a flight corrected after sending counts as unsent again.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
import subprocess, time, urllib.parse
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8834', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; M=60000
def typ(page, sel, text):
    page.locator(sel).click(); page.locator(sel).fill('')
    for k in text: page.keyboard.type(k)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 412, 'height': 915}, timezone_id='America/Chicago'); page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append(str(e)))
        ctx.route('http://server.test:1200/**', lambda r: r.fulfill(body='ok'))
        page.clock.install(time=1796137200)  # 2026-12-01 09:00 in Chicago
        page.goto('http://localhost:8834/')
        page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft')
        typ(page, '#s-from', 'KAAA'); typ(page, '#s-to', 'KBBB'); typ(page, '#s-ete', '200'); typ(page, '#s-fuel', '50'); page.click('text=Build plan')
        page.click('text=Start flight'); typ(page, '#sd-at', '1000'); page.click('[data-act=saveStart]'); page.wait_for_timeout(200)
        page.clock.run_for(60*M)
        page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('burnplan.v1')); const f = Object.values(s.flights)[0];
          f.status = 'closed'; f.shutdown = Date.now(); f.finalUsed = 21.34; f.events.push({ type: 'shutdown', at: f.shutdown, used: 21.34 });
          s.activeFlightId = null; s.rev += 1; localStorage.setItem('burnplan.v1', JSON.stringify(s)); }""")
        page.reload(); page.wait_for_timeout(300)
        page.goto('http://localhost:8834/#log'); page.wait_for_timeout(300)
        assert page.locator('[data-act=awSent]').count() == 0, 'Send shows without an address'
        page.goto('http://localhost:8834/#aircraft'); page.wait_for_timeout(300)
        page.fill('#awUrl', 'ftp://nope'); page.click('[data-act=awSave]'); page.wait_for_timeout(200)
        assert page.evaluate("JSON.parse(localStorage.getItem('burnplan.v1')).settings.airworthy") is None
        page.fill('#awUrl', 'server.test:1200/a/x'); page.click('[data-act=awSave]'); page.wait_for_timeout(300)
        page.goto('http://localhost:8834/#log'); page.wait_for_timeout(300)
        link = page.locator('[data-act=awSent]'); assert '(1 new)' in link.inner_text()
        url = link.get_attribute('href'); assert url.startswith('http://server.test:1200/burnplan#f='), url
        fid, tail, day, frm, to, gal, mins = urllib.parse.unquote(url.split('#f=')[1]).split('~')
        print('link:', tail, day, frm, to, gal, mins)
        assert (tail, day, frm, to, gal) == ('N12345', '2026-12-01', 'KAAA', 'KBBB', '21.3') and 60 <= int(mins) <= 90 and fid
        page.screenshot(path=OUT+'/airworthy-log.png')
        with ctx.expect_page() as opened: link.click()
        assert opened.value.url == url, opened.value.url
        page.wait_for_timeout(300)
        assert page.locator('[data-act=awSent]').count() == 0, 'still offered after sending'
        page.click('.item'); page.wait_for_timeout(300)
        assert 'Send 21.3 gal' in page.locator('[data-act=awSent]').inner_text()  # can be sent again from the flight
        page.evaluate("""() => { const s = JSON.parse(localStorage.getItem('burnplan.v1')); Object.values(s.flights)[0].finalUsed = 22; s.rev += 1; localStorage.setItem('burnplan.v1', JSON.stringify(s)); }""")
        page.goto('http://localhost:8834/#log'); page.reload(); page.wait_for_timeout(300)
        assert '(1 new)' in page.locator('[data-act=awSent]').inner_text(), 'a corrected flight should be offered again'
        page.goto('http://localhost:8834/#aircraft'); page.wait_for_timeout(300)
        page.locator('#awUrl').scroll_into_view_if_needed(); page.screenshot(path=OUT+'/airworthy-settings.png')
        page.fill('#awUrl', ''); page.click('[data-act=awSave]'); page.wait_for_timeout(300)
        page.goto('http://localhost:8834/#log'); page.wait_for_timeout(300)
        assert page.locator('[data-act=awSent]').count() == 0
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
