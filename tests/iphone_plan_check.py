"""Types a whole plan into a fresh install on an emulated iPhone (WebKit), the way a person does,
then checks that every amount was kept and that Home shows what is left to spend.

The taps matter: on iPhone, tapping a button does not take the cursor out of a field, so
"Add a bill" and the close button are tapped while an amount is still being typed.
Needs WebKit for Playwright: python -m playwright install webkit
"""
import functools, http.server, json, pathlib, sys, tempfile, threading
from datetime import datetime, timedelta, timezone
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
site = pathlib.Path(tempfile.mkdtemp())
(site / 'app').symlink_to(ROOT, target_is_directory=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('localhost', 0), functools.partial(Quiet, directory=str(site)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f'http://localhost:{server.server_port}/app/'
NOW = datetime(2026, 12, 16, 0, 40, tzinfo=timezone(timedelta(hours=5, minutes=30)))

errors, res = [], {}
def check(name, got, want):
    res[name] = 'ok' if got == want else f'FAILED: got {got!r}, want {want!r}'
    if got != want: errors.append(name)

with sync_playwright() as p:
    b = p.webkit.launch()
    ctx = b.new_context(**p.devices['iPhone 15'])
    ctx.clock.set_fixed_time(NOW)
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errors.append(f'pageerror: {e}'))
    pg.goto(URL); pg.wait_for_timeout(1500)
    check('a fresh install opens the plan', pg.is_visible('#v-plan'), True)

    def tap_and_type(target, text):
        (pg.tap(target) if isinstance(target, str) else target.tap()); pg.wait_for_timeout(120)
        pg.keyboard.type(text, delay=25); pg.wait_for_timeout(120)
    last_amount = lambda: pg.query_selector_all('#pCommit [data-f=amount]')[-1]

    tap_and_type('#pSalary', '50000')
    tap_and_type('#pSave', '10000')
    tap_and_type('#pCommit [data-f=amount]', '23500')
    pg.tap('#addCommit'); pg.wait_for_timeout(250)       # Rent's amount is still the focused field here
    pg.keyboard.type('Phone EMI', delay=20)
    tap_and_type(last_amount(), '4500')
    pg.tap('#addCommit'); pg.wait_for_timeout(250)
    pg.keyboard.type('Laptop EMI', delay=20)
    tap_and_type(last_amount(), '1500')
    check('own expenses in the plan', pg.inner_text('#legend li:nth-child(3) b'), '₹10,500')
    pg.tap('#v-plan [data-back]'); pg.wait_for_timeout(1000)   # closed while 1,500 is still being typed

    stored = pg.evaluate("""(() => { const m = JSON.parse(localStorage.getItem('paisa.v1')).months['2026-12'];
        return { salary: m.salaryPaise, savings: m.savings.amountPaise, bills: m.commitments.map(c => [c.name, c.amountPaise]) }; })()""")
    check('salary kept', stored['salary'], 5000000)
    check('savings kept', stored['savings'], 1000000)
    check('bills kept', stored['bills'], [['Rent', 2350000], ['Phone EMI', 450000], ['Laptop EMI', 150000]])
    check('Home: left to spend', pg.inner_text('#heroFig .sr'), '₹10,500')
    check('Home: per day', pg.inner_text('#heroSub'), '₹656 a day till 31 Dec')
    check('Home: status', [pg.inner_text('#heroChip'), pg.evaluate("!!document.querySelector('#v-home.mood-ok, body.mood-ok, .mood-ok')")], ['Nothing spent yet', True])

    pg.reload(); pg.wait_for_timeout(1500)
    check('still there after reopening', pg.inner_text('#heroFig .sr'), '₹10,500')
    b.close()
server.shutdown()

print(json.dumps(res, ensure_ascii=False, indent=1))
print('ERRORS:', errors or 'none')
sys.exit(1 if errors else 0)
