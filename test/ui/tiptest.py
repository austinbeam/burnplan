import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
# Pumped tip tanks (A36 + tips): tips are never on the selector, the plan shows when to pump, the Fly
# page has a pump card, pump on/off are logged entries that never move, pump reminders fire, and the
# tail settings have a Tip pumps card. The PA-32 shows none of this.
import subprocess, time, sys, json
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8799', '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs = []
def typ(page, sel, text):
    page.locator(sel).click(); page.locator(sel).fill('')
    for k in text: page.keyboard.type(k)
st = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('burnplan.v1'))")
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=2); page = ctx.new_page()
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.clock.install(time=time.time())
        page.goto('http://localhost:8799/')
        page.select_option('#nt-type', 'be36-tips'); page.wait_for_timeout(100)
        page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft'); page.wait_for_timeout(200)
        typ(page, '#s-ete', '530'); typ(page, '#s-fuel', '')
        page.click('text=Build plan'); page.wait_for_timeout(300)
        legs = page.locator('[data-leg-tank]').evaluate_all('els => els.map(e => e.value)')
        opts = page.locator('[data-leg-tank="0"] option').all_inner_texts()
        rows = page.locator('[data-pumprow]').all_inner_texts()
        print('plan legs:', legs, '| options', opts, '| pump rows', rows)
        assert opts == ['L', 'R'] and set(legs) <= {'L', 'R'}
        assert len(rows) == 1 and 'Tip pumps on at' in rows[0] and 'LT 20.0' in rows[0]
        f = list(st(page)['flights'].values())[0]
        print('plan transfers:', f['plan']['transfers'])
        page.screenshot(path=f'{OUT}/tips-plan.png', full_page=True)
        page.click('text=Start flight'); page.wait_for_timeout(100)
        picks = page.locator('.tankpick button .t').all_inner_texts()
        print('takeoff picker:', picks)
        assert picks == ['L', 'R']
        typ(page, '#sd-at', '00000'); page.click('[data-act=saveStart]'); page.wait_for_timeout(300)
        card = page.locator('[data-pumpcard]').inner_text()
        print('pump card:', card.replace('\n', ' / '))
        assert 'Tip pumps on' in card and 'Pumps on' in card
        page.screenshot(path=f'{OUT}/tips-fly.png', full_page=True)
        # Fly the plan: log its switches up to the transfer (straight into storage, then reload).
        at = f['plan']['transfers'][0]['atMin']
        page.evaluate('''(at) => { const s = JSON.parse(localStorage.getItem('burnplan.v1')); const f = Object.values(s.flights)[0];
          let t = f.plan.startMin; f.plan.legs.forEach((l, i) => { if (i && t < at) f.events.push({ id: 'sw' + i, type: 'switch', tank: l.tank, at: f.engineStart + t * 60000, enteredAt: Date.now() }); t += l.min; });
          s.rev = (s.rev || 0) + 1; localStorage.setItem('burnplan.v1', JSON.stringify(s)); }''', at)
        page.reload(); page.wait_for_timeout(300)
        f = list(st(page)['flights'].values())[0]
        print('switches logged:', [(e['tank'], round((e['at'] - f['engineStart']) / 60000)) for e in f['events'] if e['type'] == 'switch'])
        due = f['engineStart'] + at * 60000
        page.clock.run_for(int(due - page.evaluate('Date.now()')) + 60000); page.wait_for_timeout(300)
        alert = page.locator('#alertbar').inner_text()
        print('alert at transfer:', alert.replace('\n', ' / '))
        assert 'Tip pumps on' in alert
        page.locator('[data-act=alertPump]').dispatch_event('click'); page.wait_for_timeout(200)
        print('pump sheet selected:', page.locator('.sheet .tankpick button.sel .t').all_inner_texts())
        assert page.locator('.sheet .tankpick button.sel .t').all_inner_texts() == ['LT', 'RT']
        page.click('[data-act=savePump]'); page.wait_for_timeout(400)
        f = list(st(page)['flights'].values())[0]
        pev = [e for e in f['events'] if e['type'] == 'pump']
        print('pump entries:', [(e['tanks'], e['on']) for e in pev], '| transfers now', f['plan']['transfers'])
        assert len(pev) == 1 and pev[0]['on'] and f['plan']['transfers'][0].get('running')
        on_at = pev[0]['at']
        card = page.locator('[data-pumpcard]').inner_text()
        print('pump card while on:', card.replace('\n', ' / '))
        assert 'Pumps off' in card and '→ L' in card
        print('tip gauges:', page.locator('.gauge.tip .nm').all_inner_texts())
        assert page.locator('.gauge.tip .nm').all_inner_texts() == ['LT · PUMP', 'RT · PUMP']
        # 85 min later the tips are empty (20 gal at 15 gph = 80 min): the pump-off reminder.
        page.clock.run_for(85 * 60000); page.wait_for_timeout(300)
        alert = page.locator('#alertbar').inner_text()
        print('alert after transfer:', alert.replace('\n', ' / '))
        assert 'pumps off' in alert.lower()
        page.locator('[data-act=alertPump]').dispatch_event('click'); page.wait_for_timeout(200)
        page.click('[data-act=savePump]'); page.wait_for_timeout(400)
        f = list(st(page)['flights'].values())[0]
        pev = [e for e in f['events'] if e['type'] == 'pump']
        print('pump entries:', [(e['tanks'], e['on']) for e in pev])
        assert len(pev) == 2 and not pev[1]['on'] and pev[0]['at'] == on_at
        print('gauges:', page.locator('.gauge .g').all_inner_texts())
        assert page.locator('.gauge.tip .g').all_inner_texts() == ['0.0', '0.0']
        assert page.locator('[data-pumpcard]').count() == 0
        # A rebuild never moves the logged pump entries.
        page.goto('http://localhost:8799/#plan'); page.wait_for_timeout(200)
        page.click('text=Rebuild from now'); page.wait_for_timeout(300)
        f = list(st(page)['flights'].values())[0]
        pev2 = [e for e in f['events'] if e['type'] == 'pump']
        assert [e['at'] for e in pev2] == [e['at'] for e in pev]
        # Log shows the entries and they can be edited like any other.
        page.goto(f"http://localhost:8799/#log/{f['id']}"); page.wait_for_timeout(200)
        log = page.locator('#app').inner_text()
        print('log has pumps:', 'LT + RT pumps on' in log, 'LT + RT pumps off' in log)
        assert 'LT + RT pumps on' in log and 'LT + RT pumps off' in log
        # Tail settings: Tip pumps card, trigger switch, level must be above the floor.
        page.goto('http://localhost:8799/#aircraft'); page.wait_for_timeout(200)
        page.click('a.item:has-text("N12345")'); page.wait_for_timeout(200)
        card = page.locator('[data-pumpsettings]').inner_text()
        print('settings card:', card.replace('\n', ' / ')[:200])
        assert 'Main has room' in card and 'Both tips together' in card
        page.click('[data-act=setPumpOv][data-v=level]'); page.wait_for_timeout(200)
        page.fill('#pu-level', '3'); page.locator('#pu-level').dispatch_event('change'); page.wait_for_timeout(200)
        t = st(page)['tails']['N12345']
        print('after level 3:', t['overrides'].get('pumps'))
        assert t['overrides']['pumps'] == {'trigger': 'level'}
        page.fill('#pu-level', '18'); page.locator('#pu-level').dispatch_event('change'); page.wait_for_timeout(200)
        t = st(page)['tails']['N12345']
        print('after level 18:', t['overrides'].get('pumps'))
        assert t['overrides']['pumps'] == {'trigger': 'level', 'level': 18}
        page.screenshot(path=f'{OUT}/tips-settings.png', full_page=True)
        # PA-32: no pump card, no pump settings, tips are switch tanks as before.
        pg = b.new_context(viewport={'width': 412, 'height': 915}).new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8799/'); pg.fill('#nt-tail', 'N54321'); pg.click('text=Add aircraft')
        typ(pg, '#s-ete', '146'); typ(pg, '#s-fuel', '39'); pg.click('text=Build plan'); pg.wait_for_timeout(200)
        assert pg.locator('[data-pumprow]').count() == 0
        pg.click('text=Start flight')
        assert pg.locator('.tankpick button .t').all_inner_texts() == ['LT', 'LM', 'RM', 'RT']
        typ(pg, '#sd-at', '10000'); pg.click('[data-act=saveStart]'); pg.wait_for_timeout(300)
        print('PA-32: pump card', pg.locator('[data-pumpcard]').count(), '| hint', pg.locator('text=or a tip to log its pump').count())
        assert pg.locator('[data-pumpcard]').count() == 0 and pg.locator('text=or a tip to log its pump').count() == 0
        pg.click('[data-act=tapTank][data-tank=LT]'); pg.wait_for_timeout(100)
        print('PA-32 tip tap opens:', pg.locator('.sheet h2').inner_text())
        assert pg.locator('.sheet h2').inner_text() == 'Record actual switch'
        pg.click('[data-act=closeSheet]'); pg.goto('http://localhost:8799/#aircraft'); pg.click('a.item:has-text("N54321")'); pg.wait_for_timeout(200)
        assert pg.locator('[data-pumpsettings]').count() == 0
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
