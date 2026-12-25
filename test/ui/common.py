# Shared paths for the UI regression tests.
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))   # the app (served as-is)
OUT = os.environ.get('BURNPLAN_SHOTS', os.path.join(os.path.dirname(__file__), 'shots'))  # screenshots (gitignored)
os.makedirs(OUT, exist_ok=True)

# ---- v48 redesign helpers: setup sections fold, plan legs edit in a sheet ----
def open_setup(page):
    """Unfold Setup's Burn profile and Reserve & alternate sections so their fields can be filled."""
    page.evaluate("document.querySelectorAll('details.setupsec').forEach((d) => { d.open = true; })")

def leg_rows(page):
    """[(tank, minutes, gal after)] for each plan leg still ahead, read from the leg rows."""
    return page.locator('.legcard[data-act=openLeg]').evaluate_all("els => els.map(e => [e.dataset.tank, e.dataset.min, e.dataset.after])")

def open_leg(page, i):
    page.locator('.legcard[data-act=openLeg]').nth(i).dispatch_event('click'); page.wait_for_timeout(150)

def close_sheet(page):
    if page.locator('#sheet .scrim').count():
        page.locator('#sheet [data-act=closeSheet]').first.dispatch_event('click'); page.wait_for_timeout(100)

def edit_leg(page, i, field, value):
    """Open leg i's sheet, set 'tank' / 'min' / 'after', then close the sheet."""
    open_leg(page, i)
    sel = {'tank': '[data-leg-tank]', 'min': '[data-leg-min]', 'after': '[data-leg-after]'}[field]
    el = page.locator('#sheet ' + sel)
    if field == 'tank': el.select_option(value)
    else: el.fill(str(value)); el.dispatch_event('change')
    page.wait_for_timeout(200)
    close_sheet(page)
