import json, os, pathlib, sys
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE.parent / 'index.html').as_uri()
OUT = HERE / 'shots' / 'status'; OUT.mkdir(parents=True, exist_ok=True)
mock = (HERE / 'mockdb.js').read_text()
# The fixtures are for December 2026, so the clock is frozen at 06 Dec 2026, 8 pm IST.
NOW = datetime(2026, 12, 6, 20, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
# Uses Playwright's Chromium; set CHROME_PATH to use an installed Chrome instead.
LAUNCH = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}
cats = [('protein','Protein',250000),('milk','Milk',120000),('bread','Bread',30000),('chicken','Chicken',200000),('eggs','Eggs',100000),('food','Food',300000),('grocery','Grocery',100000),('fare','Fare',100000)]
def plan(spends):
    return {'v':1,'month':'2026-12','salaryPaise':None,'salaryReceived':True,
            'commitments':[{'id':'rent','name':'Rent','amountPaise':1800000,'done':True},{'id':'phone','name':'Phone EMI','amountPaise':300000,'done':True},{'id':'laptop','name':'Laptop EMI','amountPaise':250000,'done':True},{'id':'internet','name':'Internet','amountPaise':100000,'done':True}],
            'savings':{'amountPaise':800000,'transferred':True},'categories':[{'id':i,'name':n,'limitPaise':l} for i,n,l in cats],
            'spends':spends,'wait':[],'tracked':False,'reviewed':False}
def sp(i, amt, cat, d='2026-12-02'): return {'id':i,'date':d,'amountPaise':amt,'categoryId':cat,'kind':'need','note':'','createdAt':1}
cases = {
  'green': [sp('a', 341000, 'food')],
  'amber': [sp('a', 400000, 'food')],
  'red': [sp('a', 650000, 'food')],
  'over': [sp('a', 1250000, 'food')],
}
errors, res = [], {}
p = sync_playwright().start()
b = p.chromium.launch(**LAUNCH, args=['--no-sandbox'])
for name, spends in cases.items():
    ctx = b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    ctx.add_init_script(f"window.__SEED__ = {json.dumps({'data/users/u1/m-2026-12': plan(spends)})}; window.__LOCAL_ONLY__ = false;")
    ctx.add_init_script(mock)
    ctx.clock.set_fixed_time(NOW)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    pg.goto(PAGE, wait_until='domcontentloaded'); pg.wait_for_timeout(1400)
    res[name] = {'mood': pg.evaluate('document.body.className'), 'chip': pg.inner_text('#heroChip'), 'left': pg.inner_text('#heroFig .sr'), 'sub': pg.inner_text('#heroSub')}
    pg.screenshot(path=str(OUT / f'home_{name}.png'))
    pg.click('#peek'); pg.wait_for_timeout(450)
    res[name]['bar'] = pg.get_attribute('#spendSum .pbar i', 'class')
    pg.screenshot(path=str(OUT / f'where_{name}.png'))
    ctx.close()
b.close(); p.stop()
print(json.dumps(res, ensure_ascii=False, indent=1))
print('ERRORS:', errors or 'none')
sys.exit(1 if errors else 0)
