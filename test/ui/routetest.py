# Route (From / To) can be set or corrected after takeoff, from the Fly page and from the log,
# and doing so never changes a logged entry's time or drops one.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
import subprocess, time, json
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8823', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; M=60000
def typ(page, sel, text):
    page.locator(sel).click(); page.locator(sel).fill('')
    for k in text: page.keyboard.type(k)
def events(page):
    return page.evaluate("() => { const s = JSON.parse(localStorage.getItem('burnplan.v1')); const f = Object.values(s.flights)[0]; return f.events.map(e => e.id + '@' + e.at); }")
def route(page):
    return page.evaluate("() => { const s = JSON.parse(localStorage.getItem('burnplan.v1')); const f = Object.values(s.flights)[0]; return [f.from, f.to]; }")
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 412, 'height': 915}); page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.install(time=time.mktime((2026, 11, 13, 9, 0, 0, 0, 0, -1)))
        page.goto('http://localhost:8823/')
        page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft')
        # forgot From / To
        typ(page, '#s-ete', '200'); typ(page, '#s-fuel', '50'); page.click('text=Build plan')
        page.click('text=Start flight'); typ(page, '#sd-at', '1000'); page.click('[data-act=saveStart]'); page.wait_for_timeout(200)
        page.clock.run_for(20*M)
        page.click('[data-sheet=switch]'); page.wait_for_timeout(200); page.locator('[data-act=saveSwitch]').dispatch_event('click'); page.wait_for_timeout(300)
        before = events(page)
        assert len(before) >= 3, before
        page.goto('http://localhost:8823/#fly'); page.wait_for_timeout(200)
        h1 = page.locator('h1').inner_text(); print('fly title before:', h1)
        assert page.locator('button:has-text("Set route")').count() == 1, 'Set route button missing'
        page.click('button:has-text("Set route")'); page.wait_for_timeout(200)
        typ(page, '#sd-from', 'kaaa'); typ(page, '#sd-to', 'kbbb'); page.click('[data-act=saveRoute]'); page.wait_for_timeout(300)
        h1 = page.locator('h1').inner_text(); print('fly title after:', h1)
        assert h1 == 'KAAA → KBBB', h1
        assert route(page) == ['KAAA', 'KBBB']
        assert page.locator('button:has-text("Set route")').count() == 0
        assert events(page) == before, (events(page), before)
        page.screenshot(path=OUT+'/route-fly.png')
        # end the flight, then correct To from the log
        page.clock.run_for(10*M)
        page.locator('[data-sheet=shutdown]').first.dispatch_event('click'); page.wait_for_timeout(200)
        page.locator('[data-act=saveShutdown]').dispatch_event('click'); page.wait_for_timeout(300)
        before = events(page)
        status = page.evaluate("() => Object.values(JSON.parse(localStorage.getItem('burnplan.v1')).flights)[0].status"); print('status:', status)
        assert status == 'closed', status
        page.goto('http://localhost:8823/#log'); page.wait_for_timeout(200)
        print('log list:', page.locator('.item .t').all_inner_texts())
        page.click('.item'); page.wait_for_timeout(300)
        page.click('h1[data-act=editRoute]'); page.wait_for_timeout(200)
        print('prefilled:', page.input_value('#sd-from'), page.input_value('#sd-to'))
        typ(page, '#sd-to', 'KCCC'); page.click('[data-act=saveRoute]'); page.wait_for_timeout(300)
        h1 = page.locator('h1').inner_text(); print('log title after:', h1)
        assert h1 == 'KAAA → KCCC', h1
        assert events(page) == before, (events(page), before)
        page.reload(); page.wait_for_timeout(300)
        assert route(page) == ['KAAA', 'KCCC']
        page.screenshot(path=OUT+'/route-log.png', full_page=True)
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
