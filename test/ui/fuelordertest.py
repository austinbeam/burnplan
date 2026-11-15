import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
import subprocess, time, sys
from playwright.sync_api import sync_playwright
# Fueling started before the flight was ended (Landed tapped, Shutdown tapped later, after the fueling):
# the flight still counts as before the fill, for the before levels and the burn since the last fueling.
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8877', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; M=60000
def click(page, sel): page.locator(sel).first.dispatch_event('click'); page.wait_for_timeout(250)
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); page = b.new_page(viewport={'width': 412, 'height': 1800})
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.install(time=time.mktime((2026, 11, 14, 13, 0, 0, 0, 0, -1)))
        page.goto('http://localhost:8877/')
        page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft')
        page.fill('#s-ete', '1:30'); page.locator('#s-ete').dispatch_event('input'); page.fill('#s-fuel', '27'); page.locator('#s-fuel').dispatch_event('input')
        page.click('text=Build plan'); page.click('text=Start flight'); page.locator('#sd-at').fill('0:00'); page.locator('#sd-at').dispatch_event('input'); click(page, '[data-act=saveStart]')
        page.goto('http://localhost:8877/#fly'); page.wait_for_timeout(300)
        page.clock.run_for(80*M); page.wait_for_timeout(300)
        click(page, '[data-sheet=descent]'); page.fill('#sd-dgph', '9'); click(page, '[data-act=saveDescent]')
        page.clock.run_for(20*M); page.wait_for_timeout(1200)
        click(page, '[data-sheet=landed]'); click(page, '[data-act=saveLanded]')
        page.clock.run_for(10*M); page.wait_for_timeout(300)
        # fuel while the flight is still open
        page.click('nav.tabs a:has-text("Fuel")'); page.wait_for_timeout(200)
        onboard = page.inner_text('.card >> nth=0'); print('on board (flight open):', onboard.replace(chr(10), ' '))
        page.click('text=Start fueling'); page.wait_for_timeout(200)
        before = {t: page.input_value(f'#fb-{t}') for t in ['LT','LM','RM','RT']}; print('before prefill:', before)
        assert sum(float(v) for v in before.values()) < 83, 'flight not counted before the fill'
        for i,r in enumerate(['8','20','32','40']): page.fill(f'#fr-{i}', r)
        page.wait_for_timeout(300); page.click('text=Save fueling'); page.wait_for_timeout(300)
        # shutdown tapped later, after the fueling time
        page.clock.run_for(20*M); page.wait_for_timeout(300)
        page.goto('http://localhost:8877/#fly'); page.wait_for_timeout(300)
        click(page, '[data-sheet=shutdown]'); print('shutdown prefill:', page.input_value('#sd-at')); page.locator('#sd-at').fill('2:05:00'); page.locator('#sd-at').dispatch_event('input'); click(page, '[data-act=saveShutdown]')
        s = page.evaluate("(() => { const s = JSON.parse(localStorage['burnplan.v1']); const f = Object.values(s.flights)[0]; const x = Object.values(s.fuelings)[0]; return [f.status, f.shutdown > x.at]; })()")
        print('flight status, shutdown after fueling:', s); assert s == ['closed', True]
        page.click('nav.tabs a:has-text("Fuel")'); page.wait_for_timeout(200)
        cal = page.inner_text('[data-caltotal]'); print('cal:', cal)
        assert '%' in cal, 'burn since last fueling missing'
        assert page.locator('[data-calstale]').count() == 0
        page.locator('.list a.item').first.click(); page.wait_for_timeout(200)
        print('detail diff:', page.inner_text('[data-totaldiff]').replace(chr(10), ' '))
        page.screenshot(path=f'{OUT}/fuelorder.png', full_page=True)
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
