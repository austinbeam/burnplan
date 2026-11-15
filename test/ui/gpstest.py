import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
import subprocess, time, sys
from playwright.sync_api import sync_playwright
# GPS touchdown: near arrival the phone's groundspeed finds the touchdown; Landed starts from it and
# nothing is logged until the pilot saves. Geolocation is mocked so fixes can be fed one by one.
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8797', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs=[]; M=60000
MOCK = """
window.__gps = { cb: null, watches: 0 };
Object.defineProperty(navigator, 'geolocation', { configurable: true, value: {
  watchPosition(ok) { window.__gps.cb = ok; window.__gps.watches++; return 7; },
  clearWatch() { window.__gps.cb = null; },
  getCurrentPosition(ok) { ok({ coords: { latitude: 32, longitude: -102, speed: 0 }, timestamp: Date.now() }); },
} });
"""
def click(page, sel): page.locator(sel).first.dispatch_event('click'); page.wait_for_timeout(200)
def flight(page): return page.evaluate("(() => { const s = JSON.parse(localStorage['burnplan.v1']); return Object.values(s.flights)[0]; })()")
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); page = b.new_page(viewport={'width': 412, 'height': 1400})
        page.add_init_script(MOCK)
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.install(time=time.mktime((2026, 11, 15, 9, 0, 0, 0, 0, -1)))
        page.goto('http://localhost:8797/')
        page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft')
        page.fill('#s-ete', '1:00'); page.locator('#s-ete').dispatch_event('input'); page.fill('#s-fuel', '30'); page.locator('#s-fuel').dispatch_event('input')
        page.click('text=Build plan'); page.wait_for_timeout(300)
        page.click('text=Start flight'); page.locator('#sd-at').fill('0:00:00'); page.locator('#sd-at').dispatch_event('input'); click(page, '[data-act=saveStart]')
        page.goto('http://localhost:8797/#fly'); page.wait_for_timeout(300)
        page.clock.run_for(10*M); page.wait_for_timeout(300)
        assert page.locator('[data-gpsoffer]').count() == 1, 'offer card'
        click(page, '[data-act=gpsEnable]'); page.wait_for_timeout(300)
        line = page.locator('[data-gpsline]').inner_text(); print('cruise:', line)
        assert 'near arrival' in line and page.evaluate('window.__gps.watches') == 0, 'not watching in cruise'
        page.clock.run_for(26*M); page.wait_for_timeout(300)   # +0:36, within 30 min of arrival
        page.clock.run_for(6000); page.wait_for_timeout(300)
        assert page.evaluate('window.__gps.watches') == 1 and page.evaluate('!!window.__gps.cb'), 'watching near arrival'
        # approach 85 kt, touchdown ~62 kt at s=40, rollout 4 kt/s down to taxi 12 kt
        prof = [85]*30 + [85 - i*2.3 for i in range(10)] + [max(12, 62 - i*4) for i in range(60)]
        start = page.evaluate('Date.now()')
        for i, kt in enumerate(prof):
            page.evaluate(f"window.__gps.cb({{ coords: {{ latitude: 32, longitude: -102, speed: {kt/1.943844} }}, timestamp: Date.now() }})")
            if i == 35: print('line during approach:', page.locator('[data-gpsline]').inner_text())
            page.clock.run_for(1000)
        page.wait_for_timeout(300)
        f = flight(page)
        td = (f['gpsLand'] - start) / 1000; print('gps touchdown s after first fix:', td)
        assert 43 < td < 46, td
        assert not any(e['type'] == 'landing' for e in f['events']), 'nothing logged by GPS'
        assert page.locator('[data-gpsland]').count() == 1
        print('card:', page.locator('[data-gpsland]').inner_text().replace('\n', ' | '))
        page.screenshot(path=OUT+'/gpsland.png')
        page.clock.run_for(8*M); page.wait_for_timeout(300)   # taps after taxi-in
        click(page, '[data-gpsland] [data-act=openSheet]')
        at = page.input_value('#sd-at'); print('landed prefill:', at)
        print('sheet buttons:', page.locator('#sheet [data-act=sdAtMs]').all_inner_texts())
        page.screenshot(path=OUT+'/gpslandsheet.png')
        click(page, '[data-act=saveLanded]')
        f = flight(page)
        l = [e for e in f['events'] if e['type'] == 'landing'][0]
        print('landing vs gps (s):', (l['at'] - f['gpsLand']) / 1000, 'gps flag:', l.get('gps'))
        assert abs(l['at'] - f['gpsLand']) < 1000 and l.get('gps') is True
        page.wait_for_timeout(5500)
        assert page.evaluate('!window.__gps.cb'), 'stops watching after landing'
        assert page.locator('[data-gpsland]').count() == 0
        # Settings has the switch
        page.goto('http://localhost:8797/#aircraft'); page.wait_for_timeout(300)
        print('settings card:', page.locator('text=Touchdown from GPS').count())
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
