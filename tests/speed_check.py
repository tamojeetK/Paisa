"""How long the installed app takes to show Home when reopened on a slow connection.

Serves the app with every page request held back by DELAY seconds (a slow mobile network),
installs it, then reopens it and times how long until Home shows the amount left.
Fails if reopening takes longer than LIMIT seconds. Then publishes a changed page and checks
that the open app offers the new version, and that Reload shows it.
"""
import functools, http.server, json, os, pathlib, sys, tempfile, threading, time
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DELAY, LIMIT = 2.5, 1.0
NOW = datetime(2026, 12, 16, 13, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
LAUNCH = {'executable_path': os.environ['CHROME_PATH']} if os.environ.get('CHROME_PATH') else {}

site = pathlib.Path(tempfile.mkdtemp())
(site / 'app').symlink_to(ROOT, target_is_directory=True)
NEW = {'on': False}   # when on, the page carries a marker, as if a new version was deployed
class Slow(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self):   # the same caching rule Netlify uses: always check with the server
        self.send_header('Cache-Control', 'public, max-age=0, must-revalidate'); super().end_headers()
    def do_GET(self):
        if self.path.split('?')[0] in ('/app/', '/app/index.html'):
            time.sleep(DELAY)
            if NEW['on']:
                body = (ROOT / 'index.html').read_bytes().replace(b'</body>', b'<!-- paisa-next -->\n</body>')
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body); return
        super().do_GET()
server = http.server.ThreadingHTTPServer(('localhost', 0), functools.partial(Slow, directory=str(site)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://localhost:{server.server_port}/app/'

month = {'v': 1, 'month': '2026-12', 'salaryPaise': 5000000, 'salaryReceived': True,
         'commitments': [{'id': 'rent', 'name': 'Rent', 'amountPaise': 2350000, 'done': True}],
         'savings': {'amountPaise': 1000000, 'transferred': True},
         'categories': [{'id': 'food', 'name': 'Food', 'limitPaise': 0}], 'spends': [], 'wait': [], 'tracked': False, 'reviewed': False}
SEED = f"if (!localStorage.getItem('paisa.v1')) localStorage.setItem('paisa.v1', {json.dumps(json.dumps({'months': {'2026-12': month}}))});"
HERO = "() => { const e = document.querySelector('#heroFig .sr'); return !!(e && e.textContent.trim()); }"

res, errors = {}, []
with sync_playwright() as p:
    # Google Fonts are pointed at a closed port, so the timing measures Paisa rather than this machine's network.
    # (Not done with request interception, which switches off the browser's HTTP cache and changes how updates behave.)
    no_fonts = '--host-resolver-rules=MAP fonts.googleapis.com 127.0.0.1:9, MAP fonts.gstatic.com 127.0.0.1:9'
    ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), **LAUNCH, args=['--no-sandbox', no_fonts], viewport={'width': 393, 'height': 852})
    ctx.add_init_script(SEED); ctx.clock.set_fixed_time(NOW)
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    t0 = time.perf_counter(); pg.goto(URL); pg.wait_for_function(HERO, timeout=20000)
    res['first open (nothing saved yet)'] = round(time.perf_counter() - t0, 2)
    pg.evaluate('navigator.serviceWorker.ready'); pg.wait_for_timeout(500)
    pg.close()
    for i in (1, 2):
        pg = ctx.new_page()
        t0 = time.perf_counter(); pg.goto(URL, wait_until='commit'); pg.wait_for_function(HERO, timeout=20000)
        res[f'reopen {i}'] = round(time.perf_counter() - t0, 2)
        pg.wait_for_timeout(DELAY * 1000 + 500); pg.close()
    NEW['on'] = True
    pg = ctx.new_page(); pg.goto(URL, wait_until='commit'); pg.wait_for_function(HERO, timeout=20000)
    try:
        pg.wait_for_function("() => document.querySelector('#toast').classList.contains('on') && document.querySelector('#toast span').textContent === 'Paisa was updated'", timeout=(DELAY + 3) * 1000)
        pg.click('#toast button'); pg.wait_for_function(HERO, timeout=20000); pg.wait_for_timeout(300)
        res['new version offered, and shown after Reload'] = pg.evaluate("document.documentElement.innerHTML.includes('paisa-next')")
    except Exception as e:
        res['new version offered, and shown after Reload'] = False
    if not res['new version offered, and shown after Reload']: errors.append('update was not offered')
    ctx.close()
server.shutdown()

errors += [f'{k} took over {LIMIT}s' for k, v in res.items() if k.startswith('reopen') and v > LIMIT]
print(json.dumps({'page delay (s)': DELAY, **res}, indent=1))
print('ERRORS:', errors or 'none')
sys.exit(1 if errors else 0)
