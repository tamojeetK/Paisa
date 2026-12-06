import json, os, pathlib, sys
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE.parent / 'index.html').as_uri()
OUT = HERE / 'shots' / 'flows'; OUT.mkdir(parents=True, exist_ok=True)
mock = (HERE / 'mockdb.js').read_text()
# The fixtures are for December 2026, so the clock is frozen at 06 Dec 2026, 8 pm IST.
NOW = datetime(2026, 12, 6, 20, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
# Uses Playwright's Chromium; set CHROME_PATH to use an installed Chrome instead.
LAUNCH = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}
cats = [('protein','Protein',250000),('milk','Milk',120000),('bread','Bread',30000),('chicken','Chicken',200000),('eggs','Eggs',100000),('food','Food',300000),('grocery','Grocery',100000),('fare','Fare',100000)]
def plan(month, spends=(), **kw):
    d = {'v':1,'month':month,'salaryPaise':None,'salaryReceived':True,
         'commitments':[{'id':'rent','name':'Rent','amountPaise':1800000,'done':True},{'id':'phone','name':'Phone EMI','amountPaise':300000,'done':True},{'id':'laptop','name':'Laptop EMI','amountPaise':250000,'done':True},{'id':'internet','name':'Internet','amountPaise':100000,'done':True}],
         'savings':{'amountPaise':800000,'transferred':True},
         'categories':[{'id':i,'name':n,'limitPaise':l} for i,n,l in cats],'spends':list(spends),'wait':[],'tracked':False,'reviewed':False}
    d.update(kw); return d
# test-only sample spends so the screens show a working month (same as the mockup)
sample = [
 {'id':'a1','date':'2026-12-03','amountPaise':42000,'categoryId':'grocery','kind':'need','note':'Vegetables and fruit','createdAt':1},
 {'id':'a2','date':'2026-12-04','amountPaise':25000,'categoryId':'food','kind':'wish','note':'Dinner out','createdAt':2},
 {'id':'a3','date':'2026-12-05','amountPaise':250000,'categoryId':'protein','kind':'need','note':'Whey protein','createdAt':3},
 {'id':'a4','date':'2026-12-05','amountPaise':6000,'categoryId':'milk','kind':'need','note':'Milk','createdAt':4},
 {'id':'a5','date':'2026-12-05','amountPaise':18000,'categoryId':'fare','kind':'need','note':'Metro and auto','createdAt':5},
]
U = 'data/users/u1/'
errors = []
def session(seed, w=390, h=844, local_only=False):
    p = sync_playwright().start()
    b = p.chromium.launch(**LAUNCH, args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width':w,'height':h}, device_scale_factor=2, is_mobile=w<600, has_touch=w<600)
    ctx.add_init_script(f"window.__SEED__ = {json.dumps(seed)}; window.__LOCAL_ONLY__ = {json.dumps(local_only)};")
    ctx.add_init_script(mock)
    ctx.clock.set_fixed_time(NOW)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    pg.on('console', lambda m: errors.append(f'console: {m.text}') if m.type == 'error' and 'fonts.g' not in m.text else None)
    pg.goto(PAGE, wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    return p, b, pg
def shot(pg, name): pg.screenshot(path=str(OUT / f'{name}.png'))
def overflow(pg, name):
    r = pg.evaluate("""() => { const o = []; const de = document.documentElement; if (de.scrollWidth > de.clientWidth) o.push('page ' + de.scrollWidth + '>' + de.clientWidth);
      for (const el of document.querySelectorAll('.screen, .sheet-in')) { if (el.offsetParent !== null && el.scrollWidth > el.clientWidth + 1) o.push(el.className + ' ' + el.scrollWidth + '>' + el.clientWidth); } return o; }""")
    if r: errors.append(f'{name}: overflow {r}')
store = lambda pg: pg.evaluate("window.__STORE__.get('data/users/u1/m-2026-12')")
res = {}
cur = {U+'m-2026-12': plan('2026-12', sample)}

# 1. home, sheets and screens at phone size
p, b, pg = session(cur)
res['hero'] = pg.inner_text('#heroFig .sr'); res['mood'] = pg.evaluate('document.body.className'); res['chip'] = pg.inner_text('#heroChip'); res['sub'] = pg.inner_text('#heroSub')
res['strip'] = [pg.inner_text('#stripSave'), pg.inner_text('#stripBills')]; res['status'] = pg.inner_text('#status')
shot(pg, '01_home'); overflow(pg, 'home')
pg.click('#peek'); pg.wait_for_timeout(500); shot(pg, '02_where_top'); overflow(pg, 'where')
res['where_expl'] = pg.inner_text('#spendSum .expl'); res['cat_first'] = pg.inner_text('#catList li:first-child')
pg.evaluate("document.querySelector('#v-spends .sheet-in').scrollTop = 700"); pg.wait_for_timeout(200); shot(pg, '03_where_mid')
pg.evaluate("document.querySelector('#v-spends .sheet-in').scrollTop = 99999"); pg.wait_for_timeout(200); shot(pg, '04_where_end')
pg.keyboard.press('Escape'); pg.wait_for_timeout(200); res['esc_closes'] = pg.is_hidden('#v-spends')
pg.click('#planOpen'); pg.wait_for_timeout(500); shot(pg, '05_plan_top'); overflow(pg, 'plan')
pg.evaluate("document.querySelector('#v-plan .sheet-in').scrollTop = 760"); pg.wait_for_timeout(200); shot(pg, '06_plan_mid')
pg.evaluate("document.querySelector('#v-plan .sheet-in').scrollTop = 99999"); pg.wait_for_timeout(200); shot(pg, '07_plan_end')
pg.click('#v-plan [data-back]'); pg.wait_for_timeout(200)
pg.click('#decideOpen'); pg.wait_for_timeout(500); shot(pg, '08_decide_example'); overflow(pg, 'decide')
res['example_buy_disabled'] = pg.is_disabled('#dBuy')
pg.click('#dAmt'); pg.fill('#dAmt', '2499'); pg.fill('#dWhat', 'Running shoes'); pg.click('#dCats [data-cat=other]'); pg.click('#dKind [data-k=wish]'); pg.wait_for_timeout(300)
res['d_2499_wish'] = pg.inner_text('#verdict .badge'); res['d_story'] = pg.inner_text('#story'); res['d_eaten'] = pg.evaluate("document.querySelectorAll('#calDays i.eat').length")
res['d_cal_label'] = pg.get_attribute('#cal', 'aria-label'); res['d_screen_mood'] = pg.get_attribute('#v-decide', 'class')
shot(pg, '09_decide_2499')
pg.click('#dNums summary'); pg.wait_for_timeout(200); res['d_numbers'] = pg.inner_text('#impact'); shot(pg, '10_decide_numbers')
pg.fill('#dAmt', '9000'); pg.wait_for_timeout(200); res['d_9000_wish'] = pg.inner_text('#verdict .badge'); shot(pg, '11_decide_9000')
pg.click('#dKind [data-k=need]'); pg.wait_for_timeout(200); res['d_9000_need'] = pg.inner_text('#verdict .badge')
pg.fill('#dAmt', '300'); pg.click('#dCats [data-cat=food]'); pg.wait_for_timeout(200); res['d_300_food'] = pg.inner_text('#verdict .badge'); shot(pg, '12_decide_go')
pg.click('#dBuy'); pg.wait_for_timeout(1000)
res['after_buy'] = {'toast': pg.inner_text('#toast span'), 'decide_closed': pg.is_hidden('#v-decide'), 'spends': len(store(pg)['spends']), 'hero': pg.inner_text('#heroFig .sr')}
pg.click('#logOpen'); pg.wait_for_timeout(400)
res['log_default_cat'] = pg.inner_text('#lCats [aria-checked=true]'); shot(pg, '13_log_empty'); overflow(pg, 'log')
for k in ['1','2','5','0','.','5']: pg.click(f'#v-log [data-key="{k}"]')
pg.click('#lCats [data-cat=chicken]'); pg.fill('#lNote', 'Licious'); pg.wait_for_timeout(200)
res['log_info'] = pg.inner_text('#lInfo'); res['log_btn'] = pg.inner_text('#lSave'); shot(pg, '14_log_typed')
pg.click('#lSave'); pg.wait_for_timeout(1000)
d = store(pg); res['logged'] = [s['amountPaise'] for s in d['spends'] if s['note'] == 'Licious']; res['log_closed'] = pg.is_hidden('#v-log')
# edit an existing spend from the list
pg.click('#peek'); pg.wait_for_timeout(400)
pg.click('[data-spend=a5]'); pg.wait_for_timeout(400)
res['edit_title'] = pg.inner_text('#logTitle'); res['edit_amt'] = pg.inner_text('#lAmtShow .sr')
pg.click('#v-log [data-key="back"]'); pg.click('#v-log [data-key="back"]'); pg.click('#v-log [data-key="back"]'); pg.click('#v-log [data-key="2"]'); pg.click('#v-log [data-key="0"]'); pg.click('#v-log [data-key="0"]')
pg.click('#lSave'); pg.wait_for_timeout(900)
res['edited'] = [s['amountPaise'] for s in store(pg)['spends'] if s['id'] == 'a5']; res['back_on_where'] = pg.is_visible('#v-spends')
pg.click('#v-spends [data-back]'); pg.wait_for_timeout(200)
# park a wish, then check it again from the list and buy it
pg.click('#decideOpen'); pg.wait_for_timeout(300)
pg.click('#dAmt'); pg.fill('#dAmt', '9000'); pg.fill('#dWhat', 'Sneakers'); pg.click('#dCats [data-cat=other]'); pg.click('#dKind [data-k=wish]')
pg.click('#dWait'); pg.wait_for_timeout(900)
res['parked'] = len(store(pg)['wait'])
pg.click('#peek'); pg.wait_for_timeout(300)
pg.click('[data-wcheck]'); pg.wait_for_timeout(400)
res['check_again'] = {'what': pg.input_value('#dWhat'), 'amt': pg.inner_text('#dAmtShow .sr'), 'wait_btn': pg.inner_text('#dWait'), 'verdict': pg.inner_text('#verdict .badge')}
pg.fill('#dAmt', '2000'); pg.wait_for_timeout(100); pg.click('#dBuy'); pg.wait_for_timeout(900)
d = store(pg); res['after_parked_buy'] = {'wait': len(d['wait']), 'sneakers_spend': [s['amountPaise'] for s in d['spends'] if s['note'] == 'Sneakers']}
pg.click('#v-spends [data-back]'); pg.wait_for_timeout(200)
# salary in plan
pg.click('#planOpen'); pg.wait_for_timeout(300)
pg.fill('#pSalary', '48000'); pg.press('#pSalary', 'Tab'); pg.wait_for_timeout(900)
res['salary'] = store(pg)['salaryPaise']; res['buffer_line'] = pg.inner_text('#pTotals .sum'); res['check_buffer'] = pg.inner_text('[data-ck=buffer]')
pg.click('[data-ck=tracked]'); pg.wait_for_timeout(700); res['tracked'] = store(pg)['tracked']
shot(pg, '15_plan_salary')
pg.click('#v-plan [data-back]'); pg.wait_for_timeout(300); shot(pg, '16_home_after'); res['home_after'] = pg.inner_text('#heroFig .sr'); res['status_after'] = pg.inner_text('#status')
b.close(); p.stop()

# 2. a month with nothing spent yet: salary not added, everything ticked
real = {U+'m-2026-12': plan('2026-12', [])}
p, b, pg = session(real)
res['real'] = {'hero': pg.inner_text('#heroFig .sr'), 'sub': pg.inner_text('#heroSub'), 'chip': pg.inner_text('#heroChip'), 'mood': pg.evaluate('document.body.className')}
shot(pg, '17_fresh_home'); b.close(); p.stop()

# 3. over plan (with salary, buffer covering it) and a small phone
over = {U+'m-2026-12': plan('2026-12', sample + [{'id':'z','date':'2026-12-05','amountPaise':980000,'categoryId':'other','kind':'need','note':'Laptop repair','createdAt':9}], salaryPaise=4800000)}
p, b, pg = session(over, 360, 740)
res['over'] = {'label': pg.inner_text('#heroLabel'), 'hero': pg.inner_text('#heroFig .sr'), 'sub': pg.inner_text('#heroSub'), 'mood': pg.evaluate('document.body.className')}
shot(pg, '18_over_360'); overflow(pg, 'over360'); b.close(); p.stop()
for w, h in [(320, 640), (414, 896)]:
    p, b, pg = session(cur, w, h)
    shot(pg, f'19_home_{w}'); overflow(pg, f'home{w}')
    pg.click('#decideOpen'); pg.wait_for_timeout(400); shot(pg, f'20_decide_{w}'); overflow(pg, f'decide{w}')
    pg.click('#v-decide [data-back]'); pg.click('#logOpen'); pg.wait_for_timeout(400); shot(pg, f'21_log_{w}'); overflow(pg, f'log{w}')
    pg.click('#v-log [data-back]'); pg.click('#planOpen'); pg.wait_for_timeout(400); overflow(pg, f'plan{w}')
    b.close(); p.stop()

# 4. desktop, keyboard entry in the log screen
p, b, pg = session(cur, 1280, 900)
shot(pg, '22_desktop_home'); overflow(pg, 'desktop')
pg.click('#logOpen'); pg.wait_for_timeout(300); pg.keyboard.type('250'); pg.wait_for_timeout(100)
res['kbd_amount'] = pg.inner_text('#lAmtShow .sr'); pg.keyboard.press('Enter'); pg.wait_for_timeout(900)
res['kbd_saved'] = [s['amountPaise'] for s in store(pg)['spends'] if s['amountPaise'] == 25000 and s['id'] not in ('a2',)]
pg.click('#peek'); pg.wait_for_timeout(300); shot(pg, '23_desktop_where'); b.close(); p.stop()

# 5. new month from last month, empty start, no saved data
prev_only = {U+'m-2026-11': plan('2026-11', [{'id':'n1','date':'2026-11-20','amountPaise':1310000,'categoryId':'food','kind':'wish','note':'','createdAt':1}], salaryPaise=4800000)}
p, b, pg = session(prev_only)
res['rollover'] = {'dialog': pg.is_visible('#rvDlg'), 'title': pg.inner_text('#rvTitle') if pg.is_visible('#rvDlg') else '', 'new_doc': pg.evaluate("!!window.__STORE__.get('data/users/u1/m-2026-12')")}
shot(pg, '24_rollover'); b.close(); p.stop()
p, b, pg = session({})
res['empty'] = {'plan_open': pg.is_visible('#v-plan'), 'intro': pg.is_visible('#planIntro')}
shot(pg, '25_empty'); b.close(); p.stop()
p, b, pg = session({}, local_only=True)
res['local_only'] = {'status': pg.inner_text('#status'), 'plan_open': pg.is_visible('#v-plan')}
b.close(); p.stop()

print(json.dumps(res, ensure_ascii=False, indent=1))
print('ERRORS:', errors if errors else 'none')
sys.exit(1 if errors else 0)
