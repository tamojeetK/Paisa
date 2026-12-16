"""Checks Paisa as an installed web app, the way GitHub Pages serves it.

Serves the repository at http://localhost:<port>/Paisa/, then checks that Chrome finds the app
installable, that the service worker saves the app, that a spend logged online is still there
after an offline reload, and that a cold start with no network opens the app.
"""
import functools, http.server, json, os, pathlib, sys, tempfile, threading
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
NOW = datetime(2026, 12, 6, 20, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
LAUNCH = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}

site = pathlib.Path(tempfile.mkdtemp())
(site / 'Paisa').symlink_to(ROOT, target_is_directory=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('localhost', 0), functools.partial(Quiet, directory=str(site)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://localhost:{server.server_port}/Paisa/'

cats = [('protein','Protein',250000),('milk','Milk',120000),('bread','Bread',30000),('chicken','Chicken',200000),('eggs','Eggs',100000),('food','Food',300000),('grocery','Grocery',100000),('fare','Fare',100000)]
month = {'v':1,'month':'2026-12','salaryPaise':None,'salaryReceived':True,
         'commitments':[{'id':'rent','name':'Rent','amountPaise':1800000,'done':True}],
         'savings':{'amountPaise':800000,'transferred':True},
         'categories':[{'id':i,'name':n,'limitPaise':l} for i,n,l in cats],
         'spends':[{'id':'a1','date':'2026-12-03','amountPaise':42000,'categoryId':'grocery','kind':'need','note':'Vegetables','createdAt':1}],
         'wait':[],'tracked':False,'reviewed':False}
SEED = f"if (!localStorage.getItem('paisa.v1')) localStorage.setItem('paisa.v1', {json.dumps(json.dumps({'months': {'2026-12': month}}))});"

errors, res = [], {}
def check(name, ok, detail=''):
    res[name] = 'ok' if ok else f'FAILED {detail}'
    if not ok: errors.append(f'{name}: {detail}')

with sync_playwright() as p:
    # a normal (not incognito) profile, since Chrome never offers to install from incognito
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), **LAUNCH, args=['--no-sandbox'], viewport={'width': 393, 'height': 852})
    ctx.add_init_script(SEED)
    ctx.clock.set_fixed_time(NOW)
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    pg.goto(URL, wait_until='domcontentloaded'); pg.wait_for_timeout(1500)

    sw = pg.evaluate("""async () => { const r = await navigator.serviceWorker.ready; return { scope: r.scope, active: !!r.active }; }""")
    check('service worker active, scoped to /Paisa/', sw['active'] and sw['scope'] == URL, json.dumps(sw))
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(1200)
    check('page controlled by the service worker', pg.evaluate('!!navigator.serviceWorker.controller'))
    saved = pg.evaluate("""async () => { const k = (await caches.keys()).find(k => /^paisa-v\\d+$/.test(k)); const c = await caches.open(k); return (await c.keys()).map(r => new URL(r.url).pathname); }""")
    check('app files saved for offline', all(f'/Paisa/{f}' in saved for f in ['', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png']), json.dumps(saved))

    cdp = ctx.new_cdp_session(pg)
    man = cdp.send('Page.getAppManifest')
    check('manifest parses', not man.get('errors') and man.get('url', '').endswith('/Paisa/manifest.webmanifest'), json.dumps(man.get('errors')))
    inst = cdp.send('Page.getInstallabilityErrors')
    check('Chrome finds it installable', not inst.get('installabilityErrors'), json.dumps(inst.get('installabilityErrors')))
    icons = pg.evaluate("""async () => Promise.all(['icons/icon-192.png','icons/icon-512.png','icons/icon-maskable-512.png','icons/apple-touch-icon.png'].map(async u => {
        const r = await fetch(u); const b = await createImageBitmap(await r.blob()); return u + ' ' + r.status + ' ' + b.width + 'x' + b.height; }))""")
    check('icons load at their sizes', icons == ['icons/icon-192.png 200 192x192','icons/icon-512.png 200 512x512','icons/icon-maskable-512.png 200 512x512','icons/apple-touch-icon.png 200 180x180'], json.dumps(icons))
    check('saves on this device', pg.inner_text('#status') == 'Saved on this device', pg.inner_text('#status'))

    # log a spend online, then go offline and reload
    pg.click('#logOpen'); pg.wait_for_timeout(400)
    for k in ['3', '2', '0']: pg.click(f'#v-log [data-key="{k}"]')
    pg.click('#lCats [data-cat=fare]'); pg.click('#lSave'); pg.wait_for_timeout(1200)
    before = pg.inner_text('#heroFig .sr')
    ctx.set_offline(True)
    pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
    after = pg.inner_text('#heroFig .sr')
    stored = pg.evaluate("JSON.parse(localStorage.getItem('paisa.v1')).months['2026-12'].spends.map(s => s.amountPaise)")
    check('offline reload opens with the new spend', after == before and 32000 in stored, f'{before} vs {after}, spends {stored}')

    # cold start with no network: a new tab, offline the whole time
    pg2 = ctx.new_page(); pg2.on('pageerror', lambda e: errors.append(f'pageerror (cold): {e}'))
    pg2.goto(URL, wait_until='domcontentloaded'); pg2.wait_for_timeout(1500)
    check('cold start offline opens the app', pg2.inner_text('#heroFig .sr') == before, pg2.inner_text('#heroFig .sr'))
    res['left to spend'] = before
    ctx.close()
server.shutdown()

print(json.dumps(res, ensure_ascii=False, indent=1))
print('ERRORS:', errors or 'none')
sys.exit(1 if errors else 0)
