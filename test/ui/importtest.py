# ForeFlight import link (#import?...): fills Setup, never builds, never touches an active flight, never sets cruise gph.
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import ROOT, OUT
import subprocess, time, json
from playwright.sync_api import sync_playwright
PORT = '8862'
srv = subprocess.Popen([sys.executable, '-m', 'http.server', PORT, '--directory', ROOT], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); errs = []
S = OUT + '/'
BASE = f'http://localhost:{PORT}/'
st = lambda page: json.loads(page.evaluate("localStorage['burnplan.v1']"))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(); page = b.new_page(viewport={'width': 412, 'height': 1400})
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.goto(BASE); page.fill('#nt-tail', 'N12345'); page.click('text=Add aircraft'); page.wait_for_timeout(200)
        # second tail, to check the link picks the matching one
        page.click('nav.tabs a:has-text("Settings")'); page.wait_for_timeout(200)
        if page.locator('#nt-tail').count() == 0: page.click('text=Add aircraft'); page.wait_for_timeout(200)
        page.fill('#nt-tail', 'N54321'); page.click('button:has-text("Add aircraft")'); page.wait_for_timeout(200)
        tails = sorted(st(page)['tails'].keys()); print('tails:', tails)

        # 1. fresh import from the link
        page.goto(BASE + '#import?from=kaaa&to=KBBB&ete=3:57&fuel=58.04&tail=n-12345'); page.wait_for_timeout(400)
        print('hash after:', page.evaluate('location.hash'))
        assert page.evaluate('location.hash') == '#setup'
        note = page.locator('[data-importnote]').inner_text(); print('note:', note.replace('\n', ' '))
        assert 'KAAA → KBBB' in note and '3:57' in note and '58.0 gal' in note
        assert page.locator('#s-from').input_value() == 'KAAA' and page.locator('#s-to').input_value() == 'KBBB'
        assert page.locator('#s-ete').input_value() == '3:57' and page.locator('#s-fuel').input_value() == '58'
        assert page.locator('#s-tail').input_value() == 'N12345'
        s = st(page); assert not s.get('flights'), 'import must not build a flight'
        assert page.locator('[data-d=cruiseGph]').count() == 0 or page.locator('[data-d=cruiseGph]').input_value() == '', 'cruise gph stays blank'
        page.screenshot(path=S + 'import_setup.png', full_page=True)
        # reload: link is not applied again (draft kept, note gone)
        page.reload(); page.wait_for_timeout(300)
        assert page.locator('[data-importnote]').count() == 0 and page.locator('#s-from').input_value() == 'KAAA'

        # 2. unknown tail: keeps current tail and says so; missing fuel is reported
        page.goto(BASE + '#import?from=KCCC&to=KDDD&ete=95&tail=N99999'); page.wait_for_timeout(400)
        note = page.locator('[data-importnote]').inner_text(); print('note2:', note.replace('\n', ' '))
        assert "N99999 isn't in Burnplan, so it's set for N12345" in note and 'No total fuel' in note and page.locator('#s-ete').input_value() == '1:35'

        # 3. build a planned flight, then a link for a different route asks first
        page.goto(BASE + '#import?from=KAAA&to=KBBB&ete=2:00&fuel=40&tail=N12345'); page.wait_for_timeout(400)
        page.locator('[data-act=buildPlan]').click(); page.wait_for_timeout(400)
        fid = st(page)['activeFlightId']; assert fid
        page.goto(BASE + '#import?from=KEEE&to=KFFF&ete=1:00&fuel=25'); page.wait_for_timeout(400)
        sheet = page.inner_text('#sheet'); print('ask:', sheet.replace('\n', ' '))
        assert 'Replace it' in sheet
        page.locator('#sheet button:has-text("Replace")').click(); page.wait_for_timeout(400)
        s = st(page); assert s['flights'][fid]['status'] == 'saved' and not s.get('activeFlightId'), 'old plan kept in the Log'
        assert page.locator('#s-from').input_value() == 'KEEE'
        # same route as planned flight: just edits its setup (no ask)
        page.locator('[data-act=buildPlan]').click(); page.wait_for_timeout(400)
        fid2 = st(page)['activeFlightId']
        page.goto(BASE + '#import?from=KEEE&to=KFFF&ete=1:10&fuel=27'); page.wait_for_timeout(400)
        assert page.inner_text('#sheet').strip() == '' and page.locator('#s-ete').input_value() == '1:10'
        assert st(page)['flights'][fid2]['eteMin'] == 60, 'nothing changes until Build'

        # 4. active flight: nothing imported
        page.locator('[data-act=buildPlan]').click(); page.wait_for_timeout(400)
        s = st(page); f = s['flights'][fid2]; f['status'] = 'active'; f['engineStart'] = int(time.time() * 1000) - 600000; f['takeoff'] = f['engineStart'] + 300000
        page.evaluate("s => { localStorage['burnplan.v1'] = s }", json.dumps(s)); page.goto(BASE + '#plan'); page.reload(); page.wait_for_timeout(400)
        before = st(page)['flights'][fid2]
        page.goto(BASE + '#import?from=KXXX&to=KYYY&ete=5:00&fuel=80'); page.wait_for_timeout(600)
        print('active hash:', page.evaluate('location.hash'), 'toast:', page.locator('#toast').all_inner_texts())
        after = st(page)['flights'][fid2]
        assert after['from'] == 'KEEE' and after['eteMin'] == before['eteMin'] and after['plan'] == before['plan']
        assert 'not imported' in ' '.join(page.locator('#toast').all_inner_texts())
        b.close()
finally: srv.terminate()
print('ERRORS', errs)
