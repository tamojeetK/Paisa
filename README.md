# Paisa

A private budget app for one person in India. Plan the month, log what you spend, and check "Can I buy this?" before buying anything. Money is in rupees with Indian digit grouping (₹1,23,456), dates are DD MMM YYYY, and the day is worked out in IST.

**Use it on a phone:** open https://paisa-42kb.netlify.app, then:

- iPhone: in Safari, tap Share, then Add to Home Screen.
- Android: in Chrome, install it from the menu.

Once installed it opens full screen like an app, opens instantly from the copy saved on the phone, and works offline. Your data stays on that phone. When a new version is published, Paisa offers to reload into it.

| Home | Where it went | Plan | Can I buy this? | Log a spend |
|---|---|---|---|---|
| ![Home](docs/screens/home.png) | ![Where it went](docs/screens/where-it-went.png) | ![Plan](docs/screens/plan.png) | ![Can I buy this?](docs/screens/can-i-buy.png) | ![Log a spend](docs/screens/log-a-spend.png) |

## How it works

- **Home** shows one number: what is left to spend this month, and how much that allows per day until month end.
- **The colour is the month's status.** It compares the money you can spend per day now with the daily amount the plan started with:
  - green, "On track": 85% or more of the planned daily amount
  - amber, "Getting tight": 60% to 85%
  - red, "Running low": under 60%, or "Over plan" once spending passes the month's limit

  ![Green, amber and red](docs/screens/status-colours.png)
- **Plan**: salary, bills and EMIs, savings (locked, never counted as spendable), and an optional limit for each category. With no limits, everything the salary leaves after bills and savings is the month's spending money. With limits, spending is capped by them and the rest is a buffer. A checklist tracks what has been set aside. Amounts save as you type.
- **Can I buy this?** gives a verdict for a need or a wish, shows on a calendar how many days of spending the purchase eats, and lets you park a wish for later.
- **Log a spend**: a keypad entry that also works with a physical keyboard.
- **A new month** copies the plan, resets the ticks, drops finished EMIs and carries parked wishes.

## Data

- With cloud storage available, each month is one private document per user at `data/users/<uid>/m-YYYY-MM`.
- Without it, for example opened as a plain web page or installed from the link above, the app keeps data in `localStorage` on that device only, and asks the browser to keep it.
- Plan → Backup and restore copies a month as text, or restores one from text. Use it to move a month to another phone or browser.
- Money is stored as whole paise (integers), never floating point.
- Reading bank SMS is not built yet. `sms-parser/` holds a synthetic test corpus and its schema. The rule for the parser: read on the device, keep only the parsed fields, never store the message text.

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole app in one file. The money and date logic sits between `// <logic>` and `// </logic>` so tests can load it. |
| `manifest.webmanifest`, `icons/` | Name, colours and icons for installing the app on a phone. |
| `netlify.toml` | Tells Netlify to publish the repository as it is, with no build step. |
| `sw.js` | Offline support and instant opening: the app opens from the copy saved on the phone, fetches the newest version in the background, and offers Reload when one arrives. |
| `tests/test_logic.mjs` | 68 checks of the logic: money parsing and formatting, IST dates, totals, status, verdicts, month rollover. |
| `tests/browser_check.py` | Clicks through every screen at 320, 360, 390, 414 and 1280 px wide; fails on page errors or sideways overflow. |
| `tests/status_check.py` | Renders the green, amber, red and over states. |
| `tests/iphone_plan_check.py` | On an emulated iPhone (WebKit), types a whole plan into a fresh install, tapping buttons mid-typing the way people do, and checks every amount is kept and Home shows what is left. |
| `tests/speed_check.py` | Holds every page request back 2.5 seconds, like a slow mobile network, and checks the installed app still reopens within a second; then checks a new version is offered and shows after Reload. |
| `tests/pwa_check.py` | Serves the app the way GitHub Pages does and checks that Chrome finds it installable, that a spend survives an offline reload, and that it opens with no network. |
| `tests/mockdb.js` | A stand-in for the cloud storage API, so the tests run in a plain browser. |
| `sms-parser/` | Synthetic bank SMS cases and the JSON schema they follow. |
| `docs/screens/` | Screenshots made by the browser tests. |

## Run the tests

```sh
node tests/test_logic.mjs

pip install playwright
playwright install chromium        # or set CHROME_PATH to an installed Chrome
python tests/browser_check.py
python tests/status_check.py
python tests/pwa_check.py
python tests/speed_check.py
playwright install webkit
python tests/iphone_plan_check.py
```

The browser tests freeze the clock at 06 Dec 2026, 8 pm IST, because the fixtures are for December 2026. Screenshots go to `tests/shots/`, which git ignores.

## Privacy

The salary, bills and savings in the tests and screenshots are made-up examples. Real data lives only in the app's private storage, never in this repository.

## History

1. Dark single-page version: Overview, Spends and Plan tabs.
2. Neo-brutalist restyle of the same app.
3. Calm glow (current): dark screens for a quick look, light sheets with the detail on tap, frosted-glass buttons, dot-matrix figures, and status colours that move from green to amber to red as money gets tight.
